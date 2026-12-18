A='/home/ec2-user/studies/meal-timing-liver-fat/audit_20260918'
s=open(A+'/12_primary_models.py').read()
o="out=Path('%s')"%A
assert s.count(o)==1
s=s.replace(o,"src=Path('%s');out=Path('.')"%A)
for f in ['paired_nights','participant_cohort_all_nights']:
    assert s.count("out/'"+f)==1
    s=s.replace("out/'"+f,"src/'"+f)
open('12_rerun.py','w').write(s)
h=s.split('results=[];details={}')[0]
open('common_head.py','w').write(h)
print('ok',len(s),len(h))
