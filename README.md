# FORFIRE-AI Data Science Challenge — Team Firewatch 🏆 2nd Prize

Predicting a wildfire risk index for every pixel of a forest area from satellite, terrain and weather data.

**Team Firewatch** — Fares Ibn Othmen and Mohamed Aziz Kdaiem, École Nationale d'Ingénieurs de Sousse (ENISo), University of Sousse.
2nd Prize at the final of the [FORFIRE-AI Data Science Challenge](https://github.com/saracharrada/FORFIRE-AI-Challenge) (December 2026), part of the Interreg NEXT Italy–Tunisia programme, co-funded by the European Union.

<p align="center"><img src="docs/poster/poster_Firewatch.jpg" alt="Scientific poster of team Firewatch" width="600"></p>

> ⚠️ **The dataset is not included.** It was provided by the challenge organisers and is confidential.
> This repository contains only our code, documentation and deliverables, including the submitted predictions. Notebook outputs have been cleared for the same reason.

📄 **Deliverables:** [written report](docs/report/report_Firewatch.pdf) (French) · [scientific poster](docs/poster/poster_Firewatch.pdf) (French) · [pitch deck](docs/pitch/pitch_Firewatch.pptx) (English)

## The challenge

- **Goal:** predict `fire_risk`, a wildfire risk index between 0 and 1, for each pixel (10 m × 10 m) of the study area.
- **Inputs:** 16 variables from three open sources: vegetation indices from **Sentinel-2** (NDVI, NDMI, NBR), terrain from **SRTM** (altitude, slope, aspect) and weather from **ERA5** (temperature, humidity, wind, rain), over 15 dates in summer 2020.
- **Data:** 816,195 training rows, 99,899 validation rows, 99,899 test rows. Train and validation contained deliberate errors (missing values, duplicates, outliers, data-type errors). The test set contains only pixels never seen in training.
- **Metrics:** R² (main), RMSE, MAE.

## Our approach

1. **Data audit and cleaning**: duplicates removed; weather values restored exactly (one value per date for the whole area); altitude and slope restored from the same pixel on another date; missing NDVI/NDMI estimated with gradient boosting using neighbouring pixels and each pixel's own history.
2. **Exploratory analysis**: target distribution, daily risk level, correlations.
3. **Feature engineering**: latitude/longitude dropped (same information as row/col); directions (aspect, wind) encoded on a circle with sine and cosine; the date as one-hot columns.
4. **Evaluation by pixel**: 5-fold cross-validation grouped by pixel (`GroupKFold`), so that every score is measured on pixels the model has never seen, as in the real test. The validation file was kept aside for the final score and never used for tuning.
5. **Model selection**: 10 models compared, each tuned by grid search. A **robust Huber regression** came out on top.

## Results

Scores of the 10 models on the validation set (default settings; [`results/model_comparison_default.csv`](results/model_comparison_default.csv)):

| Model | CV R² (train) | Validation R² | Validation RMSE | Validation MAE |
|---|---|---|---|---|
| **Huber regression** | 0.99844 | **0.99979** | **0.00126** | **0.00019** |
| Lasso | 0.99845 | 0.99975 | 0.00137 | 0.00054 |
| Ridge | 0.99848 | 0.99975 | 0.00138 | 0.00059 |
| Linear regression | 0.99848 | 0.99975 | 0.00138 | 0.00059 |
| Neural network (MLP) | 0.99915 | 0.99963 | 0.00168 | 0.00085 |
| CatBoost | 0.99894 | 0.99932 | 0.00227 | 0.00081 |
| Random forest | 0.99869 | 0.99930 | 0.00231 | 0.00101 |
| XGBoost | 0.99888 | 0.99925 | 0.00240 | 0.00095 |
| LightGBM | 0.99885 | 0.99923 | 0.00242 | 0.00106 |
| KNN | 0.99484 | 0.99548 | 0.00588 | 0.00355 |

The remaining error comes only from the NDVI/NDMI values that had to be estimated during cleaning. On validation rows with no estimated value, the error is at machine precision. Tuned scores are in [`results/hyperparameter_tuning.csv`](results/hyperparameter_tuning.csv).

**Main lesson:** careful data preparation matters as much as the choice of model. The best model was not the most complex one, but the one that matched the data.

## Repository structure

```
├── notebooks/                          the full pipeline, in this order:
│   ├── 01_data_audit.ipynb             inspect the raw files, list every problem (read only)
│   ├── data_cleaning.ipynb             clean train and validation column by column → data_cleaned/
│   ├── eda.ipynb                       exploratory analysis of the cleaned data
│   ├── feature_engineering.ipynb       transformations, each one measured and validated
│   ├── modeling.ipynb                  baseline models and the evaluation protocol
│   ├── model_comparison.ipynb          10 models, same CV by pixel + validation
│   ├── hyperparameter_tuning.ipynb     grid search for each model
│   ├── huber_model.ipynb               the final model: weights, equation, charts
│   ├── validation_without_imputed_ndvi.ipynb   where the remaining error comes from
│   └── huber_zero_weights.ipynb        Huber with the unused features forced to 0
├── src/predict_test.py                 writes the submission file from the final model
├── submission/submission_Firewatch.csv the test predictions we submitted (obs_id, fire_risk)
├── models/default/                     the final Huber model (+ the OLS reference)
├── results/                            score tables (no predictions)
├── docs/
│   ├── PROJECT_LOG.md                  every result-affecting decision, in order
│   ├── DATA_DICTIONARY.md              description of every column
│   ├── report/report_Firewatch.pdf     the written report (French)
│   ├── poster/                         the scientific poster (French): PPTX, PDF, JPG
│   └── pitch/pitch_Firewatch.pptx      the 3-minute pitch deck (English)
├── template/                           the organisers' poster template
└── requirements.txt
```

## Reproduce

1. Install the dependencies (Python 3.12+):
   ```bash
   python -m venv my_env && source my_env/bin/activate
   pip install -r requirements.txt
   ```
2. Get the dataset from the challenge organisers and place `train.csv`, `validation.csv` and `test.csv` in `data/` (this folder is git-ignored).
3. Run the notebooks in the order above. `data_cleaning.ipynb` writes the cleaned files to `data_cleaned/`; the next notebooks check their SHA-256 fingerprints before using them.
4. Write the test predictions with the final model:
   ```bash
   python src/predict_test.py            # → results_fares.csv (obs_id, fire_risk), in test.csv order
   ```
   The output is identical, byte for byte, to `submission/submission_Firewatch.csv`.

## Acknowledgements

Thanks to the organisers and partners of the FORFIRE-AI challenge: ENISo, ISA Chott Mariem, Università degli Studi di Palermo, SEEDS and RoboCare, and to the members of the jury.
