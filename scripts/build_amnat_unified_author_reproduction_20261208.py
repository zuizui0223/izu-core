"""Assemble exact previously executed source-only kits; no original data transfer."""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import zipfile

ROOT=Path(__file__).resolve().parents[1]
PREFIX="docs/deposit/"
PINS={
 "compact":("chapter2_amnat_portable_readback_20261207.json","7baff6dd2fc5e8390f398fc750bb4f25e679458b","amnat-portable-readback-20261207.zip"),
 "evolution":("chapter2_amnat_portable_evolution_readback_20261207.json","10465073d8c7751c145a69c5cc90e554473c58ea","amnat-portable-evolution-20261207.zip"),
 "confirm160":("chapter2_amnat_portable_confirm160_readback_20261207.json","902c4f5950b3351b5441ee7a1bec02067d1b7e24","amnat-portable-confirm160-20261207.zip"),
 "q1-repeatability":("chapter2_amnat_portable_q1_repeatability_readback_20261207.json","c69b6bcbeacea05b3a05a617fea6cb8bc185fe79","amnat-portable-q1-repeatability-20261207.zip")}
GUIDE="docs/deposit/AMNAT_UNIFIED_AUTHOR_REPRODUCTION_20261208.md"
INPUTS={
 "r5":{"filename":"readaptation-checkpoint-1.zip","bytes":370674547,"sha256":"3a8014a0706daec862a9dad46a1a211a4032e7872d2dbbc8022222de58cc1399"},
 "evolution":{"filename":"chapter2-public-archive-20261006-actions-38136144236.zip","bytes":518373628,"sha256":"a1cb9c780cec8ea61e60b76a42a36a22ba304fa85fdb5fc4249856c7cf7f0ec6"},
 "aggregate":{"filename":"q1-new-founder-registered-complete-readout.zip","bytes":6237,"sha256":"c5221caf1295f388a113fe18c059d44dccf139e3ce8782f7a54b96ff38294f0f"},
 "q1raw":{"filename":"izu_core_q1_1088_original_raw_backup_20261016.zip","bytes":47405526,"sha256":"5ef0cdd2355c175ce05c981039f5ba406e27a18679dc71c0d6f41662186d3301"},
 "bridge":{"filename":"ch2_fig3_panelA_original_endpoint_artifacts_verified_20261015.zip","bytes":945025,"sha256":"aa560cb53a63bca2edd13fdb241b61911ec3f28e49f7a0a356ad7fc2330dcf9f"}}


def require(ok,msg):
    if not ok:raise ValueError(msg)


def sha(b):return hashlib.sha256(b).hexdigest()


def blob(b):return hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()


def read_json(p):return json.loads((ROOT/p).read_bytes())


def route(kit,argument,status,prior,inputs,input_type="file"):
    return {"kit":kit,"argument":argument,"expected_status":status,"prior_validation":prior,
            "original_inputs":inputs,"input_type":input_type}


def build(wrappers,out):
    require(not out.exists(),"fresh output")
    files={"README.md":(ROOT/GUIDE).read_bytes(),
        "run.py":(ROOT/"scripts/run_amnat_unified_author_reproduction_20261208.py").read_bytes()}
    kits={}
    for name,(receipt,pin,inner) in PINS.items():
        rb=(ROOT/PREFIX/receipt).read_bytes();require(blob(rb)==pin,"receipt identity "+name)
        rec=json.loads(rb);a=rec["artifact"];b=rec["build_receipt"]
        wrapper=wrappers/(name+".zip");raw=wrapper.read_bytes()
        require(len(raw)==a["bytes"] and sha(raw)==a["sha256"],"original kit wrapper identity "+name)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            ns=z.namelist();require(len(ns)==len(set(ns)) and ns.count(inner)==1 and z.testzip() is None,"wrapper CRC/inventory")
            kit=z.read(inner)
        expected_bytes=b.get("zip_bytes",b.get("bytes"));expected_sha=b.get("zip_sha256",b.get("sha256"))
        require(len(kit)==expected_bytes and sha(kit)==expected_sha,"exact executed inner kit "+name)
        runtime=rec.get("readback_receipt",rec.get("source_preflight"))
        path="kits/"+name+".zip";rp="receipts/"+receipt
        files[path]=kit;files[rp]=rb
        kits[name]={"name":name,"path":path,"bytes":len(kit),"sha256":sha(kit),
            "members":b["members"],"python":runtime["python"],"packages":runtime["package_versions"],
            "receipt_path":rp,"receipt_git_blob":pin,"original_wrapper_id":a["id"],
            "original_wrapper_sha256":a["sha256"],"original_wrapper_bytes":a["bytes"]}
    confirm=read_json(PREFIX+"chapter2_confirm160_original_actions_preservation_20261202.json")
    matched=read_json(PREFIX+"chapter2_amnat_expiring_sources_readback_20261201.json")
    originals=[{k:x[k] for k in ("name","bytes","sha256")} for x in confirm["source_actions_artifacts"]]
    parts=confirm["private_preservation"]["parts"]
    parts=[{"filename":x["filename"],"bytes":x["bytes"],"sha256":x["sha256"]} for x in parts]
    four=[{"filename":Path(x["relative_path"]).name,"bytes":x["bytes"],"sha256":x["expected_sha256"]}
        for x in matched["files"] if x["relative_path"].startswith("matched_repeatability/")]
    require(len(originals)==33 and len(parts)==8 and len(four)==4,"external input coverage")
    routes={
     "compact":route("compact","--r5-original","PORTABLE_READBACK_ALL_SIX_PROCEDURES_PASS","ORIGINAL_READBACK_PASS", [INPUTS["r5"]]),
     "evolution":route("evolution","--outer","PORTABLE_EVOLUTION_BOTH_FULL_SUMMARIES_EXACT","ORIGINAL_READBACK_PASS",[INPUTS["evolution"]]),
     "confirm160":route("confirm160","--archives","PORTABLE_CONFIRM160_ALL_ORIGINAL_GENOTYPE_ENDPOINTS_PASS","ORIGINAL_READBACK_PASS",originals,"directory"),
     "confirm160-parts":route("confirm160","--parts","PORTABLE_CONFIRM160_ALL_ORIGINAL_GENOTYPE_ENDPOINTS_PASS","ADAPTER_NOT_EXECUTED",parts,"directory"),
     "q1-aggregate":route("q1-repeatability","--aggregate","AGGREGATE_ARITHMETIC_REPRODUCED_ONLY","ORIGINAL_AGGREGATE_READBACK_PASS",[INPUTS["aggregate"]]),
     "matched":route("q1-repeatability","--matched","PORTABLE_MATCHED_AI_ALL_ENDPOINT_STATISTICS_PASS","ORIGINAL_ENDPOINT_READBACK_PASS",four,"directory"),
     "q1-raw":route("q1-repeatability","--q1-raw","PORTABLE_Q1_ALL1088_RAW_READBACK_PASS","SOURCE_PREFLIGHT_ONLY_IN_PORTABLE_KIT",[INPUTS["q1raw"]]),
     "bridge":route("q1-repeatability","--bridge","PASS_ORIGINAL_BRIDGE_17_ZIPS_AND_REPEATABILITY_POINT_ESTIMATES","SOURCE_PREFLIGHT_ONLY_IN_PORTABLE_KIT",[INPUTS["bridge"]]),
     "q1-preflight":route("q1-repeatability",None,"PORTABLE_Q1_BRIDGE_SOURCE_PREFLIGHT_PASS","SOURCE_PREFLIGHT_PASS",[],"none")}
    m={"schema":"amnat_unified_author_suite_v1","kits":kits,"routes":routes,
       "figure_map":{"1":["compact"],"2":["evolution"],"3":["compact","q1-aggregate","q1-raw"],
          "4":["matched","compact"],"5":["confirm160","confirm160-parts"],"6":["compact"]},
       "remaining":["Portable execution with actual private Q1 raw and original historical bridge backups",
         "Alternate eight-part confirm160 adapter execution",
         "Remaining supplementary source closure and missing historical metadata",
         "Independent saved Library-copy SHA/CRC and author-approved anonymous reviewer deposit",
         "Licence/rights, author approvals, access checks and submission"],
       "author_side_only":True,"submission_ready":False,
       "members":[{"path":p,"bytes":len(b),"sha256":sha(b)} for p,b in sorted(files.items())]}
    files["MANIFEST.json"]=(json.dumps(m,indent=2,sort_keys=True)+"\n").encode()
    with zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for n,b in sorted(files.items()):
            i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.external_attr=0o100644<<16
            z.writestr(i,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(out) as z:
        require(z.testzip() is None and z.namelist()==sorted(files) and all(z.read(n)==b for n,b in files.items()),"suite readback")
    print(json.dumps({"status":"UNIFIED_AUTHOR_SUITE_BUILT","members":len(files),"kits":len(kits),
        "inner_members":sum(x["members"] for x in kits.values()),"routes":len(routes),
        "bytes":out.stat().st_size,"sha256":sha(out.read_bytes()),"original_raw_data_included":False},sort_keys=True))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--wrappers",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();build(a.wrappers,a.out)
