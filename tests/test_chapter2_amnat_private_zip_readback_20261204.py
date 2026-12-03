"""Synthetic ZIP integrity fixtures only; no biological data execution."""
import hashlib
import json
import zipfile

import pytest

from scripts.check_chapter2_amnat_private_zip_readback_20261204 import (
    PINS, validated_manifest, verify,
)


def fixture(root):
    folder = root / "cohort"
    folder.mkdir()
    path = folder / "original.zip"
    with zipfile.ZipFile(path, "x") as z:
        z.writestr("sample.txt", b"fixture only")
    raw = path.read_bytes()
    return path, {"schema": "amnat_pending_private_zip_readback_v1",
                  "expected_files": 1, "expected_bytes": len(raw),
                  "files": [{"relative_path": "cohort/original.zip",
                             "bytes": len(raw),
                             "sha256": hashlib.sha256(raw).hexdigest()}],
                  "missing_originals_separate": []}


def test_current_inventory():
    m = json.loads(PINS.read_text())
    assert len(validated_manifest(m)) == 17
    assert m["expected_bytes"] == 698365836
    assert not any(r["independent_library_copy_sha256_crc_verified"] for r in m["files"])


def test_original_and_changed_copy(tmp_path):
    path, manifest = fixture(tmp_path)
    r = verify(tmp_path, manifest)
    assert r["status"] == "ALL_LISTED_PRIVATE_ZIPS_PASS"
    assert r["passed_files"] == 1 and r["new_biological_updates"] == 0
    assert r["submission_ready"] is False
    raw = bytearray(path.read_bytes())
    raw[0] ^= 1
    path.write_bytes(raw)
    r = verify(tmp_path, manifest)
    assert r["checks"][0]["status"] == "HASH_OR_SIZE_MISMATCH"
    path.unlink()
    assert verify(tmp_path, manifest)["checks"][0]["status"] == "MISSING"


def test_crc_failure_even_with_matching_outer_digest(tmp_path):
    path, manifest = fixture(tmp_path)
    raw = path.read_bytes().replace(b"fixture only", b"fixture bad!")
    path.write_bytes(raw)
    manifest["files"][0]["sha256"] = hashlib.sha256(raw).hexdigest()
    assert verify(tmp_path, manifest)["checks"][0]["status"] == "CRC_MISMATCH"


def test_unsafe_or_duplicate_manifest_paths(tmp_path):
    _, m = fixture(tmp_path)
    m["files"][0]["relative_path"] = "../outside.zip"
    with pytest.raises(ValueError, match="Unsafe or duplicate"):
        validated_manifest(m)
