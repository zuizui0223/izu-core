"""Assemble the current eight document PDFs and separate author-side figure evidence.

Use only already tracked bytes and the exact existing author-review Actions ZIP.
No private attachment, historical raw archive, new PDF rendering, biology,
external deposit, or reviewer-access authorization is included.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile

from scripts.build_chapter2_amnat_compact_readonly_kit_20261204 import (
    ROOT, build as build_compact, require, source,
)

MAP = "docs/deposit/chapter2_amnat_current_figure_source_review_intake_20261203.json"
NOV = "docs/deposit/chapter2_amnat_november_source_closure_20261204.json"
RECEIPTS = {
    "docs/deposit/chapter2_amnat_evolution12544_frozen_summary_reaggregation_20261204.json":
        "6447a93d11bd2b6fdc0e2abb9266bbf4e6198025",
    "docs/deposit/chapter2_amnat_bridge24576_user_upload_intake_20261204.json":
        "e947fc3e4438bfc39dea40f573ed648d1ad41759",
    "docs/deposit/chapter2_amnat_compact_readonly_kit_execution_20261204.json":
        "8e2a6b099649def66396cc26c615c518a3d50e96",
}
MAP_BLOB = "645a6fb82ec05600cacc000353d7641d1973b89c"
NOV_BLOB = "91cc0a9230b69bcac67378ecd3080fda3aa538b5"
PDF_NAMES = {"Manuscript.pdf", "Supplement.pdf"} | {f"Figure{i}.pdf" for i in range(1, 7)}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw,
                         usedforsecurity=False).hexdigest()


def safe_name(n):
    p = PurePosixPath(n)
    return (p.as_posix() == n and not p.is_absolute() and ".." not in p.parts
            and "\\" not in n and n != "." and not n.endswith("/"))


def write_zip(path, members):
    require(all(safe_name(n) for n in members), "Unsafe package member")
    with zipfile.ZipFile(path, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for name, raw in sorted(members.items()):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            z.writestr(info, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(path) as z:
        require(z.namelist() == sorted(members) and z.testzip() is None,
                "Output member inventory/CRC")
        require(all(z.read(n) == raw for n, raw in members.items()),
                "Output byte mismatch")
    return {"file": path.name, "bytes": path.stat().st_size,
            "sha256": sha(path.read_bytes()), "members": len(members),
            "all_members_crc_and_exact_byte_match": True}


def pdf_members(original, pin):
    raw = original.read_bytes()
    require(len(raw) == pin["provider_bytes"] and sha(raw) == pin["provider_sha256"],
            "Original author-review artifact identity")
    expected = {x["file"]: x for x in pin["recorded_original_export_receipt"]["files"]}
    require(set(expected) == PDF_NAMES, "Wrong document set")
    with zipfile.ZipFile(original) as z:
        names = z.namelist()
        require(len(names) == len(set(names)) and
                all(safe_name(n.rstrip("/")) for n in names), "Unsafe original ZIP inventory")
        require(z.testzip() is None, "Original artifact CRC failure")
        selected = {n: z.read("review_files/" + n) for n in PDF_NAMES}
        require({n for n in names if n.startswith("review_files/") and not n.endswith("/")}
                == {"review_files/" + n for n in PDF_NAMES}, "Unexpected review_files payload")
    for n, data in selected.items():
        require(len(data) == expected[n]["bytes"] and sha(data) == expected[n]["sha256"]
                and data.startswith(b"%PDF-"), "Original PDF identity: " + n)
    return selected


def build(original, out, root=ROOT):
    root = Path(root).resolve(strict=True)
    original = Path(original).resolve(strict=True)
    out = Path(out)
    require(not out.exists() and not out.is_symlink(), "Refuse existing output")
    out.mkdir(parents=True, exist_ok=False)
    evidence = {}

    def admit(path, expected):
        raw = source(root, path)
        require(blob(raw) == expected, "Pinned source identity: " + path)
        if path in evidence:
            require(evidence[path] == raw, "Source collision: " + path)
        evidence[path] = raw
        return raw

    m = json.loads(admit(MAP, MAP_BLOB))
    n = json.loads(admit(NOV, NOV_BLOB))
    require([x["number"] for x in m["figures"]] == list(range(1, 7)), "Six displays")
    for entry in [m["article"], m["supplement"]]:
        admit(entry["path"], entry["git_blob_sha1"])
    for fig in m["figures"]:
        for entry in [fig["svg"], *fig["sources"]]:
            admit(entry["path"], entry["git_blob_sha1"])
    require(len(n["files"]) == 15, "November source closure")
    for entry in n["files"]:
        admit(entry["path"], entry["git_blob_sha1"])
    for path, expected in RECEIPTS.items():
        admit(path, expected)
    pdfs = pdf_members(original, m["author_review_pdf_export"])
    for entry in m["author_review_pdf_export"]["figure_pdf_git_blobs"]:
        data = source(root, entry["path"])
        require(blob(data) == entry["git_blob_sha1"] and len(data) == entry["bytes"]
                and data == pdfs[Path(entry["path"]).name], "Tracked figure PDF differs")

    document = write_zip(out/"review-documents.zip", pdfs)
    # Include the existing compact kit unchanged in scope; never run producers.
    compact_path = out/"compact-readonly.zip"
    compact = build_compact(compact_path, root=root)
    evidence["compact-readonly.zip"] = compact_path.read_bytes()
    compact_path.unlink()
    evidence["AUTHOR_README.md"] = (
        "# Author-side figure evidence — incomplete archive\n\n"
        "The separate review-documents.zip contains only the eight unchanged current PDFs. "
        "This author-side ZIP contains their manuscript/supplement and six-display source "
        "crosswalk, directly pinned source files, November source closure, selected "
        "verification receipts, and the existing compact read-only kit. "
        "Run the nested kit according to its README. This package may identify authors "
        "or the repository; do not supply it for anonymous review. Full source histories, "
        "original cohort archives, complete transitive dependency coverage, actual private "
        "copy hash checks, visual QA, rights and reviewer access remain separate gates. "
        "No missing raw data are replaced or simulated.\n"
    ).encode()
    manifest = [{"path": p, "bytes": len(b), "sha256": sha(b)}
                for p, b in sorted(evidence.items())]
    evidence["FILE_SHA256.json"] = (json.dumps(manifest, indent=2)+"\n").encode()
    author = write_zip(out/"author-figure-evidence.zip", evidence)
    result = {"status": "EIGHT_CURRENT_PDFS_SEPARATED_AND_AUTHOR_FIGURE_EVIDENCE_BUILT",
              "original_pdf_artifact_id": m["author_review_pdf_export"]["artifact_id"],
              "original_pdf_artifact_sha256": m["author_review_pdf_export"]["provider_sha256"],
              "all_eight_original_pdf_hashes_match": True, "all_six_tracked_figure_pdfs_match": True,
              "pdf_files": sorted(pdfs), "direct_figure_displays": 6,
              "document_zip": document, "author_evidence_zip": author,
              "nested_compact_kit": compact, "author_only": True,
              "pdf_rendered_or_edited": False, "human_visual_qa_completed": False,
              "new_biological_updates": 0, "complete_archive": False,
              "external_deposit": False, "anonymous_reviewer_access_verified": False,
              "submission_ready": False}
    (out/"BUILD_RECEIPT.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    build(args.original, args.out)
