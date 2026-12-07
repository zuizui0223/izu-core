"""Package frozen stored-trace readers and their code/data imports, not private raw ZIPs."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT=Path(__file__).resolve().parents[1]
CAMPAIGNS={
    "confirmatory":("380de3240992db691e1434f8577256ced80d5ae8",
        "summarize_chapter2_1005_confirmatory_replication",
        "5f96d33710d4a4803b3ea588442fa6ddce30cb61",
        "1951af2f2d5a8be883eae514aa84dce7d6a40407201c9a8cce501d4502773900",4096),
    "assurance_generality":("20e8e2d6ad25545b9cb4941305343b5f010a58f4",
        "summarize_chapter2_assurance_generality",
        "cdb57c781a5d3ebba92c3b7ea7585d854806c25e",
        "d8812507a78264351f72326311f88625a9e01b4ea91c1ec922f8061daf777055",8448)}
MANIFEST_REF="90c43f0f7b9c441bd4251d1139547e43e6d118d6"
MANIFEST_PATH="data/design/chapter2_public_archive_manifest_20261006.json"
REQUIREMENTS="numpy==2.4.6\nscipy==1.17.1\npsutil==7.2.2\nthreadpoolctl==3.8.0\n"
README="""# Portable stored evolution trace readback — author side

The two original summarizers and conservative frozen model-source inventory
are included as unchanged historical Git blobs. The original raw Actions
wrapper is an external input, not in this ZIP. Installation of the pinned
packages may need network access; the readback itself invokes no network or
Git commands and never invokes biological producers.

Use Linux, Python 3.11, a new working directory and adequate disk space
for the original archive and extracted original stored traces (allow at
least 4 GB free). Extract this kit, create a fresh virtual environment,
install requirements.txt, and run:

    python -B verify.py --outer /absolute/path/chapter2-public-archive-original-actions.zip --work /absolute/path/new-work --out /absolute/path/new-reports

The original wrapper must have exactly 518373628 bytes and SHA-256
a1cb9c780cec8ea61e60b76a42a36a22ba304fa85fdb5fc4249856c7cf7f0ec6.
It contains the 50 original artifact ZIPs (48 shards and two summaries).
The runner authenticates the entire wrapper, manifest, original ZIP hashes
and members, and executes only the two historical summary modules.
The original summary modules check case receipts and task coverage; exact
full JSON output hashes are required, not a tolerance-only comparison.

This is stored-trace reaggregation, including the original cluster bootstrap,
not a new biological simulation or another independent implementation of the
original model or full independent pedigree/case audit. The earlier full
case admission is separate. This kit is author-side and is not an anonymous
reviewer archive, a licence grant, or submission authorization.
"""


def require(ok,msg):
    if not ok: raise ValueError(msg)


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT)


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def build(out):
    require(not out.exists(),"choose new output")
    manifest=git("show",MANIFEST_REF+":"+MANIFEST_PATH)
    require(blob(manifest)=="835b76e24bf5b3ca729a8c42cbea0bc7a7a39cd4","manifest identity")
    m=json.loads(manifest)
    members={"original-manifest.json":manifest,"README.md":README.encode(),
        "requirements.txt":REQUIREMENTS.encode(),
        "verify.py":(ROOT/"scripts/run_amnat_portable_evolution_20261207.py").read_bytes()}
    source_records=[]
    configs={}
    for name,(ref,reader,reader_sha,expected,cases) in CAMPAIGNS.items():
        block=m["campaigns"][name]
        require(block["declared_cases"]==cases,"case allocation")
        tree={}
        for line in git("ls-tree","-r",ref,"scripts","data/design").decode().splitlines():
            info,path=line.split("\t",1)
            mode,kind,oid=info.split()
            if kind=="blob":tree[path]=(mode,oid)
        paths={f"scripts/{reader}.py","scripts/__init__.py",
               "scripts/model3_temporal_order.py","scripts/run_model3_persistent_isolation.py",
               "scripts/run_model3_assurance_intervention.py",
               "scripts/run_chapter2_1005_confirmatory_replication.py" if name=="confirmatory" else
               "scripts/run_chapter2_assurance_generality.py",
               block["design_file"],"data/design/model3_ch2_bridge_20260927.json"}
        paths|={p for p in tree if p.startswith("scripts/model3_island/") and p.endswith(".py")}
        for p in sorted(paths):
            mode,oid=tree[p]
            require(mode=="100644","nonregular source "+p)
            raw=git("show",ref+":"+p)
            require(blob(raw)==oid,"source bytes "+p)
            if p==f"scripts/{reader}.py":require(oid==reader_sha,"reader identity")
            if p==block["design_file"]:require(sha(raw)==block["design_sha256"],"design identity")
            dst=f"source/{name}/{p}"
            members[dst]=raw
            source_records.append({"path":dst,"commit":ref,"git_blob":oid,"sha256":sha(raw)})
        configs[name]={"module":"scripts."+reader,"cases":cases,"expected_sha256":expected}
    members["SOURCE_PINS.json"]=(json.dumps({"sources":source_records,"campaigns":configs},
        indent=2,sort_keys=True)+"\n").encode()
    inv={"schema":"amnat_portable_evolution_v1","members":[{"path":p,"bytes":len(v),"sha256":sha(v)}
             for p,v in sorted(members.items())]}
    members["MANIFEST.json"]=(json.dumps(inv,indent=2,sort_keys=True)+"\n").encode()
    with zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,raw in sorted(members.items()):
            i=zipfile.ZipInfo(name,(1980,1,1,0,0,0));i.external_attr=0o100644<<16
            z.writestr(i,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(out) as z:
        require(z.testzip() is None and z.namelist()==sorted(members) and
                all(z.read(n)==b for n,b in members.items()),"kit readback")
    print(json.dumps({"status":"PORTABLE_EVOLUTION_KIT_BUILT","members":len(members),
        "frozen_source_files":len(source_records),"bytes":out.stat().st_size,
        "sha256":sha(out.read_bytes()),"original_data_included":False},sort_keys=True))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    build(p.parse_args().out)
