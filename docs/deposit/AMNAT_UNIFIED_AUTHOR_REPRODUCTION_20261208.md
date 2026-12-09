# Chapter 2 — unified author-side reproduction guide (8 December 2026)

Four unchanged, previously executed source-only kits are packaged together. The
suite verifies their original wrapper/inner hashes, source members and historical
receipts. This is not a new simulation, full supplemental deposit or anonymous
reviewer archive. Original large/private input ZIPs remain external.

## Run without Git

Extract the suite into an empty directory. With Python 3.11 or 3.12, use:

    python -B run.py --check
    python -B run.py --plan

The plan records the exact external input sizes/hashes, previously executed versus
preflight-only routes, and the exact tested Python/package versions. Use **separate
virtual environments** for each of the four kits (the NumPy versions differ).
For example for Q1/repeatability, using Python 3.11.18:

    python -B run.py --requirements q1-repeatability > /tmp/amnat-q1-requirements.txt
    python3.11 -m venv /path/to/q1-env
    /path/to/q1-env/bin/python -m pip install -r /tmp/amnat-q1-requirements.txt
    python -B run.py --task q1-aggregate --python /path/to/q1-env/bin/python --input /path/to/q1-new-founder-registered-complete-readout.zip --out /path/to/new-q1-result

Choose a new output directory outside the suite and original data. The dispatcher
checks the exact tested runtime, extracts an unchanged source kit to a disposable
directory, calls only its read-only verifier, and retains its output/log and
SUITE_RECEIPT.json. Installation may use the network; the dispatcher does not
retrieve original data. No automatic all-task invocation or producer execution.

## Figure and evidence map

| Display | Task | Original evidence and scope |
| --- | --- | --- |
| 1 | compact | November saved onset and endpoint records, not annual genomes. Also includes the earlier 1,536 event-receipt audit. |
| 2 | evolution | Exact 50 original ZIPs in the 518,373,628-byte Actions wrapper; 12,544 stored cases; two original full summary JSONs and history bootstrap reproduced exactly. |
| 3 | q1-aggregate, compact; q1-raw | Four original 8x8 D matrices; 3/4 support, registered conjunction inconclusive. Common-cohort bridge is a distinct descriptive contrast. Raw 1,088-case route needs the exact private author backup; portable execution pending. |
| 4 | matched, compact | Four original matched endpoint/log ZIPs, 12,288 arms; all 456 numeric/discrete leaves matched. B8 known-source prediction uses a different cohort. Four-repeat endpoint equality does not prove deterministic evolution. |
| 5 | confirm160 (or confirm160-parts) | 33 exact Actions original ZIPs, 25,600 crossings, 153,600 snapshots. Registered G/S and descriptive joint states. Alternate eight-part storage adapter not yet executed; not the historical Release outer packaging or a full pedigree/RNG audit. |
| 6 | compact | Exact R5 original ZIP, two exact historical companion restorations and full historical table. Retained support is not segregating variation or actual recovery probability. |

The separate **bridge** task covers the historical 17-ZIP compact endpoint
archive (24,576 cases, 128 histories), not current AmNat Figure 3. The portable
source preflight passed; full execution on the privately saved original bundle
remains pending. No new historical permutation/bootstrap inference is asserted.
The **q1-preflight** task checks original source/design identity without raw inputs.

For Figure 2 choose Python 3.11.18 and the evolution environment. For compact
and confirm160 choose Python 3.12.16 and their respective environments.
Use --task with the exact input listed by --plan; --jobs applies only to confirm160.
The compact route requires the R5 original even when checking its other displays.

The original data inventory remains in MANIFEST.json; four execution receipts are
preserved unchanged. The suite deliberately includes no original private raw
archives, reconstructed raw audit files, release permission changes, or journal
submission. The verified historical output quantities and scientific verdicts
are unchanged. Independent validation of the saved author Library copies,
remaining supplementary dependencies, anonymous access, rights/licences and
author approval are separate outstanding gates.
