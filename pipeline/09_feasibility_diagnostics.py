# ===== HEADER (added for GitHub; not in the original VM file. See tools/verify_checksums.py) =====
# File   : pipeline/09_feasibility_diagnostics.py
# Role   : Check (optional)
# What   : Descriptive checks of the >=2-night cohort: distributions, M-D correlation, covariate coding,
#          available packages.
# Input  : primary_cohort.parquet
# Output : printed only
# Run    : python 09_feasibility_diagnostics.py   (from the audit_20260918 folder; see README "How to run")
# Data   : runs only inside the HPP research environment; no data is stored in this repository.
# ===== END HEADER =====
from pathlib import Path
import pandas as pd,numpy as np,json,importlib.util
out=Path('/home/ec2-user/studies/meal-timing-liver-fat/audit_20260918')
c=pd.read_parquet(out/'primary_cohort.parquet')
print('PRIMARY N',len(c))
for x in ['M50','D50','attenuation','n_nights','calories_kcal','age_at_research_stage','bmi','total_scan_vat_area','activity_moderate_days_weekly','activity_moderate_minutes_daily']:
 print(x,'N',c[x].notna().sum(),'Q',c[x].quantile([0,.25,.5,.75,1]).round(3).tolist())
print('TIMING CORRELATION',c[['M50','D50']].corr().round(4).to_dict())
for x in ['sex','sleep_chronotype','smoking_current_status','alcohol_current_frequency','domestic_job_shifts','domestic_job_night_shift']:
 print(x,c[x].value_counts(dropna=False).to_dict())
print('PACKAGES',{x:importlib.util.find_spec(x) is not None for x in ['statsmodels','scipy','matplotlib','patsy']})
print('NUTRIENT NONMISSING',c[['calories_kcal','lipid_g','protein_g','carbohydrate_g','dietary_fiber_g','alcohol_g']].notna().sum().to_dict())
