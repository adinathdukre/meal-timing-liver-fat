# ===== HEADER (added for GitHub; not in the original VM file. See tools/verify_checksums.py) =====
# File   : pipeline/02_raw_overlap.py
# Role   : Exploration (optional)
# What   : Count how many people and visits appear in all three source datasets: diet logging, sleep
#          (WatchPAT) and liver ultrasound. Membership only, no quality checks.
# Input  : hpp_datasets/{diet_logging,sleep,liver_ultrasound}/*.parquet; schema.json from an earlier
#          schema dump (not included)
# Output : raw_overlap.json (refuses to overwrite)
# Run    : python 02_raw_overlap.py   (from the audit_20260918 folder; see README "How to run")
# Data   : runs only inside the HPP research environment; no data is stored in this repository.
# ===== END HEADER =====
from pathlib import Path
import json,pyarrow.parquet as pq
root=Path('/home/ec2-user/studies/hpp_datasets')
out=Path('/home/ec2-user/studies/meal-timing-liver-fat/audit_20260918')
sets={}; visits={}; result={}
for ds,file in [('diet_logging','diet_logging_events.parquet'),('sleep','sleep.parquet'),('liver_ultrasound','liver_ultrasound.parquet')]:
 t=pq.read_table(root/ds/file,columns=['participant_id','cohort','research_stage']).to_pandas(ignore_metadata=True)
 t=t.dropna(subset=['participant_id','cohort','research_stage']).drop_duplicates()
 sets[ds]=set(zip(t.cohort,t.participant_id))
 visits[ds]=set(zip(t.cohort,t.participant_id,t.research_stage))
 result[ds]={'people':len(sets[ds]),'person_stages':len(visits[ds])}
result['raw_three_way_people']=len(set.intersection(*sets.values()))
result['raw_three_way_person_stages']=len(set.intersection(*visits.values()))
result['warning']='Raw membership only: no nonmissing outcome, onset, date alignment or QC requirements.'
with (out/'raw_overlap.json').open('x') as f: json.dump(result,f,indent=2)
print(json.dumps(result,indent=2))
r=json.loads((out/'schema.json').read_text())
print('SLEEP TIMING CANDIDATES')
for name,typ in r['sleep']['tables']['sleep.parquet']['fields']:
 if any(w in name.lower() for w in ['timestamp','start','end','onset','latency','events_time_series']): print(name,typ)
