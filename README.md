# Meal timing and liver fat in the Human Phenotype Project

Code for our CBIO7102 project: *Meal timing and liver fat, a defining feature of MASLD: comparing clock time and meal-to-sleep interval.*

Authors: Adinath Madhavrao Dukre and Mohiraa Shafreen

**Question.** In the Human Phenotype Project (HPP), is liver fat (ultrasound liver attenuation) linked more to the clock time of the last meal (M) or to the gap between that meal and sleep onset (D = S − M), after adjusting for energy intake and diet?

**Short answer.** The two measures overlap a lot. Clock time on its own shows a small positive link with liver attenuation. In the joint model, eating 1 hour later with the same bedtime is linked to +0.0045 higher attenuation (95% CI 0.0003 to 0.0088). The estimate gets smaller with stricter adjustment (mainly chronotype), and it is probably underestimated because each person only has 2 to 3 nights of data.

## Important: data are not included

This repository holds **code only**. HPP data can only be accessed inside the HPP research environment under the HPP data-access agreement, so no participant data, intermediate files or result tables are stored here. All scripts expect to run on the HPP research VM, where the datasets are mounted at:

```
/home/ec2-user/studies/hpp_datasets/
```

and they write their outputs to:

```
/home/ec2-user/studies/meal-timing-liver-fat/audit_20260918/        (pipeline)
/home/ec2-user/studies/meal-timing-liver-fat/final_analyses_20261128/ (final analyses, current folder)
```

If your folders are different, change the `root`, `out` and `A` paths at the top of each script.

The `.gitignore` blocks `.parquet`, `.csv`, `.json`, `.txt` and image files so that outputs are never committed by mistake.

## Requirements

Python 3 with `numpy`, `pandas`, `pyarrow` and `scipy` (see `requirements.txt`). We ran everything in the HPP VM conda environment. `statsmodels` is not needed: regression is ordinary least squares written in numpy, with HC3 robust standard errors and normal-based 95% confidence intervals (see `ols()` in `pipeline/12_primary_models.py`).

## Repository layout

```
pipeline/          building the analysis cohort and the main models (run Sep 2026)
final_analyses/    checks added for the final presentation (run Nov 2026)
```

### pipeline/

| Script | What it does | Needed to reproduce the results? |
|---|---|---|
| `02_raw_overlap.py` | Counts people present in the diet, sleep and liver datasets | No (exploration) |
| `03_onset_inspection.py` | Looks at the sleep-onset fields of the sleep device | No (exploration) |
| `04_resolve_events.py` | Finds where the per-night sleep event files are stored, writes `event_resolver.json` | **Yes** |
| `05_validate_onset.py` | Compares event-based sleep onset with the summary onset | No (check) |
| `06_validate_all_nights.py` | Builds a validated sleep onset for every night, writes `sleep_onset_validation.parquet` | **Yes** |
| `07_covariate_time_audit.py` | Lists covariate fields and checks diet timestamps | No (exploration) |
| `08_construct_cohort.py` | Builds the night-level and person-level cohort: last meal time (M), meal-to-sleep gap (D), liver attenuation, covariates | **Yes** |
| `09_feasibility_diagnostics.py` | Descriptive checks of the cohort | No (check) |
| `10_refine_nutrition_cohort.py` | Checks nutrient completeness | No (check) |
| `11_covariate_coding.py` | Prints how questionnaire answers are coded | No (check) |
| `12_primary_models.py` | Main models (clock only, gap only, joint) plus the planned sensitivity models | **Yes** |

### final_analyses/

| Script | What it does |
|---|---|
| `s0.py` | Makes `12_rerun.py` and `common_head.py` from `pipeline/12_primary_models.py`, so the final analyses reuse exactly the same cohort and model code |
| `fa.py` | A1 rerun of the headline models; A2 same-sample comparison with fuller (DAG-based) adjustment; A3 discordant groups; A4 kept vs dropped people; A5 correction for having only 2 to 3 nights per person |
| `fb.py` | Which lifestyle covariate moves the clock estimate (chronotype), and missing-alcohol checks |
| `fc.py` | "Later meal, same bedtime" contrast and the cohort description |

## How to reproduce the results

Run inside the HPP research VM.

```bash
# 1. Build the cohort and run the main models
cd pipeline
python 04_resolve_events.py
python 06_validate_all_nights.py
python 08_construct_cohort.py
python 12_primary_models.py

# 2. Final-presentation analyses (run from the output folder)
mkdir -p /home/ec2-user/studies/meal-timing-liver-fat/final_analyses_20261128
cd /home/ec2-user/studies/meal-timing-liver-fat/final_analyses_20261128
cp /path/to/this/repo/final_analyses/*.py .
python s0.py      # creates 12_rerun.py and common_head.py
python fa.py      # writes final_estimates.csv and final_results.json
python fb.py      # writes followup_estimates.csv
python fc.py      # writes contrast_estimates.csv and cohort_description.csv
```

Some pipeline scripts refuse to overwrite earlier outputs, so use a clean output folder for a fresh run.

## Where each reported number comes from

| Result in the final presentation | Value | Script and output |
|---|---|---|
| Nights with matched meal and sleep records | 8,919 nights in 4,136 people | `08_construct_cohort.py` → `cohort_flow.json` (`paired_nights`, `paired_people`) |
| People with at least two qualifying nights | 2,471 | `12_primary_models.py` → `model_results.json` (`nutrition_2night_people`: at least 2 nights that also pass the nutrient checks); also printed as "eligible" by `fa.py` A4 |
| Analysis set with complete covariates | 2,011 | `12_primary_models.py` → `model_results.json` (`core_complete_people`) |
| Clock only, gap only and joint models (slide 4) | per 1 hour, n = 2,011 | `12_primary_models.py` → `model_results.json` (models `clock_only`, `gap_only`, `joint`); rerun as A1 in `fa.py` |
| Later meal, same bedtime | +0.0045 (0.0003 to 0.0088) | `fc.py` → `contrast_estimates.csv` (`core_2011`, `later_meal_same_sleep`) |
| Fuller adjustment in the same 1,339 people; estimate shrinks mainly due to chronotype | n = 1,339 | `fa.py` A2 → `final_estimates.csv`; `fb.py` B1 → `followup_estimates.csv` |
| Correction for only 2 to 3 nights; clock estimate about 2× bigger | 0.009 | `fa.py` A5 → `final_estimates.csv` (`A5_me_corrected`) and `final_results.json` |

Models are linear regressions with one row per person (each person's nights are averaged). Core adjustment: age (linear and squared), sex, energy intake, fat and protein energy percent, and alcohol frequency.

## Note on how this code was copied

The HPP environment does not allow copying files out. These scripts were copied by hand from the research VM, and every file was checked against the MD5 checksum of the original on the VM, so they are byte-for-byte identical to the code that produced the results.

| File | MD5 |
|---|---|
| `pipeline/02_raw_overlap.py` | `7b45a406c2d6c6fdebec8f1e22764d22` |
| `pipeline/03_onset_inspection.py` | `4f675160d1886c60f98061b132f9a50c` |
| `pipeline/04_resolve_events.py` | `d688588adce073b073ce94452e76727f` |
| `pipeline/05_validate_onset.py` | `66af7a4a1400dcfc9925fe9a8cf1a197` |
| `pipeline/06_validate_all_nights.py` | `598d7276d1663e09a70dd4dc0a66eb7c` |
| `pipeline/07_covariate_time_audit.py` | `4739e39f2d607a7069ce2b39f0a99212` |
| `pipeline/08_construct_cohort.py` | `57f1186a5234db12aa7dd7bd3c93dad8` |
| `pipeline/09_feasibility_diagnostics.py` | `18a691292ce908057cf47274f7d200d4` |
| `pipeline/10_refine_nutrition_cohort.py` | `44850a6ea9a02beefe451f61ca37a202` |
| `pipeline/11_covariate_coding.py` | `5634f92b995507a848e0ba79c788ba63` |
| `pipeline/12_primary_models.py` | `88d92c86d80f3692301b9690441ce0fc` |
| `final_analyses/fa.py` | `ddb843e36888d08fc3bc2c40846f3b60` |
| `final_analyses/fb.py` | `cd464a332dde05712d2011b7f2e91aee` |
| `final_analyses/fc.py` | `37a6ae4a31f3f40194425cceacb0d73c` |
| `final_analyses/s0.py` | `999838a73435174090448aa114956389` |
