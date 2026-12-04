"""Build a deterministic, partial author-side reproduction kit from exact tracked bytes."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PINS = "docs/deposit/chapter2_amnat_compact_readonly_kit_20261204.json"
RUNNER = "scripts/run_chapter2_amnat_compact_readonly_kit_20261204.py"
README = """# Compact read-only AmNat kit — author review only

This is a partial package of already tracked results and analysis code. It is
not the full archive, an anonymous reviewer deposit, or authorization to run
new biological simulations. Original full cohort archives and other source
dependencies are outside this kit.

In an isolated Python 3.10–3.12 environment install NumPy and pandas (the
suggested compatible pins in requirements.txt are for these read-only checks,
not a claim about every historical simulation runtime). Extract this ZIP to a
new directory and run:

    python -B verify_readonly.py --out ../new-readback

The output directory must be new and outside the extracted kit. The checker
verifies every manifest member and the 21 original source blobs. It reads the
two November endpoint CSVs, six prior verified event-receipt JSONs and the
stored B8 prediction matrix, and compares the recorded results. It needs no
Git history, biological producer or network. The receipt reports the actual
runtime versions. Preserve original files and this package; do not overwrite
them with regenerated trajectories or results.

This author-side package may contain identifying provenance in source
documents. Do not distribute it to anonymous reviewers without a separate
review, complete dependency inventory and access/rights verification.
"""


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def source(root, relative):
    p = PurePosixPath(relative)
    require(p.as_posix() == relative and not p.is_absolute()
            and ".." not in p.parts and "\\" not in relative and relative != ".",
            "Unsafe source path")
    path = root
    for component in p.parts:
        path = path / component
        require(not path.is_symlink(), "Unsafe source symlink: " + relative)
    require(path.is_file(), "Missing original source: " + relative)
    return path.read_bytes()


def build(out, root=ROOT):
    root = Path(root).resolve(strict=True)
    out = Path(out)
    require(not out.exists() and not out.is_symlink(), "Refuse existing output")
    pin_bytes = source(root, PINS)
    pins = json.loads(pin_bytes)
    require(pins["schema"] == "amnat_compact_readonly_source_kit_v1"
            and pins["expected_files"] == len(pins["files"]) == 21,
            "Unexpected source pin inventory")
    members = {}
    for row in pins["files"]:
        name = row["path"]
        require(name not in members, "Duplicate source pin")
        raw = source(root, name)
        digest = hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw,
                              usedforsecurity=False).hexdigest()
        require(len(raw) == row["bytes"] and digest == row["git_blob_sha1"],
                "Source identity mismatch: " + name)
        members[name] = raw
    require(sum(map(len, members.values())) == pins["expected_bytes"],
            "Source byte count mismatch")
    extra = {"SOURCE_PINS.json": pin_bytes,
             "verify_readonly.py": source(root, RUNNER),
             "README.md": README.encode("utf-8"),
             "requirements.txt": b"numpy==2.2.6\npandas==2.2.3\n"}
    require(not (members.keys() & extra.keys()), "Reserved kit path collision")
    members.update(extra)
    table = {"schema": "amnat_compact_readonly_kit_file_sha256_v1",
             "expected_files": len(members),
             "files": [{"path": n, "bytes": len(b),
                        "sha256": hashlib.sha256(b).hexdigest()}
                       for n, b in sorted(members.items())]}
    members["FILE_SHA256.json"] = (json.dumps(table, indent=2) + "\n").encode()
    # Exclusive creation, fixed timestamps and unchanged payload bytes.
    with zipfile.ZipFile(out, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, raw in sorted(members.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            z.writestr(info, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(out) as z:
        require(z.testzip() is None and z.namelist() == sorted(members),
                "Output ZIP inventory/CRC mismatch")
        require(all(z.read(n) == b for n, b in members.items()), "Output payload mismatch")
    return {"status": "PARTIAL_AUTHOR_SIDE_KIT_BUILT",
            "source_files": pins["expected_files"], "source_bytes": pins["expected_bytes"],
            "zip_members": len(members), "zip_bytes": out.stat().st_size,
            "zip_sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
            "all_members_crc_and_exact_byte_match": True, "new_biological_updates": 0,
            "submission_ready": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    print(json.dumps(build(args.out), indent=2))


if __name__ == "__main__":
    main()
