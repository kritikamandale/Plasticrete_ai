"""CPU inference for the exported linear, batch-normalization, ReLU and dropout layers."""

import numpy as np


class NumpyDNN:
    def __init__(self, path, passes):
        with np.load(path) as data:
            self.layers = [(data[f"w{i}"], data[f"b{i}"]) for i in range(int(data["layers"]))]
            self.dropout = float(data["dropout"])
        self.passes = passes

    def _forward(self, X, rng=None):
        hidden = np.nan_to_num(X, nan=0.0).astype(np.float32)
        for weight, bias in self.layers[:-1]:
            hidden = np.maximum(hidden @ weight.T + bias, 0)
            if rng is not None and self.dropout:
                hidden *= (rng.random(hidden.shape) >= self.dropout) / (1 - self.dropout)
        weight, bias = self.layers[-1]
        return hidden @ weight.T + bias

    def predict(self, X):
        return self._forward(X)

    def predict_mc_dropout(self, X):
        samples = np.broadcast_to(X, (self.passes, *X.shape))
        outputs = self._forward(samples, np.random.default_rng())
        return outputs.mean(axis=0), outputs.std(axis=0)
