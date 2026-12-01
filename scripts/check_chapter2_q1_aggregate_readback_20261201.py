"""Recheck the exact surviving Q1 aggregate archive, not original trajectories."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import zipfile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / "data/design/chapter2_q1_fresh_founder_generality_20261016.json"
EXPECTED_SHA256 = "c5221caf1295f388a113fe18c059d44dccf139e3ce8782f7a54b96ff38294f0f"
EXPECTED_DESIGN = "270802afdf5c0114bc01e4e2879e095cef102c4c4b99c93bf3828bca62498325"
MEMBER = "Q1_FRESH_FOUNDER_REGISTERED_READOUT.json"
TOL = 1e-12


def check(archive: Path) -> dict:
    if archive.stat().st_size != 6237 or hashlib.sha256(archive.read_bytes()).hexdigest() != EXPECTED_SHA256:
        raise ValueError("Not the authenticated original aggregate ZIP")
    design_bytes = DESIGN.read_bytes()
    if hashlib.sha256(design_bytes).hexdigest() != EXPECTED_DESIGN:
        raise ValueError("Frozen design identity mismatch")
    design = json.loads(design_bytes)
    with zipfile.ZipFile(archive) as z:
        if sorted(z.namelist()) != sorted([MEMBER, "Q1_FRESH_FOUNDER_REGISTERED_READOUT.console.txt"]):
            raise ValueError("Unexpected aggregate ZIP members")
        if z.testzip() is not None:
            raise ValueError("ZIP CRC failure")
        saved = json.loads(z.read(MEMBER))
    if saved["frozen_design_sha256"] != EXPECTED_DESIGN:
        raise ValueError("Readout/design identity mismatch")
    if [r["setting"] for r in saved["settings"]] != design["settings"]:
        raise ValueError("Setting order mismatch")
    fs = design["founder_genomes"]
    vs = design["visitor_histories"]
    founders = list(range(fs["first_seed"], fs["last_seed"] + 1))
    visitors = list(range(vs["first_seed"], vs["last_seed"] + 1))
    rng = np.random.default_rng(design["bootstrap"]["seed"])
    draws = design["bootstrap"]["draws"]
    fi = rng.integers(0, len(founders), (draws, len(founders)))
    vi = rng.integers(0, len(visitors), (draws, len(visitors)))
    rows = []
    for row in saved["settings"]:
        a = np.asarray(row["D_founder_by_visitor"], dtype=float)
        if a.shape != (8, 8) or not np.isfinite(a).all():
            raise ValueError("Incomplete or nonfinite D matrix")
        mean = float(a.mean())
        fm, vm = a.mean(axis=1), a.mean(axis=0)
        ci = np.quantile(a[fi[:, :, None], vi[:, None, :]].mean(axis=(1, 2)), [0.025, 0.975])
        diffs = [
            abs(mean - row["D_mean"]),
            *abs(ci - np.asarray(row["D_two_way_crossed_bootstrap95"])),
            *abs(fm - np.asarray([row["founder_means"][str(s)] for s in founders])),
            *abs(vm - np.asarray([row["visitor_means"][str(s)] for s in visitors])),
            abs(row["evolving_far_minus_near"] - row["fixed_far_minus_near"] - mean),
            abs(row["evolution_effect_far"] - row["evolution_effect_near"] - mean),
        ]
        positive = int((fm > 0).sum())
        passed = bool(mean > 0 and ci[0] > 0 and positive >= 6)
        if max(diffs) > TOL or positive != row["positive_founders"] or passed != row["passes_registered_setting_rule"]:
            raise ValueError(f"Aggregate result mismatch: {row['setting']}")
        rows.append({"setting": row["setting"], "D_mean": mean,
                     "interval95": ci.tolist(), "positive_founders": positive,
                     "setting_pass": passed, "maximum_abs_difference": float(max(diffs))})
    if sum(r["setting_pass"] for r in rows) != 3 or saved["adjudication"] != "fresh_founder_4setting_inconclusive":
        raise ValueError("Unexpected registered decision")
    return {
        "status": "AGGREGATE_ARITHMETIC_REPRODUCED_ONLY",
        "numpy_version": np.__version__,
        "rows": rows,
        "stored_verdict": saved["adjudication"],
        "recorded_original_cases_not_reverified": saved["verified_original_cases"],
        "raw_trajectories_reverified": 0,
        "absolute_founder_relative_R1_recomputed": False,
        "submission_ready": False,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path, required=True)
    print(json.dumps(check(p.parse_args().archive), indent=2, allow_nan=False))
