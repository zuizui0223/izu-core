"""Reaggregate all original sealed genotype endpoints without Git or biology."""
import argparse
import concurrent.futures
import hashlib
import importlib.metadata as md
import io
import json
from pathlib import Path,PurePosixPath
import re
import shutil
import sys
import tempfile
import zipfile

import numpy as np
from frozen_audit import canonical,digest,load_json,expected_plan,founder_arrays,events,infer,close,EPS

ROOT=Path(__file__).resolve().parent
SOURCE="f7792629b35b07e93ac9c98f8feb4d3894da85eb"
PLAN=expected_plan(False)
NF=NV=160
TOTAL=1603755584


def require(ok,msg):
    if not ok:raise ValueError(msg)


def sha(b):return hashlib.sha256(b).hexdigest()


def fsha(p):
    with p.open("rb") as h:return hashlib.file_digest(h,"sha256").hexdigest()


def safe(n):
    p=PurePosixPath(n)
    require(not p.is_absolute() and p.as_posix()==n and ".." not in p.parts and
        "\\" not in n and n!="." and not n.endswith("/"),"unsafe path "+n)
    return p


def names(z):
    a=z.namelist()
    require(len(a)==len(set(a)),"duplicate members")
    for n in a:safe(n)
    return a


def basename_index(z):
    d={}
    for n in names(z):
        k=PurePosixPath(n).name
        require(k not in d,"duplicate basename "+k)
        d[k]=n
    return d


def check_file(p,row):
    require(p.is_file() and not p.is_symlink() and p.stat().st_size==row["bytes"]
            and fsha(p)==row["sha256"],"outer hash "+p.name)


def verify_kit():
    j=load_json((ROOT/"MANIFEST.json").read_bytes())
    require(j["schema"]=="amnat_portable_confirm160_v1" and j["source_commit"]==SOURCE,"kit schema")
    rows=j["members"];want={r["path"] for r in rows}
    require(len(rows)==len(want) and "MANIFEST.json" not in want,"manifest duplicates")
    actual=set()
    for p in ROOT.rglob("*"):
        require(not p.is_symlink(),"kit symlink")
        if p.is_file():actual.add(p.relative_to(ROOT).as_posix())
    require(actual==want|{"MANIFEST.json"},"kit file inventory")
    for r in rows:
        raw=(ROOT/safe(r["path"])).read_bytes()
        require(len(raw)==r["bytes"] and sha(raw)==r["sha256"],"kit member hash")
    raw=(ROOT/"original-inventory.json").read_bytes()
    require(hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
        =="51eb815f054774c8ad28bdc982f5c0f141df1c5d","original inventory identity")
    return load_json(raw),len(rows)+1


def extract_parts(src,dst,inv):
    original={r["name"]:r for r in inv["source_actions_artifacts"]}
    seen=set()
    for row in inv["private_preservation"]["parts"]:
        p=src/row["filename"];check_file(p,row)
        with zipfile.ZipFile(p) as z:
            require(z.testzip() is None,"preservation part CRC")
            local=0
            for n in names(z):
                key=PurePosixPath(n).name
                if key not in original:continue
                require(key not in seen,"duplicate original worker")
                with z.open(n) as a,(dst/key).open("xb") as b:
                    shutil.copyfileobj(a,b,1024*1024)
                check_file(dst/key,original[key]);seen.add(key);local+=1
            require(local==row["original_member_count"],"part original inventory")
    require(seen==set(original),"incomplete parts")


def source_check(prov):
    native=prov["native"]
    require(set(prov)=={"native","adapter","protocol"} and
        set(native)=={"base_commit","files","python","numpy","scipy","byteorder"} and
        native["base_commit"]=="e131da0376a615bceca8770d5d7236a30a5a36fe" and
        native["python"].startswith("3.12.") and native["numpy"]=="2.2.6" and
        native["scipy"]=="1.15.3" and native["byteorder"]=="little","source/runtime contract")
    files={f"scripts/model3_island/{n}.py" for n in
        ("__init__","types","history","randomness","population","reproduction")}
    files|={"scripts/chapter2_q3_balanced_assurance_founders_20261018.py",
        "scripts/q3_joint_inference_20261019.py","scripts/q3_native_runner_20261019.py"}
    require(set(native["files"])==files,"native source inventory")
    pins=dict(native["files"])
    pins["scripts/q3_production160_20261019.py"]=prov["adapter"]
    pins["docs/protocols/CHAPTER2_CONFIRM160_EXECUTION_20261019.json"]=prov["protocol"]
    for p,h in pins.items():require(sha((ROOT/"source"/safe(p)).read_bytes())==h,"historical source "+p)
    return pins


def seal_check(raw,i,hashraw):
    s=load_json(raw)
    require(set(s)=={"contract","records","inventory","saved_states","unique_updates","complete","seal_sha256"},
        "seal schema")
    require(digest(canonical({k:v for k,v in s.items() if k!="seal_sha256"}))==s["seal_sha256"],"seal digest")
    lines=[l.split() for l in hashraw.decode().splitlines()]
    require(len(lines)==2 and len({l[1] for l in lines})==2,"hash-list inventory")
    hashes={n:h for h,n in lines}
    require(set(hashes)=={f"raw-shard-{i}.zip",f"seal-{i}.json"} and
        hashes[f"seal-{i}.json"]==sha(raw),"seal transport hash")
    c=s["contract"]
    require(set(c)=={"plan","technical","shard","shards","provenance","contract_sha256"} and
        digest(canonical({k:v for k,v in c.items() if k!="contract_sha256"}))==c["contract_sha256"],
        "contract digest")
    require(c["plan"]==PLAN and c["technical"] is False and c["shard"]==i and c["shards"]==32,
        "contract allocation")
    source_check(c["provenance"])
    require(s["complete"] is True,"incomplete worker")
    return s


def endpoint(raw,spec,c,initial,target,parent):
    # The complete original NPZ bytes are already authenticated by the seal.
    # Only arrays needed for the annual allele-support/occupancy calculation
    # are decoded here; pedigree/origin audit is intentionally not repeated.
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:
        require(set(z.files)=={"alleles","allele_origin","mutation_flags","ids","birth_years","counts","_meta"}
            and len(z.files)==7,"snapshot inventory")
        meta=load_json(z["_meta"].tobytes())
        a=z["alleles"];count=z["counts"]
    n=spec["end"]-spec["start"]+1
    require(count.shape==(n,) and count.dtype==np.dtype("<i8") and
        np.all((count>=0)&(count<=48)) and a.shape==(n,48,3,2) and a.dtype==np.float64
        and np.isfinite(a).all(),"snapshot shape/type")
    require(set(meta)=={"task","current","master","contract_sha256","parent_payload_sha256","target_I","rng","payload_sha256"}
        and meta["task"]==spec and meta["current"]==spec["end"] and
        meta["target_I"]==target and meta["contract_sha256"]==c["contract_sha256"],"snapshot task")
    stage="prefix" if spec["stage"]=="prefix" else "fork"
    master=int.from_bytes(hashlib.sha256(
        f"{PLAN['namespace']}|{stage}|{spec['founder']}|{spec['visitor']}".encode()).digest()[:16],"big")
    require(meta["master"]==master,"snapshot stream")
    ancestor=initial if parent is None else parent["last"]
    require(meta["parent_payload_sha256"]==(None if parent is None else parent["payload"]) and
        count[0]==len(ancestor) and np.array_equal(a[0,:count[0]],ancestor),"founder/fork alleles")
    mask=np.arange(48)[None,:]<count[:,None]
    require(np.all(a[~mask]==0),"padded alleles")
    hi=np.where(mask[:,:,None],a[:,:,1,:],-np.inf).max(axis=(1,2))
    lo=np.where(mask[:,:,None],a[:,:,2,:],np.inf).min(axis=(1,2))
    return {"upper":[float(x) if k else None for x,k in zip(hi,count)],
        "lower":[float(x) if k else None for x,k in zip(lo,count)],
        "last":a[-1,:count[-1]].copy(),"payload":meta["payload_sha256"]}


def worker(args):
    directory,row,i,expected_seal,expected_hash=args
    path=directory/row["name"]
    check_file(path,row)
    with zipfile.ZipFile(path) as z:
        idx=basename_index(z)
        raw=z.read(idx[f"seal-{i}.json"])
        hashraw=z.read(idx[f"hashes-{i}.txt"])
        require(raw==expected_seal and hashraw==expected_hash,"worker/aggregate companion mismatch")
        s=seal_check(raw,i,hashraw);c=s["contract"]
        require(load_json(z.read(idx["RUN.json"]))==c,"RUN contract")
        cells=[(fi,vi,f,v) for fi,f in enumerate(PLAN["founders"]) for vi,v in enumerate(PLAN["visitors"])
            if (fi*NV+vi)%32==i]
        expected_files={f"{f}_{v}_{p}_{stage}.npz" for _,_,f,v in cells for p in PLAN["policies"]
            for stage in ("prefix","B8","B4p5")}
        require(set(s["inventory"])==expected_files and {k for k in idx if k.endswith(".npz")}==expected_files
            and s["saved_states"]==256*len(cells) and s["unique_updates"]==250*len(cells),"worker coverage")
        records={(r["founder"],r["visitor"]):r for r in s["records"]}
        require(len(records)==len(s["records"])==len(cells) and
            set(records)=={(f,v) for _,_,f,v in cells},"crossing inventory")
        g=[];o=[];ss=[];counts={}
        for fi,vi,f,v in cells:
            init=founder_arrays(f)["alleles"];target=float(init[:,1,:].mean())
            rec=records[f,v]
            require(rec["target_I"]==target and len(rec["arms"])==4,"record target")
            recorded={(a["policy"],a["stage"]):a for a in rec["arms"]}
            require(set(recorded)=={(p,b) for p in PLAN["policies"] for b in ("B8","B4p5")},"arm inventory")
            for pi,p in enumerate(PLAN["policies"]):
                prefix=None
                for stage,budget,start,end in (("prefix",8.,0,35),("B8",8.,35,80),("B4p5",4.5,35,80)):
                    fn=f"{f}_{v}_{p}_{stage}.npz";raw=z.read(idx[fn]);pin=s["inventory"][fn]
                    require(sha(raw)==pin["sha256"],"raw snapshot SHA")
                    spec=dict(founder=f,visitor=v,policy=p,stage=stage,budget=budget,start=start,end=end)
                    data=endpoint(raw,spec,c,init,target,prefix)
                    require(data["payload"]==pin["payload"],"recorded payload identity")
                    if stage=="prefix":prefix=data;continue
                    upper=prefix["upper"]+data["upper"][1:];lower=prefix["lower"]+data["lower"][1:]
                    ev=[events(upper,target-eps) for eps in EPS]
                    alive=upper[-1] is not None
                    access=[bool(alive and upper[-1]>=target-eps-1e-12) for eps in EPS]
                    arm=dict(policy=p,stage=stage,alive=alive,genetic_first=[e[0] for e in ev],
                        extinction_first=[e[1] for e in ev],first_loss=[e[2] for e in ev],
                        final_access=access,max_I=upper,min_A=lower)
                    close(arm,recorded[p,stage],"raw/seal endpoint")
                    bi=0 if stage=="B8" else 1
                    o.append((fi,vi,pi,bi,int(alive)))
                    if bi==0:
                        g.append((fi,vi,pi,int(ev[0][0])))
                        ss.append((fi,vi,pi,[int(e[0]) for e in ev]))
                    a=counts.setdefault(p+"_"+stage,dict(alive=0,alive_accessible=0,genetic_first=0,extinction_first=0))
                    for k,vv in (("alive",alive),("alive_accessible",access[0]),("genetic_first",ev[0][0]),("extinction_first",ev[0][1])):
                        a[k]+=int(vv)
        for key in set(idx)-expected_files:z.read(idx[key])
    return dict(shard=i,seal=s["seal_sha256"],provenance=c["provenance"],g=g,o=o,ss=ss,counts=counts,
        files=len(expected_files),states=s["saved_states"],updates=s["unique_updates"],members=len(idx))


def run(directory,inv,kit_count,jobs):
    rows={r["name"]:r for r in inv["source_actions_artifacts"]}
    require(len(rows)==33 and sum(r["bytes"] for r in rows.values())==TOTAL,"original archive inventory")
    require({p.name for p in directory.glob("*.zip")}==set(rows),"missing/unexpected original ZIP")
    name="q3-confirm160-summary.zip";p=directory/name;check_file(p,rows[name])
    with zipfile.ZipFile(p) as z:
        idx=basename_index(z)
        summary_bytes=z.read(idx["SUMMARY160.json"])
        original=load_json(summary_bytes)
        companion={}
        for i in range(32):
            companion[i]=(z.read(idx[f"seal-{i}.json"]),z.read(idx[f"hashes-{i}.txt"]))
            seal_check(*[companion[i][0],i,companion[i][1]])
        for n in idx:z.read(idx[n])
    g=np.full((NF,NV,2),-1,int);occ=np.full((NF,NV,2,2),-1,int)
    ss=np.full((len(EPS),NF,NV,2),-1,int)
    totals=dict(files=0,states=0,updates=0,members=len(idx));counts={};seals={};provenance=None
    tasks=[(directory,rows[f"q3-confirm160-{i}-1.zip"],i,*companion[i]) for i in range(32)]
    with concurrent.futures.ProcessPoolExecutor(max_workers=jobs) as pool:
        for f in concurrent.futures.as_completed([pool.submit(worker,t) for t in tasks]):
            w=f.result();i=w["shard"];require(i not in seals,"duplicate shard");seals[i]=w["seal"]
            if provenance is None:provenance=w["provenance"]
            require(w["provenance"]==provenance,"mixed original provenance")
            for fi,vi,pi,value in w["g"]:
                require(g[fi,vi,pi]==-1,"duplicate G");g[fi,vi,pi]=value
            for fi,vi,pi,bi,value in w["o"]:
                require(occ[fi,vi,pi,bi]==-1,"duplicate occupancy");occ[fi,vi,pi,bi]=value
            for fi,vi,pi,values in w["ss"]:
                require(np.all(ss[:,fi,vi,pi]==-1),"duplicate sensitivity");ss[:,fi,vi,pi]=values
            for k in totals:totals[k]+=w[k]
            for k,a in w["counts"].items():
                b=counts.setdefault(k,{kk:0 for kk in a})
                for kk,v in a.items():b[kk]+=v
            print(f"admitted shard {i}; {len(seals)}/32",flush=True)
    require(len(seals)==32 and np.all(g>=0) and np.all(occ>=0) and np.all(ss>=0) and
        totals["files"]==153600 and totals["states"]==6553600 and totals["updates"]==6400000,
        "full coverage")
    eps=[dict(epsilon=e,fixed=int(ss[i,:,:,0].sum()),evolving=int(ss[i,:,:,1].sum())) for i,e in enumerate(EPS)]
    expected=dict(status="COMPLETE_MODEL_CONDITIONAL_CONFIRMATION",independent_axes=[160,160],crossings=25600,
        unique_updates=totals["updates"],files=totals["files"],saved_states=totals["states"],
        shard_seals=[seals[i] for i in sorted(seals,key=lambda i:f"seal-{i}.json")],
        arms=counts,genetic_loss_inputs=g.tolist(),occupancy_inputs=occ.tolist(),epsilon_descriptive=eps,
        actual_restoration_tested=False,biological_SESOI_endorsed=False)
    require(set(original)==set(expected)|{"primary"},"historical summary schema")
    for k,v in expected.items():close(v,original[k],"summary."+k)
    primary=infer(g,occ)
    for k,v in primary.items():close(v,original["primary"][k],"inference."+k)
    for k,v in dict(method="pigeonhole_variance_t_candidate",independent_axes=[160,160],
        familywise_alpha=.05,marginal_confidence=.975,df=159,proposed_margin=.1,
        execution_authorized=False).items():close(v,original["primary"][k],"inference contract."+k)
    historical=inv["readback"]
    close(counts,historical["arms"],"historical arms")
    close(eps,historical["epsilon_counts"],"historical sensitivity")
    for a,b in zip(primary["endpoints"],historical["primary"]):
        for k,v in b.items():close(a[k],v,"historical primary."+k)
    versions={k:md.version(k) for k in ("numpy","scipy")}
    require(versions=={"numpy":"2.2.6","scipy":"1.15.3"},"runtime lock")
    return {"status":"PORTABLE_CONFIRM160_ALL_ORIGINAL_GENOTYPE_ENDPOINTS_PASS",
        "kit_members":kit_count,"original_actions_zips":33,"original_actions_bytes":TOTAL,
        "crossings":25600,"snapshot_files":totals["files"],"saved_states":totals["states"],
        "unique_updates_in_original":totals["updates"],"zip_members_crc_read":totals["members"],
        "historical_summary_sha256":sha(summary_bytes),"source_files":source_check(provenance),
        "arms":counts,"primary":primary,"epsilon_counts":eps,"all_annual_upper_lower_and_registered_inputs_match":True,
        "python":sys.version.split()[0],"package_versions":versions,
        "git_checkout_required":False,"new_biological_updates":0,
        "full_pedigree_origin_rng_audit_repeated":False,"release_outer_zip_retrieved":False,
        "anonymous_reviewer_access_verified":False,"submission_ready":False}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--archives",type=Path);g.add_argument("--parts",type=Path)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--jobs",type=int,default=2)
    a=p.parse_args();out=a.out.resolve()
    require(not out.exists() and ROOT not in out.parents and 1<=a.jobs<=8,"output/jobs")
    inv,n=verify_kit()
    if a.archives:
        result=run(a.archives.resolve(strict=True),inv,n,a.jobs)
    else:
        with tempfile.TemporaryDirectory(prefix="confirm160-originals-") as td:
            d=Path(td);extract_parts(a.parts.resolve(strict=True),d,inv)
            result=run(d,inv,n,a.jobs)
    with out.open("x") as f:json.dump(result,f,sort_keys=True,indent=2);f.write("\n")
    print(json.dumps(result,sort_keys=True))
