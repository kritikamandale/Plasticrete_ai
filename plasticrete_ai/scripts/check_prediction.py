"""Exercise the deployed M1 artifacts before publishing the backend image."""

from math import isfinite
from pathlib import Path

import yaml

import modules.m1_prediction as m1
from modules.m1_prediction.utils.schema import TARGET_COLUMNS


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    config = yaml.safe_load((root / "configs/m1_config.yaml").read_text(encoding="utf-8"))
    m1.load_ensemble(str(root / "models/m1"), config)
    result = m1.predict(dict(plastic_type="PET", replacement_pct=15, particle_size_mm=4,
                             wc_ratio=0.45, additive_type="fly_ash", additive_pct=10,
                             curing_temp_c=27, curing_days=28))
    for target in TARGET_COLUMNS:
        value = getattr(result, target)
        if value is None or not isfinite(value):
            raise ValueError(f"Invalid prediction for {target}: {value}")
    print("Verified all seven PET mix predictions")


if __name__ == "__main__":
    main()
