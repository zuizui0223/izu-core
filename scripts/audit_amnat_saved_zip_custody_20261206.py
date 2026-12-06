#!/usr/bin/env python3
"""Authenticate materialized saved ZIP copies without running biological code.

Required input root contains the directory layout recorded in the frozen
17-file manifest. This reader does not download, modify, extract or repack ZIPs.
Source manifests are pinned by Git blob; original scientific receipts are not
rewritten. An optional prior attempt records a resolved comparison-target error.
"""
import argparse
import hashlib
import io
import json
import platform
import sys
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
PENDING_PATH = "docs/deposit/chapter2_amnat_pending_private_zip_readback_20261204.json"
ACTIONS_PATH = "docs/deposit/chapter2_amnat_evolution12544_actions_recovery_20261204.json"
ORIGINAL_PATH = "data/design/chapter2_public_archive_manifest_20261006.json"
PINS = {
    "pending": "f8c3e8d3b47f9646da433bf35b783b39eef923ec",
    "actions": "deb152bbd52037920320347f0a6fa975bec97b8f",
    "original": "835b76e24bf5b3ca729a8c42cbea0bc7a7a39cd4",
}
EVOLUTION_RELATIVE = "evolution12544-20261204/chapter2-public-archive-20261006-actions-38136144236.zip"
HISTORICAL_INNER_SHA = "0596de11afea2f9f0b5a781f6d0ddd1fa7ea772f048ec0ccfc06e9ecbbf60695"

def digest_stream(stream):
    h = hashlib.sha256()
    while block := stream.read(1024 * 1024):
        h.update(block)
    return h.hexdigest()

def sha256_file(path):
    with path.open("rb") as stream:
        return digest_stream(stream)

def pinned_json(path, key, repo_path):
    data = path.read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
    if blob != PINS[key]:
        raise ValueError(f"Pinned source mismatch for {repo_path}: {blob}")
    return json.loads(data), {
        "repository": "zuizui0223/izu-core", "path": repo_path, "git_blob": blob,
        "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
    }

def check_zip(expected, root, source=None):
    path = root / expected["relative_path"]
    result = {
        "relative_path": expected["relative_path"],
        "expected_bytes": expected["bytes"], "expected_sha256": expected["sha256"],
        "materialized": path.is_file(), "size_matched": False,
        "sha256_matched": False, "zip_crc_passed": False, "status": "BLOCKED",
    }
    if source:
        result["saved_copy_identity"] = {
            k: source.get(k) for k in ["library_file_id", "file_id", "version_id"]
        }
    if not path.is_file():
        result["failure"] = "Selected saved copy was not materialized."
        return result
    result["observed_bytes"] = path.stat().st_size
    result["observed_sha256"] = sha256_file(path)
    result["size_matched"] = result["observed_bytes"] == expected["bytes"]
    result["sha256_matched"] = result["observed_sha256"] == expected["sha256"]
    try:
        with zipfile.ZipFile(path) as archive:
            infos = archive.infolist()
            counts = Counter(x.filename for x in infos)
            result["zip_member_count"] = len(infos)
            result["zip_file_member_count"] = sum(not x.is_dir() for x in infos)
            result["zip_uncompressed_bytes"] = sum(x.file_size for x in infos)
            result["zip_duplicate_names"] = sorted(n for n, count in counts.items() if count > 1)
            bad = archive.testzip()
            result["zip_crc_first_bad_member"] = bad
            result["zip_crc_passed"] = bad is None
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as exc:
        result["failure"] = f"{type(exc).__name__}: {exc}"
    result["status"] = "PASS" if all(result[k] for k in
        ["size_matched", "sha256_matched", "zip_crc_passed"]) else "FAIL"
    return result

def audit_evolution(root, actions, original, original_source):
    outer_expected = actions["outer_actions_zip"]
    expected = {
        "relative_path": EVOLUTION_RELATIVE,
        "bytes": outer_expected["bytes"], "sha256": outer_expected["sha256"],
    }
    result = check_zip(expected, root)
    if result["status"] != "PASS":
        return result
    target = actions["inner_build_receipt"]
    historical = actions["historical_distinct_outer_container"]
    if historical["sha256"] != HISTORICAL_INNER_SHA:
        raise ValueError("Historical assembly identity unexpectedly changed")
    raw_expected = {}
    for campaign, campaign_data in original["campaigns"].items():
        for item in campaign_data["artifacts"]:
            raw_expected[f"raw-artifacts/{campaign}/{item['name']}.zip"] = item
    if len(raw_expected) != 50:
        raise ValueError("Original manifest must contain exactly 50 distinct ZIP identities")
    with zipfile.ZipFile(root / EVOLUTION_RELATIVE) as outer:
        info = outer.getinfo(target["filename"])
        with outer.open(info) as stream:
            inner_sha = digest_stream(stream)
        embedded_bytes = outer.read(target["filename"] + ".receipt.json")
        embedded = json.loads(embedded_bytes)
        result["actions_inner_archive"] = {
            "member": target["filename"],
            "expected_bytes": target["bytes"], "observed_bytes": info.file_size,
            "expected_sha256": target["sha256"], "observed_sha256": inner_sha,
            "size_and_hash_match": info.file_size == target["bytes"] and inner_sha == target["sha256"],
            "original_embedded_receipt_sha256": hashlib.sha256(embedded_bytes).hexdigest(),
            "embedded_receipt_matches": embedded["bundle_sha256"] == inner_sha
                and embedded["bundle_bytes"] == info.file_size,
        }
        result["distinct_historical_assembly"] = {
            "bytes": historical["bytes"], "sha256": historical["sha256"],
            "matches_current_actions_inner": historical["sha256"] == inner_sha,
            "retrieved_in_this_readback": False,
            "identity_rule": historical["identity_rule"],
        }
        rows = []
        with outer.open(info) as stream:
            with zipfile.ZipFile(stream) as inner:
                infos = inner.infolist()
                duplicate_names = [n for n, c in Counter(x.filename for x in infos).items() if c > 1]
                observed_raw = {x.filename for x in infos if x.filename.startswith("raw-artifacts/") and x.filename.endswith(".zip")}
                manifest_bytes = inner.read("PUBLIC_ARCHIVE_MANIFEST.json")
                manifest_matches = hashlib.sha256(manifest_bytes).hexdigest() == original_source["sha256"]
                checked_members = 0
                for member in sorted(infos, key=lambda x: x.header_offset):
                    data = inner.read(member)
                    checked_members += 1
                    if member.filename not in raw_expected:
                        continue
                    expected_raw = raw_expected[member.filename]
                    actual_sha = hashlib.sha256(data).hexdigest()
                    with zipfile.ZipFile(io.BytesIO(data)) as raw:
                        bad = raw.testzip()
                        raw_members = len(raw.infolist())
                    row = {
                        "member": member.filename,
                        "artifact_id": expected_raw["id"],
                        "expected_bytes": expected_raw["size_in_bytes"],
                        "observed_bytes": len(data),
                        "expected_sha256": expected_raw["digest"].removeprefix("sha256:"),
                        "observed_sha256": actual_sha,
                        "immediate_member_count": raw_members,
                        "crc_first_bad_member": bad,
                        "crc_passed": bad is None,
                    }
                    row["status"] = "PASS" if (
                        row["expected_bytes"] == row["observed_bytes"]
                        and row["expected_sha256"] == row["observed_sha256"]
                        and row["crc_passed"]
                    ) else "FAIL"
                    rows.append(row)
                result["original_zip_identity_readback"] = {
                    "frozen_manifest": original_source,
                    "embedded_frozen_manifest_matches": manifest_matches,
                    "expected_original_zip_count": 50,
                    "observed_original_zip_count": len(observed_raw),
                    "missing_original_zip_members": sorted(set(raw_expected) - observed_raw),
                    "extra_original_zip_members": sorted(observed_raw - set(raw_expected)),
                    "duplicate_inner_member_names": duplicate_names,
                    "inner_members_crc_read_checked": checked_members,
                    "original_zip_bytes": sum(x["observed_bytes"] for x in rows),
                    "original_zip_members_crc_read_checked": sum(x["immediate_member_count"] for x in rows),
                    "all_originals_match": manifest_matches and not duplicate_names
                        and set(raw_expected) == observed_raw and len(rows) == 50
                        and all(x["status"] == "PASS" for x in rows),
                    "members": rows,
                    "case_receipt_semantics_rechecked": False,
                    "nested_npz_array_crcs_rechecked": False,
                    "scientific_summary_recomputed": False,
                }
    checks = result["actions_inner_archive"]
    result["status"] = "PASS" if checks["size_and_hash_match"] and checks["embedded_receipt_matches"] and result["original_zip_identity_readback"]["all_originals_match"] else "FAIL"
    return result

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", type=Path, default=REPO_ROOT / PENDING_PATH)
    p.add_argument("--actions-recovery", type=Path, default=REPO_ROOT / ACTIONS_PATH)
    p.add_argument("--original-manifest", type=Path, default=REPO_ROOT / ORIGINAL_PATH)
    p.add_argument("--root", required=True, type=Path)
    p.add_argument("--listing", type=Path)
    p.add_argument("--transfer", type=Path)
    p.add_argument("--prior-attempt", type=Path)
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    if args.out.exists():
        raise ValueError("Output already exists; choose a new receipt path")
    manifest, manifest_source = pinned_json(args.manifest, "pending", PENDING_PATH)
    actions, actions_source = pinned_json(args.actions_recovery, "actions", ACTIONS_PATH)
    original, original_source = pinned_json(args.original_manifest, "original", ORIGINAL_PATH)
    sources = {}
    if args.listing:
        listed = json.loads(args.listing.read_text())["structuredContent"]
        sources = {x["path"].removeprefix("/izu-core-verified-originals/"): x
                   for x in listed["items"] if x["kind"] == "file"}
    rows = []
    for expected in manifest["files"]:
        row = check_zip(expected, args.root, sources.get(expected["relative_path"]))
        rows.append(row)
        print(f"{row['status']}: {row['relative_path']}", flush=True)
    evolution = audit_evolution(args.root, actions, original, original_source)
    print(f"{evolution['status']}: {EVOLUTION_RELATIVE}", flush=True)
    attempts = []
    if args.prior_attempt:
        previous = json.loads(args.prior_attempt.read_text())
        old = previous["additional_evolution_wrapper"]
        attempts.append({
            "attempt": 1,
            "receipt_sha256": sha256_file(args.prior_attempt),
            "recorded_status": old["status"],
            "observed_actions_inner_sha256": old["inner_evolution_archive"]["observed_sha256"],
            "incorrect_comparison_target_sha256": old["inner_evolution_archive"]["expected_sha256"],
            "diagnosis": "The earlier reader compared the Actions-produced inner ZIP to the distinct 2026-10-11 assembly pin. The source recovery receipt already distinguishes both assemblies.",
            "correction": "Read the Actions-specific expected hash from the pinned recovery receipt and retain the historical assembly identity separately; no original pin or file is changed.",
            "reverification": "Actions outer and inner identities, embedded receipt, frozen manifest and all 50 original ZIP hashes and immediate CRCs checked.",
            "historical_assembly_retrieved_in_this_readback": False,
            "resolved": evolution["status"] == "PASS",
        })
    report = {
        "schema": "amnat_private_zip_independent_saved_copy_readback_v1",
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "date_jst": "2026-12-06",
        "status": "PASS" if all(x["status"] == "PASS" for x in rows) and evolution["status"] == "PASS" else "FAIL",
        "scope": "Author-only saved-copy identity and ZIP integrity. Frozen 17-copy batch: outer size/SHA256 and immediate CRC. Additional Actions evolution wrapper: specific outer/inner pins, original embedded receipt, frozen manifest, all 50 original ZIP hashes and immediate member CRCs. No scientific calculations.",
        "source_manifest": manifest_source,
        "actions_recovery_source": actions_source,
        "historical_source_files_modified": False,
        "frozen_batch": {
            "expected_files": manifest["expected_files"], "expected_bytes": manifest["expected_bytes"],
            "observed_total_bytes": sum(x.get("observed_bytes", 0) for x in rows),
            "passed": sum(x["status"] == "PASS" for x in rows),
            "failed": sum(x["status"] == "FAIL" for x in rows),
            "blocked": sum(x["status"] == "BLOCKED" for x in rows),
            "all_verified": all(x["status"] == "PASS" for x in rows),
            "results": rows,
        },
        "additional_evolution_wrapper": evolution,
        "comparison_attempts": attempts,
        "verification_script_sha256": sha256_file(Path(__file__)),
        "runtime": {"python": sys.version.split()[0], "platform": platform.platform()},
        "limitations": [
            "The byte-identity checks do not rerun case-level source receipts, NPZ array checks, scientific summaries, bootstrap or biological simulation.",
            "The frozen historical records remain unchanged; this receipt updates only the custody status of explicitly checked saved copies.",
            "The historical 0596de assembly is distinct and was not retrieved in this readback.",
            "Eight standalone R5 Release companions remain outside this verification and have not been newly retrieved.",
            "Alternative Release packaging, complete dependency closure and anonymous reviewer access are not verified.",
            "No journal submission, public deposit or sharing change was performed.",
        ],
        "new_biological_execution": False, "complete_archive_verified": False,
        "anonymous_reviewer_access_verified": False, "human_review_complete": False,
        "submission_ready": False,
    }
    if args.transfer:
        report["transfer_receipt_sha256"] = sha256_file(args.transfer)
    if args.listing:
        report["listing_snapshot_sha256"] = sha256_file(args.listing)
    with args.out.open("x") as stream:
        stream.write(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"receipt": str(args.out), "passed_frozen": report["frozen_batch"]["passed"],
                      "evolution_status": evolution["status"], "status": report["status"]}))
    return 0 if report["status"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
