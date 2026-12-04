"""Authenticate the recovered 50-ZIP evolution archive; no biological execution.

Accept only the exact Actions outer ZIP from the user-identified original run.
Preserve all original members, then invoke the existing frozen read-only auditor.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
RECEIPT = ROOT / "docs/deposit/chapter2_amnat_evolution12544_actions_recovery_20261204.json"
FROZEN = "90c43f0f7b9c441bd4251d1139547e43e6d118d6"
MANIFEST = "data/design/chapter2_public_archive_manifest_20261006.json"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def file_sha(path):
    with path.open("rb") as h:
        return hashlib.file_digest(h, "sha256").hexdigest()


def verify_file(path, size, sha):
    require(path.stat().st_size == size and file_sha(path) == sha,
            "Archive identity mismatch: " + path.name)


def unique_names(z):
    names = z.namelist()
    require(len(names) == len(set(names)), "Duplicate ZIP members")
    for n in names:
        p = PurePosixPath(n)
        require(not p.is_absolute() and p.as_posix() == n and ".." not in p.parts
                and "\\" not in n and not n.endswith("/"), "Unsafe ZIP member: " + n)
    return set(names)


def copy_member(z, name, output):
    output.parent.mkdir(parents=True, exist_ok=True)
    with z.open(name) as src, output.open("xb") as dst:
        shutil.copyfileobj(src, dst, 1024 * 1024)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--outer", type=Path, required=True)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    outer = a.outer.resolve(strict=True)
    work, out = a.work.resolve(), a.out.resolve()
    require(not work.exists() and not out.exists() and work not in (out, *out.parents)
            and work not in (outer, *outer.parents) and out != outer,
            "Use new work and receipt paths; never overwrite original bytes")
    pin = json.loads(RECEIPT.read_text(encoding="utf-8"))
    op, ip = pin["outer_actions_zip"], pin["inner_build_receipt"]
    verify_file(outer, op["bytes"], op["sha256"])
    work.mkdir(parents=True, exist_ok=False)
    inner = work / ip["filename"]
    with zipfile.ZipFile(outer) as z:
        require(unique_names(z) == {inner.name, inner.name + ".receipt.json"},
                "Unexpected outer artifact inventory")
        builder = json.loads(z.read(inner.name + ".receipt.json"))
        require(builder["bundle_bytes"] == ip["bytes"] and builder["bundle_sha256"] == ip["sha256"]
                and builder["artifact_count"] == 50 and builder["raw_artifact_bytes"] == 518129082
                and builder["doi_assigned"] is False, "Original builder receipt mismatch")
        copy_member(z, inner.name, inner)
    verify_file(inner, ip["bytes"], ip["sha256"])
    manifest_bytes = subprocess.check_output(["git", "show", FROZEN + ":" + MANIFEST], cwd=ROOT)
    manifest = json.loads(manifest_bytes)
    rows = []
    raw_dir = work / "original-artifacts"
    with zipfile.ZipFile(inner) as z:
        names = unique_names(z)
        require(len(names) == 59 and z.read("PUBLIC_ARCHIVE_MANIFEST.json") == manifest_bytes,
                "Frozen manifest or inner inventory mismatch")
        original_members = {}
        for campaign, block in manifest["campaigns"].items():
            for rec in block["artifacts"]:
                name = campaign + "/" + rec["name"] + ".zip"
                original_members["raw-artifacts/" + name] = (name, rec)
        require(len(original_members) == 50 and
                {n for n in names if n.startswith("raw-artifacts/")} == set(original_members),
                "Original ZIP inventory mismatch")
        for member, (name, rec) in original_members.items():
            path = raw_dir / name
            copy_member(z, member, path)
            verify_file(path, rec["size_in_bytes"], rec["digest"].removeprefix("sha256:"))
            rows.append({"name": name, "id": rec["id"], "bytes": rec["size_in_bytes"],
                         "sha256": rec["digest"].removeprefix("sha256:")})
        for name in names - set(original_members):
            z.read(name)  # CRC for every remaining supporting member.
    require(sum(x["bytes"] for x in rows) == 518129082, "Original byte total")
    audit = out.parent / "original-case-audit.json"
    require(not audit.exists(), "Refuse existing audit output")
    subprocess.run([sys.executable, "-m", "scripts.audit_chapter2_recovered_evolution_archives_20261011",
                    "--artifact-dir", str(raw_dir), "--out", str(audit), "--repo", str(ROOT)],
                   cwd=ROOT, check=True)
    result = json.loads(audit.read_text(encoding="utf-8"))
    totals = result["totals"]
    require(result["status"] == "PASS_ORIGINAL_EVOLUTION_ARCHIVE_BYTES_SOURCE_SNAPSHOTS_AND_CASE_IDENTITY"
            and totals["original_actions_zip_count"] == 50
            and totals["original_npz_json_case_pairs"] == 12544
            and totals["original_raw_shards"] == 48
            and totals["byte_hash_size_crc_receipt_or_source_mismatches"] == 0
            and totals["exact_task_coverage"], "Frozen auditor scope")
    report = {"status": "PASS_RECOVERED_ACTIONS_BUNDLE_ALL_50_ORIGINAL_ZIPS_AND_12544_CASES",
              "outer_sha256": op["sha256"], "outer_bytes": op["bytes"],
              "inner_sha256": ip["sha256"], "inner_bytes": ip["bytes"],
              "original_zip_count": len(rows), "original_zip_bytes": sum(x["bytes"] for x in rows),
              "original_case_audit_sha256": file_sha(audit), "totals": totals,
              "scope": "Fresh authorized Actions retrieval and original receipt/source/case checks; not independent Library-copy hashing, full annual genomes, new biological replay, or new bootstrap calculation.",
              "new_biological_updates": 0, "external_deposit": False, "submission_ready": False}
    with out.open("x", encoding="utf-8") as h:
        json.dump(report, h, indent=2, allow_nan=False)
        h.write("\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
