"""nucleo_wiring.py - the board pictures of ipmc_fru_stm32f401_eval_usage_guide.md and ipmc_eval_board_1pager.md.

    Documentation/diagrams/.venv/Scripts/python.exe Documentation/diagrams/src/nucleo_wiring.py [onepager]

Marks the bench connections on the MB1136 board picture of ST UM1724 Rev 17 Figure 1 (STMicroelectronics),
then renders each sheet with headless Chrome to Documentation/images/. PyMuPDF reads the picture from the manual in
local_only/References; the manual itself stays local. `onepager` draws only system.png and wiring.png, which both
documents use. Pin signals follow UM1724 Figure 17 (NUCLEO-F401RE). The Aardvark sheet follows its user manual,
sections 2.1 (pin order) and 2.6 (size), and is IronKernel's own drawing.
"""
import base64
import functools
import os
import pathlib
import subprocess
import sys
import tempfile

OUT = pathlib.Path(__file__).resolve().parents[2] / "images" / "usage_guide"
ONEPAGER = OUT.parent / "onepager"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BLUE, RED, GREEN, ORANGE, PURPLE, INK = "#1381ee", "#d6336c", "#2b8a3e", "#e8590c", "#7048e8", "#242424"
P = 29.2  # header pitch, pixels (2.54 mm)

# header: x, y of the first listed pin, signals from top to bottom as (pin number, name); read off the board picture
CN5 = (679, 372, list(zip(range(10, 0, -1), ["D15", "D14", "AVDD", "GND", "D13", "D12", "D11", "D10", "D9", "D8"])))
CN9 = (677, 684, list(zip(range(8, 0, -1), ["D7", "D6", "D5", "D4", "D3", "D2", "D1", "D0"])))
CN6 = (107, 473, list(zip(range(1, 9), ["NC", "IOREF", "RESET", "3V3", "5V", "GND", "GND", "VIN"])))
# The picture of UM1724 Figure 1: its size and the socket centres the flyer sheets use, in its own pixels.
PHOTO_W, PHOTO_H = 973, 1147
PHOTO = {"D15": (838, 471), "D14": (838, 507), "D7": (836, 852), "D6": (836, 887), "D4": (835, 959),
         "GND": (138, 774), "USB": (660, 8)}


def text(x, y, s, size=15, color=INK, anchor="start", weight=400):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" '
            f'font-weight="{weight}">{s}</text>')


def label(x, y, s, size, color, anchor, weight=700):
    """Text with a white outline, readable where a wire passes behind it."""
    return text(x, y, s, size, color, anchor, weight).replace(
        "<text ", '<text stroke="#fff" stroke-width="6" stroke-linejoin="round" paint-order="stroke" ', 1)


def pin(header, number):
    x, y, pins = header
    return x, y + P * [n for n, _ in pins].index(number)


@functools.cache
def photo():
    """The MB1136 board picture of UM1724 Figure 1 as an SVG image."""
    import pymupdf
    manual = OUT.parents[2] / "local_only/References/um1724-stm32-nucleo64-boards-mb1136-stmicroelectronics.pdf"
    doc = pymupdf.open(manual)
    image = next(i for i in doc[0].get_images() if (i[2], i[3]) == (PHOTO_W, PHOTO_H))
    data = base64.b64encode(pymupdf.Pixmap(doc, image[0]).tobytes("png")).decode()
    return f'<image width="{PHOTO_W}" height="{PHOTO_H}" href="data:image/png;base64,{data}"/>'


def board():
    """The picture at the header pitch P, placed so that the sockets sit at CN5, CN9 and CN6."""
    return f'<g transform="translate(-6.5 -13) scale(0.818)">{photo()}</g>'


def names(*items):
    """Signal names in colour blocks, left of CN5 and CN9, right of CN6: (header, pin number, colour)."""
    s = []
    for header, number, color in items:
        x, y = pin(header, number)
        s.append(pill(x + 22 if header is CN6 else x - 92, y, dict(header[2])[number], color, 50, 17))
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
    out = x - 46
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


def sheet(name, width, height, body, title=None, out=OUT, scale=2):
    head = f'<rect width="100%" height="46" fill="{BLUE}"/>{text(18, 31, title, 20, "#fff", weight=700)}' if title else ""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'font-family="Segoe UI, Arial, sans-serif"><rect width="100%" height="100%" fill="#fff"/>'
           f'{head}{body}</svg>')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        page = pathlib.Path(tmp) / "sheet.html"
        page.write_text(f"<!DOCTYPE html><meta charset='utf-8'><body style='margin:0'>{svg}", encoding="utf-8")
        subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars", f"--force-device-scale-factor={scale}",
                        f"--user-data-dir={os.path.join(tmp, 'profile')}", f"--window-size={width},{height}",
                        f"--screenshot={out / name}", page.as_uri()], check=True, capture_output=True, timeout=90)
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


def pill(x, y, s, color, width, size=36):
    """White text on a colour block, readable on the board picture; x is the left edge, y the centre."""
    return (f'<rect x="{x}" y="{y-size*0.64:.0f}" width="{width}" height="{size*1.28:.0f}" rx="8" fill="{color}" stroke="#fff" stroke-width="3"/>'
            + text(x + width / 2, y + size * 0.35, s, size, "#fff", "middle", 700))


def cased(points, color, width):
    """A wire with a white edge, so it stands out from the board picture."""
    return wire(points, "#fff", width + 6) + wire(points, color, width)


def onepager():
    """The system picture (front) and the wiring picture (back) of the flyer: few words, large type."""
    ONEPAGER.mkdir(parents=True, exist_ok=True)
    k, bx, by = 0.385, 480, 34
    at = {name: (bx + k * x, by + k * y) for name, (x, y) in PHOTO.items()}

    def unit_box(x, y, w, h, title, lines, fill, color):
        return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{color}" stroke-width="3"/>'
                + text(x + w / 2, y + 38, title, 24, INK, "middle", 700)
                + "".join(text(x + w / 2, y + 70 + i * 26, line, 19, INK, "middle") for i, line in enumerate(lines)))

    (ax, ay), (cx, cy), (ux, uy) = at["D15"], at["D7"], at["USB"]
    s = [f'<g transform="translate({bx} {by}) scale({k})">{photo()}</g>',
         unit_box(8, 30, 320, 190, "Your PC", ["FRU command line", "firmware update", "bus capture for Wireshark", "board power"], "#e8f2fd", BLUE),
         wire([(328, 70), (400, 70), (400, 14), (ux, 14), (ux, uy)], "#4a545e", 6), label(412, 48, "USB", 20, "#4a545e", "start"),
         unit_box(1010, ay - 60, 330, 250, "Chassis Manager", ["your external unit, or a PC", "with a USB-to-I2C adapter", "", "reads identity, FRU data,", "sensors and health"], "#eef8f0", GREEN),
         cased([(ax, ay), (1008, ay)], BLUE, 6), cased([(cx, cy), (1008, cy)], PURPLE, 6), ring(ax, ay, BLUE), ring(cx, cy, PURPLE),
         label(934, ay - 14, "IPMI-A", 20, BLUE, "middle"), label(934, cy - 14, "IPMI-B", 20, PURPLE, "middle"),
         unit_box(8, 280, 320, 162, "Payload (optional)", ["power good, fault and reset", "inputs; supply rails,", "simulated by default"], "#fff4e6", ORANGE),
         wire([(328, 361), (bx, 361)], ORANGE, 6)]
    sheet("system.png", 1350, 482, "".join(s), out=ONEPAGER, scale=1.5)

    (sx, sy), (dx, dy), (gx, gy), (px, py), (ex, ey) = (PHOTO[n] for n in ("D15", "D14", "GND", "D6", "D4"))
    s = [photo(), '<rect x="1070" y="400" width="310" height="300" rx="12" fill="#f6f8fa" stroke="#6b7580" stroke-width="4"/>',
         text(1225, 450, "Bus adapter", 38, INK, "middle", 700)]
    s += [cased([(sx, sy), (1030, sy), (1030, 510), (1090, 510)], BLUE, 9), cased([(dx, dy), (1005, dy), (1005, 585), (1090, 585)], GREEN, 9),
          cased([(gx, gy), (-30, gy), (-30, 1185), (1030, 1185), (1030, 660), (1090, 660)], INK, 9),
          cased([(px, py), (760, py), (760, ey), (ex, ey)], ORANGE, 10)]
    s += [text(1108, y + 13, name, 37, color, weight=700) for y, name, color in ((510, "SCL (pin 1)", BLUE), (585, "SDA (pin 3)", GREEN), (660, "GND (pin 2)", INK))]
    s += [pill(690, sy - 14, "D15", BLUE, 92), pill(690, dy + 14, "D14", GREEN, 92), pill(182, gy, "GND: CN6 pin 6", INK, 290),
          pill(675, py - 18, "D6", ORANGE, 70), pill(675, ey + 18, "D4", ORANGE, 70), pill(490, (py + ey) / 2 + 118, "Power jumper", ORANGE, 255)]
    s += [ring(*PHOTO[n], c).replace('r="13"', 'r="19"').replace('r="4"', 'r="6"') for n, c in (("D15", BLUE), ("D14", GREEN), ("GND", INK), ("D6", ORANGE), ("D4", ORANGE))]
    sheet("wiring.png", 1440, 1215, group(45, 8, "".join(s)), out=ONEPAGER, scale=1.25)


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
    body += tag(850, 20, "#6b7580", "USB: power, console, flashing", "CN1, Mini-B cable to the PC") + wire([(572, 45), (850, 45)], "#6b7580", 3)
    body += tag(850, 220, "#6b7580", "RESET button: B2 (black)", "restarts the board") + wire([(492, 338), (850, 245)], "#6b7580", 3)
    body += marks((CN9, 7, ORANGE), (CN9, 5, ORANGE), (CN5, 10, BLUE), (CN5, 9, GREEN), (CN9, 8, PURPLE), (CN9, 6, RED), (CN6, 6, INK), (CN6, 7, INK))
    sheet("board_map.png", 1540, 1060, group(365, 82, body), "NUCLEO-F401RE: where every bench wire goes", scale=1.25)

    used = [(CN5, 10, BLUE), (CN5, 9, GREEN), (CN6, 6, INK), (CN6, 7, INK), (CN9, 8, PURPLE), (CN9, 6, RED)]
    ends = [(CN9, 7, ORANGE), (CN9, 5, ORANGE)]
    box, text_a, p = adapter(930, 330, "IPMI-A adapter (10-pin)", BLUE, GREEN, INK)
    body = board() + box
    box, text_b, q = adapter(930, 640, "IPMI-B adapter (10-pin)", PURPLE, RED, INK)
    body += box
    for (header, number, color), end, lane in zip(used, (p[1], p[3], p[2], q[2], q[1], q[3]), (870, 890, 1250, 1230, 850, 870)):
        x, y = pin(header, number)
        if header is CN6:  # round the board, so that the ground wires do not cross it
            out, low = (-40, 985) if number == 6 else (-20, 965)
            body += cased([(x, y), (out, y), (out, low), (lane, low), (lane, end[1]), end], color, 4)
        else:
            body += cased([(x, y), (lane, y), (lane, end[1]), end], color, 4)
    body += jumper() + text_a + text_b + names(*used, *ends) + marks(*used)
    sheet("wiring_ipmi_ab.png", 1340, 1120, group(65, 82, body), "Step 2 (after IPMI-A is validated): IPMI-A and IPMI-B", scale=1.25)

    zoom = board() + jumper() + names(*ends, (CN9, 6, RED))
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


if __name__ == "__main__":
    if sys.argv[1:] == ["onepager"]:
        onepager()
    else:
        main()
        onepager()
