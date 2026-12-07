"""Package the exact previously executed author-side reader and wrapper."""
import argparse,hashlib,json,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def check(ok,msg):
    if not ok:raise ValueError(msg)
def build(out):
    frozen=(ROOT/"scripts/archived_readers/verify_confirm160_actions_20261202.py").read_bytes()
    check(len(frozen)==19167 and sha(frozen)=="278a2ce6ea6c1e0c248d09a602783ca729f08c20b1228c6715324f5122467442","exact archived reader mismatch")
    pin=(ROOT/"docs/deposit/chapter2_confirm160_original_actions_preservation_20261202.json").read_bytes()
    check(hashlib.sha1(f"blob {len(pin)}\0".encode()+pin).hexdigest()=="51eb815f054774c8ad28bdc982f5c0f141df1c5d","preservation blob")
    members={"verify_confirm160_actions.py":frozen,"verify.py":(ROOT/"scripts/run_amnat_confirm160_portable_20261207.py").read_bytes(),
             "preservation.json":pin,"requirements.txt":b"numpy==2.2.6\nscipy==1.15.3\n",
             "README.md":b"""# Figure 5 original Actions endpoint readback (author side)
Extract to a new folder. In a separate Linux Python 3.12 virtual environment:
python -m pip install -r requirements.txt
python -B verify.py --parts /absolute/path/to/eight-preservation-parts --out /absolute/path/new-result
Alternatively use --actions pointing to the 33 exact original Actions ZIPs.
Inputs are the original saved bytes. Requires about 2 GB temporary disk space
when using preservation parts. No repository, network retrieval or biological
simulation is needed after dependency installation. This reproduces original
endpoint computations, not the old release wrapper packaging or full
historical pedigree audit. Exact December 2 reader, unchanged source bytes;
only input/output directory globals are configured by the new wrapper.
Author-side identifying provenance remains. No anonymous deposit or approval.
"""}
    members["MANIFEST.json"]=(json.dumps([{"path":p,"bytes":len(b),"sha256":sha(b)} for p,b in sorted(members.items())],indent=2,sort_keys=True)+"\n").encode()
    with zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p,b in sorted(members.items()):
            zi=zipfile.ZipInfo(p,(1980,1,1,0,0,0));zi.external_attr=0o100644<<16
            z.writestr(zi,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(out) as z:
        check(z.testzip() is None and z.namelist()==sorted(members) and all(z.read(p)==b for p,b in members.items()),"ZIP readback")
    print(json.dumps({"status":"CONFIRM160_PORTABLE_AUTHOR_KIT_BUILT","members":len(members),"zip_bytes":out.stat().st_size,"zip_sha256":sha(out.read_bytes()),"historical_reader_sha256":sha(frozen)},sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);build(p.parse_args().out)
