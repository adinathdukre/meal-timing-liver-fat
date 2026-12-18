# ===== HEADER (added for GitHub; not in the original VM file. See tools/verify_checksums.py) =====
# File   : pipeline/11_covariate_coding.py
# Role   : Check (optional)
# What   : Print the HPP data-dictionary rows for the questionnaire covariates, to see how answers are
#          coded.
# Input  : HPP metadata .csv files
# Output : printed only
# Run    : python 11_covariate_coding.py   (from the audit_20260918 folder; see README "How to run")
# Data   : runs only inside the HPP research environment; no data is stored in this repository.
# ===== END HEADER =====
from pathlib import Path
import pandas as pd
root=Path('/home/ec2-user/studies/hpp_datasets')
for ds in ['lifestyle_and_environment','sociodemographics']:
 p=next((root/ds).rglob('*.csv'));d=pd.read_csv(p);mask=d.astype(str).apply(lambda v:v.str.contains('smoking_current_status|alcohol_current_frequency|sleep_chronotype|domestic_job_shifts|activity_moderate',case=False)).any(axis=1)
 print(ds,d[mask].to_string(index=False))
