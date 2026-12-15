"""nucleo_wiring.py - the board pictures of stm32f401_usage_guide.md.

    python -I Documentation/diagrams/src/nucleo_wiring.py

Draws the NUCLEO-F401RE (MB1136) headers to scale and marks the bench connections, then renders
each sheet with headless Chrome to Documentation/images/usage_guide/. Connector positions and pin
signals follow UM1724 Rev 17 Figure 3 (top layout) and Figure 17 (NUCLEO-F401RE). The Aardvark sheet
follows its user manual, sections 2.1 (pin order) and 2.6 (size). IronKernel's own drawings: no
vendor artwork is copied.
"""
import os
import pathlib
import subprocess
import tempfile

OUT = pathlib.Path(__file__).resolve().parents[2] / "images" / "usage_guide"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BLUE, RED, GREEN, ORANGE, PURPLE, INK = "#1381ee", "#d6336c", "#2b8a3e", "#e8590c", "#7048e8", "#242424"
P = 29.2  # header pitch, pixels (2.54 mm)

# header: x, y of the first listed pin, signals from top to bottom as (pin number, name)
CN5 = (679, 372, list(zip(range(10, 0, -1), ["D15", "D14", "AVDD", "GND", "D13", "D12", "D11", "D10", "D9", "D8"])))
CN9 = (679, 680, list(zip(range(8, 0, -1), ["D7", "D6", "D5", "D4", "D3", "D2", "D1", "D0"])))
CN6 = (124, 476, list(zip(range(1, 9), ["NC", "IOREF", "RESET", "3V3", "5V", "GND", "GND", "VIN"])))
CN8 = (124, 738, list(zip(range(1, 7), ["A0", "A1", "A2", "A3", "A4", "A5"])))


def text(x, y, s, size=15, color=INK, anchor="start", weight=400):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" '
            f'font-weight="{weight}">{s}</text>')


def label(x, y, s, size, color, anchor, weight=700):
    """Text with a white outline, readable where a wire passes behind it."""
    return text(x, y, s, size, color, anchor, weight).replace(
        "<text ", '<text stroke="#fff" stroke-width="6" stroke-linejoin="round" paint-order="stroke" ', 1)


def labels():
    """The signal names beside the headers; drawn after the wires."""
    s = []
    for (x, y, pins), side in ((CN5, -1), (CN9, -1), (CN6, 1), (CN8, 1)):
        for i, (_, sig) in enumerate(pins):
            s.append(label(x + side * 22, y + i * P + 5, sig, 14, "#4a545e", "end" if side < 0 else "start", 400))
    return "".join(s)


def pin(header, number):
    x, y, pins = header
    return x, y + P * [n for n, _ in pins].index(number)


def board():
    s = ['<path d="M6 10 H798 V290 H6 Z" fill="#fff" stroke="#8a94a0" stroke-width="2"/>',
         '<path d="M6 304 H798 V918 H690 L654 942 H156 V918 H6 Z" fill="#fff" stroke="#8a94a0" stroke-width="2"/>',
         '<rect x="486" y="-12" width="124" height="112" rx="4" fill="#c9ced6" stroke="#6b7580"/>',
         text(548, 50, "CN1 USB", 16, INK, "middle", 700), text(548, 70, "ST-LINK", 13, INK, "middle")]
    for cx, name, what, fill in ((312, "B1", "USER", BLUE), (498, "B2", "RESET", "#222")):
        s += [f'<rect x="{cx-38}" y="312" width="76" height="72" fill="#dfe3e8" stroke="#6b7580"/>',
              f'<circle cx="{cx}" cy="348" r="22" fill="{fill}"/>',
              text(cx, 404, f"{name} {what}", 14, INK, "middle", 700)]
    s += ['<rect x="318" y="612" width="138" height="138" rx="4" fill="#2c3138"/>',
          text(387, 676, "STM32F401RE", 14, "#fff", "middle", 700), text(387, 696, "U5", 13, "#cfd6de", "middle"),
          text(400, 868, "NUCLEO-F401RE", 22, "#8a94a0", "middle", 700),
          text(400, 890, "MB1136, top view, USB connector up", 13, "#8a94a0", "middle")]
    for x0, name in ((38, "CN7"), (738, "CN10")):
        s.append(f'<rect x="{x0-15}" y="347" width="58" height="{P*19:.0f}" fill="#eef1f4" stroke="#9aa4ae"/>')
        s += [f'<rect x="{x0+c*P-6:.1f}" y="{362+r*P-6:.1f}" width="12" height="12" fill="#b9c1c9"/>'
              for r in range(19) for c in range(2)]
        s.append(text(x0 + 14, 336, name, 14, "#6b7580", "middle", 700))
    for x, y, pins in (CN5, CN9, CN6, CN8):
        s.append(f'<rect x="{x-14}" y="{y-14}" width="28" height="{P*len(pins):.0f}" fill="#30363d"/>')
        for i in range(len(pins)):
            cy = y + i * P
            s.append(f'<rect x="{x-6}" y="{cy-6:.1f}" width="12" height="12" fill="#0d1117" stroke="#8a94a0"/>')
    s += [text(679, 352, "CN5", 14, INK, "middle", 700), text(679, 912, "CN9", 14, INK, "middle", 700),
          text(124, 456, "CN6", 14, INK, "middle", 700), text(124, 914, "CN8", 14, INK, "middle", 700)]
    return "".join(s)


def ring(x, y, color):
    return (f'<circle cx="{x}" cy="{y:.1f}" r="13" fill="{color}" stroke="#fff" stroke-width="2"/>'
            f'<circle cx="{x}" cy="{y:.1f}" r="4" fill="#fff"/>')


def tag(x, y, color, title, sub, w=300):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="50" rx="6" fill="#fff" stroke="{color}" stroke-width="2.5"/>'
            f'<rect x="{x}" y="{y}" width="10" height="50" rx="3" fill="{color}"/>'
            + text(x + 20, y + 21, title, 16, color, weight=700) + text(x + 20, y + 40, sub, 14))


def wire(points, color, width=4):
    return (f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in points)}" fill="none" stroke="{color}" '
            f'stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round"/>')


def jumper():
    (x, a), (_, b) = pin(CN9, 7), pin(CN9, 5)
    out = x - 100
    return (f'<path d="M{x} {a:.1f} C{out} {a:.1f} {out} {b:.1f} {x} {b:.1f}" fill="none" stroke="{ORANGE}" stroke-width="6"/>'
            + ring(x, a, ORANGE) + ring(x, b, ORANGE))


def adapter(x, y, title, scl, sda, gnd):
    """The 10-pin adapter header, pin 1 top left; returns (box, pins and names, pin positions)."""
    box = (f'<rect x="{x}" y="{y}" width="250" height="196" rx="8" fill="#f6f8fa" stroke="#6b7580" stroke-width="2"/>'
           + text(x + 125, y + 24, title, 15, INK, "middle", 700))
    s, pos = [], {}
    for n in range(1, 11):
        px, py = x + 108 + (34 if n % 2 == 0 else 0), y + 50 + ((n - 1) // 2) * 30
        pos[n] = (px, py)
        color = {1: scl, 3: sda, 2: gnd}.get(n, "#b9c1c9")
        s.append(f'<rect x="{px-10}" y="{py-10}" width="20" height="20" fill="{color}" stroke="#4a545e"/>')
        s.append(text(px, py + 5, n, 12, "#fff" if n < 4 else INK, "middle", 700))
    s += [label(x + 84, y + 55, "SCL", 14, scl, "end"), label(x + 84, y + 85, "SDA", 14, sda, "end"),
          label(x + 166, y + 55, "GND", 14, gnd, "start"), text(x + 160, y + 115, "others: open", 12, "#6b7580")]
    return box, "".join(s), pos


def sheet(name, width, height, body, title):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'font-family="Segoe UI, Arial, sans-serif"><rect width="100%" height="100%" fill="#fff"/>'
           f'<rect width="100%" height="46" fill="{BLUE}"/>{text(18, 31, title, 20, "#fff", weight=700)}{body}</svg>')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        page = pathlib.Path(tmp) / "sheet.html"
        page.write_text(f"<!DOCTYPE html><meta charset='utf-8'><body style='margin:0'>{svg}", encoding="utf-8")
        subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                        f"--user-data-dir={os.path.join(tmp, 'profile')}", f"--window-size={width},{height}",
                        f"--screenshot={OUT / name}", page.as_uri()], check=True, capture_output=True, timeout=90)
    print(name)


def marks(*items):
    return "".join(ring(*pin(h, n), c) for h, n, c in items)


def callout(header, number, color, x, y, title, sub, w=300):
    px, py = pin(header, number)
    edge = x if x > px else x + w
    return wire([(px, py), (edge, y + 25)], color, 3) + tag(x, y, color, title, sub, w)


def group(x, y, body):
    return f'<g transform="translate({x} {y})">{body}</g>'


def unit(x, y, scale=1.0, usb=262):
    """The Aardvark seen from above, 89 x 55.6 mm; x, y is its centre, `usb` the edge with the USB port."""
    return (f'<g transform="translate({x} {y}) scale({scale})">'
            f'<rect x="{usb}" y="-34" width="18" height="68" fill="#c9ced6" stroke="#6b7580"/>'
            '<rect x="-267" y="-167" width="534" height="334" rx="30" fill="#22262b"/>'
            '<rect x="-267" y="-126" width="534" height="252" fill="#2f343a"/>'
            '<circle cx="-188" cy="0" r="30" fill="#15181b"/>'
            '<rect x="-112" y="-80" width="230" height="160" rx="14" fill="#fff"/>'
            + text(3, -18, "Aardvark", 38, INK, "middle", 700) + text(3, 14, "I2C/SPI Host Adapter", 18, INK, "middle")
            + text(3, 52, "Total Phase", 16, "#6b7580", "middle") + '</g>')


def aardvark():
    """What the adapter looks like, its two ends and the pins the bench uses."""
    s = [unit(850, 300)]
    for i in range(10):  # the ribbon; conductor 1 is red
        y = 246 + i * 12
        s.append(wire([(420, y), (580, y)], "#d6202f" if i == 0 else "#b4bac2", 9))
    s.append('<rect x="196" y="196" width="226" height="208" rx="4" fill="#22262b"/>'
             '<rect x="184" y="276" width="14" height="48" fill="#22262b"/>')
    names = ("SCL", "GND", "SDA", "+5 V / NC", "MISO", "+5 V / NC", "SCLK", "MOSI", "SS", "GND")
    used = {1: BLUE, 2: INK, 3: GREEN}
    for n, name in enumerate(names, 1):
        left = n % 2 == 1
        px, py = 240 if left else 312, 222 + (n - 1) // 2 * 39
        color = used.get(n, "#8a94a0")
        s.append(f'<rect x="{px-14}" y="{py-14}" width="28" height="28" rx="3" fill="{color}" stroke="#fff"/>')
        s.append(text(px, py + 5, n, 14, "#fff", "middle", 700))
        s.append(text(172, py + 5, name, 16, color, "end", 700 if n in used else 400) if left
                 else text(334, py + 5, name, 15, "#fff", weight=700 if n in used else 400))
    s += [tag(40, 70, BLUE, "Pin 1 SCL, pin 3 SDA, pin 2 GND", "the three wires to the NUCLEO, all at the top of the socket", 430),
          tag(40, 440, "#d6202f", "Red edge of the ribbon = pin 1 side", "10-pin socket, 2.54 mm pitch: male jumper ends fit", 430),
          wire([(470, 455), (520, 455), (520, 251)], "#d6202f", 2),
          wire([(1130, 300), (1290, 300)], "#4a545e", 9),
          tag(1010, 500, "#6b7580", "USB type B, cable to the PC", "powers the adapter, carries the data", 300),
          wire([(1200, 500), (1200, 306)], "#6b7580", 2),
          tag(600, 500, ORANGE, "Keep target power off: pins 4 and 6", "leave these two pins open", 380),
          text(850, 112, "89 mm x 55.6 mm x 22.2 mm", 15, "#6b7580", "middle")]
    sheet("aardvark.png", 1340, 620, "".join(s), "Total Phase Aardvark I2C/SPI Host Adapter (TP240141), seen from above")


def block(x, y, w, h, title, lines, fill="#f6f8fa", color="#6b7580"):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{color}" stroke-width="2.5"/>'
            + text(x + w / 2, y + 34, title, 18, INK, "middle", 700)
            + "".join(text(x + w / 2, y + 62 + i * 22, line, 14, INK, "middle") for i, line in enumerate(lines)))


def bus(x0, x1, y, name, color, dash=False):
    line = wire([(x0, y), (x1, y)], color, 6)
    return (line.replace("<polyline ", '<polyline stroke-dasharray="14 12" ') if dash else line) + label(
        (x0 + x1) / 2, y - 12, name, 15, color, "middle")


def chassis_manager():
    """The two things that can be the Chassis Manager on the bench."""
    nucleo = ("NUCLEO-F401RE", ["the IPMC under test", "IPMI-A: D15, D14, GND", "IPMI-B: D7, D5, GND", "slot 1, address 82h"])
    s = [text(30, 92, "Choice 1: emulate the Chassis Manager with an Aardvark (this guide)", 19, BLUE, weight=700),
         block(30, 120, 300, 160, "PC", ["python-ipmi or the", "Chassis Manager emulator", "decides every request"]),
         bus(330, 520, 200, "USB", "#4a545e"), unit(635, 200, 0.43, -280),
         bus(756, 1010, 170, "IPMI-A: SCL, SDA, GND", BLUE),
         bus(756, 1010, 240, "IPMI-B: second Aardvark", PURPLE, True),
         block(1010, 120, 300, 160, *nucleo),
         '<line x1="30" y1="330" x2="1310" y2="330" stroke="#c9ced6" stroke-width="2"/>',
         text(30, 378, "Choice 2: connect a real, external Chassis Manager (ChMC)", 19, GREEN, weight=700),
         block(30, 406, 480, 160, "External Chassis Manager", ["a chassis or bench unit with two IPMB ports", "replaces the PC software and the Aardvark",
               "brings its own pull-ups"], "#eef8f0", GREEN),
         bus(510, 1010, 456, "IPMI-A: SCL, SDA, GND", BLUE), bus(510, 1010, 526, "IPMI-B: SCL, SDA, GND", PURPLE),
         block(1010, 406, 300, 160, *nucleo),
         text(30, 608, "The IPMC firmware is the same for both choices. Connect one Chassis Manager at a time.", 16)]
    sheet("chassis_manager_options.png", 1340, 634, "".join(s), "Who plays the Chassis Manager on the bench")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    body = board() + jumper()
    body += callout(CN5, 10, BLUE, 850, 330, "IPMI-A SCL: CN5 pin 10", "D15, PB8")
    body += callout(CN5, 9, GREEN, 850, 392, "IPMI-A SDA: CN5 pin 9", "D14, PB9")
    body += callout(CN9, 8, PURPLE, 850, 600, "IPMI-B SCL: CN9 pin 8", "D7, PA8")
    body += callout(CN9, 7, ORANGE, 850, 662, "JUMPER end 1: CN9 pin 7", "D6, PGOOD input")
    body += callout(CN9, 6, RED, 850, 724, "IPMI-B SDA: CN9 pin 6", "D5, PB4")
    body += callout(CN9, 5, ORANGE, 850, 786, "JUMPER end 2: CN9 pin 5", "D4, PWR_EN output")
    body += callout(CN6, 6, INK, -340, 560, "GND for IPMI-A: CN6 pin 6", "any GND pin is the same net")
    body += callout(CN6, 7, INK, -340, 640, "GND for IPMI-B: CN6 pin 7", "")
    body += tag(850, 20, "#6b7580", "USB: power, console, flashing", "CN1, Mini-B cable to the PC") + wire([(610, 45), (850, 45)], "#6b7580", 3)
    body += tag(850, 220, "#6b7580", "RESET button: B2 (black)", "restarts the board") + wire([(536, 345), (850, 245)], "#6b7580", 3)
    body += labels() + marks((CN9, 7, ORANGE), (CN9, 5, ORANGE), (CN5, 10, BLUE), (CN5, 9, GREEN), (CN9, 8, PURPLE), (CN9, 6, RED), (CN6, 6, INK), (CN6, 7, INK))
    sheet("board_map.png", 1540, 1060, group(365, 82, body), "NUCLEO-F401RE: where every bench wire goes")

    for dual, name, title in ((False, "wiring_ipmi_a.png", "Step 1 (start here): IPMI-A only, with the power jumper"),
                              (True, "wiring_ipmi_ab.png", "Step 2 (after IPMI-A is validated): IPMI-A and IPMI-B")):
        body = board()
        box, names, p = adapter(930, 330, "IPMI-A adapter (10-pin)", BLUE, GREEN, INK)
        (cx, cy), (dx, dy), (gx, gy) = pin(CN5, 10), pin(CN5, 9), pin(CN6, 6)
        body += box
        body += wire([(cx, cy), (870, cy), (870, p[1][1]), p[1]], BLUE) + wire([(dx, dy), (890, dy), (890, p[3][1]), p[3]], GREEN)
        body += wire([(gx, gy), (230, gy), (230, 985), (1230, 985), (1230, p[2][1]), p[2]], INK)
        points = [(CN5, 10, BLUE), (CN5, 9, GREEN), (CN6, 6, INK)]
        if dual:
            box, more, q = adapter(930, 640, "IPMI-B adapter (10-pin)", PURPLE, RED, INK)
            (ax, ay), (bx, by), (hx, hy) = pin(CN9, 8), pin(CN9, 6), pin(CN6, 7)
            names += more
            body += box + wire([(ax, ay), (850, ay), (850, q[1][1]), q[1]], PURPLE)
            body += wire([(bx, by), (870, by), (870, q[3][1]), q[3]], RED)
            body += wire([(hx, hy), (210, hy), (210, 1005), (1250, 1005), (1250, q[2][1]), q[2]], INK)
            points += [(CN9, 8, PURPLE), (CN9, 6, RED), (CN6, 7, INK)]
        else:
            body += tag(860, 700, ORANGE, "Required jumper: D4 to D6", "CN9 pin 5 (PWR_EN) to CN9 pin 7 (PGOOD)", 320)
            body += wire([(604, pin(CN9, 6)[1]), (580, pin(CN9, 6)[1]), (580, 960), (840, 960), (840, 725), (860, 725)], ORANGE, 2)
        body += jumper() + labels() + names + marks(*points)
        sheet(name, 1340, 1120, group(45, 82, body), title)

    zoom = board() + jumper() + labels()
    body = f'<svg x="0" y="46" width="560" height="620" viewBox="530 640 280 310">{zoom}</svg>'
    body += tag(590, 110, ORANGE, "One end: D6 (CN9 pin 7)", "PGOOD, the power-good input", 400)
    body += tag(590, 180, ORANGE, "Other end: D4 (CN9 pin 5)", "PWR_EN, the power-enable output", 400)
    body += tag(590, 270, RED, "Skip D5 (CN9 pin 6) between them", "D5 is the IPMI-B data line", 400)
    for i, line in enumerate(("Count up from the bottom of CN9:", "D0, D1, D2, D3, D4 (jumper), D5, D6 (jumper), D7.", "",
                              "CN9 is a socket: use one male-male jumper wire.", "Do not connect D4 to GND: D4 is an output.",
                              "Do not leave D6 on GND: low PGOOD while power", "is on is a payload power fault.")):
        body += text(590, 365 + i * 28, line, 17, INK, weight=700 if i == 0 else 400)
    sheet("jumper_d4_d6.png", 1020, 680, body, "Required jumper: D4 (PWR_EN) to D6 (PGOOD)")
    aardvark()
    chassis_manager()


main()
