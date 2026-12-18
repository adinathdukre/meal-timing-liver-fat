# ===== HEADER (added for GitHub; not in the original VM file. See tools/verify_checksums.py) =====
# File   : final_analyses/s0.py
# Role   : Final analyses, run first
# What   : Copy pipeline/12_primary_models.py into this folder as 12_rerun.py and cut out its first part
#          (cohort + ols + design functions) as common_head.py, so fa/fb/fc use exactly the same cohort
#          and model code.
# Input  : audit_20260918/12_primary_models.py
# Output : 12_rerun.py, common_head.py
# Run    : python s0.py   (from the final_analyses output folder)
# Data   : runs only inside the HPP research environment; no data is stored in this repository.
# ===== END HEADER =====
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
