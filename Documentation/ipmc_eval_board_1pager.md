<style>
  @page { size: letter; margin: 10mm 12mm; }
  .markdown-body { font-size: 12px; line-height: 1.42; padding: 0; color: #242424; }
  .markdown-body h1 { font-size: 27px; color: #1381ee; border: none; margin: 10px 0 8px 0; padding: 0; line-height: 1.15; }
  .markdown-body h2 { font-size: 16px; color: #1381ee; border-bottom: 2px solid #1381ee; margin: 13px 0 8px 0; padding-bottom: 3px; }
  .markdown-body p { margin: 0 0 8px 0; }
  .markdown-body table { margin: 0 0 8px 0; font-size: 11.5px; }
  .markdown-body table[style*="border:none"] tr { border: none; background: none; }
  .markdown-body table th { background: #e8f2fd; text-align: left; }
  .markdown-body table td, .markdown-body table th { padding: 3px 8px; }
  .markdown-body table td:first-child { white-space: nowrap; }
  .markdown-body ol { padding-left: 20px; margin: 0; }
  .markdown-body li { margin: 0 0 6px 0; }
  .band { background: #1381ee; color: #fff; padding: 10px 14px; font-size: 14.5px; line-height: 1.38; margin: 0 0 10px 0; }
  .stats { display: flex; gap: 10px; margin: 8px 0 4px 0; }
  .stats > div { flex: 1; border-top: 3px solid #1381ee; background: #f3f8fe; padding: 7px 10px; font-size: 11px; line-height: 1.3; }
  .stats b { display: block; font-size: 21px; color: #1381ee; line-height: 1.2; }
  .uses { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 9px 18px; }
  .uses strong { display: block; color: #1381ee; font-size: 12.5px; }
  .cols { display: flex; gap: 18px; }
  .term { background: #0c0c0c; color: #e6e6e6; font: 10.5px/1.36 Consolas, monospace; padding: 8px 12px; white-space: pre; }
  .term b { color: #7cc4ff; font-weight: 400; }
  .cap { color: #4a545e; font-size: 10px; margin: 3px 0 0 0; }
</style>

<table style="width:100%; border:none; margin:0; padding:0;">
<tr>
<td style="text-align:left; border:none; padding:0; width:50%;"><img src="pdf/ironkernel_logo.png" alt="IronKernel Embedded" style="width:185px; margin:0;"></td>
<td style="text-align:right; border:none; padding:0; width:50%; vertical-align:bottom;"><strong>IPMI FRU Eval Board</strong><br>Revision 12-16-2026</td>
</tr>
</table>

<h1>Memory-Safe IPMC Firmware, Written Fully in Rust</h1>

<div class="band"><strong>A fully Rust-based, memory-safe by design IPMC controller for VPX and SOSA&#8482; aligned payload
cards.</strong> Evaluate it on a standard ST NUCLEO-F401RE board.</div>

A payload card uses an IPMC to tell the Chassis Manager what the card is and how healthy it is. This eval board runs
that VITA 46.11 controller on your desk. The Tier-1 source code and a ready-to-load image are free to evaluate.

<img src="images/onepager/system.png" alt="The eval board between a PC, a Chassis Manager on IPMI-A and IPMI-B, and an optional payload" style="width:88%;">

<div class="stats">
<div><b>100% Rust</b>Bootloader and runtime firmware, with no C source files</div>
<div><b>0 unsafe</b>Unsafe blocks in the IPMI logic; the compiler enforces it</div>
<div><b>14</b>IPMI and VITA commands at Tier-1, 36 at Tier-3</div>
<div><b>98 of 98</b>Tier-1 checks that ran on the board passed (details on back)</div>
</div>

## Why Rust

<div class="uses">
<div><strong>Memory errors stopped early</strong>Safe Rust rejects dangling pointers and data races at build time, and checks every array access.</div>
<div><strong>Unsafe code kept in one place</strong>Only the board support uses it, to reach the hardware. Every other module forbids it, and a violation fails the build.</div>
<div><strong>A small firmware to review</strong>No heap, no RTOS and no vendor driver library. Buffers have a fixed size.</div>
</div>

## What you can do with it

<div class="uses">
<div><strong>Edit the FRU data</strong>Set serial and part numbers by typed command. Saved values survive a restart.</div>
<div><strong>Read the sensors</strong>FRU state, health, voltage rails and temperature, with standard SDR records.</div>
<div><strong>Test a Chassis Manager</strong>Connect your own unit, or let a PC with a USB-to-I2C adapter play the part.</div>
<div><strong>Update safely</strong>Each image passes a SHA-256 check. A USB update takes 42 s and keeps the FRU data.</div>
<div><strong>See the bus traffic</strong>The board records IPMB frames. A supplied tool converts them for Wireshark.</div>
<div><strong>Start without a board</strong>The PC emulator runs the same IPMI code, so software work can begin first.</div>
</div>

## The FRU command line

<div class="cols">
<div style="flex:1.25;">
<div class="term"><b>CLI&gt; fru show</b>
Board area at 08h: 136 bytes, checksum OK
  Product name       VPX Tier-1 IPMC
  Serial number      IK-T1-000001
  Part number        IK-IPMC-T1-NUC</div>

<div class="cap">Output recorded on the Tier-1 board, shortened.</div>
</div>
<div style="flex:1;">

| Command | Shows or does |
|---|---|
| `FRU SET` | writes one FRU field |
| `SENSORS SHOW` | rails, temperature, FRU state |
| `DEBUG DUMP` | prints the recorded bus traffic |

</div>
</div>

<div style="page-break-after: always;"></div>

<h2 style="margin-top:0;">Get the first answer in six steps</h2>

<div class="cols">
<div style="flex:1.12;">
<ol>
<li><strong>Fit the power jumper</strong> from D4 to D6. D5 between them stays free.</li>
<li><strong>Wire IPMI-A:</strong> SCL to D15, SDA to D14, ground to CN6 pin 6. Turn the adapter's pull-ups on and leave its target power off.</li>
<li><strong>Plug in USB.</strong> A drive named <code>NOD_F401RE</code> and a serial port appear on the PC.</li>
<li><strong>Copy <code>ipmc-board-tier1.bin</code></strong> to that drive. The board programs itself and restarts. This resets any saved FRU data.</li>
<li><strong>Open the serial port</strong> at 115200 baud, 8N1, and type <code>FRU SHOW</code>.</li>
<li><strong>Send Get Device ID</strong> from the PC to address 82h:</li>
</ol>
<div class="term" style="font-size:9.5px; white-space:pre-wrap;"><b>ipmitool.exe -I aardvark -t 0x82 raw 0x06 0x01</b>
00 01 80 00 01 02 09 00 00 00 4b 49 00 00 00 00</div>
<div class="cap">This is the python-ipmi version of ipmitool; the usage guide shows the setup. Start with IPMI-A alone, then add
IPMI-B on D7 (SCL) and D5 (SDA) when IPMI-A works.</div>
</div>
<div style="flex:1;"><img src="images/onepager/wiring.png" alt="IPMI-A wiring and the D4 to D6 power jumper" style="width:100%;"></div>
</div>

## What you need

| Item | Notes |
|---|---|
| ST NUCLEO-F401RE and a USB Mini-B cable | Standard ST board. The programmer and serial port are built in. |
| Four jumper wires | One for the power jumper, three for IPMI-A. |
| Chassis Manager or USB-to-I2C adapter | The bench uses a Total Phase Aardvark (TP240141). The command line works without either. |
| A Windows PC | Runs the serial terminal, the update tool and the Chassis Manager emulator. |

## Choose your Tier

| | Tier-1 | Tier-2/3 |
|---|---|---|
| Includes | Identity, FRU data, sensors, dual IPMB, bootloader, command line | Tier-1, plus event messages, activation and policy control, payload modes, system event log |
| Source code | Public on GitHub | Full source, delivered under a commercial license |
| Evaluation | **Free** | Contact IronKernel |
| One-time product license | **$5,000** per product/SKU, or free for a qualifying Open Product | **$25,000** per product/SKU |
| Yearly maintenance | None | $5,000 |

Prices are in USD, with no royalties and no per-unit fees. `LICENSE.md` in the repository sets the Tier-1 terms.

## Tested on the board

On 12-15-2026 the Tier-1 image passed all 98 requirement checks that ran over IPMI-A. Another 59 could not be tested
on this bench. IPMI-B is tested in the emulator, not yet on the board. The usage guide gives the results for every
Tier. The NUCLEO is a development board: a product needs its own board port and validation. IronKernel quotes board
ports, custom sensors and integration work separately.

<div class="cap">SOSA is a trademark of The Open Group. STM32 is a trademark of STMicroelectronics. Board picture: STMicroelectronics, UM1724.</div>

<div class="band" style="margin:10px 0 0 0; display:flex; justify-content:space-between; gap:20px;">
<div><strong>Download the image, source and usage guide</strong><br>github.com/ironkernel01/IPMIRustFRU</div>
<div style="text-align:right;"><strong>Licenses, board ports and support</strong><br>support@ironkernel.com | ironkernel.com</div>
</div>
