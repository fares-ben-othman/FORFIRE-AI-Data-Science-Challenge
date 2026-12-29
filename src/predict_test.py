"""Write the test predictions of the final model (the submission file).

Model: models/default/Huber (robust linear).joblib, trained by notebooks/model_comparison.ipynb
(StandardScaler -> HuberRegressor, epsilon 1.35, alpha 0) on the cleaned train file.
Input: data_cleaned/test.csv (identical to the organisers' test.csv, which is already clean).
Output: obs_id, fire_risk in the order of test.csv, clipped to [0, 1].

Usage (from the repository root):  python src/predict_test.py [output.csv]
"""
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "models" / "default" / "Huber (robust linear).joblib"
TEST = ROOT / "data_cleaned" / "test.csv"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "results_fares.csv"

NUMERIC = ["row", "col", "NDVI", "NDMI", "NBR", "altitude", "slope", "t2m_C", "RH", "wind_speed", "tp",
           "aspect_sin", "aspect_cos", "wind_dir_sin", "wind_dir_cos"]


def apply_feature_engineering(df):
    """Same transformations as notebooks/model_comparison.ipynb (decided in feature_engineering.ipynb)."""
    df = df.drop(columns=["latitude", "longitude"])                      # same information as row / col
    flat = df["slope"] == 0                                              # angles -> sin / cos (0 on flat terrain)
    df["aspect_sin"] = np.where(flat, 0.0, np.sin(np.radians(df["aspect"])))
    df["aspect_cos"] = np.where(flat, 0.0, np.cos(np.radians(df["aspect"])))
    df["wind_dir_sin"] = np.sin(np.radians(df["wind_dir"]))
    df["wind_dir_cos"] = np.cos(np.radians(df["wind_dir"]))
    return df


def design(df, dates):
    """Model input: the date as 15 indicator columns + the 15 numeric features."""
    return (pd.get_dummies(pd.Categorical(df["date"], categories=dates), prefix="date", dtype=float)
            .set_index(df.index).join(df[NUMERIC]))


def main():
    model = joblib.load(MODEL)
    test = apply_feature_engineering(pd.read_csv(TEST))
    dates = [c.removeprefix("date_") for c in model.feature_names_in_ if c.startswith("date_")]   # the 15 training dates
    X = design(test, dates)[list(model.feature_names_in_)]
    pred = np.clip(model.predict(X), 0, 1)
    pd.DataFrame({"obs_id": test["obs_id"], "fire_risk": pred}).to_csv(OUT, index=False)
    print(f"{len(pred):,} predictions written to {OUT} (range {pred.min():.4f}-{pred.max():.4f})")


if __name__ == "__main__":
    main()
