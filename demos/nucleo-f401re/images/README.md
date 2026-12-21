# NUCLEO-F401RE images

Two builds of the same source, made with Rust 1.99.1:

- **Tier-1**: the public software, built with `IPMC_TIER23=0`. It contains no
  private Tier-2/3 extension and no evaluation timer.
- **Tier-3 evaluation**: the software with the private Tier-2/3 extension built in
  and the evaluation timer on. The IPMB stops after 30 minutes of run time; a power
  cycle starts a new period. The console and the sensor sampling continue after
  the stop, and a pending FRU save still runs. Only the binary is published; the
  extension source is not in this repository.

The firmware advertises both configured IPMB interfaces; physical bench
validation uses one Aardvark on IPMB-A.

| File | Purpose |
|---|---|
| `ipmc-board-tier1.bin` | Tier-1, initial ST-LINK drive installation: bootloader and application, 182,784 bytes |
| `ipmc-nucleo-f401re-tier1.hex` | Tier-1, application reload through the serial bootloader |
| `ipmc-board-tier3-eval.bin` | Tier-3 evaluation, initial ST-LINK drive installation: bootloader and application, 194,912 bytes |
| `ipmc-nucleo-f401re-tier3-eval.hex` | Tier-3 evaluation, application reload through the serial bootloader |
| `SHA256SUMS.txt` | SHA-256 digests of the loadable files |
| `manifest.json` | Build source, compiler, configuration digest, and the Tier, build flags and hash of each image |

The Tier-1 application is 133,632 bytes and the evaluation application 145,760
bytes; the bootloader BIN is 23,584 bytes in both. Header and SHA-256 checks pass
for both builds.

## Which image a board runs

`SYS VERSION` on the console names it:

```text
CLI> sys version
ipmc-nucleo-f401re v0.1.0 (ipmc-core v0.1.0)
Image:        v0.1.0, 145760 bytes, SHA-256 811705cb5a6b9c4b
Tier:         3 (Tier-2/3 extension built in)
Build:        release, image flags 03h
Evaluation:   yes, the IPMB stops after 30 minutes of run time
Eval timer:   0:55 used, 29:05 left, IPMB running
```

| Image | `Image:` line | `Tier:` | `image flags` | Evaluation lines |
|---|---|---|---|---|
| Tier-1 | 133632 bytes, SHA-256 6267ecd855249947 | 1 | 00h | none |
| Tier-3 evaluation | 145760 bytes, SHA-256 811705cb5a6b9c4b | 3 | 03h | `Evaluation:` and `Eval timer:` |

An image without a time limit prints no evaluation line. Flag bit 0 is the
Tier-2/3 extension and bit 1 the evaluation build; the bootloader prints the same
byte in its `Runtime image:` line at start-up.

## Board checks of these files

Each board BIN loads through the ST-LINK drive of a NUCLEO-F401RE with no
`FAIL.TXT`, starts, and answers `SYS VERSION` on COM4 with the lines of the table
above; the evaluation timer counts run time between two reads. The results in
[validation.md](../validation.md) are for the Tier-1 image of 12-15-2026
(application digest 08ea9459422f6086) and are not carried forward to these files.

## Loading

Copy only a combined board BIN to the ST-LINK drive, normally `NOD_F401RE`.
**Initial drive loading erases saved FRU inventory and settings.** Use a HEX
file with `tools/fwupdate/fwupdate.py`; do not drive-copy an application image.
The ordinary APP update preserves the bootloader and stored FRU data. The
[root README](../../../README.md) and
[demo brief](../../../Documentation/ipmc_product_brief.pdf) describe first load and subsequent reload.

To rebuild, run `demos/nucleo-f401re/package.ps1` from the repository root. It
builds the evaluation image only when the extension folder is present beside the
repository. Rebuilding replaces the manifest and requires checking the resulting
image hashes against the tested package before carrying validation evidence
forward. License terms are in the root `LICENSE.md`.
