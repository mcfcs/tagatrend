import numpy as np
import pandas as pd
import pytest

from tagatrend import series as S


def test_plan_windows_cover_the_range_with_overlap():
    windows = S.plan_windows("2020-01-01", "2021-06-30", "daily")
    assert windows[0][0] == pd.Timestamp("2020-01-01")
    assert windows[-1][1] == pd.Timestamp("2021-06-30")
    for (a0, a1), (b0, b1) in zip(windows, windows[1:]):
        assert b0 < a1, "consecutive windows must overlap"
    lengths = {(b - a).days + 1 for a, b in windows}
    assert lengths == {S.WINDOW_DAYS["daily"]}, "every window keeps full length, the last one too"


def test_clean_pull_drops_partial_rows_and_masks_dropouts():
    index = pd.date_range("2024-01-01", periods=10, freq="D").strftime("%Y-%m-%d")
    frame = pd.DataFrame({"Term": ["40", "42", "45", "50", "48", "0", "47", "<1", "44", "43"],
                          "isPartial": [False] * 9 + [True]}, index=index)
    series, masked = S.clean_pull(frame)
    assert len(series) == 9  # the partial last row is gone
    assert masked == 1 and np.isnan(series.iloc[5])  # a lone 0 after a busy week is a dropout
    assert series.iloc[7] == 0.5  # "<1" reads as half a point


def test_stitch_aligns_windows_on_their_overlap():
    index = pd.date_range("2024-01-01", periods=20, freq="D")
    truth = pd.Series(np.linspace(10, 50, 20), index=index)
    first = truth.iloc[:12] * (100 / truth.iloc[:12].max())
    second = truth.iloc[6:] * (100 / truth.iloc[6:].max())  # Google rescales each window to 100
    combined = S.stitch([first, second])
    assert combined.max() == pytest.approx(100)
    np.testing.assert_allclose(combined, 100 * truth / truth.max(), rtol=1e-9)


def test_stitch_refuses_windows_without_shared_signal():
    a = pd.Series([0.0] * 10, index=pd.date_range("2024-01-01", periods=10))
    b = pd.Series([5.0] * 10, index=pd.date_range("2024-01-05", periods=10))
    with pytest.raises(ValueError):
        S.stitch([a, b])


def test_too_sparse_flags_a_lone_sample():
    lone = pd.Series(0.0, index=pd.date_range("2024-01-01", periods=60))
    lone.iloc[30] = 100
    assert S.too_sparse(lone, "daily")
    assert not S.too_sparse(lone.rolling(9, center=True, min_periods=1).max(), "daily")


def test_peak_month_skips_a_noise_month_far_from_the_researched_year():
    monthly = pd.Series(1.0, index=pd.date_range("2004-01-01", "2020-12-01", freq="MS"))
    monthly["2005-03-01"] = 100  # a low-volume noise month
    monthly["2017-08-01"] = 60
    assert S.peak_month(monthly, 2017) == pd.Timestamp("2017-08-01")
    assert S.peak_month(monthly) == pd.Timestamp("2005-03-01")  # searched terms keep the raw maximum
