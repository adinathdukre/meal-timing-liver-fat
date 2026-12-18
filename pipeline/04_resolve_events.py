from pathlib import Path
import pandas as pd,pyarrow.parquet as pq,json
root=Path('/home/ec2-user/studies/hpp_datasets');out=Path('/home/ec2-user/studies/meal-timing-liver-fat/audit_20260918')
s=pq.read_table(root/'sleep/sleep.parquet').to_pandas(ignore_metadata=True)
ref=str(s.events_time_series.dropna().iloc[0]); rp=Path(ref)
print('REFERENCE',{'absolute':rp.is_absolute(),'parts':len(rp.parts),'suffix':rp.suffix})
print('SLEEP SUBDIRECTORIES',[p.name for p in (root/'sleep').iterdir() if p.is_dir()])
candidates=[rp,root/rp,root/'sleep'/rp]
for key in ['sleep/','hpp_datasets/']:
 if key in ref:candidates.append((root if key=='sleep/' else root)/ref.split(key,1)[1] if key=='hpp_datasets/' else root/('sleep/'+ref.split(key,1)[1]))
found=next((p for p in candidates if p.is_file()),None)
if found is None: found=next((root/'sleep').rglob(rp.name),None)
if found:
 e=pd.read_parquet(found); print('EVENT FIELDS',[(str(c),str(e[c].dtype)) for c in e.columns]);print('INDEX',e.index.names,str(e.index.dtype))
 print('EVENT CATEGORIES',{c:e[c].astype(str).value_counts().head(12).to_dict() for c in e.columns if str(e[c].dtype) in ['object','category','string']})
 (out/'event_resolver.json').write_text(json.dumps({'reference_prefix':str(rp.parent),'resolved_prefix':str(found.parent)}))
else:print('EVENT NOT FOUND UNDER SLEEP')
print('DIET TIME TYPES',[(f.name,str(f.type)) for f in pq.read_schema(root/'diet_logging/diet_logging_events.parquet') if 'time' in f.name or 'date' in f.name])
