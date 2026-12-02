# AmNat author-side archive intake — 2026-12-01

**Status: PARTIAL SOURCE INTAKE ONLY — NOT READY TO SUBMIT OR UPLOAD.** Q1 originals were recovered after this initial intake; see the recovery follow-up below and its [byte-verification receipt](chapter2_amnat_q1_original_recovery_20261201.json). Earlier missing-original statements and the 124-asset inventory are dated historical snapshots. This author-side checkpoint is pinned to main `0a020ed606b4a5448e30e5ea548cd76b6c7f79c5`. PRs #658–660 are merged, with CI and scientific-gate success. The AmNat-first / JEB sequential fallback remains unchanged. No biological analysis, regeneration of an original source archive, external upload, DOI publication, or author approval was performed in this checkpoint.

## Review surface

`submission/amnat/` contains the manuscript, supplement and six figure PDFs from PR #660. The [tracked review-surface manifest](chapter2_amnat_review_surface_20261201.json) records the eight PDFs, six figure-source SVGs (including the new AmNat Figures 1 and 3), two November endpoint tables, model source, selected entrypoint scripts and manuscript/pilot texts. Total: **56 tracked files, 1,262,696 bytes**. These are Git blob IDs and byte sizes from the pinned repository metadata. The PDF generation and identifier-screening records belong to #660; this checkpoint does not claim another visual inspection, an independent PDF anonymity certification, or complete transitive dependency resolution.

## Original archive candidates

The [original-file intake manifest](chapter2_amnat_archive_intake_20261201.json) records **124 individual candidate assets totaling 3,361,189,119 bytes**, with exact expected paths, source IDs, sizes and SHA-256 digests. 111 asset metadata digests match earlier original-file receipts; 13 are currently metadata-only identities. This is not a fresh byte download, and the list is not the complete manuscript archive. Do not count a receipt or redundant container as an additional biological sample.

| Source family | Listed files | Meaning |
|---|---:|---|
| Four historical demographic cohorts | 12 | Four tar containers with 521 original ZIPs in total, plus eight manifests/receipts. Same-provider draft copies; prior private external copy remained 520/521. |
| Registered 160 × 160 confirmation | 97 | Exact admitted original names and digests, not all assets in the draft release. |
| Bounded transfer | 9 | Original checkpoint ZIP and eight audit companions. |
| Pollen-baseline factorial | 1 | Original retained ZIP. |
| Fresh-founder Q1 | 1 | Aggregate registered readout only; raw shard originals unresolved. |
| Matched endpoint repeatability | 4 | Original endpoint/log ZIPs, current metadata available. |

## First priority: preserve available originals before retention expiry

1. **Run 38853989138:** the registered 1,088-path study completed, but the current Actions listing contains only artifact 12026417015 (`q1-new-founder-registered-complete-readout`), expiring 2027-01-14 UTC. The [original workflow](../../.github/workflows/chapter2-fresh-founders-q1-20261016.yml) at the execution SHA specified 30-day retention for `q1-new-founder-shard-*` and 90 days for the aggregate readout. The 32 original shards are not in the current listing. Release metadata and a targeted available-file title search did not identify a separate admitted copy. Expiration is consistent with the evidence; irreversible loss is **not** established. Locate authorized existing originals and authenticate their frozen identities, not substitute the summary or newly generated simulations. The scientific verdict remains unchanged and the aggregate readout alone is not a replacement for raw trajectories.
2. **Run 37186196843:** all four repeatability ZIPs are currently listed and expire 2027-01-02 UTC. These and the surviving fresh-founder readout should be prioritized for authorized byte-preservation. The four historical demographic source runs also have January 2027 Actions expiries, but have existing draft-release backups.
3. Reconcile every additional original and supplemental claim with [the original five-result DOI handoff](CHAPTER2_FIVE_RESULTS_DOI_HANDOFF_20261021.md), the old [raw-scope addendum](chapter2_single_paper_raw_scope_addendum_20261015.json) and frozen [historical preflight](chapter2_zenodo_unpublished_preflight_20261015.json). In particular, original R1, chronological/assigned-order, density-versus-ABM, I-carrier and loss diagnostics are not automatically covered by the current 124-asset list. For the earlier provider stop on one original, do not circumvent it; preserve existing GitHub copies and obtain an authorized storage route.

## 2026-12-01 follow-up — five at-risk original ZIPs actually obtained

The [fresh byte-readback receipt](chapter2_amnat_expiring_sources_readback_20261201.json) records five direct Actions artifact downloads: all four matched-repeatability endpoint/log ZIPs and the sole listed fresh-founder aggregate readout. All five exact sizes and SHA-256 values match the pinned intake; all ZIP CRC checks pass. The five original ZIPs total 93,291 bytes. They were copied unchanged into a 99,997-byte author-side preservation bundle, SHA-256 `02f30bc579be90ac8502d9e488a2024a96764e16a4091f0a18d42e8d6207071f`; bundle members were rechecked. A private author-library copy was successfully saved, but its independently retrieved bytes have not been verified. The receipt is separate from the historical metadata-only 124-asset snapshot. The remaining 119 listed assets were not freshly byte-checked here. The 32 missing fresh-founder original shards remain unresolved; the aggregate readout is not a replacement. No external scientific deposit, public DOI, anonymous reviewer access, new simulation, or change in inference is asserted.

## Verify actual bytes (read only)

Run from the checkout at the pinned review surface, with the verifier and manifests available. The optional archive root contains already-authorized original files under the exact relative paths given in the intake manifest. The checker does not download, extract, copy, upload, or overwrite any file.

```bash
python -m scripts.check_chapter2_amnat_archive_intake_20261201 --repo-root .
python -m scripts.check_chapter2_amnat_archive_intake_20261201 --repo-root . --archive-root /path/to/authorized/local/originals
```

The checker verifies lengths and Git blob identities for tracked files and plain-file SHA-256 for supplied original files, producing JSON with per-file missing/mismatch/match statuses. Missing archive-root means NOT_BYTE_CHECKED, never 124 verified originals. Input byte mismatches return nonzero. Even a complete match of the listed assets **retains** unresolved scope and reviewer-access gates, and `submission_ready=false`. Exact byte verification is not independent biological-model validation. This manifest is an author-side inventory with identifying source information: do not give it or the account-identifying GitHub history to anonymous reviewers.

## Follow-up: Q1 aggregate readback and R1 wording correction

See [the aggregate recheck](CHAPTER2_AMNAT_Q1_AGGREGATE_READBACK_20261201.md) and its [receipt](chapter2_amnat_q1_aggregate_readback_20261201.json). The original four-setting arithmetic and registered verdict reproduce. No additional original source shards were recovered. The private preservation bundle readback matches the original outer SHA-256. The tracked review manifest above remains a **historical pinned snapshot**; after the R1 wording correction the current manuscript source and old PDF are not interchangeable. Regenerate the PDF and create a new pinned surface only after production QA.

## Remaining release gate

Obtain approval of creator order and identifiers, data/code licences and host access/disclosure; complete source-scope reconciliation and fresh byte checks; assemble a comprehensive anonymous reviewer dataset/code package with a clear README; check anonymous access and external readback; visually check the final PDFs and citations and obtain all-author signoff. Only then prepare initial AmNat submission. Public DOI remains a later verified publication requirement. JEB remains the sequential fallback. The existing Issues #436 and #621 remain open; R2 prospective expansion stays HOLD.


## Later 2026-12-01 recovery — original Q1 archive restored

The original October 16 author backup was located and re-uploaded, **47,405,526 bytes**, SHA-256 `5ef0cdd2355c175ce05c981039f5ba406e27a18679dc71c0d6f41662186d3301`, matching the historical recorded hash exactly. Outer and all inner ZIP CRC/checksum checks passed. All 32 original shard ZIP digests and byte sizes match the historical independent inventory. The original 1,088-case readback (1,024 mutation-active, 64 technical nulls, 32 exact pairs) was repeated from the original bytes and reproduced the historical verification JSON exactly; all 1,024 initial full diploid genomes match their eight distinct founder identities. The founder-relative R1 changes were independently recomputed from raw trajectories, matching the historical receipt to floating-point roundoff, including 63/64, 64/64, 64/64 and 62/64 negative cells in registered setting order. The registered fresh-founder verdict remains inconclusive (3/4 settings pass). A private author-library copy was saved and retrieved with identical byte length, SHA-256 and CRC.

See the [recovery receipt](chapter2_amnat_q1_original_recovery_20261201.json). This supersedes the unresolved Q1 raw-original status of the earlier **dated** intake and aggregate-only snapshots, which remain historical records. No new simulation was run; no new biological cohort, public deposit, DOI or anonymous reviewer access is claimed. Other source-scope, licence, host, PDF and author signoff gates remain; submission-ready is still false.

## 2026-12-02 follow-up — Q3 atom/ABM originals fully preserved

The two original `atom-cell-inputs-20261011` Release ZIPs (537,889,926 bytes total) were retrieved unchanged via the bounded read-only CI step, independently downloaded and verified locally against the historical SHA-256, CRC and all 1,728 source-manifest entries. Both original ZIPs were saved privately and retrieved with identical bytes. All 320 original finite paths (64,320 genome-derived censuses), 30 density archives, 990 threshold-event comparisons, 40 checkpoint comparisons and 20 adjacent-grid metric pairs reproduced. This completes the **specific original-mutation atom/ABM comparison**, not the separate 2,304-history allele-loss study or the complete Q3/AmNat source scope. See [full preservation receipt](chapter2_q3_atom_full_preservation_20261202.json); the [remote-subset receipt](chapter2_q3_atom_subset_preservation_20261202.json) remains a historical partial checkpoint. No new simulation, solver run, public DOI, external reviewer access or submission approval. Temporary CI retrieval steps were removed.
