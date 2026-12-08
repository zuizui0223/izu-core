"""Build source-only readback kit; original private backups remain external."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT=Path(__file__).resolve().parents[1]
Q1="0e5424f8ce47401a1a5049613a39021392d4a2bb"
MATCHED="92b90059e1039eb6cf62bc0b08924a56173c726e"
DESIGN="data/design/chapter2_q1_fresh_founder_generality_20261016.json"
Q1PRODUCER="scripts/run_chapter2_q1_fresh_founders_20261016.py"
Q1SUMMARY="scripts/summarize_chapter2_q1_fresh_founders_20261016.py"
CURRENT={
 "scripts/check_chapter2_q1_aggregate_readback_20261201.py":"efad3dd42c0098f00ee6da7684c1eb55e8f5affe",
 "scripts/audit_chapter2_two_propositions_20261016.py":"db52950844cec285c86352cc408b8fdbfc727181",
 Q1SUMMARY:"ca6e81dfade36f35015a69f89dee830dfdaa8fbd",
 "docs/CHAPTER2_TWO_PROPOSITION_EVIDENCE_RECEIPT_20261016.json":"c62ced9df7962de456f40450af13adfde65bb2a0",
 "docs/deposit/chapter2_amnat_q1_original_recovery_20261201.json":"7ee79892d722b726f488c428b340ffd9f6a2d7e9",
 "docs/deposit/chapter2_amnat_expiring_sources_readback_20261201.json":"4302c9856ee637877132a4c86ebfccd4ed3c6670",
 "scripts/audit_matched_AI_repeatability_20261019.py":"cd243fbe480759873fa326ab5252092112ec932e",
 "docs/audits/CHAPTER2_MATCHED_AI_REPEATABILITY_20261019.json":"21eef70390408c8d6ebd2c8fa597798875372fa4",
 "data/results/model3_joint_syndrome_finite_frozen_20261004.json":"e2ff1635424643eb7418abce2f784c17b2c24f08",
 "scripts/audit_amnat_bridge_repeatability_upload_20261204.py":"db1259a994bd92d6243336e7b160807549a65eaf",
 "scripts/verify_chapter2_figure3_original_bridge_intake_20261015.py":"288dad53a626001149b7ccd77e9d83379e0d36a0",
 "docs/deposit/chapter2_figure3_original_bridge_17artifact_intake_20261015.json":"d1da110d20077003a4772e507fae97bd0fc6955a",
 "data/results/model3_ch2_bridge_summary_20260927/summary.json":"a0fdb9ccba5c2f9c3e564c3e4a1b205ab8693322",
 "data/results/chapter2_history_demography_repeatability_audit_20261003.json":"a26b66a440969d9b8946c32701bfb94fc161fa0f"}
README="""# Portable Q1 / repeatability readback kit (author side)

No biological producers are executed. Install requirements.txt in a fresh
Python 3.11 environment outside the extracted kit, then use verify.py.
Original inputs are external and immutable. Choose a fresh output file.

    python -B verify.py --aggregate /path/q1-new-founder-registered-complete-readout.zip --out /path/aggregate.json
    python -B verify.py --matched /path/four-original-matched-zips --out /path/matched.json
    python -B verify.py --q1-raw /path/izu_core_q1_1088_original_raw_backup_20261016.zip --out /path/q1-raw.json
    python -B verify.py --bridge /path/original-17-zip-bridge-bundle.zip --out /path/bridge.json

The aggregate route verifies all four original 8x8 D matrices, crossed
bootstrap intervals and registered 3/4 (inconclusive conjunction).
It does not read the 1088 raw trajectories or independently verify nulls.
The raw route requires the exact recovered 47,405,526-byte author backup
and uses the historical source, strengthened complete-case founder gate,
and original retrospective fixed-A contrast reader. The matched route
checks all four original endpoint/log ZIPs and the historical 12,288-arm
readout, including all central-start counts. It uses the frozen
summarize_records function without Git at runtime. The bridge route uses
the existing frozen 17-ZIP endpoint reader and point-estimate routine,
not new bootstrap/permutation inference or full annual genomes.

These experiments and cohorts are distinct; do not sum them as independent
biological trials. The portable kit does not include raw backup bytes.
It is for author-side checks, not an anonymous or complete data deposit.
"""


def require(ok,msg):
    if not ok:raise ValueError(msg)


def sha(b):return hashlib.sha256(b).hexdigest()


def blob(b):return hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()


def git(*a):return subprocess.check_output(["git",*a],cwd=ROOT)


def build(out):
    require(not out.exists(),"new output")
    members={"verify.py":(ROOT/"scripts/run_amnat_portable_q1_repeatability_20261207.py").read_bytes(),
        "README.md":README.encode(),"requirements.txt":b"numpy==2.3.5\nscipy==1.17.1\npsutil==7.2.2\nthreadpoolctl==3.8.0\n"}
    for p,h in CURRENT.items():
        b=(ROOT/p).read_bytes();require(blob(b)==h,"current pinned input "+p)
        members[p]=b
    files=[Q1PRODUCER,"scripts/run_chapter2_assurance_generality.py",
        "scripts/run_model3_persistent_isolation.py","data/design/model3_ch2_bridge_20260927.json",
        "data/design/chapter2_assurance_generality_20261006.json",DESIGN]
    files+=sorted(p for p in git("ls-tree","-r","--name-only",Q1,"scripts/model3_island").decode().splitlines() if p.endswith(".py"))
    historical={}
    for p in files:
        b=git("show",Q1+":"+p);historical[p]=sha(b);members["q1/"+p]=b
    recovered=json.loads(members["docs/deposit/chapter2_amnat_q1_original_recovery_20261201.json"])
    require(sha(json.dumps(historical,sort_keys=True,separators=(",",":")).encode())==
        recovered["readback"]["source_manifest_sha256"],"original Q1 source manifest")
    require(historical[DESIGN]==recovered["readback"]["design_sha256"],"original Q1 design")
    init=git("show",Q1+":scripts/__init__.py");members["q1/scripts/__init__.py"]=init;members["scripts/__init__.py"]=init
    orig=git("show",Q1+":"+Q1SUMMARY);require(blob(orig)=="8d21521a26c840e308c5494261c63686fce16bcf","original summary code")
    members["q1/scripts/historical_q1_summary.py"]=orig
    for p in (Q1SUMMARY,"scripts/audit_chapter2_two_propositions_20261016.py",
        "docs/CHAPTER2_TWO_PROPOSITION_EVIDENCE_RECEIPT_20261016.json"):
        members["q1/"+p]=members[p]
    members[DESIGN]=members["q1/"+DESIGN]
    ref=json.loads(members["docs/audits/CHAPTER2_MATCHED_AI_REPEATABILITY_20261019.json"])
    for p,h in ref["input_sha256"].items():
        b=members[p] if p in members else git("show",MATCHED+":"+p)
        require(sha(b)==h,"matched source identity "+p)
        members["matched/"+p]=b
    members["SOURCE_MANIFEST.json"]=(json.dumps({"q1_historical_commit":Q1,"q1_source_sha256":historical,
        "matched_historical_commit":MATCHED,"matched_source_sha256":ref["input_sha256"]},sort_keys=True,indent=2)+"\n").encode()
    inv={"schema":"amnat_portable_q1_repeatability_v1","members":[{"path":p,"bytes":len(b),"sha256":sha(b)} for p,b in sorted(members.items())]}
    members["MANIFEST.json"]=(json.dumps(inv,sort_keys=True,indent=2)+"\n").encode()
    with zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for n,b in sorted(members.items()):
            i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.external_attr=0o100644<<16
            z.writestr(i,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(out) as z:
        require(z.testzip() is None and z.namelist()==sorted(members) and all(z.read(n)==b for n,b in members.items()),"kit readback")
    print(json.dumps({"status":"PORTABLE_Q1_REPEATABILITY_KIT_BUILT","members":len(members),
        "q1_original_source_files":len(historical),"bytes":out.stat().st_size,"sha256":sha(out.read_bytes()),
        "private_raw_data_included":False},sort_keys=True))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    build(p.parse_args().out)
