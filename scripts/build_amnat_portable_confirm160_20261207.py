"""Build a source-only kit for original Actions genotype endpoint reaggregation."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT=Path(__file__).resolve().parents[1]
SOURCE="f7792629b35b07e93ac9c98f8feb4d3894da85eb"
AUDIT="scripts/audit_q3_confirm160_raw_20261019.py"
PIN="docs/deposit/chapter2_confirm160_original_actions_preservation_20261202.json"
NATIVE=["scripts/model3_island/"+s+".py" for s in
    ("__init__","types","history","randomness","population","reproduction")]
NATIVE+=["scripts/chapter2_q3_balanced_assurance_founders_20261018.py",
    "scripts/q3_joint_inference_20261019.py","scripts/q3_native_runner_20261019.py",
    "scripts/q3_production160_20261019.py",
    "docs/protocols/CHAPTER2_CONFIRM160_EXECUTION_20261019.json"]
README="""# Portable 160 x 160 genotype endpoint reaggregation (author side)

This package is a source-only supplement to the preserved original Actions
archives. It is not an anonymous or complete data deposit.

Use Python 3.12 with the pinned NumPy and SciPy requirements. Extract this
kit to a fresh directory, install requirements.txt in a separate virtual
environment, and run:

    python -B verify.py --archives /absolute/path/original-actions-zips --out /absolute/path/new-receipt.json

Alternatively use --parts /absolute/path/eight-author-preservation-parts.
The runner verifies the eight original preservation containers and extracts
the exact original 33 Actions ZIPs into a disposable directory.
Allow at least 4 GB free disk space. Original inputs are not altered.

The original 33 Actions ZIPs (32 worker artifacts and one aggregate) are
authenticated against the historical size and SHA-256 inventory. They are
not the distinct original draft Release raw-shard ZIP_STORED containers.
No reconstruction or verification claim is made for the unavailable Release
outer packaging.

For each original sealed NPZ snapshot the reader checks the complete member
SHA-256, task identity, original contract, parent/founder alleles and counts,
and all annual high-I/low-A traces. It recomputes all per-arm endpoint events,
the registered crossed-axis estimates and five sensitivity counts. The frozen
independent audit's founder reconstruction, event and inference functions
are reused without change. The source hashes recorded in the original
contracts are checked against the included historical files, without Git.

This is original genotype endpoint reaggregation, not a repeat of every
pedigree/origin/RNG-state validation performed by the full historical
independent Release auditor, not a new biological run, and not a restoration
experiment. No private original archives are contained in the kit.
"""


def require(ok,msg):
    if not ok:raise ValueError(msg)


def sha(b):return hashlib.sha256(b).hexdigest()


def blob(b):return hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()


def build(out):
    require(not out.exists(),"fresh output required")
    audit=(ROOT/AUDIT).read_bytes()
    pin=(ROOT/PIN).read_bytes()
    require(blob(audit)=="29b9d95ebc8484465609a999c0c47be7b0de768c","audit source")
    require(blob(pin)=="51eb815f054774c8ad28bdc982f5c0f141df1c5d","original inventory")
    members={"frozen_audit.py":audit,"original-inventory.json":pin,
        "verify.py":(ROOT/"scripts/run_amnat_portable_confirm160_20261207.py").read_bytes(),
        "README.md":README.encode(),"requirements.txt":b"numpy==2.2.6\nscipy==1.15.3\n"}
    for p in sorted(NATIVE):
        raw=subprocess.check_output(["git","show",SOURCE+":"+p],cwd=ROOT)
        members["source/"+p]=raw
    pins={"schema":"amnat_portable_confirm160_v1","source_commit":SOURCE,
        "members":[{"path":p,"bytes":len(b),"sha256":sha(b)} for p,b in sorted(members.items())]}
    members["MANIFEST.json"]=(json.dumps(pins,sort_keys=True,indent=2)+"\n").encode()
    with zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for n,b in sorted(members.items()):
            i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.external_attr=0o100644<<16
            z.writestr(i,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(out) as z:
        require(z.testzip() is None and z.namelist()==sorted(members) and
                all(z.read(n)==b for n,b in members.items()),"kit readback")
    print(json.dumps({"status":"PORTABLE_CONFIRM160_KIT_BUILT","members":len(members),
        "frozen_provenance_files":len(NATIVE),"bytes":out.stat().st_size,
        "sha256":sha(out.read_bytes()),"original_data_included":False},sort_keys=True))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True);build(p.parse_args().out)
