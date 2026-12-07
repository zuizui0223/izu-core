"""Run six read-only procedures on an extracted portable author-side kit."""
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
R5_BYTES = 370674547
R5_SHA = "3a8014a0706daec862a9dad46a1a211a4032e7872d2dbbc8022222de58cc1399"
TABLE_SHA = "2a4d0df379b04000faf3010ccb31ec861270542d5eb02e2ff54ced851a43268f"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def safe_relative(name):
    p = PurePosixPath(name)
    require(p.as_posix()==name and not p.is_absolute() and ".." not in p.parts
            and "\\" not in name and name!=".", "unsafe path "+name)
    return p


def verify_kit():
    manifest=json.loads((ROOT/"MANIFEST.json").read_bytes())
    require(manifest["schema"]=="amnat_portable_readback_v1","manifest schema")
    rows=manifest["members"]
    names=[r["path"] for r in rows]
    require(len(set(names))==len(names) and "MANIFEST.json" not in names,"duplicate manifest entry")
    actual=set()
    for p in ROOT.rglob("*"):
        require(not p.is_symlink(),"kit symlink")
        if p.is_file():
            actual.add(p.relative_to(ROOT).as_posix())
    require(actual==set(names)|{"MANIFEST.json"},"kit inventory mismatch")
    for row in rows:
        raw=(ROOT/safe_relative(row["path"])).read_bytes()
        require(len(raw)==row["bytes"] and sha(raw)==row["sha256"],"kit hash mismatch "+row["path"])
    return len(rows)+1


def invoke(script,args,cwd,log):
    env=dict(os.environ)
    for key in ("PYTHONPATH","PYTHONHOME","PYTHONSTARTUP"):
        env.pop(key,None)
    env.update(PYTHONNOUSERSITE="1",PYTHONDONTWRITEBYTECODE="1")
    with log.open("x",encoding="utf-8") as f:
        subprocess.run([sys.executable,"-B","-s",str(script),*map(str,args)],
                       cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,
                       check=True,timeout=300)


def extract_table_inputs(original, dest):
    # The original outer ZIP was hash-checked by the frozen recovery command.
    # Extract only the actual direct inputs of the historical table builder.
    with zipfile.ZipFile(original) as z:
        names=z.namelist()
        require(len(names)==len(set(names)),"duplicate original archive member")
        manifest_raw=z.read("cohorts/manifest.json")
        manifest=json.loads(manifest_raw)
        files=manifest["files"]
        require(len(files)==64 and len({r["file"] for r in files})==64,"cohort inventory")
        def write(name,raw):
            p=dest/safe_relative(name)
            p.parent.mkdir(parents=True,exist_ok=True)
            with p.open("xb") as f:
                f.write(raw)
        for name in ("SUMMARY.json","COMPLETE.json","cohorts/manifest.json"):
            write(name,z.read(name))
        for item in files:
            rel=safe_relative(item["file"])
            require(rel.suffix==".npz","unexpected cohort type")
            name="cohorts/"+rel.as_posix()
            raw=z.read(name)
            require(sha(raw)==item["sha256"],"cohort hash mismatch")
            write(name,raw)
    return len(files)+3


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--r5-original",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    original=args.r5_original.resolve(strict=True)
    out=args.out.resolve()
    require(ROOT!=out and ROOT not in out.parents and not out.exists(),"new output outside kit required")
    require(original.is_file() and original.stat().st_size==R5_BYTES,"R5 original length")
    count=verify_kit()
    out.mkdir(parents=True,exist_ok=False)
    compact=ROOT/"compact"
    invoke(compact/"verify_readonly.py",["--out",out/"compact"],compact,out/"compact.log")
    old=json.loads((out/"compact/CHECK_RECEIPT.json").read_bytes())
    require(old["status"]=="COMPACT_READONLY_KIT_ALL_FOUR_CHECKS_PASS","compact gate")
    r5=ROOT/"r5"
    recovered=out/"recovered-private"
    recovery_receipt=out/"r5-recovery.json"
    invoke(r5/"scripts/recover_r5_frozen_delta_companions_20261206.py",
           ["--source-zip",original,"--private-output",recovered,"--receipt",recovery_receipt],
           r5,out/"r5-recovery.log")
    rr=json.loads(recovery_receipt.read_bytes())
    require(rr["source_kind"]=="exact original ZIP"
            and rr["status"]=="EXACT_INDEPENDENT_AUDIT_RECOVERY_PASS"
            and rr["admitted_interval_differences"]["status"]=="EXACT_HISTORICAL_BYTES",
            "exact companion recovery failed")
    with tempfile.TemporaryDirectory(prefix="r5-table-input-") as td:
        n=extract_table_inputs(original,Path(td))
        invoke(r5/"scripts/verify_r5_recovered_table_20261206.py",
               ["--actions-directory",td,"--recovered-directory",recovered,
                "--receipt",out/"r5-table-verification.json"],r5,out/"r5-table.log")
    rt=json.loads((out/"r5-table-verification.json").read_bytes())
    require(rt["status"]=="PASS_EXACT_TABLE_BYTES" and rt["candidate_table_sha256"]==TABLE_SHA
            and rt["difference_count"]==0,"R5 table gate")
    versions={k:importlib.metadata.version(k) for k in
              ("numpy","pandas","python-dateutil","pytz","tzdata","six")}
    required=dict(line.split("==",1) for line in (ROOT/"requirements.txt").read_text().splitlines() if line)
    require(versions==required,"runtime lock differs")
    receipt={"status":"PORTABLE_READBACK_ALL_SIX_PROCEDURES_PASS",
             "kit_members_verified":count,"compact_four":old,
             "r5_two":{"recovery":rr,"historical_table":rt,
                       "original_zip_sha256":R5_SHA,"original_zip_bytes":R5_BYTES,
                       "direct_table_inputs_extracted":n},
             "python":sys.version.split()[0],"package_versions":versions,
             "git_checkout_required":False,"network_retrieval_in_readback":False,
             "new_biological_updates":0,"new_intervals":False,
             "author_side_only":True,"complete_archive":False,
             "anonymous_reviewer_access_verified":False,"submission_ready":False}
    with (out/"PORTABLE_READBACK_RECEIPT.json").open("x",encoding="utf-8") as f:
        json.dump(receipt,f,indent=2,sort_keys=True)
        f.write("\n")
    print(json.dumps(receipt,sort_keys=True))


if __name__=="__main__":
    main()
