"""Run the four read-only analyses from the compact author-side source kit.

No Git checkout, model producer, network download or new biological execution.
Outputs are written only to a newly created directory outside this kit.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys


def require(ok, message):
    if not ok:
        raise ValueError(message)


def checked_path(root, relative):
    name = PurePosixPath(relative)
    require(not name.is_absolute() and name.as_posix() == relative
            and ".." not in name.parts and "\\" not in relative
            and relative != ".", "Unsafe kit path: " + relative)
    path = root
    for part in name.parts:
        path = path / part
        require(not path.is_symlink(), "Symlink in kit path: " + relative)
    require(path.is_file(), "Missing kit member: " + relative)
    return path


def verify_files(root):
    table = json.loads(checked_path(root, "FILE_SHA256.json").read_text(encoding="utf-8"))
    rows = table["files"]
    require(len(rows) == table["expected_files"], "Manifest count mismatch")
    names = [r["path"] for r in rows]
    require(len(names) == len(set(names)) and "FILE_SHA256.json" not in names,
            "Duplicate manifest entry")
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    require(actual == set(names) | {"FILE_SHA256.json"}, "Kit member set mismatch")
    for row in rows:
        raw = checked_path(root, row["path"]).read_bytes()
        require(len(raw) == row["bytes"] and hashlib.sha256(raw).hexdigest() == row["sha256"],
                "Kit file byte identity mismatch: " + row["path"])
    pins = json.loads(checked_path(root, "SOURCE_PINS.json").read_text(encoding="utf-8"))
    require(len(pins["files"]) == pins["expected_files"] == 21, "Source pin count")
    for row in pins["files"]:
        raw = checked_path(root, row["path"]).read_bytes()
        h = hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw,
                         usedforsecurity=False).hexdigest()
        require(len(raw) == row["bytes"] and h == row["git_blob_sha1"],
                "Original source identity mismatch: " + row["path"])
    require(sum(r["bytes"] for r in pins["files"]) == pins["expected_bytes"],
            "Source pin byte total mismatch")
    return len(rows), pins


def compare(actual, expected, path=""):
    if isinstance(expected, dict):
        require(isinstance(actual, dict) and actual.keys() == expected.keys(),
                "Prediction keys differ: " + path)
        for k in expected:
            compare(actual[k], expected[k], path + "/" + k)
    elif isinstance(expected, list):
        require(isinstance(actual, list) and len(actual) == len(expected),
                "Prediction list shape differs: " + path)
        for i, (a, b) in enumerate(zip(actual, expected)):
            compare(a, b, path + "/" + str(i))
    elif isinstance(expected, float):
        require(isinstance(actual, (int, float)) and not isinstance(actual, bool)
                and math.isfinite(actual) and math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-10),
                "Prediction numerical mismatch: " + path)
    else:
        require(type(actual) is type(expected) and actual == expected,
                "Prediction value mismatch: " + path)


def run(root, out):
    root, out = Path(root).resolve(strict=True), Path(out).resolve()
    require(root != out and root not in out.parents, "Use output outside the kit")
    verified_files, pins = verify_files(root)
    out.mkdir(parents=False, exist_ok=False)
    env = dict(os.environ)
    for name in ("PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP"):
        env.pop(name, None)
    env["PYTHONNOUSERSITE"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"

    def invoke(module, args, filename):
        completed = subprocess.run(
            [sys.executable, "-B", "-s", "-m", module, *map(str, args)],
            cwd=root, env=env, capture_output=True, text=True,
            encoding="utf-8", check=True, timeout=120)
        with (out / filename).open("x", encoding="utf-8", newline="\n") as f:
            f.write(completed.stdout)
        return completed.stdout

    november = json.loads(invoke("scripts.check_chapter2_amnat_november_endpoints_20261203",
                                [], "november_endpoints.json"))
    require(november["status"] == "SAVED_NOVEMBER_ENDPOINT_REAGGREGATION_PASS"
            and november["pilot"]["paths"] == 64
            and november["bridge"]["source_paths"] == 256
            and november["new_biological_updates"] == 0, "November endpoint scope")
    clock = invoke("scripts.audit_chapter2_genetic_access_paired_clock_20261014",
                   ["--check"], "paired_clock.log")
    require("PASS:" in clock, "Paired clock check did not pass")
    bridge = invoke("scripts.report_chapter2_common_cohort_bridge",
                    [], "bridge_report.md")

    def numeric_rows(text):
        return [x.strip() for x in text.splitlines()
                if x.startswith(("- B=", "  - Activity", "| 4.5 |", "| 8 |"))]

    expected_bridge = (root / "docs/CHAPTER2_COMMON_COHORT_BRIDGE_20261112.md").read_text(encoding="utf-8")
    rows = numeric_rows(bridge)
    require(len(rows) == 14 and rows == numeric_rows(expected_bridge),
            "Saved bridge numeric report rows differ")
    prediction = out / "founder_prediction.json"
    invoke("scripts.analyze_founder_predictability_20261021",
           ["--matrix", "docs/audits/CHAPTER2_FOUNDER_PREDICTABILITY_MATRIX_20261021.npz",
            "--output", prediction], "founder_prediction.log")
    actual = json.loads(prediction.read_text(encoding="utf-8"))
    expected = json.loads((root / "docs/audits/CHAPTER2_FOUNDER_PREDICTABILITY_20261021.json").read_text(encoding="utf-8"))
    compare(actual, expected)
    import importlib.metadata as md
    result = {
        "status": "COMPACT_READONLY_KIT_ALL_FOUR_CHECKS_PASS",
        "source_files_verified": pins["expected_files"],
        "source_bytes_verified": pins["expected_bytes"],
        "kit_files_verified": verified_files,
        "procedures": ["November 64/256 saved endpoints", "1536 event receipts",
                       "14 bridge numerical report rows", "B8 known-source prediction matrix"],
        "python": sys.version.split()[0],
        "numpy": md.version("numpy"), "pandas": md.version("pandas"),
        "git_history_required": False,
        "new_biological_updates": 0, "complete_external_archive_verified": False,
        "anonymous_reviewer_access_verified": False, "submission_ready": False,
    }
    with (out / "CHECK_RECEIPT.json").open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path, help="New directory outside extracted kit")
    args = p.parse_args()
    print(json.dumps(run(Path(__file__).resolve().parent, args.out), indent=2))


if __name__ == "__main__":
    main()
