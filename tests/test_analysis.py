import pandas as pd

from conftest import spike
from tagatrend import analysis


def test_lifecycle_measures_a_known_spike(daily_spike):
    cycle = analysis.lifecycle(daily_spike, "daily")
    assert cycle["peak_date"] == "2024-03-01"  # day 60 (2024 is a leap year)
    assert 8 <= cycle["half_life_days"] <= 13  # the curve halves every 10 days
    assert 10 <= cycle["rise_days"] <= 16
    assert analysis.shape(cycle) == "Wave"


def test_shape_classes():
    assert analysis.shape({"half_life_days": 3}) == "Flash"
    assert analysis.shape({"half_life_days": 30}) == "Wave"
    assert analysis.shape({"half_life_days": 90}) == "Slow burn"
    assert analysis.shape(None) == "Unresolved"


def test_phase_reads_the_end_of_the_series():
    gone = spike(days=200, peak_day=40, half=5, floor=0)
    end = f"{gone.index[-1]:%Y-%m-%d}"
    assert analysis.phase({"daily": gone}, end)["phase"] == "Dormant"
    fresh = spike(days=70, peak_day=65, rise=20, half=30)
    assert analysis.phase({"daily": fresh}, f"{fresh.index[-1]:%Y-%m-%d}")["phase"] == "Peaking"
    assert analysis.phase({"daily": gone}, "2030-01-01")["phase"] == "No signal"


def test_resurgences_find_a_second_wave():
    monthly = pd.Series(2.0, index=pd.date_range("2015-01-01", periods=60, freq="MS"))
    monthly.iloc[10] = 100
    monthly.iloc[40] = 45
    waves = analysis.resurgences(monthly)
    assert [w["date"] for w in waves] == ["2015-11-01", "2018-05-01"]
