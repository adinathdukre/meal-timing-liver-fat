# ===== HEADER (added for GitHub; not in the original VM file. See tools/verify_checksums.py) =====
# File   : pipeline/05_validate_onset.py
# Role   : Check (optional)
# What   : Compare sleep onset taken from the first 'Sleep' event with study start time + sleep latency,
#          to confirm both give the same onset.
# Input  : sleep.parquet, event_resolver.json
# Output : printed comparison only
# Run    : python 05_validate_onset.py   (from the audit_20260918 folder; see README "How to run")
# Data   : runs only inside the HPP research environment; no data is stored in this repository.
# ===== END HEADER =====
from pathlib import Path
import json,pandas as pd,pyarrow.parquet as pq
root=Path('/home/ec2-user/studies/hpp_datasets');out=Path('/home/ec2-user/studies/meal-timing-liver-fat/audit_20260918')
s=pq.read_table(root/'sleep/sleep.parquet').to_pandas(ignore_metadata=True)
res=json.loads((out/'event_resolver.json').read_text()); ref=s.events_time_series.dropna().astype(str).iloc[0]
p=Path(res['resolved_prefix'])/Path(ref).name
e=pd.read_parquet(p).reset_index()
print('UNIQUE EVENT FILE REFERENCES',s.events_time_series.nunique())
print('EVENT INDEX TIME TYPE',str(e.collection_timestamp.dtype))
print('ALL EVENT LABELS',list(e.event.cat.categories))
keys=['participant_id','cohort','research_stage','array_index']
print('EVENT FILE UNIQUE NIGHT KEYS',len(e[keys].drop_duplicates()))
for lab in ['Sleep','Light Sleep','Deep Sleep','REM']:
 z=e[e.event.astype(str)==lab]
 if len(z):
  first=z.sort_values('collection_timestamp').groupby(keys,observed=True).first().reset_index()
  m=first.merge(s[keys+['study_start_time','sleep_latency']],on=keys)
  delta=(m.collection_timestamp-m.study_start_time).dt.total_seconds()-m.sleep_latency
  print('ONSET COMPARE',lab,'n=',int(delta.notna().sum()),'delta_seconds=',delta.quantile([0,.5,.95,1]).to_dict(),'exact=',int((delta.abs()<1).sum()))
  print('START VALUES',z.start.quantile([0,.5,1]).to_dict())
