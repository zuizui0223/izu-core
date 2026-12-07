"""Build the current anonymous AmNat author-review files, not a submission.

Read committed text and copy the six frozen figure PDFs. No simulation,
publication, data transfer, or modification of existing review PDFs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unicodedata
from xml.sax.saxutils import escape

from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle

ROOT = Path(__file__).resolve().parents[1]
ARTICLE = "docs/CHAPTER2_AMNAT_MAJOR_ARTICLE_REVISED_20261207.md"
SUPPLEMENT = "docs/CHAPTER2_AMNAT_SUPPLEMENT_SOURCE_TABLES_20261117.md"
OLD_SURFACE = "docs/deposit/chapter2_amnat_review_surface_20261201.json"
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
FONTS = {"normal": "ReviewSerif", "bold": "ReviewSerifBold", "italic": "ReviewSerifItalic"}
INLINE = re.compile(r"(\*\*[^*\n]+\*\*|\*[^*\n]+\*|\x60[^\x60\n]+\x60)")
FORBIDDEN = ("zuizui0223", "github.com/", "zhang ruiqi", "/home/runner/", "/mnt/data/")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def blob_sha1(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data,
                        usedforsecurity=False).hexdigest()


def committed(path):
    data = (ROOT / path).read_bytes()
    frozen = subprocess.check_output(["git", "show", f"HEAD:{path}"], cwd=ROOT)
    if data != frozen:
        raise ValueError(f"Uncommitted source: {path}")
    return data


def register_fonts():
    for style, suffix in (("normal", ""), ("bold", "-Bold"), ("italic", "-Italic")):
        pdfmetrics.registerFont(TTFont(FONTS[style], str(FONT_DIR / f"DejaVuSerif{suffix}.ttf")))
    pdfmetrics.registerFontFamily(FONTS["normal"], normal=FONTS["normal"],
                                  bold=FONTS["bold"], italic=FONTS["italic"],
                                  boldItalic=FONTS["bold"])


def spans(text, default="normal"):
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            yield part[2:-2], "bold"
        elif part.startswith("*") and part.endswith("*"):
            yield part[1:-1], "italic"
        elif part.startswith(chr(96)) and part.endswith(chr(96)):
            yield part[1:-1], default
        else:
            yield part, default


def plain(text):
    return "".join(value for value, _ in spans(text))


def normalized(text):
    return re.sub(r"\s+", "", unicodedata.normalize("NFC", text))


def styled_words(text, default):
    current = []
    for value, style in spans(text, default):
        for token in re.findall(r"\s+|\S+", value):
            if token.isspace():
                if current:
                    yield current
                    current = []
            else:
                current.append((token, style))
    if current:
        yield current


def width(parts, size):
    return sum(pdfmetrics.stringWidth(value, FONTS[style], size) for value, style in parts)


def wrapped_lines(text, default, size, max_width):
    line = []
    for word in styled_words(text, default):
        if width(word, size) > max_width:
            if line:
                yield line
                line = []
            # Break an overlong token (e.g. a DOI) without dropping characters.
            for token, style in word:
                for char in token:
                    if line and width(line + [(char, style)], size) > max_width:
                        yield line
                        line = []
                    line.append((char, style))
            continue
        candidate = line + ([(" ", default)] if line else []) + word
        if line and width(candidate, size) > max_width:
            yield line
            line = word[:]
        else:
            line = candidate
    if line:
        yield line


def markup(text):
    out = []
    for value, style in spans(text):
        value = escape(value)
        if style == "bold":
            value = f"<b>{value}</b>"
        elif style == "italic":
            value = f"<i>{value}</i>"
        out.append(value)
    return "".join(out)


def source_blocks(text, *, manuscript):
    for raw in text.splitlines():
        raw = raw.strip()
        if not raw:
            continue
        if manuscript and raw.startswith(("**Editorial status", "> **7 December 2026 author-revision candidate.")):
            continue
        if not manuscript and raw.startswith("**Anonymous scientific supporting text, author-review draft.**"):
            # Keep the scientific qualification; omit only its editorial label.
            raw = raw.replace("**Anonymous scientific supporting text, author-review draft.** ", "", 1)
        heading = re.match(r"^(#{1,3}) (.+)$", raw)
        if heading:
            yield len(heading.group(1)), heading.group(2)
        else:
            yield 0, raw


def make_manuscript(text, path):
    w, h = letter
    left, right, bottom = 82, 72, 72
    c = canvas.Canvas(str(path), pagesize=letter, invariant=1)
    c.setTitle("Reproductive assurance and floral evolution — anonymous review")
    c.setAuthor("Anonymous")
    c.setCreator("Anonymous review export")
    page, number, y = 1, 0, h - 72
    expected, focus = [], {}

    def finish_page():
        nonlocal page, y
        c.setFont(FONTS["normal"], 9)
        c.setFillColor(colors.black)
        c.drawCentredString(w / 2, 35, f"Page {page}")
        c.showPage()
        page += 1
        y = h - 72

    for level, paragraph in source_blocks(text, manuscript=True):
        size = 15 if level == 1 else 12
        style = "bold" if level else "normal"
        leading = 26 if level == 1 else 24
        block = list(wrapped_lines(paragraph, style, size, w - left - right))
        if level and y - leading * (len(block) + 2) < bottom:
            finish_page()
        elif not level and len(block) > 1 and y - 2 * leading < bottom:
            finish_page()
        for key, phrase in (("R1", "fixed-A far-minus-near investment contrast was negative"),
                            ("availability", "Data and Code Accessibility")):
            if phrase in paragraph:
                focus[key] = page
        for parts in block:
            if y < bottom:
                finish_page()
            number += 1
            if width(parts, size) > w - left - right + 0.01:
                raise ValueError("Overwide manuscript line")
            c.setFillColor(colors.HexColor("#555555"))
            c.setFont(FONTS["normal"], 8)
            c.drawRightString(left - 12, y, str(number))
            c.setFillColor(colors.black)
            tx = c.beginText(left, y)
            # Coalesce adjacent runs of the same font for stable text extraction.
            merged = []
            for value, face in parts:
                if merged and merged[-1][1] == face:
                    merged[-1] = (merged[-1][0] + value, face)
                else:
                    merged.append((value, face))
            for value, face in merged:
                tx.setFont(FONTS[face], size)
                tx.textOut(value)
            c.drawText(tx)
            expected.append((number, "".join(t for t, _ in parts), page))
            y -= leading
        y -= 6 if level else 8
    finish_page()
    c.save()
    return expected, focus


def make_supplement(text, path):
    style = ParagraphStyle("body", fontName=FONTS["normal"], fontSize=11,
                           leading=16, spaceAfter=7)
    heading = ParagraphStyle("heading", parent=style, fontName=FONTS["bold"],
                             fontSize=13, leading=18, spaceBefore=8, keepWithNext=True)
    title = ParagraphStyle("title", parent=heading, fontSize=16, leading=21)
    # Keeping a heading with a multi-page LongTable can strand the intro on
    # its own page. Allow the table to split after its repeated header.
    table_heading = ParagraphStyle("table_heading", parent=heading, keepWithNext=False)
    cell = ParagraphStyle("cell", parent=style, fontSize=9.3, leading=12.4,
                          spaceAfter=0)
    cell_head = ParagraphStyle("cellhead", parent=cell, fontName=FONTS["bold"])
    frame_width = landscape(letter)[0] - 84 - 12
    widths = [frame_width * f for f in (0.17, 0.25, 0.28, 0.30)]
    story, rows, expected = [], [], []

    def flush():
        if not rows:
            return
        data = [[Paragraph(markup(value), cell_head if i == 0 else cell)
                 for value in row] for i, row in enumerate(rows)]
        table = LongTable(data, colWidths=widths, repeatRows=1, splitByRow=1, hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E9EDF1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LINEBELOW", (0, 0), (-1, 0), 0.6, colors.HexColor("#555555")),
            ("LINEBELOW", (0, 1), (-1, -1), 0.35, colors.HexColor("#B8BDC3")),
        ]))
        story.extend((table, Spacer(1, 10)))
        rows.clear()

    for level, raw in source_blocks(text, manuscript=False):
        if raw.startswith("|"):
            row = [value.strip() for value in raw.strip("|").split("|")]
            if len(row) != 4:
                raise ValueError("Unexpected supplementary table columns")
            if all(re.fullmatch(r"[-: ]+", value) for value in row):
                continue
            rows.append(row)
            expected.extend(plain(value) for value in row)
        else:
            flush()
            st = (title if level == 1 else table_heading
                  if raw.startswith("Supplementary Table S1.") else heading if level else style)
            story.append(Paragraph(markup(raw), st))
            expected.append(plain(raw))
    flush()

    def footer(c, doc):
        c.setTitle("Supplementary methods and source table")
        c.setAuthor("Anonymous")
        c.setCreator("Anonymous review export")
        c.setFont(FONTS["normal"], 9)
        c.drawCentredString(landscape(letter)[0] / 2, 25, f"Page {doc.page}")

    doc = SimpleDocTemplate(str(path), pagesize=landscape(letter), leftMargin=42,
                            rightMargin=42, topMargin=40, bottomMargin=42,
                            title="Supplementary methods and source table",
                            author="Anonymous", invariant=1)
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return expected


def extract(path, mode):
    return subprocess.check_output(["pdftotext", mode, "-enc", "UTF-8", str(path), "-"],
                                   text=True, encoding="utf-8")


def check_manuscript(path, expected):
    actual = []
    for page_no, page in enumerate(extract(path, "-layout").split("\f"), 1):
        for raw in page.splitlines():
            if not raw.strip() or re.fullmatch(r"\s*Page \d+\s*", raw):
                continue
            match = re.match(r"^\s*(\d+)\s+(.+?)\s*$", raw)
            if not match:
                raise ValueError(f"Unexpected unnumbered manuscript line: {raw[:100]}")
            actual.append((int(match.group(1)), match.group(2), page_no))
    if len(actual) != len(expected):
        raise ValueError(f"Extracted line-count mismatch {len(expected)}/{len(actual)}")
    for a, e in zip(actual, expected):
        if a[0] != e[0] or a[2] != e[2] or normalized(a[1]) != normalized(e[1]):
            raise ValueError(f"Manuscript line mismatch {e[0]}: {e[1][:90]} / {a[1][:90]}")
    return len(actual)


def check_supplement(path, expected):
    content = normalized(extract(path, "-raw"))
    for part in expected:
        if normalized(part) not in content:
            raise ValueError(f"Supplement block/cell missing: {part[:110]}")
    return len(expected)


def inspect_pdf(path):
    reader = PdfReader(str(path))
    meta = reader.metadata or {}
    author = str(meta.get("/Author", "") or "").strip()
    if author.lower() not in ("", "anonymous", "(anonymous)"):
        raise ValueError(f"Unexpected PDF author: {path.name}")
    surface = (extract(path, "-raw") + json.dumps(dict(meta), default=str)).lower()
    if any(token in surface for token in FORBIDDEN):
        raise ValueError(f"Author-identifying content found in {path.name}")
    if reader.is_encrypted or not reader.pages:
        raise ValueError(f"Unreadable PDF: {path.name}")
    return {"file": path.name, "pages": len(reader.pages), "bytes": path.stat().st_size,
            "sha256": sha256(path.read_bytes()), "author_identifier_screen": "PASS_LIMITED",
            "author_metadata": author}


def preview(path, dest, page):
    prefix = dest / f"{path.stem}-p{page:02d}"
    subprocess.run(["pdftoppm", "-f", str(page), "-l", str(page),
                    "-r", "115", "-png", "-singlefile", str(path), str(prefix)], check=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    out = args.out.resolve()
    if out.exists() or out == ROOT or ROOT / "submission" in (out, *out.parents):
        raise ValueError("Use a new output directory outside tracked submission files")
    register_fonts()
    article = committed(ARTICLE)
    supplement = committed(SUPPLEMENT)
    article_text, sup_text = article.decode("utf-8"), supplement.decode("utf-8")
    if blob_sha1(article) != "2d421928a732574991cd2474c485553e9df89059":
        raise ValueError("Unexpected revised article blob")
    # Source-only frontmatter is excluded from anonymous exports. Recalculate
    # the whitespace-delimited review count without altering biological prose.
    body = article_text.split("## Introduction", 1)[1].split("## Literature Cited", 1)[0]
    body_words = len(body.split())
    article_text = article_text.replace("pending recalculation after editorial revision.", f"{body_words} (whitespace-delimited author-review count).")
    recovery_path = "docs/deposit/chapter2_amnat_q1_original_recovery_20261201.json"
    recovery_bytes = committed(recovery_path)
    recovery = json.loads(recovery_bytes)
    if (not recovery["original_raw_recovered"]
            or recovery["original_archive"]["sha256"] != "5ef0cdd2355c175ce05c981039f5ba406e27a18679dc71c0d6f41662186d3301"
            or recovery["readback"]["original_shards"] != 32
            or recovery["readback"]["cases_reverified"] != 1088
            or recovery["readback"]["registered_verdict"] != "fresh_founder_4setting_inconclusive"
            or recovery["new_biological_simulation"]
            or recovery["external_deposit"]):
        raise ValueError("Current recovery receipt does not admit original Q1")
    required = ("rechecking all original trajectories after archive recovery reproduced these estimates",
                "fixed-A far-minus-near investment contrast was negative for all eight founder means",
                "No complete external deposit")
    if not all(key in article_text for key in required):
        raise ValueError("Missing current archive or estimand boundary")
    if "all 32 original shards and 1,088 paths were recovered and reverified" not in sup_text:
        raise ValueError("Supplement must reflect original archive recovery")
    review, qa = out / "review_files", out / "author_qa"
    review.mkdir(parents=True)
    qa.mkdir()
    expected_lines, focus = make_manuscript(article_text, review / "Manuscript.pdf")
    expected_supp = make_supplement(sup_text, review / "Supplement.pdf")
    line_count = check_manuscript(review / "Manuscript.pdf", expected_lines)
    supplement_count = check_supplement(review / "Supplement.pdf", expected_supp)
    first_supp_page = normalized(extract(review / "Supplement.pdf", "-raw").split("\f")[0])
    if normalized("Private maternal-return pilot, first Results section") not in first_supp_page:
        raise ValueError("Supplementary cohort table does not begin on its first page")
    if set(focus) != {"R1", "availability"}:
        raise ValueError("Missing focus page markers")

    old = json.loads(committed(OLD_SURFACE))
    original_rows = {r["path"]: r for r in old["files"]}
    for n in range(1, 7):
        path = f"submission/amnat/Figure{n}.pdf"
        data = committed(path)
        row = original_rows[path]
        if len(data) != row["bytes"] or blob_sha1(data) != row["git_blob_sha1"]:
            raise ValueError(f"Frozen figure changed: {path}")
        (review / f"Figure{n}.pdf").write_bytes(data)
    files = [inspect_pdf(path) for path in sorted(review.glob("*.pdf"))]
    if len(files) != 8:
        raise ValueError("Expected precisely eight review PDFs")
    by_name = {x["file"]: x for x in files}
    pages = list(range(1, by_name["Manuscript.pdf"]["pages"] + 1))
    for n in pages:
        preview(review / "Manuscript.pdf", qa, n)
    for n in range(1, by_name["Supplement.pdf"]["pages"] + 1):
        preview(review / "Supplement.pdf", qa, n)
    for n in range(1, 7):
        preview(review / f"Figure{n}.pdf", qa, 1)
    receipt = {
        "status": "AUTHOR_REVIEW_EXPORT_BUILT_AND_TEXT_CHECKED",
        "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "sources": {ARTICLE: {"sha256": sha256(article), "git_blob_sha1": blob_sha1(article)},
                    SUPPLEMENT: {"sha256": sha256(supplement), "git_blob_sha1": blob_sha1(supplement)}},
        "files": files,
        "continuous_manuscript_lines_checked": line_count,
        "main_text_whitespace_words": body_words,
        "rendered_candidate": "7 December revised author-review source",
        "supplement_blocks_and_cells_checked": supplement_count,
        "six_figure_bytes_unchanged": True,
        "rendered_manuscript_preview_pages": pages,
        "human_visual_review_completed": False,
        "anonymous_review_access_verified": False,
        "complete_external_archive_verified": False,
        "submission_ready": False,
        "original_q1_trajectory_shards_unresolved": 0,
        "original_q1_trajectory_shards_recovered": 32,
        "original_q1_paths_reverified": 1088,
        "q1_recovery_receipt_sha256": sha256(recovery_bytes),
        "new_biological_updates": 0,
        "note": "QA and receipt are author-side only; do not send with anonymous review PDFs.",
    }
    (out / "AUTHOR_EXPORT_RECEIPT.json").write_text(json.dumps(receipt, indent=2) + "\n",
                                                   encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
