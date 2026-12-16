<style>
  .markdown-body h1, .markdown-body h2 { color: #1381ee; border-bottom: 2px solid #1381ee; }
  .markdown-body h3 { color: #242424; }
  .markdown-body table th { background: #e8f2fd; }
  .brief-band { background: #1381ee; color: #ffffff; padding: 10px 14px; margin: 6px 0 14px 0; font-size: 15px; }
  .brief-cols { display: flex; gap: 18px; }
  .brief-cols > div { flex: 1; }
  .markdown-body table { font-size: 12px; }
  .markdown-body table td, .markdown-body table th { padding: 4px 8px; }
  .markdown-body table td:first-child { white-space: nowrap; }
  .markdown-body { font-size: 11.5px; padding: 0; }
  .markdown-body table { font-size: 10.5px; }
  .markdown-body p { margin-bottom: 9px; }
  .markdown-body h2 { font-size: 18px; margin-top: 16px; margin-bottom: 10px; }
  .markdown-body h3 { font-size: 14px; margin-top: 14px; margin-bottom: 8px; }
  .markdown-body pre { font-size: 10px; line-height: 1.35; padding: 9px 12px; }
  .markdown-body h2 { break-after: avoid; } .markdown-body h3 { break-after: avoid; }
  .markdown-body pre code { white-space: pre-wrap; overflow-wrap: anywhere; }
  .markdown-body img[src*="/cli_"] { max-width: 84%; } .markdown-body img[src*="/wiring_"] { max-width: 70%; }
  .markdown-body img[src*="onepager/system"] { max-width: 55%; }
  .markdown-body img[src*="onepager/wiring"] { max-width: 70%; }
  .markdown-body img[src*="/jumper_"] { max-width: 72%; } .markdown-body img[src*="/aardvark"], .markdown-body img[src*="/chassis_manager_"] { max-width: 88%; }
  .note { border-left: 6px solid #1381ee; background: #e8f2fd; padding: 9px 14px; margin: 10px 0 14px 0; break-inside: avoid; }
  .warn { border-left: 6px solid #e8590c; background: #fff4e6; padding: 9px 14px; margin: 10px 0 14px 0; break-inside: avoid; }
  .cap { text-align: center; color: #4a545e; font-size: 10.5px; margin: 4px 0 14px 0; }
  .markdown-body table td:first-child { white-space: normal; }
</style>

<table style="width:100%; border:none; margin:0; padding:0;">
<tr>
<td style="text-align:left; border:none; padding:0; width:50%;"><img src="pdf/ironkernel_logo.png" alt="IronKernel Embedded" style="width:231px; margin:0;"></td>
<td style="text-align:right; border:none; padding:0; width:50%; vertical-align:bottom;"><strong>NUCLEO-F401RE Usage Guide</strong><br>Revision 12-16-2026</td>
</tr>
</table>

<h1 style="font-size:30px; margin-top:18px;">IPMC on the NUCLEO-F401RE: Usage Guide</h1>

<div class="brief-band">Wire the board, load the firmware, use the FRU command line, talk to it over IPMI-A,
update it, and send IronKernel a capture when something needs support.</div>

This guide takes a NUCLEO-F401RE from the box to a working VITA 46.11 IPMC. The examples and terminal
pictures come from a bench run on 12-15-2026 with the Tier-3 build, the ST-LINK console on COM4 and one
IPMB adapter on IPMI-A. Times, counts, temperatures and digests differ on every board and build.

## Quick Start

| Step | Do this | Expected result |
|---|---|---|
| 1 | Fit the power jumper from **D4** to **D6** on CN9 (section 2.2) | one wire, D5 between them stays free |
| 2 | Wire the adapter to **IPMI-A only**: SCL to D15, SDA to D14, GND to CN6 pin 6 | three wires |
| 3 | Connect the board's USB connector (CN1) to the PC | a drive `NOD_F401RE` and a serial port appear |
| 4 | Open the serial port at 115200 8N1 (COM4 on the bench PC) | a terminal window, no text yet |
| 5 | Copy `ipmc-board.bin` to the `NOD_F401RE` drive (section 10), or run `gen.ps1 flash` (section 4) | the boot text, then the prompt `CLI> ` |
| 6 | Type `SYS STATUS`, `FRU SHOW` and `POWER STATUS` (sections 6 and 7) | `Self test` passed, the FRU fields, `Power: On` |
| 7 | Send Get Device ID over IPMI-A (section 9) | `00 01 80 00 01 02 2d 00 00 00 4b 49 00 00 00 00` |

## Table of Contents

| Section | Section |
|---|---|
| 1. [What It Is](#1-what-it-is) | 10. [Firmware Update by Drive Copy, Local and Remote](#10-firmware-update-by-drive-copy-local-and-remote) |
| 2. [Hardware Setup](#2-hardware-setup) | 11. [Firmware Update over a UART](#11-firmware-update-over-a-uart) |
| 3. [Software Setup](#3-software-setup) | 12. [The Bootloader Session by Hand](#12-the-bootloader-session-by-hand) |
| 4. [Build and Flash](#4-build-and-flash) | 13. [Debugging and Support Captures](#13-debugging-and-support-captures) |
| 5. [First Start](#5-first-start) | 14. [The Emulator on x86](#14-the-emulator-on-x86) |
| 6. [The Console](#6-the-console) | 15. [Configuration](#15-configuration) |
| 7. [FRU Command Line, Step by Step](#7-fru-command-line-step-by-step) | 16. [Troubleshooting](#16-troubleshooting) |
| 8. [The Application Port](#8-the-application-port) | 17. [Bench Validation Results](#17-bench-validation-results) |
| 9. [IPMB with the Bench Chassis Manager](#9-ipmb-with-the-bench-chassis-manager) | 18. [References and Contact](#18-references-and-contact) |

<div style="page-break-after: always;"></div>

## 1. What It Is

The firmware is a VITA 46.11 IPMC for a VPX plug-in module. The public source builds the Tier-1 IPMC; the commercial Tier-2/3 package adds event messages, activation and policy control, payload modes and a system event log. Tier-3 includes every Tier-1 and Tier-2 function. The default build on this bench is Tier-3. It runs on the NUCLEO-F401RE
(MB1136, STM32F401RET6, 512 KB flash, 96 KB RAM) and answers a Chassis Manager over IPMI-A, IPMI-B or both. On
this bench the board stands in for the plug-in module: there is no backplane, the geographic address and the
NVMRO strap come from `crates/ipmc-defs/src/defs.rs`, and the payload rails are simulated unless a pin is
wired (section 2).

The board carries two images that share the flash:

| Image | Flash | Holds | Built from |
|---|---|---|---|
| Bootloader `ipmc-boot` | sectors 0-1, 0x0800_0000 to 0x0800_7FFF, 32 KB | power-on validation of the runtime (SHA-256), the start decision, the boot countdown, the UART update session | `crates/ipmc-nucleo-f401re/src/boot/` and the `ipmc-boot` crate |
| FRU store | sector 2, 0x0800_8000 to 0x0800_BFFF, 16 KB | the FRU image, the settings byte and the unit fields (serials, part numbers, asset tag, manufacturing date) | written by the runtime |
| Runtime `ipmc-nucleo-f401re` | sectors 3-7, 0x0800_C000 to 0x0807_FFFF, 464 KB | the IPMC: IPMB link, commands, sensors, FRU state machine, console, application port | `crates/ipmc-nucleo-f401re/src/main.rs` |

The runtime image starts with its vector table at 0x0800_C000 and carries a 64-byte header (version, length,
SHA-256 digest) at 0x0800_C200. At every reset the bootloader checks the header and the digest and starts the
runtime when they match. A runtime that fails the check, a jumper on the BOOTLOADER pin, or a request from
the running firmware keeps the board in the bootloader, where a UART update takes a new runtime. No bootloader
command and no runtime code erases or programs sectors 0-1.

![The board, the PC and the Chassis Manager](images/onepager/system.png)

<div class="cap">Figure 1. What connects to the board. Board picture: STMicroelectronics, UM1724.</div>

The bench setup:

| Item | Connection | Used for |
|---|---|---|
| PC, ST-LINK USB connector | the board's ST-LINK (virtual COM port, `NOD_F401RE` drive) | power, the console (COM4, `CLI`), flashing by drive copy |
| 3.3 V USB serial adapter | APP_UART on PB6/PB7 (COM5 on the bench PC, `APP`) | the application port, the update over APP |
| Total Phase Aardvark (USB to I2C adapter) | IPMI-A on PB8/PB9 | emulates the Chassis Manager, driven by python-ipmi or the Chassis Manager emulator on the PC |
| or an external Chassis Manager (ChMC) | IPMI-A, or IPMI-A and IPMI-B | a real Chassis Manager in place of the Aardvark, when one is available (section 2.6) |

<div class="note"><strong>The Aardvark only emulates a Chassis Manager.</strong> It is a bench tool, not part of the
IPMC. When an external Chassis Manager (ChMC) is available, connect it to IPMI-A and IPMI-B instead. The firmware is
the same for both. Section 2.6 shows the two choices.</div>

Section 2 gives the pins, section 3 the PC software. One program holds a serial port at a time, so a terminal
on COM4 stops `gen.ps1 console` and `fwupdate.py` from opening it.

<div style="page-break-after: always;"></div>

## 2. Hardware Setup

### 2.1 Wire the board

Hold the board with the USB connector at the top. The bench wires go to the black socket headers CN5, CN6 and
CN9, so male jumper-wire ends fit.

![NUCLEO-F401RE connection map](images/usage_guide/board_map.png)

<div class="cap">Figure 2. Every bench connection. Board picture: STMicroelectronics, UM1724.</div>

| Bus | Signal | Board pin | MCU pin | Adapter pin (10-pin Aardvark header) |
|---|---|---|---|---|
| **IPMI-A** | SCL | CN5 pin 10, marked D15 | PB8 | 1 |
| **IPMI-A** | SDA | CN5 pin 9, marked D14 | PB9 | 3 |
| **IPMI-A** | GND | CN6 pin 6 | GND | 2 |
| **IPMI-B** | SCL | CN9 pin 8, marked D7 | PA8 | 1 of the second adapter |
| **IPMI-B** | SDA | CN9 pin 6, marked D5 | PB4 | 3 of the second adapter |
| **IPMI-B** | GND | CN6 pin 7 | GND | 2 of the second adapter |

<div class="note"><strong>IronKernel recommends starting with IPMI-A only.</strong> Wire IPMI-A, run the checks of
section 9 and see them pass. Move to dual IPMI-A and IPMI-B connections once the primary I2C bus, IPMI-A, is
validated. The default build needs no change for either setup: a request is answered on the bus it arrives on, so
one bus alone works.</div>

![Step 1, IPMI-A only](images/onepager/wiring.png)

<div class="cap">Figure 3. Step 1: IPMI-A only, with the power jumper.</div>

![Step 2, IPMI-A and IPMI-B](images/usage_guide/wiring_ipmi_ab.png)

<div class="cap">Figure 4. Step 2, after IPMI-A is validated: the second adapter on IPMI-B.</div>

### 2.2 The power jumper: D4 to D6

The IPMC switches payload power with PWR_EN (D4) and reads the supply's answer on PGOOD (D6). The NUCLEO has no
payload supply, so one jumper wire gives the answer: PGOOD follows PWR_EN. The jumper is part of the required
bench wiring.

![Jumper from D4 to D6](images/usage_guide/jumper_d4_d6.png)

<div class="cap">Figure 5. The jumper joins CN9 pin 5 and CN9 pin 7 and passes over CN9 pin 6.</div>

<div class="warn"><strong>Do not connect D4 or D6 to GND.</strong> D4 is an output. D6 held low while power is on is a
payload power fault. Without the jumper D6 always reads "power good": the FRU then stays in state M6 after
<code>POWER OFF</code>, and <code>POWER ON</code> is refused until the board is reset.</div>

Check the jumper from the console:

```text
CLI> POWER OFF
event: power On -> Off
event: PGOOD cleared
Power: Off, PWR_EN off, no fault latched
CLI> FRU state: M4 FRU Active -> M6 FRU Deactivation In Progress
FRU state: M6 FRU Deactivation In Progress -> M1 FRU Inactive
POWER STATUS
Power: Off, PWR_EN off, no fault latched
PGOOD timeout: 1000 ms, power at boot: on, enable source: hardware
CLI> POWER ON
event: power Off -> PowerOnRequested
event: power PowerOnRequested -> On
event: PGOOD asserted
Power: On, PWR_EN on, no fault latched
CLI> FRU state: M1 FRU Inactive -> M4 FRU Active
POWER STATUS
Power: On, PWR_EN on, no fault latched
PGOOD timeout: 1000 ms, power at boot: on, enable source: hardware
```

### 2.3 Board jumpers and solder bridges

The board runs from the ST-LINK USB power with its default jumpers (UM1724 Chapter 6 and Section 7):

| Part | Setting | Effect |
|---|---|---|
| JP1 | off | the ST-LINK is not held in reset by a jumper |
| JP5 (PWR) | on U5V | the board takes power from the ST-LINK USB |
| JP6 (IDD) | on | the processor supply is connected |
| CN2, both jumpers | on | the on-board ST-LINK drives the processor (SWD, virtual COM port) |
| SB13, SB14 | on | PA2/PA3 (USART2, the console) connect to the ST-LINK virtual COM port |
| SB62, SB63 | off | PA2/PA3 stay off the D1/D0 header pins |

The firmware takes its clock from the ST-LINK MCO (8 MHz into OSC_IN, bypass) and falls back to the internal
HSI when the MCO does not start; the banner line `Clock source:` shows which one runs.

### 2.4 All connections

The owning code is
`crates/ipmc-nucleo-f401re/src/bsp/` and `src/drivers/board_pins.rs`. The table lists every pin the bench
uses, with the Arduino header pin and the ST morpho pin.

| Function | MCU pin | Arduino header | ST morpho | Bench use |
|---|---|---|---|---|
| IPMI-A SCL | PB8 | CN5-10 (D15) | CN10-3 | Aardvark SCL |
| IPMI-A SDA | PB9 | CN5-9 (D14) | CN10-5 | Aardvark SDA |
| IPMI-B SCL | PA8 | CN9-8 (D7) | CN10-23 | second Aardvark or the external Chassis Manager (section 2.6) |
| IPMI-B SDA | PB4 | CN9-6 (D5) | CN10-27 | as IPMI-B SCL |
| APP_UART TX | PB6 | CN5-3 (D10) | CN10-17 | adapter RX |
| APP_UART RX | PB7 | not on a header | CN7-21 | adapter TX |
| APP_UART CTS | PA11 | not on a header | CN10-14 | adapter RTS, only with `IPMC_APP_UART_FLOW true` |
| APP_UART RTS | PA12 | not on a header | CN10-12 | adapter CTS, only with `IPMC_APP_UART_FLOW true` |
| Console TX, RX | PA2, PA3 | not on D1/D0 (SB62, SB63 off) | CN10-35, CN10-37 | the ST-LINK virtual COM port, no wiring |
| GA0* to GA4* | PC0 to PC4 | CN8-6, CN8-5 for GA0*, GA1* | CN7-38, CN7-36, CN7-35, CN7-37, CN10-34 | unwired on the bench (section 2.5) |
| GAP* | PC5 | not on a header | CN10-6 | unwired on the bench |
| NVMRO | PC6 | not on a header | CN10-4 | unwired on the bench |
| BOOTLOADER | PC10 | not on a header | CN7-1 (3.3 V is on CN7-5) | open on the bench; a jumper to 3.3 V keeps the bootloader (section 11.5) |
| LED LD2 | PA5 | CN5-6 (D13) | CN10-11 | on-board LED |
| Ground | GND | CN6-6 | | Aardvark ground, adapter ground, fault jumpers |
| 3.3 V | +3V3 | CN6-4 | | external IPMB pull-ups when the Aardvark's are off |

The payload power and fault pins are claimed by the runtime. Only the D4 to D6 jumper of section 2.2 is needed on the bench; the fault inputs stay open:

| Signal | MCU pin | Arduino header | ST morpho | Direction and level | Unwired reads |
|---|---|---|---|---|---|
| PWR_EN | PB5 | CN9-5 (D4) | CN10-29 | output, high = payload power on | not applicable |
| PGOOD | PB10 | CN9-7 (D6) | CN10-25 | input with pull-up, high = supplies good; jumper to D4 | good, also while power is off |
| FAULT_N | PA10 | CN9-3 (D2) | CN10-33 | input with pull-up, low = fault | no fault |
| OVERTEMP_N | PC7 | CN5-2 (D9) | CN10-19 | input with pull-up, low = over-temperature | no fault |
| PAYLOAD_RESET_N | PA6 | CN5-5 (D12) | CN10-13 | input with pull-up, low = payload in reset | not in reset |
| PAYLOAD_RST_OUT_N | PA9 | CN5-1 (D8) | CN10-21 | open-drain output, low = reset the payload | released |

A fault is simulated by a jumper from a fault input (D2, D9 or D12) to GND (CN6-6). The four rails on A0 to A3 (PA0, PA1, PA4,
PB0) are unwired and run from the simulator (`IPMC_ADC_EXTERNAL_SOURCE` is `Source::Sim`), so the console
`SIM RAIL` command sets them (section 6).

### 2.5 Geographic address and NVMRO

The bare board has no backplane straps. `IPMB_GA_SOURCE` is `StrapSource::Forced` and `IPMB_GA_FORCED` is 1,
so the IPMC takes slot 1: hardware address 41h, IPMB address 82h (the Chassis Manager's `-t 0x82`). GAP is
generated for odd parity. With `StrapSource::FromPins` the firmware reads PC0 to PC5, and a bare board reads
GA = 0 with even parity, which is invalid. `IPMB_NVMRO_SOURCE` is `Forced` and `IPMB_NVMRO_FORCED` is `false`,
so FRU writes are allowed. The banner and `IPMB ADDR` print the raw pin levels, the decoded address and the
source in both cases.

### 2.6 The Chassis Manager: an Aardvark or an external ChMC

In a chassis, the Chassis Manager (ChMC) sends the IPMI requests and the IPMC answers them. On the bench one of two
things takes that role.

![The two Chassis Manager choices](images/usage_guide/chassis_manager_options.png)

<div class="cap">Figure 6. Choice 1 emulates the Chassis Manager. Choice 2 connects a real one to IPMI-A and IPMI-B.</div>

| | Choice 1: Aardvark | Choice 2: external Chassis Manager |
|---|---|---|
| What it is | a USB to I2C adapter; software on the PC plays the Chassis Manager | a chassis, or a Chassis Manager module on the bench |
| Buses | one adapter per bus: IPMI-A first, a second adapter for IPMI-B | IPMI-A and IPMI-B from the one unit |
| Use it for | first tests, single commands, the test suites of section 9 | tests against the Chassis Manager of the target system |
| Firmware change | none | none when it expects slot 1 (address 82h) |

<div style="page-break-after: always;"></div>

#### What the Aardvark is

![Total Phase Aardvark](images/usage_guide/aardvark.png)

<div class="cap">Figure 7. The Aardvark and its 10-pin connector. IronKernel drawing; photographs are on the maker's
product page.</div>

The Aardvark I2C/SPI Host Adapter is a small USB box made by Total Phase. One end goes to a USB port of the PC, the
other end is a ribbon cable with a 10-pin socket. It sends and receives on I2C as a master and as a slave, which is
what IPMB needs: the Chassis Manager writes a request, and the IPMC writes the answer back. The Aardvark does not know
IPMI. The PC software of section 9 builds every request and checks every answer.

| Item | Value |
|---|---|
| Maker and part number | Total Phase, **TP240141** |
| Bench unit | hardware 3.00, firmware 3.51, API 6.00 |
| I2C | master and slave, 1 kHz to 800 kHz; this bench uses 100 kHz |
| Signal level | 3.3 V, as the NUCLEO |
| Pull-ups | 2.2 k&Omega; on SCL and on SDA, switched by software |
| Connector | 2 x 5 socket, 2.54 mm pitch, on a 131 mm ribbon; the red edge is the pin 1 side |
| PC | Windows 7 or later, Linux, macOS; USB type B cable |

#### Where to buy one

| Source | Part number | Note |
|---|---|---|
| [Total Phase, the maker](https://www.totalphase.com/products/aardvark-i2cspi/) | TP240141 | listed at $375 and in stock on 12-15-2026 |
| [DigiKey](https://www.digikey.com/en/products/detail/totalphase/TP240141/28947869) | TP240141 | distributor, ships worldwide |
| [TME](https://www.tme.eu/en/details/tp240141/development-kits-others/total-phase/aardvark-i2c-spi-host-adapter/) | TP240141 | distributor in Europe |
| [10-pin split cable, Total Phase](https://www.totalphase.com/products/split-cable/) | TP240212 | optional, $30: one loose lead per pin; male-male jumper wires do the same job |

Buy one for IPMI-A. A second one is needed only to drive IPMI-B at the same time. Prices and stock change; check the
page before ordering.

<div style="page-break-after: always;"></div>

#### Connect the Aardvark

| Aardvark 10-pin header | Nucleo |
|---|---|
| pin 1, SCL | CN5-10 (D15, PB8) for IPMI-A, or CN9-8 (D7, PA8) for IPMI-B |
| pin 3, SDA | CN5-9 (D14, PB9) for IPMI-A, or CN9-6 (D5, PB4) for IPMI-B |
| pin 2, GND | CN6-6 |

1. Install the [Total Phase USB driver](https://www.totalphase.com/products/usb-drivers/) and the Python packages of
   section 3.2.
2. Plug the Aardvark into the PC and check that the PC sees it:

       tools\python-ipmi\.venv\Scripts\python.exe -c "import pyaardvark; a = pyaardvark.open(); print(a.hardware_revision, a.firmware_version)"

   Expected result: `3.00 3.51`, or the versions of your unit. An error means no driver or no adapter.
3. Connect the three wires of the table. Leave pins 4 and 6 open and keep target power off.
4. Send the first command of section 9.1.

The adapter's own pull-ups or 2.49 k&Omega; resistors from each line to +3V3 (CN6-4) replace the backplane's
pull-ups, never both. The firmware turns on the internal pull-ups (about 40 k&Omega;) of all four IPMB pins
(`IPMB_PULL_UPS true`, a bench deviation from Rule 9.2.3-2), so an unwired bus reads idle-high: IPMI-B starts without
a fault with nothing on it. They are too weak to be a bus's only pull-up.

The clock is 100 kHz (`IPMB_I2C_HZ`), the IPMB power-up speed. The `--aardvark-pullups` option of the Chassis Manager
emulator (default 1) and the python-ipmi options `enable_i2c_pullups` and `enable_target_power` set the adapter.

#### Connect an external Chassis Manager

1. Disconnect the Aardvark. One Chassis Manager at a time sends on a bus.
2. Wire IPMI-A: the Chassis Manager's IPMI-A SCL to D15, SDA to D14, ground to CN6-6. Connect no power wire.
3. Check the levels: the pull-ups of the Chassis Manager or its backplane must go to 3.3 V. If it has none, fit
   2.49 k&Omega; from each line to +3V3 (CN6-4).
4. Set the slot. The board is slot 1 (address 82h). For another slot, set `IPMB_GA_FORCED` in `defs.rs` to the slot
   number and flash again; the address is 80h + 2 x slot.
5. Start the Chassis Manager. It finds the IPMC, reads its FRU and SDR records and shows its sensors. On the console,
   `IPMB STATS` counts the requests.
6. When IPMI-A works, add IPMI-B: SCL to D7, SDA to D5, ground to CN6-7. Both buses are on in the default build.

| Setting in `defs.rs` | Default | When to change it |
|---|---|---|
| `IPMB_CM_ADDR8` | 0x20 | the Chassis Manager has another address; the IPMC sends its event messages there |
| `IPMC_EVENTS_AT_BOOT` | `false` | set `true` for event messages from power-up (Tier-2 and Tier-3); otherwise they start when the Chassis Manager sends Set Event Receiver |
| `IPMB_COMPLIANCE` | `NonStrict` | `Strict` follows VITA 46.11 as written: IPMI-B is silent until the Chassis Manager enables it with Set IPMB State |

To see what the Chassis Manager sends, use the capture of section 13; it needs no Aardvark. The results of section 17
come from a bench with an Aardvark. An external Chassis Manager was not part of that run.

Joining IPMI-A and IPMI-B with two jumpers (D15 to D7, D14 to D5) lets the board address itself across its two
peripherals. It removes the redundancy the firmware exists to exercise, so it is a test setup only.

### 2.7 The APP_UART leads

The application port runs at 3.3 V logic; PB6 and PB7 are 5 V tolerant inputs, but the IPMC drives 3.3 V, so
the adapter must be a 3.3 V part.

| Adapter | Nucleo |
|---|---|
| RX | CN5-3 (D10, PB6), APP_UART TX |
| TX | CN7-21 (PB7), APP_UART RX |
| GND | CN6-6 |

PB7 has the processor's internal pull-up (about 40 k&Omega;), so an open RX line reads idle. That pull-up is weak: on
the bench board, with no adapter connected, the port received its own transmission and counted it as line errors. The
port is therefore half duplex by default: it does not listen while it sends (section 8.2). With the default, eight
resets in a row counted no line error.

Good leads still matter, most of all for a firmware update over APP, where the bootloader listens and sends at the
same time:

- keep the TX, RX and ground leads short;
- run the ground wire beside the TX and RX wires (twisted with them, or one connector row with ground between
  the signals), so the return current of each signal has a close path;
- connect the adapter ground to CN6-6, not through the USB shield alone;
- keep the leads away from the IPMB wires and from the Aardvark cable.

The firmware counts what it loses. `SYS STATUS` prints `rx overflow`, `tx timeout`, `overrun` and
`line errors` for each UART, and a request that arrives damaged is answered `ERROR LINE_DAMAGED` (application
port) or `ERR LINE_DAMAGED` (bootloader) instead of running (section 16). The CLI port is the alternative for
an update when the APP leads cannot be improved (section 11).

<div style="page-break-after: always;"></div>

## 3. Software Setup

| Item | Needed for | How |
|---|---|---|
| Rust 1.99.1, GNU host toolchain | every build | `rustup` install; `rust-toolchain.toml` at the repository root names the version, the components and the targets `thumbv7em-none-eabihf` (firmware) and `x86_64-pc-windows-gnu` (host tools and the emulator), and rustup installs them on the first `cargo` command |
| `arm-none-eabi-objcopy` and `arm-none-eabi-size` on PATH | `gen.ps1 build` and `flash` (the script stops with `required tool not found on PATH` without them) | an Arm GNU toolchain install |
| Python 3.11 or later on PATH | `gen.ps1` (it reads `IPMC_CONSOLE_BAUD` with `python -I tools/defs.py`), the tools | python.org install |
| pyserial | `fwupdate.py`, `app_cli.py` | `pip install pyserial` |
| python-ipmi 0.6.1 and pyaardvark 0.8.1 in `tools/python-ipmi/.venv` | the bench Chassis Manager (`ipmitool.exe`), the Chassis Manager emulator, the conformance suite | see below |
| Total Phase USB driver | the Aardvark | [installer from Total Phase](https://www.totalphase.com/products/usb-drivers/) |
| OpenOCD and the WinUSB driver on the ST-LINK debug interface | `gen.ps1 flash -Swd` only | not installed on the bench; the drive copy is the flash path |

### 3.1 PATH and the execution policy

cargo is not on PATH in every shell. In Bash:

    export PATH="$HOME/.cargo/bin:$PATH"

In PowerShell:

    $env:Path = "$env:USERPROFILE\.cargo\bin;$env:Path"

`gen.ps1` adds the same directory for its own run. Script execution is disabled on this host, so every call of
`gen.ps1` carries the policy bypass:

    powershell -ExecutionPolicy Bypass -File crates/ipmc-nucleo-f401re/gen.ps1 build

The repository tools run with `python -I` (isolated mode), for example `python -I tools/dupcheck.py`.

### 3.2 The python-ipmi environment

    python -m venv tools\python-ipmi\.venv
    tools\python-ipmi\.venv\Scripts\python.exe -m pip install python-ipmi pyaardvark pyserial

The same interpreter runs the Chassis Manager emulator, the conformance suite and the application port client.
`tools/python-ipmi/README.md` describes the Aardvark interface of python-ipmi.

<div style="page-break-after: always;"></div>

## 4. Build and Flash

### 4.1 gen.ps1 build

    powershell -ExecutionPolicy Bypass -File crates/ipmc-nucleo-f401re/gen.ps1 build [-Eval] [-Field]

`build` runs these steps and stops on the first failure:

1. Builds the bootloader (`cargo build --profile boot --bin ipmc-boot`), writes `ipmc-boot.bin` and checks its
   size with `fwimage size` (a failure above 32 768 bytes, a warning above 24 576).
2. Builds the runtime (`cargo build --release --bin ipmc-nucleo-f401re`).
3. Cuts the runtime image (the bytes from 0x0800_C000), patches its length and SHA-256 digest into the header
   (`fwimage patch`), writes the patched ELF and runs the bootloader's own image check on the result
   (`fwimage check`).
4. Writes the Intel HEX file of the patched ELF and the board image (`fwimage combine`).
5. Lists each file with its size and runs `arm-none-eabi-size` on both ELFs.

The files are in `crates/ipmc-nucleo-f401re/target/thumbv7em-none-eabihf/release/`:

| File | Holds | Use |
|---|---|---|
| `ipmc-board.bin` | the bootloader at 0, FFh up to 0xC000 (the rest of sectors 0-1 and all of the FRU store), the runtime image | the drive copy: the whole flash |
| `ipmc-nucleo-f401re.hex` | the patched runtime in Intel HEX | the file for `LOAD` and `fwupdate.py update` |
| `ipmc-nucleo-f401re.elf` | the patched runtime ELF | SWD programming |
| `ipmc-nucleo-f401re.app.img` | the runtime bytes from 0x0800_C000 | an intermediate of the build and the input of `fwimage check` |
| `ipmc-boot.bin`, `ipmc-boot.elf` | the bootloader alone | size check, SWD with `-Bootloader` |

The build writes no runtime-only `.bin`. A `.bin` copied to the ST-LINK drive programs from 0x0800_0000, so a
runtime-only file would land on the bootloader.

| Switch | Effect | Files |
|---|---|---|
| none | the bench images: the boot countdown is `IPMC_BOOT_COUNTDOWN_BENCH` (3 s) | the names above |
| `-Field` | the field images: the countdown is `IPMC_BOOT_COUNTDOWN_FIELD` (0, no wait); the bootloader banner reads `(sectors 0-1, field)` and `INFO` prints `Build: field` | the names carry `-field` (`ipmc-board-field.bin`) |
| `-Eval` | the evaluation runtime, which stops the IPMB after a set time; it needs the private Tier-2/3 folder | the names carry `-eval` (`ipmc-board-eval.bin`); with `-Field`, `-eval-field` |

The Tier is set at the top of `crates/ipmc-defs/src/defs.rs`: `IPMC_TIER23`, `IPMC_TIER2` and `IPMC_TIER3` all
`true` (the default) build the Tier-3 runtime from the private sibling folder `..\IPMIRustFRU_Tier23` (the build
prints `Tier-2/3 extension built from <path>` and fails when the folder is missing); `IPMC_TIER3 false` builds
Tier-2; all three `false` build the public Tier-1 runtime. What the commercial build implements is in `Documentation/ipmc_software_spec.md` command chapter,
and how it is tested in `Documentation/ipmc_test_coverage.md`.

### 4.2 gen.ps1 flash

    powershell -ExecutionPolicy Bypass -File crates/ipmc-nucleo-f401re/gen.ps1 flash [-Eval] [-Field]

`flash` builds first, checks that the images are the ones this call just made, and then copies
`ipmc-board<suffix>.bin` to the volume labelled `NOD_F401RE` (`-VolumeLabel <pattern>` names another label).
The script waits 3 s for the ST-LINK to program, waits up to 10 s for the drive to return, stops with the text
of `FAIL.TXT` if the drive holds one, and otherwise prints
`Flash OK (drive copy done, drive present, no FAIL.TXT)`. Every failure exits non-zero with a message.

The drive copy writes everything: the bootloader (sectors 0-1), the runtime (sectors 3-7) and sector 2 as FFh.
It therefore erases the FRU store, so the unit's FRU image and its settings return to the built defaults of
`defs.rs` at the next start. A UART update (section 11) leaves the FRU store alone.

### 4.3 SWD

`flash -Swd` programs the patched runtime ELF with OpenOCD (`program <ELF> verify`, then reset) and covers
sectors 3 onward only, so the bootloader and the FRU store keep their content; `-Swd -Bootloader` programs the
bootloader ELF as well. SWD needs OpenOCD on PATH and the WinUSB driver on the ST-LINK debug interface, which
is not installed on the bench (it is bound with Zadig). Without the driver the script stops with `SWD: OpenOCD
found no ST-LINK probe it can open`; it never falls back to the drive copy. `-Drive` and `-Swd` together are
refused.

<div style="page-break-after: always;"></div>

## 5. First Start

Open COM4 at 115200 8N1 before the reset (or press the RESET button, B2), because the start-up lines go out
once. The bootloader runs first.

### 5.1 The bootloader trace

A start with a valid runtime and no request prints, on the console only:

![Boot text and banner on the live board](images/usage_guide/cli_boot.png)

<div class="cap">Figure 8. A restart on the live board: bootloader text, then the runtime banner.</div>

The `Send WAKEUP` line and the digits also go out on APP_UART. Each line means:

| Line | Meaning |
|---|---|
| `ipmc-boot v0.1.0 (sectors 0-1)` | the bootloader version; the field image adds `, field` |
| `Reset cause:` | the reset flag of the processor: `power-on`, `software reset`, `reset pin (button or debugger)`, `brown-out`, `independent watchdog`, `window watchdog`, `low-power management` or `unknown` |
| `Clock:` | printed only when the clock failed to start as designed (for example `PLL did not lock`); the boot goes on from the internal clock |
| `BOOTLOADER pin:` | `0`, or `1 (forced)` when PC10 reads high at reset: the bootloader stays |
| `Request:` | `none`, or `bootloader requested by the runtime firmware (console)` or `(app port)` after `DEBUG BOOTLOADER` or the APP `BOOTLOADER` command |
| `Runtime image:` | the header at 0x0800_C200: `found` with version, length and flags, or `missing`, `bad magic`, `bad header (format\|size\|vector address\|length)` or `bad vector table` |
| `Image check:` | the first 8 bytes of the SHA-256 computed over the runtime, `match` or `MISMATCH`, and the time; `not run` when the header check already failed |
| `Decision:` | `starting the runtime`, `countdown N s for WAKEUP on CLI or APP`, or `staying in the bootloader: <reason>, waiting for WAKEUP on CLI or APP` |
| `Starting the runtime firmware at 0x0800_C000` | the last line before the runtime starts |

The reasons of a stay are `BOOTLOADER pin`, `requested`, `no image`, `bad magic`, `bad header`,
`bad vector table` and `digest mismatch` (section 16 lists the action for each). The pin row is tested before
the request row, and a stay never counts down.

### 5.2 The countdown

With a valid image, no pin and no request, `IPMC_BOOT_COUNTDOWN` seconds decide the next step. The bench image
uses 3 and the field image 0. With 0 the runtime starts at once and the bootloader listens on no UART. With a
countdown the bootloader prints the `Send WAKEUP` line and one digit a second on both UARTs; a `WAKEUP` line
received on either UART inside the window answers `OK`, prints
`Decision:       staying in the bootloader: WAKEUP in countdown` and opens the session on that UART. When the
window ends, the runtime starts. Every second of countdown delays the first IPMB answer after a reset by that
second.

### 5.3 The runtime banner

The runtime prints the FRU log state, the banner and the prompt. Figure 8 shows both for the default Tier-3 bench build.

| Line | Meaning |
|---|---|
| `FRU log:` | what the FRU store held: `loaded record N (M damaged slots skipped)`, `no stored image, built image in use`, `erased the store sector at boot (no valid record)`, or `off` with the reason |
| `ipmc-nucleo-f401re v... (ipmc-core v...)` | the firmware and core library versions |
| `Image:` | the version, length and first 8 digest bytes read back from the header in flash; they equal the `Image check:` digest of the bootloader trace |
| `Last reset:` | the reset cause, as in the bootloader trace; `independent watchdog` after a hang, a panic or a processor fault |
| `Last fault:` | only when the previous run kept a fault: `HARDFAULT pc=0x0800C1A4`, `UNHANDLED IRQ -3` or `PANIC line 123 column 9` |
| `Clock source:`, `SYSCLK:` to `PCLK2` | the clock tree; a `Clock fault:` line appears when the clock start-up failed |
| `GA raw pins`, `GA value`, `HW address`, `IPMB address`, `GA parity` | the geographic address with its source (section 2.5); unwired pins read 1 |
| `NVMRO:` | `asserted` or `deasserted`, with the source |
| `Self test:` | the Get Self Test Results bytes; 55h 00h is no error |
| `BOOTLOADER pin:` | the PC10 level now |
| `App port:` | USART1 settings and `half duplex` or `full duplex` (section 8.2), or `off` when `IPMC_APP_UART_ENABLE` is false |

A build with event messages (the Tier-2/3 extension) and `IPMC_EVENTS_AT_BOOT` false (the bench default) also
prints `Events: off from start-up (defs.rs IPMC_EVENTS_AT_BOOT false)`; the Tier-1 build prints no events line.
With `IPMC_POWER_AT_BOOT` true the runtime asserts PWR_EN at start-up and the sensor trace prints the power
transition lines.

### 5.4 LED patterns

| Where | LD2 pattern | Meaning |
|---|---|---|
| bootloader, start path | off | the runtime starts at once; the LED pattern engine starts with the runtime |
| bootloader, countdown or waiting for `WAKEUP` or a command | 2 Hz blink (`IPMC_FWU_LED_WAIT_CHZ`) | the board is in the bootloader |
| bootloader, `LOAD` record mode | heartbeat, 10 Hz while records arrive | each accepted record triggers the activity rate for 200 ms |
| runtime, idle | heartbeat: one 100 ms pulse a second (`IPMC_LED_HEARTBEAT_CHZ`, `IPMC_LED_HEARTBEAT_ON_MS`) | the main loop runs |
| runtime, IPMB frames moving | 10 Hz blink (`IPMC_LED_ACTIVITY_CHZ`) for 200 ms (`IPMC_LED_ACTIVITY_HOLD_MS`) after each frame | IPMB traffic |
| either image, start-up failure | 5 Hz blink (`IPMC_FAULT_BLINK_CHZ`) | a UART or pin claim failed before the console existed; the board stops |

The console `LED ON`, `LED OFF`, `LED BLINK [HZ]` and `LED AUTO` commands override the runtime pattern.

<div style="page-break-after: always;"></div>

## 6. The Console

### 6.1 Connecting

Connect a terminal program to COM4 at 115200 8N1 (`IPMC_CONSOLE_BAUD`), with CR as the line end. The prompt is
`CLI> `. A line holds at most 128 characters (`IPMC_MENU_LINE_MAX`). One command line from PowerShell, without a
terminal, is

    powershell -ExecutionPolicy Bypass -File crates/ipmc-nucleo-f401re/gen.ps1 console -ComPort COM4 "sys status" "power status"

`console` opens COM4, sends each argument as a line, prints each reply (it waits until the console is quiet for
600 ms, at most 60 s and 131 072 bytes per reply) and closes the port.

![HELP on the live board](images/usage_guide/cli_help.png)

<div class="cap">Figure 9. <code>HELP</code> lists the eight groups.</div>

### 6.2 The command tree

Commands are not case sensitive. `HELP` or `?` lists the current level, a group name alone enters the group
(`CLI/sys> `), `UP` or `..` leaves it, and a full command such as `SYS STATUS` works from any level. `STATUS`
and `RESET` work at the top as aliases of `SYS STATUS` and `SYS RESET`.

| Group | Description |
|---|---|
| `SYS` | system status, reset and version |
| `LED` | LD2 control |
| `IPMB` | IPMB address and bus state |
| `SENSORS` | voltage rails, die temperature, inputs and Tier-1 readings |
| `POWER` | payload power enable |
| `SIM` | simulated sensor inputs |
| `FRU` | FRU image, its decoded areas, its fields and the flash log |
| `DEBUG` | test switches, the IPMB capture log and local IPMI requests |

The tree is the same in a Tier-1, Tier-2 and Tier-3 build. `DEBUG EVENTS` acts only in a build with event
messages (Tier-2 and Tier-3). Every command:

| Command | Does |
|---|---|
| `HELP`, `?` | lists the commands of the current level; `SYS HELP` lists one group |
| `SYS STATUS` | uptime, clocks, geographic address, LED, last reset cause and last fault, `Watchdog:` line (`on, 4000 ms`, `off (IPMC_WATCHDOG_ENABLE false)` or `not started`), UART counters, BOOTLOADER pin |
| `SYS VERSION` | firmware and core versions and the image header line |
| `SYS RESET` | prints `Resetting` and restarts the processor (a software reset: the bootloader runs again) |
| `POWER STATUS` | power state, PWR_EN, latched fault, PGOOD timeout, power at boot, enable source |
| `POWER ON` | asserts PWR_EN and waits up to `IPMC_PGOOD_TIMEOUT_MS` for PGOOD; refused while the FRU is in M6 or activation-locked |
| `POWER OFF` | releases PWR_EN and clears a latched fault |
| `POWER CLEAR` | clears a latched power fault |
| `FRU SHOW` | the common header and the board and product areas decoded, with checksums, and the MultiRecord area |
| `FRU FIELDS` | every unit field with its maximum length and current value |
| `FRU GET [FIELD]` | the current value of one field |
| `FRU SET [FIELD] {VALUE...}` | writes one field; saved to flash after `IPMC_FRU_PERSIST_DELAY_MS`; refused while NVMRO is asserted |
| `FRU STORE` | the flash log state: records, newest sequence, free bytes, pending write, next erase |
| `FRU DUMP {OFFSET} {COUNT}` | hex dump of the FRU image |
| `FRU RESTORE` | saves the built FRU image as a new record and puts it back |
| `IPMB ADDR` | geographic address, IPMB address, parity and NVMRO with their sources |
| `IPMB STATS`, `IPMB STATE` | per-bus counters; per-bus fitted, mode and enable state |
| `SENSORS SHOW`, `SENSORS SDR` | rails, temperature, inputs, FRU state and the Tier-1 readings; the Device SDR records |
| `SENSORS TRACE {OFF\|EVENTS\|ALL}` | console trace of sensor changes, or of changes and samples |
| `LED ON`, `LED OFF`, `LED BLINK [HZ]`, `LED AUTO`, `LED STATUS` | LD2 control; `AUTO` returns to the heartbeat |
| `SIM SHOW` | the source of every input group and the simulated values |
| `SIM RAIL {N} {MV}`, `SIM FAULT {NAME} {STATE}`, `SIM TEMP {DC}` | set the simulated rails, inputs and die temperature |
| `DEBUG STATUS` | debug switches, capture log use, event receiver, duplicate cache |
| `DEBUG LOG {ON\|OFF}` | the capture log of every IPMB frame; no argument shows its state |
| `DEBUG DUMP {CSV\|TRACE}` | prints the capture log (CSV by default); any key stops it |
| `DEBUG CLEAR` | empties the capture log |
| `DEBUG EVENTS {ON\|OFF}` | event messages on (receiver 20h) or off (receiver FFh) |
| `DEBUG CACHE {CLEAR}` | the duplicate cache entries; `CLEAR` empties it |
| `DEBUG TRACE {IPMI\|I2C} {ON\|OFF}` | console trace of requests and link lines, or one line per IPMB frame |
| `DEBUG IPMI [NETFN] [CMD] {DATA...}` | runs one IPMI request locally, as from 20h; nothing goes on the bus |
| `DEBUG INJECT [BUS] {BYTES...}` | hands a whole IPMB frame to the link as if received on bus A or B |
| `DEBUG BOOTLOADER {CONFIRM}` | restarts into the bootloader (section 11) |
| `DEBUG WATCHDOG {HANG\|PANIC} {CONFIRM}` | no argument: the `Watchdog:` line. `HANG CONFIRM` stops the main loop and `PANIC CONFIRM` panics; the watchdog resets the board within the period, and the next banner reads `Last reset:   independent watchdog` (and, after `PANIC`, `Last fault:   PANIC line ...`). Without `CONFIRM` the command prints what it does; with the watchdog off it answers `Error: the watchdog is not running` |

`FRU SET` and `FRU RESTORE` exist only while `IPMC_FRU_CONSOLE_WRITE` is true. The field names are
`BOARD_MFR`, `BOARD_PRODUCT`, `BOARD_SERIAL`, `BOARD_PART`, `BOARD_FILE_ID`, `MFG_DATE`, `PRODUCT_MFR`,
`PRODUCT_NAME`, `PRODUCT_PART`, `PRODUCT_VERSION`, `PRODUCT_SERIAL`, `ASSET_TAG` and `PRODUCT_FILE_ID`;
`MFG_DATE` takes `YYYY-MM-DD HH:MM` (UTC).

### 6.3 Example output

![Sensors on the live board](images/usage_guide/cli_sensors.png)

<div class="cap">Figure 10. <code>SENSORS SHOW</code>: the rails are simulated, VDDA and the die temperature are measured.</div>

Payload power with the D4 to D6 jumper fitted:

![Power commands](images/usage_guide/cli_power.png)

<div class="cap">Figure 11. <code>POWER OFF</code>, then <code>POWER ON</code>.</div>

A simulated supply fault, and its recovery:

```text
CLI> SIM RAIL 2 4200
event: rail 5V in range -> critical (4200 mV)
event: FRU Health good -> bad
event: FRU Voltage good -> bad
  2 5V             4200 mV (nominal 5000)
```

```text
CLI> SIM RAIL 2 5000
event: rail 5V critical -> in range (5000 mV)
event: FRU Health bad -> good
event: FRU Voltage bad -> good
  2 5V             5000 mV (nominal 5000)
```

The power states are `Off`, `PowerOnRequested`, `On` and `Fault`. A power-on refusal prints `Error:` and the
reason. `POWER ON`, `POWER OFF` and `POWER CLEAR` resample the sensors and print the new `Power:` line.

`DEBUG DUMP` prints one header line (`# IPMC capture:` with the firmware, version, IPMB address, uptime and
log statistics), a column line for CSV, one row per record and `# end of capture`. A paced job prints a few
rows per main-loop pass, so the IPMB link keeps running; a full log takes tens of seconds at 115200 baud.
`tools/capture/capture2pcap.py` turns a saved dump into a file Wireshark opens (`tools/capture/README.md`).

While payload power is on, `DEBUG BOOTLOADER` only warns:

    CLI> DEBUG BOOTLOADER
    Payload power is on and drops at the reset into the bootloader
    Send DEBUG BOOTLOADER CONFIRM to restart

`DEBUG BOOTLOADER CONFIRM` prints `Restarting into the bootloader` and `Payload power drops at the reset`, saves
an accepted FRU write, and resets. Any other argument is a usage error.

<div style="page-break-after: always;"></div>

## 7. FRU Command Line, Step by Step

This walk-through reads the FRU data, changes a serial number, checks that flash holds it and puts the built data
back. Type each command at the `CLI> ` prompt and press Enter.

### 7.1 Read the FRU data

![FRU SHOW on the live board](images/usage_guide/cli_fru_show.png)

<div class="cap">Figure 12. <code>FRU SHOW</code>: the decoded FRU image. Every checksum reads OK.</div>

**Expected:** `checksum OK` on the common header, the board area and the product area, and both checksums OK on
the MultiRecord entry. The MultiRecord entry holds the manufacturing date.

### 7.2 List the fields you can change

![FRU FIELDS on the live board](images/usage_guide/cli_fru_fields.png)

<div class="cap">Figure 13. <code>FRU FIELDS</code>: field name, longest value, present value.</div>

| Field | Longest value | Holds |
|---|---|---|
| `BOARD_MFR`, `PRODUCT_MFR` | 24 | manufacturer |
| `BOARD_PRODUCT`, `PRODUCT_NAME` | 32 | product name |
| `BOARD_SERIAL`, `PRODUCT_SERIAL` | 24 | serial number |
| `BOARD_PART`, `PRODUCT_PART` | 24 | part number |
| `PRODUCT_VERSION` | 16 | product version |
| `ASSET_TAG` | 24 | asset tag |
| `BOARD_FILE_ID`, `PRODUCT_FILE_ID` | 16 | FRU file identifier |
| `MFG_DATE` | `YYYY-MM-DD HH:MM` | manufacturing date and time, UTC |

### 7.3 Write a field and check it

![FRU SET on the live board](images/usage_guide/cli_fru_set.png)

<div class="cap">Figure 14. Write, read back, a refused value, and the state of the flash log.</div>

| Step | Type | Expected |
|---|---|---|
| 1 | `FRU GET BOARD_SERIAL` | the present value |
| 2 | `FRU SET BOARD_SERIAL DEMO-000123` | `OK: BOARD_SERIAL DEMO-000123; saved to flash after the save delay (FRU STORE)` |
| 3 | `FRU GET BOARD_SERIAL` | `DEMO-000123` |
| 4 | wait 1 s, then `FRU STORE` | `write pending no`, `failures 0`, and a newest sequence one higher than before |
| 5 | `FRU SET BOARD_SERIAL` with 25 characters | `Error: BOARD_SERIAL TooLong (maximum 24 bytes)`; nothing changes |
| 6 | `FRU SET MFG_DATE 2026-12-15 12:00` | `OK: MFG_DATE 2026-12-15 12:00; ...` |

`FRU SET ASSET_TAG` with no value clears the field.

### 7.4 Check that the value survives a restart

Type `SYS RESET`, wait for the prompt, then read the field:

```text
FRU GET BOARD_SERIAL
BOARD_SERIAL     DEMO-000123
```

### 7.5 Look at the bytes

`FRU DUMP {OFFSET} {COUNT}` prints the image as a Chassis Manager reads it. The serial number written above
starts at offset 2Ah:

```text
FRU DUMP 0 64
0000: 01 00 00 01 12 28 00 C4 01 11 00 00 00 00 CA 49
0010: 72 6F 6E 4B 65 72 6E 65 6C CF 56 50 58 20 54 69
0020: 65 72 2D 33 20 49 50 4D 43 CB 44 45 4D 4F 2D 30
0030: 30 30 31 32 33 CE 49 4B 2D 49 50 4D 43 2D 54 33
```

### 7.6 Put the built data back

```text
FRU RESTORE
Built image saved as a new log record and back in the store, self test rerun
CLI> FRU GET BOARD_SERIAL
BOARD_SERIAL     IK-T3-000001
CLI> FRU GET MFG_DATE
MFG_DATE         2026-10-23 00:00
```

`FRU RESTORE` replaces every field with the value built into the firmware. Write down the values you need first.

### 7.7 When a write is refused

| Answer | Cause | Action |
|---|---|---|
| `TooLong` | the value is longer than the field | shorten it; the message gives the limit |
| `NotAscii` | a character outside printable ASCII | use plain letters, digits and punctuation |
| `BadDate` | the date is not `YYYY-MM-DD HH:MM` or is out of range | correct the date |
| `Nvmro` | the write-protect strap NVMRO is asserted | deassert NVMRO; `IPMB ADDR` shows its state |

<div style="page-break-after: always;"></div>

## 8. The Application Port

This port needs a separate 3.3 V USB serial adapter. The 12-15-2026 bench has none, so the session below is an
example of a Tier-1 build and not a capture from that run.

The application port (APP_UART, USART1) is the link to the payload processor. It carries one ASCII request per
line and answers each with zero or more `KEY: value` data lines and one final line, `OK` or
`ERROR <CODE>: <sentence>`. The IPMC prints a one-line banner and the prompt `APP> `, echoes each request line
and prints the prompt after every answer. The protocol is in the module comment of `crates/ipmc-app/src/lib.rs`
and the client in `tools/app-port/README.md`. The port runs while `IPMC_APP_UART_ENABLE` is true and takes lines
of at most `IPMC_APP_LINE_MAX` (128) bytes. Every setting of the port is in
`crates/ipmc-app/src/appdefs.rs`.

The commands are `HELP`, `?`, `INFO`, `STATUS`, `FRU STATE`, `FRU FIELDS`, `FRU GET`, `FRU SET`, `FRU SAVE`,
`IPMI` and `BOOTLOADER`. `FRU SET` and `IPMI 0A 12` (Write FRU Data) answer `ERROR WRITE_DISABLED` when
`IPMC_APP_FRU_WRITE` is false.

### 8.1 A session

The client is `tools/app-port/app_cli.py`, run with the python-ipmi interpreter. With the adapter on COM5:

    tools\python-ipmi\.venv\Scripts\python.exe tools\app-port\app_cli.py --port COM5 INFO STATUS "FRU STATE" "FRU FIELDS"
    tools\python-ipmi\.venv\Scripts\python.exe tools\app-port\app_cli.py --port COM5 "FRU SET BOARD_SERIAL 00:11:22:33:44:55" "FRU GET BOARD_SERIAL" "FRU SAVE"
    tools\python-ipmi\.venv\Scripts\python.exe tools\app-port\app_cli.py --port COM5
    tools\python-ipmi\.venv\Scripts\python.exe tools\app-port\app_cli.py --port COM5 --raw

The first two forms send the requests and print the answers. The third opens an interactive prompt (`quit` or
Ctrl+Z leaves it). `--raw` is a terminal: every key goes to the port and Ctrl+] ends it. The other options are
`--baud` (default `IPMC_APP_UART_BAUD`), `--timeout` (seconds to wait for an answer line) and `--no-tags`.
Each request carries a tag (`#t5a31 STATUS`), which the IPMC repeats on the final line (`OK #t5a31`), so the
client skips an answer that belongs to another request. The exit status is 0 when every answer is `OK`, 1 for
an `ERROR` answer or no answer, and 2 for a request that is too long or holds a character that is not ASCII.

What the terminal shows for a session (an example; `>` is not printed):

    IPMC application port, ipmc-nucleo-f401re v0.1.0, Tier 1, protocol 2. Type HELP or ?.
    APP> STATUS
    IPMB_ADDRESS: 82h
    GA: 1
    FRU_STATE: M4 FRU Active
    PAYLOAD_POWER: on
    HEALTH: ok
    NVMRO: deasserted
    UPTIME: 0d 00:17:48
    OK
    APP> #a7 FRU SET BOARD_SERIAL 1234567890123456789012345
    ERROR #a7 TOO_LONG: BOARD_SERIAL is at most 24 characters
    APP> FRU SET BOARD_SERIAL 00:11:22:33:44:55
    BOARD_SERIAL: 00:11:22:33:44:55
    OK
    APP> IPMI 06 01
    CC: 00h
    DATA: 01 80 00 01 02 09 00 00 00 4B 49 00 00 00 00
    COMMAND: App Get Device ID
    OK

A payload processor follows five rules: send the request line, skip every line that starts with `APP> `,
collect the `KEY: value` lines, end the answer at the first line that is `OK`, starts with `OK ` or starts
with `ERROR `, and wait for the prompt `APP> ` before the next request. A line that the IPMC could not read (too long, a byte that is not printable ASCII, bytes lost
on the port) is answered `ERROR LINE_DAMAGED`, `BAD_CHAR` or `LINE_TOO_LONG` without a tag, and the client
prints it and ends the request in progress. `BOOTLOADER` restarts the board into the bootloader; while payload
power is on it answers `ERROR CONFIRM: payload power is on and drops at the reset; send BOOTLOADER CONFIRM`.

### 8.2 Half duplex and full duplex

`IPMC_APP_DUPLEX` in `crates/ipmc-app/src/appdefs.rs` selects how the port works. It acts on the application port
only. The console (CLI) and the bootloader are always full duplex.

| | `Duplex::Half`, the default | `Duplex::Full` |
|---|---|---|
| While the IPMC sends | the receiver is off; bytes that arrive are ignored | the receiver is on; bytes wait in a 256-byte buffer |
| Echo of a request | the whole line, after its line end | each letter as it arrives |
| A request sent during an answer | is lost and gets no answer | runs after the answer |
| RTS/CTS (`IPMC_APP_UART_FLOW`) | not available; the build stops | available |

Half duplex is the default because the port is a question-and-answer link, so nothing useful arrives while the IPMC
answers, and because a port that does not listen to itself cannot take its own signal for a request. After the last
character of the prompt the port listens again; wait 1 ms after `APP> ` before you send. In a terminal, the letters
you type appear when you press Enter.

Choose `Duplex::Full` when a payload processor drives the RX line at all times and you want letters echoed as they
are typed, RTS/CTS, or requests queued during an answer.

Tested on the live board on 12-15-2026 with no adapter: two requests were played into the RX pin back to back. Half
duplex ran the first and ignored the second, with no line error. Full duplex answered both and also counted line
errors from its own transmission.

<div style="page-break-after: always;"></div>

## 9. IPMB with the Bench Chassis Manager

This section uses the Aardvark, which emulates a Chassis Manager. With an external Chassis Manager, follow section 2.6
and send the same commands from its own software.

### 9.1 python-ipmi

python-ipmi, driven through the Aardvark, is the bench Chassis Manager and is independent of this code. The
prefix of every command is

    tools\python-ipmi\.venv\Scripts\ipmitool.exe -I aardvark -t 0x82

`-t 0x82` is the IPMB address of slot 1 (80h + 2 x GA with GA = 1). The Aardvark answers as the Chassis Manager
at 20h by default; `-o slave_address=0x10` makes it 10h, the address of the captured system.

| Check | Command | Answer on the bench build |
|---|---|---|
| Get Device ID | `raw 0x06 0x01` | `00 01 80 00 01 02 2d 00 00 00 4b 49 00 00 00 00` |
| the same, decoded | `bmc info` | Device ID 1, Firmware Revision 0.1, IPMI Version 2.0, Product ID 18763 (0x494b) |
| Get Self Test Results | `raw 0x06 0x04` | `00 55 00` |
| Get Device SDR Info | `raw 0x04 0x20` | `00 0e 01` (14 sensors) |
| SDR list | `sdr list` | the 8 VITA sensors (FRU State, IPMB Link, FRU Health, FRU Voltage, FRU Temperature, Payload Results, Payload Status, Payload Mode), the 6 analog sensors and the `IPMC` locator |
| Get FRU Inventory Area Info | `raw 0x0a 0x10 0x00` | `00 00 02 00` (512 bytes) |
| FRU read | `fru print` | the board and product areas with the `defs.rs` strings |
| Get VSO Capabilities | `raw 0x2c 0x00 0x03` | `00 03 02 11 00 22 00 00` |
| VITA address info | `vita addrinfo` | Hardware Address 0x41, IPMB-0 Address 0x82, FRU ID 0x00, Site ID 0x01 |

A non-zero completion code prints alone (a VITA command adds the VSO identifier `03`) and `ipmitool.exe` still
exits 0, so a script reads the printed bytes. Each process restarts the IPMB sequence number at 0. Wait more
than 3 s between two runs: the IPMC answers a repeated sequence number from its duplicate cache
(`IPMB_DUP_WINDOW_MS`, 3000 ms). The full command table with the VITA subcommands is in
`tools/python-ipmi/README.md`, and `python tools/board_test_report.py --com-port COM4` runs every bench check on a Tier-1 image and writes a
report.

### 9.2 Every command, with the answer of the live board

Each line was sent once over IPMI-A to the Tier-3 build. The first byte of an answer is the completion code; `00`
is success. A Tier-1 build answers the Tier-2 and Tier-3 rows with `c1`, unknown command. FRU hash, reservation
IDs, SEL contents and sensor bytes differ between boards and runs.

| Tier | Command | Request after the prefix of section 9.1 | Answer |
|---|---|---|---|
| 1 | Get Device ID | `raw 0x06 0x01` | `00 01 80 00 01 02 2d 00 00 00 4b 49 00 00 00 00` |
| 1 | Get Self Test Results | `raw 0x06 0x04` | `00 55 00` |
| 1 | Get Device SDR Info | `raw 0x04 0x20` | `00 0e 01` |
| 1 | Reserve Device SDR Repository | `raw 0x04 0x22` | `00 01 00` |
| 1 | Get Device SDR (record 0, header) | `raw 0x04 0x21 0x00 0x00 0x00 0x00 0x00 0x05` | `00 01 00 00 00 51 02 24` |
| 1 | Get Sensor Reading (FRU State) | `raw 0x04 0x2d 0x00` | `00 00 c0 10` |
| 1 | Get Sensor Reading (12V payload) | `raw 0x04 0x2d 0x09` | `00 96 40 c0` |
| 1 | Get FRU Inventory Area Info | `raw 0x0a 0x10 0x00` | `00 00 02 00` |
| 1 | Read FRU Data (first 8 bytes) | `raw 0x0a 0x11 0x00 0x00 0x00 0x08` | `00 08 01 00 00 01 12 28 00 c4` |
| 1 | Write FRU Data (byte 511, 00h) | `raw 0x0a 0x12 0x00 0xff 0x01 0x00` | `00 01` |
| 1 | Get VSO Capabilities | `raw 0x2c 0x00 0x03` | `00 03 02 11 00 22 00 00` |
| 1 | Set IPMB State (A local control, B no change) | `raw 0x2c 0x09 0x03 0x01 0xff` | `00 03` |
| 1 | Get Device Locator Record ID | `raw 0x2c 0x0d 0x03 0x00` | `00 03 0e 00` |
| 1 | Get FRU Address Info | `raw 0x2c 0x40 0x03` | `00 03 41 82 ff 00 01 00` |
| 2 | Get Event Receiver | `raw 0x04 0x01` | `00 ff 00` |
| 2 | Set Event Receiver (FFh, off) | `raw 0x04 0x00 0xff 0x00` | `00` |
| 2 | FRU Control Capabilities | `raw 0x2c 0x1e 0x03 0x00` | `00 03 11` |
| 3 | Get BMC Global Enables | `raw 0x06 0x2f` | `00 08` |
| 3 | Get Sensor Event Enable (sensor 0) | `raw 0x04 0x29 0x00` | `00 c0 73 00 00 00` |
| 3 | Set Sensor Event Enable (sensor 0, on) | `raw 0x04 0x28 0x00 0xc0` | `00` |
| 3 | Get SEL Info | `raw 0x0a 0x40` | `00 51 02 00 e0 03 00 00 00 00 ff ff ff ff 02` |
| 3 | Reserve SEL | `raw 0x0a 0x42` | `00 01 00` |
| 3 | Get SEL Entry (first) | `raw 0x0a 0x43 0x00 0x00 0x00 0x00 0x00 0xff` | `00 02 00 01 00 02 00 00 00 00 82 00 04 f0 00 6f a1 00 00` |
| 3 | Get SEL Time | `raw 0x0a 0x48` | `00 57 00 00 00` |
| 3 | Set SEL Time (694011E0h) | `raw 0x0a 0x49 0xe0 0x11 0x40 0x69` | `00` |
| 3 | Clear SEL (wrong reservation) | `raw 0x0a 0x47 0x00 0x00 0x43 0x4c 0x52 0x00` | `c5` |
| 3 | Get FRU State Policy Bits | `raw 0x2c 0x0b 0x03 0x00` | `00 03 02` |
| 3 | Set FRU State Policy Bits (mask 0, no change) | `raw 0x2c 0x0a 0x03 0x00 0x00 0x00` | `00 03` |
| 3 | Set FRU Activation (activate in M4) | `raw 0x2c 0x0c 0x03 0x00 0x01` | `00 03` |
| 3 | Get Mandatory Sensor Numbers | `raw 0x2c 0x44 0x03 0x00` | `00 03 00 02 03 04 05 06 ff 07` |
| 3 | Get FRU Hash | `raw 0x2c 0x45 0x03 0x00` | `00 03 f7 fa 25 af` |
| 3 | Get Payload Mode Capabilities | `raw 0x2c 0x46 0x03 0x00` | `00 03 03 00` |
| 3 | Set Payload Mode (mode 1) | `raw 0x2c 0x47 0x03 0x00 0x01` | `00 03` |
| 3 | Set Payload Mode (mode 0) | `raw 0x2c 0x47 0x03 0x00 0x00` | `00 03` |
| 3 | FRU Control (payload cold reset) | `raw 0x2c 0x04 0x03 0x00 0x00` | `00 03` |
| 1 | Unsupported command | `raw 0x06 0x08` | `c1` |
| 3 | Warm Reset | `raw 0x06 0x03` | `00` |
| 2 | Cold Reset | `raw 0x06 0x02` | `00` |

### 9.3 The Chassis Manager emulator

`tools/chassis-manager/` is a Chassis Manager written on python-ipmi. It discovers an IPMC, reads its FRU and
SDRs, polls its sensors, answers the IPMC's event messages and applies the VITA 46.11 requester rules (250 ms
response timeout, retries with the same sequence number, IPMI-A and IPMI-B alternation). The two transports
carry the same layer:

    tools\python-ipmi\.venv\Scripts\python.exe tools\chassis-manager\chassis_manager.py --transport aardvark --duration-s 10 --json board.json
    tools\python-ipmi\.venv\Scripts\python.exe tools\chassis-manager\chassis_manager.py --transport emu --duration-s 10 --json run.json

`--transport aardvark` talks to the board on IPMI-A; `--transport emu` talks to `ipmc-emu serve` (section 14).
The exit status is 0 when every check passed. On the live board the 20 s run ends with 14 checks passed and 0
failed, 368 requests, 0 retries and 0 timeouts. The options and the checks are in
`tools/chassis-manager/README.md`.

### 9.4 The conformance suite

`tools/conformance/` holds the Tier-1 bus conformance tests, written from the VITA 46.11 and IPMI texts only and
run through `adapter.py`, the one file that knows the transports (`tools/conformance/TRANSPORT.md`):

    tools\python-ipmi\.venv\Scripts\python.exe tools\conformance\run_conformance.py --transport aardvark --report tools\conformance\conformance_board.md
    tools\python-ipmi\.venv\Scripts\python.exe tools\conformance\run_conformance.py --transport emu --port 5470 --report tools\conformance\conformance_emu.md

`--transport emu` needs `ipmc-emu serve` running on the port. The reports list each requirement with its rule,
page and result. A failure is fixed in the IPMC, or disputed with a specification citation, and the test is
not edited to match the code.

<div style="page-break-after: always;"></div>

## 10. Firmware Update by Drive Copy, Local and Remote

The ST-LINK on the NUCLEO shows the processor's flash as a USB drive named `NOD_F401RE`. Copying a `.bin`
file to that drive programs it. No ST software is needed. The same copy works from another site when someone
can reach the PC the board is plugged into.

| Use this method | Use the UART update (section 11) |
|---|---|
| first installation on a new board | the board holds a working bootloader |
| the bootloader changes or is damaged | only the runtime changes |
| the saved FRU data may return to the built defaults | the saved FRU data must stay |

<div class="warn"><strong>The drive copy rewrites the whole flash image area: bootloader, FRU store and runtime.</strong>
Serial numbers and other values written with <code>FRU SET</code> are lost. Save the output of
<code>FRU FIELDS</code> first and enter the values again after the update. Payload power drops during the update.</div>

### 10.1 The files

| File | Copy it to the drive? |
|---|---|
| `ipmc-board.bin` | **Yes.** Bootloader and runtime in one image, programmed from 0x08000000 |
| `ipmc-nucleo-f401re.hex` | No. This is the file for the UART update |
| `ipmc-boot.bin`, `ipmc-nucleo-f401re.app.img` | No. Each is one part of the image and leaves the board without the other |

### 10.2 Update a board on this PC

1. Connect the board's USB connector CN1 to the PC. Both CN2 jumpers stay on.
2. Open the console and record what the board runs: `SYS VERSION`, then `FRU FIELDS`.
3. Copy `ipmc-board.bin` to the `NOD_F401RE` drive with File Explorer, or run the block below.
4. The LED beside the USB connector (LD1) flashes while the ST-LINK programs. The drive disappears and returns.
5. Open the drive. **No `FAIL.TXT` means the ST-LINK accepted the image.** If `FAIL.TXT` is there, read it and
   go to section 10.4.
6. Compare the `Image:` line of the new banner with the release (section 10.3, step 5).

```powershell
$bin   = 'C:\ipmc\ipmc-board.bin'
$drive = (Get-Volume | Where-Object FileSystemLabel -like 'NOD_F401RE*').DriveLetter + ':\'
Get-FileHash $bin -Algorithm SHA256          # compare with the value sent with the release
Copy-Item -LiteralPath $bin -Destination $drive
Start-Sleep -Seconds 10                      # programming, then the drive returns
if (Test-Path "${drive}FAIL.TXT") { Get-Content "${drive}FAIL.TXT" } else { 'no FAIL.TXT' }
```

**Expected result**, with the console open during the copy (the board is back in state M4 about 12 s after the copy starts):

```text
no FAIL.TXT
```

```text
ipmc-boot v0.1.0 (sectors 0-1)
Reset cause:    reset pin (button or debugger)
Image check:    SHA-256 d7a381527592764c match, 177 ms
Starting the runtime firmware at 0x0800_C000
FRU log: no stored image, built image in use
ipmc-nucleo-f401re v0.1.0 (ipmc-core v0.1.0)
Image:        v0.1.0, 144064 bytes, SHA-256 d7a381527592764c
Self test:    55h 00h (passed)
FRU state: M0 IPMC Inactive -> M1 FRU Inactive
FRU state: M1 FRU Inactive -> M4 FRU Active
```

The digest and the length belong to the build that was copied; another build prints other values.
`Image check: ... match` and the `Image:` digest prove that the runtime arrived complete. `FRU log: no stored image`
shows that the saved FRU data is gone, as the warning above says.

### 10.3 Update a board at another site

The board stays on its USB cable at the remote bench. Only the file and the commands travel.

| You have | Send the file with | Run the copy with |
|---|---|---|
| Remote Desktop to the bench PC | the session's clipboard or a mapped drive | PowerShell in the remote session |
| PowerShell remoting, already enabled by the PC's administrator | `Copy-Item -ToSession` | `Invoke-Command -Session` |
| A person at the bench | e-mail or a file share, with the SHA-256 value sent separately | section 10.2, done by that person |

1. **Agree on the time.** The board stops answering on IPMI for about 15 s and payload power drops.
2. **Save the old state.** In the remote console run `SYS VERSION`, `FRU FIELDS` and `DEBUG DUMP`, and keep the text.
3. **Send the file and check it there.** Compare `Get-FileHash` on the remote PC with the release value. Do not
   copy to the drive if they differ.
4. **Copy to a local folder first, then to the drive**, as in section 10.2. A network copy straight onto the
   ST-LINK drive can stop part way and leave the flash incomplete.
5. **Confirm the version.** Open the console and run `SYS VERSION`. The `Image:` digest must equal the one the
   release gives for the runtime.
6. **Check the function.** Run `SYS STATUS` (self test `55h 00h`), `IPMB STATE` and Get Device ID over IPMI-A.
7. **Enter the saved FRU values again** with `FRU SET`, then check with `FRU STORE` that the save is done.

With PowerShell remoting the sequence is:

```powershell
$s = New-PSSession -ComputerName BENCH-PC -Credential (Get-Credential)
Invoke-Command -Session $s { New-Item -ItemType Directory -Force C:\ipmc | Out-Null }
Copy-Item .\ipmc-board.bin -Destination C:\ipmc\ -ToSession $s
Invoke-Command -Session $s { (Get-FileHash C:\ipmc\ipmc-board.bin -Algorithm SHA256).Hash }
Invoke-Command -Session $s {
    $drive = (Get-Volume | Where-Object FileSystemLabel -like 'NOD_F401RE*').DriveLetter + ':\'
    Copy-Item -LiteralPath C:\ipmc\ipmc-board.bin -Destination $drive
    Start-Sleep -Seconds 10
    if (Test-Path "${drive}FAIL.TXT") { Get-Content "${drive}FAIL.TXT" } else { 'no FAIL.TXT' }
}
Remove-PSSession $s
```

`BENCH-PC` stands for the remote PC's name. The bench run covers the copy, the `FAIL.TXT` check and the digest
check on the PC that holds the board; the network step depends on the site and is not part of that run.

<div class="note"><strong>Keep a way back.</strong> Hold the previous <code>ipmc-board.bin</code> on the remote PC. The ST-LINK is
separate from the processor, so a bad image does not remove the drive: copy the previous file and the board
returns to the old version.</div>

### 10.4 If the copy fails

| What you see | Cause | Action |
|---|---|---|
| `FAIL.TXT` on the drive | the ST-LINK could not program the processor | read the text; check both CN2 jumpers; unplug and replug USB; copy again |
| No `NOD_F401RE` drive | no USB data connection, or mass storage is switched off in the ST-LINK | try a data cable; enable mass storage with ST's ST-LINK upgrade tool (RN0093) |
| No `FAIL.TXT`, but the bootloader prints `digest mismatch` | the runtime part of the copy is incomplete | copy again; the bootloader refuses to start a damaged runtime |
| No `FAIL.TXT` and no console text at all | the bootloader part of the copy is incomplete, or the wrong file was copied | copy `ipmc-board.bin` again, or program it with STM32CubeProgrammer |
| The copy fails again and again | a Windows drive-copy fault that ST staff describe in the ST community thread of section 18 | `robocopy C:\ipmc D:\ ipmc-board.bin /z`, or STM32CubeProgrammer |

The runtime's SHA-256 is checked at every start. The bootloader's own 32 KB are not covered by that check.

### 10.5 What ST says about this method

| ST document | What it covers here |
|---|---|
| UM1724 Rev 17, *STM32 Nucleo-64 boards (MB1136)*, section 7.4.3 | the USB mass-storage interface: copying a binary or hex file programs the flash |
| UM1724 Rev 17, sections 7.4.1 and 7.4.2 | the ST-LINK USB driver and the ST-LINK firmware upgrade |
| RN0093 Rev 40, *Firmware upgrade for ST-LINK* (STSW-LINK007), section 3.1 | the drive copy needs a stack pointer in RAM and a reset vector in flash at the start of the file; mass storage can be switched on and off |
| TN1235 Rev 7, *Overview of ST-LINK derivatives* | the ST-LINK/V2-1 on this board is debug port, drive and COM port in one USB device |
| UM2237, *STM32CubeProgrammer software description* | the alternative programming tool |

RN0093 Rev 40 also states that ST is removing drag-and-drop programming from ST-LINK firmware step by step after
the end of Mbed in July 2026. Do not upgrade the ST-LINK firmware of a remote board without checking its release
notes, because the drive copy is the remote update path.

<div style="page-break-after: always;"></div>

## 11. Firmware Update over a UART

`tools/fwupdate/fwupdate.py` updates the runtime through the bootloader over the console port (CLI) or the
application port (APP). It erases sectors 3-7, loads an Intel HEX file record by record, verifies the image and
starts it. The FRU store (sector 2) and the bootloader (sectors 0-1) stay. The file is
`ipmc-nucleo-f401re.hex` from the build (section 4.1).

### 11.1 The command line

    python tools/fwupdate/fwupdate.py --port COMx [--uart cli|app] [--baud N]
                       [--enter cli|app --enter-port COMy] [--confirm] [--field]
                       [--no-precheck] [--as-is] [--no-run] <action> [file.hex]

`--port` is required (COM4 is the CLI port of the bench PC; COM5 stands for an adapter on the APP port). `--uart cli|app` (default
`app`) names what the port is and picks the baud rate (`IPMC_CONSOLE_BAUD` or `IPMC_APP_UART_BAUD`, read from
`defs.rs` and `appdefs.rs`); `--baud N` overrides it. Every action sends `WAKEUP` every 0.2 s first, gives up after 60 s
(`--field` waits without limit), and prints when it sees the countdown line and when the `BOOT> ` prompt
arrives.

| Action | Does |
|---|---|
| `wakeup` | wakes the bootloader and stops |
| `info` | sends `INFO` and prints the answer |
| `verify` | sends `VERIFY` |
| `run` | sends `RUN` |
| `reset` | sends `RESET` |
| `help` | sends `HELP` |
| `erase-app` | `ERASE APP`, then `CONFIRM` (up to 20 s for the answer) |
| `erase-fru` | `ERASE FRU`, then `CONFIRM` |
| `update file.hex` | pre-check, erase APP, load, verify, run |

Examples:

    python tools/fwupdate/fwupdate.py --port COM5 info
    python tools/fwupdate/fwupdate.py --port COM4 --uart cli verify
    python tools/fwupdate/fwupdate.py --port COM5 update crates/ipmc-nucleo-f401re/target/thumbv7em-none-eabihf/release/ipmc-nucleo-f401re.hex
    python tools/fwupdate/fwupdate.py --port COM5 --enter app --enter-port COM5 update app.hex
    python tools/fwupdate/fwupdate.py --port COM4 --uart cli --enter cli --enter-port COM4 update app.hex

The exit codes are 0 for success, 1 for a refusal or an `ERR` answer, 2 for a usage error and 3 for a timeout.

### 11.2 Getting into the bootloader

| Way | When | What happens |
|---|---|---|
| `--enter cli` or `--enter app` | the runtime runs | the tool opens `--enter-port` at the baud rate of that runtime port, sends `DEBUG BOOTLOADER` (CLI) or `BOOTLOADER` (APP), prints the answer, closes the port and waits for the bootloader on `--port` |
| start the tool, then reset the board | the runtime runs | the tool sends `WAKEUP` every 0.2 s; the board's `Send WAKEUP` window lasts `IPMC_BOOT_COUNTDOWN_BENCH` (3 s) on the bench image |
| jumper on PC10 | any time (the field way, section 11.5) | the bootloader stays at every reset |
| nothing | the runtime fails the check | the bootloader stays and waits for `WAKEUP` without limit |

The reset drops payload power, so while PWR_EN is asserted the plain entry command only warns (the console
prints `Send DEBUG BOOTLOADER CONFIRM to restart`, the APP port answers `ERROR CONFIRM`) and does not restart.
`--confirm` sends the command with ` CONFIRM` appended from the start. Without it, the tool prints the answer,
asks `Payload power is on. Type CONFIRM to restart into the bootloader:` and sends the CONFIRM form when the
input is `CONFIRM` in any letter case; any other input, or the end of input, stops the run
(`refused: entry not confirmed`, exit 1). The console answers `Restarting into the bootloader` (and
`Payload power drops at the reset`); the APP port answers `BOOTLOADER: restarting` then `OK`.

### 11.3 What update does

1. Reads the file (Intel HEX record types 00, 01, 04 and 05; 02 and 03 are refused) and builds the memory
   image with FFh in the gaps.
2. Runs the pre-check, which refuses before anything is sent and names the rule: every byte inside
   0x0800C000..0x08080000; the header magic, format, size and length (a multiple of 4, 0x240 to 475136) and the
   vector table address; vector word 0 (8-byte aligned, in SRAM) and word 1 (odd, inside the code); and the
   SHA-256 recomputed with `hashlib` equal to the stored digest. It prints `pre-check passed`.
   `--no-precheck` skips it.
3. Sends `ERASE APP` and `CONFIRM`, then `LOAD`.
4. Sends the records one at a time, each answered before the next. By default the image is re-chunked into
   aligned 32-byte records with an 04 record at each 64 KB boundary, and an all-FFh chunk is skipped (the flash
   is erased); `--as-is` sends the file's own records. A progress line shows records, bytes and rate
   (`records 1200/4354  bytes 38400  1850 B/s`).
5. Sends the end record, then `VERIFY`, then `RUN` (not with `--no-run` or `--field`). The digest in the
   `OK VERIFY valid SHA-256 <hex>` answer must equal the digest in the image header of the file, otherwise the
   tool refuses (`VERIFY digest <got> differs from the file's <want>`); with `--as-is` or a file without a
   readable header the tool says it did not compare.
6. Prints `done in <seconds> s`.

An update of a 139 456-byte image (4 354 records) takes about 75 s over APP and about 40 s over
CLI at 115200 baud; the erase of sectors 3-7 takes about 3.5 s of that (the datasheet maximum is 8.5 s).

A CLI update on the live board:

```text
python tools/fwupdate/fwupdate.py --port COM4 --uart cli --enter cli --enter-port COM4 --confirm update ipmc-nucleo-f401re.hex

pre-check passed
Restarting into the bootloader
Payload power drops at the reset
bootloader prompt BOOT> received
Erase sectors 3-7 (runtime firmware)? Type CONFIRM
OK PENDING
OK ERASED APP 3483 ms
OK LOAD APP: send records
records 4503/4503  bytes 143962  3529 B/s
OK END 4499 records 143956 bytes, image valid
OK VERIFY valid SHA-256 d7a381527592764c1fde097d1b7771487b30e78df590ca021cb3219ea3d902eb 178 ms
OK RUN
done in 45.4 s
```

That run changes a Tier-1 runtime to the Tier-3 runtime. The stored serial number is still there afterwards, and so
are the stored product strings: `FRU GET PRODUCT_NAME` still reads `Tier-1 IPMC Reference`. After a change of Tier,
run `FRU RESTORE` to take the strings of the new build, then enter the unit's serial numbers again.

### 11.4 Refusals, timeouts and resends

| Tool output | Cause | Action |
|---|---|---|
| `refused: line N: ...` | the file is not a valid Intel HEX file, or holds a record type the loader does not take | rebuild with `gen.ps1 build`; use the `.hex` file, not the `.bin` |
| `refused: address ... is given twice`, `no end-of-file record`, `the file holds no data` | the file is damaged or cut | rebuild |
| `refused: header magic is ...`, `header format`, `image length`, `vector word`, `SHA-256 differs` | the file is not a patched runtime image | use `ipmc-nucleo-f401re.hex` (the patched ELF's file); `--no-precheck` skips the check but the bootloader refuses the same image at `VERIFY` |
| `record N: ERR FORMAT`, `ERR CHECKSUM`, `ERR LINE_TOO_LONG`, `ERR LINE_DAMAGED` | a record was damaged on the wire | the tool prints `record N: <answer>, sending it again` and resends up to 3 times; repeated damage points at the leads (section 2.7) or the baud rate |
| `record N: ERR ABORTED, LOAD again from record N` | a damaged leading `:` ended record mode; the erase stays in force and every earlier record is programmed | the tool sends `LOAD`, the last 04 record before N, then record N, and goes on, at most 3 times per update; the next one stops the run |
| `refused: record N: ERR NOT_ERASED` | a record covers bytes that are not erased | start again; `update` erases first |
| `refused: record N: ERR RANGE` | a record is outside 0x0800_C000..0x0807_FFFF | the file is not a runtime image |
| `refused: record N: ERR NVMRO` | NVMRO is asserted: the bootloader refuses every erase and program | deassert NVMRO |
| `refused: record N: ERR VERIFY` or `ERR FLASH ...` | the flash did not take the bytes | start again with `update`, which erases first |
| `refused: record N: ERR TIMEOUT` | no line for `IPMC_FWU_LOAD_IDLE_S` (30 s) ended record mode | start again |
| `timeout: no OK to WAKEUP in 60 s` | the bootloader is not running on that port | reset the board while the tool runs, or use `--enter`; check the port and `--uart` |
| `timeout: no answer` | a command or record got no answer within its time (2 s, 20 s for the erase) | check the leads and the port; run `info` |
| `refused: COMx: ...` | the port cannot be opened (missing, or another program holds it) | close the other program; check the port name |

### 11.5 Recovering a board that stays in the bootloader

A board that stays in the bootloader prints a `Decision:` reason on the console (section 5.1) and waits for
`WAKEUP` on CLI or APP without limit. `fwupdate.py --port COMx info` shows the same record plus the state of the
runtime image, and `verify` prints the computed and stored digests. Load a good runtime with
`update file.hex`, which erases first, so a runtime that was cut half-way is replaced. `ERASE APP` erases the
header sector first, so a power cut at any point of an update leaves an image that fails the check and the
board takes the update again.

For a unit in the field the BOOTLOADER pin keeps the processor in the bootloader whatever the image check
says. Fit a jumper from PC10 (CN7-1) to 3.3 V (CN7-5), power-cycle, then run

    python tools/fwupdate/fwupdate.py --port COM5 --field update app.hex

The tool prints `power-cycle the board now`, waits for the bootloader without limit, updates and verifies, then
prints `remove the BOOTLOADER jumper and power-cycle the board` and sends no `RUN`. Remove the jumper and
power-cycle. The field image has no countdown, so it starts at once.

If the bootloader itself is damaged (a bad bootloader flashed on the bench), the recovery is the drive copy of a
good `ipmc-board.bin`, or SWD with `ipmc-boot.elf` when the WinUSB driver is installed. Nothing in the firmware
sets readout protection or option-byte write protection.

<div style="page-break-after: always;"></div>

## 12. The Bootloader Session by Hand

Open a terminal on COM4 (CLI) or COM5 (APP) at 115200 8N1 before the reset, with CR as the line end. While the
bootloader waits, nothing is echoed and no line gets an answer on either port, so a payload processor that
sends its normal requests to a board in the bootloader sees silence. The first port to complete a `WAKEUP` line
(any letter case) answers `OK`, becomes the session port and carries every command until the next reset; the
other UART stops and stays silent. The console wins when both complete in the same pass.

![A bootloader session on the live board](images/usage_guide/cli_bootloader.png)

<div class="cap">Figure 15. The bootloader session: <code>WAKEUP</code>, <code>INFO</code>, <code>VERIFY</code>.</div>

    WAKEUP
    OK
    BOOT> HELP
    WAKEUP     open the session (answers OK)
    HELP       this table
    ?          this table
    INFO       start-up record, image check, port
    ERASE APP  erase sectors 3-7, the runtime firmware (then CONFIRM)
    ERASE FRU  erase sector 2, the FRU flash store (then CONFIRM)
    CONFIRM    run the pending erase
    LOAD       receive the runtime as Intel HEX records (after ERASE APP)
    VERIFY     check the runtime image
    RUN        start the runtime
    RESET      restart the processor
    OK
    BOOT>

The prompt is `BOOT> ` (`IPMC_BOOT_PROMPT`); the runtime prompts are `CLI> ` and `APP> `. Keywords are not case
sensitive and exact. Every command ends with one status line that starts with `OK` or `ERR`, so a tool tests
the first word.

| Command | Answer |
|---|---|
| `WAKEUP` | `OK` |
| `HELP`, `?` | the table, then `OK` |
| `INFO` | the start-up record (all 64 digits of the computed digest), `Stored digest:`, `Bootloader:`, `Build:`, `Port:`, `Port errors:`, `Erased:`, then `OK` |
| `ERASE APP` | `Erase sectors 3-7 (runtime firmware)? Type CONFIRM`, then `OK PENDING` |
| `ERASE FRU` | `Erase sector 2 (FRU flash store)? Type CONFIRM`, then `OK PENDING` |
| `CONFIRM` | runs the pending erase: `OK ERASED APP 3500 ms` (an example time), or `ERR FLASH <fault>` or `ERR NVMRO`; with nothing pending `ERR NOTHING_PENDING` |
| `LOAD` | `OK LOAD APP: send records`, then record mode; without an `ERASE APP` in this session `ERR NOT_ERASED erase APP first` |
| `VERIFY` | `OK VERIFY valid SHA-256 <64 hex> <ms> ms`, or `ERR IMAGE <reason> computed <64 hex> stored <64 hex>` |
| `RUN` | `OK RUN`, then the runtime starts; `ERR IMAGE <reason>` when the check fails |
| `RESET` | `OK RESET`, then a processor reset; the boot request is already cleared, so a valid image starts unless PC10 reads high |

Any other line after a pending erase, even an empty one, cancels it (`ERR CANCELLED`) and is not run. `ERASE`
alone, `ERASE` with a word other than `APP` or `FRU`, and a command with extra words answer `ERR ARGS <word>`;
a word that starts no command answers `ERR UNKNOWN <word>`.
`INFO` prints, for example:

    BOOT> INFO
    ipmc-boot v0.1.0 (sectors 0-1)
    Reset cause:    power-on
    BOOTLOADER pin: 0
    Request:        none
    Runtime image:  header at 0x0800_C200: missing
    Image check:    not run
    Stored digest:  none
    Decision:       staying in the bootloader: no image, waiting for WAKEUP on CLI or APP
    Bootloader:     ipmc-boot v0.1.0
    Build:          bench
    Port:           CLI 115200 8N1 RTS/CTS off
    Port errors:    overrun 0, line 0, rx overflow 0, tx timeout 0
    Erased:         FRU
    OK

`LOAD` receives one Intel HEX record per line. A line that starts with `:` is a record and is answered `OK` or
`ERR <code>` before the next is sent; in record mode the bootloader echoes nothing and prints no prompt. The
checks, in order, are the form (`FORMAT`), the checksum (`CHECKSUM`), the type (`TYPE`: 00, 01, 04 and 05 are
accepted), the 64 KB wrap (`WRAP`), the range 0x0800_C000..0x0807_FFFF (`RANGE`), the erased check
(`NOT_ERASED`), and the program with a read-back (`VERIFY`, or `FLASH <fault>`). A record error leaves the
loader unchanged, so the same record can be sent again. The end-of-file record runs the image check and
answers `OK END <n> records <bytes> bytes, image valid` or `ERR IMAGE <reason>`, and the prompt returns. A line
that does not start with `:` ends record mode with `ERR ABORTED` and is not run; 30 s without a line ends it
with `ERR TIMEOUT`. Pasting a whole file into a terminal programs nothing reliable, because the answers are not
waited for: the tool does the stop-and-wait pacing.

### 12.1 Error codes

| Code | Meaning |
|---|---|
| `FORMAT` | the record line is not `:` plus hex digits of the length its count field states |
| `CHECKSUM` | the record bytes do not sum to 0 modulo 256 |
| `TYPE` | a record type the loader refuses (02, 03 and others) |
| `WRAP` | the record crosses a 64 KB boundary |
| `RANGE` | the record is outside sectors 3-7 |
| `NOT_ERASED` | a target byte is not FFh; `NOT_ERASED erase APP first` is `LOAD` without an `ERASE APP` |
| `VERIFY` | the read-back differs from what was programmed |
| `FLASH <fault>` | the flash controller reported the named fault; start again with an erase |
| `NVMRO` | NVMRO is asserted and the bootloader refuses every erase and program |
| `LINE_TOO_LONG` | the line is longer than `IPMC_MENU_LINE_MAX` |
| `LINE_DAMAGED` | the port lost or damaged bytes (overrun, ring overflow, line error); the line was dropped and a pending erase is cancelled |
| `ABORTED` | a line without a leading `:` ended record mode |
| `TIMEOUT` | no line for `IPMC_FWU_LOAD_IDLE_S` seconds in record mode |
| `CANCELLED` | another line followed `ERASE` |
| `NOTHING_PENDING` | `CONFIRM` without an `ERASE` |
| `IMAGE <reason>` | the image check failed: `missing`, `bad magic`, `bad header`, `bad vector table` or `digest mismatch` |
| `UNKNOWN <word>`, `ARGS <word>` | no such command; a known command with other words than its row has |

<div style="page-break-after: always;"></div>

## 13. Debugging and Support Captures

The firmware keeps a capture log of every IPMB frame and trace line in RAM. A few console commands turn it into
a text file that IronKernel can replay and open in Wireshark.

### 13.1 The debug commands

![DEBUG HELP on the live board](images/usage_guide/cli_debug_help.png)

<div class="cap">Figure 16. <code>DEBUG HELP</code> on the live board.</div>

| Command | Use it to | Changes the board? |
|---|---|---|
| `DEBUG STATUS` | see the trace switches, the log fill level, the event receiver and the duplicate cache | no |
| `DEBUG LOG` | see whether the capture log runs, its size, records and overwritten count | no |
| `DEBUG LOG ON`, `DEBUG LOG OFF` | start or stop recording; it is on at start-up | the log switch |
| `DEBUG CLEAR` | empty the log just before you reproduce a problem | erases the log |
| `DEBUG DUMP` | print the log as CSV, the form to send | no |
| `DEBUG DUMP TRACE` | print the log as readable lines | no |
| `DEBUG TRACE IPMI ON`, `OFF` | print each request, link and event line as it happens | console output only |
| `DEBUG TRACE I2C ON`, `OFF` | print every IPMB frame with its bytes as it happens | console output only |
| `DEBUG EVENTS ON`, `OFF` | send event messages to the Chassis Manager at 20h, or stop them | the event receiver |
| `DEBUG IPMI [NETFN] [CMD] {DATA}` | run one IPMI request inside the IPMC, with no bus involved | depends on the request |
| `DEBUG INJECT [A or B] {BYTES}` | hand a complete frame to the link as if it came from the bus | depends on the request |
| `DEBUG CACHE`, `DEBUG CACHE CLEAR` | list or empty the cache that answers repeated requests | `CLEAR` empties it |
| `DEBUG WATCHDOG` | see the watchdog state | no |
| `DEBUG WATCHDOG HANG CONFIRM`, `PANIC CONFIRM` | test the watchdog reset | **resets the board** |
| `DEBUG BOOTLOADER CONFIRM` | restart into the bootloader for an update | **resets the board, payload power drops** |

These commands outside the group belong in a support capture: `SYS STATUS`, `SYS VERSION`, `IPMB ADDR`,
`IPMB STATE`, `IPMB STATS`, `SENSORS SHOW`, `SENSORS SDR`, `POWER STATUS`, `FRU SHOW` and `FRU STORE`.

### 13.2 Find out which part fails

| Step | Command | If it works | If it fails |
|---|---|---|---|
| 1 | `SYS STATUS` | the firmware runs | section 16, "No console output" |
| 2 | `DEBUG IPMI 06 01` | the command handler answers; look at the bus next | send a capture: the fault is inside the IPMC |
| 3 | `IPMB STATE` | the bus is fitted and enabled | check the build settings (section 15) |
| 4 | `DEBUG TRACE I2C ON`, then one request from the adapter | an `IN` line and an `OUT` line appear | no `IN` line: check SCL, SDA, GND, pull-ups and the address |
| 5 | `IPMB STATS` | `rx ok` and `tx ok` count up together | `chk1`, `chk2`, `addr-nack` or `scl-low` counts name the fault |

Step 2 on the live board, Get Device ID with no bus involved:

```text
DEBUG IPMI 06 01
-> CC 00h, 15 bytes: 01 80 00 01 02 2D 00 00 00 4B 49 00 00 00 00 (App Get Device ID)
CLI> DEBUG IPMI 06 04
-> CC 00h, 2 bytes: 55 00 (App Get Self Test Results)
CLI> DEBUG IPMI 2C 00 03
-> CC 00h, 7 bytes: 03 02 11 00 22 00 00 (Group Ext Get VSO Capabilities)
```

Step 4 shows each frame with its time, bus, direction, addresses and bytes. Here the frame is injected and no
Chassis Manager is listening at 20h, so the answer is marked `addr-nack`:

```text
DEBUG TRACE I2C ON
IPMI console:    trace on
I2C trace:       on
CLI> DEBUG INJECT A 82 18 66 20 0C 01 D3
#41     7.940  IPMB-A  IN   20h -> 82h  App Req       Get Device ID          seq 03h inject   | 82 18 66 20 0C 01 D3
OK: 7 bytes handed to the link as received on IPMB-A
CLI> FN(06h) CMD(01h) Get Device ID -> CC 00h, 15 bytes
#43     7.941  IPMB-A  OUT  82h -> 20h  App Rsp       Get Device ID          seq 03h CC 00h addr-nack | 20 1C C4 82 0C 01 00 01 80 00 01 02 2D 00 00 00 4B 49 00 00 00 00 2C
IPMB-A response to 20h seq 03h not delivered, address 20h not acknowledged: no device answers at 20h; dropped after 0 resends
```

Switch the live trace off again with `DEBUG TRACE I2C OFF`.

### 13.3 Make a capture for IronKernel

1. **Start a log file in the terminal** before typing anything. PuTTY: *Session, Logging, All session output*.
   Tera Term: *File, Log*. Set 115200 8N1.
2. **Record the board.** Type these one at a time and let each finish:

```text
SYS VERSION
SYS STATUS
IPMB ADDR
IPMB STATE
IPMB STATS
SENSORS SHOW
POWER STATUS
FRU SHOW
FRU STORE
DEBUG STATUS
```

3. **Empty the log and make sure it runs:** `DEBUG CLEAR`, then `DEBUG LOG ON`.
4. **Reproduce the problem.** Note the clock time and what the Chassis Manager did. Do not reset the board: the
   log is in RAM and a reset loses it.
5. **Print the log:** `DEBUG DUMP`. Wait for the line `# end of capture`. A full log takes tens of seconds, and
   any key stops it.
6. **Run `IPMB STATS` again**, so the counters before and after can be compared.
7. **Stop the terminal log** and check that the file holds both `# IPMC capture:` and `# end of capture`.

![A capture printed on the live board](images/usage_guide/cli_debug_dump.png)

<div class="cap">Figure 17. <code>DEBUG DUMP TRACE</code> on the live board.</div>

The log holds 8191 bytes, about 240 records of normal traffic. When it is full the oldest records are dropped,
and the header line says how many (`overwritten`). For a problem that takes longer to appear, leave
`DEBUG TRACE I2C ON` with the terminal log running, so every frame goes to the file as it happens.

### 13.4 After a reset or a crash

Keep the terminal log running through the restart. The start-up text tells why the board reset:

| Line | Meaning |
|---|---|
| `Last reset:   software reset` | `SYS RESET`, a reset command or an update |
| `Last reset:   independent watchdog` | the firmware stopped and the watchdog restarted it |
| `Last fault:   PANIC line ...` or `HARDFAULT pc=...` | the place of the fault; always send this line |
| `Image check: ... MISMATCH` | the runtime in flash is damaged; update it (section 10 or 11) |

### 13.5 What to send

Send the files to [support@ironkernel.com](mailto:support@ironkernel.com) with this information:

| Item | Example |
|---|---|
| The terminal log as a `.txt` file | `board_sn1234_capture.txt` |
| What you expected and what happened | "Read FRU Data answers C9h at offset 1F0h" |
| The time of the problem, and whether it repeats | "15:42:10, every time" |
| The wiring | IPMI-A only, or IPMI-A and IPMI-B; adapter or Chassis Manager model; pull-up values |
| Whether the D4 to D6 jumper is fitted, or the real power supply connected | jumper fitted |
| Changes made in `defs.rs` or `appdefs.rs` | none, or the list |

<div class="warn"><strong>Check the file before you send it.</strong> <code>FRU SHOW</code> and captured FRU traffic contain the serial
numbers, part numbers and names stored in the module. Remove anything your site does not allow to leave.</div>

### 13.6 Open a capture yourself

```powershell
python -I tools\capture\capture2pcap.py capture.txt -o capture          # capture.pcap for Wireshark
python -I tools\capture\capture2pcap.py capture.txt -o capture --csv    # and capture.csv for a spreadsheet
```

The tool reads only the lines between `# IPMC capture:` and `# end of capture`, so the whole terminal log can be
given to it. In Wireshark each frame is one packet, stamped with the board's time.

A dump of the 12-15-2026 session with the Chassis Manager starts like this and converts to 266 packets:

```text
# IPMC capture: ipmc-nucleo-f401re v0.1.0, ipmc-core v0.1.0, IPMB address 82h, Tier 3, uptime 46179 ms, 266 records, 413 overwritten
rec,time_ms,type,bus,dir,status,len,summary,bytes
413,38611,FRAME,A,OUT,ok,26,"82h->20h S/E Rsp Get Device SDR seq 1Eh CC 00h",20 14 CC 82 78 21 00 0E 00 55 46 80 F6 00 00 00 00 00 00 CD 49 50 4D 43 2
414,38621,FRAME,A,IN,rx,13,"20h->82h S/E Req Get Device SDR seq 1Fh",82 10 6E 20 7C 21 01 00 0D 00 35 08 F8
415,38622,TEXT,,,,,"FN(04h) CMD(21h) Get Device SDR -> CC 00h, 10 bytes",
416,38624,FRAME,A,OUT,ok,18,"82h->20h S/E Rsp Get Device SDR seq 1Fh CC 00h",20 14 CC 82 7C 21 00 0E 00 44 69 65 20 54 65 6D 70 0B
417,38636,FRAME,A,IN,rx,13,"20h->82h S/E Req Get Device SDR seq 20h",82 10 6E 20 80 21 01 00 0E 00 00 05 2B
...
# end of capture
```

<div style="page-break-after: always;"></div>

## 14. The Emulator on x86

`crates/ipmc-emu` is a host program that calls the same IPMI crates as the firmware. It feeds IPMB frames in,
collects the frames out and compares them, with no board. Run it from the repository root; the PATH note of
section 3.1 applies.

| Command | Does |
|---|---|
| `cargo run -p ipmc-emu -- replay local_only/vectors/sbc_ab.vec [options]` | replays the recorded Chassis Manager traffic against the IPMC code and reports the comparison |
| `cargo run -p ipmc-emu -- sdr` | prints the Device SDR repository, one line per record: the record ID and the record bytes in hex |
| `cargo run -p ipmc-emu -- serve [options]` | runs the board in real time behind a line protocol on a TCP port, for the Chassis Manager emulator and the conformance suite |

The options of `replay` are `--b-fitted 0|1` (IPMI-B is built in), `--b-enabled 0|1` (IPMI-B starts enabled;
needs `--b-fitted 1`), `--policy alternate|arrival` (the response bus policy; default from `IPMB_COMPLIANCE`), `--b-power-up strict|nonstrict` (IPMI-B before the first Set IPMB State that sets it: `strict` drops its frames, `nonstrict` answers requests on IPMI-B; default from `IPMB_COMPLIANCE`), `--fail-every N` (report every
Nth transmission failed), `--trace` (print every frame and trace line) and `--quiet` (a one-line summary). The
options of `serve` are `--port N` (TCP port on 127.0.0.1, default `IPMC_EMU_PORT`, 5470; 0 picks a free port),
`--b-fitted 0|1`, `--policy`, `--b-power-up` and `--trace`. One client at a time connects, and a new client starts a fresh
board. The exit status is 0 for a pass, 1 for a replay that did not pass or a broken SDR chain, and 2 for a
usage or file error.

The recorded traffic file `local_only/vectors/sbc_ab.vec` is local only; a fresh clone does not have it, and the capture
tests skip with a message. For the Tier-1 build

    cargo run -q -p ipmc-emu -- replay local_only/vectors/sbc_ab.vec --b-fitted 1 --b-enabled 1 --policy alternate --quiet

reports `match=44 same_cc=61 cc_diff=115 not_implemented=89`. The Chassis Manager emulator and the conformance
suite connect to `serve` (section 9):

    cargo run -q -p ipmc-emu -- serve --b-fitted 1
    tools\python-ipmi\.venv\Scripts\python.exe tools\chassis-manager\chassis_manager.py --transport emu --duration-s 10

<div style="page-break-after: always;"></div>

## 15. Configuration

`crates/ipmc-defs/src/defs.rs` is the build configuration. The settings of the application port, all named
`IPMC_APP_...`, are in `crates/ipmc-app/src/appdefs.rs`, in the same format. Both are plain Rust: one
`pub const NAME: T = value;` per tunable, with its real type and a `///` comment that states the unit and the
accepted range. To change a value:

1. Edit the value in `defs.rs` or `appdefs.rs`. Keep the type; a value outside the range written beside it stops the build at
   the define it names (the guards are in `crates/ipmc-defs/src/lib.rs`).
2. Run `gen.ps1 build`, then `gen.ps1 flash`. A UART update (section 11) takes the new runtime with the new
   values and leaves the FRU store alone; a change that the bootloader reads (`IPMC_BOOT_PROMPT`,
   `IPMC_BOOT_COUNTDOWN_BENCH`, `IPMC_BOOT_COUNTDOWN_FIELD`, the UART baud rates and names) needs the drive
   copy, which rewrites the bootloader too.
3. After a temporary change for a test, put the file back byte for byte and flash again, so the board ends
   with the default `defs.rs` and `appdefs.rs`.

`IPMC_BOOT_COUNTDOWN` is derived (the field value in a `-Field` build, the bench value otherwise) and is not
edited. `gen.ps1 console` and `fwupdate.py` read the baud rates from these files themselves, so they follow a
changed baud rate. The Tier-2/3 tunables are in the private folder's `defs_tier23.rs`.

The defines a bench engineer changes, with the defaults:

| Define | Default | Effect |
|---|---|---|
| `IPMB_GA_SOURCE`, `IPMB_GA_FORCED` | `Forced`, 0x01 | where the geographic address comes from, and its value for a bare board (slot 1, IPMB 82h) |
| `IPMB_NVMRO_SOURCE`, `IPMB_NVMRO_FORCED` | `Forced`, `false` | the NVMRO strap source and level; `true` write-protects the FRU and the bootloader erases |
| `IPMB_BUS_A_ENABLE`, `IPMB_BUS_B_ENABLE` | `true`, `true` | IPMI-A must be true; `IPMB_BUS_B_ENABLE false` leaves the IPMI-B pins parked |
| `IPMB_PULL_UPS` | `true` | internal pull-ups on the four IPMB pins (bench deviation from Rule 9.2.3-2); `false` for a module in a chassis |
| `IPMB_COMPLIANCE` | `IpmbCompliance::NonStrict` | `NonStrict`: a request on IPMI-B before the first Set IPMB State that sets IPMI-B is answered on IPMI-B, and every response goes back on the bus of its request. `Strict`: VITA 46.11 as written, IPMI-B ignores every frame until a Set IPMB State enables it (Rules 4.1.1-4, 4.1.8-1) and responses alternate between the buses (Rule 4.1.1-6) |
| `IPMB_MASTER_MODE` | `BitBang` | the IPMB master method: `BitBang` or `Hardware` |
| `IPMB_CM_ADDR8` | 0x20 | the Chassis Manager address the IPMC sends events to |
| `IPMC_CONSOLE_BAUD` | 115200 | console baud rate, 8N1 |
| `IPMC_APP_UART_ENABLE`, `IPMC_APP_UART_BAUD`, `IPMC_APP_UART_FLOW` | `true`, 115200, `false` | the application port, its baud rate and RTS/CTS on PA12/PA11 (`appdefs.rs`) |
| `IPMC_APP_DUPLEX` | `Duplex::Half` | the application port does not listen while it sends; `Duplex::Full` listens all the time (`appdefs.rs`, section 8.2) |
| `IPMC_BOOT_COUNTDOWN_BENCH`, `IPMC_BOOT_COUNTDOWN_FIELD` | 3, 0 | seconds a valid runtime waits for `WAKEUP`, bench and field images (0..=30) |
| `IPMC_FWU_LOAD_IDLE_S` | 30 | idle seconds that end `LOAD` record mode |
| `IPMC_POWER_AT_BOOT`, `IPMC_PGOOD_TIMEOUT_MS` | `true`, 1000 | request payload power at start-up; the longest wait for PGOOD |
| `IPMC_ADC_EXTERNAL_SOURCE`, `IPMC_FAULT_SOURCE`, `IPMC_POWER_SOURCE` | `Sim`, `Hw`, `Hw` | whether the rails are simulated, and whether the fault pins and PWR_EN are real |
| `IPMC_SENSOR_TRACE` | `Events` | sensor console trace: `Off`, `Events` or `All` |
| `IPMC_EVENTS_AT_BOOT` | `false` | the Tier-2/3 event generator at start-up; no effect in a Tier-1 build |
| `IPMC_LOG_AT_BOOT`, `IPMC_I2C_TRACE_AT_BOOT`, `IPMC_IPMI_TRACE` | `true`, `false`, `true` | the capture log, the per-frame console trace and the request trace at start-up |
| `IPMC_FRU_PERSIST`, `IPMC_FRU_PERSIST_DELAY_MS` | `true`, 1000 | keep the FRU image in the flash log; the delay after the last write before it saves |
| `IPMC_FRU_CONSOLE_WRITE`, `IPMC_APP_FRU_WRITE` | `true`, `true` | allow `FRU SET` and `FRU RESTORE` on the console, and `FRU SET` and Write FRU Data on the application port |
| `IPMC_FRU_BOARD_SERIAL`, `IPMC_FRU_PRODUCT_SERIAL`, and the other `IPMC_FRU_*` strings | neutral test strings; the board product name, serial and part number and the product name, part number and serial carry the Tier (`IPMC_FRU_BOARD_PRODUCT_T1`, `_T2`, `_T3` and so on), and the build selects the variant of its `IPMC_TIER` | the built FRU contents (printable ASCII, at most 63 bytes, within the `_MAX` of each field); the Tier-1 build shows "VPX Tier-1 IPMC" and "IK-T1-000001", a Tier-3 build shows "VPX Tier-3 IPMC" and "IK-T3-000001" |
| `IPMC_LOG_SIZE` | 8192 | capture log ring, bytes |
| `IPMC_EMU_PORT` | 5470 | TCP port of `ipmc-emu serve`, read by the Chassis Manager emulator too |

<div style="page-break-after: always;"></div>

## 16. Troubleshooting

| Symptom | Cause | Action |
|---|---|---|
| No console output | the wrong COM port, or a terminal at another baud rate | find the ST-LINK virtual COM port in Device Manager; set 115200 8N1 |
| | the start-up lines went out before the terminal opened | press RESET with the terminal open, or run `SYS RESET` |
| | CN2 jumpers or SB13/SB14 differ from section 2.3 | restore the default jumpers and bridges |
| | LD2 blinks at 5 Hz: a UART or pin claim failed before the console existed and the board stopped | a pin or UART conflict in a changed build | reflash the default `ipmc-board.bin`; check the pin owners in the pinout document |
| The board resets every few seconds and the banner reads `Last reset:   independent watchdog` | the main loop stopped feeding the watchdog: a hang, a panic or a processor fault (the `Last fault:` line names a fault) | read `Last fault:`; set `IPMC_WATCHDOG_ENABLE` false in `defs.rs` only to hold a state for a debugger; a debugger that halts the core freezes the watchdog |
| `gen.ps1 console` or `fwupdate.py` cannot open the port, `refused: COMx: ...` | another program holds the port (one program holds COM4 at a time) | close the terminal or the other tool; retry |
| `gen.ps1: NOD_F401RE volume not found` | the board is not on USB, or the drive carries another label | check the cable; `-VolumeLabel <pattern>` names the label |
| `FAIL.TXT present: flash failed` (the script prints the file) | the ST-LINK refused the image | read the text of `FAIL.TXT`; copy `ipmc-board.bin` again; never copy a runtime-only file; remove and replug the USB cable |
| `required tool not found on PATH: arm-none-eabi-objcopy` | the Arm toolchain is not on PATH | install it or add it to PATH |
| `SWD: OpenOCD found no ST-LINK probe it can open` | the WinUSB driver is not on the ST-LINK debug interface | use the drive copy (`flash` without `-Swd`) |
| `Decision: staying in the bootloader: BOOTLOADER pin` | PC10 reads high | remove the jumper from CN7-1 to 3.3 V; an open pin reads 0 |
| `Decision: staying in the bootloader: requested` | the runtime asked for the bootloader (`DEBUG BOOTLOADER`, APP `BOOTLOADER`) | send `WAKEUP` and then `RUN` or `RESET`; a reset starts the runtime when the image is valid |
| `Decision: ... no image` (`Runtime image: ... missing`) | the runtime sectors are erased | load a runtime with `fwupdate.py update` |
| `Decision: ... bad magic`, `bad header`, `bad vector table` | the header sector holds something other than a patched runtime header | load a runtime built by `gen.ps1 build` |
| `Decision: ... digest mismatch` | the runtime is damaged or an update stopped half-way | `fwupdate.py update` again; `verify` prints the computed and stored digests |
| `ERR LINE_DAMAGED` in `fwupdate.py` output, or many resends on APP | the APP leads lose or damage bytes when the board transmits and receives together, as the bootloader does | shorten the leads, add the ground wire beside them (section 2.7), or update over CLI; `SYS STATUS` shows the `APP UART:` counters |
| `SYS STATUS` counts `line errors` for `APP UART:` with no adapter connected | `IPMC_APP_DUPLEX` is `Duplex::Full` and the port receives its own signal | set `Duplex::Half` (the default), or connect the payload so that RX is driven |
| No answer to the second of two requests on the application port | half duplex: the second arrived while the first was being answered | wait for the prompt `APP> ` before each request (section 8.2) |
| `ERROR LINE_DAMAGED` from the application port | bytes of a request were lost or damaged on the wire | the client prints it and ends the request; send it again |
| `timeout: no OK to WAKEUP in 60 s` | the board is not in the bootloader, or the 3 s window passed | start the tool, then reset the board; or use `--enter`; check the port and `--uart` |
| `ERR NVMRO` from the bootloader, `Error: ... Nvmro` from `FRU SET`, Write FRU Data answers 80h | NVMRO is asserted | check `IPMB ADDR` for the NVMRO line and its source; `IPMB_NVMRO_FORCED` is `false` by default |
| No IPMB answer from `ipmitool` | the board is in the bootloader (it is silent on IPMB), or still in the 3 s countdown | wait for the runtime banner; check that `SYS STATUS` answers |
| | wrong address: the board answers at 82h only with GA = 1 | `-t 0x82`; check `IPMB ADDR` |
| | no pull-ups on SCL and SDA, or the Aardvark on the wrong pins | section 2.6; the Aardvark pull-ups on, target power off |
| | a second request within 3 s with the same sequence number | each `ipmitool` process restarts at 0; wait more than 3 s between runs |
| | the bus is faulted | `IPMB STATS`, `IPMB STATE`, `DEBUG TRACE I2C ON`, then `DEBUG DUMP TRACE` show the frames and faults |
| `POWER ON` refused, `FRU deactivation in progress (M6)` | the D4 to D6 jumper is missing, so PGOOD never goes low after `POWER OFF` | fit the jumper (section 2.2); the FRU goes to M1 and `POWER ON` works |
| `POWER ON` refused, activation locked | a Chassis Manager set the activation lock (Tier-3) | clear the lock with Set FRU State Policy Bits, or activate the FRU |
| Power `Fault` after `POWER ON` | PGOOD did not rise within `IPMC_PGOOD_TIMEOUT_MS`, D6 is on GND, or a fault pin is jumpered low | remove the jumper or raise the timeout; `POWER CLEAR` |
| `FRU SET ... TooLong`, `NotAscii`, `BadDate` | the value breaks the field rule | the message gives the maximum; `FRU FIELDS` lists the limits |

<div style="page-break-after: always;"></div>

## 17. Bench Validation Results

Run on 12-15-2026 on one NUCLEO-F401RE with one adapter on IPMI-A, the console on COM4 and the default
`defs.rs` unless the row says otherwise. IPMI-B had no adapter.

| Test on the board | Firmware | Passed | Failed | Not testable here |
|---|---|---:|---:|---:|
| Tier-1 requirement checks over IPMI-A | Tier-1 | 98 | 0 | 59 |
| Board report: console, bus, requirement checks, FRU persistence | Tier-1 | 160 | 0 | 60 |
| Tier-2 requirement checks over IPMI-A | Tier-3, events on | 51 | 1 | 13 |
| Tier-3 requirement checks over IPMI-A | Tier-3, events on | 78 | 0 | 23 |
| Tier-1 features on the Tier-3 firmware (see below) | Tier-3 | 97 | 4 | 56 |
| Chassis Manager session | Tier-3 | 14 | 0 | |
| Every implemented command sent once (section 9.2) | Tier-3 | 38 of 38 requests answered as expected | 0 | |
| Firmware update over the console, Tier-1 to Tier-3 | both | verified, 45.4 s | | |
| Drive-copy update with the commands of section 10.2 | Tier-3 | verified | | |

The board report includes its own requirement checks, so the first two rows overlap.

**The one Tier-2 failure is a timing artifact of the PC test.** The check measures the gap between event retries
from the PC's clock. A frame that arrives while the PC is busy waits in a queue and gets its time stamp late, so the
first gap reads 5 to 20 ms. The board's own capture log shows 251 ms for that gap and every later one, inside the
allowed range. The result stays recorded as a failure until the test uses arrival times.

**Tier-1 features on Tier-3.** Tier-3 includes all Tier-1 functions. The Tier-1 checks also contain two rules that
hold only for a Tier-1 module: it reports Tier 1, and it has no event functions. This run leaves those two rules out
of the sensor, identity and link checks. The four remaining failures are the checks that expect the event commands
04h/00h, 01h, 28h and 29h to be refused; a Tier-3 module must answer them.

**Not covered on this bench:** traffic on IPMI-B and failover between the buses (needs a second adapter), the
application port with a payload connected (needs a 3.3 V serial adapter), an external Chassis Manager, the NVMRO write-protect input (host tests cover it; the board test
waits for the pin to be driven), and real payload rails (simulated).

<div style="page-break-after: always;"></div>

## 18. References and Contact

| Document | Used for |
|---|---|
| ST UM1724 Rev 17, *STM32 Nucleo-64 boards (MB1136)* | connectors, jumpers, ST-LINK drive, virtual COM port |
| ST DS10086, *STM32F401xD/xE datasheet* | pins, electrical limits, flash timing |
| ST RM0368, *STM32F401 reference manual* | flash sectors, I2C, USART, reset flags |
| ST RN0093 Rev 40, *Firmware upgrade for ST-LINK* (STSW-LINK007) | drive-copy conditions, mass-storage switch, ST-LINK firmware |
| ST TN1235 Rev 7, *Overview of ST-LINK derivatives* | the USB functions of the on-board ST-LINK/V2-1 |
| ST UM2237, *STM32CubeProgrammer software description* | the programming tool when the drive copy fails |
| ST community, [ST-LINK mass storage drag-and-drop programming issues](https://community.st.com/t5/stm32-mcus-boards-and-hardware/st-link-stlink-mass-storage-drag-and-drop-programming-issues/td-p/586348) | the Windows drive-copy fault of section 10.4 |
| ANSI/VITA 46.11-2022 | the IPMC requirements; buy it from VITA |
| [IPMC software specification](ipmc_software_spec.md) | the design, every command and byte layout |
| [Test coverage report](ipmc_test_coverage.md) | the recorded test cases and results |
| Total Phase, [Aardvark I2C/SPI Host Adapter User Manual](https://www.totalphase.com/support/articles/200468316-Aardvark-I2C-SPI-Host-Adapter-User-Manual/) | the adapter's pins, levels, pull-ups and driver |
| `tools/capture/README.md` | the capture conversion tool |

The board picture in sections 1 and 2 is from STMicroelectronics, UM1724 Rev 17, page 1, and shows the MB1136 board;
IronKernel added the wires and labels. The signal names follow the pin tables of UM1724.

### Contact IronKernel

For support, send the capture described in section 13 to
[support@ironkernel.com](mailto:support@ironkernel.com). IronKernel also ports the IPMC to a customer's board and
adapts FRU records, sensors and payload power control.

[IronKernel.com](https://ironkernel.com/) | [support@ironkernel.com](mailto:support@ironkernel.com)
