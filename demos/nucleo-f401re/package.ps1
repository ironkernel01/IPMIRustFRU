# Build and package the demo images: the public Tier-1 image and the time-limited Tier-2/3
# evaluation image; never flashes a board. The evaluation image needs the private extension
# folder beside the repository; without it only the Tier-1 image is packaged, and the script says so.
param()
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$extension = Join-Path $repo '..\IPMIRustFRU_Tier23'
$cargoBin = Join-Path $env:USERPROFILE '.cargo\bin'
$savedPath = $env:PATH
$savedTier = $env:IPMC_TIER23
$savedEval = $env:IPMC_EVAL
$savedField = $env:IPMC_FIELD
$savedTarget = $env:CARGO_TARGET_DIR
# The runtime image starts at 0xC000 of the board image; its header is 0x200 further and holds
# the build flags at 0x10 (bit 0 the Tier-2/3 extension, bit 1 the evaluation build).
$flagsOffset = 0xC000 + 0x200 + 0x10

# Build-Images -- runs gen.ps1 build (with -Eval for the evaluation image) and returns the
# release folder after checking that both loadable files are new and not empty.
function Build-Images([string]$boardName, [string]$hexName, [switch]$Evaluation) {
    $started = [DateTime]::UtcNow
    # Use a child process: gen.ps1 uses exit on failure.
    if ($Evaluation) {
        & powershell -NoProfile -ExecutionPolicy Bypass -File crates/ipmc-nucleo-f401re/gen.ps1 build -Eval | Out-Host
    } else {
        & powershell -NoProfile -ExecutionPolicy Bypass -File crates/ipmc-nucleo-f401re/gen.ps1 build | Out-Host
    }
    if ($LASTEXITCODE -ne 0) { throw "build of $boardName failed; no demo images were packaged" }
    $release = Join-Path $repo 'crates\ipmc-nucleo-f401re\target\thumbv7em-none-eabihf\release'
    foreach ($file in @((Join-Path $release $boardName), (Join-Path $release $hexName))) {
        $item = Get-Item -LiteralPath $file
        if ($item.Length -eq 0 -or $item.LastWriteTimeUtc -lt $started) {
            throw "image is empty or predates this build: $file"
        }
    }
    return $release
}

# Add-Images -- copies one build's two loadable files into the images folder and returns their
# manifest entries; $about holds the fields every entry of that build carries.
function Add-Images([string]$images, [object[]]$pairs, [System.Collections.IDictionary]$about) {
    $entries = @()
    foreach ($pair in $pairs) {
        $destination = Join-Path $images $pair[1]
        Copy-Item -LiteralPath $pair[0] -Destination $destination
        $entry = [ordered]@{
            file = $pair[1]
            bytes = (Get-Item -LiteralPath $destination).Length
            sha256 = (Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash.ToLowerInvariant()
        }
        foreach ($key in $about.Keys) { $entry[$key] = $about[$key] }
        $entries += $entry
    }
    return $entries
}

try {
    $env:PATH = "$cargoBin;$savedPath"
    foreach ($tool in @('cargo', 'rustc', 'arm-none-eabi-objcopy', 'arm-none-eabi-size', 'python', 'git')) {
        if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) {
            throw "required tool not found: $tool; no demo images were packaged"
        }
    }
    $env:IPMC_EVAL = '0'
    $env:IPMC_FIELD = '0'
    # gen.ps1 expects the firmware crate's own target directory.
    Remove-Item Env:CARGO_TARGET_DIR -ErrorAction SilentlyContinue
    Push-Location $repo
    try {
        $revision = (& git rev-parse HEAD)
        if ($LASTEXITCODE -ne 0) { throw 'cannot read source revision' }
        $dirty = [bool](& git status --porcelain --untracked-files=normal)
        if ($LASTEXITCODE -ne 0) { throw 'cannot read source status' }
        $compiler = (& rustc --version)
        if ($LASTEXITCODE -ne 0) { throw 'cannot read the pinned Rust compiler version' }
        $images = Join-Path $PSScriptRoot 'images'
        New-Item -ItemType Directory -Force -Path $images | Out-Null

        # ---- Tier-1: the public build, the extension forced off ----
        $env:IPMC_TIER23 = '0'
        $release = Build-Images 'ipmc-board.bin' 'ipmc-nucleo-f401re.hex'
        $board = Join-Path $release 'ipmc-board.bin'
        # The build helper already checks the runtime header and SHA-256 digest.
        $bytes = [IO.File]::ReadAllBytes($board)
        $identity = [Text.Encoding]::ASCII.GetString($bytes)
        if (-not $identity.Contains('VPX Tier-1 IPMC') -or
            -not $identity.Contains('Tier-1 IPMC Reference') -or
            $identity -match 'VPX Tier-[23] IPMC|Tier-[23] IPMC Reference' -or
            $bytes[$flagsOffset] -ne 0) {
            throw 'board image is not the expected Tier-1 demo; no images were packaged'
        }
        $entries = @(Add-Images $images @(
            @($board, 'ipmc-board-tier1.bin'),
            @((Join-Path $release 'ipmc-nucleo-f401re.hex'), 'ipmc-nucleo-f401re-tier1.hex')
        ) ([ordered]@{
            tier = 1
            tier23_extension = $false
            evaluation = $false
            image_flags = '00h'
            board_tested = $false
        }))

        # ---- Tier-2/3 evaluation: the extension as defs.rs selects it, the time limit on ----
        $extensionRevision = $null
        $extensionDirty = $null
        if (Test-Path -LiteralPath (Join-Path $extension 'defs_tier23.rs')) {
            $extensionRevision = "$(& git -C $extension rev-parse HEAD)".Trim()
            if ($LASTEXITCODE -ne 0) { throw 'cannot read the extension source revision' }
            $extensionDirty = [bool](& git -C $extension status --porcelain --untracked-files=normal)
            if ($LASTEXITCODE -ne 0) { throw 'cannot read the extension source status' }
            $defines = [IO.File]::ReadAllText((Join-Path $extension 'defs_tier23.rs'))
            if ($defines -notmatch 'pub const IPMC_EVAL_MINUTES: u32 = (\d+);') {
                throw 'cannot read IPMC_EVAL_MINUTES from the extension defines'
            }
            $minutes = [int]$Matches[1]
            Remove-Item Env:IPMC_TIER23 -ErrorAction SilentlyContinue
            $release = Build-Images 'ipmc-board-eval.bin' 'ipmc-nucleo-f401re-eval.hex' -Evaluation
            $board = Join-Path $release 'ipmc-board-eval.bin'
            $bytes = [IO.File]::ReadAllBytes($board)
            $identity = [Text.Encoding]::ASCII.GetString($bytes)
            if ($identity -notmatch 'VPX Tier-([23]) IPMC') {
                throw 'evaluation image does not carry the Tier-2/3 identity; it was not packaged'
            }
            $tier = [int]$Matches[1]
            if ($identity.Contains('VPX Tier-1 IPMC') -or
                -not $identity.Contains('EVALUATION BUILD') -or
                $bytes[$flagsOffset] -ne 3) {
                throw 'board image is not the expected evaluation image; it was not packaged'
            }
            $entries += @(Add-Images $images @(
                @($board, "ipmc-board-tier$tier-eval.bin"),
                @((Join-Path $release 'ipmc-nucleo-f401re-eval.hex'), "ipmc-nucleo-f401re-tier$tier-eval.hex")
            ) ([ordered]@{
                tier = $tier
                tier23_extension = $true
                evaluation = $true
                evaluation_minutes = $minutes
                image_flags = '03h'
                board_tested = $false
            }))
        } else {
            Write-Warning "extension folder not found ($extension): the evaluation image was not built or packaged"
        }

        $manifest = [ordered]@{
            board = 'NUCLEO-F401RE'
            built_utc = [DateTime]::UtcNow.ToString('o')
            source_revision = "$revision".Trim()
            source_dirty = $dirty
            extension_source_revision = $extensionRevision
            extension_source_dirty = $extensionDirty
            rustc = "$compiler".Trim()
            configuration_sha256 = (Get-FileHash -LiteralPath (Join-Path $repo 'crates\ipmc-defs\src\defs.rs') -Algorithm SHA256).Hash.ToLowerInvariant()
            app_configuration_sha256 = (Get-FileHash -LiteralPath (Join-Path $repo 'crates\ipmc-app\src\appdefs.rs') -Algorithm SHA256).Hash.ToLowerInvariant()
            field = $false
            license = '../../../LICENSE.md'
            images = $entries
        }
        $utf8 = New-Object Text.UTF8Encoding $false
        [IO.File]::WriteAllText((Join-Path $images 'manifest.json'), ($manifest | ConvertTo-Json -Depth 5) + "`n", $utf8)
        $sums = ($entries | ForEach-Object { "$($_.sha256)  $($_.file)" }) -join "`n"
        [IO.File]::WriteAllText((Join-Path $images 'SHA256SUMS.txt'), $sums + "`n", $utf8)
        Write-Host "Packaged $($entries.Count) demo image files in $images; board testing has not been performed by this script."
    } finally {
        Pop-Location
    }
} finally {
    $env:PATH = $savedPath
    $env:IPMC_TIER23 = $savedTier
    $env:IPMC_EVAL = $savedEval
    $env:IPMC_FIELD = $savedField
    $env:CARGO_TARGET_DIR = $savedTarget
}
