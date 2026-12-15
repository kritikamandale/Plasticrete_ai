<div align="center">

# PlastiCrete AI

### Explainable ML Platform for Plastic-Concrete Prediction and Sustainable Mix Design

*Predicts seven concrete properties with 90% intervals, searches mixes, gates each product against its own Indian Standard, and logs every prediction in a batch passport.*

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB.svg?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.0%2B-3178C6.svg?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Optuna](https://img.shields.io/badge/Optuna-TPE-2962FF.svg)](https://optuna.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-DNN-EE4C2C.svg?logo=pytorch&logoColor=white)](https://pytorch.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

[API Documentation (local)](http://localhost:8000/docs) • [Modules](#modules) • [Results](#results-random-split) • [Dataset and leakage](#dataset-composition-and-data-leakage-notes) • [Quick Start](#quick-start)

</div>

---

## Summary

PlastiCrete AI is a studio for screening plastic-aggregate concrete mixes. It does not replace laboratory testing.

1. **Predicts seven properties** with a weighted ensemble of XGBoost, Random Forest and a deep neural network, with a 90% prediction interval.
2. **Searches mixes** with Optuna (TPE, 80 trials) calling that same ensemble. Cost, carbon and plastic diversion come from one bill of materials.
3. **Gates each product** against its own standard (IS 15658, IS 2185, IS 456) using the conservative end of the interval. Structural concrete is never approved; it is referred for laboratory verification only.
4. **Retrieves nearby literature mixes** from a FAISS index. A match is not a certificate.
5. **Writes a batch passport and PDF** with the recipe, prediction, interval, carbon data and a QR code. A later cube measurement can be appended. It does not influence the model or the gate.

All metrics below are **random-split (in-distribution) results** and may be optimistic. See [Dataset composition and data-leakage notes](#dataset-composition-and-data-leakage-notes).

---

## Modules

```mermaid
flowchart TD
    M0["Mix design (8 variables)"] --> M1["M1: Property predictor<br/>XGBoost + RF + DNN<br/>SHAP, 90% interval"]
    M1 --> M2["M2: Search<br/>M1 called by Optuna (TPE)"]
    M1 --> M3["M3: Use-class gate and score"]
    M3 --> M4["M4: Recommender and retrieval<br/>RF + FAISS"]
    M4 --> M5["M5: Passport<br/>prediction + cube, PDF and QR"]
    BOM["One bill of materials<br/>cost, carbon, plastic diversion"] --> M2
    BOM --> M3
    BOM --> M4
    BOM --> M5
```

| Module | Technology | Function |
|---|---|---|
| **M1 Prediction** | XGBoost, Random Forest, PyTorch DNN, SHAP | Predicts 7 properties from 8 mix variables. The 90% interval combines inter-tree variance of the forest with Monte Carlo dropout (T = 50). SHAP explains live predictions. |
| **M2 Search** | Optuna TPE (fixed seed, 80 trials) | Maximises plastic diversion and compressive strength, minimises cost and carbon. Returns the chosen mix and up to three optimisation points. |
| **M3 Gate and score** | IS 15658, IS 2185 Pt. 1, IS 456 rules | Approves, refers or refuses each product class; computes a ranking score S (never used for approval) and shows green building credits against S. |
| **M4 Recommender** | Random Forest, FAISS FlatL2 | Maps inputs and predicted properties to 12 uses; retrieves the closest of 18 literature base recipes. |
| **M5 Passport** | SQLite, ReportLab | Stores recipe, mean prediction, 90% interval, moulding date and model version; accepts 7 and 28 day cube results; produces a PDF with QR code. |

---

## Mix Inputs and Predicted Properties

### 8 input variables (ranges enforced by the API)

| Variable | Range or classes |
|---|---|
| Type of plastic | PET, HDPE, LDPE, PVC, PP, Mixed |
| Replacement ratio | 0–40% (by volume of sand) |
| Particle size | 0.5–20 mm |
| Water-cement ratio | 0.35–0.65 |
| Additive | None, fly ash, silica fume, fibres |
| Additive amount | 0–30% |
| Curing temperature | 20–80 °C |
| Curing duration | 3–90 days |

Queries outside these ranges are rejected as out of range.

### 7 predicted properties

Compressive strength (0–90 MPa), flexural strength (0–15 MPa), split tensile strength (0–10 MPa), density (1200–2600 kg/m³), water absorption (0–25%), thermal conductivity (0.1–2.5 W/m·K), durability index (0–100).

---

## Results (random split)

Data: 3,030 rows, 70/15/15 split, seed 42 (train 2,120 / validation 455 / test 455). Compressive strength is scored on 455 test rows; the other six properties are scored on 282 test rows each (plastic rows only).

| Property | Test R² | XGB weight | RF weight | DNN weight |
|---|---:|---:|---:|---:|
| Compressive strength | **0.9104** (RMSE 5.60 MPa) | 0.395 | 0.384 | 0.220 |
| Flexural strength | 0.9435 | 0.347 | 0.343 | 0.310 |
| Split tensile strength | 0.9393 | 0.349 | 0.343 | 0.309 |
| Density | 0.8874 | 0.343 | 0.342 | 0.315 |
| Water absorption | 0.8928 | 0.351 | 0.338 | 0.311 |
| Thermal conductivity | 0.929 | 0.356 | 0.347 | 0.298 |
| Durability index | 0.9192 | 0.347 | 0.336 | 0.317 |

Ensemble weights are the cross-validated R² of each learner, normalised to sum to 1.

**Notes**
- The compressive R² of 0.91 mixes plain-concrete (UCI) and plastic-aggregate rows.
- SHAP on the XGBoost learner ranks the replacement-ratio × water-cement-ratio interaction, curing duration and water-cement ratio as the most influential inputs for compressive strength.
- An RMSE of 5.60 MPa is about 28% of the 20 MPa structural grade and 19% of the 30 MPa paver grade. The gate therefore uses the conservative end of the interval, not the mean.
- Results are the saved evaluation of stored model weights; models were not retrained for the paper.
- The 90% interval coverage on held-out data has not been reported.

### Recommender (rule reproduction only)

A Random Forest maps the 8 inputs and 7 predicted properties to 12 uses (cut-off 55 on a 0–100 score). Labels came from an older rule set; the gate (below) uses different rules and takes priority.

- 99.47% accuracy, **test macro-F1 0.74**, 5-fold cross-validated macro-F1 0.840 ± 0.086.
- 2,483 of 2,500 labels (99.32%) are hollow concrete block, so accuracy is not informative; macro-F1 is the better figure.
- These numbers show how closely the forest reproduces its labelling rules, not how well a built product conforms to a recommendation.

---

## Use-class Gate

A product class is approved only if every condition of its standard holds on the conservative side of the 90% interval (lower bound for strength and minimum density; upper bound for water absorption and maximum density).

| Category | Standard | Rule |
|---|---|---|
| Paver | IS 15658 | CS ≥ 30 MPa and absorption ≤ 6% |
| Hollow block | IS 2185 Pt. 1 | CS ≥ 3.5 MPa |
| Solid block | IS 2185 Pt. 1 | CS ≥ 5.0 MPa |
| Structural | IS 456, M20 | CS ≥ 20 MPa, density 1800–2500 kg/m³; **laboratory verification only** |

- Lower bound meets the grade: non-structural classes are permitted.
- Mean meets the grade but the interval straddles it, or no interval is available: one verification batch is recommended.
- Otherwise: refused. Structural concrete is never approved. Verification is not certification.

---

## Bill of Materials and Search

- Reference mix: IS 10262:2019 M20 (383 kg cement, 680 kg sand, 1210 kg coarse aggregate per m³), water-binder ratio 0.50 (191.5 kg water). Plastic is substituted volumetrically for sand.
- Baseline cost INR 5,222.15 per m³ (including INR 50 batching overhead); baseline carbon 365.71 kg CO₂e per m³. Prices and emission factors come from a single table dated 1 March 2026.
- Search objective (weighted sum): J = 0.40·s̃ + 0.30·c̃ + 0.20·ẽ + 0.10·d̃, with s̃ = CS/60, c̃ = 1 − min(Cost/5500, 1), ẽ = 1 − min(max(CO₂, 0)/380, 1), d̃ = min(Div/180, 1).
- The purchaser may specify plastic in stock, minimum strength, minimum plastic diversion and maximum cost.
- Ranking score: S = 30·n_c + 25·n_d + 20·n_r + 15·n_g, with each factor clipped to [0, 1]. n_c is the carbon saving relative to the baseline, n_d is plastic diversion normalised by 200 kg/m³, n_r is replacement normalised by 40%, and n_g is the share of product classes permitted or referred. S is for ranking only and never results in approval. IGBC, GRIHA and LEED credits are reported alongside S and do not enter its calculation.

---

## Dataset Composition and Data-Leakage Notes

### Composition (`plasticrete_ai/data/processed/master_dataset.csv`, 3,030 rows)

| Source group | Rows | `source_doi` value | Notes |
|---|---:|---|---|
| Plastic-aggregate rows | 2,000 | `PlastiCreteAI_M1_Final_2000` | Labelled `study_type=experimental` in the dataset. PET, HDPE, LDPE, PP, PVC (400 rows each). A single dataset-level identifier, not a paper DOI; per-row and per-study provenance is not recorded. |
| UCI conventional concrete (Yeh) | 1,030 | `10.1061/(ASCE)0899-1561(1998)10:1(52)` | `study_type=pretraining`; no plastic; compressive strength only. |
| **Total** | **3,030** | 2 source groups | 8 input features, 7 targets. |

**Target coverage:** compressive strength is present for all 3,030 rows. The other six targets exist only for plastic rows, so they are trained and evaluated on plastic rows alone.

No rows are labelled synthetic. The training configuration also names a rubberised-concrete table and a synthetic row generator; neither is part of the table behind the reported results.

Raw files: `data/raw/PlastiCreteAI_M1_Final_2000.csv` (2,000 rows) and `data/raw/uci_yeh_concrete.csv` (1,030 rows).

### Split strategy and leakage

Splits use `configs/m1_config.yaml` (`test_size=0.15`, `validation_size=0.15`, `random_seed=42`).

- **Grouped split (preferred):** with 3 or more source groups, `GroupShuffleSplit` on `source_doi` keeps each source in one partition.
- **Current case:** there are only 2 source groups and no per-study identifiers for the plastic rows. A grouped split would put an entire source in the test set, so the code falls back to a row-wise random split. Both groups appear in train, validation and test.
- **Leakage risk:** related or near-duplicate mixes from the same source can fall on both sides of the split. **The reported metrics are in-distribution results, may overestimate performance on unseen studies, and must not be read as paper-independent generalisation.**
- **Synthetic guard:** rows marked synthetic or CTGAN are moved to the training partition.
- **Planned work:** recover study-level identifiers, then report a grouped or leave-one-study-out evaluation next to the random split, plus a near-duplicate check between train and test rows.
- **Audit:** `python scripts/audit_split.py` (from `plasticrete_ai/`) replays the split and writes `reports/dataset_card.md` (row counts, group overlap, synthetic-row check). It does not retrain models.

---

## Preprocessing and Training (summary)

- Plastic and additive types are categorical; robust scaling; the 7 targets are standardised for training and converted back to engineering units.
- Missing values: 5-neighbour imputer fitted on the training section only. A row missing a target is dropped for that target only.
- 5-fold cross-validation inside the training section tunes XGBoost (100 Optuna trials, 1 hour maximum) and sets the ensemble weights.
- XGBoost: up to 1000 trees, depth 6, learning rate 0.05. Random Forest: 500 trees. DNN: hidden layers 256-128-64-32, ReLU, dropout 0.25, batch normalisation, Adam, pre-trained 100 epochs and fine-tuned 200 epochs.
- Training was run on Google Colab; the GPU model was not recorded.

---

## Quick Start

### Prerequisites
- Python 3.10+
- Node.js 18+ and npm
- Git (with Git LFS for model artifacts)

### 1. Clone
```bash
git clone https://github.com/kritikamandale/Plasticrete_ai.git
cd Plasticrete_ai
```

### 2. Backend (`plasticrete_ai`)
```bash
cd plasticrete_ai
python -m venv venv
# Windows: .\venv\Scripts\activate
# Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
uvicorn deployment.api.app:app --host 0.0.0.0 --port 8000 --reload
```
API: `http://localhost:8000` — interactive docs at `http://localhost:8000/docs`.

### 3. Frontend (`plasticrete_web`)
```bash
cd plasticrete_web
npm install
npm run dev
```
Open `http://localhost:5173`.

---

## REST API

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Service health |
| `GET` | `/schema` | Input bounds and categories |
| `POST` | `/predict` | 7 properties, 90% intervals, SHAP attributions |
| `POST` | `/optimize` | Optuna search on the M1 ensemble |
| `POST` | `/score` | Carbon, cost, plastic diversion and use-class gate |
| `POST` | `/recommend` | Use ranking and FAISS literature retrieval |
| `POST` | `/report/pdf` | Batch passport PDF with QR code |

### Example request
```bash
curl -X POST "http://localhost:8000/predict" \
  -H "Content-Type: application/json" \
  -d '{
    "plastic_type": "PET",
    "replacement_pct": 15.0,
    "particle_size_mm": 4.0,
    "wc_ratio": 0.45,
    "additive_type": "fly_ash",
    "additive_pct": 10.0,
    "curing_temp_c": 27.0,
    "curing_days": 28
  }'
```

---

## Repository Layout

```
Plasticrete_ai/
├── README.md
├── plasticrete_ai/                # Backend API and ML modules
│   ├── configs/                   # YAML hyperparameters and pipeline configuration
│   ├── data/
│   │   ├── raw/                   # UCI Yeh and PlastiCreteAI_M1_Final_2000 CSVs
│   │   ├── processed/             # master_dataset.csv and module training sets
│   │   ├── external/              # Mass-balance factors, use-class gates, costs
│   │   └── batches/               # SQLite batch passports and cube photos (gitignored)
│   ├── deployment/api/            # FastAPI app and Pydantic schemas
│   ├── docs/
│   ├── models/                    # m1 ensemble, m2, m3, m4 FAISS index
│   ├── modules/
│   │   ├── shared/                # Mass balance and use-class gate
│   │   ├── m1_prediction/         # Ensemble and SHAP
│   │   ├── m2_optimization/       # Optuna search on the M1 ensemble
│   │   ├── m3_sustainability/     # Carbon, cost and use-class gates
│   │   ├── m4_recommendation/     # RF classifier and FAISS retrieval
│   │   ├── m5_report/             # PDF generator
│   │   └── batch_passport/        # Predicted vs measured strength store
│   ├── notebooks/
│   ├── pipeline/
│   ├── scripts/                   # audit_split.py
│   └── requirements*.txt
└── plasticrete_web/               # React 19 + TypeScript + Vite + Tailwind studio
```

---

## Standards

- IS 456:2000 — plain and reinforced concrete (structural class: laboratory verification only)
- IS 2185 (Part 1) — concrete masonry units, hollow and solid blocks
- IS 15658:2006 — precast concrete paver blocks
- IS 10262:2019 — mix proportioning (reference mix)

---

## Limitations

- Metrics come from a random row-wise split and may be optimistic (see above).
- Plastic-row provenance is a single dataset-level identifier; study-level generalisation is untested.
- Six of seven properties are trained on plastic rows only (282 test rows each).
- The recommender reproduces rule-derived labels from a table dominated by one class.
- No plant cube data has been collected yet, so the gate and passport are not validated against real batches.

---

## License

MIT — see [LICENSE](LICENSE).
