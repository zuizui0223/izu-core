"""Verify the historical R5 descriptive tables using exact recovered input bytes.
No simulations, no new intervals, no release access or data publication.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TABLES = "docs/audits/CHAPTER2_READAPTATION_DESCRIPTIVE_TABLES_20261019.json"
RECEIPT = "docs/audits/CHAPTER2_READAPTATION_INDEPENDENT_AUDIT_20261019.json"
BUILDER = "scripts/summarize_readaptation_results_20261019.py"
PINS = {TABLES: "39d76613330b76a63b330b29166213e693fd03df",
        RECEIPT: "9643fec0a8376cbabdb7c146868be35dde58157d",
        BUILDER: "539fea814e6e12347387d2badfc76e9cf6a9c8ca"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_pinned(name):
    raw = (ROOT / name).read_bytes()
    actual = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    require(actual == PINS[name], "changed frozen input " + name)
    return raw


def compare(a, b, path="", differences=None):
    if differences is None:
        differences = []
    if type(a) is not type(b):
        differences.append({"path": path, "kind": "type"})
    elif isinstance(a, dict):
        if a.keys() != b.keys():
            differences.append({"path": path, "kind": "keys"})
        else:
            for key in sorted(a):
                compare(a[key], b[key], path + "/" + key, differences)
    elif isinstance(a, list):
        if len(a) != len(b):
            differences.append({"path": path, "kind": "length"})
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                compare(x, y, path + "/" + str(i), differences)
    elif a != b:
        if type(a) is float:
            differences.append({"path": path, "kind": "float", "absolute_difference": abs(a-b)})
        else:
            differences.append({"path": path, "kind": "value"})
    return differences


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--actions-directory", type=Path, required=True)
    parser.add_argument("--recovered-directory", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()
    require(not args.receipt.exists(), "choose new receipt")
    historical = read_pinned(TABLES)
    audit_bytes = read_pinned(RECEIPT)
    audit = json.loads(audit_bytes)
    read_pinned(BUILDER)
    raw = (args.recovered_directory / "independent-raw-audit.json").read_bytes()
    require(len(raw) == 12114598 and sha(raw) == audit["independent_summary_sha256"],
            "independent input is not exact original content")
    summaries = list(args.actions_directory.rglob("SUMMARY.json"))
    require(len(summaries) == 1, "ambiguous producer SUMMARY")
    campaign = summaries[0].parent
    require(sha(summaries[0].read_bytes()) == audit["producer_summary_sha256"], "producer mismatch")
    with tempfile.TemporaryDirectory(prefix="r5-table-readback-") as td:
        root = Path(td)
        # Source directory is only read by the frozen builder; no raw upload.
        (root / "campaign").symlink_to(campaign.resolve(), target_is_directory=True)
        (root / "independent-raw-audit.json").write_bytes(raw)
        (root / "independent-audit-receipt.json").write_bytes(audit_bytes)
        output = root / "tables.json"
        subprocess.run([sys.executable, str(ROOT / BUILDER), str(root), "--output", str(output)],
                       cwd=ROOT, check=True)
        candidate = output.read_bytes()
    new, old = json.loads(candidate), json.loads(historical)
    differences = compare(new, old)
    result = {
        "schema": "r5_recovered_original_table_verification_v1",
        "status": "PASS_EXACT_TABLE_BYTES" if candidate == historical else "TABLE_BYTES_DIFFER",
        "historical_table_sha256": sha(historical), "candidate_table_sha256": sha(candidate),
        "historical_bytes": len(historical), "candidate_bytes": len(candidate),
        "json_values_exact": not differences, "difference_count": len(differences),
        "differences": differences[:100],
        "maximum_float_difference": max((d["absolute_difference"] for d in differences if d["kind"] == "float"), default=0),
        "table_rows": len(new["tables"]), "cohort_rows": len(new["cohort_allele_counts"]),
        "interval_difference_rows": len(new["interval_roundoff_differences"]),
        "exact_independent_input": True, "source_pins": PINS,
        "new_biological_updates": 0, "new_intervals": False,
        "direct_release_retrieval": False, "submission_ready": False,
    }
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    with args.receipt.open("x", encoding="utf-8") as f:
        json.dump(result, f, sort_keys=True, indent=2)
        f.write("\n")
    print(json.dumps(result, sort_keys=True))
    require(candidate == historical, "historical table byte identity did not reproduce; retain diagnostic")


if __name__ == "__main__":
    main()
