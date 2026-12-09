"""Dispatch already verified source kits. No new biology or network retrieval."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parent


def require(ok,msg):
    if not ok:raise ValueError(msg)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def safe(name):
    p=PurePosixPath(name)
    require(not p.is_absolute() and p.as_posix()==name and ".." not in p.parts
            and "\\" not in name and ":" not in name and name!="." and not name.endswith("/"),
            "unsafe path "+name)
    return p


def zip_names(z):
    names=z.namelist()
    require(len(names)==len(set(names)),"duplicate ZIP member")
    for i in z.infolist():
        safe(i.filename)
        require(not stat.S_ISLNK(i.external_attr >> 16),"symlink in ZIP")
    return set(names)


def verify_inner(raw,row):
    require(len(raw)==row["bytes"] and sha(raw)==row["sha256"],"source kit identity "+row["name"])
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=zip_names(z)
        require(len(names)==row["members"] and {"MANIFEST.json","verify.py","requirements.txt"}<=names
            and z.testzip() is None,"source kit inventory/CRC")
        m=json.loads(z.read("MANIFEST.json"))
        rows=m["members"];paths={x["path"] for x in rows}
        require(len(paths)==len(rows) and paths|{"MANIFEST.json"}==names,"inner manifest inventory")
        for x in rows:
            b=z.read(safe(x["path"]).as_posix())
            require(len(b)==x["bytes"] and sha(b)==x["sha256"],"inner file "+x["path"])
        pins=dict(line.split("==",1) for line in z.read("requirements.txt").decode().splitlines() if line)
        require(pins==row["packages"],"inner runtime pins")
        return len(names)


def check():
    m=json.loads((ROOT/"MANIFEST.json").read_bytes())
    require(m["schema"]=="amnat_unified_author_suite_v1","suite schema")
    paths={r["path"] for r in m["members"]}
    require(len(paths)==len(m["members"]) and "MANIFEST.json" not in paths,"suite inventory")
    actual=set()
    for p in ROOT.rglob("*"):
        require(not p.is_symlink(),"suite symlink")
        if p.is_file():actual.add(p.relative_to(ROOT).as_posix())
    require(actual==paths|{"MANIFEST.json"},"unexpected or missing suite file")
    for row in m["members"]:
        b=(ROOT/safe(row["path"])).read_bytes()
        require(len(b)==row["bytes"] and sha(b)==row["sha256"],"suite member "+row["path"])
    k=m["kits"];require(set(k)=={"compact","evolution","confirm160","q1-repeatability"},"four-kit inventory")
    total=0
    for name,row in k.items():
        require(row["name"]==name,"kit key mismatch")
        rb=(ROOT/safe(row["receipt_path"])).read_bytes()
        require(hashlib.sha1(f"blob {len(rb)}\0".encode()+rb).hexdigest()==row["receipt_git_blob"],
            "historical receipt identity "+name)
        prior=json.loads(rb);b=prior["build_receipt"];artifact=prior["artifact"]
        runtime=prior.get("readback_receipt",prior.get("source_preflight"))
        require(b.get("zip_bytes",b.get("bytes"))==row["bytes"] and
            b.get("zip_sha256",b.get("sha256"))==row["sha256"] and b["members"]==row["members"] and
            artifact["id"]==row["original_wrapper_id"] and artifact["sha256"]==row["original_wrapper_sha256"]
            and artifact["bytes"]==row["original_wrapper_bytes"] and
            runtime["python"]==row["python"] and runtime["package_versions"]==row["packages"],
            "historical receipt/kit crosswalk "+name)
        total+=verify_inner((ROOT/safe(row["path"])).read_bytes(),row)
    require(total==173,"inner member total")
    require(set(m["routes"])=={"compact","evolution","confirm160","confirm160-parts","q1-aggregate",
            "matched","q1-raw","bridge","q1-preflight"},"route inventory")
    return m,total


def run(m,task,python,input_path,out,jobs):
    route=m["routes"][task];row=m["kits"][route["kit"]]
    # Keep the venv executable path; resolving its symlink selects the base interpreter.
    python=python.absolute()
    out=out.resolve()
    require(python.is_file() and not out.exists() and ROOT not in (out,*out.parents),"fresh external output")
    if route["argument"] is None:require(input_path is None,"preflight takes no input")
    else:
        require(input_path is not None,"original input required")
        input_path=input_path.resolve(strict=True)
        require(input_path.is_dir() if route["input_type"]=="directory" else input_path.is_file(),"original input type")
        require(ROOT not in (input_path,*input_path.parents),"original input must be external")
        require(input_path not in (out,*out.parents),"output within original input")
    require(1<=jobs<=8,"jobs must be 1..8")
    env=dict(os.environ)
    for k in ("PYTHONPATH","PYTHONHOME","PYTHONSTARTUP"):env.pop(k,None)
    env.update(PYTHONNOUSERSITE="1",PYTHONDONTWRITEBYTECODE="1",OPENBLAS_NUM_THREADS="1")
    probe="import sys,json,importlib.metadata as m; print(json.dumps({'python':sys.version.split()[0],'packages':{k:m.version(k) for k in sys.argv[1:]}}))"
    actual=json.loads(subprocess.check_output([str(python),"-B","-s","-c",probe,*sorted(row["packages"])],env=env,text=True))
    require(actual=={"python":row["python"],"packages":row["packages"]},"tested environment required: "+str(actual))
    with tempfile.TemporaryDirectory(prefix="amnat-suite-") as td:
        kit=Path(td)/"kit";kit.mkdir()
        raw=(ROOT/safe(row["path"])).read_bytes();verify_inner(raw,row)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            for n in sorted(zip_names(z)):
                p=kit/safe(n);p.parent.mkdir(parents=True,exist_ok=True)
                with p.open("xb") as f:f.write(z.read(n))
        out.mkdir(parents=True,exist_ok=False)
        if task=="compact":args=["--r5-original",str(input_path),"--out",str(out/"report")];result=out/"report/PORTABLE_READBACK_RECEIPT.json"
        elif task=="evolution":
            args=["--outer",str(input_path),"--work",str(out/"work"),"--out",str(out/"report")];result=out/"report/RECEIPT.json"
        elif task in ("confirm160","confirm160-parts"):
            args=[route["argument"],str(input_path),"--out",str(out/"receipt.json"),"--jobs",str(jobs)];result=out/"receipt.json"
        else:
            args=[route["argument"],str(input_path)] if input_path is not None else ["--self-check"]
            args+=["--out",str(out/"receipt.json")];result=out/"receipt.json"
        with (out/"execution.log").open("x") as f:
            subprocess.run([str(python),"-B","-s","verify.py",*args],cwd=kit,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
        report=json.loads(result.read_bytes())
        require(report["status"]==route["expected_status"] and report["new_biological_updates"]==0,"child readback status")
        receipt={"status":"UNIFIED_ROUTE_PASS","route":task,"child_status":report["status"],
            "child_receipt_sha256":sha(result.read_bytes()),"kit_sha256":row["sha256"],
            "runtime":actual,"new_biological_updates":0,"submission_ready":False}
        with (out/"SUITE_RECEIPT.json").open("x") as f:json.dump(receipt,f,indent=2,sort_keys=True);f.write("\n")
        print(json.dumps(receipt,sort_keys=True))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--check",action="store_true");g.add_argument("--plan",action="store_true")
    g.add_argument("--requirements",choices=("compact","evolution","confirm160","q1-repeatability"))
    g.add_argument("--task")
    p.add_argument("--python",type=Path);p.add_argument("--input",type=Path);p.add_argument("--out",type=Path)
    p.add_argument("--jobs",type=int,default=2);a=p.parse_args()
    m,n=check()
    if a.check:
        print(json.dumps({"status":"UNIFIED_SOURCE_KITS_INTEGRITY_PASS","kits":len(m["kits"]),
            "inner_members":n,"routes":len(m["routes"]),"prior_receipts_verified":4,
            "new_biological_updates":0,"no_route_executed_by_check":True,"submission_ready":False},sort_keys=True))
    elif a.plan:print(json.dumps({"kits":m["kits"],"routes":m["routes"],"figure_map":m["figure_map"],
        "remaining":m["remaining"],"submission_ready":False},indent=2,sort_keys=True))
    elif a.requirements:
        for k,v in m["kits"][a.requirements]["packages"].items():print(k+"=="+v)
    else:
        require(a.task in m["routes"] and a.python and a.out,"route, explicit Python and fresh output required")
        run(m,a.task,a.python,a.input,a.out,a.jobs)


if __name__=="__main__":main()
