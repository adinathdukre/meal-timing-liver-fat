# ===== HEADER (added for GitHub; not in the original VM file. See tools/verify_checksums.py) =====
# File   : pipeline/12_primary_models.py
# Role   : REQUIRED step 4 of 4 (main results)
# What   : Main analysis. Keeps nights with complete, plausible nutrients, averages them per person (>=2
#          nights -> 2,471 people), keeps complete core covariates (2,011 people), and fits OLS of liver
#          attenuation on M only, D only, and M + D together, with HC3 robust 95% CIs. Core covariates:
#          age, age^2, sex, energy, fat %, protein %, alcohol frequency. Also runs the planned sensitivity
#          models (expanded lifestyle, BMI, VAT, sleep hours, AHI<30, 1/3 nights, 25/100 kcal, fiber,
#          spline).
# Input  : paired_nights.parquet, participant_cohort_all_nights.parquet
# Output : model_results.json, model_protocol.json, model_complete_cases.parquet (stay on the VM)
# Run    : python 12_primary_models.py   (from the audit_20260918 folder; see README "How to run")
# Data   : runs only inside the HPP research environment; no data is stored in this repository.
# ===== END HEADER =====
from pathlib import Path
import json,io,numpy as np,pandas as pd
from scipy import stats
out=Path('/home/ec2-user/studies/meal-timing-liver-fat/audit_20260918');K=['cohort','participant_id','research_stage']
protocol={'frozen_before_outcome_models':True,'analysis':'participant-level baseline cross-sectional association','minimum_nights':2,'nutrient_complete_same_nights':['energy','fat','protein','carbohydrate'],'macro_energy_ratio':[0.5,1.5],'core':['age_linear_quadratic','sex','energy','fat_energy_percent','protein_energy_percent','alcohol_frequency_categorical'],'expanded':['smoking','chronotype','moderate_activity','shiftwork'],'missing':'complete case per comparison; negative questionnaire codes missing','uncertainty':'OLS HC3 normal-based 95 percent CI','sensitivities':['1 and 3 nights','25 and 100 kcal final occasion','BMI','VAT','sleep duration','AHI below30','fiber complete nights'],'shape':'joint restricted cubic spline; four empirical knots 5 35 65 95 percent','no_p_value_selection':True}
(out/'model_protocol.json').write_text(json.dumps(protocol,indent=2))
raw=pd.read_parquet(out/'paired_nights.parquet');p=pd.read_parquet(out/'participant_cohort_all_nights.parquet')
required=['calories_kcal','lipid_g','protein_g','carbohydrate_g'];n=raw.dropna(subset=required).copy()
ratio=(9*n.lipid_g+4*n.protein_g+4*n.carbohydrate_g)/n.calories_kcal
n=n[ratio.between(.5,1.5)&n[required].ge(0).all(axis=1)].copy()
n['fat_pct']=900*n.lipid_g/n.calories_kcal;n['protein_pct']=400*n.protein_g/n.calories_kcal
cov=['age_at_research_stage','sex','bmi','total_scan_vat_area','sleep_chronotype','smoking_current_status','alcohol_current_frequency','activity_moderate_days_weekly','activity_moderate_minutes_daily','domestic_job_shifts']
cats=['sex','alcohol_current_frequency'];extra_cats=['sleep_chronotype','smoking_current_status','domestic_job_shifts']
for col in cats+extra_cats:p[col]=pd.to_numeric(p[col],errors='coerce').where(lambda x:x.ge(0))
def aggregate(z,minimum=2):
 num=['attenuation','lag_days','sleep_hours','ahi']+required+['dietary_fiber_g','fat_pct','protein_pct']+['M'+str(t) for t in [0,25,50,100]]+['D'+str(t) for t in [0,25,50,100]]
 a=z.groupby(K,observed=True)[num].mean();a['n_nights']=z.groupby(K,observed=True).size();a=a[a.n_nights.ge(minimum)].reset_index().merge(p[K+cov],on=K,validate='one_to_one')
 a['age']=(a.age_at_research_stage-55)/10;a['age2']=a.age**2;a['energy']=a.calories_kcal/1000
 a['fat']=a.fat_pct/10;a['protein']=a.protein_pct/10;a['fiber']=a.dietary_fiber_g/(a.calories_kcal/1000)
 days=a.activity_moderate_days_weekly.where(a.activity_moderate_days_weekly.between(0,7));minutes=a.activity_moderate_minutes_daily.where(a.activity_moderate_minutes_daily.between(0,1440));minutes=minutes.mask(days.eq(0),0);a['activity']=days*minutes/60
 return a
core=['age','age2','energy','fat','protein'];c=aggregate(n);cc=c.dropna(subset=core+cats+['M50','D50','attenuation']).copy()
assert not cc.participant_id.duplicated().any(), 'Duplicate participants across cohorts'
(out/'model_complete_cases.parquet').write_bytes(cc.to_parquet(index=False))
def design(a,continuous,categorical):
 X=pd.DataFrame({'Intercept':np.ones(len(a))},index=a.index)
 for col in continuous:X[col]=a[col].astype(float)
 for col in categorical:
  dm=pd.get_dummies(a[col].astype(str),prefix=col,drop_first=True,dtype=float);X=pd.concat([X,dm],axis=1)
 return X
def ols(y,X):
 A=np.asarray(X,float);y=np.asarray(y,float);assert np.isfinite(A).all() and np.isfinite(y).all()
 assert np.linalg.matrix_rank(A)==A.shape[1],('rank deficient',X.columns.tolist())
 b=np.linalg.lstsq(A,y,rcond=None)[0];bread=np.linalg.inv(A.T@A);e=y-A@b;h=np.einsum('ij,jk,ik->i',A,bread,A);w=(e/(1-h))**2;V=bread@(A.T@(A*w[:,None]))@bread;se=np.sqrt(np.diag(V));ssr=float(e@e)
 assert np.max(np.abs(A.T@e))<1e-5
 return {'b':b,'V':V,'se':se,'e':e,'ssr':ssr,'r2':1-ssr/np.sum((y-y.mean())**2),'hmax':float(h.max()),'X':X}
results=[];details={}
def fit(name,a,timing=['M50','D50'],add=[],addcats=[]):
 cols=core+cats+timing+add+addcats+['attenuation'];a=a.dropna(subset=cols);X=design(a,core+timing+add,cats+addcats);r=ols(a.attenuation,X)
 rec={'model':name,'n':len(a),'r2':r['r2'],'max_leverage':r['hmax']}
 for t in timing:
  j=X.columns.get_loc(t);b=r['b'][j];se=r['se'][j];rec[t]={'beta':float(b),'low':float(b-1.959964*se),'high':float(b+1.959964*se),'p':float(2*stats.norm.sf(abs(b/se)))}
 results.append(rec);details[name]=r;return a,r
fit('clock_only',cc,['M50']);fit('gap_only',cc,['D50']);_,joint=fit('joint',cc)
X0=design(cc,core,cats);rm=ols(cc.M50,X0)['e'];rd=ols(cc.D50,X0)['e'];r=float(np.corrcoef(rm,rd)[0,1]);vifs={}
for t in ['M50','D50']:
 vifs[t]=float(1/(1-ols(cc[t],joint['X'].drop(columns=t))['r2']))
quad=pd.crosstab(cc.M50.ge(cc.M50.median()),cc.D50.lt(cc.D50.median())).to_numpy().tolist()
diagnostics={'nutrition_nights':len(n),'nutrition_2night_people':len(c),'core_complete_people':len(cc),'raw_corr':float(cc[['M50','D50']].corr().iloc[0,1]),'residual_corr':r,'timing_vif':vifs,'median_quadrants_rows_lateclock_cols_shortgap':quad,'clock_median':float(cc.M50.median()),'gap_median':float(cc.D50.median()),'partial_r2_add_gap':(details['clock_only']['ssr']-joint['ssr'])/details['clock_only']['ssr'],'partial_r2_add_clock':(details['gap_only']['ssr']-joint['ssr'])/details['gap_only']['ssr']}
expanded=cc.dropna(subset=['activity']+extra_cats);fit('expanded_core_same_sample',expanded);fit('expanded',expanded,add=['activity'],addcats=extra_cats)
for label,extra in [('bmi',['bmi']),('vat',['total_scan_vat_area']),('sleep_duration',['sleep_hours'])]:
 a=cc.dropna(subset=extra);fit(label+'_core_same_sample',a);fit(label,a,add=extra)
fit('ahi_below30',cc[cc.ahi.lt(30)])
for minimum in [1,3]:fit('min_'+str(minimum)+'_nights',aggregate(n,minimum))
for threshold in [25,100]:
 nn=n.dropna(subset=['M'+str(threshold),'D'+str(threshold)]);aa=aggregate(nn);fit('threshold_'+str(threshold),aa,['M'+str(threshold),'D'+str(threshold)])
fib=aggregate(n.dropna(subset=['dietary_fiber_g']));fit('fiber_core_same_sample',fib);fit('fiber',fib,add=['fiber'])
# Prespecified spline sensitivity on exactly the primary complete cases.
sp=cc.copy();nonlinear=[];knots={}
for t in ['M50','D50']:
 k=np.quantile(sp[t],[.05,.35,.65,.95]);knots[t]=k.tolist();x=sp[t].to_numpy()
 for j in [0,1]:
  name=t+'_nl'+str(j);sp[name]=(np.maximum(x-k[j],0)**3-(k[-1]-k[j])/(k[-1]-k[-2])*np.maximum(x-k[-2],0)**3+(k[-2]-k[j])/(k[-1]-k[-2])*np.maximum(x-k[-1],0)**3)/(k[-1]-k[0])**2;nonlinear.append(name)
Xs=design(sp,core+['M50','D50']+nonlinear,cats);rs=ols(sp.attenuation,Xs);idx=[Xs.columns.get_loc(z) for z in nonlinear];b=rs['b'][idx];V=rs['V'][np.ix_(idx,idx)];wald=float(b@np.linalg.inv(V)@b);diagnostics['nonlinearity']={'wald':wald,'df':4,'p':float(stats.chi2.sf(wald,4)),'knots':knots,'spline_r2':rs['r2']}
summary={x:{'n':int(cc[x].notna().sum()),'mean':float(cc[x].mean()),'sd':float(cc[x].std()),'q25':float(cc[x].quantile(.25)),'median':float(cc[x].median()),'q75':float(cc[x].quantile(.75))} for x in ['attenuation','M50','D50','calories_kcal','age_at_research_stage','bmi','fat_pct','protein_pct','n_nights']}
(out/'model_results.json').write_text(json.dumps({'diagnostics':diagnostics,'descriptives':summary,'models':results},indent=2))
print('DIAGNOSTICS',json.dumps(diagnostics))
print('MODEL N M_beta[95CI] D_beta[95CI]')
for z in results:
 ts=[k for k in z if k.startswith('M') or k.startswith('D')];print(z['model'],z['n'],*[k+':'+','.join(format(z[k][v],'.5f') for v in ['beta','low','high','p']) for k in ts])
