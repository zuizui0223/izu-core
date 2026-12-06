"""Build a separately versioned, layout-only AmNat author-review candidate.

Input: the exact eight-PDF editorial ZIP and pinned committed Markdown.
No simulation, network access, archive publication, or source-file replacement.
Requires reportlab, pypdf, PyMuPDF, numpy, DejaVu Serif, and pdftotext.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import importlib.metadata
import importlib.util
import json
import math
from pathlib import Path
import platform
import re
import zipfile

import fitz
import numpy as np
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "docs/CHAPTER2_AMNAT_MAJOR_ARTICLE_EDITORIAL_20261206.md"
SOURCE_SHA256 = "45ec35a8713da7e57836cd3404072bb73161525f5f75ab67fe13e8439780efae"
SOURCE_BLOB = "6f3b818daad98ff55bf3310003aef4a18851266d"
BASE_COMMIT = "ca83335661c5502e0f1a82fb279d9d44f98829db"
HELPER = ROOT / "scripts/build_chapter2_amnat_review_export_20261201.py"
HELPER_SHA256 = "d445008e02e6d91bfa132bdb34a34cc80accc7ef748cfce69d39ced3d51b063b"
ZIP_SHA256 = "3bc424a003de4387b1aee27049dc52a9005e27c6d79c46ae9146579b5e967561"
INPUT_PINS = {
    "Figure1.pdf": (19891, "66aaa73329ba4d5b2ba58550d83f9b9e331a9a74fc727d40be03f4a3da53487d"),
    "Figure2.pdf": (41958, "5239169b1b0bf8cc0aa8fe46db190587ce7611d20ad0152f7352eef34b5f6143"),
    "Figure3.pdf": (21752, "8a76e250d565bdd0063e8d1c413602cb3e1e58425fb500a904809f0d38f4ceaf"),
    "Figure4.pdf": (30685, "be6861cbedaf48559e402de457d1db28cc7d29c1b03ece25289af382d409a0d1"),
    "Figure5.pdf": (58635, "5041a72186787ab72ceddcd8af05f224894a0c324d1e4ecd7ca7488bcc66bbde"),
    "Figure6.pdf": (23460, "f940cc43dc8f05720107a9b370b81ad02e17acbb0cfd4cb766e2c2631677fcdb"),
    "Manuscript.pdf": (119850, "cc9e2f15e678cbcb6f437c697e83d1b22dad122f9321e42c4de4bcb2b0cc3bb2"),
    "Supplement.pdf": (70798, "901a97bacc72d0a370a67d46053fca59879bf5fa313e868fd967055acf4c6948"),
}
ELEMENTS = (
    "**Manuscript elements:** Main text with Literature Cited and figure legends; "
    "six separate figure PDFs (Figures 1-6); one supplementary PDF "
    "(supplementary methods and Table S1)."
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_helper():
    if digest(HELPER.read_bytes()) != HELPER_SHA256:
        raise ValueError("Frozen renderer helper does not match the admitted source")
    spec = importlib.util.spec_from_file_location("amnat_frozen_export", HELPER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.register_fonts()
    return module


@dataclass
class Block:
    level: int
    text: str
    lines: list
    size: int
    leading: int
    gap: int


def make_manuscript(frozen, text, path):
    w, h = letter
    left, right, bottom, top = 82, 72, 72, h - 72
    source_blocks = list(frozen.source_blocks(text, manuscript=True))
    abstract = source_blocks.index((2, "Abstract"))
    source_blocks.insert(abstract, (0, ELEMENTS))
    blocks = []
    for level, paragraph in source_blocks:
        size, leading = (15, 26) if level == 1 else (12, 24)
        lines = list(frozen.wrapped_lines(paragraph, "bold" if level else "normal",
                                         size, w - left - right))
        blocks.append(Block(level, paragraph, lines, size, leading, 6 if level else 8))
    c = canvas.Canvas(str(path), pagesize=letter, invariant=1,
                      initialFontName=frozen.FONTS["normal"], initialFontSize=12)
    c.setTitle("Reproductive assurance and floral evolution - anonymous review")
    c.setAuthor("Anonymous")
    c.setCreator("Anonymous review export")
    page, number, y = 1, 0, top
    expected, positions = [], []

    def finish_page():
        nonlocal page, y
        c.setFillColor(colors.black)
        c.setFont(frozen.FONTS["normal"], 9)
        c.drawCentredString(w / 2, 35, f"Page {page}")
        c.showPage()
        page += 1
        y = top

    for index, block in enumerate(blocks):
        if block.level == 2 and block.text in ("Abstract", "Introduction"):
            finish_page()
        if block.level:
            # Keep the entire consecutive heading chain plus two following
            # body lines together, including every heading's trailing gap.
            extent, j = 0, index
            while j < len(blocks) and blocks[j].level:
                b = blocks[j]
                extent += len(b.lines) * b.leading + b.gap
                j += 1
            if j < len(blocks):
                extent += (min(2, len(blocks[j].lines)) - 1) * blocks[j].leading
            else:
                extent -= block.leading + block.gap
            if top - extent < bottom:
                raise ValueError("A heading chain cannot fit on one page")
            if y - extent < bottom:
                finish_page()
        row_positions, remaining = [], list(block.lines)
        while remaining:
            capacity = max(0, math.floor((y - bottom) / block.leading) + 1)
            if capacity == 0 or (len(remaining) > 1 and capacity < 2):
                finish_page()
                continue
            count = min(capacity, len(remaining))
            # Avoid stranding a one-line final fragment of a paragraph.
            if not block.level and len(remaining) - count == 1:
                if count < 3:
                    finish_page()
                    continue
                count -= 1
            for parts in remaining[:count]:
                if frozen.width(parts, block.size) > w - left - right + 0.01:
                    raise ValueError("Overwide manuscript line")
                number += 1
                c.setFillColor(colors.HexColor("#555555"))
                c.setFont(frozen.FONTS["normal"], 8)
                c.drawRightString(left - 12, y, str(number))
                c.setFillColor(colors.black)
                tx, merged = c.beginText(left, y), []
                for value, face in parts:
                    if merged and merged[-1][1] == face:
                        merged[-1] = (merged[-1][0] + value, face)
                    else:
                        merged.append((value, face))
                for value, face in merged:
                    tx.setFont(frozen.FONTS[face], block.size)
                    tx.textOut(value)
                c.drawText(tx)
                expected.append((number, "".join(t for t, _ in parts), page))
                row_positions.append({"line": number, "page": page, "baseline": y})
                y -= block.leading
            remaining = remaining[count:]
            if remaining:
                finish_page()
        positions.append({"level": block.level, "text": frozen.plain(block.text),
                          "lines": row_positions})
        y -= block.gap
    finish_page()
    c.save()
    abstract_index = next(i for i, p in enumerate(positions) if p["text"] == "Abstract")
    intro_index = next(i for i, p in enumerate(positions) if p["text"] == "Introduction")
    assert {r["page"] for p in positions[:abstract_index] for r in p["lines"]} == {1}
    assert {r["page"] for p in positions[abstract_index:intro_index] for r in p["lines"]} == {2}
    assert positions[intro_index]["lines"][0]["page"] == 3
    heading_checks = []
    for i, p in enumerate(positions):
        if not p["level"]:
            continue
        j = i
        chain = []
        while j < len(positions) and positions[j]["level"]:
            chain += positions[j]["lines"]
            j += 1
        if j < len(positions):
            chain += positions[j]["lines"][:2]
        pages = {r["page"] for r in chain}
        if len(pages) != 1:
            raise ValueError(f"Orphaned heading: {p['text']}")
        heading_checks.append({"heading": p["text"], "page": next(iter(pages))})
    return expected, positions, heading_checks


def numbered_text(frozen, path):
    lines = []
    for page in frozen.extract(path, "-layout").split("\f"):
        for line in page.splitlines():
            if not line.strip() or re.fullmatch(r"\s*Page \d+\s*", line):
                continue
            m = re.match(r"^\s*\d+\s+(.+?)\s*$", line)
            if not m:
                raise ValueError(f"Unnumbered manuscript line: {line}")
            lines.append(m.group(1))
    return frozen.normalized("".join(lines))


def remove_figure2_prefix(before, after):
    with fitz.open(before) as doc:
        page = doc[0]
        old_text = page.get_text()
        marker = "B \u00b7 "
        matches = page.search_for(marker)
        if len(doc) != 1 or old_text.count(marker) != 1 or len(matches) != 1:
            raise ValueError("Figure 2 marker is not unique")
        rect = matches[0]
        # Do not remove or redraw any vector graphics, images, or other text.
        page.add_redact_annot(rect, fill=False, cross_out=False)
        page.apply_redactions(images=0, graphics=0, text=0)
        doc.save(after, garbage=4, deflate=True, no_new_id=True)
    with fitz.open(before) as old, fitz.open(after) as new:
        if new[0].get_text().split() != old_text.replace(marker, "", 1).split():
            raise ValueError("Figure 2 text changed outside the panel marker")
        scale = 2
        a = old[0].get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
        b = new[0].get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
        if (a.width, a.height, a.n) != (b.width, b.height, b.n):
            raise ValueError("Figure 2 raster geometry changed")
        aa = np.frombuffer(a.samples, np.uint8).reshape(a.height, a.width, a.n)
        bb = np.frombuffer(b.samples, np.uint8).reshape(b.height, b.width, b.n)
        diff = np.any(aa != bb, axis=2)
        mask = np.zeros(diff.shape, dtype=bool)
        x0, y0 = max(0, math.floor(rect.x0 * scale) - 2), max(0, math.floor(rect.y0 * scale) - 2)
        x1, y1 = math.ceil(rect.x1 * scale) + 2, math.ceil(rect.y1 * scale) + 2
        mask[y0:y1, x0:x1] = True
        outside = int(np.count_nonzero(diff & ~mask))
        if outside:
            raise ValueError(f"Figure 2 changed {outside} pixels outside the marker")
        if not np.any(diff):
            raise ValueError("Figure 2 marker did not change visually")
        return {"removed_text": marker, "rectangle_points": list(rect),
                "raster_comparison_dpi": 144,
                "pixels_changed_inside_marker": int(np.count_nonzero(diff & mask)),
                "pixels_changed_outside_marker": outside,
                "all_remaining_text_unchanged": True,
                "graphics_and_images_removal_disabled": True}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-zip", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    out = args.out.resolve()
    if out.exists() or out == ROOT or ROOT in out.parents:
        raise ValueError("Choose a new output directory outside the source repository")
    source = (ROOT / SOURCE).read_bytes()
    if digest(source) != SOURCE_SHA256:
        raise ValueError("Editorial Markdown differs from its frozen content pin")
    if digest(args.source_zip.read_bytes()) != ZIP_SHA256:
        raise ValueError("Input ZIP differs from the verified editorial PDF package")
    frozen = load_helper()
    if frozen.blob_sha1(source) != SOURCE_BLOB:
        raise ValueError("Editorial Markdown Git blob mismatch")
    old, review, qa = out / "input_pdfs", out / "review_files", out / "author_qa"
    for directory in (old, review, qa):
        directory.mkdir(parents=True)
    with zipfile.ZipFile(args.source_zip) as z:
        if z.testzip() is not None:
            raise ValueError("Input ZIP CRC failure")
        members = [i for i in z.infolist() if not i.is_dir()]
        if len(members) != 8 or {Path(i.filename).name for i in members} != set(INPUT_PINS):
            raise ValueError("Input ZIP must contain exactly the eight admitted PDFs")
        for member in members:
            name, data = Path(member.filename).name, z.read(member)
            if (len(data), digest(data)) != INPUT_PINS[name]:
                raise ValueError(f"Input PDF mismatch: {name}")
            (old / name).write_bytes(data)
            if name not in ("Manuscript.pdf", "Figure2.pdf"):
                (review / name).write_bytes(data)
    expected, positions, headings = make_manuscript(frozen, source.decode("utf-8"), review / "Manuscript.pdf")
    checked_lines = frozen.check_manuscript(review / "Manuscript.pdf", expected)
    old_text = numbered_text(frozen, old / "Manuscript.pdf")
    new_text = numbered_text(frozen, review / "Manuscript.pdf")
    elements = frozen.normalized(frozen.plain(ELEMENTS))
    if new_text.count(elements) != 1 or new_text.replace(elements, "", 1) != old_text:
        raise ValueError("Manuscript content changed beyond the declared title-page elements")
    source_text = frozen.normalized("".join(frozen.plain(t) for _, t in
                                           frozen.source_blocks(source.decode("utf-8"), manuscript=True)))
    if source_text != old_text:
        raise ValueError("Original PDF and pinned Markdown differ")
    fig2 = remove_figure2_prefix(old / "Figure2.pdf", review / "Figure2.pdf")
    files = [frozen.inspect_pdf(f) for f in sorted(review.glob("*.pdf"))]
    unchanged = [n for n in INPUT_PINS if n not in ("Manuscript.pdf", "Figure2.pdf")]
    if any((review / n).read_bytes() != (old / n).read_bytes() for n in unchanged):
        raise ValueError("An unedited PDF changed")
    with fitz.open(review / "Manuscript.pdf") as d:
        for i, page in enumerate(d, 1):
            page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False).save(qa / f"Manuscript-p{i:02d}.png")
    for name in ("Figure2.pdf", "Figure5.pdf"):
        with fitz.open(review / name) as d:
            d[0].get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False).save(qa / f"{Path(name).stem}.png")
    with fitz.open(review / "Figure5.pdf") as d:
        factor = (170 / 25.4 * 72) / d[0].rect.width
        sizes = [s["size"] for b in d[0].get_text("dict")["blocks"]
                 for line in b.get("lines", []) for s in line["spans"] if s["text"].strip()]
        figure5 = {"width_mm": 170, "scale": factor,
                   "minimum_source_font_points": min(sizes),
                   "minimum_scaled_font_points": min(sizes) * factor,
                   "final_print_legibility_approved": False,
                   "note": "Original bytes retained; small labels need a separate production-layout revision."}
    package = out / "amnat-review-documents-layout-20261206.zip"
    with zipfile.ZipFile(package, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for file in sorted(review.glob("*.pdf")):
            info = zipfile.ZipInfo(file.name, date_time=(2026, 12, 6, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            z.writestr(info, file.read_bytes())
    with zipfile.ZipFile(package) as z:
        assert len(z.namelist()) == 8 and z.testzip() is None
    receipt = {
        "status": "LAYOUT_ONLY_AUTHOR_REVIEW_CANDIDATE_TEXT_AND_PIXEL_CHECKED",
        "source_base_commit": BASE_COMMIT,
        "source": {"path": SOURCE, "sha256": SOURCE_SHA256, "git_blob_sha1": SOURCE_BLOB},
        "frozen_helper_sha256": HELPER_SHA256,
        "layout_script_sha256": digest(Path(__file__).read_bytes()),
        "input_zip": {"bytes": args.source_zip.stat().st_size, "sha256": ZIP_SHA256, "crc": "PASS"},
        "input_pdf_pins": {n: {"bytes": v[0], "sha256": v[1]} for n, v in INPUT_PINS.items()},
        "files": files,
        "package": {"name": package.name, "bytes": package.stat().st_size,
                    "sha256": digest(package.read_bytes()), "pdf_count": 8, "crc": "PASS"},
        "manuscript": {"title_page": 1, "abstract_page": 2, "introduction_first_page": 3,
                       "continuous_lines_checked": checked_lines,
                       "source_and_previous_pdf_text_identical_except_declared_addition": True,
                       "text_normalization": "NFC and whitespace only; Markdown formatting removed",
                       "title_page_addition": frozen.plain(ELEMENTS),
                       "heading_chains_checked": headings,
                       "body_font_points": 12, "body_line_spacing_points": 24},
        "figure2": fig2,
        "byte_identical_pdfs": unchanged,
        "figure5_print_size_check": figure5,
        "runtime": {"python": platform.python_version(), **{name: importlib.metadata.version(name)
                    for name in ("reportlab", "pypdf", "PyMuPDF", "numpy")}},
        "automated_visual_comparison_completed": True,
        "human_visual_review_completed": False,
        "author_approval": False, "anonymous_review_access_verified": False,
        "complete_external_archive_verified": False, "new_biological_updates": 0,
        "external_deposit": False, "submission_ready": False,
        "note": "Author-side receipt and QA only; package contains only eight anonymous review PDFs.",
    }
    (out / "AUTHOR_LAYOUT_RECEIPT.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    (qa / "manuscript-line-positions.json").write_text(json.dumps(positions, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": receipt["status"], "package": receipt["package"],
                      "manuscript": {k: v for k, v in receipt["manuscript"].items() if k != "heading_chains_checked"},
                      "figure2": fig2, "figure5_print_size_check": figure5}, indent=2))


if __name__ == "__main__":
    main()
