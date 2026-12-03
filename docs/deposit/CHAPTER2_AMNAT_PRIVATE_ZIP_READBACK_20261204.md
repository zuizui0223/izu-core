# Author-side private copy readback — 2026-12-04

The [pending inventory](chapter2_amnat_pending_private_zip_readback_20261204.json) pins 17 ZIP copies totalling 698,365,836 bytes. All have recorded successful private preservation; all 17 have matched re-materialized lengths. This is not a declaration of independent hash/CRC verification. It excludes the already verified Q1–Q4 copies and separately records missing original archives.

Materialize each listed copy into a new local folder with the exact manifest-relative folder layout. Preserve the copies and do not modify their contents. With Python 3.10 or later, run from the checkout containing this manifest:

```bash
python -m scripts.check_chapter2_amnat_private_zip_readback_20261204 \
  --root /path/to/local-preservation-root \
  --out /path/to/new-private-readback-receipt.json
```

The output must be a new filename outside the input root. The reader streams each original, checks its exact SHA-256 and length, reads immediate ZIP members for CRC, rejects duplicate members and unsafe symlink paths, then repeats the byte digest on the same open file. It reports missing or mismatched copies without extracting or altering them; any incomplete check returns a nonzero exit status.

Record the actual receipt before upgrading any preservation state. A successful check of these 17 copies does not recover the two missing historical bundles, authenticate eight separately missing R5 companions, demonstrate nested scientific replay, grant reviewer access, or authorize publication. No biological runs are performed. Synthetic ZIP fixtures validate the reader separately from actual data checks.
