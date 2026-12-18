# ===== HEADER (added for GitHub; not in the original VM file. See tools/verify_checksums.py) =====
# File   : pipeline/06_validate_all_nights.py
# Role   : REQUIRED step 2 of 4
# What   : For every night, take the first sleep event as sleep onset (S), check it against the summary
#          onset (within 30 s), check device warnings, and save one validated row per night.
# Input  : sleep.parquet, sleep event files, event_resolver.json
# Output : sleep_onset_validation.parquet (night level), onset_validation_summary.json
# Run    : python 06_validate_all_nights.py   (from the audit_20260918 folder; see README "How to run")
# Data   : runs only inside the HPP research environment; no data is stored in this repository.
# ===== END HEADER =====
from pathlib import Path
import json,pandas as pd,numpy as np,pyarrow.parquet as pq
root=Path('/home/ec2-user/studies/hpp_datasets');out=Path('/home/ec2-user/studies/meal-timing-liver-fat/audit_20260918')
s=pq.read_table(root/'sleep/sleep.parquet').to_pandas(ignore_metadata=True)
keys=['participant_id','cohort','research_stage','array_index']; resolver=json.loads((out/'event_resolver.json').read_text()); blocks=[]
labels=['Sleep','Light Sleep','Deep Sleep','REM']
for n,ref in enumerate(s.events_time_series.dropna().unique()):
 p=Path(resolver['resolved_prefix'])/Path(ref).name
 e=pq.read_table(p,columns=keys+['collection_timestamp','event','start'],filters=[('event','in',labels)]).to_pandas(ignore_metadata=True)
 e=e.sort_values('collection_timestamp').drop_duplicates(keys)
 blocks.append(e[keys+['collection_timestamp','start']].rename(columns={'collection_timestamp':'event_onset','start':'event_offset'}))
 print('EVENT FILE',n+1,'nights',len(e),flush=True)
a=pd.concat(blocks).drop_duplicates(keys)
v=s.merge(a,on=keys,how='left',validate='one_to_one')
v['summary_onset']=v.study_start_time+pd.to_timedelta(v.sleep_latency,unit='s')
v['onset_delta_s']=(v.event_onset-v.summary_onset).dt.total_seconds()
v['origin_delta_s']=(v.event_onset-v.study_start_time).dt.total_seconds()-v.event_offset
v['plausible_onset']=v.event_onset.between(v.study_start_time,v.study_end_time)
v['clean_warning']=v.warnings.apply(lambda x:len(x)==0 if hasattr(x,'__len__') else False)
v['onset_verified']=v.plausible_onset & v.onset_delta_s.abs().le(30) & v.origin_delta_s.abs().le(1)
(out/'sleep_onset_validation.parquet').write_bytes(v.to_parquet(index=False))
result={'summary_rows':len(v),'event_onset_available':int(v.event_onset.notna().sum()),'summary_onset_available':int(v.summary_onset.notna().sum()),'delta_seconds_quantiles':v.onset_delta_s.quantile([0,.01,.5,.99,1]).to_dict(),'within_30s':int(v.onset_delta_s.abs().le(30).sum()),'origin_consistent':int(v.origin_delta_s.abs().le(1).sum()),'onset_verified':int(v.onset_verified.sum()),'verified_warning_free':int((v.onset_verified & v.clean_warning).sum()),'research_stages':v.research_stage.value_counts().to_dict()}
(out/'onset_validation_summary.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
