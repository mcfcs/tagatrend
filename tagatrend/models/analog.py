"""Analog forecasting: find the most similar moments in other terms' lifecycles and copy what
happened next. No training, so it shows how much of the learned models' skill is just
"trends that looked like this went on to do that".
"""
import numpy as np
import torch

from .global_models import from_log, require_cuda, to_log


class AnalogKNN:
    name = "Analog (k-NN)"

    def __init__(self, horizon, lookback, k=50):
        self.horizon, self.lookback, self.k = horizon, lookback, k
        self.device = require_cuda()

    # Library: every origin of the training terms (validation rows too; nothing is tuned on them).
    # Each entry is its window in log space and the log-change that followed from its last value.
    def fit(self, x_train, y_train, x_val, y_val):
        x = np.concatenate([x_train, x_val])
        y = np.concatenate([y_train, y_val])
        keep = np.isfinite(y).any(axis=1)
        x, y = x[keep], y[keep]
        window = to_log(x[:, :self.lookback])
        change = to_log(y) - window[:, -1:]
        self.library = torch.tensor(window, device=self.device)
        self.changes = torch.tensor(change, device=self.device)
        return self

    # q10/q50/q90 of the k nearest analogs' log-changes, applied to each row's last value.
    def predict(self, x, batch=2048):
        window = to_log(x[:, :self.lookback])
        out = []
        for start in range(0, len(x), batch):
            query = torch.tensor(window[start:start + batch], device=self.device)
            nearest = torch.cdist(query, self.library).topk(self.k, largest=False).indices
            changes = self.changes[nearest]  # (rows, k, horizon)
            q = torch.nanquantile(changes, torch.tensor([0.1, 0.5, 0.9], device=self.device), dim=1)
            out.append(q.permute(1, 2, 0).cpu().numpy())
        change = np.nan_to_num(np.concatenate(out))
        levels = from_log(window[:, -1][:, None, None] + change)
        return np.sort(np.clip(levels, 0, None), axis=2)
