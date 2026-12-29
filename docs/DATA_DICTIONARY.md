# FORFIRE-AI — Data Dictionary

Reference description of every column in `train.csv`, `validation.csv` and `test.csv`.

- **Source of the numbers:** audit notebook [`notebooks/01_data_audit.ipynb`](../notebooks/01_data_audit.ipynb).
- **"Clean range"** = min–max observed in the clean files (test + validation, ignoring NaNs). Use it as the reference range when detecting outliers.
- **Issues** are those found in the raw data (`data/`); fixes are applied in `data_cleaned/`.

---

## 1. How the data is organised

The study area is a **594 × 1292 grid of Sentinel-2 pixels** (one pixel = a 10 m × 10 m square of land), about 5.9 km × 12.9 km in north-east Tunisia (Cap Bon area).
It was imaged on **15 dates** between 2020-05-05 and 2020-08-28.

**One row = one pixel on one date** (`obs_id = YYYYMMDD_RRRR_CCCC`).

| | Rows | Distinct pixels | Dates per pixel (mean) |
|---|---|---|---|
| train (without `_DUP`) | 800,192 | 229,635 | 3.48 |
| validation | 99,899 | 28,702 | 3.48 |
| test | 99,899 | 28,705 | 3.48 |

- The split is **by pixel**: a pixel belongs to exactly one of train / validation / test, on all its dates.
- All three splits use **the same 15 dates**, so the task is to predict risk for **unseen locations on known dates**, not to forecast the future.

Columns fall into three groups depending on what they vary with:

| Varies with | Columns |
|---|---|
| **pixel only** (static) | `row`, `col`, `latitude`, `longitude`, `altitude`, `slope`, `aspect` |
| **date only** (same for all pixels on a date) | `date`, `t2m_C`, `RH`, `wind_speed`, `wind_dir`, `tp` |
| **pixel × date** | `NDVI`, `NDMI`, `NBR`, `fire_risk` |

---

## 2. Summary table

| # | Column | Group | Role | Type | Unit | Varies with | Clean range | In test? |
|---|---|---|---|---|---|---|---|---|
| 1 | `obs_id` | Identifier | Key (submission) | string | — | pixel × date | `YYYYMMDD_RRRR_CCCC` | ✅ |
| 2 | `date` | Time | Feature (context) | date string | — | date | 15 dates, 2020-05-05 → 2020-08-28 | ✅ |
| 3 | `row` | Location | Pixel key / spatial | int | pixel index | pixel | 0 – 593 | ✅ |
| 4 | `col` | Location | Pixel key / spatial | int | pixel index | pixel | 0 – 1291 | ✅ |
| 5 | `latitude` | Location | Spatial (redundant) | float | ° N (WGS84) | pixel | 36.943 – 36.996 | ✅ |
| 6 | `longitude` | Location | Spatial (redundant) | float | ° E (WGS84) | pixel | 10.863 – 11.008 | ✅ |
| 7 | `NDVI` | Spectral | Feature | float | index [-1, 1] | pixel × date | -0.093 – 0.644 | ✅ |
| 8 | `NDMI` | Spectral | Feature | float | index [-1, 1] | pixel × date | -0.323 – 0.997 | ✅ |
| 9 | `NBR` | Spectral | Feature | float | index [-1, 1] | pixel × date | -0.328 – 0.998 | ✅ |
| 10 | `altitude` | Topography | Feature | float | m | pixel | 21.3 – 48.8 | ✅ |
| 11 | `slope` | Topography | Feature | float | ° | pixel | 0 – 19.83 | ✅ |
| 12 | `aspect` | Topography | Feature (circular) | float | ° from north | pixel | 0 – 360 | ✅ |
| 13 | `t2m_C` | Weather | Feature | float | °C | date | 20.76 – 30.84 (15 values) | ✅ |
| 14 | `RH` | Weather | Feature | float | % | date | 47.5 – 85.6 (15 values) | ✅ |
| 15 | `wind_speed` | Weather | Feature | float | m/s | date | 0.83 – 9.56 (15 values) | ✅ |
| 16 | `wind_dir` | Weather | Feature (circular) | float | ° from north | date | 108.2 – 337.0 (15 values) | ✅ |
| 17 | `tp` | Weather | Feature (near-constant) | float | not stated | date | {0, 0.1497} | ✅ |
| 18 | `id_observation` | Parasite | **Drop** | int | — | row | 0 … n-1 | ❌ |
| 19 | `fire_risk` | Target | **Target** | float | index [0, 1] | pixel × date | 0.159 – 0.802 (train) | ❌ |

---

## 3. Column details

### 3.1 Identifiers

#### `obs_id`
| | |
|---|---|
| **Description** | Unique observation key: acquisition date + pixel row + pixel column, e.g. `20200729_0387_0982` = pixel (387, 982) on 2020-07-29. |
| **Role** | Join/submission key. The submission must contain `obs_id` + `fire_risk` **in the same order as `test.csv`**. **Not a feature.** |
| **Issues** | Train: **16,003** duplicate rows have the suffix **`_DUP`** (`obs_id` length 22 instead of 18). Each duplicates an original `(date, row, col)`, sometimes with injected noise in one of the two copies. |
| **Treatment** | Detect duplicates on `(date, row, col)`, not on whole rows. Repair values first, then keep one row per key. |

#### `id_observation`
| | |
|---|---|
| **Description** | Internal row counter, exactly `0 … n-1`. |
| **Role** | **Parasite column** (README ⑤). No information (corr with target ≈ 0). Absent from test. |
| **Treatment** | **Drop** immediately. |

---

### 3.2 Time and location

#### `date`
| | |
|---|---|
| **Description** | Date of the Sentinel-2 acquisition (`YYYY-MM-DD`). 15 dates spaced 5–30 days apart (Sentinel-2 revisits every 5 days; missing dates were most likely cloudy). |
| **Role** | Context feature. It fixes all the weather variables. **Predicting the per-date mean alone gives R² ≈ 0.893.** |
| **Issues** | None. Consistent with `obs_id` everywhere. |
| **Modelling notes** | Same 15 dates in train / validation / test, so there's no temporal extrapolation. Can be used as a categorical feature or as day-of-year. With the weather columns present it's mostly redundant (both identify the date). |

#### `row`, `col`
| | |
|---|---|
| **Description** | Position of the pixel in the image grid. `row` increases going **south**, `col` going **east**. One step = 10 m. |
| **Role** | Together, `(row, col)` is the **pixel identity**. Used as the **group key for cross-validation** (`GroupKFold`), to find neighbours (r±1, c±1), and to repair static columns from the same pixel. |
| **Issues** | None. |
| **Modelling notes** | Can be used as spatial features, but beware of the model memorising location. Validate with grouped CV. |

#### `latitude`, `longitude`
| | |
|---|---|
| **Description** | GPS coordinates (WGS84) of the pixel centre. |
| **Role** | Same information as `(row, col)`: an **exact affine transform** of them (residual ≈ 1 m, slightly rotated grid). |
| **Issues** | None. |
| **Modelling notes** | Redundant: keep either `(row, col)` or `(lat, lon)` as raw features. Useful for distances or maps. |

---

### 3.3 Spectral indices (Sentinel-2 L2A, 10 m) — the state of the vegetation

All three are normalised differences of two reflectance bands, `(A − B) / (A + B)`, so they lie in **[-1, 1]** physically. They vary per pixel **and** per date and are the main per-pixel signal.

#### `NDVI` — Normalized Difference Vegetation Index
| | |
|---|---|
| **Formula** | (NIR − Red) / (NIR + Red), Sentinel-2 bands B8 and B4. |
| **Meaning** | **Amount of green vegetation.** ≈ 0 bare soil / built-up; 0.2–0.4 sparse or dry vegetation; > 0.5 dense green vegetation; < 0 water. |
| **Link to fire risk** | Vegetation = fuel, but green vegetation burns less, so the effect is mixed (corr +0.07). Expected to matter through interactions with moisture and weather. |
| **Clean range** | **-0.093 – 0.644** (README says [-1, +1], which is only the physical range). |
| **Issues (train)** | **24,254 NaN** (3.0%). **Outliers ≈ 8,161**: 2,739 visible (\|NDVI\| > 1, up to ±1.5) + 3,404 inside [-1, 1] but outside the clean range + **~2,000 hidden inside the plausible range** (detectable only as inconsistent with NBR/NDMI). |
| **Issues (validation)** | 2,996 NaN. No outliers. |
| **Treatment** | Flag as corrupted if outside [-1, 1], outside the clean range, or \|residual\| > ~0.3–0.4 vs. a model `NDVI ~ NBR + NDMI (+ …)` fitted on clean data. Then set to NaN and impute with that model (fitted on train only). |

#### `NDMI` — Normalized Difference Moisture Index
| | |
|---|---|
| **Formula** | (NIR − SWIR1) / (NIR + SWIR1), Sentinel-2 bands B8A and B11. |
| **Meaning** | **Water content of the vegetation** (fuel moisture). Low/negative = dry fuel. |
| **Link to fire risk** | Drier fuel = higher risk. Strongest raw spectral correlation with the target (**corr −0.19**). |
| **Clean range** | **-0.323 – 0.997**. |
| **Issues** | Train **24,468 NaN** (3.0%); validation 2,996 NaN. No injected outliers detected (verify with the residual test). |
| **Treatment** | Impute from `NBR` (corr 0.97) + NDVI and other features, with a model fitted on train only. |

#### `NBR` — Normalized Burn Ratio
| | |
|---|---|
| **Formula** | (NIR − SWIR2) / (NIR + SWIR2), Sentinel-2 bands B8A and B12. |
| **Meaning** | Classically used to **map burned areas** (drops sharply after a fire). On a single date it behaves like a moisture/vegetation index. |
| **Link to fire risk** | corr −0.12. Strongly correlated with NDMI (**0.97**), so largely redundant with it. |
| **Clean range** | **-0.328 – 0.998**. |
| **Issues** | None (no NaN, no outliers). |
| **Treatment** | Keep as is. It's the **anchor** for imputing and validating NDVI and NDMI. |

---

### 3.4 Topography (SRTM DEM) — static terrain, identical on every date for a pixel

#### `altitude`
| | |
|---|---|
| **Meaning** | Elevation above sea level. The area is low and flat. |
| **Unit / clean range** | m, **21.3 – 48.8** (README: [21, 49]). |
| **Link to fire risk** | Negligible here (corr ≈ 0). |
| **Issues (train)** | **8,161 outliers in [150, 300] m** (1%). Clean values are perfectly consistent per pixel. |
| **Treatment** | Values > 49 → NaN → refill from the **same pixel on another date** (7,926 / 8,161 recoverable exactly) → remaining ~235 from spatial neighbours. |

#### `slope`
| | |
|---|---|
| **Meaning** | Steepness of the terrain. 0 = flat (52% of rows). README name: `pente`. |
| **Unit / clean range** | degrees, **0 – 19.83**. |
| **Link to fire risk** | Fire spreads faster uphill, so steeper means more spread potential (corr +0.04). |
| **Issues** | Train **16,328 NaN** (2.0%); validation 1,997 NaN. |
| **Treatment** | Train: refill from the same pixel (15,791 / 16,328 recoverable exactly), then from spatial neighbours. Validation: neighbours only (its pixels never appear in train). |

#### `aspect`
| | |
|---|---|
| **Meaning** | **Compass direction the slope faces**, clockwise from north: 0/360 = N, 90 = E, 180 = S, 270 = W. README name: `orientation`. |
| **Unit / clean range** | degrees, **0 – 360**. |
| **Link to fire risk** | In the northern hemisphere, south-facing slopes get more sun, so they're drier and riskier. |
| **Issues** | No injected errors, but two structural traps: (1) **circular**: 359° and 1° are 2° apart, not 358°; (2) **undefined on flat terrain**: when `slope = 0` the value is `0` or `-0.0` (59,251 raw `-0.0` in test alone), meaning "no direction", not "north". `aspect = 0` also appears on 47,227 non-flat train rows (genuinely north-facing). |
| **Treatment** | Normalise `-0.0` → 0 and 360 → 0. Encode as `sin(aspect)`, `cos(aspect)`, set to 0 when `slope = 0` (or add an `is_flat` flag based on **slope**, not on aspect). Optional: `northness = cos(aspect)·sin(slope)`, `eastness = sin(aspect)·sin(slope)`. |

---

### 3.5 Weather (ERA5 reanalysis, 10:00 UTC) — fire-weather of the day

ERA5 uses a ~30 km grid, so the whole study area falls in **one cell**. **Every weather column has exactly one value per date**, the same for all pixels. Reference table (verified identical in train-mode and test):

| date | t2m_C | RH | wind_speed | wind_dir | tp | mean fire_risk (train) |
|---|---|---|---|---|---|---|
| 2020-05-05 | 20.76 | 85.6 | 6.73 | 144.3 | 0 | 0.396 |
| 2020-06-04 | 23.45 | 74.2 | 8.36 | 162.7 | 0 | 0.484 |
| 2020-06-14 | 22.83 | 66.4 | 5.96 | 316.9 | 0 | 0.499 |
| 2020-06-24 | 26.97 | 47.5 | 1.68 | 108.2 | 0 | 0.652 |
| 2020-06-29 | 24.57 | 73.2 | 3.63 | 337.0 | 0 | 0.508 |
| 2020-07-04 | 24.61 | 59.3 | 9.56 | 316.1 | 0 | 0.557 |
| 2020-07-14 | 27.07 | 74.0 | 3.49 | 329.1 | 0 | 0.517 |
| 2020-07-19 | 25.26 | 72.0 | 4.71 | 324.5 | 0.1497 | 0.534 |
| 2020-07-29 | 30.84 | 49.5 | 0.83 | 124.9 | 0 | 0.725 |
| 2020-08-03 | 28.30 | 65.2 | 3.81 | 295.2 | 0 | 0.613 |
| 2020-08-08 | 26.78 | 65.0 | 5.37 | 322.3 | 0 | 0.564 |
| 2020-08-13 | 28.85 | 64.8 | 5.40 | 165.0 | 0 | 0.630 |
| 2020-08-18 | 28.35 | 65.5 | 2.75 | 315.2 | 0 | 0.614 |
| 2020-08-23 | 28.04 | 78.5 | 8.16 | 312.1 | 0 | 0.532 |
| 2020-08-28 | 29.99 | 56.3 | 1.04 | 202.9 | 0 | 0.677 |

**Common treatment for all weather columns:** overwrite with the per-date reference table (built from train's per-date mode). This fixes every NaN, outlier and text token **exactly**.

#### `t2m_C` — air temperature at 2 m
| | |
|---|---|
| **Unit / clean range** | °C, 20.76 – 30.84. |
| **Link to fire risk** | Hotter → fuel dries faster → higher risk. |
| **Issues (train)** | **40,439 NaN** (5.0%) + **8,161 outliers in [48, 60] °C**. Validation: 4,994 NaN. |

#### `RH` — relative humidity
| | |
|---|---|
| **Unit / clean range** | %, 47.5 – 85.6. |
| **Link to fire risk** | Drier air → higher risk. The low-RH dates (06-24, 07-29) are the riskiest. |
| **Issues** | Train **40,812 NaN** (5.0%); validation 4,994 NaN. |

#### `wind_speed` — wind speed at 10 m
| | |
|---|---|
| **Unit / clean range** | m/s, 0.83 – 9.56. |
| **Link to fire risk** | Stronger wind → faster spread. Note that the riskiest date (07-29) has the weakest wind, so this isn't the dominant driver of the index. |
| **Issues (train)** | **32,335 NaN** (4.0%) + **8,161 outliers in [35, 60] m/s**. Validation: 3,995 NaN. |

#### `wind_dir` — wind direction
| | |
|---|---|
| **Meaning** | Direction the wind **comes from**, clockwise from north (meteorological convention). |
| **Unit / clean range** | degrees, 108.2 – 337.0. |
| **Issues (train)** | **4,080 text values** (`unknown`, `--`, `?`, `missing`, `N/A`) that make the whole column load as text, the README's "type errors" (④). |
| **Modelling notes** | Circular: encode as `sin`/`cos` if used. Possible interaction with `aspect` (wind blowing up the slope). |

#### `tp` — total precipitation
| | |
|---|---|
| **Unit / clean range** | Unit not stated (ERA5 native unit is metres; 0.1497 is probably mm). Values {0, 0.1497}. |
| **Meaning** | README says "= 0 everywhere (dry season)". **Wrong:** 0.1497 on **2020-07-19**. |
| **Issues** | None injected. |
| **Modelling notes** | Equivalent to a flag "date = 2020-07-19", so it carries almost no information on its own. |

---

### 3.6 Target

#### `fire_risk` — Fire Ignition Index (FII)
| | |
|---|---|
| **Meaning** | Normalised fire-ignition risk of the pixel on that date. It looks like a constructed index combining **weather** (fire weather), **vegetation state** (fuel amount and moisture) and **terrain**. |
| **Unit / range** | Index in [0, 1] in theory; observed **0.159 – 0.802** (train), 0.190 – 0.782 (validation). Mean 0.567, std 0.087. |
| **Structure** | ~89% of variance is **between dates** (weather). Within a date the std is only 0.016 – 0.042. That remaining ~11% is where models will differ. |
| **Issues** | None (no NaN, nothing outside [0, 1]). Missing values in features are unrelated to it (MCAR). |
| **Metrics** | R² (primary, maximise), RMSE and MAE (secondary, minimise). |
| **Submission** | `submission_[TeamName].csv` with `obs_id, fire_risk`, same row count and order as `test.csv`, predictions **clipped to [0, 1]**. |

---

## 4. README discrepancies (to mention in the report)

| README says | Data shows |
|---|---|
| Columns `pente`, `orientation` | Columns are named **`slope`**, **`aspect`** |
| `tp = 0` everywhere | `tp = 0.1497` on 2020-07-19 |
| Column list uses `pente` / `orientation`, issues section uses `slope` | The README itself mixes both names. The files use `slope` / `aspect` |
| Type errors "in a few columns" | Only **one** column: `wind_dir` (train only) |
| Duplicated rows in train | No *exact* duplicates: copies are tagged `_DUP` in `obs_id` and must be detected on `(date, row, col)` |
| NDVI outliers "out of physical range" | Also **inside** [-1, 1]: ~2,000 hidden within the plausible range |
| NDVI, NDMI, NBR ∈ [-1, +1] | Physical range only. Clean data is much narrower (e.g. NDVI ∈ [-0.09, 0.64]) |
