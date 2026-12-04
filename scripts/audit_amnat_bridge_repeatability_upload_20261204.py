"""Read original compact bridge endpoints; rederive the historical repeatability point estimates.

No biological model import or new simulation. The previous 17-ZIP verifier
must pass before accessing the 128 x 3 x 8 paired individual endpoint tensor.
This is not a re-estimation of the historical bootstrap/permutation inference.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np

from scripts import verify_chapter2_figure3_original_bridge_intake_20261015 as original

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = "data/results/chapter2_history_demography_repeatability_audit_20261003.json"
SOURCE_PINS = {
    "scripts/verify_chapter2_figure3_original_bridge_intake_20261015.py": "288dad53a626001149b7ccd77e9d83379e0d36a0",
    "docs/deposit/chapter2_figure3_original_bridge_17artifact_intake_20261015.json": "d1da110d20077003a4772e507fae97bd0fc6955a",
    "data/results/model3_ch2_bridge_summary_20260927/summary.json": "a0fdb9ccba5c2f9c3e564c3e4a1b205ab8693322",
    REFERENCE: "a26b66a440969d9b8946c32701bfb94fc161fa0f",
}
ARM_MAP = {
    "natural": "natural",
    "richness_matched": "richness_matched",
    "visitor_pooled": "visitor_pool",
    "large_capacity": "large_plants",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def git_blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw,
                         usedforsecurity=False).hexdigest()


def verify_pins():
    for path, expected in SOURCE_PINS.items():
        require(git_blob((ROOT / path).read_bytes()) == expected,
                "Source identity mismatch: " + path)


def point_estimates(tensor):
    """Balanced random history, fixed start, random history-by-start ANOVA."""
    y = np.asarray(tensor, dtype=float)
    require(y.ndim == 3 and np.isfinite(y).all(), "Expected finite H x S x R tensor")
    h, s, r = y.shape
    require(h >= 2 and s >= 2 and r >= 2 and r % 2 == 0,
            "At least two histories, starts and an even repeat count required")
    grand = float(y.mean())
    hist_mean = y.mean(axis=(1, 2))
    start_mean = y.mean(axis=(0, 2))
    cell_mean = y.mean(axis=2)
    ms_h = s * r * float(((hist_mean-grand)**2).sum()) / (h-1)
    interaction = cell_mean - hist_mean[:, None] - start_mean[None, :] + grand
    ms_hs = r * float((interaction**2).sum()) / ((h-1)*(s-1))
    ms_e = float(((y-cell_mean[:, :, None])**2).sum()) / (h*s*(r-1))
    v_hs = (ms_hs-ms_e)/r
    v_h = (ms_h-ms_hs)/(s*r)
    h_nonneg, hs_nonneg = max(0., v_h), max(0., v_hs)
    structured = h_nonneg+hs_nonneg
    single_denom = structured+ms_e
    repeat_denom = structured+ms_e/r
    require(single_denom > 0 and repeat_denom > 0, "Undefined variance ratio")
    first = y[:, :, :r//2].mean(axis=(1, 2))
    last = y[:, :, r//2:].mean(axis=(1, 2))
    require(first.std() > 0 and last.std() > 0, "Undefined split-half correlation")
    return {
        "mean_effect": grand,
        "variance_components_method_of_moments": {
            "history": v_h, "history_by_start": v_hs, "demographic_residual": ms_e,
            "history_nonnegative": h_nonneg, "history_by_start_nonnegative": hs_nonneg},
        "single_trajectory_structured_icc": structured/single_denom,
        "eight_repeat_mean_reliability": structured/repeat_denom,
        "history_main_share_single_trajectory": h_nonneg/single_denom,
        "history_by_start_share_single_trajectory": hs_nonneg/single_denom,
        "demographic_share_single_trajectory": ms_e/single_denom,
        "split_half_history_mean_correlation": float(np.corrcoef(first, last)[0, 1]),
    }


def compare(actual, expected, path=""):
    if isinstance(actual, dict):
        for k, value in actual.items():
            require(k in expected, "Missing reference value: "+path+"/"+k)
            compare(value, expected[k], path+"/"+k)
    else:
        require(np.isclose(actual, expected, rtol=0, atol=1e-12),
                "Historical estimate mismatch: "+path)


def read_tensors(originals):
    # Original verifier authenticates the exact 17 archive hashes, case receipts,
    # CRC, source snapshot parity, history IDs and all eight historical means.
    admitted = original.verify(originals)
    require(admitted["source_original_cases_verified"] == 24576
            and admitted["source_artifact_count"] == 17
            and admitted["original_environment_history_clusters"] == 128,
            "Original admission scope")
    histories = {}
    for shard in range(16):
        with zipfile.ZipFile(io.BytesIO(
                originals[f"model3_ch2_bridge_original_shard{shard}.zip"])) as z:
            block = json.loads(z.read(f"shard-{shard:02d}.json"))
        for col, seed in enumerate(block["history_seeds"]):
            require(seed not in histories, "Duplicate history ID")
            histories[seed] = {}
            for key, condition in ARM_MAP.items():
                far, near = original.CONDITIONS[condition]
                a = np.asarray(block["values"][far+"|individual"], dtype=float)
                b = np.asarray(block["values"][near+"|individual"], dtype=float)
                require(a.shape == b.shape == (3, 8, 8)
                        and np.isfinite(a).all() and np.isfinite(b).all(),
                        "Unexpected source matrix shape")
                histories[seed][key] = a[:, col, :] - b[:, col, :]
    require(sorted(histories) == list(range(74001, 74129)), "Exact history inventory")
    tensors = {key: np.stack([histories[seed][key] for seed in sorted(histories)])
               for key in ARM_MAP}
    require(all(x.shape == (128, 3, 8) for x in tensors.values()), "Tensor allocation")
    return admitted, tensors


def run(bundle):
    verify_pins()
    reference = json.loads((ROOT / REFERENCE).read_text(encoding="utf-8"))
    require(reference["provenance"]["bridge_workflow_run"] == 36311030639
            and reference["provenance"]["cases_verified"] == 24576
            and reference["provenance"]["demographic_repeats"] == 8,
            "Historical reference scope")
    originals = original.source_bytes(bundle=bundle)
    admitted, tensors = read_tensors(originals)
    reports = {key: point_estimates(y) for key, y in tensors.items()}
    for key, report in reports.items():
        compare(report, reference["reports"][key], key)
    base = reports["natural"]["split_half_history_mean_correlation"]
    differences = {}
    for key in ARM_MAP:
        if key == "natural":
            continue
        observed = reports[key]["split_half_history_mean_correlation"] - base
        compare(observed, reference["paired_split_half_differences_vs_natural"][key]["observed_difference"],
                key+"/split_half_difference")
        differences[key] = observed
    return {"status": "PASS_ORIGINAL_BRIDGE_17_ZIPS_AND_REPEATABILITY_POINT_ESTIMATES",
            "uploaded_bundle_sha256": hashlib.sha256(bundle.read_bytes()).hexdigest(),
            "uploaded_bundle_bytes": bundle.stat().st_size,
            "original_admission": admitted, "tensor_shape": [128, 3, 8],
            "reports": reports, "split_half_differences_vs_natural": differences,
            "source_blob_pins": SOURCE_PINS, "absolute_tolerance": 1e-12,
            "bootstrap_or_permutation_recomputed": False,
            "full_annual_genomes_available": False,
            "new_biological_updates": 0, "submission_ready": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bundle", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    require(not args.out.exists() and not args.out.is_symlink(), "Refuse existing output")
    result = run(args.bundle)
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(json.dumps({k: v for k, v in result.items() if k != "original_admission"}, indent=2))


if __name__ == "__main__":
    main()
