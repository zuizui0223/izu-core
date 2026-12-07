"""Build isolated historical stored-trace readers; no model execution."""
import argparse, ast, hashlib, json, subprocess, zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
MANIFEST_REV="90c43f0f7b9c441bd4251d1139547e43e6d118d6"
MANIFEST="data/design/chapter2_public_archive_manifest_20261006.json"
CAMPAIGNS={
    "confirmatory":("380de3240992db691e1434f8577256ced80d5ae8","scripts/summarize_chapter2_1005_confirmatory_replication.py","5f96d33710d4a4803b3ea588442fa6ddce30cb61"),
    "assurance_generality":("20e8e2d6ad25545b9cb4941305343b5f010a58f4","scripts/summarize_chapter2_assurance_generality.py","cdb57c781a5d3ebba92c3b7ea7585d854806c25e"),
}
REQ="numpy==2.4.6\nscipy==1.15.3\npsutil==7.0.0\nthreadpoolctl==3.6.0\n"
# NumPy 2.4.x requires Python >=3.11. SciPy 1.15.3 may reject it.
# The actual tested environment is fixed by the workflow and receipt.
REQ="numpy==2.4.6\nscipy==1.17.0\npsutil==7.0.0\nthreadpoolctl==3.6.0\n"

def check(ok,msg):
    if not ok: raise ValueError(msg)

def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT)

def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()

def sha(raw): return hashlib.sha256(raw).hexdigest()

def closure(rev,entry):
    available={p.decode() for p in git("ls-tree","-r","--name-only","-z",rev,"scripts").split(b"\0") if p}
    members={}
    def add_module(name,required=True):
        p=name.replace(".","/")
        if p+"/__init__.py" in available:
            path=p+"/__init__.py"
        elif p+".py" in available:
            path=p+".py"
        elif required:
            raise ValueError("missing local import "+name)
        else:
            return
        add(path)
    def add(path):
        if path in members: return
        raw=git("show",rev+":"+path)
        members[path]=raw
        package=path.removesuffix(".py").replace("/",".").split(".")[:-1]
        for i in range(1,len(package)+1):
            init="/".join(package[:i])+"/__init__.py"
            if init in available: add(init)
        for n in ast.walk(ast.parse(raw,filename=path)):
            if isinstance(n,ast.Import):
                for a in n.names:
                    if a.name=="scripts" or a.name.startswith("scripts."): add_module(a.name)
            if isinstance(n,ast.ImportFrom):
                if n.level:
                    name=".".join(package[:len(package)-n.level+1]+([n.module] if n.module else []))
                else: name=n.module or ""
                if name=="scripts" or name.startswith("scripts."):
                    add_module(name)
                    for a in n.names:
                        if a.name!="*": add_module(name+"."+a.name,False)
    add(entry)
    return members

def build(out):
    manifest=git("show",MANIFEST_REV+":"+MANIFEST)
    check(blob(manifest)=="835b76e24bf5b3ca729a8c42cbea0bc7a7a39cd4","manifest pin")
    doc=json.loads(manifest)
    members={"original-manifest.json":manifest}
    index=[]
    for name,(rev,entry,pin) in CAMPAIGNS.items():
        files=closure(rev,entry)
        check(blob(files[entry])==pin,"reader pin")
        design=doc["campaigns"][name]["design_file"]
        files[design]=git("show",rev+":"+design)
        check(sha(files[design])==doc["campaigns"][name]["design_sha256"],"design pin")
        for path,raw in sorted(files.items()):
            p=name+"/"+path
            check(blob(raw)==git("rev-parse",rev+":"+path).decode().strip(),"source blob")
            members[p]=raw
            index.append({"path":p,"source_revision":rev,"git_blob":blob(raw)})
    members["verify.py"]=(ROOT/"scripts/run_amnat_evolution_portable_20261207.py").read_bytes()
    members["requirements.txt"]=REQ.encode()
    members["README.md"]=b"""# Historical evolution stored-trace reader (author side)

Extract to an empty folder. Install requirements with Python 3.11. Run:
python -B verify.py --original /absolute/path/chapter2-public-archive-20261006-actions-38136144236.zip --out /absolute/path/new-output

Requires the exact saved original Actions wrapper (518373628 bytes), not the
different historical local assembly. The original raw ZIP is not included.
This kit contains the two frozen summarizers and their static Python import
closure, separately for each source revision. It runs only the summarizers,
not any model producer. It verifies the outer and inner archive identities,
all 50 nested original ZIP identities, and both complete summary hashes.
Historical bootstrap computation is repeated; no new biological samples.
The older full case/source audit is a separate already-passed procedure.
Source provenance identifies the authors: not an anonymous reviewer deposit.
"""
    members["source-index.json"]=(json.dumps(index,sort_keys=True,indent=2)+"\n").encode()
    members["MANIFEST.json"]=(json.dumps([{"path":p,"bytes":len(b),"sha256":sha(b)} for p,b in sorted(members.items())],sort_keys=True,indent=2)+"\n").encode()
    with zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,raw in sorted(members.items()):
            zi=zipfile.ZipInfo(name,(1980,1,1,0,0,0));zi.external_attr=0o100644<<16
            z.writestr(zi,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(out) as z:
        check(z.testzip() is None and z.namelist()==sorted(members) and all(z.read(p)==b for p,b in members.items()),"kit readback")
    result={"status":"EVOLUTION_PORTABLE_SOURCE_KIT_BUILT","members":len(members),"source_members":len(index),"source_counts":{k:sum(row["path"].startswith(k+"/") for row in index) for k in CAMPAIGNS},"zip_bytes":out.stat().st_size,"zip_sha256":sha(out.read_bytes()),"new_biological_updates":0}
    print(json.dumps(result,sort_keys=True))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);build(p.parse_args().out)
