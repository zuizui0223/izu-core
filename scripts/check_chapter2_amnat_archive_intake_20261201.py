"""Read-only, author-side validation of pinned AmNat candidate source bytes.

This is NOT a data-deposit client, anonymity checker, biological rerun or
complete dependency manifest. It never fetches, uploads, extracts, or modifies
the input files. An exact-byte match does not resolve the manifest's open gaps.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_DIR = ROOT / "docs" / "deposit"
TRACKED = MANIFEST_DIR / "chapter2_amnat_review_surface_20261201.json"
ARCHIVES = MANIFEST_DIR / "chapter2_amnat_archive_intake_20261201.json"


def load_manifest(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def inventory(manifest: dict, path_key: str, digest_key: str) -> list[dict]:
    rows = manifest["files"]
    names = set()
    size = 0
    groups = {}
    digest_length = 64 if digest_key == "sha256" else 40
    if not isinstance(rows, list) or not rows:
        raise ValueError("Empty manifest")
    for row in rows:
        name = row[path_key]
        if not isinstance(name, str):
            raise ValueError("Invalid path")
        p = PurePosixPath(name)
        if (
            not name
            or p.is_absolute()
            or p.as_posix() != name
            or "\\" in name
            or ".." in p.parts
            or name == "."
            or name in names
        ):
            raise ValueError(f"Unsafe or repeated manifest path: {name}")
        names.add(name)
        if type(row["bytes"]) is not int or row["bytes"] < 0:
            raise ValueError(f"Invalid byte count: {name}")
        if not re.fullmatch("[0-9a-f]{" + str(digest_length) + "}", row[digest_key]):
            raise ValueError(f"Invalid digest: {name}")
        size += row["bytes"]
        group = row["group"]
        groups[group] = groups.get(group, 0) + 1
    if len(rows) != manifest["expected_files"] or size != manifest["expected_bytes"]:
        raise ValueError("Manifest total mismatch")
    if groups != manifest["groups"]:
        raise ValueError("Manifest group mismatch")
    return rows


def check_file(root: Path, row: dict, path_key: str, digest_key: str) -> dict:
    name = row[path_key]
    root = root.resolve(strict=True)
    path = root / PurePosixPath(name)
    result = {"path": name, "group": row["group"]}
    # Never follow symlinks, including symlinked parent directories.
    cursor = root
    for component in PurePosixPath(name).parts:
        cursor /= component
        if cursor.is_symlink():
            return {**result, "status": "UNSAFE_SYMLINK"}
    if not path.is_file():
        return {**result, "status": "MISSING"}
    actual_size = path.stat().st_size
    if actual_size != row["bytes"]:
        return {**result, "status": "SIZE_MISMATCH", "actual_bytes": actual_size}
    sha256 = hashlib.sha256()
    blob = hashlib.sha1(usedforsecurity=False) if digest_key == "git_blob_sha1" else None
    if blob is not None:
        blob.update(f"blob {actual_size}\0".encode("ascii"))
    actual_read = 0
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            actual_read += len(block)
            sha256.update(block)
            if blob is not None:
                blob.update(block)
    if actual_read != actual_size:
        return {**result, "status": "SIZE_CHANGED_DURING_READ", "actual_bytes": actual_read}
    digest = sha256.hexdigest() if blob is None else blob.hexdigest()
    return {
        **result,
        "status": "MATCH" if digest == row[digest_key] else "HASH_MISMATCH",
        "bytes_read": actual_read,
        "actual_sha256": sha256.hexdigest(),
        **({"actual_git_blob_sha1": digest} if blob is not None else {}),
    }


def check_inventory(manifest: dict, root: Path | None, path_key: str, digest_key: str) -> dict:
    rows = inventory(manifest, path_key, digest_key)
    if root is None:
        return {
            "state": "NOT_BYTE_CHECKED",
            "expected_files": len(rows),
            "matched": 0,
            "checks": [],
        }
    if not root.is_dir():
        raise ValueError("Input root is not an existing directory")
    checks = [check_file(root, row, path_key, digest_key) for row in rows]
    matched = sum(r["status"] == "MATCH" for r in checks)
    return {
        "state": "ALL_LISTED_BYTES_MATCH" if matched == len(rows) else "MISSING_OR_MISMATCH",
        "expected_files": len(rows),
        "matched": matched,
        "checks": checks,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=ROOT)
    parser.add_argument("--archive-root", type=Path, help="Authorized local originals in manifest-relative subdirectories")
    args = parser.parse_args()
    tracked = load_manifest(TRACKED)
    raw = load_manifest(ARCHIVES)
    if tracked["source_commit"] != raw["source_commit"]:
        raise ValueError("Pinned source commit disagreement")
    a = check_inventory(tracked, args.repo_root, "path", "git_blob_sha1")
    b = check_inventory(raw, args.archive_root, "relative_path", "sha256")
    report = {
        "status": "AUTHOR_SIDE_PARTIAL_INTAKE_ONLY",
        "source_commit": tracked["source_commit"],
        "tracked_review_surface": a,
        "candidate_original_archives": b,
        "unresolved_scope_gaps": raw["gaps"],
        "external_reviewer_access_verified": False,
        "submission_ready": False,
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    # Failure is a byte/availability problem in the supplied roots, not
    # a scientific rejection. A successful partial check is never a submission gate.
    return int(a["state"] != "ALL_LISTED_BYTES_MATCH" or b["state"] == "MISSING_OR_MISMATCH")


if __name__ == "__main__":
    raise SystemExit(main())
