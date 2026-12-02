"""Read existing Actions-extracted payloads; never advance or replay biology.

The worker ZIP packaging differs from the historical draft Release packaging.
Pin every donor seal, hash list, RUN contract and state NPZ against existing
original records. The official Actions download authenticates the extraction;
this reader does not claim the downloaded compressed outer bytes were rehashed.
"""
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
TEMP = Path(os.environ["RUNNER_TEMP"])
FROZEN = TEMP / "r5-frozen-source"
sys.path.insert(0, str(FROZEN))
from scripts.audit_readaptation_raw_20261019 import (
    _audit_cohort_files, _audit_files, admit_manifest, raw_state_digest,
    require,
)
from scripts.audit_q3_confirm160_raw_20261019 import (
    FIELDS, expected_plan, founder_arrays, load_json, snapshot, verify_sources,
)
from scripts.readaptation_sources_20261019 import donor_specs
from scripts.readaptation_contract_20261019 import load_contract

def sha(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()

def unique_file(root, name):
    matches = list(root.rglob(name))
    require(len(matches) == 1 and matches[0].is_file() and not matches[0].is_symlink(),
            "missing or ambiguous original member: " + name)
    return matches[0]

def original_donors(contract, pins):
    source_provenance = None
    specs = donor_specs(contract)
    for shard in sorted({s["shard"] for s in specs}):
        folder = TEMP / "r5-donor-actions" / str(shard)
        seal_name = f"seal-{shard}.json"
        hash_name = f"hashes-{shard}.txt"
        seal_path = unique_file(folder, seal_name)
        hash_path = unique_file(folder, hash_name)
        require(sha(seal_path) == pins[seal_name], "original seal hash")
        require(sha(hash_path) == pins[hash_name], "original hash list")
        listed = {name: digest for digest, name in
                  (line.split() for line in hash_path.read_text().splitlines())}
        require(listed == {seal_name: pins[seal_name],
                           f"raw-shard-{shard}.zip": pins[f"raw-shard-{shard}.zip"]},
                "original release identity mismatch")
        seal = load_json(seal_path.read_bytes())
        source = seal["contract"]
        require(source["plan"] == expected_plan(False)
                and source["shard"] == shard and source["shards"] == 32
                and source["technical"] is False, "donor source allocation")
        run = unique_file(folder, "RUN.json")
        require(load_json(run.read_bytes()) == source, "RUN contract mismatch")
        if source_provenance is None:
            verify_sources(source["provenance"], FROZEN, contract["source_commit"])
            source_provenance = source["provenance"]
        require(source["provenance"] == source_provenance, "mixed source provenance")
        for selected in (s for s in specs if s["shard"] == shard):
            spec = {k: v for k, v in selected.items() if k not in ("key", "shard")}
            initial = founder_arrays(spec["founder"])
            prefix = None
            for stage, start, end in [("prefix", 0, 35), ("B8", 35, 80)]:
                current = dict(spec, stage=stage, start=start, end=end)
                filename = f'{spec["founder"]}_{spec["visitor"]}_{spec["policy"]}_{stage}.npz'
                path = unique_file(folder, filename)
                raw = path.read_bytes()
                record = seal["inventory"][filename]
                require(hashlib.sha256(raw).hexdigest() == record["sha256"],
                        "donor original NPZ hash")
                verified = snapshot(raw, current, source, initial, prefix)
                require(verified[0]["payload_sha256"] == record["payload"],
                        "donor payload hash")
                if stage == "prefix":
                    prefix = verified
            _, arrays = verified[:2]
            n = int(arrays["counts"][-1])
            state = {k: arrays[k][-1, :n].copy() for k in FIELDS}
            flat = {"state_" + k: v for k, v in state.items()}
            flat["state_offsets"] = np.array([0, n])
            yield state, dict(
                key=selected["key"], donor_sha256=raw_state_digest(flat, 0),
                founder_targets=dict(I=float(initial["alleles"][:, 1, :].mean()),
                                     A=float(initial["alleles"][:, 2, :].mean())))

def main():
    source = TEMP / "r5-original-actions"
    summary = unique_file(source, "SUMMARY.json")
    campaign = summary.parent
    receipt = json.loads((ROOT / "docs/deposit/chapter2_r5_original_preservation_20261202.json").read_text())
    pins = {r["name"]: r["sha256"] for r in receipt["original_release_inventory"]}
    require(sha(summary) == pins["SUMMARY.json"], "original producer SUMMARY hash")
    complete = json.loads((campaign / "COMPLETE.json").read_text())
    require(complete["status"] == "PASS_ADMITTED_AND_REPLAYED"
            and complete["futures"] == 10240
            and complete["summary_sha256"] == pins["SUMMARY.json"], "completion receipt")
    contract = load_contract()
    run = json.loads((campaign / "RUN.json").read_text())
    require(run["source"] == receipt["source"]["commit"]
            and run["contract"] == contract, "original R5 contract")
    manifest = json.loads((campaign / "manifest.json").read_text())
    _, digests = admit_manifest(manifest, contract)
    donor_pins = load_json((FROZEN / "docs/audits/CHAPTER2_CONFIRM160_ASSET_SHA256_20261019.json").read_bytes())
    lineage = _audit_cohort_files(campaign / "cohorts", contract, digests,
                                  original_donors(contract, donor_pins))
    require(lineage["cohorts"] == 64 and lineage["donors"] == 32, "donor/cohort counts")
    targets = {tuple(r["key"]): {k: r[k] for k in ("I", "A")} for r in lineage["founder_targets"]}
    base = json.loads((FROZEN / "data/design/model3_island_v2.json").read_text())["base_config"]
    result = _audit_files(campaign, manifest, contract, base, support_targets=targets)
    # Exactly the frozen audit_archive wrapper after equivalent sealed donor-payload admission.
    result["cohort_source_audit"] = lineage
    result["source_admission"] = True
    result["status"] = "PASS_ARCHIVE_AND_SOURCE_LINEAGE"
    result["limitation"] = "Source lineage and raw arithmetic checked; biological probability replay remains unverified"
    producer = json.loads(summary.read_text())
    producer.pop("same_implementation_replay")
    spec = importlib.util.spec_from_file_location("frozen_compare", TEMP / "r5-compare.py")
    compare = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(compare)
    diffs = compare.compare_readback(result, producer)
    require(result["allocated"] == 10240 and result["cohorts"] == 64
            and len(result["groups"]) == 320, "allocation count")
    tables = []
    for policy in ("fixed", "evolving"):
        for dest in range(5):
            groups = [g for g in result["groups"] if g["key"][2] == policy and g["key"][4] == dest]
            require(len(groups) == 32 and all(g["repeats"] == 32 for g in groups), "group counts")
            tables.append(dict(policy=policy, destination=dest, allocated=1024,
                occupied=sum(g["occupancy"]["count"] for g in groups),
                I_positive=sum(g["directions"]["I"]["positive"]["count"] for g in groups),
                high_I_terminal_support=sum(r["rows"][0]["final_I_support"] is True
                    for g in groups for r in g["support_by_repeat"]),
                low_A_terminal_support=sum(r["rows"][0]["final_A_support"] is True
                    for g in groups for r in g["support_by_repeat"])))
    cohort_manifest = json.loads((campaign / "cohorts/manifest.json").read_text())
    cohort_rows = []
    for row in cohort_manifest["files"]:
        p = campaign / "cohorts" / row["file"]
        require(sha(p) == row["sha256"], "cohort bytes")
        with np.load(p, allow_pickle=False) as z:
            a = z["alleles"]
            cohort_rows.append(dict(key=row["key"],
                distinct_alleles_M_I_A=[len(np.unique(a[:, k, :])) for k in range(3)]))
    out = dict(status="PASS_R5_ACTIONS_PAYLOAD_AND_FROZEN_RAW_READBACK",
        allocated=10240, cohorts=64, donors=32, groups=320,
        donor_shards=[0, 8, 16, 24], donor_release_outer_zips_retrieved=0,
        producer_summary_sha256=sha(summary), all_non_interval_fields_exact=True,
        interval_differences_vs_producer=len(diffs),
        max_interval_difference=max((x["absolute_difference"] for x in diffs), default=0),
        interval_tolerance=1e-12, tables=tables, cohort_allele_counts=cohort_rows,
        fresh_release_companion_files_retrieved=0, original_actions_zip_outer_hash_rechecked=False,
        source_admission=True, new_biological_updates=0, new_replay=False,
        external_deposit=False, submission_ready=False)
    Path("r5-preservation-receipt/raw_readback.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({k:v for k,v in out.items() if k != "cohort_allele_counts"}))
if __name__ == "__main__":
    main()
