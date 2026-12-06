"""Render the separately versioned 2026-12-06 AmNat editorial review candidate.

Read only committed inputs and frozen figures; no biological simulation or submission.
"""
from scripts import build_chapter2_amnat_review_export_20261201 as frozen

ORIGINAL = "docs/CHAPTER2_AMNAT_MAJOR_ARTICLE_DRAFT_20261117.md"
EDITORIAL = "docs/CHAPTER2_AMNAT_MAJOR_ARTICLE_EDITORIAL_20261206.md"
ORIGINAL_BLOB = "1d165ddfabd0bc0b00b987cc03004a5ac9da67d2"
EDITORIAL_BLOB = "6f3b818daad98ff55bf3310003aef4a18851266d"

def main():
    old, new = frozen.committed(ORIGINAL), frozen.committed(EDITORIAL)
    if frozen.blob_sha1(old) != ORIGINAL_BLOB or frozen.blob_sha1(new) != EDITORIAL_BLOB:
        raise ValueError("Unexpected editorial source identity")
    before, after = old.decode("utf-8"), new.decode("utf-8")
    if before.split("## Literature Cited", 1)[0] != after.split("## Literature Cited", 1)[0]:
        raise ValueError("Scientific manuscript body changed")
    old_lines, new_lines = before.splitlines(), after.splitlines()
    if len(old_lines) != len(new_lines):
        raise ValueError("Line inventory changed")
    actual = [(a, b) for a, b in zip(old_lines, new_lines) if a != b]
    expected = [
        ("Busch, J.W. et al. (2022). Pollinator loss causes rapid adaptive evolution of selfing and dramatically reduces genome-wide genetic variability. *Evolution*, 76, 2130–2144. https://doi.org/10.1111/evo.14572", "Busch, J.W., Bodbyl-Roels, S., Tusuubira, S. & Kelly, J.K. (2022). Pollinator loss causes rapid adaptive evolution of selfing and dramatically reduces genome-wide genetic variability. *Evolution*, 76, 2130–2144. https://doi.org/10.1111/evo.14572"),
        ("Grossenbacher, D.L. et al. (2017). Self-compatibility is over-represented on islands. *New Phytologist*, 215, 469–478. https://doi.org/10.1111/nph.14534", "Grossenbacher, D.L., Brandvain, Y., Auld, J.R., Burd, M., Cheptou, P.-O., Conner, J.K., Grant, A.G., Hovick, S.M., Pannell, J.R., Pauw, A., Petanidou, T., Randle, A.M., Rubio de Casas, R., Vamosi, J., Winn, A., Igic, B., Busch, J.W., Kalisz, S. & Goldberg, E.E. (2017). Self-compatibility is over-represented on islands. *New Phytologist*, 215, 469–478. https://doi.org/10.1111/nph.14534"),
        ("Moir, M. et al. (2025). A test of the Grant–Stebbins pollinator-shift model of floral evolution. *New Phytologist*, 245, 2322–2335. https://doi.org/10.1111/nph.20373", "Moir, M., Butler, H., Peter, C., Dold, T. & Newman, E. (2025). A test of the Grant–Stebbins pollinator-shift model of floral evolution. *New Phytologist*, 245, 2322–2335. https://doi.org/10.1111/nph.20373"),
        ("Xu, K. (2023). Population rescue through an increase in the selfing rate under pollen limitation: plasticity versus evolution. *The American Naturalist*, 202. https://doi.org/10.1086/725425", "Xu, K. (2023). Population rescue through an increase in the selfing rate under pollen limitation: plasticity versus evolution. *The American Naturalist*, 202, 337–350. https://doi.org/10.1086/725425"),
    ]
    if actual != expected:
        raise ValueError("Changes outside four approved bibliography completions")
    frozen.ARTICLE = EDITORIAL
    frozen.main()

if __name__ == "__main__":
    main()
