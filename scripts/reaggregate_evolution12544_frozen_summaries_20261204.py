"""Reaggregate authenticated historical stored evolution traces, never run biology.

First invoke the existing exact-archive verifier (all 50 ZIPs and case identities).
Then run the original campaign summary programs in their isolated historical Git
worktrees. These summary entrypoints only read stored traces, resample history
clusters, and write new reports. Compare every field with the original full
summary artifact, retaining all negative and inconclusive results.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import platform
import shutil
import subprocess
import sys
import zipfile

import numpy as np

from scripts.verify_evolution12544_recovered_actions_20261204 import (
    ROOT, FROZEN, MANIFEST, RECEIPT, file_sha, require, unique_names,
)

CAMPAIGNS = {
    "confirmatory": {
        "head": "380de3240992db691e1434f8577256ced80d5ae8",
        "reader": "scripts/summarize_chapter2_1005_confirmatory_replication.py",
        "reader_blob": "5f96d33710d4a4803b3ea588442fa6ddce30cb61",
        "cases": 4096,
    },
    "assurance_generality": {
        "head": "20e8e2d6ad25545b9cb4941305343b5f010a58f4",
        "reader": "scripts/summarize_chapter2_assurance_generality.py",
        "reader_blob": "cdb57c781a5d3ebba92c3b7ea7585d854806c25e",
        "cases": 8448,
    },
}
TOL = 1e-12


def git_blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw,
                         usedforsecurity=False).hexdigest()


def compare(actual, expected, counters, path=""):
    """Exact structure, discrete values and strings; tiny floating tolerance."""
    if isinstance(expected, dict):
        require(isinstance(actual, dict) and actual.keys() == expected.keys(),
                "Object keys differ: " + path)
        for key in expected:
            compare(actual[key], expected[key], counters, path+"/"+key)
    elif isinstance(expected, list):
        require(isinstance(actual, list) and len(actual) == len(expected),
                "List length differs: " + path)
        for i, (a, b) in enumerate(zip(actual, expected)):
            compare(a, b, counters, path+"/"+str(i))
    elif type(expected) is float:
        require(type(actual) in (int, float) and math.isfinite(expected)
                and math.isfinite(actual) and abs(actual-expected) <= TOL,
                "Numeric result differs: " + path)
        counters["float_leaves"] += 1
        counters["max_abs_difference"] = max(counters["max_abs_difference"],
                                               abs(actual-expected))
    else:
        require(type(actual) is type(expected) and actual == expected,
                "Discrete result differs: " + path)
        counters["exact_leaves"] += 1


def run(outer, work, out):
    outer = Path(outer).resolve(strict=True)
    work, out = Path(work).resolve(), Path(out).resolve()
    require(not work.exists() and not out.exists() and out.is_dir() is False
            and out not in (outer, work) and work not in out.parents
            and work not in outer.parents, "Use new work and output paths")
    work.mkdir(parents=True, exist_ok=False)
    out.mkdir(parents=True, exist_ok=False)
    bundle_receipt = out / "bundle-readback.json"
    subprocess.run([
        sys.executable, "-m", "scripts.verify_evolution12544_recovered_actions_20261204",
        "--outer", str(outer), "--work", str(work/"authenticated"),
        "--out", str(bundle_receipt),
    ], cwd=ROOT, check=True)
    admitted = json.loads(bundle_receipt.read_text())
    require(admitted["status"] ==
            "PASS_RECOVERED_ACTIONS_BUNDLE_ALL_50_ORIGINAL_ZIPS_AND_12544_CASES",
            "Archive admission failed")
    manifest = json.loads(subprocess.check_output(
        ["git", "show", FROZEN+":"+MANIFEST], cwd=ROOT))
    result = {"status": "PASS_ORIGINAL_STORED_TRACES_AND_FROZEN_SUMMARY_REAGGREGATION",
              "original_case_audit_sha256": admitted["original_case_audit_sha256"],
              "source_zip_count": 50, "source_cases": 12544,
              "python": platform.python_version(), "numpy": np.__version__,
              "absolute_float_tolerance": TOL, "campaigns": {},
              "new_biological_updates": 0, "bootstrap_recomputed": True,
              "independent_implementation": False, "original_runtime_identical_claim": False,
              "private_copy_sha256_crc_verified": False, "submission_ready": False}
    for name, cfg in CAMPAIGNS.items():
        block = manifest["campaigns"][name]
        raw_dir = work/"authenticated"/"original-artifacts"/name
        extracted = work/(name+"-stored-traces")
        extracted.mkdir()
        expected = None
        for rec in block["artifacts"]:
            path = raw_dir/(rec["name"]+".zip")
            require(file_sha(path) == rec["digest"].removeprefix("sha256:"),
                    "Original shard changed after admission")
            with zipfile.ZipFile(path) as z:
                names = unique_names(z)
                if "-shard-" not in rec["name"]:
                    expected = z.read(Path(block["committed_result_file"]).name)
                    continue
                for member in sorted(names):
                    dst = extracted/PurePosixPath(member)
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    with z.open(member) as src, dst.open("xb") as f:
                        shutil.copyfileobj(src, f, 1024*1024)
        require(expected is not None, "Missing authenticated original summary")
        expected_path = out/(name+"-original-summary.json")
        expected_path.write_bytes(expected)
        tree = work/(name+"-frozen-source")
        subprocess.run(["git", "worktree", "add", "--detach", str(tree), cfg["head"]],
                       cwd=ROOT, check=True)
        try:
            reader = tree/cfg["reader"]
            require(git_blob(reader.read_bytes()) == cfg["reader_blob"],
                    "Historical summarizer identity mismatch")
            design = tree/block["design_file"]
            require(file_sha(design) == block["design_sha256"], "Design changed")
            produced = out/(name+"-reaggregated.json")
            module = cfg["reader"].removesuffix(".py").replace("/", ".")
            # Explicit historical summarizer only, never its imported producer CLI.
            subprocess.run([sys.executable, "-B", "-m", module, "--design", str(design),
                            "--input-root", str(extracted), "--out", str(produced)],
                           cwd=tree, check=True)
            recalculated = json.loads(produced.read_text())
            reference = json.loads(expected)
            require(recalculated["declared_cases"] == cfg["cases"], "Case count mismatch")
            counters = {"float_leaves": 0, "exact_leaves": 0, "max_abs_difference": 0.0}
            compare(recalculated, reference, counters, name)
            result["campaigns"][name] = {
                "source_head": cfg["head"], "reader_git_blob": cfg["reader_blob"],
                "cases": cfg["cases"], "original_full_summary_sha256": file_sha(expected_path),
                "reaggregated_sha256": file_sha(produced), "comparison": counters,
                "adjudication_status": recalculated["adjudication"]["status"],
            }
            if name == "confirmatory":
                seq = recalculated["sequence"]
                result["campaigns"][name]["primary_threshold_counts"] = [
                    {"setting": r["setting"], "assurance_first": r["counts"].get("assurance_first", 0),
                     "total": r["total_histories"], "bootstrap95": r["assurance_first_bootstrap95"]}
                    for r in seq if r["mutation_rate"] == .01 and r["threshold"] == .05]
                require(len(seq) == 12, "Original sequence sensitivity count")
            else:
                require(len(recalculated["settings"]) == 4 and
                        recalculated["structural_control"]["matched_pairs_checked"] == 128,
                        "Original generality scope")
                result["campaigns"][name]["figure2_and_interaction"] = [
                    {k: r[k] for k in ("setting", "fixed_far_change_from_founders",
                                       "fixed_far_minus_near", "attenuation_evolving_minus_fixed",
                                       "passes_frozen_rule")} for r in recalculated["settings"]]
        finally:
            # Remove only the disposable worktree that this invocation created.
            subprocess.run(["git", "worktree", "remove", "--force", str(tree)],
                           cwd=ROOT, check=True)
    (out/"REAGGREGATION_RECEIPT.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    print(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outer", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run(args.outer, args.work, args.out)
