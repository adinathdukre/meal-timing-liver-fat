# ===== HEADER (added for GitHub; not in the original VM file. See tools/verify_checksums.py) =====
# File   : pipeline/03_onset_inspection.py
# Role   : Exploration (optional)
# What   : Inspect the sleep table: how often start time, sleep latency and the per-night event files are
#          present, and what the event files look like.
# Input  : hpp_datasets/sleep/sleep.parquet
# Output : event_schema.json, printed summaries
# Run    : python 03_onset_inspection.py   (from the audit_20260918 folder; see README "How to run")
# Data   : runs only inside the HPP research environment; no data is stored in this repository.
# ===== END HEADER =====
from pathlib import Path
import json,os
import pandas as pd
import pyarrow.parquet as pq
root=Path('/home/ec2-user/studies/hpp_datasets'); out=Path('/home/ec2-user/studies/meal-timing-liver-fat/audit_20260918')
s=pq.read_table(root/'sleep/sleep.parquet').to_pandas(ignore_metadata=True)
print('SLEEP VALIDITY',json.dumps({'rows':len(s),'start':int(s.study_start_time.notna().sum()),'latency':int(s.sleep_latency.notna().sum()),'events':int(s.events_time_series.notna().sum())}))
print('LATENCY',s.sleep_latency.quantile([0,.5,.95,1]).to_dict())
print('WARNINGS',s.warnings.astype(str).value_counts().head(8).to_dict())
refs=s.events_time_series.dropna().astype(str)
ref=refs.iloc[0]
print('EVENT REFERENCE SCHEME',ref.split(':')[0] if ':' in ref else 'local')
try:
 e=pd.read_parquet(ref)
 print('EVENT SCHEMA',[(str(c),str(e[c].dtype)) for c in e.columns]); print('EVENT INDEX',e.index.names,str(e.index.dtype))
 print('EVENT LABELS', {c:e[c].astype(str).value_counts().head(15).to_dict() for c in e.columns if str(c).lower() in ['event','event_type','name','stage']})
 with (out/'event_schema.json').open('w') as f:json.dump({'columns':[(str(c),str(e[c].dtype)) for c in e.columns],'index':e.index.names},f)
except Exception as x:print('EVENT READ ERROR',type(x).__name__,str(x).replace(ref,'[event reference]')[:220])
print('DIET SCHEMA',pq.read_schema(root/'diet_logging/diet_logging_events.parquet').names)
