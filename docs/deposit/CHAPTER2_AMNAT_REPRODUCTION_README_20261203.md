# AmNat reproduction README and author-side assembly runbook — 2026-12-03

**Status: draft for author review; not an assembled, anonymous, reviewer-accessible deposit.** The current Major Article, six main displays and supplementary table concern synthetic finite diploid plant populations. This guide separates reading the existing records, reproducing published-in-repository numerical displays, and repeating stochastic biological simulations. No new biological trajectories are required or authorized by this guide. Keep the original bytes and the original negative/inconclusive outcomes.

## 1. Choose the correct version and keep originals immutable

Use the current [article](../CHAPTER2_AMNAT_MAJOR_ARTICLE_DRAFT_20261117.md), [supplementary source table](../CHAPTER2_AMNAT_SUPPLEMENT_SOURCE_TABLES_20261117.md) and the [six-figure source/author-review PDF receipt](chapter2_amnat_current_figure_source_review_intake_20261203.json). The figure receipt fixes the scientific source tree at commit `6c3e2ca45f6e82ab6da4c331566712012fff27b8`; use the later merged commit containing this runbook and the new endpoint checker for the current verification scripts. The October 21 figure map is historical: its Figures 1 and 3 are not the current AmNat displays.

Record a new version manifest for every assembled package. Keep the source-relative paths below, preserve original ZIP and NPZ bytes and their checksum/length receipts, and write regenerated reports to a **new** directory. Do not copy historical manuscript/supplement PDFs from `submission/amnat/` as current text. The current eight review PDFs are the successful final author-review export recorded in the figure receipt. The export's author-only QA files, run URLs, Git history and private custody records are not anonymous review files.

The [current source scope](chapter2_amnat_current_source_scope_20261203.json) maps all 13 S1 rows and five additional main-text dependencies. It is an inventory, not proof of complete transitive software dependencies or external archive availability. Distinguish source verification, original file recovery, independent private-copy SHA-256/CRC readback, and anonymous reviewer access.

## 2. Read-only checks of material already tracked

Run from the repository root in a clean checkout containing the current receipt/checker. Python 3.10–3.12 is the ordinary CI matrix. Use the recorded original Python/NumPy/SciPy versions when reproducing archive-specific numerical results; do not infer the historical runtime from today's installed version. The following first checker needs only Python's standard library, not the biological model:

```bash
python -m scripts.check_chapter2_amnat_november_endpoints_20261203
python -m scripts.audit_chapter2_genetic_access_paired_clock_20261014 --check
```

The first command admits the exact compressed bytes of both November CSVs, reconstructs six onset categories from saved event times, checks 32 paired blocks, the paired exact two-sided probability, and all 256 bridge allocations. It recalculates the two gap contrasts and eight destination survival/conditional mean summaries. The second command reads six prior independently verified 256-case receipts; it does not read all 1,536 raw genomes. Both are read-only. Both checks have passed in the isolated [compact read-only kit](chapter2_amnat_compact_readonly_kit_execution_20261204.json), PR #674 merged. The two additional compact kit procedures also passed.

For the existing compact-matrix and tabular readouts (use a fresh output directory):

```bash
python -m pip install -e '.[dev]'
python -m scripts.report_chapter2_common_cohort_bridge
mkdir -p reproduction-results
python -m scripts.analyze_founder_predictability_20261021 \
  --matrix docs/audits/CHAPTER2_FOUNDER_PREDICTABILITY_MATRIX_20261021.npz \
  --output reproduction-results/founder-prediction.json
```

The prediction reader checks the adjacent matrix JSON, 32 source receipts, producer SHA-256 and archive input identities before calculating its leave-one-crossed-cell-out scores. This is prediction of new pairings of known sources, not new founders or visitor histories. Choose a fresh output filename; the historical prediction script writes its output path directly. Do not supply its optional `--archive` when using the committed matrix, since that mode writes a matrix and adjacent provenance JSON. The bridge report imports pandas and only reads the saved CSV.

The [November source closure](chapter2_amnat_november_source_closure_20261204.json) fixes 14 Python modules plus the package definition and historical plaintext endpoint hashes. Merged PR #681 passed the gzip-to-original-plaintext and source-pin tests in all three ordinary Python CI versions. This is a repository-visible source closure, not proof of the actual historical execution environment.

**Do not invoke the November simulation producers in a read-only audit.** Their source files retain the original seed assignments and model imports; the current CSVs are endpoint/onset records, not a complete saved census/genome archive. A new replay would be a separate execution, not original data.

## 3. Figure-by-figure reproducibility

| Display | Direct numerical inputs and expected quantities | Reader / artwork |
|---|---|---|
| Fig. 1 | `data/results/chapter2_direct_return_order_pilot_20261112.csv.gz`; 32 paired starts, 17/32 versus 1/32 A-first; 17 versus 1 discordant pairs, 15 other native A-only | New saved-endpoint checker; [pilot report](../CHAPTER2_DIRECT_RETURN_ORDER_PILOT_20261112.md); `figures/chapter2_amnat/figure_01_order.svg` |
| Fig. 2 | `data/results/chapter2_assurance_generality_20261006.json`, original fixed-A far-minus-founder changes and bootstrap intervals in all four settings | Frozen crop of `figures/chapter2_nee/figure_01_q1_mechanism.svg`; `figures/chapter2_nee_five_results/figure_02_independent_decline.svg`. Original full 48-shard history bundle recovered and freshly source/case audited (#677). |
| Fig. 3 | [Recovered fresh-founder Q1 receipt](chapter2_amnat_q1_original_recovery_20261201.json), four interaction estimates and 95% intervals; separate 256-path bridge CSV gives −0.0219 and −0.0367 | New endpoint checker and [bridge report](../CHAPTER2_COMMON_COHORT_BRIDGE_20261112.md); `figures/chapter2_amnat/figure_03_investment_gap.svg` |
| Fig. 4 | `docs/audits/CHAPTER2_MATCHED_AI_REPEATABILITY_20261019.json` and `docs/audits/CHAPTER2_FOUNDER_PREDICTABILITY_20261021.json`; central-start endpoint counts and distinct B8 known-source prediction skills | Matched repeatability reader and compact matrix reader; `figures/chapter2_nee_five_results/figure_04_predictability.svg` |
| Fig. 5 | `docs/audits/CHAPTER2_CONFIRM160_COMPACT_RESULTS_20261019.json`; G +8.328125 pp, S +92.70703125 pp; separate descriptive joint-state counts | Frozen G/S source and verified original Actions payload receipt; `figures/chapter2_nee_five_results/figure_05_persistence_options.svg` |
| Fig. 6 | `docs/audits/CHAPTER2_READAPTATION_DESCRIPTIVE_TABLES_20261019.json`; 24/32 high-I-compatible cohorts and 4/32 polymorphic I per policy, all-start occupancy and survivor-conditioned performance | Frozen transfer tables and original Actions readback; `figures/chapter2_nee_five_results/figure_06_transfer.svg` |

The six-figure source receipt records the exact plotted values, source Git blobs and checked SVG elements. Fig. 2 estimates a temporal change relative to founding; Fig. 3 estimates an interaction in an environmental contrast. The original fresh-founder 3/4 supported settings do not meet the registered all-four conjunction. Fig. 4 uses two distinct cohorts/metrics. Fig. 5 uses two separately registered outcomes, not a mediation effect. Fig. 6 conditions performance on survival; it is not a recovery-probability test.

To regenerate the current editorial Figures 1 and 3 from their source reports, use a **disposable checkout**, not the original artwork directory:

```bash
python -m pip install 'matplotlib==3.10.8'
python -m scripts.render_chapter2_amnat_editorial_figures
```

This historical renderer writes the two SVGs in place in its checkout. Match numerical marks; renderer/font differences need not preserve container bytes. The historical October assembler is **not** the current six-figure pipeline: it can regenerate obsolete Figures 1/3 and restore the old incorrect symbol text in Fig. 4. Preserve the admitted current SVGs/PDFs and use their pinned source values rather than overwriting them with that assembler. No new rendering or human visual QA is claimed by this README.

## 4. Conditional original-archive checks

These commands are not an instruction to fetch inaccessible draft Releases, rerun producers, circumvent a provider transfer restriction, or replace missing originals. Run only when the exact declared source files are present in separately verified input directories. Keep outputs outside the originals and never overwrite an original or prior audit.

- **Fig. 4a:** extract the four original endpoint/log ZIPs *unchanged* from the verified five-source preservation bundle; the other ZIP is the redundant fresh-founder aggregate. The historical reader requires the original design commit in Git history. In the author checkout, use `python -m scripts.audit_matched_AI_repeatability_20261019 --source-dir ORIGINAL_MATCHED_ZIPS --out NEW_MATCHED_AUDIT.json`. This reproduces endpoint comparisons, not full annual genome trajectories.
- **Fig. 5:** the historical independent reader `python -m scripts.audit_q3_confirm160_raw_20261019 --root EXACT_RELEASE_ASSETS --out NEW_CONFIRM160_AUDIT.json` expects exactly 97 original release files: 32 raw ZIPs, 32 seals, 32 hash lists and SUMMARY160.json, plus access to the original source commit in the author checkout. The preserved 33 Actions ZIPs retain every original sealed NPZ and all 65 companion bytes, but not the 32 separately packaged Release ZIP bytes. Do **not** pass the new storage bundles to the historical Release reader. See the [Actions preservation receipt](chapter2_confirm160_original_actions_preservation_20261202.json) and retained Actions-specific verification code for that separate packaging.
- **Fig. 6:** the historical table builder `python -m scripts.summarize_readaptation_results_20261019 EXACT_R5_READBACK_DIRECTORY --output NEW_TRANSFER_TABLES.json` requires the extracted `campaign/` directory, `independent-raw-audit.json` and `independent-audit-receipt.json`. Those separate historical companions have not been freshly recovered. The successful frozen original Actions payload readback is recorded in the [merged R5 preservation receipt](chapter2_r5_original_preservation_20261202.json), PR #670; it is a separate route, not evidence that the historical release inventory is complete. Preserve its scoped limitations.
- **Earlier R1/R2 original evolution study:** `python -m scripts.audit_chapter2_recovered_evolution_archives_20261011 --artifact-dir EXACT_50_ORIGINAL_ZIPS --out NEW_EVOLUTION_AUDIT.json` requires the two manifest-named campaign subdirectories, the exact 50 ZIPs and historical Git commits. The user located original Actions run 38136144236, artifact 11700689052. The 518,373,628-byte Actions wrapper and its 518,372,739-byte inner ZIP have been authenticated, together with all 50 original ZIPs and 12,544 case pairs (62,720 arrays, 1,232 source comparisons, no mismatches). See the [merged recovery receipt](chapter2_amnat_evolution12544_actions_recovery_20261204.json). For the exact Actions wrapper use `python -m scripts.verify_evolution12544_recovered_actions_20261204 --outer ORIGINAL_ACTIONS_ZIP --work NEW_WORK_DIRECTORY --out NEW_BUNDLE_READBACK.json` in Python 3.11+ with the original Git commits available. This command verifies original bytes and case identity. The separate [merged stored-trace numerical reaggregation](chapter2_amnat_evolution12544_frozen_summary_reaggregation_20261204.json), PR #682, also reran the two frozen historical summarizers and their history-level bootstrap on all 12,544 original traces. Both full summary JSON SHA-256 hashes matched exactly; all 166 floating and 3,464 discrete leaves matched, with zero numerical difference. To repeat this original-code check in an author checkout with historical Git commits, run `python -m scripts.reaggregate_evolution12544_frozen_summaries_20261204 --outer ORIGINAL_ACTIONS_ZIP --work NEW_WORK_DIRECTORY --out NEW_RECEIPT_DIRECTORY` (Python 3.11+; executed with Python 3.11.18 and NumPy 2.4.6). It uses disposable historical worktrees and separate fresh output directories, does not invoke producers, and is not independent implementation. Independent Library copy byte readback remains open.
- **Historical repeatability bridge (24,576 cases):** `python -m scripts.verify_chapter2_figure3_original_bridge_intake_20261015 --bundle ORIGINAL_17_ZIP_BUNDLE --out NEW_BRIDGE_AUDIT.json` requires the old complete compact-endpoint bundle. This historical figure number is not the current AmNat Fig. 3. The user supplied a candidate with the exact historical 945,025-byte length; it is saved privately. The separately recovered historical verification receipt matches all 17 frozen artifact identities, 128 history seeds and eight committed endpoint means (maximum absolute difference 1.11e-16). This documents the historical readback; the current uploaded copy's member verification and independent repeatability-tensor readback remain pending because the local runtime is unavailable. The [merged repeatability reader](../../scripts/audit_amnat_bridge_repeatability_upload_20261204.py) extends the original check: `python -m scripts.audit_amnat_bridge_repeatability_upload_20261204 --bundle ORIGINAL_17_ZIP_BUNDLE --out NEW_REPEATABILITY_AUDIT.json`. It checks the original 17 ZIPs, eight means, variance components, ICC, eight-repeat reliability and split-half point estimates. Even the full historical bundle contains compact endpoints, not annual genomes. No fresh bootstrap/permutation inference or actual user ZIP execution is claimed.

For original Q1, I-carrier Q2, density/ABM, directional loss, pollen-baseline, genetic-width and secondary-colonization studies, use each frozen source receipt and the reader saved with its original private preservation package. Their precise packaging, verified scope and open gaps are indexed in the current source-scope ledger. Before any reviewer-facing export, inventory each reader and its actual transitive inputs; private storage filenames alone are not a sufficient software manifest.

## 5. Review packet assembly — outstanding gates

The intended reviewer package has a neutral README, frozen model/analysis code and environment specifications, separate datasets by source cohort (not pooled as independent islands), checksums and a source-to-figure map with no identifying URLs/history. Keep the author-only provenance crosswalk separately. The neutral draft companion README is an assembly target, not evidence of a currently complete folder.

Updated 2026-12-05: the original evolution evidence has been recovered, case-audited and numerically reaggregated to exact full-summary hashes. The historical endpoint candidate is saved and length-matched, with its historical 17-original-ZIP verification receipt reconciled; actual current-copy member and repeatability readback remain open. Eight standalone R5 release companions, Q4 alternative Release outer packaging and remaining direct/transitive dependencies still require explicit treatment. The [private-copy readback inventory](chapter2_amnat_pending_private_zip_readback_20261204.json) retains its original 17-copy verification batch, with subsequent recovery records listed separately. The preserved Actions versions must not be described as separately recovered Release packaging. For newly saved Library copies, complete independent byte/CRC validation when the execution environment is available. An original provider checksum or matching downloaded length is not that validation.

For current PDF production see [the author-review export instructions](../CHAPTER2_AMNAT_REVIEW_EXPORT_20261201.md) and the pinned eight-PDF receipt. Use a new output directory outside tracked submission files. Final visual QA and publisher reference metadata review remain necessary.

Before submission: obtain approval of creator order/affiliations/identifiers, contribution/funding/conflict declarations, code/data rights and licences, AI-use disclosure as applicable, the archive host/access route, complete package contents, reviewer-access testing and all-author approval. Re-download the external package and verify exact bytes. Do not publish a DOI record or submit to a journal by following this README alone. AmNat first / JEB sequential fallback; R2 prospective expansion remains HOLD.

**No new biological execution, no complete external archive, no anonymous reviewer access and no submission-ready claim.**
