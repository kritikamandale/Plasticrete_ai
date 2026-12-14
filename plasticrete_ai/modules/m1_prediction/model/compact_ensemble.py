"""Load build-verified serving artifacts while reusing the ensemble's prediction rules."""

import json

import numpy as np

from modules.m1_prediction.model.ensemble import PlastiCreteEnsemble
from modules.m1_prediction.model.numpy_dnn import NumpyDNN
from modules.m1_prediction.model.xgboost_model import XGBoostMultiOutput
from modules.m1_prediction.utils.preprocessor import Preprocessor
from modules.m1_prediction.utils.schema import TARGET_COLUMNS
from modules.shared.mapped_forest import MappedForest


class PermutationExplainer:
    """Estimate Shapley values in original units against the scaled-feature origin."""

    def __init__(self, ensemble):
        self.ensemble = ensemble

    def explain_all_targets(self, X):
        sample = X[0]
        count = len(sample)
        rng = np.random.default_rng(42)
        contributions = np.zeros((count, len(TARGET_COLUMNS)))
        for _ in range(4):
            order = rng.permutation(count)
            for indices in (order, order[::-1]):
                path = np.zeros((count + 1, count))
                for step, feature in enumerate(indices, start=1):
                    path[step:, feature] = sample[feature]
                means, _, _ = self.ensemble.predict_batch(path)
                contributions[indices] += np.diff(means, axis=0)
        names = self.ensemble.preprocessor.feature_names
        return {target: dict(zip(names, contributions[:, i] / 8))
                for i, target in enumerate(TARGET_COLUMNS)}


def load(model_dir, config):
    compact = model_dir / "compact"
    ensemble = PlastiCreteEnsemble(
        XGBoostMultiOutput.load(model_dir / "xgboost", config),
        MappedForest(compact),
        NumpyDNN(compact / "dnn.npz", config["dnn"]["mc_dropout"]["n_forward_passes"]),
        Preprocessor.load(model_dir / "preprocessor"), config)
    ensemble.weights = json.loads((model_dir / "ensemble_weights.json").read_text())
    ensemble.set_shap_explainer(PermutationExplainer(ensemble))
    return ensemble
