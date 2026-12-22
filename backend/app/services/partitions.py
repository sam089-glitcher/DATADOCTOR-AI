"""Generate row positions, keeping repeated timestamps or entity keys together."""
from collections import Counter
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold, GroupShuffleSplit, KFold, StratifiedKFold, TimeSeriesSplit, train_test_split


@dataclass
class Partitions:
    strategy: str
    key: pd.Series | None
    classification: bool
    folds: int
    seed: int

    def keys(self, frame):
        return self.key.loc[frame.index].to_numpy()

    def holdout(self, frame, labels, fraction):
        positions = np.arange(len(frame))
        if self.strategy == "random":
            return train_test_split(positions, test_size=fraction, random_state=self.seed,
                                    stratify=labels if self.classification else None)
        groups = self.keys(frame)
        if self.strategy == "group":
            return next(GroupShuffleSplit(n_splits=1, test_size=fraction, random_state=self.seed)
                        .split(frame, labels, groups))
        order = np.argsort(groups, kind="stable")
        cut = int(len(frame) * (1 - fraction))
        cut = np.searchsorted(groups[order], groups[order[cut]], side="left")
        if not cut:
            raise ValueError("Too few distinct times to form independent holdouts.")
        return order[:cut], order[cut:]

    def split(self, X, y, groups=None):
        # sklearn calls this again inside each training subset during nested tuning.
        if self.strategy == "time":
            values = self.keys(X)
            times, inverse = np.unique(values, return_inverse=True)
            cv = TimeSeriesSplit(min(len(times) - 1, self.folds))
            for train, valid in cv.split(times):
                yield np.flatnonzero(inverse <= train[-1]), np.flatnonzero(
                    (inverse >= valid[0]) & (inverse <= valid[-1]))
        elif self.strategy == "group":
            values = self.keys(X)
            yield from GroupKFold(min(self.folds, len(np.unique(values)))).split(X, y, values)
        elif self.classification:
            k = min(self.folds, min(Counter(y).values()))
            yield from StratifiedKFold(k, shuffle=True, random_state=self.seed).split(X, y)
        else:
            k = min(self.folds, max(2, len(X) // 10))
            yield from KFold(k, shuffle=True, random_state=self.seed).split(X, y)

    def get_n_splits(self, X, y, groups=None):
        return sum(1 for _ in self.split(X, y))


def partition_key(features, strategy, column):
    if strategy == "random":
        return None
    if column not in features or features[column].isna().any():
        raise ValueError("Choose a complete non-target column for partitioning.")
    key = features.pop(column)
    if strategy == "group":
        return key.astype(str)
    if strategy != "time" or pd.api.types.is_numeric_dtype(key):
        raise ValueError("Choose a date or timestamp with an explicit calendar representation.")
    parsed = pd.to_datetime(key, format="ISO8601", errors="coerce", utc=True)
    if parsed.isna().any():
        raise ValueError("The time column must contain valid ISO dates or timestamps.")
    return parsed.astype("int64")
