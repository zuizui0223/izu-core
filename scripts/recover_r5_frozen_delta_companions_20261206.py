"""Recover R5 companion bytes from frozen source + complete historical delta.

No biological replay, no new intervals, no draft-release access. Recovered
bytes are admitted only when they match the historical size and SHA-256.
Keep these derivatives in private author storage; never upload draft data
to a public Actions artifact. The CI path exports only a compact receipt.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TABLES = "docs/audits/CHAPTER2_READAPTATION_DESCRIPTIVE_TABLES_20261019.json"
PRESERVATION = "docs/deposit/chapter2_r5_original_preservation_20261202.json"
AUDIT = "docs/audits/CHAPTER2_READAPTATION_INDEPENDENT_AUDIT_20261019.json"
PINNED = {
    TABLES: "39d76613330b76a63b330b29166213e693fd03df",
    PRESERVATION: "23b4288d05a70a2ff82fcbb6af90b807c7c1d80d",
    AUDIT: "9643fec0a8376cbabdb7c146868be35dde58157d",
}
ALLOWED = re.compile(r"^/groups/[0-9]+/(occupancy|directions/[MIA]/(negative|zero|positive|extinct))/(interval_95/[01]|one_sided_upper_95)$")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pinned(path):
    raw = (ROOT / path).read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    require(blob == PINNED[path], "frozen source changed: " + path)
    return json.loads(raw)


def load_source(args, preservation):
    if args.source_zip:
        with args.source_zip.open("rb") as handle:
            h = hashlib.sha256()
            for block in iter(lambda: handle.read(1024*1024), b""):
                h.update(block)
        require(args.source_zip.stat().st_size == preservation["source"]["bytes"]
                and h.hexdigest() == preservation["source"]["sha256"], "original ZIP hash mismatch")
        with zipfile.ZipFile(args.source_zip) as z:
            require(z.namelist().count("SUMMARY.json") == 1, "ambiguous SUMMARY")
            require(z.namelist().count("COMPLETE.json") == 1, "ambiguous COMPLETE")
            return z.read("SUMMARY.json"), z.read("COMPLETE.json"), "exact original ZIP"
    root = args.actions_directory
    summary = list(root.rglob("SUMMARY.json"))
    require(len(summary) == 1 and not summary[0].is_symlink(), "ambiguous SUMMARY")
    return summary[0].read_bytes(), (summary[0].parent / "COMPLETE.json").read_bytes(), "original Actions extracted members"


def restore_exact(obj, expected, output, candidates):
    # Restrict search to common historical JSON serialization conventions;
    # only cryptographic identity, not structural equivalence, admits bytes.
    seen = set()
    results = []
    for label, opts in candidates:
        data = json.dumps(obj, allow_nan=False, **opts).encode("utf-8")
        for suffix, crlf in [(b"\n", False), (b"", False), (b"\n", True), (b"", True)]:
            raw = data + suffix
            if crlf:
                raw = raw.replace(b"\n", b"\r\n")
            if len(raw) != expected["bytes"]:
                continue
            digest = sha(raw)
            if digest in seen:
                continue
            seen.add(digest)
            results.append({"format": label, "newline": bool(suffix), "crlf": crlf, "sha256": digest})
            if digest == expected["sha256"]:
                with output.open("xb") as f:
                    f.write(raw)
                return {"status": "EXACT_HISTORICAL_BYTES", "bytes": len(raw),
                        "sha256": digest, "format": label, "newline": bool(suffix), "crlf": crlf}
    return {"status": "NOT_BYTE_IDENTICAL", "expected_bytes": expected["bytes"],
            "expected_sha256": expected["sha256"], "size_matching_candidates": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--source-zip", type=Path)
    src.add_argument("--actions-directory", type=Path)
    parser.add_argument("--private-output", required=True, type=Path)
    parser.add_argument("--receipt", required=True, type=Path)
    args = parser.parse_args()
    require(not args.private_output.exists() and not args.receipt.exists(), "choose fresh output paths")
    tables = pinned(TABLES)
    preservation = pinned(PRESERVATION)
    audit = pinned(AUDIT)
    inventory = {x["name"]: x for x in preservation["original_release_inventory"]}
    producer_bytes, complete_bytes, source_kind = load_source(args, preservation)
    psha = sha(producer_bytes)
    require(len(producer_bytes) == inventory["SUMMARY.json"]["bytes"]
            and psha == inventory["SUMMARY.json"]["sha256"]
            == audit["producer_summary_sha256"] == tables["summary_sha256"], "producer identity mismatch")
    complete = json.loads(complete_bytes)
    require(complete["status"] == "PASS_ADMITTED_AND_REPLAYED"
            and complete["futures"] == 10240 and complete["summary_sha256"] == psha, "completion receipt mismatch")
    restored = json.loads(producer_bytes)
    replay = restored.pop("same_implementation_replay")
    require(replay == tables["producer_replay"] == audit["producer_replay"], "producer replay mismatch")
    require(restored["allocated"] == 10240 and restored["cohorts"] == 64
            and restored["status"] == "PASS_ARCHIVE_AND_SOURCE_LINEAGE"
            and len(restored["groups"]) == 320
            and all(g["repeats"] == 32 for g in restored["groups"]), "allocation mismatch")
    diffs = tables["interval_roundoff_differences"]
    require(len(diffs) == audit["interval_difference_count"] == 440
            and len({d["path"] for d in diffs}) == 440, "difference inventory mismatch")
    require(max(d["absolute_difference"] for d in diffs) == audit["maximum_interval_absolute_difference"],
            "max difference mismatch")
    for d in diffs:
        require(set(d) == {"path","producer","readback","absolute_difference"}
                and ALLOWED.fullmatch(d["path"]), "non-interval difference")
        components = d["path"].split("/")[1:]
        parent = restored
        for token in components[:-1]:
            parent = parent[int(token)] if isinstance(parent, list) else parent[token]
        k = int(components[-1]) if isinstance(parent, list) else components[-1]
        old, new = parent[k], d["readback"]
        require(type(old) is type(new) is float and old == d["producer"]
                and 0 < old < 1 and 0 < new < 1
                and 0 < abs(old-new) == d["absolute_difference"] <= 1e-12,
                "frozen delta mismatch: " + d["path"])
        parent[k] = new
    require(audit["independent_summary_sha256"] == tables["independent_summary_sha256"]
            == inventory["independent-raw-audit.json"]["sha256"], "independent target mismatch")
    args.private_output.mkdir(parents=True)
    canonical = [("sorted compact", {"sort_keys": True, "separators": (",", ":")}),
                 ("sorted indent 2", {"sort_keys": True, "indent": 2}),
                 ("sorted default", {"sort_keys": True}),
                 ("sorted indent 4", {"sort_keys": True, "indent": 4}),
                 ("unsorted indent 2", {"indent": 2}),
                 ("unsorted compact", {"separators": (",", ":")})]
    raw = restore_exact(restored, inventory["independent-raw-audit.json"],
                        args.private_output / "independent-raw-audit.json", canonical)
    # The table retains every difference; test direct list serialization.
    # Do not guess missing wrapper metadata or modify historical values.
    diff_unsorted = [{k: d[k] for k in ("path","readback","producer","absolute_difference")} for d in diffs]
    delta = restore_exact(diffs, inventory["admitted-interval-differences.json"],
                          args.private_output / "admitted-interval-differences.json", canonical)
    if delta["status"] != "EXACT_HISTORICAL_BYTES":
        delta = restore_exact(diff_unsorted, inventory["admitted-interval-differences.json"],
                              args.private_output / "admitted-interval-differences.json", canonical)
    receipt = {
        "schema": "r5_frozen_delta_companion_recovery_v1",
        "source_kind": source_kind, "source_pins": PINNED,
        "producer_sha256": psha, "allocated": 10240, "cohorts": 64,
        "conditional_groups": 320, "replayed_biology": False,
        "new_interval_calculations": False, "historical_deltas_applied": 440,
        "maximum_recorded_difference": audit["maximum_interval_absolute_difference"],
        "independent_raw_audit": raw, "admitted_interval_differences": delta,
        "direct_release_asset_retrieval": False,
        "recovered_draft_bytes_publicly_uploaded": False,
        "submission_ready": False,
        "status": "EXACT_INDEPENDENT_AUDIT_RECOVERY_PASS" if raw["status"] == "EXACT_HISTORICAL_BYTES"
                  else "INDEPENDENT_AUDIT_HASH_NOT_MATCHED",
    }
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    with args.receipt.open("x", encoding="utf-8") as handle:
        json.dump(receipt, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps(receipt, sort_keys=True))
    require(raw["status"] == "EXACT_HISTORICAL_BYTES", "independent target SHA-256 not reproduced")


if __name__ == "__main__":
    main()
