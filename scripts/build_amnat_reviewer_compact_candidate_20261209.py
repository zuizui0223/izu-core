"""Author-side projection of authenticated source records into neutral compact data.

Does not write any original archive, simulate a population, or publish a deposit.
"""
import argparse
import ast
import gzip
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import tempfile
import zipfile
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
SETTINGS=("delayed_control","prior_selfing","pollen_discount","assurance_cost")
PINS={
"docs/deposit/chapter2_amnat_current_figure_source_review_intake_20261203.json":"645a6fb82ec05600cacc000353d7641d1973b89c",
"data/design/chapter2_public_archive_manifest_20261006.json":"835b76e24bf5b3ca729a8c42cbea0bc7a7a39cd4",
"data/design/chapter2_assurance_generality_20261006.json":"8b502da55f9dfcf6d36a6a749e32660de97317d7",
"data/results/chapter2_assurance_generality_20261006.json":"4d390b4fb1a5d05c3bf58ea3aee2b1251cf945a3",
"docs/deposit/chapter2_amnat_q1_original_recovery_20261201.json":"7ee79892d722b726f488c428b340ffd9f6a2d7e9",
"docs/deposit/chapter2_amnat_expiring_sources_readback_20261201.json":"4302c9856ee637877132a4c86ebfccd4ed3c6670",
"docs/audits/CHAPTER2_MATCHED_AI_REPEATABILITY_20261019.json":"21eef70390408c8d6ebd2c8fa597798875372fa4",
"docs/audits/CHAPTER2_FOUNDER_PREDICTABILITY_20261021.json":"9b43605d42497279016463119fe36162aebd579d",
"docs/audits/CHAPTER2_FOUNDER_PREDICTABILITY_MATRIX_20261021.npz":"86cd2c1262077276d00722ff6240a9bd40dfa6d1",
"docs/audits/CHAPTER2_CONFIRM160_COMPACT_RESULTS_20261019.json":"3a831be990369f779d7e8d53b5df614e85f52e81",
"docs/deposit/chapter2_confirm160_original_actions_preservation_20261202.json":"51eb815f054774c8ad28bdc982f5c0f141df1c5d",
"docs/audits/CHAPTER2_READAPTATION_DESCRIPTIVE_TABLES_20261019.json":"39d76613330b76a63b330b29166213e693fd03df",
"docs/deposit/chapter2_r5_original_preservation_20261202.json":"23b4288d05a70a2ff82fcbb6af90b807c7c1d80d",
"data/results/chapter2_direct_return_order_pilot_20261112.csv.gz":"e15d963c5bbf5fc66285ebd16b7eb0a0be9db7fa",
"data/results/chapter2_common_cohort_bridge_20261112.csv.gz":"d1d38ae672dd0c36ba8f7bb8f85b0d9fcff65f3e",
"scripts/check_chapter2_amnat_november_endpoints_20261203.py":"67a667cb40c6f10ffaca5883ac87f2fd3c4074bb",
"scripts/audit_matched_AI_repeatability_20261019.py":"cd243fbe480759873fa326ab5252092112ec932e",
"scripts/analyze_founder_predictability_20261021.py":"b385f3675013de2725a55778f9d76ba1a6094e67",
"scripts/q3_joint_inference_20261019.py":"61f10f1bb680310068136ea1b481f0c466c0f314"}
GUIDE="docs/deposit/AMNAT_NEUTRAL_COMPACT_REVIEW_CANDIDATE_20261209.md"


def require(ok,msg):
    if not ok:raise ValueError(msg)


def sha(b):return hashlib.sha256(b).hexdigest()


def canonical(obj):return (json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def pinned(p):
    raw=(ROOT/p).read_bytes()
    require(hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==PINS[p],"source pin "+p)
    return raw


def read(p):return json.loads(pinned(p))


def filecheck(path,size,h):
    with path.open("rb") as f:actual=hashlib.file_digest(f,"sha256").hexdigest()
    require(path.stat().st_size==size and actual==h,"original archive "+path.name)


def names(z):
    ns=z.namelist();require(len(ns)==len(set(ns)),"duplicate ZIP")
    for n in ns:
        p=PurePosixPath(n);require(not p.is_absolute() and ".." not in p.parts and "\\" not in n,"unsafe ZIP")
    return set(ns)


def methods(path,funcs,header,constant=None):
    s=pinned(path).decode();tree=ast.parse(s)
    selected=[]
    for n in tree.body:
        if isinstance(n,ast.FunctionDef) and n.name in funcs:selected.append((n.name,ast.get_source_segment(s,n)))
        elif constant and isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==constant for t in n.targets):
            selected.append((constant,ast.get_source_segment(s,n)))
    require({n for n,_ in selected}==set(funcs)|({constant} if constant else set()),"method selection")
    return (header+"\n\n"+"\n\n".join(x for _,x in selected)+"\n").encode()


def generality(path):
    filecheck(path,518373628,"a1cb9c780cec8ea61e60b76a42a36a22ba304fa85fdb5fc4249856c7cf7f0ec6")
    manifest=read("data/design/chapter2_public_archive_manifest_20261006.json")
    design=read("data/design/chapter2_assurance_generality_20261006.json")
    b=manifest["campaigns"]["assurance_generality"]
    require(sha(pinned(b["design_file"]))==b["design_sha256"],"design")
    h0=design["main_campaign"]["visitor_history_seeds"]["first"]
    r0=design["main_campaign"]["demographic_repeat_seeds"]["first"]
    expected={(kind,s,rate,h,r,a,p) for kind,rate,nh,nr in (("main",.01,64,8),("structural",0.,8,2))
        for s in SETTINGS for h in range(h0,h0+nh) for r in range(r0,r0+nr)
        for a in ("near","far") for p in ("fixed","evolving")}
    seen=set();keys_seen=set();markers=set();records=[];controls={};summaries=0
    with tempfile.TemporaryDirectory(prefix="source-extract-") as td:
        inner=Path(td)/"source.zip"
        with zipfile.ZipFile(path) as outer:
            require(names(outer)=={"chapter2_public_archive_20261006.zip","chapter2_public_archive_20261006.zip.receipt.json"},"outer members")
            with outer.open("chapter2_public_archive_20261006.zip") as a,inner.open("xb") as z:shutil.copyfileobj(a,z)
        filecheck(inner,518372739,"ed44adff9ae3833d2257d690f9b7654f0e54b4904751a3b96163d190613f78f8")
        with zipfile.ZipFile(inner) as outer:
            names(outer)
            require(outer.read("PUBLIC_ARCHIVE_MANIFEST.json")==pinned("data/design/chapter2_public_archive_manifest_20261006.json"),"embedded manifest")
            for rec in b["artifacts"]:
                member="raw-artifacts/assurance_generality/"+rec["name"]+".zip";raw=outer.read(member)
                require(len(raw)==rec["size_in_bytes"] and sha(raw)==rec["digest"].removeprefix("sha256:"),"generality source ZIP")
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    ns=names(z)
                    if "-shard-" not in rec["name"]:
                        saved=z.read(Path(b["committed_result_file"]).name)
                        require(sha(saved)=="d8812507a78264351f72326311f88625a9e01b4ea91c1ec922f8061daf777055","historical full summary")
                        summaries+=1;continue
                    marks=[n for n in ns if re.fullmatch(r"shard_\d+_complete.json",PurePosixPath(n).name)]
                    require(len(marks)==1,"one shard marker")
                    m=json.loads(z.read(marks[0]))
                    require(m["status"]=="completed" and m["shard_count"]==32 and m["design_sha256"]==b["design_sha256"],"shard admission")
                    require(marks[0].split("/")[-1] not in markers,"duplicate marker");markers.add(marks[0].split("/")[-1])
                    local=set()
                    for n in sorted(ns):
                        name=PurePosixPath(n).name
                        if not (name.startswith(("main_","structural_")) and name.endswith(".json")):continue
                        rr=json.loads(z.read(n));task=tuple(rr["task"])
                        require(task in expected and task not in seen,"original task")
                        kind,s,rate,h,r,a,p=task
                        k=f"{kind}_{s}_u{rate}_h{h}_r{r}_{a}_{p}"
                        require(name==k+".json" and n[:-5]+".npz" in ns,"case filename")
                        bts=z.read(n[:-5]+".npz");require(sha(bts)==rr["sha256"],"case bytes")
                        seen.add(task);local.add(k)
                        with np.load(io.BytesIO(bts),allow_pickle=False) as arr:trace=arr["trace"]
                        require(trace.shape==(1001,10),"stored trace shape")
                        if kind=="main":
                            alive=bool(trace[-1,0]>0);initial=float(trace[0,2])
                            end=float(trace[-1,2]) if alive else None
                            records.append([s,h-h0,r-r0,a,p,alive,initial,end])
                        else:controls[s,h-h0,r-r0,a,p]=trace
                    require(local==set(m["keys"]) and not(local&keys_seen),"marker case inventory");keys_seen|=local
    require(seen==expected and len(records)==8192 and len(controls)==256 and len(markers)==32 and summaries==1,"full original generality input admission")
    equal=[[s,h,r,a,bool(np.array_equal(controls[s,h,r,a,"fixed"],controls[s,h,r,a,"evolving"],equal_nan=True))]
        for s in SETTINGS for h in range(8) for r in range(2) for a in ("near","far")]
    require(all(x[-1] for x in equal),"structural control")
    return {"main":sorted(records),"structural_trace_equality":equal}


def q1_matched(directory):
    pins=read("docs/deposit/chapter2_amnat_expiring_sources_readback_20261201.json")
    matched={};fresh=None
    for r in pins["files"]:
        p=directory/Path(r["relative_path"]).name
        filecheck(p,r["bytes"],r["expected_sha256"])
        with zipfile.ZipFile(p) as z:
            require(names(z)==set(r["member_names"]) and z.testzip() is None,"original endpoint ZIP")
            if r["relative_path"].startswith("fresh_founder_readout/"):
                raw=z.read("Q1_FRESH_FOUNDER_REGISTERED_READOUT.json");j=json.loads(raw)
                require(sha(raw)=="142ba43d1b510a6b9201ad687e0db901e46628ea8d46dd38dd8499b5cdd43c6a" and
                    j["adjudication"]=="fresh_founder_4setting_inconclusive","fresh founder original readout")
                fresh=[{k:x[k] for k in ("setting","D_founder_by_visitor")} for x in j["settings"]]
            else:
                member=next(n for n in r["member_names"] if n.endswith(".json"));j=json.loads(z.read(member))
                require(j["cases"]==3072 and len(j["records"])==3,"original repeated case count")
                rows=[]
                for record in j["records"]:
                    histories=[]
                    for h in record["histories"]:
                        histories.append({**{k:h[k] for k in ("history_seed","eligible","far_minus_near_assurance","far_minus_near_investment")},
                            "per_repeat":[{k:x[k] for k in ("demographic_seed","paired_occupied","near_assurance","near_investment","far_assurance","far_investment")} for x in h["per_repeat"]]})
                    rows.append({"initial_state":{"id":record["initial_state"]["id"]},"histories":histories})
                matched[j["setting"]]=rows
    require(fresh is not None and set(matched)==set(SETTINGS),"5 small archive coverage")
    return fresh,matched


def confirm(path):
    inventory=read("docs/deposit/chapter2_confirm160_original_actions_preservation_20261202.json")
    r=next(x for x in inventory["source_actions_artifacts"] if x["name"]=="q3-confirm160-summary.zip")
    filecheck(path,r["bytes"],r["sha256"])
    shapes=(160,160,2,2)
    g=np.full(shapes,-1,int);o=g.copy();a=g.copy();death=g.copy();seen=set()
    with zipfile.ZipFile(path) as z:
        index={PurePosixPath(n).name:n for n in names(z)}
        require(len(index)==len(names(z)) and z.testzip() is None,"summary ZIP inventory")
        raw=z.read(index["SUMMARY160.json"]);summary=json.loads(raw)
        require(sha(raw)=="6a1ede3caa62a13f1c3be8b38c66d5d6985000f2f0a4369a6f1f89c7c8bb91c6","original summary")
        for i in range(32):
            sraw=z.read(index[f"seal-{i}.json"]);seal=json.loads(sraw)
            require(seal["seal_sha256"] in summary["shard_seals"] and seal["complete"] is True and
                seal["contract"]["shard"]==i and len(seal["records"])==800,"original worker seal")
            hashrows=dict((n,h) for h,n in (l.split() for l in z.read(index[f"hashes-{i}.txt"]).decode().splitlines()))
            require(hashrows[f"seal-{i}.json"]==sha(sraw),"sealed transport")
            for row in seal["records"]:
                fi=row["founder"]-501001;vi=row["visitor"]-502001
                require(0<=fi<160 and 0<=vi<160 and (fi*160+vi)%32==i and (fi,vi) not in seen,"crossing identity")
                seen.add((fi,vi))
                for arm in row["arms"]:
                    pi=("fixed","evolving").index(arm["policy"]);bi=("B8","B4p5").index(arm["stage"])
                    key=(fi,vi,pi,bi);require(g[key]==-1,"duplicate arm")
                    g[key]=int(arm["genetic_first"][0]);death[key]=int(arm["extinction_first"][0])
                    o[key]=int(arm["alive"]);a[key]=int(arm["final_access"][0])
    require(len(seen)==25600 and all(np.all(x>=0) for x in (g,o,a,death)) and
        g[:,:,:,0].tolist()==summary["genetic_loss_inputs"] and o.tolist()==summary["occupancy_inputs"],"registered input parity")
    return {"genetic_first":g.tolist(),"alive":o.tolist(),"final_access":a.tolist(),"extinction_first":death.tolist()}


def transfer(path):
    src=read("docs/deposit/chapter2_r5_original_preservation_20261202.json")["source"]
    filecheck(path,src["bytes"],src["sha256"])
    with zipfile.ZipFile(path) as z:
        names(z)
        raw=z.read("SUMMARY.json");summary=json.loads(raw)
        require(sha(raw)=="e6d2cef5cc8963a5debd37b9ad325181becabfefa6d05e43b6ffc0f2b2fe2b03" and
            json.loads(z.read("COMPLETE.json"))["summary_sha256"]==sha(raw),"original R5 summary")
        require(summary["allocated"]==10240 and summary["cohorts"]==64 and len(summary["groups"])==320,"R5 source count")
        cohorts=[]
        for item in json.loads(z.read("cohorts/manifest.json"))["files"]:
            raw=z.read("cohorts/"+item["file"]);require(sha(raw)==item["sha256"],"cohort source hash")
            with np.load(io.BytesIO(raw),allow_pickle=False) as a:
                counts=[len(np.unique(a["alleles"][:,locus,:])) for locus in range(3)]
            cohorts.append({"key":item["key"],"distinct_alleles_M_I_A":counts})
        groups=[]
        for g in summary["groups"]:
            require(g["repeats"]==32 and len(g["support_by_repeat"])==32,"32 futures")
            support=[x["rows"][0]["initial_I_support"] for x in g["support_by_repeat"]]
            require(len(set(support))==1,"constant initial I support")
            groups.append({"key":g["key"],"occupied":g["occupancy"]["count"],
                "assay_changes_by_repeat":g["assay_changes_by_repeat"],"initial_I_support":support[0]})
    return {"cohorts":cohorts,"groups":groups}


def build(source,out):
    require(not out.exists(),"fresh output")
    files={"README.md":(ROOT/GUIDE).read_bytes(),
        "verify.py":(ROOT/"scripts/run_amnat_reviewer_compact_candidate_20261209.py").read_bytes(),
        "requirements.txt":b"numpy==2.2.6\nscipy==1.15.3\n",
        "methods_november.py":methods("scripts/check_chapter2_amnat_november_endpoints_20261203.py",
            ["require","order_label","onset","pilot_report","mean","rounded_match","bridge_report"],
            "from collections import Counter\nfrom itertools import product\nimport math","CLASSES"),
        "methods_matched.py":methods("scripts/audit_matched_AI_repeatability_20261019.py",
            ["require","label","summarize_records"],"import math\nfrom statistics import mean,variance"),
        "methods_prediction.py":methods("scripts/analyze_founder_predictability_20261021.py",
            ["scores","report"],"import numpy as np"),
        "methods_crossed.py":methods("scripts/q3_joint_inference_20261019.py",
            ["contrasts","ph_statistics","summarize"],"import numpy as np\nfrom scipy.stats import t"),
        "data/paired_onsets.csv":gzip.decompress(pinned("data/results/chapter2_direct_return_order_pilot_20261112.csv.gz")),
        "data/common_cohort_endpoints.csv":gzip.decompress(pinned("data/results/chapter2_common_cohort_bridge_20261112.csv.gz")),
        "data/prediction_matrix.npz":pinned("docs/audits/CHAPTER2_FOUNDER_PREDICTABILITY_MATRIX_20261021.npz")}
    fresh,matched=q1_matched(source)
    files["data/generality_endpoints.json"]=canonical(generality(source/"evolution.zip"))
    files["data/fresh_founder_contrasts.json"]=canonical(fresh)
    files["data/matched_endpoints.json"]=canonical(matched)
    files["data/registered_endpoint_indicators.json"]=canonical(confirm(source/"confirm160-summary.zip"))
    files["data/transfer_group_records.json"]=canonical(transfer(source/"r5.zip"))
    f=read("docs/deposit/chapter2_amnat_current_figure_source_review_intake_20261203.json")["figures"]
    gen=read("data/results/chapter2_assurance_generality_20261006.json")["settings"]
    c=read("docs/audits/CHAPTER2_CONFIRM160_COMPACT_RESULTS_20261019.json")
    q=read("docs/deposit/chapter2_amnat_q1_original_recovery_20261201.json")["readback"]["per_setting"]
    ref={"figure1_counts":{arm:[x[arm] for x in f[0]["values"]] for arm in ("native","pooled")},
        "figure2":[{k:x[k] for k in ("setting","fixed_far_minus_near","evolving_far_minus_near",
            "attenuation_evolving_minus_fixed","fixed_far_change_from_founders","passes_frozen_rule")} for x in gen],
        "figure3_fresh":q,"figure3_bridge":f[2]["values"]["bridge"],
        "figure4_matched":read("docs/audits/CHAPTER2_MATCHED_AI_REPEATABILITY_20261019.json")["settings"],
        "figure4_prediction":read("docs/audits/CHAPTER2_FOUNDER_PREDICTABILITY_20261021.json")["results"],
        "figure5":{k:c[k] for k in ("primary","arms")},
        "figure6":{k:f[5]["values"][k] for k in ("entry","tables")}}
    files["reference.json"]=canonical(ref)
    # Explicit allowlist of output files and narrow identifier screen. The
    # source-to-review crosswalk is NOT included in the candidate.
    bad=re.compile(rb"(?i)(zuizui|github(?:usercontent)?\.com|github\.io|/home/runner|file_0000|sdmntpr|orcid\.org|rachel|zhang\s+ruiqi|ruiqi\s+zhang|@tohoku\.ac\.jp|workflow_run_id|artifact_id|source_commit|git_blob_sha1)")
    for name,raw in files.items():
        require(not bad.search(name.encode()),"identifying output path")
        if name.endswith(".npz"):
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                require(names(z)=={"means.npy"} and not bad.search(z.read("means.npy")[:1024]),"binary metadata")
        else:require(not bad.search(raw),"identifying text field in "+name)
    manifest={"schema":"compact_scientific_review_candidate_v1",
        "scope":"Derived scientific records for six main displays; not full original data or anonymous access",
        "files":[{"path":p,"bytes":len(b),"sha256":sha(b)} for p,b in sorted(files.items())]}
    files["MANIFEST.json"]=canonical(manifest)
    with zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p,b in sorted(files.items()):
            i=zipfile.ZipInfo(p,(1980,1,1,0,0,0));i.external_attr=0o100644<<16
            z.writestr(i,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(out) as z:
        require(z.testzip() is None and names(z)==set(files) and all(z.read(k)==v for k,v in files.items()),"candidate readback")
    print(json.dumps({"status":"NEUTRAL_COMPACT_CANDIDATE_BUILT","files":len(files),"bytes":out.stat().st_size,
        "sha256":sha(out.read_bytes()),"source_pins_verified":len(PINS),"explicit_identifier_screen_pass":True,
        "raw_original_archives_included":False,"new_biological_updates":0,"submission_ready":False},sort_keys=True))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();build(a.source,a.out)
