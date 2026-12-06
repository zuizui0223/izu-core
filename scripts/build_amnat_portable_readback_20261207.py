"""Build a portable AUTHOR-SIDE read-only kit, not an anonymous deposit.

All included data/code are already tracked public repository blobs. The R5
original ZIP is an external input, never included or uploaded by this builder.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import tempfile
import zipfile
from scripts.build_chapter2_amnat_compact_readonly_kit_20261204 import build as build_compact

ROOT = Path(__file__).resolve().parents[1]
RUNNER = "scripts/run_amnat_portable_readback_20261207.py"
PINS = {
    "scripts/recover_r5_frozen_delta_companions_20261206.py": "2b3f243e22047e59a23f5358b95ecb9f3d04336f",
    "scripts/verify_r5_recovered_table_20261206.py": "81027ba776400de917e5e67dd199847760358b90",
    "scripts/summarize_readaptation_results_20261019.py": "539fea814e6e12347387d2badfc76e9cf6a9c8ca",
    "docs/audits/CHAPTER2_READAPTATION_DESCRIPTIVE_TABLES_20261019.json": "39d76613330b76a63b330b29166213e693fd03df",
    "docs/audits/CHAPTER2_READAPTATION_INDEPENDENT_AUDIT_20261019.json": "9643fec0a8376cbabdb7c146868be35dde58157d",
    "docs/deposit/chapter2_r5_original_preservation_20261202.json": "23b4288d05a70a2ff82fcbb6af90b807c7c1d80d",
}
REQUIREMENTS = """numpy==2.2.6
pandas==2.2.3
python-dateutil==2.9.0.post0
pytz==2025.2
tzdata==2025.2
six==1.17.0
"""
README = """# Portable read-only verification kit (author side)

This archive combines the frozen compact four-procedure verification kit with
the R5 exact companion recovery and historical table verification. It contains
only already tracked repository files and the two new packaging/runner tools.
It does not include or disclose the original R5 archive or reconstructed
independent audit. The historical source documents contain identifying
provenance. Do not give this author-side kit directly to anonymous reviewers.

Requirements: Linux and Python 3.12, sufficient disk space for the existing
370,674,547-byte original R5 ZIP and new output. Install the six pinned
packages in a fresh environment (installation may require internet). Then
extract this kit into an empty directory and run, without a repository checkout:

    python -m pip install -r requirements.txt
    python -B verify.py --r5-original /absolute/path/readaptation-checkpoint-1.zip --out /absolute/path/new-readback

Use the exact preserved original R5 ZIP, not a similarly named reassembled
archive. SHA-256:
3a8014a0706daec862a9dad46a1a211a4032e7872d2dbbc8022222de58cc1399

The output directory must not exist and must be outside the kit. It retains
reconstructed byte-exact R5 audit/delta files in a private output directory,
not in the input archive. Only the cohort manifest and 64 admitted cohort
NPZs, SUMMARY and COMPLETE are extracted for the table reconstruction.
No model producer, biological update, interval recalculation, Git history
or network retrieval is needed for the read-only procedures after installation.

Scope: Figure 1 and the common-cohort part of Figure 3, the genetic-width
event-receipt check, the known-source prediction portion of Figure 4, and
Figure 6 table recovery. Figures 2 and 5 full raw recomputation, the other
Figure 3/4 sources, remaining supplementary studies, historical numerical
environment closure, rights, complete data archive and anonymous access
are not established by this kit. No journal submission authorization.
"""


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def build(out):
    out = Path(out)
    require(not out.exists(), "choose new kit path")
    with tempfile.TemporaryDirectory(prefix="amnat-compact-") as tmp:
        p = Path(tmp) / "compact.zip"
        build_compact(p)
        with zipfile.ZipFile(p) as z:
            require(z.testzip() is None and len(z.namelist()) == len(set(z.namelist())),
                    "compact ZIP integrity")
            members = {"compact/" + name: z.read(name) for name in z.namelist()}
    for name, expected in PINS.items():
        raw = (ROOT / name).read_bytes()
        actual = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        require(actual == expected, "R5 source pin mismatch " + name)
        members["r5/" + name] = raw
    members["verify.py"] = (ROOT / RUNNER).read_bytes()
    members["README.md"] = README.encode("utf-8")
    members["requirements.txt"] = REQUIREMENTS.encode("ascii")
    inventory = {"schema": "amnat_portable_readback_v1",
                 "scope": "partial author-side; not an anonymous archive",
                 "members": [{"path": k, "bytes": len(v), "sha256": digest(v)}
                             for k, v in sorted(members.items())],
                 "r5_original_is_external": True}
    members["MANIFEST.json"] = (json.dumps(inventory, indent=2, sort_keys=True)+"\n").encode()
    with zipfile.ZipFile(out, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, raw in sorted(members.items()):
            info = zipfile.ZipInfo(name, (1980,1,1,0,0,0))
            info.external_attr = 0o100644 << 16
            z.writestr(info, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(out) as z:
        require(z.testzip() is None and z.namelist() == sorted(members)
                and all(z.read(k) == v for k,v in members.items()), "kit ZIP readback")
    print(json.dumps({"status":"PORTABLE_AUTHOR_KIT_BUILT",
                      "members":len(members), "zip_bytes":out.stat().st_size,
                      "zip_sha256":digest(out.read_bytes()), "original_r5_included":False,
                      "new_biological_updates":0, "submission_ready":False},sort_keys=True))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    build(p.parse_args().out)
