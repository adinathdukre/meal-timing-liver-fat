# Meal timing and liver fat in the Human Phenotype Project

Code for our CBIO7102 project: **Meal timing and liver fat, a defining feature of MASLD: comparing clock time and meal-to-sleep interval.**

![Liver clock: functional vs altered clock](docs/figures/liver_clock_cover.png)

*Cover figure from our presentation. Adapted from Perez-Diaz-del-Campo N, et al. Role of circadian clock on the pathogenesis and lifestyle management in non-alcoholic fatty liver disease. Nutrients. 2022;14(23):5053. [doi:10.3390/nu14235053](https://doi.org/10.3390/nu14235053), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*

## Authors

| Name | Student ID | GitHub |
|---|---|---|
| Adinath Madhavrao Dukre | 200010261 | [@adinathdukre](https://github.com/adinathdukre) |
| Mohiraa Shafreen | 200010191 | [@mo-hi-raa](https://github.com/mo-hi-raa) |

## The question

In the Human Phenotype Project (HPP), is liver fat (ultrasound liver attenuation) linked more to the **clock time of the last meal (M)** or to the **gap between that meal and sleep onset (D = S − M)**, independent of energy intake and diet?

![Causal diagram](docs/figures/causal_diagram.png)

*Our causal diagram. Solid arrows are assumed causes. Body fat and sleep hours may lie on the path, so they are used as sensitivity checks, not main adjustments.*

## Main findings

- Clock time and gap overlap a lot: most people who eat late also have a short gap.
- Clock time on its own has a small positive link with liver attenuation. With both in the model, neither interval excludes zero.
- **Eating 1 hour later with the same bedtime: +0.0045 per hour (95% CI 0.0003 to 0.0088).**
- The estimate shrinks with stricter adjustment, mainly because of chronotype.
- With only 2 to 3 nights per person, usual timing is measured imprecisely. Correcting for this roughly doubles the clock estimate (about 0.009), so the observed link is probably underestimated.

These are links between people, not proof that eating late causes liver fat.

## Data access (please read)

This repository contains **code only**. The HPP data can only be used inside the HPP research environment under the HPP data-access agreement. No participant data, intermediate files or result tables are stored here, and `.gitignore` blocks data and output file types so they cannot be committed by mistake. The figures in `docs/figures/` show aggregate results only.

## Repository structure

```
meal-timing-liver-fat/
├── README.md                  this guide (see "Reproducibility" for the full checklist)
├── requirements.txt           Python packages
├── pipeline/                  cohort building and main models (Sep 2026)
│   ├── 02_raw_overlap.py            exploration
│   ├── 03_onset_inspection.py       exploration
│   ├── 04_resolve_events.py         REQUIRED 1: locate sleep event files
│   ├── 05_validate_onset.py         check
│   ├── 06_validate_all_nights.py    REQUIRED 2: sleep onset (S) for every night
│   ├── 07_covariate_time_audit.py   exploration
│   ├── 08_construct_cohort.py       REQUIRED 3: build cohort, M and D
│   ├── 09_feasibility_diagnostics.py check
│   ├── 10_refine_nutrition_cohort.py check
│   ├── 11_covariate_coding.py       check
│   └── 12_primary_models.py         REQUIRED 4: main models + sensitivity models
├── final_analyses/            extra analyses for the final presentation (Nov 2026)
│   ├── s0.py                        run first: shares the cohort/model code with fa, fb, fc
│   ├── fa.py                        headline rerun, fuller adjustment, discordant groups, missing data, 2-3 night correction
│   ├── fb.py                        which lifestyle factor moves the clock estimate; missing alcohol
│   └── fc.py                        "later meal, same bedtime" contrast; cohort description
├── tools/
│   └── verify_checksums.py    checks the scripts match the versions used for the reported results
└── docs/figures/              figures from the final presentation (aggregate only)
```

Every script starts with a short header that says what it does, what it reads, what it writes, and how to run it.

## How the pipeline works

```mermaid
flowchart LR
    A[HPP datasets<br/>sleep, diet, liver,<br/>covariates] --> B[04 locate sleep<br/>event files]
    B --> C[06 sleep onset S<br/>for every night]
    C --> D[08 cohort:<br/>M, D, liver fat,<br/>covariates]
    D --> E[12 main models<br/>clock / gap / joint]
    E --> F[s0 share code]
    F --> G[fa  robustness,<br/>2-3 night correction]
    F --> H[fb  lifestyle checks]
    F --> I[fc  later-meal contrast,<br/>cohort table]
```

1. **Sleep onset (S).** `04` finds the per-night WatchPAT event files. `06` takes the first sleep event of each night as sleep onset and keeps it only if it agrees with the summary onset within 30 seconds and the night has no device warnings.
2. **Cohort, M and D.** `08` keeps baseline nights with 2 to 14 hours of sleep, a liver scan within 0 to 14 days (median of at least 2 attenuation readings), and a usable 24-hour food log before sleep (500 to 5,000 kcal, at least 8 hours of logging, at least 3 eating occasions, no eating during recorded sleep). Food items within 30 minutes are grouped into one eating occasion. **M** is the clock time of the last occasion with at least 50 kcal, and **D = S − M** in hours. This gives 8,919 nights in 4,136 people.
3. **Main models.** `12` keeps nights with complete, plausible nutrients and averages them per person, because each person has one liver scan but several nights. People with at least 2 nights: 2,471. With complete core covariates: **2,011**. It then fits three linear regressions of liver attenuation: clock only, gap only, and both together. Core adjustment: age (linear and squared), sex, energy, fat %, protein %, alcohol frequency. Confidence intervals use HC3 robust standard errors. The planned sensitivity models run in the same script.
4. **Final analyses.** `s0` copies the cohort and model code of `12` so that `fa`, `fb` and `fc` use exactly the same sample and methods, then adds the checks shown in the final presentation.

## Setup

Run everything **inside the HPP research VM**.

- Python 3 with `numpy`, `pandas`, `pyarrow`, `scipy` (`pip install -r requirements.txt`). We used the VM's conda environment; exact package versions were not recorded in this repository.
- `statsmodels` is not needed. Regression is ordinary least squares in numpy with HC3 standard errors (`ols()` in `pipeline/12_primary_models.py`).
- The scripts use these fixed paths. Change `root`, `out` (and `A` in `s0.py`) at the top of each script if yours differ:

| Path | Used for |
|---|---|
| `/home/ec2-user/studies/hpp_datasets/` | HPP input data |
| `/home/ec2-user/studies/meal-timing-liver-fat/audit_20260918/` | pipeline outputs |
| `/home/ec2-user/studies/meal-timing-liver-fat/final_analyses_20261128/` | final-analysis outputs |

## How to run

```bash
git clone https://github.com/adinathdukre/meal-timing-liver-fat.git
cd meal-timing-liver-fat
python tools/verify_checksums.py   # optional: check the scripts match the versions used for the results

# Step 1-4: cohort and main models (required scripts only).
# Put the pipeline scripts in the pipeline output folder, as on the VM:
# s0.py in step 5 reads 12_primary_models.py from this folder.
AUDIT=/home/ec2-user/studies/meal-timing-liver-fat/audit_20260918
mkdir -p $AUDIT && cp pipeline/*.py $AUDIT
cd $AUDIT
python 04_resolve_events.py        # -> event_resolver.json
python 06_validate_all_nights.py   # -> sleep_onset_validation.parquet
python 08_construct_cohort.py      # -> paired_nights.parquet, participant_cohort_all_nights.parquet, cohort_flow.json
python 12_primary_models.py        # -> model_results.json

# Step 5: final-presentation analyses, run from their own output folder
OUT=/home/ec2-user/studies/meal-timing-liver-fat/final_analyses_20261128
mkdir -p $OUT && cp /path/to/meal-timing-liver-fat/final_analyses/*.py $OUT && cd $OUT
python s0.py   # -> 12_rerun.py, common_head.py
python fa.py   # -> final_estimates.csv, final_results.json  (A5 bootstrap takes a while)
python fb.py   # -> followup_estimates.csv
python fc.py   # -> contrast_estimates.csv, cohort_description.csv
```

The optional scripts (02, 03, 05, 07, 09, 10, 11) are exploration and checks. They are not needed for the results. `02_raw_overlap.py` also reads a `schema.json` written by an earlier schema-listing step that is not included here. Some scripts refuse to overwrite earlier outputs, so use a clean output folder for a fresh run.

## Which script gives which result

| Result in the final presentation | Value | Script | Output file (on the VM) |
|---|---|---|---|
| Nights with matched meal and sleep records | 8,919 nights, 4,136 people | `08_construct_cohort.py` | `cohort_flow.json` (`paired_nights`, `paired_people`) |
| People with at least 2 qualifying nights | 2,471 | `12_primary_models.py` | `model_results.json` (`nutrition_2night_people`) |
| Analysis set | 2,011 | `12_primary_models.py` | `model_results.json` (`core_complete_people`) |
| Clock only, gap only, both together (Figure 1) | per hour | `12_primary_models.py`, rerun in `fa.py` (A1) | `model_results.json`, `final_estimates.csv` |
| How often clock and gap disagree (Figure 2) | 484 discordant people | `fa.py` (A3) | `final_estimates.csv`, `final_results.json` |
| Later meal, same bedtime | +0.0045 (0.0003 to 0.0088) | `fc.py` | `contrast_estimates.csv` (`core_2011`, `later_meal_same_sleep`) |
| Fuller adjustment in the same 1,339 people (Figure 3) | estimate shrinks, mainly chronotype | `fa.py` (A2), `fb.py` (B1) | `final_estimates.csv`, `followup_estimates.csv` |
| Correction for only 2 to 3 nights (Figure 4) | clock about 0.009 | `fa.py` (A5) | `final_estimates.csv` (`A5_me_corrected`) |
| Kept vs dropped people (missing data) | 460 dropped, all for missing alcohol | `fa.py` (A4), `fb.py` (B2) | `final_estimates.csv`, `followup_estimates.csv` |
| Cohort description table | n = 2,011 | `fc.py` | `cohort_description.csv` |

## Reproducing the final report

The results are reproducible by any researcher with approved HPP access: this repository provides the code, the run instructions and the expected values.

This section links the final report (*Meal timing and liver fat, a defining feature of MASLD: comparing clock time and meal-to-sleep interval*) to the code above, so each figure and key number in the report can be traced and checked.

### Data access

HPP data are access-controlled and cannot be shared by the authors. To reproduce the results, apply for access through the Human Phenotype Project, then run the scripts inside the HPP research environment as described in **Setup** and **How to run**. Only aggregate results can be exported.

### Report figures and their source

| Report figure | Content | Script | Output file (on the VM) |
|---|---|---|---|
| Figure 1 | Liver clock and meal timing (adapted from Perez-Diaz-del-Campo et al., 2022) | none, literature figure | none |
| Figure 2 | Data sources and analytic sample (8,919 nights, 4,136 people, 2,471, 2,011) | 08_construct_cohort.py, 12_primary_models.py | cohort_flow.json, model_results.json |
| Figure 3 | Causal diagram for covariate selection | none, drawn before modelling | none |
| Figure 4 | Median split of clock time and gap (484 discordant) | fa.py (A3) | final_estimates.csv, final_results.json |
| Figure 5 | Clock only, gap only and joint models (n = 2,011) | 12_primary_models.py, fa.py (A1) | model_results.json, final_estimates.csv |
| Figure 6 | Joint model across samples and covariate sets (n = 1,339) | fa.py (A2), fb.py (B1) | final_estimates.csv, followup_estimates.csv |
| Figure 7 | Estimates before and after measurement-error correction | fa.py (A5) | final_estimates.csv (A5_me_corrected) |

### Expected values

A reproduction is successful if it returns these values (estimates are per hour, with 95% CI).

| Quantity | Expected value |
|---|---|
| Correlation between M and D | r = −0.72 |
| Median last-meal time / median gap | 8:47 pm / 2.97 h |
| Clock only | 0.0047 (0.0009 to 0.0085) |
| Gap only | −0.0033 (−0.0074 to 0.0007) |
| Joint model: clock / gap | 0.0050 (−0.0002 to 0.0103) / 0.0005 (−0.0051 to 0.0062) |
| Later meal, same bedtime | 0.0045 (0.0003 to 0.0088), p = 0.04 |
| Single-night repeatability (ICC): clock / gap | 0.33 / 0.27 |
| Clock only after correction for 2 to 3 nights | 0.0092 (0.0025 to 0.0174) |

### Notes

- Bootstrap confidence intervals for the measurement-error correction (fa.py, A5) can differ slightly between runs.
- Package versions were not recorded, so very small numerical differences are possible with other versions.
- Participant counts may change slightly if a later HPP data release is used.


## Figures

The figures below are from our final presentation and show aggregate results only. In the final report the same plots are Figures 3 (causal diagram, shown above), 4 (overlap), 5 (main result), 6 (robustness) and 7 (correction). They were drawn from the output files listed above. The plotting code was written separately for the slides and is not part of this repository.

**Figure 1. Main result: clock time and gap, each alone and together (n = 2,011).**

![Main result](docs/figures/main_result_forest.png)

**Figure 2. Clock time and gap overlap.** People split at the median of each. Most early eaters have a long gap and most late eaters a short gap; 484 people are in the two disagreeing groups.

![Clock and gap overlap](docs/figures/clock_gap_overlap.png)

**Figure 3. Robustness: the joint model in the same 1,339 people with fuller adjustment.**

![Robustness](docs/figures/robustness_forest.png)

**Figure 4. Correction for having only 2 to 3 nights per person.**

![Few-nights correction](docs/figures/few_nights_correction.png)

## Reproducibility

This section is a checklist for anyone who wants to reproduce all reported results from scratch.

### 1. Get data access

The scripts need the Human Phenotype Project (HPP) data. We cannot share it. Apply for access through the HPP data-access process (Pheno.AI / Weizmann Institute). Once approved, you work inside the HPP research environment, where the datasets are mounted at `/home/ec2-user/studies/hpp_datasets/`. The analysis uses the **baseline visit** (`research_stage == '00_00_visit'`) of these datasets:

| Dataset | Used for |
|---|---|
| `sleep` (WatchPAT summary table and per-night event files) | sleep onset S, sleep hours, AHI |
| `diet_logging` (`diet_logging_events.parquet`) | last meal time M, energy and nutrients |
| `liver_ultrasound` | liver attenuation (outcome) |
| `events`, `anthropometrics`, `body_composition` | age, sex, BMI, VAT |
| `lifestyle_and_environment`, `sociodemographics` | alcohol, chronotype, smoking, activity, shift work |

### 2. Set up the environment

```bash
pip install -r requirements.txt      # numpy, pandas, pyarrow, scipy
python tools/verify_checksums.py     # should print: All scripts match the versions used for the results.
```

We ran Python 3 in the HPP VM conda environment. Package versions were not pinned in this repository; the VM run saved them in `audit_20260918/software_versions.json`. The models are written in numpy, so results should not depend on the exact versions. Random steps use fixed seeds (bootstrap seed `20261128` in `fa.py`), so reruns give the same numbers.

### 3. Run the steps in order

Follow **How to run** above. Each step needs the output of the one before it:

| Step | Script | Needs | Creates |
|---|---|---|---|
| 1 | `04_resolve_events.py` | HPP sleep data | `event_resolver.json` |
| 2 | `06_validate_all_nights.py` | step 1 | `sleep_onset_validation.parquet` |
| 3 | `08_construct_cohort.py` | step 2 + diet, liver, covariates | `paired_nights.parquet`, `participant_cohort_all_nights.parquet`, `cohort_flow.json` |
| 4 | `12_primary_models.py` | step 3 | `model_results.json` |
| 5 | `s0.py` | `12_primary_models.py` in the audit folder | `12_rerun.py`, `common_head.py` |
| 6 | `fa.py`, `fb.py`, `fc.py` (any order) | step 5 + step 3 files | `final_estimates.csv`, `final_results.json`, `followup_estimates.csv`, `contrast_estimates.csv`, `cohort_description.csv` |

Use empty output folders. Some scripts stop instead of overwriting old files.

### 4. Check that you get the same numbers

Liver attenuation difference per 1 hour, with 95% confidence intervals.

**Cohort (step 3, `cohort_flow.json`; step 4, `model_results.json`)**

| Check | Expected |
|---|---|
| Baseline sleep nights | 16,372 |
| Verified onset, no device warnings | 14,991 |
| With valid liver scan, within 0–14 days | 12,555 → 11,776 |
| Paired nights / people (`paired_nights`, `paired_people`) | 8,919 / 4,136 |
| People with ≥ 2 nutrient-complete nights (`nutrition_2night_people`) | 2,471 |
| Analysis set (`core_complete_people`) | 2,011 |
| Dropped from 2,471 (all for missing alcohol) | 460 |
| Correlation of clock and gap (`raw_corr`) | −0.72 |
| Median last-meal time / median gap (`fa.py` A3) | 8:47 pm (20.78 h) / 2.97 h |
| Median-split groups early-long / early-short / late-long / late-short | 762 / 240 / 244 / 765 |
| People who break the usual pattern (early-short + late-long) | 484 (24%) |

**Main models (step 4, n = 2,011)**

| Model | Clock (M) | Gap (D) |
|---|---|---|
| Clock only | 0.00470 [0.00094, 0.00845] | |
| Gap only | | −0.00332 [−0.00736, 0.00072] |
| Both together | 0.00504 [−0.00021, 0.01029] | 0.00053 [−0.00511, 0.00617] |

**Final analyses (step 6)**

| Result | Script | Expected |
|---|---|---|
| Later meal, same bedtime (`core_2011`, `later_meal_same_sleep`) | `fc.py` | 0.0045 [0.0003, 0.0088], p = 0.04 |
| Same 1,339 people, core, both together: clock | `fa.py` A2 | 0.00253 [−0.00378, 0.00884] |
| Same 1,339 people, + lifestyle, both together: clock | `fa.py` A2 | 0.00036 [−0.00638, 0.00711] |
| Single-night repeatability (ICC), clock / gap | `fa.py` A5 | 0.33 / 0.27 |
| Reliability of the person mean, clock / gap | `fa.py` A5 | 0.54 / 0.47 |
| Corrected clock only (95% CI from 300 bootstrap resamples) | `fa.py` A5 | 0.00915 [0.00252, 0.01737] |
| Corrected both together: clock / gap | `fa.py` A5 | 0.00808 / −0.00218 |

If your numbers differ, first check that you used the baseline visit only, the same HPP data release, and empty output folders.

## About the code

These are research scripts written to run once on the HPP VM, so they are compact (several statements per line, short names). We kept them exactly as they were run, so that the code here is the code that produced the reported numbers. For GitHub we only added the comment header at the top of each script. Nothing else changed.

The scripts were written and run inside the HPP research environment. This repository holds a copy of the code only, with no data. To reproduce the results, copy the scripts into your own HPP workspace and run them there (see [How to run](#how-to-run)).

To check that the scripts match the versions used for the reported results:

```bash
python tools/verify_checksums.py
```

It sets aside the comment header at the top of each script and compares the rest with a stored checksum.
