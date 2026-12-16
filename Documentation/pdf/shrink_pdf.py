"""shrink_pdf.py - make a PDF printed by Chrome smaller; build_pdf.ps1 runs it on every document.

    Documentation/diagrams/.venv/Scripts/python.exe -I Documentation/pdf/shrink_pdf.py <file.pdf>

Chrome stores every picture without loss, so a board photograph takes megabytes. This step:
 1. stores a picture as JPEG when that is at most JPEG_GAIN of its lossless size (photographs). A terminal
    screenshot or a line drawing gains less than that and stays lossless, so its text stays sharp;
 2. reduces such a picture to TARGET_DPI at the largest size it has on a page;
 3. packs the document structure (tags, links, page tree) into compressed object streams.
Text, fonts, links and tags are kept. The file is replaced only when the result is smaller and has the same
pages, text and links.
"""
import os
import sys

import pymupdf

TARGET_DPI = 220  # print resolution of photographs
JPEG_QUALITY = 85
JPEG_GAIN = 0.4  # JPEG size / lossless size, at most
MIN_BYTES = 100_000  # smaller pictures are left alone


def widest(doc):
    """Largest printed width in points of every picture: {xref: width}."""
    width = {}
    for page in doc:
        for info in page.get_image_info(xrefs=True):
            x0, _, x1, _ = info["bbox"]
            width[info["xref"]] = max(width.get(info["xref"], 0), x1 - x0)
    return width


def shrink_pictures(doc):
    for xref, points in widest(doc).items():
        if not xref or points <= 0:
            continue
        size = len(doc.xref_stream_raw(xref))
        if size < MIN_BYTES or doc.xref_get_key(xref, "SMask")[0] == "xref" or "DCT" in doc.xref_get_key(xref, "Filter")[1]:
            continue
        pix = pymupdf.Pixmap(doc, xref)
        if pix.n != 3:
            continue
        target = round(points / 72 * TARGET_DPI)
        small = pymupdf.Pixmap(pix, target, round(pix.height * target / pix.width)) if target < pix.width else pix
        data = small.tobytes("jpeg", jpg_quality=JPEG_QUALITY)
        kept = len(data) > size * JPEG_GAIN
        print(f"  picture {pix.width}x{pix.height}, {size} bytes: "
              + ("lossless" if kept else f"JPEG {small.width}x{small.height}, {len(data)} bytes"))
        if not kept:
            # In place: Page.replace_image leaves a second copy of the data in the file.
            doc.update_stream(xref, data, new=False, compress=False)
            for key, value in (("Filter", "/DCTDecode"), ("DecodeParms", "null"), ("ColorSpace", "/DeviceRGB"),
                               ("BitsPerComponent", "8"), ("Width", str(small.width)), ("Height", str(small.height))):
                doc.xref_set_key(xref, key, value)


def content(doc):
    """What must not change: the text and the link targets of every page."""
    return [(page.get_text(), [(link["kind"], link.get("uri"), link.get("file"), link.get("page")) for link in page.get_links()])
            for page in doc]


def main(path):
    doc = pymupdf.open(path)
    before = content(doc)
    shrink_pictures(doc)
    data = doc.tobytes(garbage=3, deflate=True, use_objstms=1)
    doc.close()
    if content(pymupdf.open(stream=data)) != before:
        raise SystemExit("shrink_pdf: text or links differ; the file is unchanged")
    size = os.path.getsize(path)
    if len(data) < size:
        with open(path, "wb") as out:
            out.write(data)
    print(f"  {size} -> {min(size, len(data))} bytes")


if __name__ == "__main__":
    main(sys.argv[1])
