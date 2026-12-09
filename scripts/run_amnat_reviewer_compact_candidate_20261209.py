"""Recalculate six main displays from compact scientific records.

Read-only; does not execute any biological model or retrieve data.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import numpy as np
from methods_november import pilot_report, bridge_report
from methods_matched import summarize_records
from methods_prediction import report as prediction_report
from methods_crossed import contrasts, summarize

ROOT=Path(__file__).resolve().parent
SETTINGS=("delayed_control","prior_selfing","pollen_discount","assurance_cost")
POLICIES=("fixed","evolving")
BUDGETS=("B8","B4p5")


def require(ok,msg):
    if not ok:raise ValueError(msg)


def read(name):return json.loads((ROOT/name).read_bytes())


def compare(a,b,path="",stats=None):
    if stats is None:stats={"exact_leaves":0,"float_leaves":0,"max_abs_difference":0.}
    if isinstance(b,dict):
        require(isinstance(a,dict) and set(a)==set(b),"keys "+path)
        for k in b:compare(a[k],b[k],path+"/"+k,stats)
    elif isinstance(b,list):
        require(isinstance(a,(list,tuple)) and len(a)==len(b),"length "+path)
        for i,(x,y) in enumerate(zip(a,b)):compare(x,y,path+"/"+str(i),stats)
    elif type(b) is float:
        require(type(a) in (int,float) and math.isfinite(a) and abs(a-b)<=1e-12,
                "numerical mismatch "+path)
        stats["float_leaves"]+=1;stats["max_abs_difference"]=max(stats["max_abs_difference"],abs(a-b))
    elif type(b) is int:
        # JSON 8 and 8.0 encode the same exact numeric value. Preserve strict
        # integer equality, never accept boolean coercion or a tolerance here.
        require(type(a) in (int,float) and a==b,"integer value "+path)
        if type(a) is float:stats.setdefault("exact_numeric_representation_only",[]).append(path)
        stats["exact_leaves"]+=1
    else:
        require(type(a) is type(b) and a==b,"value "+path);stats["exact_leaves"]+=1
    return stats


def verify_manifest():
    m=read("MANIFEST.json");rows=m["files"];names={x["path"] for x in rows}
    require(m["schema"]=="compact_scientific_review_candidate_v1" and len(names)==len(rows),"manifest")
    actual=set()
    for p in ROOT.rglob("*"):
        require(not p.is_symlink(),"symlink")
        if p.is_file():actual.add(p.relative_to(ROOT).as_posix())
    require(actual==names|{"MANIFEST.json"},"candidate file inventory")
    for x in rows:
        p=PurePosixPath(x["path"])
        require(not p.is_absolute() and ".." not in p.parts and "\\" not in str(p),"unsafe path")
        b=(ROOT/p).read_bytes()
        require(len(b)==x["bytes"] and hashlib.sha256(b).hexdigest()==x["sha256"],"file hash")
    return len(actual)


def csv_rows(name):
    with (ROOT/name).open(newline="",encoding="utf-8") as f:return list(csv.DictReader(f))


def boot(x,seed):
    a=np.asarray(x,dtype=float)
    require(a.shape==(64,) and np.isfinite(a).all(),"64 visitor histories")
    i=np.random.default_rng(seed).integers(0,64,size=(9999,64))
    return {"mean":float(a.mean()),"bootstrap95":np.quantile(a[i].mean(axis=1),[.025,.975]).tolist()}


def generality():
    data=read("data/generality_endpoints.json")
    records=data["main"]
    keys={(s,h,r,a,p) for s in SETTINGS for h in range(64) for r in range(8)
          for a in ("near","far") for p in POLICIES}
    lookup={}
    for x in records:
        s,h,r,a,p,alive,founder,end=x;k=(s,h,r,a,p)
        require(k in keys and k not in lookup and type(alive) is bool and
                isinstance(founder,(int,float)) and 0<=founder<=1,"generality case")
        require((alive and end is not None and 0<=end<=1) or (not alive and end is None),"endpoint")
        lookup[k]=(alive,founder,end)
    require(set(lookup)==keys and len(records)==8192,"main case inventory")
    null=data["structural_trace_equality"]
    require(len(null)==128 and all(x[-1] is True for x in null) and
        {tuple(x[:-1]) for x in null}=={(s,h,r,a) for s in SETTINGS for h in range(8)
            for r in range(2) for a in ("near","far")},"structural comparison records")
    out=[]
    for j,s in enumerate(SETTINGS):
        history=[[],[],[],[]]
        for h in range(64):
            pairs=[[],[],[],[]]
            for r in range(8):
                fn,ff,en,ef=[lookup[s,h,r,a,p] for p in POLICIES for a in ("near","far")]
                require(all(x[0] for x in (fn,ff,en,ef)),"historical occupied design")
                fd=ff[2]-fn[2];ed=ef[2]-en[2]
                for target,val in zip(pairs,(fd,ed,ed-fd,ff[2]-ff[1])):target.append(val)
            for target,val in zip(history,pairs):target.append(float(np.mean(val)))
        values=[boot(x,2611062026+1000*j+i+1) for i,x in enumerate(history)]
        fixed,evolving,delta,far=values
        out.append({"setting":s,"fixed_far_minus_near":fixed,"evolving_far_minus_near":evolving,
                    "attenuation_evolving_minus_fixed":delta,"fixed_far_change_from_founders":far,
                    "passes_frozen_rule":bool(fixed["mean"]<0 and fixed["bootstrap95"][1]<0
                       and delta["mean"]>0 and delta["bootstrap95"][0]>0)})
    return out


def fresh():
    d=read("data/fresh_founder_contrasts.json");out=[]
    rng=np.random.default_rng(5606162026)
    fi=rng.integers(0,8,(9999,8));vi=rng.integers(0,8,(9999,8))
    require([x["setting"] for x in d]==list(SETTINGS),"fresh setting inventory")
    for row in d:
        a=np.asarray(row["D_founder_by_visitor"],dtype=float)
        require(a.shape==(8,8) and np.isfinite(a).all(),"8 x 8 contrast")
        mean=float(a.mean());ci=np.quantile(a[fi[:,:,None],vi[:,None,:]].mean(axis=(1,2)),[.025,.975]).tolist()
        positive=int((a.mean(axis=1)>0).sum())
        out.append({"setting":row["setting"],"D":mean,"interval95":ci,"positive_founders":positive,
            "supported":bool(mean>0 and ci[0]>0 and positive>=6)})
    require(sum(x["supported"] for x in out)==3,"registered conjunction")
    return out


def confirm():
    d=read("data/registered_endpoint_indicators.json")
    g=np.asarray(d["genetic_first"]);o=np.asarray(d["alive"]);access=np.asarray(d["final_access"])
    death=np.asarray(d["extinction_first"])
    require(g.shape==o.shape==access.shape==death.shape==(160,160,2,2),"registered dimensions")
    require(all(np.isin(a,[0,1]).all() for a in (g,o,access,death)) and np.all(access<=o) and np.all(g+death<=1),"binary events")
    p=summarize(contrasts(g[:,:,:,0],o))
    arms={}
    for i,policy in enumerate(POLICIES):
        for j,budget in enumerate(BUDGETS):
            alive=int(o[:,:,i,j].sum());acc=int(access[:,:,i,j].sum())
            arms[policy+"_"+budget]={"alive":alive,"alive_accessible":acc,"genetic_first":int(g[:,:,i,j].sum()),
                "extinction_first":int(death[:,:,i,j].sum())}
    return {"primary":p,"arms":arms}


def transfer():
    d=read("data/transfer_group_records.json");cohorts=d["cohorts"];groups=d["groups"]
    c={tuple(x["key"]):x["distinct_alleles_M_I_A"] for x in cohorts}
    require(len(c)==len(cohorts)==64 and len(groups)==320,"transfer inventory")
    lookup={}
    for g in groups:
        k=tuple(g["key"]);require(len(k)==6 and k[:4] in c and k not in lookup and k[4] in range(5) and k[5]==.5,"transfer group and original fixed future cost")
        values=g["assay_changes_by_repeat"]
        require(len(values)==32 and sum(x is not None for x in values)==g["occupied"],"transfer occupancy")
        require(all(x is None or isinstance(x,(float,int)) and math.isfinite(x) for x in values),"assay values")
        require(type(g["initial_I_support"]) is bool,"initial support")
        lookup[k]=g
    require(set(lookup)=={k+(d,.5) for k in c for d in range(5)},"all destinations")
    entry={}
    tables=[]
    for policy in POLICIES:
        keys=[k for k in c if k[2]==policy];require(len(keys)==32,"32 cohorts per policy")
        for k in keys:require(len({lookup[k+(d,.5)]["initial_I_support"] for d in range(5)})==1,"entry support invariant")
        entry[policy]={"polymI":sum(c[k][1]>1 for k in keys),
            "polymA":sum(c[k][2]>1 for k in keys),"supportI":sum(lookup[k+(0,.5)]["initial_I_support"] for k in keys)}
        for dest in range(5):
            selected=[g for g in groups if g["key"][2]==policy and g["key"][4]==dest]
            v=[x for g in selected for x in g["assay_changes_by_repeat"] if x is not None]
            tables.append({"policy":policy,"destination":dest,"occupied":len(v),"allocated":1024,
                "performance":float(np.mean(v))})
    return {"entry":entry,"tables":tables}


def run(out):
    n=verify_manifest();ref=read("reference.json")
    pilot=pilot_report(csv_rows("data/paired_onsets.csv"))
    bridge=bridge_report(csv_rows("data/common_cohort_endpoints.csv"))
    general=generality();q1=fresh()
    d=read("data/matched_endpoints.json")
    matched={s:summarize_records(rows) for s,rows in d.items()}
    with np.load(ROOT/"data/prediction_matrix.npz",allow_pickle=False) as a:
        require(a.files==["means"] and a["means"].shape==(160,160,2,2,3),"prediction matrix")
        pred=prediction_report(a["means"])
    confirm_result=confirm();transfer_result=transfer()
    result={"figure1":pilot,"figure2":general,"figure3":{"fresh":q1,"bridge":bridge},
        "figure4":{"matched":matched,"prediction":pred},"figure5":confirm_result,"figure6":transfer_result}
    actual={"figure1_counts":pilot["counts"],
        "figure2":general,"figure3_fresh":q1,
        "figure3_bridge":[{"budget":x["budget"],"compression":round(x["compression"],4)} for x in bridge["gap_comparisons"]],
        "figure4_matched":matched,"figure4_prediction":pred,
        "figure5":confirm_result,"figure6":transfer_result}
    # The historical inference scope text is retained; all displayed counts and estimates must agree.
    # Diagnose every display before failing; all scientific checks remain mandatory.
    require(actual.keys()==ref.keys(),"display reference inventory")
    stats={"exact_leaves":0,"float_leaves":0,"max_abs_difference":0.,
           "exact_numeric_representation_only":[]}
    errors=[]
    for k in ref:
        try:compare(actual[k],ref[k],"/"+k,stats)
        except ValueError as exc:errors.append(str(exc))
    require(not errors,"display reference mismatch: "+"; ".join(errors))
    receipt={"status":"PASS_ALL_SIX_MAIN_DISPLAY_COMPACT_READBACKS","files_verified":n,
        "comparison":stats,"main_generality_cases":8192,"structural_comparisons":128,
        "paired_onset_paths":64,"common_cohort_paths":256,"matched_arm_endpoints":12288,
        "registered_crossings":25600,"transfer_cohorts":64,"transfer_groups":320,
        "new_biological_updates":0,"full_original_raw_archive":False,"anonymous_access_verified":False,
        "submission_ready":False}
    require(not out.exists() and ROOT not in (out.resolve(),*out.resolve().parents),"new external output")
    out.mkdir(parents=True)
    for name,value in (("results.json",result),("RECEIPT.json",receipt)):
        (out/name).write_text(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps(receipt,sort_keys=True))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
