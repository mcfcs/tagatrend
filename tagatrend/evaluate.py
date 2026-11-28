"""Grouped leave-one-trend-out backtests: can we forecast a term we have never trained on?

For each held-out group, the global models train on every other term and forecast every origin
of the held-out term. That mirrors the real use: a new term appears, and only other terms'
lifecycles are available to learn from. Terms from the same wave are held out together so a
sibling (Lodi and Petmalu, Sana All and Naol) cannot leak the answer.
"""
import numpy as np
import pandas as pd

from .catalog import TRENDS
from .features import SETTINGS, make_origins, origin_histories
from .models import BASELINES, GlobalMLP, GlobalXGB
from .models.analog import AnalogKNN
from .models.global_models import from_log, to_log
from .series import read_series

WAVES = [{"lodi", "petmalu", "werpa", "omsim", "sakalam", "lods"}, {"sana_all", "naol", "sanaol"}]
ACTIVE_FLOOR = 0.1  # An origin is scored if its window or its future reaches 10% of the peak so far.
BAND_TARGET = 0.8  # The q10-q90 band should hold 80% of outcomes.


# Which terms are held out together with `slug`.
def group_of(slug):
    for wave in WAVES:
        if slug in wave:
            return frozenset(wave)
    return frozenset([slug])


# Every catalog term that has a processed series at this resolution, as origins.
def load_origins(freq, slugs=None):
    data = {}
    for entry in TRENDS:
        if slugs and entry["slug"] not in slugs:
            continue
        series = read_series(entry["slug"], freq)
        if series is None:
            continue
        origins = make_origins(series, freq)
        if origins is not None and len(origins["dates"]) >= 10:
            origins["series"] = series
            data[entry["slug"]] = origins
    return data


# Chronological train/validation split within each training term (last 20% validates).
# With with_index=True it also returns each validation row's scale and (term, position),
# so any model's stored forecasts can be lined up with the validation targets.
def pooled_split(data, slugs, with_index=False):
    parts = {"xt": [], "yt": [], "xv": [], "yv": [], "sv": [], "iv": []}
    for slug in slugs:
        x, y = data[slug]["x"], data[slug]["y"]
        cut = int(len(x) * 0.8)
        parts["xt"].append(x[:cut]); parts["yt"].append(y[:cut])
        parts["xv"].append(x[cut:]); parts["yv"].append(y[cut:])
        parts["sv"].append(data[slug]["scale"][cut:])
        parts["iv"].extend((slug, i) for i in range(cut, len(x)))
    arrays = [np.concatenate(parts[key]) for key in ("xt", "yt", "xv", "yv")]
    return (*arrays, np.concatenate(parts["sv"]), parts["iv"]) if with_index else arrays


# Ensemble weights from validation error: w ~ 1 / MAE^2 in index points, summing to 1.
# Uses only the training terms' validation rows, never the held-out term.
def ensemble_weights(val_predictions, y_val, scale_val):
    errors = {}
    for name, q in val_predictions.items():
        errors[name] = float(np.nanmean(np.abs(q[..., 1] - y_val) * scale_val[:, None]))
    inverse = {name: 1 / max(err, 1e-6) ** 2 for name, err in errors.items()}
    total = sum(inverse.values())
    return {name: value / total for name, value in inverse.items()}, errors


# Weighted mean of the models present in `predictions`, renormalised over them.
def weighted(predictions, weights):
    names = [n for n in weights if n in predictions]
    total = sum(weights[n] for n in names)
    return sum(predictions[n] * (weights[n] / total) for n in names)


# Rows that are scored: the window or the future reaches ACTIVE_FLOOR of the peak so far.
def active_rows(x, y, lookback):
    return (x[:, :lookback].max(axis=1) >= ACTIVE_FLOOR) | (np.nanmax(np.nan_to_num(y), axis=1) >= ACTIVE_FLOOR)


# Stretch (or shrink) each band around its median by `factor`, in log space so it stays positive.
def scale_bands(q, factor):
    logs = to_log(q)
    mid = logs[..., 1:2]
    return np.sort(np.clip(from_log(mid + factor * (logs - mid)), 0, None), axis=-1)


# The band factor that makes coverage closest to 80% on the scored rows of the given forecasts.
def band_factor(q, y, x, lookback):
    rows = active_rows(x, y, lookback)
    q, y = q[rows], y[rows]
    finite = np.isfinite(y)
    best, gap = 1.0, np.inf
    for factor in np.linspace(0.5, 4.0, 71):
        b = scale_bands(q, factor)
        coverage = ((y >= b[..., 0]) & (y <= b[..., 2]))[finite].mean()
        if abs(coverage - BAND_TARGET) < gap:
            best, gap = float(factor), abs(coverage - BAND_TARGET)
    return best


# Lifecycle phase of each origin relative to the term's eventual peak (scoring labels only).
def phase_labels(dates, series, freq):
    peak = series.idxmax()
    days = (dates - peak).days
    labels = np.where(days < 0, "Rise", np.where(days <= 14, "Peak", "Decay"))
    return labels


# Out-of-fold quantile forecasts for every model, plus TimesFM zero-shot if requested.
# The ensemble for each held-out group is weighted by validation error on the other terms.
def backtest(freq, use_timesfm=True, use_chronos=True, log=print):
    cfg = SETTINGS[freq]
    lookback, horizon = cfg["lookback"], cfg["horizon"]
    data = load_origins(freq)
    predictions = {slug: {} for slug in data}
    folds = []

    for slug, origins in data.items():
        for name, baseline in BASELINES.items():
            predictions[slug][name] = baseline(origins["x"], lookback, horizon)

    if use_timesfm:
        from .models.foundation import TimesFM
        foundation = TimesFM()
        for slug, origins in data.items():
            predictions[slug]["TimesFM"] = foundation.predict_histories(origin_histories(origins), horizon)
        log(f"[{freq}] TimesFM zero-shot done")
    if use_chronos:
        from .models.foundation import Chronos2
        chronos = Chronos2()
        for slug, origins in data.items():
            predictions[slug]["Chronos-2"] = chronos.predict_histories(origin_histories(origins), horizon)
        log(f"[{freq}] Chronos-2 zero-shot done")

    groups = sorted({group_of(slug) & set(data) for slug in data}, key=lambda g: sorted(g))
    for group in groups:
        train = [slug for slug in data if slug not in group]
        xt, yt, xv, yv, sv, iv = pooled_split(data, train, with_index=True)
        log(f"[{freq}] holding out {', '.join(sorted(group))}: {len(xt)} train origins")
        val = {}
        for model in (GlobalXGB(horizon, lookback), GlobalMLP(horizon, lookback)):
            model.fit(xt, yt, xv, yv)
            val[model.name] = model.predict(xv)
            for slug in group:
                predictions[slug][model.name] = model.predict(data[slug]["x"])
        analog = AnalogKNN(horizon, lookback).fit(xt, yt, xv, yv)
        for slug in group:
            predictions[slug][analog.name] = analog.predict(data[slug]["x"])
        if use_timesfm:
            val["TimesFM"] = np.stack([predictions[s]["TimesFM"][i] for s, i in iv])
        weights, errors = ensemble_weights(val, yv, sv)
        folds.append({"held_out": sorted(group), "weights": weights, "val_mae_index": errors})
        for slug in group:
            predictions[slug]["Ensemble"] = weighted(predictions[slug], weights)

    # Cross-conformal bands: each group's ensemble band is widened by the factor that gives 80%
    # coverage on every *other* group's held-out forecasts. Validation rows inside the training
    # terms are mostly quiet late tails, so they understate how wrong a forecast for a new term is.
    for fold, group in zip(folds, groups):
        others = [slug for slug in data if slug not in group]
        fold["band_factor"] = pooled_band_factor(data, predictions, others, lookback)
    for fold, group in zip(folds, groups):
        for slug in group:
            predictions[slug]["Ensemble"] = scale_bands(predictions[slug]["Ensemble"], fold["band_factor"])
    return data, predictions, folds


# One band factor from the held-out ensemble forecasts of `slugs` (before any widening).
def pooled_band_factor(data, predictions, slugs, lookback):
    q = np.concatenate([predictions[s]["Ensemble"] for s in slugs])
    y = np.concatenate([data[s]["y"] for s in slugs])
    x = np.concatenate([data[s]["x"] for s in slugs])
    return band_factor(q, y, x, lookback)


# Long table of absolute errors: one row per (term, origin, horizon, model).
# `error_pts` is in points of the peak so far; `error_index` is on the term's 0-100 scale.
def score(data, predictions, freq):
    frames = []
    horizon = SETTINGS[freq]["horizon"]
    for slug, origins in data.items():
        y, scale = origins["y"], origins["scale"]
        active = active_rows(origins["x"], y, SETTINGS[freq]["lookback"])
        phases = phase_labels(origins["dates"], origins["series"], freq)
        for name, q in predictions[slug].items():
            error = np.abs(q[..., 1] - y)
            covered = (y >= q[..., 0]) & (y <= q[..., 2])
            for h in range(horizon):
                finite = np.isfinite(y[:, h]) & active
                frames.append(pd.DataFrame({
                    "trend": slug, "model": name, "h": h + 1, "phase": phases[finite],
                    "origin": origins["dates"][finite],
                    "error_pts": 100 * error[finite, h],
                    "error_index": error[finite, h] * scale[finite],
                    "covered": covered[finite, h]}))
    return pd.concat(frames, ignore_index=True)


# Mean absolute error and skill against Naive, overall and by any grouping column.
# Skill uses index points (the term's own 0-100 scale), the unit the notebooks report;
# points of the peak so far over-weight early origins, where the scale is still tiny.
def summary(scores, by=()):
    by = list(by)
    table = scores.groupby(["model", *by]).agg(
        mae_index=("error_index", "mean"), mae_pts=("error_pts", "mean"),
        coverage_80=("covered", "mean"), n=("error_index", "size")).reset_index()
    naive = table.loc[table["model"] == "Naive", [*by, "mae_index"]].rename(columns={"mae_index": "naive"})
    table = table.merge(naive, on=by) if by else table.assign(naive=float(naive["naive"].iloc[0]))
    table["skill_pct"] = 100 * (1 - table["mae_index"] / table.pop("naive"))
    return table


# How sure are the skill numbers? Resample whole terms (siblings from one wave together) with
# replacement and recompute pooled skill, overall and per phase. Also compares pairs of models:
# the skill gap with its interval, and on how many terms the first model has the lower error.
def uncertainty(scores, reps=2000, seed=0, pairs=()):
    rng = np.random.default_rng(seed)
    trends = sorted(scores["trend"].unique())
    clusters = sorted({group_of(t) & set(trends) for t in trends}, key=lambda g: sorted(g))
    index = {t: i for i, t in enumerate(trends)}
    draws = np.zeros((reps, len(trends)))
    for r in range(reps):
        for c in rng.integers(0, len(clusters), len(clusters)):
            for t in clusters[c]:
                draws[r, index[t]] += 1

    def sums(frame):
        table = frame.pivot_table(index="model", columns="trend", values="error_index", aggfunc="sum")
        return table.reindex(columns=trends).fillna(0.0)

    rows, pair_rows = [], []
    for phase in ("All", "Rise", "Peak", "Decay"):
        frame = scores if phase == "All" else scores[scores["phase"] == phase]
        if frame.empty:
            continue
        table = sums(frame)
        naive = draws @ table.loc["Naive"].to_numpy()
        skill = {}
        for model in table.index:
            point = 100 * (1 - table.loc[model].sum() / table.loc["Naive"].sum())
            skill[model] = 100 * (1 - (draws @ table.loc[model].to_numpy()) / naive)
            low, high = np.nanpercentile(skill[model], [2.5, 97.5])
            rows.append({"model": model, "phase": phase, "skill_pct": point,
                         "ci_low": float(low), "ci_high": float(high)})
        if phase != "All":
            continue
        per_term = frame.groupby(["model", "trend"])["error_index"].mean().unstack()
        for model in table.index:
            term_skill = 100 * (1 - per_term.loc[model] / per_term.loc["Naive"])
            rows_all = [r for r in rows if r["model"] == model and r["phase"] == "All"][0]
            rows_all.update({"macro_mean": float(term_skill.mean()), "macro_median": float(term_skill.median()),
                             "terms_beating_naive": int((term_skill > 0).sum()), "terms": len(term_skill)})
        for a, b in pairs:
            if a not in table.index or b not in table.index:
                continue
            gap = skill[a] - skill[b]
            low, high = np.nanpercentile(gap, [2.5, 97.5])
            point = 100 * (table.loc[b].sum() - table.loc[a].sum()) / table.loc["Naive"].sum()
            pair_rows.append({"a": a, "b": b, "gap_pct": float(point), "ci_low": float(low), "ci_high": float(high),
                              "a_wins": int((per_term.loc[a] < per_term.loc[b]).sum()), "terms": len(trends)})
    return rows, pair_rows
