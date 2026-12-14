"""Pack the deployed forests and neural network, checking equivalence before release."""

import json
import sys
from pathlib import Path

import joblib
import numpy as np

from modules.m1_prediction.utils.schema import TARGET_COLUMNS
from modules.shared.mapped_forest import MappedForest


def export_forest(path, forests, coverage=()):
    path.mkdir(parents=True, exist_ok=True)
    dtype = [("left", "<i4"), ("right", "<i4"), ("feature", "<i2"),
             ("missing_left", "?"), ("value", "<f8")]
    samples = np.random.default_rng(42).normal(size=(16, forests[0].n_features_in_))
    reference = []
    for index, forest in enumerate(forests):
        trees = [est.tree_ for est in forest.estimators_]
        sizes = [t.node_count for t in trees]
        roots = np.cumsum([0, *sizes[:-1]], dtype=np.int32)
        nodes = np.lib.format.open_memmap(path / f"nodes-{index}.npy", mode="w+",
                                          dtype=dtype, shape=(sum(sizes),))
        for start, tree in zip(roots, trees):
            out = nodes[start:start + tree.node_count]
            leaf = tree.children_left == -1
            out["left"] = np.where(leaf, -1, start + tree.children_left)
            out["right"] = np.where(leaf, -1, start + tree.children_right)
            out["feature"] = tree.feature
            out["missing_left"] = tree.missing_go_to_left
            out["value"] = np.where(leaf, tree.value[:, 0, 0], tree.threshold)
        nodes.flush()
        np.save(path / f"roots-{index}.npy", roots)
        reference.append(np.stack([est.predict(samples) for est in forest.estimators_]))
    (path / "forest.json").write_text(json.dumps(
        {"outputs": len(forests), "low_coverage_targets": list(coverage)}))
    means, deviations = MappedForest(path).predict_with_std(samples)
    np.testing.assert_allclose(means, np.column_stack([r.mean(axis=0) for r in reference]))
    np.testing.assert_allclose(deviations, np.column_stack([r.std(axis=0) for r in reference]), atol=1e-12)


def export_dnn(model_dir):
    from modules.m1_prediction.model.dnn_model import DNNModel
    from modules.m1_prediction.model.numpy_dnn import NumpyDNN

    original = DNNModel.load(model_dir / "dnn_model.pt")
    blocks = original.model.net
    weights = {}
    for i in range(0, len(blocks), 4):
        linear = blocks[i]
        weight = linear.weight.detach().cpu().numpy()
        bias = linear.bias.detach().cpu().numpy()
        if i + 1 < len(blocks):
            norm = blocks[i + 1]
            scale = (norm.weight.detach() / (norm.running_var + norm.eps).sqrt()).cpu().numpy()
            weight = weight * scale[:, None]
            bias = (bias - norm.running_mean.cpu().numpy()) * scale + norm.bias.detach().cpu().numpy()
        weights[f"w{i // 4}"] = weight
        weights[f"b{i // 4}"] = bias
    path = model_dir / "compact" / "dnn.npz"
    np.savez(path, **weights, layers=(len(blocks) + 3) // 4, dropout=blocks[3].p)
    samples = np.random.default_rng(42).normal(size=(32, blocks[0].in_features))
    np.testing.assert_allclose(NumpyDNN(path, 50).predict(samples), original.predict(samples),
                               atol=2e-5, rtol=2e-5)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    if sys.argv[2] == "m1":
        rf = joblib.load(root / "m1/random_forest/rf_models.joblib", mmap_mode="r")
        export_forest(root / "m1/compact", [rf["models"][t] for t in TARGET_COLUMNS],
                      rf["low_coverage_targets"])
        del rf
        export_dnn(root / "m1")
    elif sys.argv[2] == "m4":
        scores = joblib.load(root / "m4/m4_rf_score_regressor.pkl", mmap_mode="r")
        export_forest(root / "m4/compact", scores.estimators_)
    else:
        raise ValueError("Expected m1 or m4")
