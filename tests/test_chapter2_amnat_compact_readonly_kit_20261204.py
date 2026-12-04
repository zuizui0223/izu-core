"""Exercise the actual exported compact kit in an isolated directory."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

import pytest

from scripts.build_chapter2_amnat_compact_readonly_kit_20261204 import build


def test_compact_author_kit_runs_from_extracted_zip(tmp_path):
    bundle = tmp_path / "kit.zip"
    receipt = build(bundle)
    assert receipt["source_files"] == 21
    assert receipt["source_bytes"] == 1102346
    assert receipt["zip_members"] == 26
    assert receipt["all_members_crc_and_exact_byte_match"]
    root = tmp_path / "extracted"
    with zipfile.ZipFile(bundle) as z:
        z.extractall(root)
    assert not (root / ".git").exists()
    env = dict(os.environ)
    for name in ("PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP"):
        env.pop(name, None)
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1")
    out = tmp_path / "readback"
    p = subprocess.run([sys.executable, "-B", "-s", str(root / "verify_readonly.py"),
                        "--out", str(out)], cwd=root, env=env,
                       capture_output=True, text=True, timeout=180)
    assert p.returncode == 0, p.stdout + "\n" + p.stderr
    result = json.loads((out / "CHECK_RECEIPT.json").read_text())
    assert result["status"] == "COMPACT_READONLY_KIT_ALL_FOUR_CHECKS_PASS"
    assert len(result["procedures"]) == 4
    assert result["new_biological_updates"] == 0
    assert result["submission_ready"] is False
    with pytest.raises(ValueError, match="existing output"):
        build(bundle)


def test_missing_source_rejects_before_archive_creation(tmp_path):
    out = tmp_path / "missing.zip"
    with pytest.raises(ValueError, match="Missing original source"):
        build(out, root=tmp_path)
    assert not out.exists()
