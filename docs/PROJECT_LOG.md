# FORFIRE-AI — Project Log

History of every change that can affect the results (data, cleaning, features, models, parameters).
Newest entry at the bottom. Add details only when they're needed to reproduce the change.

## Setup

- Python 3.12.16 · numpy 2.5.4 · pandas 3.1.0 · scikit-learn 1.9.1 · scipy 1.18.1 · lightgbm 4.7.0 · xgboost 3.4.1 · catboost 1.2.10 · joblib 1.6.0 · pyarrow 26.0.0 (models from #024 on)
- Raw data in `data/` (never modified). Working copy in `data_cleaned/`.
- Raw SHA-256: train `9438239e…0e46` · validation `1f8c539b…cccc` · test `a72d504d…8c2b`

## History

### #001 · 2026-10-30 — Created `data_cleaned/`
- **Change:** `data_cleaned/` created as an exact copy of `data/` (checksums identical)
- **Why:** working folder for all data changes; `data/` stays raw
- **Result:** no change to the data yet

### #002 · 2026-11-03 — Cleaning: dropped `id_observation`
- **Change:** removed `id_observation` from train and validation (`data_cleaning.ipynb`, section 1)
- **Why:** README ⑤ parasite column; verified it is exactly the row counter 0…n-1, corr with target ≈ 0, absent from test
- **Result:** train 816,195 × 19 → 18, validation 99,899 × 19 → 18; no rows removed; columns now = test columns + `fire_risk`

### #003 · 2026-11-03 — Cleaning: dropped `_DUP` duplicate rows
- **Change:** removed the 16,003 train rows whose `obs_id` ends with `_DUP`; kept the original of each pair (`data_cleaning.ipynb`, section 2)
- **Why:** README ② duplicates; each `_DUP` is a second copy of an existing `(date, row, col)` with the same `fire_risk`, so it double-counts observations
- **Result:** train 816,195 → 800,192 rows; validation unchanged (no duplicates); all `obs_id` otherwise valid (format, dates, row/col ranges, consistency)
- **Details:** in ~1,200 pairs the injected noise was in the original, not the `_DUP` (NDVI 286, altitude 309, t2m_C 291, wind_speed 331, wind_dir 114 pairs differ); those values remain and must be fixed in their columns' steps

### #004 · 2026-11-03 — Cleaning: `latitude`, `longitude` checked — clean, no change
- **Change:** none; columns tested (`data_cleaning.ipynb`, section 3)
- **Why:** verify instead of assuming (no imperfection listed in the README)
- **Result:** float64, 0 NaN in train/validation/test; one position per pixel; exact linear agreement with `(row, col)` (max error ≈ 1.4e-05° ≈ 1.5 m, 0 rows off by > 1 pixel; 1 row = 10.03 m, 1 col = 9.99 m)

### #005 · 2026-11-03 — Cleaning: corrupted `NDVI` values → NaN
- **Change:** in train, NDVI set to NaN when |NDVI| > 1, or outside the clean range [-0.0926, 0.6424], or |NDVI − (2.512·NBR − 2.102·NDMI − 0.047)| > 0.4 (`data_cleaning.ipynb`, section 4)
- **Why:** README ③ outliers; train shows a uniform noise floor over [-1.5, 1.5], including inside the plausible range; clean range and NBR/NDMI relation taken from the test set (read only); 0 clean values in validation/test exceed residual 0.4
- **Result:** 6,248 values flagged (2,695 + 3,400 + 153); train NDVI NaN 23,773 → 30,021, to be imputed later; validation unchanged (1 borderline value 0.6436 kept, residual 0.13); train NDVI std 0.145 → 0.111 (validation 0.111, test 0.111)
- **Details:** relation fitted by least squares on test (`NDVI ~ NBR + NDMI`); ~1,750 corrupted values are undetectable and remain

### #006 · 2026-11-03 — Cleaning: `NDMI` checked — no outliers, NaN left for imputation
- **Change:** none; column tested (`data_cleaning.ipynb`, section 5)
- **Why:** README ① missing values; checked for outliers (including hidden ones) as for NDVI
- **Result:** no impossible values; residuals vs NBR identical in train, validation and test (std 0.026) → no injected noise; NaN train 24,005, validation 2,996, missing completely at random (same mean `fire_risk`, ~3 % per date); 923 train / 95 validation rows miss both NDVI and NDMI; imputation pending

### #007 · 2026-11-03 — Cleaning: `NBR` checked — clean, no change
- **Change:** none; column tested (`data_cleaning.ipynb`, section 6)
- **Why:** verify instead of assuming (no imperfection listed); NBR is the anchor for imputing NDVI and NDMI
- **Result:** 0 NaN in all files, no impossible values, residuals vs NDMI identical in train/validation/test (std 0.028), same distribution (mean 0.247, std 0.121)

### #008 · 2026-11-03 — Cleaning: `NDVI` and `NDMI` imputed (gradient boosting + neighbours + pixel history)
- **Change:** NaN filled in train (NDVI 30,021 incl. the 6,248 flagged in #005; NDMI 24,005) and validation (2,996 + 2,996) (`data_cleaning.ipynb`, section 7)
- **Why:** missing completely at random; method chosen by hide-and-impute tests grouped by pixel — best in every case on hidden pixels, validation, 5/5 CV folds and distribution vs test (mean, linear, neighbours-only, plain boosting and boosting + neighbours rejected)
- **Result:** 5-fold CV RMSE / R² — NDVI 0.025 / 0.95 (plain boosting 0.041 / 0.87), NDMI 0.010 / 0.99; imputed NDVI std 0.108 vs real 0.111; full columns match test (NDVI std 0.1112 / 0.1114 / 0.1108)
- **Details:** `HistGradientBoostingRegressor(max_iter=400, random_state=0)`, fitted on train rows with both values real; one model per case (NDVI ← NBR+NDMI, NDMI ← NBR+NDVI, both missing → NBR only for each); inputs = case inputs + row, col, day of year + neighbours (distance-weighted mean of the column over the 4 nearest real train pixels on the same date, own pixel excluded when learning; mean distance) + pixel history (same pixel's real value on its nearest other date of the same split, NBR change since then, gap in days); predictions clipped to the real train range; terrain not used yet

### #009 · 2026-11-04 — Cleaning: `altitude` outliers restored
- **Change:** in train, altitude > 49 m (8,002 values, all in [150, 300] m) replaced (`data_cleaning.ipynb`, section 8)
- **Why:** README ③ outliers; real altitudes stop at 48.95 m with an empty gap up to 150 m; altitude is constant per pixel (0 pixels with 2 clean values)
- **Result:** 7,764 copied from the same pixel's clean altitude on another date (exact); 141 set to the common value of 4 identical nearest clean pixels; 97 set to the distance-weighted mean of the 4 nearest clean pixels (neighbour accuracy on hidden pixels: RMSE 0.13 m); one altitude per pixel; train std 20.06 → 4.89 m (validation 4.91, test 4.90); validation unchanged
- **Details:** neighbours = 4 nearest train pixels with a clean altitude by (row, col) distance, weights 1/max(distance, 1); all at 1–1.41 px; weighted values rounded to 2 decimals; manual values considered and not used

### #010 · 2026-11-04 — Cleaning: missing `slope` values filled
- **Change:** NaN slopes filled in train (16,003) and validation (1,997) (`data_cleaning.ipynb`, section 9)
- **Why:** README ① missing values; no outliers; slope constant per pixel (0 pixels with 2 values); missing completely at random
- **Result:** train 15,476 / validation 1,919 copied from the same pixel's other dates in the same split (exact); train 267 / validation 37 set to the common value of 4 identical nearest clean train pixels; train 260 / validation 41 set to their distance-weighted mean (neighbour accuracy on hidden pixels: RMSE 0.40°); one slope per pixel; flat share / mean / std now train 53.2 % / 1.178° / 1.836°, validation 53.6 % / 1.164° / 1.800°, test 53.5 % / 1.163° / 1.843°
- **Details:** neighbours = 4 nearest train pixels with a known slope by (row, col) distance, weights 1/max(distance, 1), rounded to 4 decimals; aspect-aware variant tested (aspect `-0.0` = flat in 90 % of rows) and rejected (no gain)

### #011 · 2026-11-04 — Cleaning: `aspect` checked — clean; `+0.0` written as `-0.0`
- **Change:** 8 rows (train 5 rows / 2 pixels, validation 3 rows / 1 pixel) with aspect `+0.0` rewritten as `-0.0`; nothing else changed (`data_cleaning.ipynb`, section 10)
- **Why:** "exactly north" is written `-0.0` in test (and in 46,286 sloped train rows); harmonises the saved files with test's convention; the values are real (consistent per pixel), not errors
- **Result:** no numeric change (`-0.0 == 0.0`); aspect complete, one value per pixel, 0 flat pixels with a direction, same distribution as test (KS to test: train 0.0089, validation 0.0076); `360` kept (present in test too)
- **Details:** for feature engineering later — encode as sin/cos (makes 0° = 360°), set to 0 where slope = 0; optional northness/eastness and interaction with wind_dir

### #012 · 2026-11-04 — Cleaning: `t2m_C` missing values and outliers restored from the per-date reference
- **Change:** train — 39,606 NaN filled and 8,019 outliers (48–60 °C) replaced; validation — 4,994 NaN filled; each with the reference temperature of its date (`data_cleaning.ipynb`, section 11, Fix A then Fix B)
- **Why:** README ① and ③; **assumption: the temperature is the same for every pixel on a given date** — verified before fixing: (1) validation and test (clean) have exactly 1 distinct value per date on all 15 dates (~6,600 rows per date, pixels spread over the whole area); (2) in train 98.9–99.0 % of non-missing values per date are identical, the rest are all in 48–60 °C with nothing between 30.84 and 48 °C; (3) train's per-date reference equals validation's and test's value on all 15 dates; (4) source: ERA5 at 10:00 UTC on a ~30 km grid vs a ~6 × 13 km study area → one cell. Note: real temperature varies slightly over the area, but this dataset assigns one value per date; we restore the dataset's values (those test contains)
- **Result:** exact restoration (no estimation); train 47,625 rows changed, validation 4,994; exactly one value per date, identical to test's on all 15 dates; range 20.76–30.84 °C; all other rows unchanged
- **Details:** reference = most frequent value per date in train (not the mean, which outliers pull up: 21.12 vs 20.76 °C on 2020-05-05); outlier = any value different from its date's reference (stricter than a range threshold)

### #013 · 2026-11-04 — Cleaning: `RH` missing values restored from the per-date reference
- **Change:** NaN filled with the reference humidity of their date — train 40,009, validation 4,994 (`data_cleaning.ipynb`, section 12)
- **Why:** README ① missing values; same one-value-per-date property as `t2m_C` (#012), verified: exactly 1 value per date in train, validation and test; train's per-date reference identical to validation's and test's on all 15 dates; NaN missing completely at random
- **Result:** exact restoration; 0 outliers found (checked, not assumed); one value per date identical to test's (47.5–85.6 %); all other rows unchanged

### #014 · 2026-11-04 — Cleaning: `wind_speed` missing values and outliers restored from the per-date reference
- **Change:** train — 31,704 NaN filled and 7,983 outliers (35.00–59.99 m/s) replaced; validation — 3,995 NaN filled; each with the reference wind speed of its date (`data_cleaning.ipynb`, section 13, Fix A then Fix B)
- **Why:** README ① and ③; same one-value-per-date property as `t2m_C` (#012), verified: exactly 1 value per date in validation and test; 98.9–99.1 % of train's non-missing values per date identical; train's reference identical to validation's and test's on all 15 dates; empty gap between 9.56 and 35 m/s; errors random (within-date `fire_risk` difference of outlier rows +0.0005, the raw 0.003 gap is due to the date mix)
- **Result:** exact restoration; train 39,687 rows changed, validation 3,995; one value per date identical to test's (0.83–9.56 m/s); all other rows unchanged

### #015 · 2026-11-04 — Cleaning: `wind_dir` data-type error fixed, bad cells restored from the per-date reference
- **Change:** train column converted from text to `float64` (like test); the 4,013 bad cells — 3,260 text tokens (`unknown` 839, `--` 821, `?` 818, `missing` 782) + 753 `N/A` (read as NaN by pandas) — filled with the reference direction of their date; validation unchanged (`data_cleaning.ipynb`, section 14, Fix A–C)
- **Why:** README ④ data-type errors; same one-value-per-date property as the other weather columns (#012): exactly 1 numeric value per date in all three files (train included), train's reference identical to validation's and test's on all 15 dates; 0 wrong numbers; bad cells spread evenly over dates
- **Result:** exact restoration of 4,013 rows; `float64`, no NaN; every repaired row equals its date's reference (checked per original token); 0 (date, direction) pairs absent from test; share of rows per direction within 0.11 points of test (validation: 0.19); every existing number unchanged

### #016 · 2026-11-04 — Cleaning: `tp` checked — clean, no change
- **Change:** none; column tested (`data_cleaning.ipynb`, section 15)
- **Why:** verify instead of assuming (no imperfection listed in the README)
- **Result:** `float64`, 0 NaN, 0 text, 0 negative values in train/validation/test; only values 0.0 and 0.1497; exactly one value per date, identical to test's on all 15 dates; 0.1497 only on 2020-07-19 (6.66 % / 6.71 % / 6.66 % of rows = 1 date in 15)
- **Details:** README discrepancy — "tp = 0 everywhere" is false (0.1497 on 2020-07-19 in all three files, kept as real data); no unit given (probably mm)

### #017 · 2026-11-04 — Cleaning: `fire_risk` (target) checked — clean, no change
- **Change:** none; column tested (`data_cleaning.ipynb`, section 16)
- **Why:** verify instead of assuming; test has no target, so train is compared with validation
- **Result:** `float64`, 0 NaN, 0 text, 0 values outside [0, 1] in train and validation; same distribution (KS 0.0045; per-date means within 0.0012); extreme low values (up to 14.7 std below the date mean) present in the same share in train and validation (|z| > 4: 1.313 % vs 1.316 %), ~80 % on very wet surfaces (NDMI > 0.6) → real
- **Details:** rule for the target — never filled or modified without strong evidence (missing targets would mean dropping rows, not imputing)

### #018 · 2026-11-04 — Cleaned data written to `data_cleaned/`
- **Change:** `data_cleaned/train.csv` and `data_cleaned/validation.csv` replaced by the cleaned data (they were raw copies since #001); `data_cleaned/test.csv` left as the untouched copy (`data_cleaning.ipynb`, section "Save the cleaned data")
- **Why:** cleaning of all columns complete (#002–#017); the cleaned data existed only in the notebook's memory
- **Result:** train 800,192 × 18, validation 99,899 × 18; same columns as test + `fire_risk`, same types as test; 0 NaN, no `_DUP`, no duplicated (date, row, col); files read back identical to the data in memory; test still byte-for-byte identical to `data/test.csv`
- **Details:** produced by Kernel → Restart & Run All (118 code cells, executed 1 → 118, 0 errors), `to_csv(index=False)`. SHA-256:
  - `train.csv` `71fef21ad374b91a4361580498920fc2f94f88443c478ff64096657b4ff3b57d`
  - `validation.csv` `74b4a03cb28899f4f8b3bbdf7ef27fd73ebdc41625e65aa9bb87bf51de4a2c29`
  - `test.csv` `a72d504d73d681b8bcbe80db08fad3119fe8c40ecc4475218f923b2e23028c2b` (unchanged)
  - record of estimated values (`*_estimated_values.csv`) not written yet

### #019 · 2026-11-05 — EDA of the cleaned data: findings
- **Change:** none to the data; analysis in `notebooks/eda.ipynb` (on the files of #018, fingerprints checked)
- **Why:** understand what drives `fire_risk` before features and models
- **Result:**
  - the **date** alone explains R² = 0.8925 (train) / **0.8903 (validation)** → baseline to beat; within a date the std is only 0.029 (11 % of the variance) — where models will differ; within-date distribution asymmetric (long tail down to −0.30: very wet surfaces)
  - day level driven by temperature (+0.89) and humidity (−0.87) across the 15 dates; wind's sign (−0.67) is confounded with humidity — weather effects can't be separated on 15 days
  - within a date: NDVI +0.46 (monotonic, strongest at low NDVI), NDMI −0.40 / NBR −0.23 but **non-linear** (Spearman ≈ 0: only very wet surfaces are much safer), slope +0.19 (monotonic), altitude and aspect weak (≤ 0.05)
  - **interaction**: the vegetation effect changes by date (NDVI corr 0.26 → 0.81); 2020-07-14, 08-08, 08-23 form a distinct regime (wider spread, NBR ≈ 0)
  - spatial structure: within-date risk corr **0.79 with the 4 nearest train pixels** on the same date (usable for test, must be built out-of-fold); corr 0.80 with the same pixel on other dates (**not usable**: test pixels never in train)
  - redundancies: lat/lon = row/col, NDMI–NBR 0.97, weather variables entangled; raw aspect meaningless (needs sin/cos)
  - train / validation / test features alike (KS ≤ 0.01), same 15 dates, **0 pixels shared train/test** → GroupKFold by pixel required
- **Details:** altitude looks coarse/filled in the west of the area (large uniform blocks) vs detailed in the east

### #020 · 2026-11-18 — Submission choice: `results_fares.csv` (Huber, default settings)
- **Change:** test predictions of `models/default/Huber (robust linear).joblib` (StandardScaler → HuberRegressor ε 1.35, α 0, 15 date indicators + 15 numeric features, trained on cleaned train) written to `results_fares.csv` (clipped to [0, 1]; clipping changed nothing, range 0.2007–0.7970) and chosen as the submission; to be copied unchanged to `submission_[NomEquipe].csv` once the team name is set
- **Why:** best model of the comparison; on the validation rows with real inputs it is exact to machine precision, and it is closer to the truth than teammate KD's submission (`results_kd.csv`, exact OLS on NDVI, NDMI, slope, t2m_C, RH)
- **Result:** validation (never used for tuning): R² 0.999792 / RMSE 0.00126 on all 99,899 rows (error only from imputed NDVI/NDMI); R² 1.000000 / RMSE 1.9e-05 without imputed NDVI/NDMI; RMSE 4.6e-12 without any estimated value; CV (GroupKFold by pixel) R² 0.99844. Comparison with KD on the same validation rows: KD's OLS RMSE ~1e-08 vs 4.6e-12 (real-input rows), R² 0.99940 vs 0.99979 (all rows); KD's own Huber (mean imputation) R² 0.9605 on all rows. On test the two files differ by at most 3.6e-08 (mean 7.1e-09) → same leaderboard score expected
- **Details:** `results_fares.csv` SHA-256 `b52fbd75d334b2e9bdf5ea16ff44582b01b49933c2aafd1c5fa890ab9ff9c27e`; `results_kd.csv` SHA-256 `f94172630c13073690372389c7386955258cccc8706bab99523a897d6f78a43e`; 99,899 rows, `obs_id` in `data/test.csv` order; comparison notebooks `compare_results_kd_vs_fares.ipynb`, `huber_zero_weights.ipynb` (models A/B: same predictions within 7e-11)

### #021 · 2026-11-05 — Features: dropped `latitude` / `longitude` (logged 2026-11-18)
- **Change:** `latitude` and `longitude` removed from the feature set, in memory only (`feature_engineering.ipynb`, section 1); files not modified
- **Why:** exact straight-line function of `row` / `col` (corr −0.998 / +1.000): same information twice
- **Result:** LightGBM reference model, GroupKFold-by-pixel CV R² 0.9988 → 0.9988, validation R² 0.9991 → 0.9992 (no loss)

### #022 · 2026-11-05 — Features: `aspect` and `wind_dir` → sin / cos (logged 2026-11-18)
- **Change:** `aspect` → `aspect_sin`, `aspect_cos` (both 0 where `slope` = 0: flat terrain has no direction); `wind_dir` → `wind_dir_sin`, `wind_dir_cos`; raw angles no longer used (`feature_engineering.ipynb`, section 2); same formula on train, validation, test, in memory only
- **Why:** an angle is circular (0° = 360°); as a raw number a model sees 359° and 1° as far apart
- **Result:** no measurable change (LightGBM CV R² 0.9988 / validation 0.9992; linear CV 0.9985 / validation 0.9998, raw vs sin/cos identical to 4 decimals)
- **Details:** feature set used by all models from #024 on — 15 numeric: `row, col, NDVI, NDMI, NBR, altitude, slope, t2m_C, RH, wind_speed, tp, aspect_sin, aspect_cos, wind_dir_sin, wind_dir_cos` + `date` as 15 indicator columns (30 inputs)

### #023 · 2026-11-05 — Finding: `fire_risk` is an exact linear formula of 5 features; corrects #019 (logged 2026-11-18)
- **Change:** none to the data; finding used for every model choice from here on
- **Why:** baselines showed residual 0 on validation rows with no estimated value
- **Result:** `fire_risk = c + w·features` with R² 1.000000000000 (RMSE 1.9e-15, machine precision) on the 93,932 validation rows with no estimated value. **Features used and exact weights** (least squares on those rows, 17 significant digits; only the first ~10–12 are meaningful):
  - intercept `0.22581581733288375`
  - `t2m_C` `0.019841269841072991` = **0.20 / (30.84 − 20.76)** = 0.019841269841269847 (exact)
  - `RH` `−0.0039370078740054229` = **−0.15 / (85.6 − 47.5)** = −0.0039370078740157488 (exact)
  - `slope` `0.0025204153644395712` = **0.05 / 19.838** = 0.0025204153644520617 (exact)
  - `NDVI` `0.31105819518712224` (no exact expression found)
  - `NDMI` `−0.26132036064409248` (no exact expression found)
  - **weight exactly 0:** `wind_speed`, `wind_dir`, `tp`, `NBR`, `altitude`, `aspect`, `row`, `col` (adding any of them: weight ≤ 5e-16, RMSE unchanged; removing any used feature raises RMSE to 0.0045–0.042)
- **Details:** corrects #019 — the NDMI "non-linearity", the vegetation × date "interaction" and the spatial correlation were marginal patterns produced by the correlated inputs; the formula has the same coefficients on every date and needs none of them. The 15 daily levels fit `c + 0.0198413·t2m_C − 0.0039370·RH` with residual ≤ 1.3e-7 (wind, rain: no effect). ~1,400 train rows untouched by cleaning are off the formula (hidden NDVI corruption); test's consistency rates match clean data → test is likely clean

### #024 · 2026-11-05 — Models: comparison of 10 models, default settings (logged 2026-11-18)
- **Change:** 10 models trained on cleaned train with the features of #022 (`model_comparison.ipynb`); CV = 5-fold GroupKFold by pixel (`row·10000+col`) on train; validation never used for training or tuning
- **Why:** choose the final model
- **Result:** (CV R² / validation R² / validation RMSE) Huber 0.99844 / **0.99979** / 0.00126 · Lasso α 1e-4 0.99845 / 0.99976 / 0.00137 · Ridge α 1 and OLS 0.99848 / 0.99975 / 0.00138 · MLP 64-32 0.99915 / 0.99963 / 0.00168 · CatBoost 0.99895 / 0.99933 / 0.00227 · random forest 0.99869 / 0.99930 / 0.00231 · XGBoost 0.99888 / 0.99925 / 0.00240 · LightGBM 0.99885 / 0.99923 / 0.00242 · KNN k=10 0.99484 / 0.99548 / 0.00588 → **Huber best on validation**
- **Details:** Huber = StandardScaler → HuberRegressor(ε 1.35, α 0, max_iter 500); saved `models/default/*.joblib` (not KNN / random forest), `results/model_comparison_default.csv`, `results/predictions_default_validation.parquet`; libraries added to Setup

### #025 · 2026-11-05 — Models: hyperparameter tuning by grid search (logged 2026-11-18)
- **Change:** grid search per model (`hyperparameter_tuning.ipynb`) on a 25 % pixel sample, 3 GroupKFold folds; best settings refitted on all train, scored by 5-fold CV + validation
- **Why:** check whether tuning changes the ranking
- **Result:** (validation R², default → tuned) Huber 0.99979 → 0.99979 (ε 2.5, α 0.001: identical predictions) · Lasso 0.99976 → 0.99975 · Ridge 0.99975 → 0.99975 · MLP 0.99963 → 0.99965 (128-64-32, 7,706 s) · random forest 0.99930 → 0.99945 · CatBoost 0.99933 → 0.99930 · XGBoost 0.99925 → 0.99925 · LightGBM 0.99923 → 0.99925 · KNN 0.99548 → 0.99646 → ranking unchanged, **Huber with default settings kept**
- **Details:** `results/hyperparameter_tuning.csv`, `results/predictions_tuned_{cv,validation}.parquet`, `models/tuned/`; Huber's ε has no effect because its fitted scale σ ≈ 5.5e-12 makes every non-exact row an outlier

### #026 · 2026-11-14 — Evaluation: validation scored without the estimated values (logged 2026-11-18)
- **Change:** saved validation predictions re-scored on subsets of rows, no model retrained, no data changed (`validation_without_imputed_ndvi.ipynb`)
- **Why:** the imputed NDVI/NDMI make validation differ from test, which has no estimated value
- **Result:** estimated values in validation: NDVI imputed 2,996 rows, NDMI 2,996 (95 both), slope from neighbouring pixels 78. Huber RMSE: all rows 0.00126 · without imputed NDVI 0.00043 · without imputed NDMI 0.00117 · without both 1.9e-05 (94,002 rows) · without any estimated value **4.6e-12** (93,932 rows). Other models stay at 5e-4 (Lasso, Ridge, OLS) to 1.6e-3 (random forest) without any estimated value → all of Huber's validation error comes from the estimated inputs
- **Details:** `results/validation_without_imputed_ndvi.csv`, `results/validation_without_estimated_values.csv`

### #027 · 2026-11-15 — Model: the submitted Huber model, its exact weights, and zero-weight variants A / B (logged 2026-11-18)
- **Change:** analysis of the Huber model of #024 (`huber_model.ipynb`); two variants trained with the unused features removed (`huber_zero_weights.ipynb`), same settings and folds
- **Why:** explain what the model learned; check whether forcing the unused weights to exactly 0 changes anything
- **Result:**
  - **submitted model (#020)** — inputs: 15 date indicators + `NDVI, NDMI, slope, t2m_C, RH, wind_speed, tp, wind_dir_sin, wind_dir_cos, NBR, altitude, aspect_sin, aspect_cos, row, col`. **Exact weights (original units, 17 significant digits):**
    - intercept `0.40491464399806576`
    - `NDVI` `0.31105819519026451` · `NDMI` `−0.26132036059634772` · `slope` `0.0025204153662504122`
    - `t2m_C` `0.0098736028225440073` · `RH` `−0.0023106507073831391` · `wind_speed` `−0.0047653664591039216` · `tp` `−0.0676045293496116` · `wind_dir_sin` `−0.00067103064366839439` · `wind_dir_cos` `−0.0026007011022360204`
    - `NBR` `−5.3693074760400527e-11` · `altitude` `−6.8248452856226111e-13` · `aspect_sin` `−1.4152418443235916e-12` · `aspect_cos` `−1.6364262354850093e-13` · `row` `3.0286600600265192e-14` · `col` `−1.8765704573246113e-15` (optimiser leftovers: together they move a prediction by ≤ 7.1e-11)
    - dates: 05-05 `−0.081035729024274333` · 06-04 `−0.028477773036953105` · 06-14 `−0.0296850841835356` · 06-24 `0.020308173677602414` · 06-29 `−0.033812546924287527` · 07-04 `0.016728026238419139` · 07-14 `−0.011106413412656335` · 07-19 `−0.010120398043636724` · 07-29 `0.050816965255484035` · 08-03 `0.015603866916336842` · 08-08 `0.0093594806950712279` · 08-13 `0.026474992469002163` · 08-18 `0.011435446926621762` · 08-23 `0.01285660000031554` · 08-28 `0.030566737883227359`
  - weather is one value per date, so the date and weather weights only count as a sum (the daily level); that sum equals `0.22581581735768552 + 0.01984126984105556·t2m_C − 0.0039370078740879194·RH` on all 15 dates (gap ≤ 5.5e-12), i.e. the model is the formula of #023 learned from train only; the individual weather/date weights (e.g. `tp` −0.0676) have no meaning on their own
  - **variant A** (no `NBR, altitude, aspect, row, col`; 24 inputs) and **variant B** (only `NDVI, NDMI, slope, t2m_C, RH`; 5 inputs): CV R² 0.998442 for all three, validation R² 0.999792319448 for all three; RMSE without any estimated value 4.6e-12 (current) / 6.7e-12 (A) / 3.3e-12 (B); test predictions within 7e-11 of the current model
  - **variant B exact weights:** intercept `0.22581581736406781` · `NDVI` `0.31105819517587174` · `NDMI` `−0.26132036065825132` · `slope` `0.0025204153641646501` · `t2m_C` `0.019841269840169845` · `RH` `−0.0039370078740194768` · all other features and dates exactly 0
- **Details:** fitted σ 5.5e-12, 118,840 train rows treated as outliers (102 optimiser steps, tol 1e-5); weights agree across current / A / B to ~10 significant digits (the rest is optimiser noise); saved `models/zero_weights/huber_A_no_static_unused.joblib`, `huber_B_formula_features.joblib`, `results/huber_zero_weights.csv`, `results/predictions_huber_zero_weights_validation.parquet`; test predictions of A / B in `results_fares_A.csv`, `results_fares_B.csv`
