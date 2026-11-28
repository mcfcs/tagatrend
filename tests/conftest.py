import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


# A daily lifecycle: flat near zero, a rise over `rise` days to 100, then a halving every `half` days.
def spike(start="2024-01-01", days=200, peak_day=60, rise=14, half=10, floor=1.0):
    index = pd.date_range(start, periods=days, freq="D")
    t = np.arange(days, dtype=float)
    up = 100 * np.clip((t - (peak_day - rise)) / rise, 0, 1)
    down = 100 * 0.5 ** ((t - peak_day) / half)
    values = np.where(t <= peak_day, up, down)
    return pd.Series(np.maximum(values, floor), index=index)


@pytest.fixture
def daily_spike():
    return spike()
