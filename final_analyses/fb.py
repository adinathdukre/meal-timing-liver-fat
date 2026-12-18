# ===== HEADER (added for GitHub; not in the original VM file. See tools/verify_checksums.py) =====
# File   : final_analyses/fb.py
# Role   : Final analyses
# What   : B1: which lifestyle covariate moves the clock estimate in the 1,339 sample (chronotype). B2:
#          include people with missing alcohol as their own category.
# Input  : common_head.py
# Output : followup_estimates.csv
# Run    : python fb.py   (from the final_analyses output folder)
# Data   : runs only inside the HPP research environment; no data is stored in this repository.
# ===== END HEADER =====
# Follow-up checks (2026-11-28): which lifestyle covariate moves the clock estimate; missing-alcohol inclusion.
exec(open('common_head.py').read())
Z = 1.959964
rows = []
def f(tag, a, timing, cont=(), cat=None):
    cat = cats if cat is None else cat
    cols = core + list(cat) + timing + list(cont) + ['attenuation']
    a = a.dropna(subset=cols); X = design(a, core + timing + list(cont), list(cat)); r = ols(a.attenuation, X)
    s = []
    for t in timing:
        j = X.columns.get_loc(t); b = float(r['b'][j]); se = float(r['se'][j]); p_ = float(2*stats.norm.sf(abs(b/se)))
        s.append('%s=%.5f[%.5f,%.5f]p%.3f' % (t, b, b-Z*se, b+Z*se, p_)); rows.append({'analysis': tag, 'n': len(a), 'term': t, 'beta': b, 'low': b-Z*se, 'high': b+Z*se, 'p': p_})
    print(tag, len(a), ' '.join(s))
S = cc.dropna(subset=['bmi', 'total_scan_vat_area', 'activity'] + extra_cats).copy()
J = ['M50', 'D50']
f('B1_common|core', S, J)
f('B1_common|+activity', S, J, ['activity'])
for v in extra_cats:
    f('B1_common|+' + v, S, J, (), cats + [v])
f('B1_common|all_lifestyle', S, J, ['activity'], cats + extra_cats)
for v in extra_cats:
    f('B1_full|+' + v, cc, J, (), cats + [v])
    f('B1_full_same_sample|core_for_' + v, cc.dropna(subset=[v]), J)
c2 = c.copy(); c2['alcohol_current_frequency'] = c2['alcohol_current_frequency'].fillna(-1)
for k, t in {'clock_only': ['M50'], 'gap_only': ['D50'], 'joint': J}.items():
    f('B2_all2471_alcohol_missing_category|' + k, c2, t)
f('B2_all2471_no_alcohol|joint', c, J, (), ['sex'])
f('B2_dropped460_no_alcohol|joint', c2[c2.alcohol_current_frequency.eq(-1)], J, (), ['sex'])
f('B2_dropped460_no_alcohol|clock_only', c2[c2.alcohol_current_frequency.eq(-1)], ['M50'], (), ['sex'])
pd.DataFrame(rows).to_csv('followup_estimates.csv', index=False)
print('DONE')
