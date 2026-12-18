from pathlib import Path
import pandas as pd
root=Path('/home/ec2-user/studies/hpp_datasets')
for ds in ['lifestyle_and_environment','sociodemographics']:
 p=next((root/ds).rglob('*.csv'));d=pd.read_csv(p);mask=d.astype(str).apply(lambda v:v.str.contains('smoking_current_status|alcohol_current_frequency|sleep_chronotype|domestic_job_shifts|activity_moderate',case=False)).any(axis=1)
 print(ds,d[mask].to_string(index=False))
