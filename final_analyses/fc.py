# ===== HEADER (added for GitHub; not in the original VM file. See tools/verify_checksums.py) =====
# File   : final_analyses/fc.py
# Role   : Final analyses
# What   : 'Later meal, same bedtime' contrast from the joint model (beta_M - beta_D, using the full
#          covariance): +0.0045 (0.0003 to 0.0088). Also the cohort description table (n=2,011).
# Input  : common_head.py
# Output : contrast_estimates.csv, cohort_description.csv
# Run    : python fc.py   (from the final_analyses output folder)
# Data   : runs only inside the HPP research environment; no data is stored in this repository.
# ===== END HEADER =====
# Review follow-ups (2026-11-28): later-meal-same-sleep contrast and cohort description. Aggregates only.
exec(open('common_head.py').read())
Z = 1.959964
rows = []
def con(tag, a, add=(), addc=()):
    cols = core + cats + list(addc) + ['M50', 'D50'] + list(add) + ['attenuation']
    a = a.dropna(subset=cols); X = design(a, core + ['M50', 'D50'] + list(add), cats + list(addc)); r = ols(a.attenuation, X)
    i = X.columns.get_loc('M50'); j = X.columns.get_loc('D50')
    for nm, w in [('clock', (1, 0)), ('gap', (0, 1)), ('later_meal_same_sleep', (1, -1)), ('same_meal_later_sleep', (0, 1))]:
        L = np.zeros(len(r['b'])); L[i] = w[0]; L[j] = w[1]
        b = float(L @ r['b']); se = float(np.sqrt(L @ r['V'] @ L)); p_ = float(2*stats.norm.sf(abs(b/se)))
        print('C %s n=%d %s %.5f [%.5f,%.5f] p%.3f' % (tag, len(a), nm, b, b-Z*se, b+Z*se, p_))
        rows.append({'analysis': tag, 'n': len(a), 'contrast': nm, 'beta': b, 'low': b-Z*se, 'high': b+Z*se, 'p': p_})
    print('C %s cov(M,D)=%.3e' % (tag, float(r['V'][i, j])))
con('core_2011', cc)
S = cc.dropna(subset=['bmi', 'total_scan_vat_area', 'activity'] + extra_cats).copy()
con('common1339_core', S)
con('common1339_lifestyle', S, ['activity'], extra_cats)
pd.DataFrame(rows).to_csv('contrast_estimates.csv', index=False)
# cohort description, n=2011
d = []
print('D cols', list(cc.columns))
for v in ['age', 'energy', 'fat', 'protein', 'age_at_research_stage', 'M50', 'D50', 'attenuation', 'bmi', 'total_scan_vat_area', 'calories_kcal', 'fat_pct', 'protein_pct', 'n_nights', 'sleep_hours', 'activity']:
    if v not in cc.columns: print('D missing', v); continue
    x = cc[v].dropna(); q = x.quantile([.25, .5, .75])
    d.append({'var': v, 'n': len(x), 'mean': x.mean(), 'sd': x.std(), 'q25': q[.25], 'median': q[.5], 'q75': q[.75]})
    print('D %s n=%d mean=%.3f sd=%.3f median=%.3f IQR=[%.3f,%.3f]' % (v, len(x), x.mean(), x.std(), q[.5], q[.25], q[.75]))
print('D women n=%d frac=%.4f (sex 0=female)' % ((cc.sex == 0).sum(), (cc.sex == 0).mean()))
for v in ['alcohol_current_frequency'] + list(extra_cats):
    if v in cc.columns: print('D dist', v, cc[v].value_counts(dropna=False, normalize=True).round(3).to_dict())
pd.DataFrame(d).to_csv('cohort_description.csv', index=False)
print('DONE')
