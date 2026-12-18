# ===== HEADER (added for GitHub; not in the original VM file. See tools/verify_checksums.py) =====
# File   : pipeline/08_construct_cohort.py
# Role   : REQUIRED step 3 of 4
# What   : Build the analysis cohort. Keeps baseline nights with a verified onset and 2-14 h sleep, a
#          liver scan (median of >=2 attenuation readings) within 0-14 days, and a usable 24 h food log
#          before sleep. Groups food items into eating occasions (30 min), defines M = clock time of the
#          last occasion >=50 kcal (also 0/25/100 kcal versions) and D = S - M in hours, then averages
#          nights per person and adds covariates.
# Input  : sleep_onset_validation.parquet, liver_ultrasound, diet_logging_events, events, anthropometrics,
#          body_composition, lifestyle_and_environment, sociodemographics
# Output : paired_nights.parquet (8,919 nights / 4,136 people), participant_cohort_all_nights.parquet,
#          primary_cohort.parquet, cohort_flow.json, protocol_before_models.json
# Run    : python 08_construct_cohort.py   (from the audit_20260918 folder; see README "How to run")
# Data   : runs only inside the HPP research environment; no data is stored in this repository.
# ===== END HEADER =====
from pathlib import Path
import json,pandas as pd,numpy as np,pyarrow.parquet as pq
root=Path('/home/ec2-user/studies/hpp_datasets');out=Path('/home/ec2-user/studies/meal-timing-liver-fat/audit_20260918')
K=['cohort','participant_id','research_stage']
protocol={'stage':'baseline feasibility cohort, before outcome association','baseline':'00_00_visit','onset_agreement_seconds':30,'warnings':'none','liver_replicates_min':2,'lag_days':[0,14],'diet_window_hours':24,'energy_kcal':[500,5000],'occasions_min':3,'reporting_span_hours_min':8,'occasion_grouping':'within 30 minutes of first item, no chaining','primary_final_occasion_kcal':50,'night_eating':'exclude positive calories between onset and study end','timezone':'exclude window if local and collection wall times differ','note':'Food completeness is a proxy, not independently validated. Ultrasound acquisition QC remains limited.'}
(out/'protocol_before_models.json').write_text(json.dumps(protocol,indent=2))
def read(ds,file=None):return pq.read_table(root/ds/(file or ds+'.parquet')).to_pandas(ignore_metadata=True)
s=pd.read_parquet(out/'sleep_onset_validation.parquet'); s=s[s.research_stage.eq('00_00_visit')].copy()
flow={'baseline_sleep_nights':len(s)}
s=s[s.onset_verified & s.clean_warning].copy();flow['verified_warning_free']=len(s)
s=s[s.total_sleep_time.between(7200,50400)].copy();flow['sleep_2to14h']=len(s)
l=read('liver_ultrasound');l=l[l.research_stage.eq('00_00_visit')].copy();l['att']=pd.to_numeric(l.attenuation_coefficient_qbox,errors='coerce');l=l[np.isfinite(l.att)&l.att.gt(0)]
lv=l.groupby(K,observed=True).agg(attenuation=('att','median'),replicates=('att','size'),att_min=('att','min'),att_max=('att','max'),liver_date=('collection_date','min')).reset_index();lv=lv[lv.replicates.ge(2)]
s=s.merge(lv,on=K,validate='many_to_one');flow['with_valid_liver']=len(s)
s['lag_days']=(s.study_start_time.dt.tz_localize(None).dt.normalize()-pd.to_datetime(s.liver_date).dt.normalize()).dt.days
s=s[s.lag_days.between(0,14)].copy();flow['aligned_liver_14d']=len(s)
cols=K+['collection_timestamp','local_timestamp','calories_kcal','carbohydrate_g','lipid_g','protein_g','dietary_fiber_g','alcohol_g']
d=pq.read_table(root/'diet_logging/diet_logging_events.parquet',columns=cols).to_pandas(ignore_metadata=True);d=d[d.research_stage.eq('00_00_visit')]
d=d.merge(s[K].drop_duplicates(),on=K,how='inner',validate='many_to_one')
d['ns']=d.collection_timestamp.astype('datetime64[ns, Asia/Jerusalem]').astype('int64')
d['badtime']=(d.local_timestamp-d.collection_timestamp.dt.tz_localize(None)).dt.total_seconds().abs().gt(1)
G={k:g.sort_values('ns') for k,g in d.groupby(K,observed=True)}
rows=[]; reasons={}; nutrients=['calories_kcal','carbohydrate_g','lipid_g','protein_g','dietary_fiber_g','alcohol_g']
for k,sg in s.groupby(K,observed=True):
 g=G.get(k)
 if g is None:reasons['no_diet']=reasons.get('no_diet',0)+len(sg);continue
 t=g.ns.to_numpy(); starts=[];ends=[];cals=[]; pos=0
 while pos<len(g):
  stop=np.searchsorted(t,t[pos]+1800*1000000000,side='right');starts.append(t[pos]);ends.append(t[stop-1]);cals.append(g.calories_kcal.iloc[pos:stop].sum(min_count=1));pos=stop
 starts=np.array(starts);ends=np.array(ends);cals=np.array(cals)
 for _,r in sg.iterrows():
  on=r.event_onset.value; finish=r.study_end_time.value; left=on-24*3600*1000000000
  a=np.searchsorted(t,left,side='left');b=np.searchsorted(t,on,side='right');z=g.iloc[a:b]
  reason=None
  if len(z)==0:reason='no_previous24h_diet'
  elif z.badtime.any():reason='timezone_disagreement'
  elif z.calories_kcal.isna().any() or z.calories_kcal.lt(0).any():reason='invalid_item_energy'
  elif not 500<=z.calories_kcal.sum()<=5000:reason='energy_outside_500_5000'
  elif ((z.ns.max()-z.ns.min())/3.6e12)<8:reason='reporting_span_under8h'
  elif g.loc[(g.ns>on)&(g.ns<finish),'calories_kcal'].fillna(0).gt(0).any():reason='intake_during_recorded_sleep'
  mask=(starts>=left)&(ends<=on)&(cals>0)
  if reason is None and mask.sum()<3:reason='under3_occasions'
  if reason:
   reasons[reason]=reasons.get(reason,0)+1;continue
  rec={**{c:r[c] for c in K},'array_index':r.array_index,'onset':r.event_onset,'attenuation':r.attenuation,'lag_days':r.lag_days,'sleep_hours':r.total_sleep_time/3600,'ahi':r.ahi}
  for c in nutrients:rec[c]=z[c].sum(min_count=len(z))
  for threshold in [0,25,50,100]:
   ok=mask&(cals>=threshold)
   if ok.any():
    last=np.flatnonzero(ok)[-1]; mt=pd.Timestamp(int(ends[last]),tz='UTC').tz_convert('Asia/Jerusalem');hour=mt.hour+mt.minute/60+mt.second/3600
    rec['M'+str(threshold)]=hour if hour>=12 else hour+24;rec['D'+str(threshold)]=(on-ends[last])/3.6e12
  rows.append(rec)
n=pd.DataFrame(rows);n=n.dropna(subset=['M50','D50']);(out/'paired_nights.parquet').write_bytes(n.to_parquet(index=False))
flow['paired_nights']=len(n);flow['paired_people']=len(n[K].drop_duplicates());flow['exclusion_reasons_ordered']=reasons
num=['attenuation','lag_days','sleep_hours','ahi']+nutrients+['M'+str(x) for x in [0,25,50,100]]+['D'+str(x) for x in [0,25,50,100]]
c=n.groupby(K,observed=True)[num].mean().reset_index();counts=n.groupby(K,observed=True).size().rename('n_nights').reset_index();c=c.merge(counts,on=K)
for minimum in [1,2,3]:flow['people_ge_'+str(minimum)+'_nights']=int(c.n_nights.ge(minimum).sum())
configs=[('events','events.parquet',['age_at_research_stage','sex']),('anthropometrics','anthropometrics.parquet',['bmi']),('body_composition','body_composition.parquet',['total_scan_vat_area']),('lifestyle_and_environment','lifestyle_and_environment.parquet',['sleep_chronotype','smoking_current_status','alcohol_current_frequency','activity_moderate_days_weekly','activity_moderate_minutes_daily']),('sociodemographics','ukbb.parquet',['domestic_job_shifts','domestic_job_night_shift'])]
for ds,file,fields in configs:
 x=read(ds,file);x=x[x.research_stage.eq('00_00_visit')]; fields=[f for f in fields if f in x]
 def unique_value(v):
  v=v.dropna().unique();return v[0] if len(v)==1 else np.nan
 x=x.groupby(K,observed=True)[fields].agg(unique_value).reset_index();c=c.merge(x,on=K,how='left',validate='one_to_one')
(out/'participant_cohort_all_nights.parquet').write_bytes(c.to_parquet(index=False))
primary=c[c.n_nights.ge(2)].copy();(out/'primary_cohort.parquet').write_bytes(primary.to_parquet(index=False))
flow['covariate_nonmissing_primary']=primary.notna().sum().to_dict()
(out/'cohort_flow.json').write_text(json.dumps(flow,indent=2,default=int))
print(json.dumps({k:v for k,v in flow.items() if k!='covariate_nonmissing_primary'},indent=2))
print('COVARIATES',primary[['age_at_research_stage','sex','bmi','sleep_chronotype','smoking_current_status','alcohol_current_frequency','domestic_job_shifts']].notna().sum().to_dict())
