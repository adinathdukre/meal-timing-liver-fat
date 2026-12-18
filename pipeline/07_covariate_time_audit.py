# ===== HEADER (added for GitHub; not in the original VM file. See tools/verify_checksums.py) =====
# File   : pipeline/07_covariate_time_audit.py
# Role   : Exploration (optional)
# What   : List the covariate fields available (age, sex, BMI, VAT, chronotype, smoking, alcohol,
#          activity, shift work) and check the diet timestamps and energy values.
# Input  : hpp_datasets/* covariate tables, diet_logging_events.parquet
# Output : covariate_schema.json, printed checks
# Run    : python 07_covariate_time_audit.py   (from the audit_20260918 folder; see README "How to run")
# Data   : runs only inside the HPP research environment; no data is stored in this repository.
# ===== END HEADER =====
from pathlib import Path
import json,pandas as pd,pyarrow.parquet as pq
root=Path('/home/ec2-user/studies/hpp_datasets');out=Path('/home/ec2-user/studies/meal-timing-liver-fat/audit_20260918')
report={}
for ds in ['events','population','anthropometrics','body_composition','lifestyle_and_environment','sociodemographics','.config']:
 report[ds]={}
 for p in (root/ds).glob('*.parquet'):
  fields=pq.read_schema(p).names;report[ds][p.name]=fields
  sel=[n for n in fields if any(w in n for w in ['age','sex','bmi','chronotype','smoking_current_status','alcohol_current_frequency','activity_moderate','job_shift','job_night','vat_area'])]
  print(ds,p.name,sel)
print('CONFIG FILES',[p.name for p in (root/'.config').iterdir()])
(out/'covariate_schema.json').write_text(json.dumps(report,indent=2))
d=pq.read_table(root/'diet_logging/diet_logging_events.parquet',columns=['local_timestamp','collection_timestamp','calories_kcal']).to_pandas(ignore_metadata=True)
print('DIET MISSING',d.isna().sum().to_dict())
print('LOCAL VS COLLECTION WALLTIME HOURS',((d.local_timestamp-d.collection_timestamp.dt.tz_localize(None)).dt.total_seconds()/3600).quantile([0,.01,.5,.99,1]).to_dict())
print('ITEM ENERGY',d.calories_kcal.quantile([0,.5,.99,1]).to_dict())
