"""Source-only guards for the bounded editorial export."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_current_archive_disclosure_and_figure_policy():
    main = (ROOT / "docs/CHAPTER2_AMNAT_MAJOR_ARTICLE_DRAFT_20261117.md").read_text(encoding="utf-8")
    supp = (ROOT / "docs/CHAPTER2_AMNAT_SUPPLEMENT_SOURCE_TABLES_20261117.md").read_text(encoding="utf-8")
    guide = (ROOT / "docs/CHAPTER2_AMNAT_REVIEW_EXPORT_20261201.md").read_text(encoding="utf-8")
    exporter = (ROOT / "scripts/build_chapter2_amnat_review_export_20261201.py").read_text(encoding="utf-8")
    assert "rechecking all original trajectories after archive recovery reproduced these estimates" in main
    assert "No complete external deposit" in main
    assert "all 32 original shards and 1,088 paths were recovered and reverified" in supp
    assert "far-minus-near contrast were negative" in supp
    assert '"original_q1_trajectory_shards_unresolved": 0' in exporter
    assert '"original_q1_paths_reverified": 1088' in exporter
    assert "fresh_founder_4setting_inconclusive" in exporter
    assert "must not be uploaded as current review files" in guide
    assert '"six_figure_bytes_unchanged": True' in exporter
    assert '"submission_ready": False' in exporter
    assert '"new_biological_updates": 0' in exporter


def test_editorial_ci_only_uses_existing_test_matrix():
    import yaml
    ci = yaml.load((ROOT / ".github/workflows/ci.yml").read_text(), Loader=yaml.BaseLoader)
    assert set(ci["jobs"]) == {"tests", "q3-prepare", "q3-worker", "q3-collect"}
    steps = ci["jobs"]["tests"]["steps"]
    build = next(x for x in steps if x.get("name") == "Build current AmNat author-review PDFs")
    upload = next(x for x in steps if x.get("name") == "Retain AmNat author-review export")
    for x in (build, upload):
        assert "matrix.python-version == '3.11'" in x["if"]
        assert "github.event.pull_request.head.repo.full_name == github.repository" in x["if"]
        assert "startsWith(github.head_ref, 'paper/amnat-')" in x["if"]
    assert "scripts.build_chapter2_amnat_review_export_20261201" in build["run"]
    assert upload["uses"] == "actions/upload-artifact@v4"
    assert "submission/amnat/" not in build["run"]
