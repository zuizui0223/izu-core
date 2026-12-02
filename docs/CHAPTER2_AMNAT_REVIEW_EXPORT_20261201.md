# AmNat reproducible author-review export — 2026-12-01

The current AmNat source incorporates the R1 estimand correction admitted by PR #662 and the original-byte recovery admitted by merged PR #664. All 32 original Q1 shards and 1,088 paths have been reverified. The registered 3/4 setting / overall inconclusive decision and retrospective R1 estimates are unchanged. No biological source, original result, figure PDF, or registration is changed.

## Produce the eight-file author-review packet

The [export script](../scripts/build_chapter2_amnat_review_export_20261201.py) reads committed source and the six previously admitted figure PDFs. The pre-December manuscript and supplement PDFs in submission/amnat/ remain historical outputs and **must not be uploaded as current review files**.

```bash
python -m pip install 'reportlab>=4.4,<5' 'pypdf>=6.0'
# Install DejaVu Serif and poppler-utils with the system package manager if absent.
python -m scripts.build_chapter2_amnat_review_export_20261201 --out amnat-review-current
```

On same-repository AmNat paper PRs, the existing Python 3.11 CI job builds and retains this author-review bundle as a workflow artifact. This uses the existing CI trigger and test matrix and leaves all Q3 jobs unchanged. It does not transfer data to an external scientific repository.

- review_files/Manuscript.pdf: current anonymous manuscript, 12-point serif and 24-point body leading, continuous line numbering and page numbers; source-internal editorial status and Markdown delimiters removed.
- review_files/Supplement.pdf: repeated table headings and the corrected distinction between the registered interaction and reverified retrospective R1 changes.
- review_files/Figure1.pdf through Figure6.pdf: unchanged original figure bytes, checked against frozen Git blob identities.
- Author-only receipt and rendered page previews outside the eight review PDFs. Exact source revision, source/PDF hashes, line-by-line extracted text checks, supplementary text/cell checks, and limited identifier screening are recorded.

The author-side receipt and workflow artifact URL may identify the repository. Do not send those to anonymous reviewers. Only the eight PDFs are the candidate review files. The output is not a journal-ready approved submission.

## Remaining gates

Human visual QA, publisher-level reference metadata review, comprehensive raw-data/code archive, rights and creator approval, anonymous reviewer access and all-author signoff remain open. The export receipt always sets submission_ready=false. AmNat Major Article remains first; JEB Research Article remains the sequential fallback. No new simulations or changes to R2 HOLD.
