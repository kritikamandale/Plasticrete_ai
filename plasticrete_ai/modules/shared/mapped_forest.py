"""Inference from read-only, disk-backed regression trees exported at image build."""

import json
from pathlib import Path

import numpy as np


class MappedForest:
    def __init__(self, directory: Path):
        manifest = json.loads((directory / "forest.json").read_text())
        self.low_coverage_targets = manifest["low_coverage_targets"]
        self.groups = []
        for index in range(manifest["outputs"]):
            nodes = np.load(directory / f"nodes-{index}.npy", mmap_mode="r")
            roots = np.load(directory / f"roots-{index}.npy")
            self.groups.append((nodes, roots))

    def predict_with_std(self, X):
        # sklearn casts each input to float32 before testing its float64 thresholds.
        X = np.asarray(X, dtype=np.float32)
        means = np.empty((len(X), len(self.groups)))
        deviations = np.empty_like(means)
        for row, sample in enumerate(X):
            for col, (nodes, roots) in enumerate(self.groups):
                positions = roots.copy()
                active = np.arange(len(roots))
                while active.size:
                    current = nodes[positions[active]]
                    branch = current["left"] >= 0
                    active = active[branch]
                    split = current[branch]
                    values = sample[split["feature"]]
                    left = np.where(np.isnan(values), split["missing_left"], values <= split["value"])
                    positions[active] = np.where(left, split["left"], split["right"])
                leaves = nodes["value"][positions]
                means[row, col] = leaves.mean()
                deviations[row, col] = leaves.std()
        return means, deviations

    def predict(self, X):
        return self.predict_with_std(X)[0]
