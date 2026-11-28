import numpy as np
import pytest

from tagatrend import evaluate
from tagatrend.models.baselines import BASELINES, decay_curve, naive


def windows(n=5, lookback=26):
    t = np.arange(lookback)
    peak = 0.5 ** (np.maximum(t - 10, 0) / 4)  # peaks at period 10, then halves every 4
    return np.tile(np.where(t < 10, t / 10, peak), (n, 1))


@pytest.mark.parametrize("name", sorted(BASELINES))
def test_every_baseline_returns_sorted_nonnegative_quantiles(name):
    out = BASELINES[name](windows(), 26, 12)
    assert out.shape == (5, 12, 3)
    assert (out >= 0).all() and (np.diff(out, axis=2) >= 0).all()


def test_naive_repeats_the_last_value():
    x = windows()
    assert np.allclose(naive(x, 26, 12)[..., 1], x[:, -1:])


def test_decay_curve_keeps_falling_after_a_peak():
    point = decay_curve(windows(), 26, 12)[0, :, 1]
    assert (np.diff(point) <= 1e-12).all() and point[-1] < point[0]


def test_scale_bands_widens_around_the_median():
    q = np.array([[[0.5, 1.0, 2.0]]])
    assert np.allclose(evaluate.scale_bands(q, 1.0), q)
    wide = evaluate.scale_bands(q, 2.0)
    assert wide[0, 0, 1] == pytest.approx(1.0)
    assert wide[0, 0, 0] < 0.5 and wide[0, 0, 2] > 2.0


def test_band_factor_reaches_the_target_coverage():
    rng = np.random.default_rng(0)
    n, h, lookback = 4000, 4, 3
    x = np.ones((n, lookback))
    truth = np.exp(rng.normal(0, 0.5, (n, h)))
    q = np.stack([np.full((n, h), np.exp(-0.2)), np.ones((n, h)), np.full((n, h), np.exp(0.2))], axis=2)
    factor = evaluate.band_factor(q, truth, x, lookback)
    b = evaluate.scale_bands(q, factor)
    coverage = ((truth >= b[..., 0]) & (truth <= b[..., 2])).mean()
    assert factor > 1.5 and abs(coverage - 0.8) < 0.03


def test_wave_siblings_are_held_out_together():
    assert evaluate.group_of("omsim") == evaluate.group_of("lodi")
    assert "sanaol" in evaluate.group_of("naol")
    assert evaluate.group_of("charot") == frozenset({"charot"})
