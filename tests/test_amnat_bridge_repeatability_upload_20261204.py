"""Pure arithmetic tests; no original-data or biological execution."""
import numpy as np
import pytest

from scripts.audit_amnat_bridge_repeatability_upload_20261204 import point_estimates, verify_pins


def test_frozen_original_reader_and_reference_pins():
    verify_pins()


def test_balanced_additive_components_and_split_half():
    history = np.array([-1., 1.])[:, None, None]
    start = np.array([-.5, .5])[None, :, None]
    repeat = np.array([-.1, .1])[None, None, :]
    y = history + start + repeat
    report = point_estimates(y)
    v = report["variance_components_method_of_moments"]
    assert v["demographic_residual"] == pytest.approx(.02)
    assert v["history_by_start"] == pytest.approx(-.01)
    assert v["history"] == pytest.approx(2.)
    assert v["history_by_start_nonnegative"] == 0
    assert report["single_trajectory_structured_icc"] == pytest.approx(2/2.02)
    assert report["eight_repeat_mean_reliability"] == pytest.approx(2/2.01)
    assert report["split_half_history_mean_correlation"] == pytest.approx(1.)


def test_incomplete_and_nonfinite_inputs_refused():
    with pytest.raises(ValueError, match="finite"):
        point_estimates(np.array([np.nan]))
    with pytest.raises(ValueError, match="even"):
        point_estimates(np.ones((2, 2, 3)))
    with pytest.raises(ValueError, match="Undefined variance"):
        point_estimates(np.zeros((2, 2, 2)))
