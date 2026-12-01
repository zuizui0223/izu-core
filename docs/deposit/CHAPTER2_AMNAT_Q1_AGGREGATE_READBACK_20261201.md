# AmNat Q1 aggregate readback and claim boundary — 2026-12-01

**Historical aggregate-only checkpoint, before the subsequent original archive recovery.** See the [later original-byte recovery receipt](chapter2_amnat_q1_original_recovery_20261201.json): all 32 shards and all 1,088 paths were recovered and rechecked, with the same registered decision. The discussion below describes the earlier aggregate-only scope. No new biological simulation or change to registered inference. The original design blob is unchanged at the execution commit and the pinned author-review source. The archived readout ZIP (artifact 12026417015; SHA-256 `c5221caf1295f388a113fe18c059d44dccf139e3ce8782f7a54b96ff38294f0f`) matches its source identity. The preceding five-ZIP private preservation bundle was independently retrieved and matched its size (99,997 bytes), SHA-256 and outer CRC. This is not an external scientific archive or a reviewer-access link.

## What can be recomputed from the surviving original

The saved JSON contains four complete 8×8 D matrices, not the original four treatment-arm trajectories or actual founder investment values. Using the frozen 9,999-draw, seed 5606162026 crossed founder/history bootstrap, the means, founder and visitor means, scalar D identities, confidence limits and setting decisions reproduced to absolute tolerance 1e−12 (maximum observed difference 4.17e−17). The four-setting verdict remains `fresh_founder_4setting_inconclusive`. Original 1,088-case and 32-null-pair admission is **reported by the saved readout**, not newly verified here.

| Setting | D | Crossed 95% interval | Positive founder means / 8 | Setting decision |
|---|---:|---|---:|---|
| delayed_control | +0.096122 | [+0.022020,+0.168607] | 8 | pass |
| prior_selfing | +0.192465 | [+0.110756,+0.275589] | 8 | pass |
| pollen_discount | +0.163012 | [+0.047329,+0.273690] | 7 | pass |
| assurance_cost | +0.044271 | [−0.044065,+0.130837] | 6 | inconclusive |

## Correct the R1 estimand rather than overclaim

The historical [R1 receipt](../CHAPTER2_TWO_PROPOSITION_EVIDENCE_RECEIPT_20261016.json) and [readback implementation](../../scripts/audit_chapter2_two_propositions_20261016.py) define `negative_fixed_founder_means` by **far-minus-near**, not by far-minus-actual-founder. The recorded founder-relative across-cell means were −0.217478, −0.277802, −0.286866 and −0.219047, with 63, 64, 64 and 62 of 64 cells negative, respectively. These are retrospective original-archive readouts. The surviving D matrices cannot re-establish these founder-relative values or their raw provenance. The active AmNat source therefore separates the two estimands and states the present archive limit. Original historical reports, figures and registered outcomes are not edited. The prior PDF is a dated export and **must be regenerated before submission**; the previous review-surface manifest remains a pinned historical snapshot, not a claim of source/PDF identity after this edit.

## Reproduction

From the repository root, with the exact original aggregate ZIP:

```bash
python -m scripts.check_chapter2_q1_aggregate_readback_20261201 --archive /path/to/q1-new-founder-registered-complete-readout.zip
```

This checker validates the exact ZIP bytes and frozen design and recomputes aggregate statistics. It cannot authenticate original trajectories, null pairs or R1 founder-relative changes from this archive. It reads only, and does not import the biological producer.

## Archive and submission decision

The original Q1 32 shards are not listed and the original workflow had 30-day retention. Available Library/Project title and accessible Drive filename searches found no original shard copy. This is not proof of irretrievable loss. Keep the original inference and negative decisions; use only authorized recovery of original bytes. If originals cannot be found, disclose this explicitly and determine with the authors/editor whether the available readout and separately validated historical receipt are acceptable or whether claims need further restriction. Never label regenerated trajectories as originals. No external deposit or anonymous reviewer access has been established. AmNat remains first, JEB sequential fallback; submission-ready remains false.
