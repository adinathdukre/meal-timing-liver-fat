# ===== HEADER (added for GitHub; not in the original VM file. See tools/verify_checksums.py) =====
# File   : pipeline/10_refine_nutrition_cohort.py
# Role   : Check (optional)
# What   : Check nutrient completeness and macronutrient energy ratios at the night level.
# Input  : paired_nights.parquet, primary_cohort.parquet
# Output : printed only
# Run    : python 10_refine_nutrition_cohort.py   (from the audit_20260918 folder; see README "How to run")
# Data   : runs only inside the HPP research environment; no data is stored in this repository.
# ===== END HEADER =====
from pathlib import Path
import pandas as pd,numpy as np,json
out=Path('/home/ec2-user/studies/meal-timing-liver-fat/audit_20260918');root=Path('/home/ec2-user/studies/hpp_datasets');K=['cohort','participant_id','research_stage']
n=pd.read_parquet(out/'paired_nights.parquet');c=pd.read_parquet(out/'primary_cohort.parquet')
print('TIMING QUANTILES',c[['M50','D50']].quantile([0,.01,.25,.5,.75,.99,1]).round(3).to_dict())
required=['calories_kcal','lipid_g','protein_g','dietary_fiber_g','carbohydrate_g'];n=n.dropna(subset=required);n['fat_pct']=900*n.lipid_g/n.calories_kcal;n['protein_pct']=400*n.protein_g/n.calories_kcal;n['carb_pct']=400*n.carbohydrate_g/n.calories_kcal
print('COMPLETE NUTRITION NIGHTS',len(n),'2N PEOPLE',int(n.groupby(K,observed=True).size().ge(2).sum()))
print('MACRO PCT Q',n[['fat_pct','protein_pct','carb_pct']].quantile([0,.01,.5,.99,1]).round(2).to_dict())
print('NUTRIENT SUM ENERGY RATIO',((9*n.lipid_g+4*n.protein_g+4*n.carbohydrate_g)/n.calories_kcal).quantile([0,.01,.5,.99,1]).round(3).tolist())
for ds in ['lifestyle_and_environment','sociodemographics','events']:
 print('METADATA',ds,[str(p.relative_to(root)) for p in (root/ds).rglob('*.csv')])
