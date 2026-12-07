"""Portable wrapper for the exact December 2 original-Actions endpoint reader.
Accept the eight verified private preservation parts, or the 33 original
Actions ZIPs. Never read draft-release URLs, overwrite inputs, or run biology.
"""
import argparse, hashlib, importlib, json, multiprocessing, shutil, sys, tempfile, zipfile
from pathlib import Path, PurePosixPath
ROOT=Path(__file__).resolve().parent
FROZEN_SHA="278a2ce6ea6c1e0c248d09a602783ca729f08c20b1228c6715324f5122467442"
PRESERVATION_BLOB="51eb815f054774c8ad28bdc982f5c0f141df1c5d"
def check(ok,msg):
    if not ok:raise ValueError(msg)
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def identity(p,n,h):
    check(p.is_file() and not p.is_symlink() and p.stat().st_size==n and sha(p)==h,"identity "+p.name)
def verify_kit():
    m=json.loads((ROOT/"MANIFEST.json").read_bytes())
    expected={r["path"] for r in m}
    actual={p.name for p in ROOT.iterdir() if p.is_file()}
    check(len(expected)==len(m) and actual==expected|{"MANIFEST.json"},"kit inventory")
    for x in m:identity(ROOT/x["path"],x["bytes"],x["sha256"])
    check(sha(ROOT/"verify_confirm160_actions.py")==FROZEN_SHA,"December 2 exact verifier")
    raw=(ROOT/"preservation.json").read_bytes()
    check(hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==PRESERVATION_BLOB,"preservation receipt blob")
    return json.loads(raw)
def run(args):
    check(sys.platform.startswith("linux") and sys.version_info[:2]==(3,12),"tested Linux Python 3.12 / fork required")
    import importlib.metadata as md
    versions={k:md.version(k) for k in ("numpy","scipy")}
    check(versions=={"numpy":"2.2.6","scipy":"1.15.3"},"pinned numerical environment")
    pins=verify_kit()
    originals={x["name"]:x for x in pins["source_actions_artifacts"]}
    parts=pins["private_preservation"]["parts"]
    check(len(originals)==33 and len(parts)==8,"frozen source roster")
    check(sum(x["bytes"] for x in originals.values())==1603755584,"original byte total")
    out=args.out.resolve()
    check(not out.exists() and out!=ROOT and ROOT not in out.parents,"new output outside kit")
    source=(args.parts or args.actions).resolve(strict=True)
    check(source.is_dir() and out!=source and source not in out.parents,"output outside originals")
    out.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix="confirm160-portable-") as td:
        if args.parts:
            raw=Path(td); seen=set()
            for part in parts:
                path=source/part["filename"]
                identity(path,part["bytes"],part["sha256"])
                with zipfile.ZipFile(path) as z:
                    names=z.namelist()
                    check(len(names)==len(set(names))==part["original_member_count"],"part member count")
                    for name in names:
                        check(name in originals and name not in seen and PurePosixPath(name).name==name,"unexpected nested original")
                        item=originals[name]
                        with z.open(name) as f,(raw/name).open("xb") as g:shutil.copyfileobj(f,g,1024*1024)
                        identity(raw/name,item["bytes"],item["sha256"]);seen.add(name)
            check(seen==set(originals),"all original members")
            parts_verified=8
        else:
            raw=source;parts_verified=0
            for name,item in originals.items():identity(raw/name,item["bytes"],item["sha256"])
        # The exact archived Python reader has only hard-coded input/output
        # directory globals. Set them explicitly; its source bytes stay unchanged.
        multiprocessing.set_start_method("fork",force=True)
        sys.dont_write_bytecode=True
        frozen=importlib.import_module("verify_confirm160_actions")
        frozen.ROOT=raw
        frozen.OUT=out
        expected={x["filename"]:(x["bytes"],x["sha256"]) for x in frozen.artifacts}
        check(expected=={k:(v["bytes"],v["sha256"]) for k,v in originals.items()},"reader/receipt pins differ")
        frozen.main()
    result=json.loads((out/"Q4_confirm160_original_verification_20261202.json").read_bytes())
    check(result["status"]=="PASS_ORIGINAL_ACTIONS_BYTES_AND_ALL_RAW_ENDPOINTS"
          and result["crossings"]==25600 and result["original_raw_state_payloads_exact"]==153600
          and result["saved_states"]==6553600 and result["unique_updates"]==6400000
          and result["all_registered_input_arrays_match"] and result["new_biological_updates"]==0,"historical endpoint gate")
    ref=pins["readback"]
    check(result["arms"]==ref["arms"] and result["epsilon_descriptive"]==ref["epsilon_counts"],"stored result counts")
    for a,b in zip(result["primary"],ref["primary"]):
        check(a["name"]==b["name"] and a["classification"]==b["classification"] and abs(a["estimate"]-b["estimate"])<=1e-12
              and all(abs(x-y)<=1e-12 for x,y in zip(a["interval"],b["interval"])),"historical primary values")
    receipt={"status":"PASS_PORTABLE_CONFIRM160_ALL_ORIGINAL_ENDPOINTS","frozen_reader_sha256":FROZEN_SHA,
             "original_actions_zips":33,"original_actions_bytes":1603755584,"private_preservation_parts_verified":parts_verified,
             "raw_snapshots":153600,"crossings":25600,"saved_states":6553600,"unique_updates":6400000,
             "arms":result["arms"],"primary":result["primary"],"epsilon_counts":result["epsilon_descriptive"],
             "python":sys.version.split()[0],"packages":versions,"git_checkout_required":False,
             "new_biological_updates":0,"fresh_full_pedigree_origin_audit":False,
             "original_release_outer_zips_recovered":0,"anonymous_reviewer_access_verified":False,"submission_ready":False}
    with (out/"PORTABLE_RECEIPT.json").open("x") as f:json.dump(receipt,f,indent=2,sort_keys=True);f.write("\n")
    print(json.dumps(receipt,sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--parts",type=Path);g.add_argument("--actions",type=Path)
    p.add_argument("--out",type=Path,required=True);run(p.parse_args())
