"""Read only original authenticated stored traces, with no Git dependency."""
import argparse
import hashlib
import importlib.metadata as md
import json
import os
from pathlib import Path,PurePosixPath
import shutil
import subprocess
import sys
import zipfile

ROOT=Path(__file__).resolve().parent
OUTER_BYTES=518373628
OUTER_SHA="a1cb9c780cec8ea61e60b76a42a36a22ba304fa85fdb5fc4249856c7cf7f0ec6"
INNER="chapter2_public_archive_20261006.zip"
INNER_BYTES=518372739
INNER_SHA="ed44adff9ae3833d2257d690f9b7654f0e54b4904751a3b96163d190613f78f8"
EXPECTED={"confirmatory":(4096,"1951af2f2d5a8be883eae514aa84dce7d6a40407201c9a8cce501d4502773900"),
          "assurance_generality":(8448,"d8812507a78264351f72326311f88625a9e01b4ea91c1ec922f8061daf777055")}


def require(ok,msg):
    if not ok:raise ValueError(msg)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def file_sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(8*1024*1024),b""):h.update(b)
    return h.hexdigest()


def safe(name):
    p=PurePosixPath(name)
    require(p.as_posix()==name and not p.is_absolute() and ".." not in p.parts
        and "\\" not in name and name!="." and not name.endswith("/"),"unsafe "+name)
    return p


def names(z):
    n=z.namelist()
    require(len(n)==len(set(n)),"duplicate zip members")
    for x in n:safe(x)
    return set(n)


def copy(z,name,dest):
    dest.parent.mkdir(parents=True,exist_ok=True)
    with z.open(name) as a,dest.open("xb") as b:shutil.copyfileobj(a,b,1024*1024)


def verify_kit():
    m=json.loads((ROOT/"MANIFEST.json").read_bytes())
    require(m["schema"]=="amnat_portable_evolution_v1","kit schema")
    rows=m["members"]
    want={r["path"] for r in rows}
    require(len(want)==len(rows) and "MANIFEST.json" not in want,"duplicate pins")
    actual=set()
    for p in ROOT.rglob("*"):
        require(not p.is_symlink(),"kit symlink")
        if p.is_file():actual.add(p.relative_to(ROOT).as_posix())
    require(actual==want|{"MANIFEST.json"},"kit inventory")
    for r in rows:
        raw=(ROOT/safe(r["path"])).read_bytes()
        require(len(raw)==r["bytes"] and sha(raw)==r["sha256"],"kit hash "+r["path"])
    pins=json.loads((ROOT/"SOURCE_PINS.json").read_bytes())
    for r in pins["sources"]:
        raw=(ROOT/safe(r["path"])).read_bytes()
        h=hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
        require(h==r["git_blob"] and sha(raw)==r["sha256"],"source pin")
    return pins,len(rows)+1


def run(outer,work,out):
    outer=outer.resolve(strict=True);work=work.resolve();out=out.resolve()
    require(not work.exists() and not out.exists() and work!=out and
        work not in out.parents and out not in work.parents and ROOT not in work.parents
        and ROOT not in out.parents and work not in outer.parents and out not in outer.parents,
        "new external work/report directories required")
    pins,count=verify_kit()
    require(outer.stat().st_size==OUTER_BYTES and file_sha(outer)==OUTER_SHA,"outer identity")
    manifest=(ROOT/"original-manifest.json").read_bytes()
    require(hashlib.sha1(f"blob {len(manifest)}\0".encode()+manifest).hexdigest()
        =="835b76e24bf5b3ca729a8c42cbea0bc7a7a39cd4","original manifest identity")
    m=json.loads(manifest)
    require(set(m["campaigns"])==set(EXPECTED),"campaign inventory")
    work.mkdir(parents=True);out.mkdir(parents=True)
    inner=work/INNER
    with zipfile.ZipFile(outer) as z:
        require(names(z)=={INNER,INNER+".receipt.json"},"outer members")
        b=json.loads(z.read(INNER+".receipt.json"))
        require(b["bundle_bytes"]==INNER_BYTES and b["bundle_sha256"]==INNER_SHA
            and b["artifact_count"]==50 and b["raw_artifact_bytes"]==518129082
            and b["doi_assigned"] is False,"original receipt")
        copy(z,INNER,inner)
    require(inner.stat().st_size==INNER_BYTES and file_sha(inner)==INNER_SHA,"inner identity")
    nzip=0;shards=0;member_count=0;original_bytes=0;results={}
    originals={}
    with zipfile.ZipFile(inner) as z:
        inventory=names(z)
        require(len(inventory)==59 and z.read("PUBLIC_ARCHIVE_MANIFEST.json")==manifest,"inner manifest")
        expected_members={"raw-artifacts/"+name+"/"+r["name"]+".zip"
            for name,b in m["campaigns"].items() for r in b["artifacts"]}
        require(len(expected_members)==50 and {n for n in inventory if n.startswith("raw-artifacts/")}==
            expected_members,"50 original ZIP inventory")
        for name,b in m["campaigns"].items():
            extracted=work/name;extracted.mkdir()
            summary=None
            for rec in b["artifacts"]:
                member="raw-artifacts/"+name+"/"+rec["name"]+".zip"
                raw=z.read(member)
                require(len(raw)==rec["size_in_bytes"] and sha(raw)==rec["digest"].removeprefix("sha256:"),
                    "original ZIP hash "+member)
                nzip+=1;original_bytes+=len(raw)
                import io
                with zipfile.ZipFile(io.BytesIO(raw)) as src:
                    ns=names(src);member_count+=len(ns)
                    if "-shard-" in rec["name"]:
                        shards+=1
                        for p in sorted(ns):copy(src,p,extracted/safe(p))
                    else:
                        require(summary is None,"duplicate aggregate")
                        summary=src.read(Path(b["committed_result_file"]).name)
                        for p in ns:src.read(p)
            require(summary is not None and sha(summary)==EXPECTED[name][1],"original full summary")
            originals[name]=summary
        for p in inventory-expected_members:z.read(p)
    require(nzip==50 and shards==48 and original_bytes==518129082,"original transport counts")
    env=dict(os.environ)
    for k in ("PYTHONPATH","PYTHONHOME","PYTHONSTARTUP"):env.pop(k,None)
    env.update(PYTHONNOUSERSITE="1",PYTHONDONTWRITEBYTECODE="1",OPENBLAS_NUM_THREADS="1")
    for name,b in m["campaigns"].items():
        cfg=pins["campaigns"][name];source=ROOT/"source"/name
        design=source/safe(b["design_file"])
        require(file_sha(design)==b["design_sha256"],"design hash")
        target=out/(name+".json")
        with (out/(name+".log")).open("x") as log:
            subprocess.run([sys.executable,"-B","-s","-m",cfg["module"],"--design",str(design),
                "--input-root",str(work/name),"--out",str(target)],
                cwd=source,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
        raw=target.read_bytes();obj=json.loads(raw)
        require(raw==originals[name] and sha(raw)==EXPECTED[name][1] and
            obj["declared_cases"]==EXPECTED[name][0],"summary byte identity "+name)
        row={"cases":obj["declared_cases"],"summary_sha256":sha(raw),
            "byte_identical":True,"historical_verdict":obj["adjudication"]["status"]}
        if name=="assurance_generality":
            require(obj["structural_control"]["matched_pairs_checked"]==128,"structural checks")
            row["figure2"]=[{"setting":x["setting"],**x["fixed_far_change_from_founders"]} for x in obj["settings"]]
        else:
            require(len(obj["sequence"])==12,"12 sensitivity cells")
            row["primary_order_counts"]=[{"setting":x["setting"],"A_first":x["counts"].get("assurance_first",0),
                "n":x["total_histories"]} for x in obj["sequence"] if x["mutation_rate"]==.01 and x["threshold"]==.05]
        results[name]=row
    versions={k:md.version(k) for k in ("numpy","scipy","psutil","threadpoolctl")}
    required=dict(l.split("==",1) for l in (ROOT/"requirements.txt").read_text().splitlines() if l)
    require(versions==required,"pinned runtime differs")
    receipt={"status":"PORTABLE_EVOLUTION_BOTH_FULL_SUMMARIES_EXACT","kit_members":count,
        "original_zips":nzip,"raw_shards":shards,"original_zip_bytes":original_bytes,
        "zip_members_crc_read":member_count,"original_cases":sum(r["cases"] for r in results.values()),
        "outer_sha256":OUTER_SHA,"inner_sha256":INNER_SHA,"campaigns":results,
        "python":sys.version.split()[0],"package_versions":versions,"git_checkout_required":False,
        "original_bootstrap_recomputed":True,"new_biological_updates":0,"independent_model_reimplementation":False,
        "full_pedigree_audit_repeated":False,"anonymous_reviewer_access_verified":False,"submission_ready":False}
    with (out/"RECEIPT.json").open("x") as f:json.dump(receipt,f,sort_keys=True,indent=2);f.write("\n")
    print(json.dumps(receipt,sort_keys=True))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("outer","work","out"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args();run(a.outer,a.work,a.out)
