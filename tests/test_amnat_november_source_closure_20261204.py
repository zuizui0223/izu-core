"""Freeze the historical November source closure and verify saved gzip provenance.

Only read tracked source and compressed CSV bytes. Never import/run a producer.
The plaintext Git hashes refer to the original historical result commits, so
this check requires no historical Git checkout.
"""
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PIN = ROOT / "docs/deposit/chapter2_amnat_november_source_closure_20261204.json"


def git_blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw,
                         usedforsecurity=False).hexdigest()


def test_historical_november_source_and_plaintext_identity():
    pins = json.loads(PIN.read_text(encoding="utf-8"))
    assert len(pins["files"]) == 15
    for row in pins["files"]:
        assert git_blob((ROOT / row["path"]).read_bytes()) == row["git_blob_sha1"], row["path"]
    for row in pins["families"]:
        raw = (ROOT / row["gzip_path"]).read_bytes()
        assert len(raw) == row["gzip_bytes"]
        assert git_blob(raw) == row["gzip_blob"]
        plain = gzip.decompress(raw)
        assert len(plain) == row["plain_csv_bytes"], row["family"]
        assert git_blob(plain) == row["normalized_csv_blob"], row["family"]
        assert len(list(csv.DictReader(io.StringIO(plain.decode("utf-8"))))) == row["paths"]
