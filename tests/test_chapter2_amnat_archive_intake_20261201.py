"""Technical archive checks, not new biological inference."""
import hashlib

import pytest

from scripts.check_chapter2_amnat_archive_intake_20261201 import (
    ARCHIVES,
    TRACKED,
    check_inventory,
    inventory,
    load_manifest,
)


def manifest(name, payload, digest_key):
    digest = (
        hashlib.sha256(payload).hexdigest()
        if digest_key == "sha256"
        else hashlib.sha1(
            f"blob {len(payload)}\0".encode("ascii") + payload,
            usedforsecurity=False,
        ).hexdigest()
    )
    key = "relative_path" if digest_key == "sha256" else "path"
    return {
        "groups": {"test": 1},
        "expected_files": 1,
        "expected_bytes": len(payload),
        "files": [{key: name, "group": "test", "bytes": len(payload), digest_key: digest}],
    }


def test_source_manifests_and_open_scope():
    tracked = load_manifest(TRACKED)
    raw = load_manifest(ARCHIVES)
    assert tracked["source_commit"] == raw["source_commit"]
    assert len(inventory(tracked, "path", "git_blob_sha1")) == 56
    assert tracked["groups"]["review_pdfs"] == 8
    assert tracked["groups"]["current_figure_source"] == 6
    assert tracked["groups"]["new_pilot_endpoints"] == 2
    rows = inventory(raw, "relative_path", "sha256")
    assert len(rows) == 124
    assert raw["groups"]["registered_confirm160"] == 97
    assert sum(x["verification"] == "metadata_matches_original_receipt" for x in rows) == 111
    assert raw["metadata_only"] is True
    assert raw["submission_ready"] is False
    assert raw["raw_bytes_freshly_verified"] is False
    assert raw["external_reviewer_access_verified"] is False
    assert raw["historical_four_cohorts"]["original_zip_count"] == 521
    assert any(x["status"] == "UNRESOLVED_ORIGINAL_SHARDS_NOT_LISTED" for x in raw["gaps"])


@pytest.mark.parametrize("digest_key,path_key", [
    ("git_blob_sha1", "path"),
    ("sha256", "relative_path"),
])
def test_correct_and_corrupted_bytes(tmp_path, digest_key, path_key):
    original = b"original test bytes"
    m = manifest("nested/asset.bin", original, digest_key)
    target = tmp_path / "nested" / "asset.bin"
    target.parent.mkdir()
    pending = check_inventory(m, None, path_key, digest_key)
    assert pending["state"] == "NOT_BYTE_CHECKED"
    missing = check_inventory(m, tmp_path, path_key, digest_key)
    assert missing["checks"][0]["status"] == "MISSING"
    target.write_bytes(original)
    assert check_inventory(m, tmp_path, path_key, digest_key)["matched"] == 1
    target.write_bytes(b"X" + original[1:])
    assert check_inventory(m, tmp_path, path_key, digest_key)["checks"][0]["status"] == "HASH_MISMATCH"
    target.write_bytes(b"wrong length")
    assert check_inventory(m, tmp_path, path_key, digest_key)["checks"][0]["status"] == "SIZE_MISMATCH"


def test_path_and_manifest_safety(tmp_path):
    m = manifest("../escape", b"x", "sha256")
    with pytest.raises(ValueError, match="Unsafe"):
        inventory(m, "relative_path", "sha256")
    m = manifest("ok", b"x", "sha256")
    m["expected_bytes"] = 2
    with pytest.raises(ValueError, match="total mismatch"):
        inventory(m, "relative_path", "sha256")


def test_symlink_is_not_accepted(tmp_path):
    source = tmp_path / "source"
    source.write_bytes(b"x")
    try:
        (tmp_path / "link").symlink_to(source)
    except (OSError, NotImplementedError):
        pytest.skip("Symlinks not available")
    m = manifest("link", b"x", "sha256")
    assert check_inventory(m, tmp_path, "relative_path", "sha256")["checks"][0]["status"] == "UNSAFE_SYMLINK"


def test_pinned_tracked_blob_bytes_when_available():
    """Authenticate the snapshot's actual Git blobs, even after a later edit."""
    import subprocess
    from scripts.check_chapter2_amnat_archive_intake_20261201 import ROOT

    tracked = load_manifest(TRACKED)
    rows = inventory(tracked, "path", "git_blob_sha1")
    if not (ROOT / ".git").exists():
        pytest.skip("No Git checkout; use the documented pinned-surface verifier")
    for row in rows:
        try:
            blob = subprocess.check_output(
                ["git", "cat-file", "blob", row["git_blob_sha1"]],
                cwd=ROOT,
                stderr=subprocess.PIPE,
            )
        except (subprocess.CalledProcessError, FileNotFoundError):
            pytest.skip("Pinned historical Git blobs not all present; fetch the pinned revision")
        assert len(blob) == row["bytes"], row["path"]
        actual = hashlib.sha1(
            f"blob {len(blob)}\0".encode("ascii") + blob,
            usedforsecurity=False,
        ).hexdigest()
        assert actual == row["git_blob_sha1"], row["path"]


def test_five_expiring_source_byte_receipt_matches_intake():
    raw = load_manifest(ARCHIVES)
    receipt = load_manifest(
        ARCHIVES.with_name("chapter2_amnat_expiring_sources_readback_20261201.json")
    )
    assert receipt["source_commit"] == raw["source_commit"]
    assert receipt["downloaded_and_verified"] == 5
    assert receipt["total_original_bytes"] == 93291
    by_id = {
        r["source"]["artifact_id"]: r
        for r in raw["files"]
        if r["source"]["kind"] == "github_actions_artifact"
    }
    assert len(by_id) == 5
    assert {r["artifact_id"] for r in receipt["files"]} == set(by_id)
    for row in receipt["files"]:
        source = by_id[row["artifact_id"]]
        assert row["bytes"] == source["bytes"]
        assert row["actual_sha256"] == row["expected_sha256"] == source["sha256"]
        assert row["original_byte_match"] is True and row["zip_crc_pass"] is True
        assert len(row["member_names"]) == 2
    assert receipt["remaining_intake_assets_not_freshly_checked"] == 119
    assert receipt["fresh_founder_raw_shards_recovered"] == 0
    assert receipt["local_bundle"]["private_copy_redownload_verified"] is False
    assert receipt["external_deposit"] is False
    assert receipt["anonymous_reviewer_access_verified"] is False
    assert receipt["submission_ready"] is False
