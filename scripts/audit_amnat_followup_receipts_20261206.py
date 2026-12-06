"""Verify two saved evolution receipt ZIPs; do not re-run their calculations."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import platform
import zipfile

REPO_ROOT = Path(__file__).resolve().parents[1]
RECOVERY_PATH = "docs/deposit/chapter2_amnat_evolution12544_actions_recovery_20261204.json"
SUMMARY_PATH = "docs/deposit/chapter2_amnat_evolution12544_frozen_summary_reaggregation_20261204.json"
SOURCE_PINS = {
    RECOVERY_PATH: "deb152bbd52037920320347f0a6fa975bec97b8f",
    SUMMARY_PATH: "6447a93d11bd2b6fdc0e2abb9266bbf4e6198025",
}
NAMES = {
    "recovery": "evolution12544-recovered-source-readback-20261204.zip",
    "summary": "evolution12544-frozen-summary-reaggregation-20261204.zip",
}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_pinned(path, canonical):
    data = path.read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data,
                        usedforsecurity=False).hexdigest()
    if blob != SOURCE_PINS[canonical]:
        raise ValueError(f"Source identity mismatch: {canonical}")
    return json.loads(data), {"path": canonical, "git_blob_sha1": blob,
                              "bytes": len(data), "sha256": sha256(data)}


def inspect_zip(path, expected, names):
    data = path.read_bytes()
    if len(data) != expected["bytes"] or sha256(data) != expected["sha256"]:
        raise ValueError(f"Saved ZIP identity mismatch: {path.name}")
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None or set(archive.namelist()) != set(names):
            raise ValueError(f"ZIP CRC or member-set mismatch: {path.name}")
        if len(archive.namelist()) != len(names):
            raise ValueError(f"Duplicate ZIP member: {path.name}")
        contents = {name: archive.read(name) for name in names}
    return contents, {
        "file": path.name, "bytes": len(data), "sha256": sha256(data),
        "size_sha256_crc_passed": True, "exact_member_set_passed": True,
        "members": {name: {"bytes": len(value), "sha256": sha256(value)}
                    for name, value in contents.items()},
    }


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True,
                        help="Directory containing the two saved receipt ZIPs")
    parser.add_argument("--recovery-metadata", type=Path, default=REPO_ROOT / RECOVERY_PATH)
    parser.add_argument("--summary-metadata", type=Path, default=REPO_ROOT / SUMMARY_PATH)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise ValueError("Output exists; choose a fresh receipt path")
    recovery, recovery_source = read_pinned(args.recovery_metadata, RECOVERY_PATH)
    summary, summary_source = read_pinned(args.summary_metadata, SUMMARY_PATH)
    recovery_members = ["bundle-readback.json", "original-case-audit.json"]
    summary_members = ["REAGGREGATION_RECEIPT.json", "bundle-readback.json",
                       "original-case-audit.json", "confirmatory-original-summary.json",
                       "confirmatory-reaggregated.json", "assurance_generality-original-summary.json",
                       "assurance_generality-reaggregated.json"]
    a, recovery_result = inspect_zip(args.root / NAMES["recovery"],
                                    recovery["fresh_source_audit"]["receipt_artifact"], recovery_members)
    b, summary_result = inspect_zip(args.root / NAMES["summary"], summary["receipt_artifact"], summary_members)
    actual_recovery = json.loads(a["bundle-readback.json"])
    actual_summary = json.loads(b["REAGGREGATION_RECEIPT.json"])
    require(actual_recovery == recovery["fresh_source_audit"]["actual_emitted_bundle_receipt"],
            "Archived recovery receipt differs from recorded emitted JSON")
    require(actual_summary == summary["emitted_receipt"],
            "Archived reaggregation receipt differs from recorded emitted JSON")
    require(sha256(a["original-case-audit.json"]) == actual_recovery["original_case_audit_sha256"],
            "Recovery case-audit hash link failed")
    summary_bundle = json.loads(b["bundle-readback.json"])
    require(sha256(b["original-case-audit.json"]) == actual_summary["original_case_audit_sha256"]
            == summary_bundle["original_case_audit_sha256"], "Summary case-audit hash links failed")
    pairs = []
    for campaign in ("confirmatory", "assurance_generality"):
        original = b[f"{campaign}-original-summary.json"]
        rebuilt = b[f"{campaign}-reaggregated.json"]
        expected = actual_summary["campaigns"][campaign]
        require(original == rebuilt, f"Stored summary pair differs: {campaign}")
        require(sha256(original) == expected["original_full_summary_sha256"] == expected["reaggregated_sha256"],
                f"Stored summary pair hash disagrees with receipt: {campaign}")
        pairs.append({"campaign": campaign, "bytes": len(original),
                      "sha256": sha256(original), "stored_pair_byte_identical": True})
    report = {
        "schema": "amnat_followup_receipt_saved_copy_readback_v1",
        "date_jst": "2026-12-06", "status": "PASS",
        "scope": "Saved-copy identity, ZIP integrity, actual archived receipt JSON and stored-summary byte comparison only.",
        "sources": [recovery_source, summary_source],
        "files": [recovery_result, summary_result],
        "total_zip_bytes": recovery_result["bytes"] + summary_result["bytes"],
        "immediate_zip_members_checked": len(recovery_members) + len(summary_members),
        "archived_receipt_json_objects_equal_recorded_emitted_json": True,
        "both_case_audit_hash_links_verified": True,
        "stored_summary_pairs": pairs,
        "verification_script_sha256": sha256(Path(__file__).read_bytes()),
        "runtime": {"python": platform.python_version()},
        "historical_receipt_flags_preserved": True,
        "scientific_summary_programs_executed": False,
        "bootstrap_or_permutation_executed": False,
        "new_biological_updates": 0,
        "case_semantics_reverified": False,
        "complete_external_archive_verified": False,
        "anonymous_reviewer_access_verified": False,
        "human_author_approval": False, "submission_ready": False,
        "limitations": [
            "These two receipt ZIPs extend the previous 18-copy custody check; they are not new biological evidence.",
            "Stored original/reaggregated summary JSONs match byte-for-byte; no numerical calculations were rerun here.",
            "False private-copy flags within historical archived receipts retain their original time-specific meaning.",
            "R5 companion files, runtime closure, source dependencies and reviewer access require separate evidence.",
        ],
    }
    with args.out.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"status": report["status"], "zip_files": 2,
                      "zip_bytes": report["total_zip_bytes"],
                      "members": report["immediate_zip_members_checked"],
                      "stored_summary_pairs": pairs}, indent=2))


if __name__ == "__main__":
    main()
