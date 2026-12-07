"""Exact original archive and historical summary readback without Git."""
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile,zipfile
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parent
OUTER=(518373628,"a1cb9c780cec8ea61e60b76a42a36a22ba304fa85fdb5fc4249856c7cf7f0ec6")
INNER=(518372739,"ed44adff9ae3833d2257d690f9b7654f0e54b4904751a3b96163d190613f78f8")
PINS={
"confirmatory":("scripts.summarize_chapter2_1005_confirmatory_replication",4096,"1951af2f2d5a8be883eae514aa84dce7d6a40407201c9a8cce501d4502773900"),
"assurance_generality":("scripts.summarize_chapter2_assurance_generality",8448,"d8812507a78264351f72326311f88625a9e01b4ea91c1ec922f8061daf777055")}
def check(ok,msg):
    if not ok: raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def filehash(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def safe(n):
    p=PurePosixPath(n)
    check(p.as_posix()==n and not p.is_absolute() and ".." not in p.parts and "\\" not in n and n!="." and not n.endswith("/"),"unsafe member "+n)
    return p
def names(z):
    a=z.namelist();check(len(a)==len(set(a)),"duplicate ZIP member")
    for n in a:safe(n)
    return set(a)
def copy(z,n,dest):
    dest.parent.mkdir(parents=True,exist_ok=True)
    with z.open(n) as f,dest.open("xb") as g:shutil.copyfileobj(f,g,1024*1024)
def identity(p,pin):
    check(p.stat().st_size==pin[0] and filehash(p)==pin[1],"identity "+p.name)
def verify_kit():
    rows=json.loads((ROOT/"MANIFEST.json").read_bytes())
    expected={r["path"] for r in rows};check(len(expected)==len(rows),"duplicate kit rows")
    actual=set()
    for p in ROOT.rglob("*"):
        check(not p.is_symlink(),"symlink in kit")
        if p.is_file():actual.add(p.relative_to(ROOT).as_posix())
    check(actual==expected|{"MANIFEST.json"},"kit inventory")
    for r in rows:identity(ROOT/safe(r["path"]),(r["bytes"],r["sha256"]))
    for r in json.loads((ROOT/"source-index.json").read_bytes()):
        raw=(ROOT/safe(r["path"])).read_bytes()
        check(hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==r["git_blob"],"source blob")
    return len(rows)+1
def main():
    p=argparse.ArgumentParser();p.add_argument("--original",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    original=a.original.resolve(strict=True);out=a.out.resolve()
    check(not out.exists() and ROOT not in out.parents and out!=ROOT and out!=original,"new output outside kit")
    count=verify_kit();identity(original,OUTER)
    rawmanifest=(ROOT/"original-manifest.json").read_bytes()
    manifest=json.loads(rawmanifest)
    out.mkdir(parents=True)
    env=dict(os.environ)
    for k in ("PYTHONPATH","PYTHONHOME","PYTHONSTARTUP"):env.pop(k,None)
    env.update(PYTHONDONTWRITEBYTECODE="1",PYTHONNOUSERSITE="1",OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1")
    campaigns={};zipcount=0;membercount=0
    with tempfile.TemporaryDirectory(prefix="evolution-original-") as td:
        work=Path(td);inner=work/"inner.zip"
        with zipfile.ZipFile(original) as z:
            nn=names(z);candidates=[n for n in nn if n.endswith(".zip")]
            check(len(candidates)==1 and nn=={candidates[0],candidates[0]+".receipt.json"},"outer inventory")
            rec=json.loads(z.read(candidates[0]+".receipt.json"))
            check(rec["bundle_bytes"]==INNER[0] and rec["bundle_sha256"]==INNER[1] and rec["artifact_count"]==50,"builder receipt")
            copy(z,candidates[0],inner)
        identity(inner,INNER)
        with zipfile.ZipFile(inner) as z:
            nn=names(z);check(len(nn)==59 and z.read("PUBLIC_ARCHIVE_MANIFEST.json")==rawmanifest,"inner manifest")
            expected={"raw-artifacts/"+name+"/"+r["name"]+".zip" for name,b in manifest["campaigns"].items() for r in b["artifacts"]}
            check(len(expected)==50 and {n for n in nn if n.startswith("raw-artifacts/")}==expected,"original ZIP roster")
            for n in nn-expected:z.read(n)
            for name,(module,ncase,summarysha) in PINS.items():
                block=manifest["campaigns"][name];source=ROOT/name;traces=work/name;traces.mkdir()
                historical=None;shards=0
                for row in block["artifacts"]:
                    n="raw-artifacts/"+name+"/"+row["name"]+".zip"
                    tmp=work/"shard.zip";copy(z,n,tmp)
                    identity(tmp,(row["size_in_bytes"],row["digest"].removeprefix("sha256:")));zipcount+=1
                    with zipfile.ZipFile(tmp) as s:
                        ns=names(s);membercount+=len(ns)
                        if "-shard-" in row["name"]:
                            shards+=1
                            for m in sorted(ns):copy(s,m,traces/safe(m))
                        else:
                            check(historical is None,"duplicate summary")
                            historical=s.read(Path(block["committed_result_file"]).name)
                            for m in ns:s.read(m)
                    tmp.unlink()
                check(shards==block["expected_shards"] and historical is not None and sha(historical)==summarysha,"source summary identity")
                design=source/block["design_file"]
                check(filehash(design)==block["design_sha256"],"design SHA")
                produced=out/(name+".json")
                with (out/(name+".log")).open("x") as f:
                    subprocess.run([sys.executable,"-B","-s","-m",module,"--design",str(design),"--input-root",str(traces),"--out",str(produced)],cwd=source,env=env,stdout=f,stderr=subprocess.STDOUT,check=True,timeout=900)
                check(produced.read_bytes()==historical,"historical full-summary byte mismatch "+name)
                obj=json.loads(historical);check(obj["declared_cases"]==ncase,"case count")
                campaigns[name]={"cases":ncase,"shards":shards,"summary_sha256":summarysha,"exact_bytes":True,"adjudication":obj["adjudication"]["status"]}
                if name=="assurance_generality":
                    campaigns[name]["figure2"]=[{"setting":x["setting"],**x["fixed_far_change_from_founders"]} for x in obj["settings"]]
                shutil.rmtree(traces)
    check(zipcount==50 and sum(v["cases"] for v in campaigns.values())==12544,"total coverage")
    import importlib.metadata as md
    versions={k:md.version(k) for k in ("numpy","scipy","psutil","threadpoolctl")}
    req=dict(x.split("==") for x in (ROOT/"requirements.txt").read_text().splitlines())
    check(versions==req,"environment differs")
    receipt={"status":"PASS_PORTABLE_EVOLUTION_BOTH_FULL_SUMMARIES_EXACT","source_kit_members":count,"original_outer_sha256":OUTER[1],"original_inner_sha256":INNER[1],"original_zips":zipcount,"original_zip_members_crc_read":membercount,"cases":12544,"campaigns":campaigns,"python":sys.version.split()[0],"packages":versions,"git_required_for_readback":False,"new_biological_updates":0,"historical_bootstrap_recomputed":True,"fresh_full_case_source_audit":False,"anonymous_reviewer_access_verified":False,"submission_ready":False}
    (out/"receipt.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print(json.dumps(receipt,sort_keys=True))
if __name__=="__main__":main()
