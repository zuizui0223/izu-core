# AmNat 2026-12-06 editorial handoff — author-only

Status: **separate 170-mm Figure 5 print candidate generated and saved-copy verified; not cleared for submission.** First choice The American Naturalist Major Article; JEB sequential fallback only after a decline or withdrawal.

## Current Figure 5 print candidate

The [Figure 5 execution receipt](chapter2_amnat_figure5_print_export_20261206.json) identifies `amnat-review-documents-printfig5-20261206.zip`: 328,004 bytes, SHA-256 `abb3f3afc1f5eac53832782bc72fa1cd32ac47813e35ab1d88362dbcffca31a1`, exactly eight PDFs. Only `Figure5.pdf` differs from the preceding layout package; the other seven PDFs are byte-identical.

1. Figure 5 is now 170 × 197.56 mm, with a minimum 8.5-pt font and 2.186-mm H-cap height measured from both embedded DejaVu Sans fonts. A/B remain above C, and the explicitly post-hoc D remains below it. The two 0–100 axes, state colors and policy order are retained. Dark text improves contrast inside orange and gray segments.
2. All 63 source text blocks, all 49 numeric tokens, the complete scientific `source-lock`, and all 18 scientific mark attribute sets are preserved. Original vector proportions are remapped; rounded displayed percentages are not used to reconstruct bars. The two zero-width states remain recorded and the 0.55% green segment is not enlarged. No estimates, intervals, scientific source text or legends changed.
3. Local output checks passed for normalized text identity, numeric multiplicity, vector proportions, colors, text bounds, text overlap and font embedding. The [independent QA and readback receipt](chapter2_amnat_figure5_print_verification_20261206.json) additionally records direct comparison of all 16 visible PDF data rectangles (maximum fraction difference 2.30e-7 within a 1e-6 coordinate tolerance), embedded-outline measurement and a separate Poppler 180-dpi visual review. Two builds reproduced PDF, SVG, ZIP and execution receipt byte-for-byte. This establishes the technical print-size target; human author inspection and final journal typesetting approval remain pending.
4. Saved ZIP readback is byte-identical and CRC-valid. Its `Figure5.pdf` member (45,957 bytes; SHA-256 `8de375051c738aee055851130b65719bad912b4dcb6f6cf3a75b3dbe60dae136`) is the exact-hash reference. The standalone preview was container-rewritten on save (70,926 bytes; SHA-256 `8a09241a6168f9695607be7107b7b5dd13cce8513a84ad21c800a5d215d4e6b2`); all text, page dimensions and 144-dpi rendering remain identical, and its metadata has no author identity.

Reproduce with `python scripts/build_chapter2_amnat_figure5_print_20261206.py --input-zip /absolute/path/amnat-review-documents-layout-20261206.zip --out /absolute/path/new-output-directory`. The script pins the preceding ZIP, original Figure 5 SVG and compact source. It requires reportlab, PyMuPDF, fontTools and DejaVu Sans fonts; exact executed versions and font hashes are in the receipt. The separately versioned editable SVG is `figures/chapter2_amnat/figure_05_persistence_options_print_20261206.svg`. Use the embedded-font PDF as the print reference.

The existing repository CI still runs the historical 20261201 exporter on matching branches; it does not execute this new print renderer. Local print-rendering evidence and repository CI remain separate.

## Preceding layout candidate

The [layout execution receipt](chapter2_amnat_layout_export_20261206.json) identifies `amnat-review-documents-layout-20261206.zip`: 342,060 bytes, SHA-256 `531bd420523defa0759bd5e570303f04a409076513d2cca633dc6d7e1bae0960`, exactly eight PDFs. The predecessor package and scientific Markdown remain unchanged.

1. Manuscript now has 30 pages and 754 continuous numbered lines. Title page, complete Abstract, and Introduction begin on pages 1, 2 and 3. All 25 heading chains retain their following body text. The sole textual addition is the title-page manuscript-elements list; all scientific text, figures' legends and references match the predecessor after NFC and whitespace normalization.
2. Figure 2 removes only the obsolete `B · ` prefix. Two independent raster comparisons (PyMuPDF 144 dpi and Poppler 200 dpi) find zero changed pixels outside that small region. Dimensions, axes, intervals, numbers and remaining text are unchanged. Supplement and Figures 1, 3, 4, 5 and 6 retain exact predecessor bytes.
3. Independent assistant review checked all manuscript pages, 50,970 glyphs, font embedding, line numbering, text bounds and heading placement. A second build reproduced all eight PDFs and the package byte-for-byte. Assistant QA is not human author approval.
4. Saved ZIP readback is byte-identical and CRC-valid. Its members are the exact-hash reference. Individually saved PDF previews were container-rewritten on save, so their whole-file hashes differ; all page text and 108 dpi renderings remain identical and metadata contains no author identity.
5. In this preceding package, Figure 5 retains its original bytes and a minimum font of 4.38 pt when reduced to 17 cm. The separately versioned current print candidate above addresses that technical issue without replacing the original.

Reproduce from the pinned input package with `python scripts/build_chapter2_amnat_layout_export_20261206.py --source-zip /absolute/path/amnat-review-documents-20261206.zip --out /absolute/path/new-output-directory`. Use a new output directory outside the repository. Dependencies: reportlab, pypdf, PyMuPDF, numpy, DejaVu Serif fonts and pdftotext; exact locally executed versions are in the receipt. The script refuses changed source, helper or input PDF hashes. It executes no model and makes no network request.

Repository CI and this local layout execution are separate evidence. The existing workflow still runs the historical 20261201 exporter for matching branches; it does not execute the new layout script. Workflow content and scientific source are unchanged by this follow-up.

## Predecessor editorial candidate and preserved sources
- Frozen scientific source: `docs/CHAPTER2_AMNAT_MAJOR_ARTICLE_DRAFT_20261117.md`, blob 1d165ddfabd0bc0b00b987cc03004a5ac9da67d2.
- Separate editorial source: `docs/CHAPTER2_AMNAT_MAJOR_ARTICLE_EDITORIAL_20261206.md`, blob 6f3b818daad98ff55bf3310003aef4a18851266d.
- Bibliography-only changes: 4 lines (182, 196, 216, 236), exactly the Busch, Grossenbacher, Moir author lists and Xu pages in the December 5 audit. All 37 DOI tokens, all other text, the six figure PDFs and original supplement are unchanged. No new biological calculations or modified registered decisions.
- Build with `python -m scripts.build_chapter2_amnat_editorial_export_20261206 --out amnat-review-editorial-20261206` in a committed checkout with the dependencies listed in the December 1 runbook. The new export and exact-byte checks passed on December 6 (see the execution/readback receipt below); final layout and human approval are separate. Old PDF hashes and #685 archive remain historical; do not silently mix versions.

## Current journal-side preflight
Official instructions consulted 2026-12-06: https://www.journals.uchicago.edu/journals/an/instruct .
Main text stated 5,330 words; abstract 174 whitespace-delimited words; six main figures; six keywords; running head “Assurance and floral evolution” (30 characters). Six legend lengths by whitespace count, excluding the list index: 67, 44, 87, 76, 58, 64. All within the usual 100-word guidance. Article type and double-anonymous review unchanged. Existing author-review exporter screens identifiers, doubles body leading and numbers lines/pages. The fresh export passed. Assistant review of rendered pages identified title/abstract pagination, an orphan subsection heading and the isolated Figure 2 panel label for final layout polishing; human approval remains distinct.

## Editorial Manager author-only fields — confirmation required
Title: Reproductive assurance can evolve first while floral investment varies in an island plant model
Short title: Assurance and floral evolution
Article type: Major Article
Keywords: reproductive assurance; mating system; floral investment; genetic accessibility; evolutionary predictability; island syndrome
Abstract: copy unchanged from the versioned editorial source.

Optional editor comment (draft; not a cover letter or a claim of approval):
This study uses a finite diploid plant model to separate evolutionary responses to pollinator limitation. Individually retained seed returns can favour reproductive assurance before a decline in attraction, but assurance evolution is not required for investment decline and does not consistently narrow investment differences across environments. The experiments distinguish population survival from retention of alleles supporting a specified floral-investment target. The results concern the specified model conditions, not a reconstructed evolutionary history on natural islands.

Enter verified author names, order, affiliations, email addresses and ORCIDs in Editorial Manager only; provide confirmed acknowledgments, funding and contributions in the author comments, and confirm competing interests, preprint status, and exclusive submission. Confirm actual AI-assisted activities and human oversight; describe applicable AI-assisted analysis or figure generation in Methods, and confirm whether any image requires explicit editorial permission. Do not invent any declarations or imply a completed human review. No identifying metadata or account URL in reviewer files.

## Hard gates
1. Inspect new PDF pages, math glyphs, figures, headings and anonymous metadata; do not upload author-only receipts.
2. Keep custody and scientific coverage separate. The prior 945,025-byte bridge copy passed local SHA-256/CRC, all 17 member identities and independent point-estimate readback (59 values; maximum absolute error 5.55e-16). The [18-copy custody receipt](chapter2_amnat_saved_zip_custody_20261206.json) additionally verifies the pending 17 ZIPs (698,365,836 bytes), the 518,373,628-byte evolution Actions wrapper, its correct inner container, all 50 original ZIP identities and 25,236 immediate-member CRCs. A [separate follow-up](chapter2_amnat_followup_receipt_custody_20261206.json) now verifies the two supplementary receipt ZIPs (41,949 bytes; nine members), actual archived receipts and two byte-identical stored summary pairs. It does not rerun those summaries. The [R5 companion inventory](chapter2_r5_companion_content_inventory_20261206.json) locates four of eight exact contents: `SUMMARY.json` in the original ZIP and three receipts in pinned repository blobs. Four contents remain unavailable in the checked sources, including the historical table builder's `independent-raw-audit.json`; freshly retrieved standalone Release assets remain 0/8. Annual genomes and November runtime provenance remain unresolved. Do not generate replacement trajectories or reconstruct missing companions.
3. Complete the source-specific data/code dependency closure, runtime metadata, license/rights review, neutral README and anonymous access test. AmNat requires a reviewer-accessible data/code deposit at first submission; permanent public DOI by publication. A GitHub Actions artifact or author-only ZIP alone is insufficient. If an exception is needed, seek editorial approval before submission.
4. Replace the provisional Data and Code Accessibility paragraph only with the actual verified anonymous link, then rebuild and recheck. Keep all authors' approval and final science/code review as required gates.
5. Retain the original inconclusive fresh-founder all-four decision, original Q2 both_inconclusive, and resource-specific interpretation. No change to registered G/S outcomes, no new R2 dispatch, no concurrent journal submission.

This is a new editorial candidate, not a final scientific manuscript, complete external data deposit, anonymous review access, or journal submission.

## Resolved container-identity comparison

The first evolution comparison used the separate 2026-10-11 assembly hash `0596de11afea2f9f0b5a781f6d0ddd1fa7ea772f048ec0ccfc06e9ecbbf60695` for the Actions inner ZIP and therefore failed. The pinned original Actions-recovery receipt already identifies the correct inner hash as `ed44adff9ae3833d2257d690f9b7654f0e54b4904751a3b96163d190613f78f8`. Its embedded receipt and independent hash calculations agree. Rechecking with that source-specific identity and the frozen 50-ZIP manifest passed. The initial failed comparison is retained; no original data or historical hash was changed. The distinct 0596de assembly was not retrieved by this check.

## Executed December 6 follow-up

The [derived execution and readback receipt](chapter2_amnat_editorial_bridge_local_readback_20261206.json) binds the predecessor source, eight author-review PDFs, private original artifact readback and PDF-only extraction to the successful [CI run](https://github.com/zuizui0223/izu-core/actions/runs/47607793742). Both full and PDF-only ZIPs are saved privately. The recovered historical endpoint bundle passed the independent local point-estimate audit; no additional biological simulations or user original-file bytes were committed. The temporary PDF export workflow is restored to its pre-export content. PR #685 merged at `28f8f726e2fc7408349047c9f15be15dbd97be94`; PR #686 merged at `ca83335661c5502e0f1a82fb279d9d44f98829db`, following successful ordinary CI on their final heads. Keep author-only material out of the anonymous package.
