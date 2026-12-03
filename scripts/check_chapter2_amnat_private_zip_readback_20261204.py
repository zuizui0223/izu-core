"""Verify locally retrieved author-side ZIP copies; no downloads or biological runs."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PINS = ROOT / "docs/deposit/chapter2_amnat_pending_private_zip_readback_20261204.json"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def validated_manifest(manifest):
    rows = manifest["files"]
    require(manifest["schema"] == "amnat_pending_private_zip_readback_v1"
            and len(rows) == manifest["expected_files"], "Inventory size mismatch")
    seen = set()
    for r in rows:
        name = r["relative_path"]
        p = PurePosixPath(name)
        require(bool(name) and p.as_posix() == name and not p.is_absolute()
                and ".." not in p.parts and "\\" not in name and name != "."
                and p.suffix == ".zip" and name not in seen,
                "Unsafe or duplicate path: " + name)
        require(type(r["bytes"]) is int and r["bytes"] > 0
                and re.fullmatch(r"[0-9a-f]{64}", r["sha256"]) is not None,
                "Invalid expected identity: " + name)
        seen.add(name)
    require(sum(r["bytes"] for r in rows) == manifest["expected_bytes"],
            "Inventory byte total mismatch")
    return rows


def check_copy(root, row):
    name = row["relative_path"]
    path = root
    result = {"relative_path": name, "expected_bytes": row["bytes"],
              "expected_sha256": row["sha256"]}
    try:
        for part in PurePosixPath(name).parts:
            path = path / part
            if path.is_symlink():
                return {**result, "status": "UNSAFE_SYMLINK"}
        if not path.is_file():
            return {**result, "status": "MISSING"}
        with path.open("rb") as stream:
            if path.stat().st_size != row["bytes"]:
                return {**result, "status": "SIZE_MISMATCH",
                        "actual_bytes": path.stat().st_size}
            h = hashlib.sha256()
            n = 0
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                h.update(block)
                n += len(block)
            result.update(actual_bytes=n, actual_sha256=h.hexdigest())
            if n != row["bytes"] or h.hexdigest() != row["sha256"]:
                return {**result, "status": "HASH_OR_SIZE_MISMATCH"}
            stream.seek(0)
            with zipfile.ZipFile(stream) as z:
                names = z.namelist()
                if len(set(names)) != len(names):
                    return {**result, "status": "DUPLICATE_ZIP_MEMBERS"}
                bad = z.testzip()
                if bad is not None:
                    return {**result, "status": "CRC_MISMATCH", "member": bad}
                result["members_crc_checked"] = len(names)
            # Verify the same open byte stream again after reading its ZIP entries.
            stream.seek(0)
            final = hashlib.sha256()
            final_n = 0
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                final.update(block)
                final_n += len(block)
            if final_n != n or final.hexdigest() != h.hexdigest():
                return {**result, "status": "FILE_CHANGED_DURING_CHECK"}
        return {**result, "status": "PASS_OUTER_SHA256_AND_ZIP_CRC"}
    except (OSError, ValueError, RuntimeError, NotImplementedError, zipfile.BadZipFile) as exc:
        return {**result, "status": "READ_ERROR", "error": type(exc).__name__,
                "detail": str(exc)}


def verify(root, manifest):
    root = Path(root).resolve(strict=True)
    require(root.is_dir(), "Input root must be an existing directory")
    rows = validated_manifest(manifest)
    results = [check_copy(root, r) for r in rows]
    passed = [r for r in results if r["status"] == "PASS_OUTER_SHA256_AND_ZIP_CRC"]
    return {"status": "ALL_LISTED_PRIVATE_ZIPS_PASS" if len(passed) == len(rows)
            else "PRIVATE_COPY_CHECK_INCOMPLETE_OR_FAILED",
            "manifest_schema": manifest["schema"], "expected_files": len(rows),
            "passed_files": len(passed), "passed_bytes": sum(r["actual_bytes"] for r in passed),
            "checks": results, "missing_originals_separate": manifest["missing_originals_separate"],
            "scope": "Outer archive bytes and immediate ZIP member CRC only. "
                     "No nested science readback, source recovery, anonymous access or deposit.",
            "new_biological_updates": 0, "external_deposit": False,
            "anonymous_reviewer_access_verified": False, "submission_ready": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path,
                        help="Local retrieval root preserving manifest-relative folders")
    parser.add_argument("--out", required=True, type=Path,
                        help="New JSON receipt outside input root")
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    out = args.out.resolve()
    require(root not in (out, *out.parents), "Output must be outside input root")
    require(not args.out.exists() and not args.out.is_symlink(), "Refuse output overwrite")
    manifest_bytes = PINS.read_bytes()
    report = verify(root, json.loads(manifest_bytes))
    report["manifest_sha256"] = hashlib.sha256(manifest_bytes).hexdigest()
    with args.out.open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2, allow_nan=False)
        f.write("\n")
    print(json.dumps({k: v for k, v in report.items() if k != "checks"}, indent=2))
    return int(report["passed_files"] != report["expected_files"])


if __name__ == "__main__":
    sys.exit(main())
