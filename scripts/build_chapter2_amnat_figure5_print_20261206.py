"""Make a separately versioned 170-mm Figure 5 from frozen vector geometry.

This is a typography/layout transform, not scientific reanalysis. It reads the
admitted eight-PDF ZIP and source SVG, preserves every text and data attribute,
and changes only Figure5.pdf in the derived eight-PDF ZIP. No network or writes
to the input files. Requires reportlab, PyMuPDF, fontTools and DejaVu Sans.
"""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import importlib.metadata
import io
import json
from pathlib import Path
import platform
import re
import unicodedata
import xml.etree.ElementTree as ET
import zipfile

import fitz
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont as FontToolsFont
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
BASE_COMMIT = "47ae7b81971a191177053ab04e59badbc33c70f1"
SOURCE = "figures/chapter2_nee_five_results/figure_05_persistence_options.svg"
SOURCE_BLOB = "f5838dc6d74d9907ced0c7cb14b9193a4e662859"
SOURCE_SHA256 = "20d0a393097047e1c1dcee903da2ad981bbd9a06e729e70efa89abc083ad4c12"
COMPACT_SOURCE = "docs/audits/CHAPTER2_CONFIRM160_COMPACT_RESULTS_20261019.json"
COMPACT_BLOB = "3a831be990369f779d7e8d53b5df614e85f52e81"
COMPACT_SHA256 = "7dbfbf819b1b03ce50b09c688e00dd07d8bcfe4036aeb7380392127a69f3596f"
INPUT_ZIP_SHA256 = "531bd420523defa0759bd5e570303f04a409076513d2cca633dc6d7e1bae0960"
OLD_PDF_SHA256 = "5041a72186787ab72ceddcd8af05f224894a0c324d1e4ecd7ca7488bcc66bbde"
SVG_NAME = "figure_05_persistence_options_print_20261206.svg"
ZIP_NAME = "amnat-review-documents-printfig5-20261206.zip"
NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
W, H = 170 / 25.4 * 72, 560.0
MIN_FONT = 8.5
INK, MUTED = "#17384d", "#64798a"
FONT_PATHS = {
    "normal": Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    "bold": Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
}
FONTS = {"normal": "AmNatPrintSans", "bold": "AmNatPrintSansBold"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def normalized(text):
    return re.sub(r"\s+", "", unicodedata.normalize("NFC", text))


def numeric_tokens(text):
    return Counter(re.findall(r"(?<![A-Za-z])[+-]?\d[\d,]*(?:\.\d+)?%?", text))


def cap_metrics(data):
    font = FontToolsFont(io.BytesIO(data))
    glyphs = font.getGlyphSet()
    pen = BoundsPen(glyphs)
    cmap = font.getBestCmap()
    if cmap is None:
        # ReportLab subsets use a Macintosh Roman cmap; ASCII H is code 72
        # in both Roman and Unicode. Measure the embedded outline itself.
        roman = font["cmap"].getcmap(1, 0)
        if roman is None or ord("H") not in roman.cmap:
            raise ValueError("Embedded font has no unambiguous H glyph")
        cmap = roman.cmap
    glyphs[cmap[ord("H")]].draw(pen)
    units = font["head"].unitsPerEm
    height = pen.bounds[3] - pen.bounds[1]
    return {"font_sha256": digest(data), "units_per_em": units,
            "H_bounds_units": list(pen.bounds), "cap_height_ratio": height / units}


def data_attrs(element):
    return {k: v for k, v in element.attrib.items() if k.startswith("data-")}


class Drawing:
    def __init__(self, source, pdf_path):
        self.source = source
        self.texts = source.findall(f"{{{NS}}}text")
        self.drawn_text_indices = []
        self.text_layout = []
        self.svg = ET.Element(f"{{{NS}}}svg", {
            "width": "170mm", "height": f"{H * 25.4 / 72:.12g}mm",
            "viewBox": f"0 0 {W:.12g} {H:.12g}", "role": "img",
        })
        for name in ("title", "desc", "metadata"):
            for el in source.findall(f"{{{NS}}}{name}"):
                self.svg.append(deepcopy(el))
        self.pdf = canvas.Canvas(str(pdf_path), pagesize=(W, H), invariant=1,
                                 initialFontName=FONTS["normal"], initialFontSize=MIN_FONT)
        self.pdf.setTitle("Figure 5 - reproductive buffering and genetic accessibility")
        self.pdf.setAuthor("Anonymous")
        self.pdf.setCreator("Anonymous figure export")

    def rect(self, x, y, width, height, fill, stroke=None, radius=0, attrs=None):
        a = {"x": f"{x:.15g}", "y": f"{y:.15g}", "width": f"{width:.15g}",
             "height": f"{height:.15g}", "fill": fill}
        if stroke:
            a.update({"stroke": stroke, "stroke-width": "0.5"})
        if radius:
            a["rx"] = str(radius)
        a.update(attrs or {})
        el = ET.SubElement(self.svg, f"{{{NS}}}rect", a)
        # Zero-width scientific states stay in SVG metadata, without PDF hairlines.
        if width > 0 and height > 0:
            self.pdf.setFillColor(HexColor(fill))
            self.pdf.setStrokeColor(HexColor(stroke or fill))
            self.pdf.setLineWidth(0.5)
            if radius:
                self.pdf.roundRect(x, H-y-height, width, height, radius,
                                   fill=1, stroke=int(bool(stroke)))
            else:
                self.pdf.rect(x, H-y-height, width, height, fill=1, stroke=int(bool(stroke)))
        return el

    def line(self, x1, y1, x2, y2):
        ET.SubElement(self.svg, f"{{{NS}}}line", {
            "x1": str(x1), "y1": str(y1), "x2": str(x2), "y2": str(y2),
            "stroke": "#dce6ec", "stroke-width": "0.5"})
        self.pdf.setStrokeColor(HexColor("#dce6ec"))
        self.pdf.setLineWidth(0.5)
        self.pdf.line(x1, H-y1, x2, H-y2)

    def text(self, index, x, y, size=MIN_FONT, anchor="start", fill=None, max_width=None):
        original = self.texts[index]
        value = original.text
        weight = original.get("font-weight", "normal")
        font = FONTS[weight]
        fill = fill or original.get("fill", INK)
        lines = [value]
        if max_width is not None:
            lines, current = [], ""
            for word in value.split():
                candidate = f"{current} {word}" if current else word
                if current and pdfmetrics.stringWidth(candidate, font, size) > max_width:
                    lines.append(current)
                    current = word
                else:
                    current = candidate
            if current:
                lines.append(current)
        el = ET.SubElement(self.svg, f"{{{NS}}}text", {
            "x": str(x), "y": str(y), "font-family": "DejaVu Sans",
            "font-size": str(size), "font-weight": weight, "fill": fill,
            "text-anchor": anchor, "data-source-text-index": str(index),
            "xml:space": "preserve",
        })
        for i, value_line in enumerate(lines):
            yy = y + i * 11
            if len(lines) == 1:
                el.text = value_line
            else:
                span = ET.SubElement(el, f"{{{NS}}}tspan", {"x": str(x), "y": str(yy)})
                span.text = value_line + (" " if i < len(lines)-1 else "")
            self.pdf.setFillColor(HexColor(fill))
            self.pdf.setFont(font, size)
            method = {"start": self.pdf.drawString, "middle": self.pdf.drawCentredString,
                      "end": self.pdf.drawRightString}[anchor]
            method(x, H-yy, value_line)
        self.drawn_text_indices.append(index)
        self.text_layout.append({"source_index": index, "text": value, "x": x, "y": y,
                                 "size_pt": size, "anchor": anchor, "lines": lines})

    def finish(self, svg_path):
        if self.drawn_text_indices != list(range(63)):
            raise ValueError("Text blocks missing, duplicated or reordered")
        self.pdf.showPage()
        self.pdf.save()
        ET.indent(self.svg, space="  ")
        # Whitespace injected around tspans is harmless and checked after normalization.
        ET.ElementTree(self.svg).write(svg_path, encoding="utf-8", xml_declaration=True)


def build_figure(source, pdf_path, svg_path):
    for weight, path in FONT_PATHS.items():
        pdfmetrics.registerFont(TTFont(FONTS[weight], str(path)))
    d = Drawing(source, pdf_path)
    d.rect(0, 0, W, H, "#ffffff")
    column = (W - 36) / 2
    bx = 24 + column
    for x, y, width, height in ((12,48,column,205), (bx,48,column,205),
                               (12,266,W-24,192), (12,466,W-24,58)):
        d.rect(x, y, width, height, "#f5f8fa", "#e0e8ed", 5)
    for x1, x2 in ((42, 42+column-44), (278,456)):
        for tick in (0,25,50,75,100):
            y = 196 - 84*tick/100
            d.line(x1, y, x2, y)

    old_marks = [el for el in source.findall(f"{{{NS}}}rect") if "data-kind" in el.attrib]
    if len(old_marks) != 18:
        raise ValueError("Unexpected scientific-mark count")
    transformed = []
    a_centers = []
    for i, old in enumerate(old_marks[:6]):
        fraction = float(old.get("height")) / 207
        if i < 2:
            plot_width = column - 44
            x = 42 + (float(old.get("x"))-140) / 552 * plot_width
            width = float(old.get("width")) / 552 * plot_width
            a_centers.append(x+width/2)
        else:
            x, width = [295,340,399,444][i-2]-12, 24
        transformed.append(d.rect(x,196-84*fraction,width,84*fraction,
                                  old.get("fill"),attrs=data_attrs(old)))
    row_y = [339,366,402,429]
    for i, old in enumerate(old_marks[6:]):
        x = 114 + (float(old.get("x"))-282) / 945 * 302
        width = float(old.get("width")) / 945 * 302
        transformed.append(d.rect(x,row_y[i//3]-11,width,15,
                                  old.get("fill"),attrs=data_attrs(old)))
    for x, fill in ((22,"#2f836d"),(200,"#e1a55d"),(340,"#98a5b4")):
        d.rect(x,303.5,7,7,fill)

    d.text(0,12,18,12)
    d.text(1,12,33.5)
    d.text(2,22,65,10.5)
    d.text(3,22,80)
    for i, tick in enumerate((0,25,50,75,100)):
        d.text(4+i,36,199-84*tick/100,anchor="end")
    for i, center in enumerate(a_centers):
        d.text(9+2*i,center,float(transformed[i].get("y"))-4,anchor="middle")
        d.text(10+2*i,center,209,anchor="middle")
    d.text(13,22,233,9.5)
    d.text(14,22,245)
    d.text(15,bx+10,65,10.5)
    d.text(16,bx+10,80,max_width=column-20)
    for i, tick in enumerate((0,25,50,75,100)):
        d.text(17+i,270,199-84*tick/100,anchor="end")
    for i, center in enumerate((295,340,399,444)):
        d.text(22+2*i,center,float(transformed[2+i].get("y"))-4,anchor="middle")
        d.text(23+2*i,center,209,anchor="middle")
    d.text(30,317.5,223,anchor="middle")
    d.text(31,421.5,223,anchor="middle")
    d.text(32,bx+10,233,9.5)
    d.text(33,bx+10,245)
    d.text(34,22,279,10.5)
    d.text(35,22,292)
    for index, x in ((36,34),(37,212),(38,352)):
        d.text(index,x,310)
    row_indices = [(39,40,[(41,0),(42,1)],43), (44,45,[(46,0),(47,1)],48),
                   (49,50,[(51,2)],52), (53,54,[(55,0),(56,1)],57)]
    for row, (budget,policy,inside,right) in enumerate(row_indices):
        y = row_y[row]
        d.text(budget,22,y)
        d.text(policy,52,y)
        for index, segment in inside:
            mark = transformed[6+row*3+segment]
            center = float(mark.get("x")) + float(mark.get("width"))/2
            d.text(index,center,y,anchor="middle",fill="#ffffff" if segment==0 else INK)
        d.text(right,428,y)
    d.text(58,22,448)
    d.text(59,22,482,10.5)
    d.text(60,22,498)
    d.text(61,22,513)
    d.text(62,12,540,max_width=W-24)
    d.finish(svg_path)
    return d.text_layout


def validate(source, old_pdf, pdf_path, svg_path):
    old = fitz.open(stream=old_pdf, filetype="pdf")
    new = fitz.open(pdf_path)
    source_text = "".join(el.text for el in source.findall(f"{{{NS}}}text"))
    old_text = "".join(page.get_text(sort=False) for page in old)
    new_text = "".join(page.get_text(sort=False) for page in new)
    if not normalized(source_text) == normalized(old_text) == normalized(new_text):
        raise ValueError("Original/source/new PDF text differs beyond whitespace")
    if numeric_tokens(old_text) != numeric_tokens(new_text):
        raise ValueError("Numeric token multiset changed")
    out = ET.parse(svg_path).getroot()
    new_text_elements = out.findall(f"{{{NS}}}text")
    if len(new_text_elements) != 63:
        raise ValueError("SVG text block count changed")
    for a, b in zip(source.findall(f"{{{NS}}}text"), new_text_elements):
        if normalized(a.text) != normalized("".join(b.itertext())):
            raise ValueError("SVG text block changed")
    if source.find(f"{{{NS}}}metadata").text != out.find(f"{{{NS}}}metadata").text:
        raise ValueError("Scientific source metadata changed")
    marks_old = [e for e in source.findall(f"{{{NS}}}rect") if "data-kind" in e.attrib]
    marks_new = [e for e in out.findall(f"{{{NS}}}rect") if "data-kind" in e.attrib]
    if len(marks_old) != len(marks_new) or len(marks_new) != 18:
        raise ValueError("Scientific mark count changed")
    mark_checks = []
    for i, (a,b) in enumerate(zip(marks_old,marks_new)):
        if data_attrs(a) != data_attrs(b) or a.get("fill") != b.get("fill"):
            raise ValueError("Scientific mark metadata or color changed")
        dimension, old_scale, new_scale = ("height",207,84) if i<6 else ("width",945,302)
        old_fraction = float(a.get(dimension))/old_scale
        new_fraction = float(b.get(dimension))/new_scale
        if abs(old_fraction-new_fraction)>1e-12:
            raise ValueError("Bar proportion changed")
        # Count-to-vector consistency is an identity check, not new inference.
        if abs(old_fraction-int(a.get("data-count"))/int(a.get("data-denom")))>1e-12:
            raise ValueError("Source vector contradicts its frozen count")
        if i>=6 and abs((float(a.get("x"))-282)/945 - (float(b.get("x"))-114)/302)>1e-12:
            raise ValueError("Stack order/position changed")
        mark_checks.append({"source_index":i,"data":data_attrs(a),"color":a.get("fill"),
                            "old_fraction":old_fraction,"new_fraction":new_fraction})
    if len(new)!=1 or abs(new[0].rect.width-W)>0.001 or new[0].rect.height>220/25.4*72:
        raise ValueError("Unexpected physical page dimensions")
    spans = [s for block in new[0].get_text("dict")["blocks"] if "lines" in block
             for line in block["lines"] for s in line["spans"]]
    if min(s["size"] for s in spans)<MIN_FONT-1e-6:
        raise ValueError("Font below print minimum")
    bounds = new[0].rect
    for s in spans:
        if not bounds.contains(fitz.Rect(s["bbox"])):
            raise ValueError(f"Clipped text: {s['text']}")
    overlaps = []
    for i,a in enumerate(spans):
        for b in spans[i+1:]:
            intersection = fitz.Rect(a["bbox"]) & fitz.Rect(b["bbox"])
            if intersection.width>0.2 and intersection.height>0.2:
                overlaps.append([a["text"],b["text"]])
    if overlaps:
        raise ValueError(f"Overlapping text spans: {overlaps}")
    embedded=[]
    for entry in new[0].get_fonts(full=True):
        name, ext, _, data = new.extract_font(entry[0])
        if not data or ext!="ttf":
            raise ValueError("Font not embedded as TrueType")
        metrics=cap_metrics(data)
        metrics.update({"pdf_font":name,"embedded_bytes":len(data),
                        "cap_height_mm_at_minimum_font":MIN_FONT*metrics["cap_height_ratio"]*25.4/72})
        embedded.append(metrics)
    min_cap=min(x["cap_height_mm_at_minimum_font"] for x in embedded)
    if min_cap<2:
        raise ValueError("Actual embedded font cap height below 2 mm")
    return {"text_normalized_exact":True,"source_text_blocks":63,
            "numeric_tokens_equal":True,"numeric_token_count":sum(numeric_tokens(old_text).values()),
            "numeric_token_multiset":dict(sorted(numeric_tokens(new_text).items())),
            "source_lock_text_exact":True,"source_lock_sha256":digest(source.find(f"{{{NS}}}metadata").text.encode()),
            "data_marks_exact":18,"zero_width_marks_preserved":2,"mark_checks":mark_checks,
            "page_mm":[new[0].rect.width*25.4/72,new[0].rect.height*25.4/72],
            "minimum_font_points":min(s["size"] for s in spans),
            "minimum_cap_height_mm":min_cap,"embedded_fonts":embedded,
            "text_bounds_pass":True,"text_overlap_pairs":[],
            "technical_print_legibility_pass":True}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-zip",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    source_bytes=(ROOT/SOURCE).read_bytes()
    compact_bytes=(ROOT/COMPACT_SOURCE).read_bytes()
    archive_bytes=args.input_zip.read_bytes()
    if (digest(source_bytes),digest(compact_bytes),digest(archive_bytes)) != (
            SOURCE_SHA256,COMPACT_SHA256,INPUT_ZIP_SHA256):
        raise ValueError("An input does not match its frozen SHA-256")
    source=ET.fromstring(source_bytes)
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
        if archive.testzip() is not None:
            raise ValueError("Input ZIP CRC failure")
        members={name:archive.read(name) for name in archive.namelist()}
    expected={"Manuscript.pdf","Supplement.pdf"}|{f"Figure{i}.pdf" for i in range(1,7)}
    if set(members)!=expected or digest(members["Figure5.pdf"])!=OLD_PDF_SHA256:
        raise ValueError("Unexpected admitted PDF members")
    args.out.mkdir(parents=True,exist_ok=True)
    pdf_path=args.out/"Figure5-print-20261206.pdf"
    svg_path=args.out/SVG_NAME
    layout=build_figure(source,pdf_path,svg_path)
    qa=validate(source,members["Figure5.pdf"],pdf_path,svg_path)
    derived=dict(members)
    derived["Figure5.pdf"]=pdf_path.read_bytes()
    zip_path=args.out/ZIP_NAME
    with zipfile.ZipFile(zip_path,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
        for name in sorted(derived):
            entry=zipfile.ZipInfo(name,date_time=(2026,12,6,0,0,0))
            entry.compress_type=zipfile.ZIP_DEFLATED
            entry.external_attr=0o100644<<16
            archive.writestr(entry,derived[name],compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(zip_path) as archive:
        if archive.testzip() is not None or any(archive.read(n)!=v for n,v in derived.items()):
            raise ValueError("Output ZIP readback failed")
    unchanged=[n for n in sorted(members) if members[n]==derived[n]]
    if unchanged!=sorted(expected-{"Figure5.pdf"}):
        raise ValueError("A PDF other than Figure 5 changed")
    receipt={"schema":"amnat-figure5-print-layout-v1","date":"2026-12-06",
        "status":"TECHNICAL_QA_PASS_AUTHOR_REVIEW_PENDING","base_commit":BASE_COMMIT,
        "scope":"Separate typography/layout derivative; no scientific analysis rerun",
        "input_zip":{"sha256":INPUT_ZIP_SHA256,"bytes":len(archive_bytes)},
        "source_svg":{"path":SOURCE,"blob_sha":SOURCE_BLOB,"sha256":SOURCE_SHA256},
        "compact_source":{"path":COMPACT_SOURCE,"blob_sha":COMPACT_BLOB,"sha256":COMPACT_SHA256},
        "original_figure5_sha256":OLD_PDF_SHA256,
        "output_files":[{"name":p.name,"bytes":p.stat().st_size,"sha256":digest(p.read_bytes())}
                        for p in (pdf_path,svg_path,zip_path)],
        "pdf_members":[{"name":n,"bytes":len(v),"sha256":digest(v),"unchanged":n in unchanged}
                       for n,v in sorted(derived.items())],
        "unchanged_pdf_count":len(unchanged),"qa":qa,"text_layout":layout,
        "runtime":{"python":platform.python_version(),
                   "packages":{name:importlib.metadata.version(name) for name in ("reportlab","PyMuPDF","fonttools")},
                   "font_files":{k:{"basename":p.name,**cap_metrics(p.read_bytes())} for k,p in FONT_PATHS.items()}},
        "journal_target":{"width_mm":170,"maximum_height_mm":220,"minimum_cap_height_mm":2,
                          "url":"https://www.journals.uchicago.edu/journals/an/instruct",
                          "checked_date":"2026-12-06","final_typeset_approval":False},
        "scientific_values_recomputed":False,"new_intervals_computed":False,
        "frozen_originals_replaced":False,"author_visual_approval":False,
        "submission_ready":False,"submitted":False}
    receipt_path=args.out/"chapter2_amnat_figure5_print_export_20261206.json"
    receipt_path.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"status":receipt["status"],"outputs":receipt["output_files"],
                      "minimum_cap_height_mm":qa["minimum_cap_height_mm"],
                      "unchanged_pdf_count":len(unchanged)},indent=2))


if __name__=="__main__":
    main()
