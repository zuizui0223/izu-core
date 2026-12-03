"""Read-only independent reaggregation of the two November AmNat endpoint tables.

These are saved endpoint/onset records, not full genotype trajectories. The
checker never imports a biological runner, generates new histories, fetches
data, overwrites source files, or claims submission readiness.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import gzip
from hashlib import sha1
from io import BytesIO, TextIOWrapper
from itertools import product
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PILOT = "data/results/chapter2_direct_return_order_pilot_20261112.csv.gz"
BRIDGE = "data/results/chapter2_common_cohort_bridge_20261112.csv.gz"
PINS = {
    PILOT: (418, "e15d963c5bbf5fc66285ebd16b7eb0a0be9db7fa"),
    BRIDGE: (12432, "d1d38ae672dd0c36ba8f7bb8f85b0d9fcff65f3e"),
}
CLASSES = ("assurance_first", "investment_first", "near_simultaneous",
           "assurance_only", "investment_only", "neither")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_rows(root, relative):
    path = root / relative
    require(path.is_file() and not path.is_symlink(),
            "Missing/unsafe original endpoint table: " + relative)
    raw = path.read_bytes()
    size, blob = PINS[relative]
    require(len(raw) == size and
            sha1(f"blob {len(raw)}\0".encode("ascii") + raw,
                 usedforsecurity=False).hexdigest() == blob,
            "Original endpoint table identity mismatch: " + relative)
    with gzip.GzipFile(fileobj=BytesIO(raw)) as stream:
        with TextIOWrapper(stream, encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            require(reader.fieldnames is not None and
                    len(reader.fieldnames) == len(set(reader.fieldnames)),
                    "Missing or repeated CSV header")
            rows = list(reader)
            require(all(None not in r and all(v is not None for v in r.values())
                        for r in rows), "Ragged CSV row")
            return rows


def order_label(a, i):
    if a is None:
        return "neither" if i is None else "investment_only"
    if i is None:
        return "assurance_only"
    if abs(a - i) <= 5:
        return "near_simultaneous"
    return "assurance_first" if a < i else "investment_first"


def onset(value):
    if value == "":
        return None
    t = int(value)
    require(0 <= t <= 181, "Onset outside 201-census/20-census-window bounds")
    return t


def pilot_report(rows):
    expected = set(product(range(32), ("native", "pooled")))
    by_key = {}
    counts = {p: Counter() for p in ("native", "pooled")}
    for row in rows:
        key = int(row["block"]), row["arm"]
        require(key in expected and key not in by_key, "Pilot allocation mismatch")
        category = order_label(onset(row["a_onset"]), onset(row["i_onset"]))
        require(category == row["order"] and int(row["terminal_size"]) > 0,
                "Pilot classification or occupancy mismatch")
        by_key[key] = category
        counts[key[1]][category] += 1
    require(set(by_key) == expected, "Incomplete 32 paired blocks")
    observed = {p: [counts[p][c] for c in CLASSES] for p in counts}
    require(observed == {"native": [17, 0, 0, 15, 0, 0],
                         "pooled": [1, 0, 1, 10, 5, 15]}, "Pilot count mismatch")
    native_only = pooled_only = 0
    for k in range(32):
        a = by_key[k, "native"] == "assurance_first"
        b = by_key[k, "pooled"] == "assurance_first"
        native_only += int(a and not b)
        pooled_only += int(b and not a)
    require((native_only, pooled_only) == (17, 1), "Discordant pairs mismatch")
    n = native_only + pooled_only
    p = min(1.0, 2 * sum(math.comb(n, k)
                         for k in range(min(native_only, pooled_only) + 1)) / 2**n)
    require(math.isclose(p, 0.00014495849609375, rel_tol=0, abs_tol=1e-15),
            "Paired exact p-value mismatch")
    return {"pairs": 32, "paths": len(rows), "category_order": CLASSES,
            "counts": observed, "native_only": native_only,
            "pooled_only": pooled_only, "paired_exact_two_sided_p": p,
            "all_occupied": True}


def mean(values):
    values = list(values)
    require(bool(values) and all(math.isfinite(v) for v in values),
            "Non-finite or empty occupied summary")
    return math.fsum(values) / len(values)


def rounded_match(actual, expected):
    return math.isclose(actual, expected, abs_tol=0.00005000001, rel_tol=0)


def bridge_report(rows):
    expected = set(product(range(32), ("fixed", "evolving"), (.4, 1.6), (4.5, 8.0)))
    data = {}
    for row in rows:
        key = (int(row["block"]), row["policy"], float(row["activity"]),
               float(row["budget"]))
        require(key in expected and key not in data, "Bridge allocation mismatch")
        require(0 < int(row["n80"]) <= 48 and 0 <= int(row["n120"]) <= 48,
                "Source occupancy or destination census mismatch")
        require(math.isfinite(float(row["i80"])) and
                math.isfinite(float(row["founder_i"])), "Missing occupied I")
        data[key] = row
    require(set(data) == expected, "Incomplete 256 bridge histories")
    for k in range(32):
        founders = {float(data[key]["founder_i"]) for key in data if key[0] == k}
        require(len(founders) == 1, "Within-block founder I differs")
    reference = {
        4.5: (.0189, .0981, .0793, .1012, -.0219),
        8.0: (.0306, .0981, .0676, .1043, -.0367),
    }
    out = []
    for budget in (4.5, 8.0):
        def di(k, policy, activity):
            r = data[k, policy, activity, budget]
            return float(r["i80"]) - float(r["founder_i"])
        lo = mean(di(k, "fixed", .4) for k in range(32))
        hi = mean(di(k, "fixed", 1.6) for k in range(32))
        gap = {p: [di(k, p, 1.6) - di(k, p, .4) for k in range(32)]
               for p in ("fixed", "evolving")}
        fixed, evolving = mean(gap["fixed"]), mean(gap["evolving"])
        compression = mean(a-b for a, b in zip(gap["fixed"], gap["evolving"]))
        require(all(rounded_match(x, y) for x, y in
                    zip((lo, hi, fixed, evolving, compression), reference[budget])),
                "Bridge report rounding mismatch")
        out.append({"budget": budget, "complete_blocks": 32,
                    "fixed_low_change": lo, "fixed_high_change": hi,
                    "fixed_gap": fixed, "evolving_gap": evolving,
                    "compression": compression})
    transfer_reference = {
        (4.5, .4, "evolving"): (32, -.0104, .0054),
        (4.5, .4, "fixed"): (31, -.0146, .0097),
        (4.5, 1.6, "evolving"): (32, -.0120, .0191),
        (4.5, 1.6, "fixed"): (31, -.0069, .0102),
        (8., .4, "evolving"): (32, -.0150, .0059),
        (8., .4, "fixed"): (31, -.0065, .0134),
        (8., 1.6, "evolving"): (32, -.0120, .0191),
        (8., 1.6, "fixed"): (31, -.0069, .0102),
    }
    transfers = []
    for (budget, activity, policy), (n, i, m) in transfer_reference.items():
        group = [data[k, policy, activity, budget] for k in range(32)]
        survivors = [r for r in group if int(r["n120"]) > 0]
        for r in group:
            if int(r["n120"]) == 0:
                require(all(not math.isfinite(float(r[t] or "nan"))
                            for t in ("transfer_di", "transfer_matching_gain")),
                        "Extinction must not have a numerical trait response")
        d_i = mean(float(r["transfer_di"]) for r in survivors)
        d_m = mean(float(r["transfer_matching_gain"]) for r in survivors)
        require(len(survivors) == n and rounded_match(d_i, i) and
                rounded_match(d_m, m), "Transfer summary mismatch")
        transfers.append({"budget": budget, "activity": activity,
                          "policy": policy, "allocated": 32,
                          "survivors": n, "mean_I_change_survivors": d_i,
                          "mean_matching_gain_survivors": d_m})
    return {"source_paths": len(rows), "source_blocks": 32, "all_source_occupied": True,
            "gap_comparisons": out, "transfer_groups": transfers,
            "shared_source_blocks_with_pilot": True}


def check(root=ROOT):
    return {"status": "SAVED_NOVEMBER_ENDPOINT_REAGGREGATION_PASS",
            "pilot": pilot_report(read_rows(root, PILOT)),
            "bridge": bridge_report(read_rows(root, BRIDGE)),
            "scope": "Two pinned original endpoint CSVs, not annual genome readback.",
            "new_biological_updates": 0, "external_deposit": False,
            "anonymous_reviewer_access_verified": False, "submission_ready": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=ROOT)
    args = parser.parse_args()
    print(json.dumps(check(args.repo_root), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
