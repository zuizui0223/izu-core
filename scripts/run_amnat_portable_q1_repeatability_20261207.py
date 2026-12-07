"""Read preserved Q1 and repeatability inputs only; no biological updates."""
import argparse
import hashlib
import importlib.metadata as md
import io
import json
import math
import os
from pathlib import Path,PurePosixPath
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parent
RECOVERY="docs/deposit/chapter2_amnat_q1_original_recovery_20261201.json"
MATCHED="docs/audits/CHAPTER2_MATCHED_AI_REPEATABILITY_20261019.json"
SOURCE="data/results/model3_joint_syndrome_finite_frozen_20261004.json"
DESIGN="data/design/model3_joint_syndrome_finite_followup_20261004.json"
BRIDGE="data/design/model3_ch2_bridge_20260927.json"


def require(ok,msg):
    if not ok:raise ValueError(msg)


def sha(b):return hashlib.sha256(b).hexdigest()


def safe(s):
    p=PurePosixPath(s)
    require(p.as_posix()==s and not p.is_absolute() and ".." not in p.parts and "\\" not in s
        and s!="." and not s.endswith("/"),"unsafe member "+s)
    return p


def members(z):
    n=z.namelist();require(len(n)==len(set(n)),"duplicate members")
    for s in n:safe(s)
    return n


def verify_kit():
    inv=json.loads((ROOT/"MANIFEST.json").read_bytes())
    require(inv["schema"]=="amnat_portable_q1_repeatability_v1","kit schema")
    rows=inv["members"];want={r["path"] for r in rows}
    require(len(want)==len(rows) and "MANIFEST.json" not in want,"duplicate manifest")
    actual=set()
    for p in ROOT.rglob("*"):
        require(not p.is_symlink(),"kit symlink")
        if p.is_file():actual.add(p.relative_to(ROOT).as_posix())
    require(actual==want|{"MANIFEST.json"},"kit members")
    for r in rows:
        b=(ROOT/safe(r["path"])).read_bytes()
        require(len(b)==r["bytes"] and sha(b)==r["sha256"],"kit hash "+r["path"])
    pins=json.loads((ROOT/"SOURCE_MANIFEST.json").read_bytes())
    for p,h in pins["q1_source_sha256"].items():require(sha((ROOT/"q1"/safe(p)).read_bytes())==h,"Q1 source")
    for p,h in pins["matched_source_sha256"].items():require(sha((ROOT/"matched"/safe(p)).read_bytes())==h,"matched source")
    rec=json.loads((ROOT/RECOVERY).read_bytes())
    require(sha(json.dumps(pins["q1_source_sha256"],sort_keys=True,separators=(",",":")).encode())==
        rec["readback"]["source_manifest_sha256"],"original Q1 source manifest")
    return len(rows)+1


def compare(a,b,path="",stat=None):
    if stat is None:stat={"float_leaves":0,"exact_leaves":0,"max_abs_difference":0.}
    if isinstance(b,dict):
        require(isinstance(a,dict) and set(a)==set(b),"keys "+path)
        for k in b:compare(a[k],b[k],path+"/"+k,stat)
    elif isinstance(b,list):
        require(isinstance(a,list) and len(a)==len(b),"list "+path)
        for i,(x,y) in enumerate(zip(a,b)):compare(x,y,path+"/"+str(i),stat)
    elif type(b) is float:
        require(type(a) in (float,int) and math.isfinite(a) and abs(a-b)<=1e-12,"float "+path)
        stat["float_leaves"]+=1;stat["max_abs_difference"]=max(stat["max_abs_difference"],abs(a-b))
    else:
        require(type(a) is type(b) and a==b,"value "+path);stat["exact_leaves"]+=1
    return stat


def aggregate(p):
    from scripts.check_chapter2_q1_aggregate_readback_20261201 import check
    v=check(p)
    require(v["stored_verdict"]=="fresh_founder_4setting_inconclusive" and
        sum(x["setting_pass"] for x in v["rows"])==3,"registered decision")
    return v


def matched(directory):
    from scripts.audit_matched_AI_repeatability_20261019 import summarize_records
    ref=json.loads((ROOT/MATCHED).read_bytes())
    src=ROOT/"matched"
    source=json.loads((src/SOURCE).read_bytes());design=json.loads((src/DESIGN).read_bytes())
    bridge=json.loads((src/BRIDGE).read_bytes())
    pins=json.loads((ROOT/"docs/deposit/chapter2_amnat_expiring_sources_readback_20261201.json").read_bytes())
    rows={Path(x["relative_path"]).name:x for x in pins["files"] if x["relative_path"].startswith("matched_repeatability/")}
    require(len(rows)==4 and {p.name for p in directory.glob("*.zip")}==set(rows),"matched file inventory")
    result={};sources={};total=0
    for name,meta in source["provenance"]["artifacts"].items():
        filename="model3-finite-joint-syndrome-"+name+".zip"
        raw=(directory/filename).read_bytes();pin=rows[filename]
        require(len(raw)==pin["bytes"] and sha(raw)==pin["expected_sha256"]==meta["digest_sha256"],"matched outer bytes")
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            require(set(members(z))==set(pin["member_names"]) and z.testzip() is None,"matched ZIP members")
            member="finite_"+name+".json";b=z.read(member);d=json.loads(b)
        require(d["setting"]==name and d["cases"]==3072 and len(d["records"])==3,"matched cases")
        starts={s["id"]:s for s in design["initial_states"]}
        require({s["initial_state"]["id"] for s in d["records"]}==set(starts),"start inventory")
        for record in d["records"]:
            require(record["initial_state"]==starts[record["initial_state"]["id"]],"initial state")
            require({h["history_seed"] for h in record["histories"]}==set(bridge["history_seeds"]),"history inventory")
            for h in record["histories"]:
                require({x["demographic_seed"] for x in h["per_repeat"]}==set(design["demographic_seeds"]),"demography inventory")
        report=summarize_records(d["records"])
        require(sum(x["allocated_arm_trajectories"] for x in report.values())==3072 and
            abs(sum(x["occupied_arm_trajectories"] for x in report.values())/3072-
                d["terminal_occupancy_fraction_all_trajectories"])<=1e-12,"occupancy")
        result[name]=report;total+=3072
        sources[name]={"artifact_id":meta["id"],"archive_sha256":sha(raw),"json_member":member,"json_sha256":sha(b)}
    stat=compare(result,ref["settings"]);compare(sources,ref["sources"])
    require(total==12288,"total arms")
    central={k:{t:v["central"][t]["far_identical_endpoint_contexts"] for t in ("A","I")} for k,v in result.items()}
    return {"status":"PORTABLE_MATCHED_AI_ALL_ENDPOINT_STATISTICS_PASS","original_zips":4,
        "original_arm_trajectories":total,"comparison":stat,"central_far_identical":central,
        "source_hashes":ref["input_sha256"],"source_commit":source["provenance"]["head_sha"],
        "all_settings_match":True,"new_biological_updates":0}


def bridge(p):
    from scripts.audit_amnat_bridge_repeatability_upload_20261204 import run
    require(p.stat().st_size==945025 and sha(p.read_bytes())==
        "aa560cb53a63bca2edd13fdb241b61911ec3f28e49f7a0a356ad7fc2330dcf9f","original saved bridge bundle")
    return run(p)


def q1_raw(p):
    rec=json.loads((ROOT/RECOVERY).read_bytes());pin=rec["original_archive"];r=rec["readback"]
    require(p.stat().st_size==pin["bytes"] and sha(p.read_bytes())==pin["sha256"],"original backup identity")
    expected={x["file"]:x for x in r["sha256_original_shard_zip_files"]}
    with tempfile.TemporaryDirectory(prefix="q1-exact-original-") as t:
        work=Path(t)/"traces";work.mkdir()
        with zipfile.ZipFile(p) as z:
            require(z.testzip() is None,"outer CRC")
            ns=members(z);found={}
            for n in ns:
                b=PurePosixPath(n).name
                if b in expected:
                    require(b not in found,"duplicate original shard")
                    found[b]=n
            require(set(found)==set(expected),"32 original shards")
            for i,(name,n) in enumerate(sorted(found.items())):
                raw=z.read(n);x=expected[name]
                require(len(raw)==x["bytes"] and sha(raw)==x["sha256"],"shard identity")
                with zipfile.ZipFile(io.BytesIO(raw)) as a:
                    for m in members(a):
                        target=work/str(i)/safe(m);target.parent.mkdir(parents=True,exist_ok=True)
                        with target.open("xb") as f:f.write(a.read(m))
        env=dict(os.environ)
        for k in ("PYTHONPATH","PYTHONHOME","PYTHONSTARTUP"):env.pop(k,None)
        env.update(PYTHONNOUSERSITE="1",PYTHONDONTWRITEBYTECODE="1")
        code="""import json,sys,hashlib
from pathlib import Path
from scripts.run_chapter2_q1_fresh_founders_20261016 import load_frozen
from scripts import historical_q1_summary as old
from scripts import summarize_chapter2_q1_fresh_founders_20261016 as new
from scripts.audit_chapter2_two_propositions_20261016 import fresh_founder_archive_gate
import numpy as np
root=Path(sys.argv[1]);d,_=load_frozen()
paths=old.verify_complete(root,d);prior=old.summarize(paths,d)
prior_bytes=(json.dumps(prior,indent=2,allow_nan=False)+'\\n').encode()
assert hashlib.sha256(prior_bytes).hexdigest()==sys.argv[2]
paths=new.verify_complete(root,d);result=new.summarize(paths,d)
assert result['verified_matching_full_initial_genomes']==1024
assert result['independent_full_initial_genomes']==8
assert result['adjudication']=='fresh_founder_4setting_inconclusive'
genomes={}
for task,p in paths.items():
    if task[0]=='main':
        _,_,_,genome=new.load_trace(p,d)
        new.register_initial_genome(genomes,task[3],genome)
fresh=fresh_founder_archive_gate(root)
print(json.dumps(dict(status='PORTABLE_Q1_ALL1088_RAW_READBACK_PASS',historical_registered_sha256=hashlib.sha256(prior_bytes).hexdigest(),verified_cases=len(paths),founder_genomes=genomes,registered_verdict=result['adjudication'],null_pairs=result['null_structural_gate']['matched_pairs'],per_setting=[dict(setting=x['setting'],D=x['D_mean'],interval95=x['D_two_way_crossed_bootstrap95'],positive_founders=x['positive_founders'],supported=x['passes_registered_setting_rule']) for x in result['settings']],retrospective_fixed_A=fresh,new_biological_updates=0),sort_keys=True))
"""
        # These readout modules import frozen producer helpers, but never invoke simulate/run_shard.
        result=json.loads(subprocess.check_output([sys.executable,"-B","-s","-c",code,str(work),r["registered_readout_sha256"]],
            cwd=ROOT/"q1",env=env,text=True))
    require(result["verified_cases"]==1088 and result["null_pairs"]==32 and
        result["founder_genomes"]==r["founder_genome_sha256"],"raw founder identity")
    compare(result["per_setting"],r["per_setting"])
    return result


def self_check():
    from scripts import audit_amnat_bridge_repeatability_upload_20261204 as bridge
    from scripts import check_chapter2_q1_aggregate_readback_20261201 as aggregate
    bridge.verify_pins();bridge.original.read_config()
    env=dict(os.environ);env.pop("PYTHONPATH",None);env["PYTHONDONTWRITEBYTECODE"]="1"
    code="""import hashlib,json
from scripts.run_chapter2_q1_fresh_founders_20261016 import load_frozen,source_manifest,declared_tasks
from scripts import historical_q1_summary
from scripts import summarize_chapter2_q1_fresh_founders_20261016
from scripts import audit_chapter2_two_propositions_20261016
d,_=load_frozen()
print(json.dumps(dict(tasks=len(declared_tasks(d)),source_manifest_sha256=hashlib.sha256(json.dumps(source_manifest(),sort_keys=True,separators=(',',':')).encode()).hexdigest())))
"""
    q=json.loads(subprocess.check_output([sys.executable,"-B","-s","-c",code],cwd=ROOT/"q1",env=env,text=True))
    r=json.loads((ROOT/RECOVERY).read_bytes())["readback"]
    require(q["tasks"]==1088 and q["source_manifest_sha256"]==r["source_manifest_sha256"],"raw import/design preflight")
    return {"status":"PORTABLE_Q1_BRIDGE_SOURCE_PREFLIGHT_PASS","q1_declared_tasks":q["tasks"],
        "q1_source_manifest_sha256":q["source_manifest_sha256"],"bridge_source_pins_verified":True,
        "original_raw_q1_executed":False,"original_bridge_executed":False}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True)
    for name in ("aggregate","matched","q1-raw","bridge"):g.add_argument("--"+name,type=Path)
    g.add_argument("--self-check",action="store_true")
    p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    out=a.out.resolve();require(not out.exists() and ROOT not in out.parents,"fresh output outside kit")
    n=verify_kit()
    if a.self_check:v=self_check()
    else:
        f,pth=next((f,getattr(a,k)) for k,f in [("aggregate",aggregate),("matched",matched),("q1_raw",q1_raw),("bridge",bridge)] if getattr(a,k))
        v=f(pth.resolve(strict=True))
    v.update(kit_members=n,python=sys.version.split()[0],package_versions={k:md.version(k) for k in ("numpy","scipy","psutil","threadpoolctl")},git_checkout_required=False,new_biological_updates=0,anonymous_reviewer_access_verified=False,submission_ready=False)
    with out.open("x") as h:json.dump(v,h,sort_keys=True,indent=2,allow_nan=False);h.write("\n")
    print(json.dumps(v,sort_keys=True,allow_nan=False))
