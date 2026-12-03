"""Check saved AmNat endpoint evidence without running biological producers."""
import pytest

from scripts.check_chapter2_amnat_november_endpoints_20261203 import (
    ROOT, PILOT, BRIDGE, read_rows, pilot_report, bridge_report, check,
)


def test_saved_november_endpoint_reaggregation():
    report = check()
    assert report["status"] == "SAVED_NOVEMBER_ENDPOINT_REAGGREGATION_PASS"
    assert report["pilot"]["paths"] == 64
    assert report["pilot"]["native_only"] == 17
    assert report["pilot"]["pooled_only"] == 1
    assert report["bridge"]["source_paths"] == 256
    assert report["bridge"]["source_blocks"] == 32
    assert all(g["compression"] < 0 for g in report["bridge"]["gap_comparisons"])
    assert report["new_biological_updates"] == 0
    assert report["submission_ready"] is False


def test_missing_or_changed_original_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="Missing/unsafe"):
        read_rows(tmp_path, PILOT)
    p = tmp_path / PILOT
    p.parent.mkdir(parents=True)
    raw = bytearray((ROOT / PILOT).read_bytes())
    raw[-1] ^= 1
    p.write_bytes(raw)
    with pytest.raises(ValueError, match="identity mismatch"):
        read_rows(tmp_path, PILOT)


def test_repeated_or_missing_allocation_rejected():
    p = read_rows(ROOT, PILOT)
    b = read_rows(ROOT, BRIDGE)
    with pytest.raises(ValueError, match="allocation mismatch"):
        pilot_report(p + [p[0]])
    with pytest.raises(ValueError, match="Incomplete"):
        bridge_report(b[:-1])
