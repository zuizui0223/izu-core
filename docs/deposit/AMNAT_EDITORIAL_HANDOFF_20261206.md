# AmNat 2026-12-06 editorial handoff — author-only

Status: **editorial source prepared; not cleared for submission.** First choice The American Naturalist Major Article; JEB sequential fallback only after a decline or withdrawal.

## Source and upload candidate
- Frozen scientific source: `docs/CHAPTER2_AMNAT_MAJOR_ARTICLE_DRAFT_20261117.md`, blob 1d165ddfabd0bc0b00b987cc03004a5ac9da67d2.
- Separate editorial source: `docs/CHAPTER2_AMNAT_MAJOR_ARTICLE_EDITORIAL_20261206.md`, blob 6f3b818daad98ff55bf3310003aef4a18851266d.
- Bibliography-only changes: 4 lines (182, 196, 216, 236), exactly the Busch, Grossenbacher, Moir author lists and Xu pages in the December 5 audit. All 37 DOI tokens, all other text, the six figure PDFs and original supplement are unchanged. No new biological calculations or modified registered decisions.
- Build with `python -m scripts.build_chapter2_amnat_editorial_export_20261206 --out amnat-review-editorial-20261206` in a committed checkout with the dependencies listed in the December 1 runbook. Require a new export receipt and inspect the new PDFs before replacing the author-review candidate. Old PDF hashes and #685 archive remain historical; do not silently mix versions.

## Current journal-side preflight
Official instructions consulted 2026-12-06: https://www.journals.uchicago.edu/journals/an/instruct .
Main text stated 5,330 words; abstract 174 whitespace-delimited words; six main figures; six keywords; running head “Assurance and floral evolution” (30 characters). Six legend lengths by whitespace count, excluding the list index: 67, 44, 87, 76, 58, 64. All within the usual 100-word guidance. Article type and double-anonymous review unchanged. Existing author-review exporter screens identifiers, doubles body leading and numbers lines/pages. A fresh export and human visual check, including title/abstract page structure, remain distinct.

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
2. Reconcile the original and current copy inventories. In particular the 945,025-byte historical bridge candidate still needs SHA-256/CRC, all 17 member identities and the independent 24,576-case endpoint-tensor readback. The matched historical receipt is not a fresh byte check. Preserve November runtime uncertainty, missing transfer companions and other unresolved private-copy checks; do not generate replacement trajectories.
3. Complete the source-specific data/code dependency closure, runtime metadata, license/rights review, neutral README and anonymous access test. AmNat requires a reviewer-accessible data/code deposit at first submission; permanent public DOI by publication. A GitHub Actions artifact or author-only ZIP alone is insufficient. If an exception is needed, seek editorial approval before submission.
4. Replace the provisional Data and Code Accessibility paragraph only with the actual verified anonymous link, then rebuild and recheck. Keep all authors' approval and final science/code review as required gates.
5. Retain the original inconclusive fresh-founder all-four decision, original Q2 both_inconclusive, and resource-specific interpretation. No change to registered G/S outcomes, no new R2 dispatch, no concurrent journal submission.

This is a new editorial candidate, not a final scientific manuscript, complete external data deposit, anonymous review access, or journal submission.
