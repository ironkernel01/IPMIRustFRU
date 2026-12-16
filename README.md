# IPMIRustFRU

VITA 46.11-2022 Tier-1 IPMC firmware in Rust, with an STM32 NUCLEO-F401RE
demonstration, bootloader, serial firmware-update tools and PC emulator. The
public release includes firmware update over the console CLI and application UART.
The separately licensed Tier-2/3 extension adds events and further management functions.

**Questions, licensing, enterprise quotes and support:**
[support@ironkernel.com](mailto:support@ironkernel.com).

## License and pricing

The public code uses the [IPMIRustFRU Source-Available License](LICENSE.md).
Prices are USD; paid license fees cover **one product/SKU**. There are no royalties
or per-unit fees. Enterprise licensing for multiple product SKUs is available by quote.

| Offering | One-time license fee | Maintenance |
|---|---:|---|
| Tier-1 evaluation, development, research, teaching and personal use | Free under section 2 | Free public updates |
| Tier-1 qualifying Open Product | Free under section 3 | Free public updates |
| Tier-1 commercial, including products with private Design Sources | **$5,000 per product/SKU** | **Free; no annual fee** |
| Tier-2/3 commercial, Tier-1 included, full source delivered under license | **$25,000 per product/SKU** | **$5,000/year per licensed product/SKU** |
| Enterprise: multiple product SKUs | Contact us for a quote | Defined in the agreement |

The no-fee Open Product option requires publishing the Product's **complete Design
Sources**, including your own parts of the design, under the license's terms;
offering Changes back within 90 days; and retaining the required notices. Read
[LICENSE.md](LICENSE.md) for every condition. Public access alone does not grant
unrestricted commercial use. Products that cannot meet those conditions need a
paid agreement before commercial delivery or deployment.

Tier-2 is not sold separately. Tier-2/3 customers receive full source to build and
modify for the licensed product/SKU; the extension repository and delivered source
remain confidential and cannot be publicly redistributed. The signed commercial
agreement defines rights, deliverables and support. Tier-1 public updates have no
annual charge and do not promise a support response time. A paid Tier-1 license is
credited in full toward a Tier-2/3 upgrade for the same product/SKU. Engineering
services are separately quoted.

## Start with the PDFs

Browse the [documentation index](Documentation/README.md) for the documents and rebuild instructions.

| Document | PDF | Editable source | Contents |
|---|---|---|---|
| NUCLEO demo and product brief | [Download PDF](Documentation/ipmc_product_brief.pdf) | [Markdown](Documentation/ipmc_product_brief.md) | Features, wiring, loading, license choices, prices and the complete VITA command-support matrix |
| NUCLEO-F401RE usage guide | [Download PDF](Documentation/ipmc_fru_stm32f401_eval_usage_guide.pdf) | [Markdown](Documentation/ipmc_fru_stm32f401_eval_usage_guide.md) | Wiring pictures, FRU command line with screenshots, firmware update, debugging and support captures |
| Software specification | [Download PDF](Documentation/ipmc_software_spec.pdf) | [Markdown](Documentation/ipmc_software_spec.md) | Architecture, crate responsibilities, commands, interfaces, bootloader, builds and serial firmware reload |
| Test coverage | [Download PDF](Documentation/ipmc_test_coverage.pdf) | [Markdown](Documentation/ipmc_test_coverage.md) | Recorded Rust/Python test results, replay results, hardware evidence and verification limits |

The brief lists mandatory (`M`), optional (`O`), conditionally mandatory (`O/M`)
and not-applicable (`NA`) requirements separately from implemented/not-implemented
status for each Tier. [IPMI/VITA command reference](Documentation/ipmi_commands.md)
provides the detailed source-table references. Tier-2/3 command behavior is described
publicly; its implementation source is supplied only under its commercial agreement.

## Demo firmware and scripts

Use the [NUCLEO-F401RE demo folder](demos/nucleo-f401re/README.md) and read its
[validation record](demos/nucleo-f401re/validation.md) for tested images, results
and the tested configuration.
It is specifically for the STM32F401RE; do not load these files onto another MCU.

| File or tool | Purpose |
|---|---|
| [ipmc-board-tier1.bin](demos/nucleo-f401re/images/ipmc-board-tier1.bin) | Initial installation: combined bootloader and Tier-1 application |
| [ipmc-nucleo-f401re-tier1.hex](demos/nucleo-f401re/images/ipmc-nucleo-f401re-tier1.hex) | Subsequent Tier-1 application reload over serial |
| [SHA256SUMS.txt](demos/nucleo-f401re/images/SHA256SUMS.txt) | Check the image-file hashes |
| [manifest.json](demos/nucleo-f401re/images/manifest.json) | Build provenance, configuration and image hashes |
| [Image notes](demos/nucleo-f401re/images/README.md) | Availability, formats and validation status |
| [package.ps1](demos/nucleo-f401re/package.ps1) | Build and package fresh Tier-1 images without flashing a board |
| [fwupdate.py](tools/fwupdate/fwupdate.py) and [instructions](tools/fwupdate/README.md) | Enter the bootloader, erase the application, load Intel HEX, verify and restart |
| [gen.ps1](crates/ipmc-nucleo-f401re/gen.ps1) | Build, initial flash and console helper |

Download the repository to keep the scripts, configuration and documentation together.
On GitHub, open an image or PDF link and select **Download raw file**. Verify image
hashes against `SHA256SUMS.txt`; a SHA-256 digest checks integrity, not a signature.

### First load through ST-LINK

1. Connect the NUCLEO-F401RE through its ST-LINK USB connector.
2. Verify the combined board image's hash. Copy `ipmc-board-tier1.bin` to the
   ST-LINK programming drive, normally labelled `NOD_F401RE`.
3. Wait for programming and reset; inspect `FAIL.TXT` if programming fails.
4. Open the ST-LINK virtual COM port at **115200 baud, 8N1**. Try `HELP`,
   `SYS STATUS`, `IPMB STATS`, `SENSORS` and `FRU SHOW`.

The combined image programs from `0x08000000` and **erases saved FRU inventory and
settings**. Do not copy the application HEX file or an application-only binary to
the ST-LINK drive. The HEX file belongs to the serial update procedure below.

### Reload firmware through the console CLI

The bootloader and CLI update path are part of the **public Tier-1 software**;
no paid Tier-2/3 extension is needed. Install the Python serial dependency:

```powershell
python -m pip install pyserial
```

Close other programs using the console port. From the repository root, replace
`COM4` with your NUCLEO's actual ST-LINK virtual COM port:

```powershell
python tools/fwupdate/fwupdate.py --port COM4 --uart cli `
  --enter cli --enter-port COM4 update `
  demos/nucleo-f401re/images/ipmc-nucleo-f401re-tier1.hex
```

The tool sends `DEBUG BOOTLOADER` through the running CLI, waits for `BOOT>`,
pre-checks the HEX file, erases APP, loads the image, verifies SHA-256 and runs it.
It asks for confirmation if restarting interrupts payload power. An ordinary APP
update preserves the bootloader and stored FRU data. The runtime starts at
`0x0800C000`. The application UART is also supported with `--uart app --enter app`.

See the [firmware-update guide](tools/fwupdate/README.md) for the manual bootloader
commands, field entry, confirmation, timeouts, recovery and command-line options.
The [software specification](Documentation/ipmc_software_spec.pdf) contains the
complete serial reload procedure and protocol details.

## Build from source

These steps take a new Windows PC from no tools to a built and tested Tier-1 IPMC. Each
step ends with a check command and the output it prints. All commands are PowerShell
commands unless a step says otherwise.

The clone, toolchain, test, image and emulator steps were run on 12-08-2026 on
Windows 11, in a fresh clone at revision `d8b5677` with an empty rustup folder and no
C compiler on PATH. The outputs quoted below are from that run.

| Tool | Version tested | Used for |
|---|---|---|
| Git for Windows | 2.56 | clones the repository; `package.ps1` records the source revision |
| Python | 3.13.17 (3.11 or later) | `tools/defs.py` reads the build configuration for the build helper; the firmware-update and bench tools |
| rustup | 1.29.3 | installs the Rust version that `rust-toolchain.toml` names |
| Rust, GNU host | 1.99.1 | compiles the host tools, the emulator and the firmware |
| GNU Arm binutils | 2.47 | `arm-none-eabi-objcopy` and `arm-none-eabi-size` convert and measure the firmware images |
| Windows PowerShell | 5.1, part of Windows | runs `package.ps1` and `gen.ps1` |

No Visual Studio, C compiler or Arm GCC is needed. The Rust toolchain carries the
linker for the PC programs (its `rust-mingw` component) and the linker for the firmware.
The emulator needs Git and Rust only; its Python client tools need Python as well.
The Rust toolchain takes 1.7 GB of disk and the build output 1.4 GB.

### Install the tools

`winget` is part of Windows 11 and of Windows 10 with App Installer. The same
installers are available from git-scm.com, python.org and msys2.org. Open a new
PowerShell window after each installation so that it reads the changed PATH.

#### Git

```powershell
winget install --id Git.Git -e --source winget
```

Check in a new window:

```powershell
git --version
```

#### Python

```powershell
winget install --id Python.Python.3.13 -e --source winget
```

Check in a new window:

```powershell
python --version
```

The command prints `Python 3.13.x`. If Windows opens the Microsoft Store instead, turn
off the `python.exe` and `python3.exe` entries on the App execution aliases page of
Windows Settings and confirm that the Python installation folder is on PATH.

#### Rust

```powershell
Invoke-WebRequest https://win.rustup.rs/x86_64 -OutFile "$env:TEMP\rustup-init.exe"
& "$env:TEMP\rustup-init.exe" -y --default-host x86_64-pc-windows-gnu --default-toolchain none
```

`--default-host x86_64-pc-windows-gnu` selects the GNU host, which the repository is
built and tested with. `--default-toolchain none` installs rustup alone; the compiler
version that the repository names is installed after the clone.

Check in a new window:

```powershell
rustup show
```

The first line reads `Default host: x86_64-pc-windows-gnu`. On a PC that already has
rustup, set the host instead of reinstalling:

```powershell
rustup set default-host x86_64-pc-windows-gnu
```

#### GNU Arm binutils

The firmware build calls `arm-none-eabi-objcopy` and `arm-none-eabi-size`. MSYS2
provides both in one package.

```powershell
winget install --id MSYS2.MSYS2 -e --source winget
```

The installer puts MSYS2 in `C:\msys64`. Open **MSYS2 UCRT64** from the Start menu and
run these two commands in that terminal:

```bash
pacman -Syu
pacman -S --needed mingw-w64-ucrt-x86_64-arm-none-eabi-binutils
```

If `pacman -Syu` asks to close the terminal, close it, open MSYS2 UCRT64 again and
repeat `pacman -Syu` before the second command.

Back in PowerShell, add the MSYS2 program folder to the end of the user PATH. At the
end of PATH, an MSYS2 program does not take the place of a Windows program with the
same name.

```powershell
$userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
[Environment]::SetEnvironmentVariable('Path', "$userPath;C:\msys64\ucrt64\bin", 'User')
```

Check in a new window:

```powershell
arm-none-eabi-objcopy --version
arm-none-eabi-size --version
```

The first line of each names the program and its version, for example
`GNU objcopy (GNU Binutils) 2.47.20260726`. Any other GNU Arm binutils build works the
same way when the folder that holds these two programs is on PATH. The build scripts
call no other Arm tool.

### Get the source and its Rust toolchain

```powershell
mkdir C:\work
cd C:\work
git clone https://github.com/ironkernel01/IPMIRustFRU.git
cd IPMIRustFRU
rustup toolchain install
```

Every later command runs from this folder, the repository root. The build scripts are
tested with a checkout path that has no spaces.

`rustup toolchain install` reads [rust-toolchain.toml](rust-toolchain.toml) and
installs Rust 1.99.1 with the components rustfmt, clippy and llvm-tools and two
targets: `thumbv7em-none-eabihf` for the STM32F401 firmware and
`x86_64-pc-windows-gnu` for the PC programs.

Check:

```powershell
rustup show
rustc --version
```

`rustup show` ends with the lines below, and `rustc --version` prints
`rustc 1.99.1 (58cf8f9c3 2026-10-13)`. A toolchain name that ends in `-msvc` means the
GNU default host is not set; see [Troubleshooting](#troubleshooting).

```text
active toolchain
----------------
name: 1.99.1-x86_64-pc-windows-gnu
active because: overridden by 'C:\work\IPMIRustFRU\rust-toolchain.toml'
installed targets:
  thumbv7em-none-eabihf
  x86_64-pc-windows-gnu
```

### Select the Tier-1 build

```powershell
$env:IPMC_TIER23 = '0'
```

[defs.rs](crates/ipmc-defs/src/defs.rs) sets `IPMC_TIER23` to `true`, the commercial
build, which needs the separately licensed extension folder next to the repository.
The environment variable `IPMC_TIER23=0` selects the public Tier-1 build for every
cargo command in that PowerShell window. Each build then prints this line, which
confirms the Tier-1 selection:

```text
warning: ipmc-defs@0.1.0: IPMC_TIER23=0 from the environment overrides defs.rs (true)
```

The setting lasts until the window closes. To keep it for every new window:

```powershell
[Environment]::SetEnvironmentVariable('IPMC_TIER23', '0', 'User')
```

`package.ps1` sets the variable itself and restores the prior environment afterward.
Review [defs.rs](crates/ipmc-defs/src/defs.rs) for board, bus and sensor configuration, and
[appdefs.rs](crates/ipmc-app/src/appdefs.rs) for the application port.

### Run the host tests

```powershell
cargo test --workspace
```

The first run downloads the dependencies from crates.io and compiles the 13 crates of
the host workspace. Every `test result:` line reads `ok`. At revision `d8b5677` the
run reports 800 tests passed and 0 failed.

The tests that replay captured Chassis Manager traffic read a capture file that is
kept out of the public repository. In a public clone each of these tests returns
early and counts as passed. The published replay results are in the
[test coverage report](Documentation/ipmc_test_coverage.md).

### Build the NUCLEO-F401RE images

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File demos/nucleo-f401re/package.ps1
```

The script checks that `cargo`, `rustc`, `arm-none-eabi-objcopy`, `arm-none-eabi-size`,
`python` and `git` are on PATH, builds the bootloader and the Tier-1 runtime, runs the
bootloader's own image check on the result and confirms the Tier-1 identity strings.
It does not flash a board. The last line it prints starts with
`Packaged Tier-1 demo images in`.

| File in `demos/nucleo-f401re/images` | Use |
|---|---|
| `ipmc-board-tier1.bin` | bootloader and runtime in one image, for the first load through the ST-LINK drive |
| `ipmc-nucleo-f401re-tier1.hex` | runtime alone, for a serial reload with `fwupdate.py` |
| `SHA256SUMS.txt` | SHA-256 hashes of the two images |
| `manifest.json` | source revision, compiler version, build settings and hashes |

The ELF files and the intermediate images are in
`crates/ipmc-nucleo-f401re/target/thumbv7em-none-eabihf/release`.

The script replaces the four published files in `demos/nucleo-f401re/images`, so
`git status` lists them as modified. This command puts the published files back:

```powershell
git restore demos/nucleo-f401re/images
```

To build without replacing the published files, call the build helper directly. It
needs `IPMC_TIER23=0` set as above:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File crates/ipmc-nucleo-f401re/gen.ps1 build
```

Its board image is
`crates/ipmc-nucleo-f401re/target/thumbv7em-none-eabihf/release/ipmc-board.bin`.
`gen.ps1 flash` also copies that image to a connected board, which erases the saved
FRU inventory and settings on it.

### Load the images and open the console

Load `ipmc-board-tier1.bin` as in [First load through ST-LINK](#first-load-through-st-link).
This command lists the serial ports to find the ST-LINK virtual COM port:

```powershell
Get-CimInstance Win32_PnPEntity -Filter "Name LIKE '%(COM%'" | Select-Object Name
```

Open that port at 115200 baud, 8N1, in a terminal program, or send console commands
with the build helper. Replace `COM4` with the port found above:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File crates/ipmc-nucleo-f401re/gen.ps1 console -ComPort COM4 "sys status" "fru show"
```

## Run the IPMC on the PC

`ipmc-emu` is the IPMC as a PC program. It runs the firmware's own runtime code
(console, sensors, IPMB link service, FRU store, start-up and main loop) on a
simulated board, with the I2C drivers replaced by frame queues. It needs Git, Rust,
the clone and the Tier-1 selection from [Build from source](#build-from-source): no
board and no Arm binutils. Each window that runs a cargo command needs the Tier-1
selection; the Python tools do not.

The tested host is Windows (`x86_64-pc-windows-gnu`). Section 2 of the
[software specification](Documentation/ipmc_software_spec.md) also lists
`x86_64-unknown-linux-gnu` as a host for the same sources; these steps cover Windows.

### Print the SDR repository

```powershell
cargo run -p ipmc-emu -- help
cargo run -p ipmc-emu -- sdr
```

`sdr` prints the Device SDR repository, one line per record: the record ID, then the
record bytes in hex. The Tier-1 build prints 14 records, `0000` to `000D`. The last
one is the Management Controller Device Locator record, named `IPMC`:

```text
000D 0D 00 51 12 0F 82 00 01 0B 00 00 00 A0 60 00 C4 49 50 4D 43
```

### Serve the IPMC over TCP

```powershell
cargo run -p ipmc-emu -- serve --b-fitted 1
```

The emulator prints `listening 127.0.0.1:5470` and runs the IPMC in real time until
Ctrl+C stops it. `--b-fitted 1` builds the simulated board with IPMB-B. One client
connects at a time, and each new client starts a fresh board.

The client protocol is ASCII, one message per line. Section 7.4 of the software
specification lists every message.

| Direction | Line | Meaning |
|---|---|---|
| emulator to client | `#ready 82` | sent at connect: the IPMC's own IPMB address |
| client to emulator | `A <hex bytes>` or `B <hex bytes>` | a frame written on IPMB-A or IPMB-B, destination address first |
| emulator to client | `A <hex bytes>` or `B <hex bytes>` | a frame the IPMC transmits |
| client to emulator | `#bus A down`, `#bus A up` | break or repair a bus |
| client to emulator | `#reset`, `#quit` | power-cycle the board, end the session |

This Python script sends Get Device ID on IPMB-A and prints the response. Save it as
`emu_client.py` and run `python emu_client.py` in a second PowerShell window while
`serve` runs in the first.

```python
import socket

s = socket.create_connection(("127.0.0.1", 5470), timeout=3)
f = s.makefile("rw", newline="\n")
print(f.readline().strip())            # the IPMC's own address
f.write("A 82 18 66 20 00 01 DF\n")    # Get Device ID request on IPMB-A
f.flush()
print(f.readline().strip())            # the response frame
f.write("#quit\n")
f.flush()
```

It prints:

```text
#ready 82
A 20 1C C4 82 00 01 00 01 80 00 01 02 09 00 00 00 4B 49 00 00 00 00 5C
```

The request bytes are the destination 82h (the IPMC in slot 1), NetFn 06h with LUN 0
(18h), the header checksum, the requester 20h (the Chassis Manager address), the
sequence number, the command 01h and the data checksum. The response goes to 20h with
NetFn 07h (1Ch), completion code 00h and the Device ID data.

### Drive it with the Chassis Manager tool

[chassis_manager.py](tools/chassis-manager/README.md) is a Python Chassis Manager for
the bench. It connects to `serve` the same way as the script above. Create its virtual
environment once:

```powershell
python -m venv tools\python-ipmi\.venv
tools\python-ipmi\.venv\Scripts\python.exe -m pip install python-ipmi
```

With `serve --b-fitted 1` running in the first window, run in the second:

```powershell
tools\python-ipmi\.venv\Scripts\python.exe tools\chassis-manager\chassis_manager.py --transport emu --slots 1 --duration-s 5
```

The tool discovers the IPMC at 82h, reads its FRU inventory and SDRs and polls its 13
sensors once a second. The run ends with:

```text
done: 1 IPMC(s), 164 requests, 0 retries, 0 timeouts (0 to a found IPMC), poll cycles 5, lost readings 0
checks: 15 passed, 0 failed
```

Without `--slots 1` the tool probes slots 1 to 31, and the 30 empty slots add about
31 s of response timeouts before the polling starts.

### Run the conformance suite

The conformance suite checks the Tier-1 requirements of
[REQUIREMENTS.md](tools/conformance/REQUIREMENTS.md) against the emulator with both
buses and the strict VITA 46.11 link policy. Stop the earlier `serve` with Ctrl+C and
start this one in the first window:

```powershell
cargo run -p ipmc-emu -- serve --port 49183 --b-fitted 1 --policy alternate --b-power-up strict
```

In the second window:

```powershell
tools\python-ipmi\.venv\Scripts\python.exe tools\conformance\run_conformance.py --transport emu --port 49183
```

The run takes about 90 s, prints one line per requirement and ends with:

```text
Requirements: 157; tests: 157; PASS: 103; FAIL: 0; NOT-TESTABLE: 54
```

### Replay a capture

`ipmc-emu replay <file.vec>` feeds a file of captured IPMB frames to the emulator and
compares each response with the captured one. The capture behind the published replay
results is not part of the public repository. `tools/trace2vec.py` builds a vector
file from two logic-analyzer I2C CSV exports, one per bus, and the crate documentation
at the top of `crates/ipmc-emu/src/lib.rs` describes the options and the report.

## Troubleshooting

| Message or symptom | Cause | Fix |
|---|---|---|
| `IPMC_TIER23 is true but ...\IPMIRustFRU_Tier23\defs_tier23.rs is missing` | the Tier-1 selection is not set in this window | run `$env:IPMC_TIER23 = '0'`; see [Select the Tier-1 build](#select-the-tier-1-build) |
| error: linker `link.exe` not found | the rustup default host is MSVC, so the toolchain name ends in `-msvc` | run `rustup set default-host x86_64-pc-windows-gnu`, then `rustup toolchain install` in the repository root |
| `required tool not found: arm-none-eabi-objcopy; no demo images were packaged` | `C:\msys64\ucrt64\bin` is not on the PATH of this window | repeat the PATH command of [GNU Arm binutils](#gnu-arm-binutils) and open a new window |
| `cargo` or `rustup` is not recognized | the window was opened before rustup was installed | open a new PowerShell window; `%USERPROFILE%\.cargo\bin` is on the user PATH |
| `python` opens the Microsoft Store | the Windows app execution alias runs in place of Python | see [Python](#python) |
| `error: port 5470: Only one usage of each socket address ... is normally permitted` | another program, or an earlier `serve`, holds the port | stop it, or pass `--port N` to `serve` and the same `--port N` to the Python tool |

## Test over IPMB-A

The Aardvark is a USB to I2C adapter that emulates a Chassis Manager on the bench. An external
Chassis Manager (ChMC) can be connected to IPMB-A and IPMB-B in its place; see section 2.6 of the
[NUCLEO-F401RE usage guide](Documentation/ipmc_fru_stm32f401_eval_usage_guide.md).

Connect Aardvark SCL to **PB8/D15**, SDA to **PB9/D14**, and common ground.
Keep Aardvark target power off. Use suitable I2C pull-ups. One Aardvark tests one bus;
IPMB-B failover and dual-bus hardware behavior need additional equipment.

Install the [Total Phase USB driver](https://www.totalphase.com/products/usb-drivers/)
and the Python bench packages as described in [python-ipmi setup](tools/python-ipmi/README.md).
The [Chassis Manager tool](tools/chassis-manager/README.md) performs discovery,
FRU/SDR reads and sensor polling. [Conformance tests](tools/conformance/REQUIREMENTS.md)
record PASS/FAIL results for executed requirement-level checks.
Use the coverage report to distinguish host results from physical-board results.

## Code and tool documentation

| Area | Start here |
|---|---|
| Architecture and features | [Software specification](Documentation/ipmc_software_spec.md) |
| IPMI/VITA command support | [Command reference](Documentation/ipmi_commands.md) |
| Bootloader and image utilities | [ipmc-boot](crates/ipmc-boot/README.md) |
| Serial application port | [Host client](tools/app-port/README.md), [application library](crates/ipmc-app/README.md) |
| Firmware reload | [fwupdate](tools/fwupdate/README.md) |
| Chassis Manager and Aardvark | [Chassis Manager](tools/chassis-manager/README.md), [python-ipmi](tools/python-ipmi/README.md) |
| IPMB trace capture | [Capture tools](tools/capture/README.md) |
| Persistent FRU log | [ipmc-log](crates/ipmc-log/README.md) |
| Test evidence | [Coverage report](Documentation/ipmc_test_coverage.pdf) |

Questions, product/SKU licenses, enterprise quotes, maintenance and engineering:
[support@ironkernel.com](mailto:support@ironkernel.com).
