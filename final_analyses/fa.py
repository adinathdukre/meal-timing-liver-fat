# ===== HEADER (added for GitHub; not in the original VM file. See tools/verify_checksums.py) =====
# File   : final_analyses/fa.py
# Role   : Final analyses
# What   : A1: rerun headline models (n=2,011). A2: same 1,339 people with fuller DAG-based adjustment
#          (+lifestyle, BMI, VAT, sleep hours). A3: early/late clock x short/long gap groups, incl. the
#          484 discordant people. A4: kept vs dropped people (missing data). A5: correction for having
#          only 2-3 nights per person (reliability / regression calibration, 300 bootstrap reps).
# Input  : common_head.py (from s0.py)
# Output : final_estimates.csv, final_results.json (aggregates only)
# Run    : python fa.py   (from the final_analyses output folder)
# Data   : runs only inside the HPP research environment; no data is stored in this repository.
# ===== END HEADER =====
# Final-presentation analyses (2026-11-28). Reuses the frozen cohort/model code of
# audit_20260918/12_primary_models.py (loaded via common_head.py); writes only aggregates here.
import json, sys
exec(open('common_head.py').read())
Z = 1.959964
OUT = {}
rows = []

def fitm(tag, a, timing, add=(), addcats=()):
    add = list(add); addcats = list(addcats)
    cols = core + cats + timing + add + addcats + ['attenuation']
    a = a.dropna(subset=cols)
    X = design(a, core + timing + add, cats + addcats)
    r = ols(a.attenuation, X)
    rec = {'analysis': tag, 'n': len(a)}
    for t in timing:
        j = X.columns.get_loc(t); b = float(r['b'][j]); se = float(r['se'][j])
        rec[t + '_beta'] = b; rec[t + '_low'] = b - Z * se; rec[t + '_high'] = b + Z * se
        rec[t + '_p'] = float(2 * stats.norm.sf(abs(b / se)))
    rows.append(rec)
    print(tag, rec['n'], ' '.join('%s=%.5f[%.5f,%.5f]p%.3f' % (t, rec[t+'_beta'], rec[t+'_low'], rec[t+'_high'], rec[t+'_p']) for t in timing))
    return r, X

TIM = {'clock_only': ['M50'], 'gap_only': ['D50'], 'joint': ['M50', 'D50']}
LIFE_CONT = ['activity']; LIFE_CATS = extra_cats  # smoking, chronotype, shiftwork

# ---------- A1: reproduce headline models on the core sample ----------
print('== A1 headline (n=%d)' % len(cc))
for k, t in TIM.items():
    fitm('A1_core|' + k, cc, t)

# ---------- A2: one identical sample, DAG-based covariate sets ----------
S = cc.dropna(subset=['bmi', 'total_scan_vat_area', 'activity'] + LIFE_CATS).copy()
print('== A2 common sample n=%d' % len(S))
SETS = {
  '1_core': ([], []),
  '2_core+lifestyle(DAG minimal)': (LIFE_CONT, LIFE_CATS),
  '3_+BMI': (LIFE_CONT + ['bmi'], LIFE_CATS),
  '4_+VAT': (LIFE_CONT + ['total_scan_vat_area'], LIFE_CATS),
  '5_+BMI+VAT': (LIFE_CONT + ['bmi', 'total_scan_vat_area'], LIFE_CATS),
  '6_+sleep_hours': (LIFE_CONT + ['sleep_hours'], LIFE_CATS),
}
for sname, (ad, ac) in SETS.items():
    for k, t in TIM.items():
        fitm('A2_common|' + sname + '|' + k, S, t, ad, ac)
# same-sample checks for the published BMI and VAT rows (sample vs adjustment)
for lab, v in [('bmi', 'bmi'), ('vat', 'total_scan_vat_area')]:
    s2 = cc.dropna(subset=[v])
    fitm('A2_%s_sample|core|joint' % lab, s2, ['M50', 'D50'])
    fitm('A2_%s_sample|+%s|joint' % (lab, lab), s2, ['M50', 'D50'], [v])
# does clock time predict adiposity? (path M -> VAT/BMI)
for v in ['total_scan_vat_area', 'bmi']:
    a = S.copy(); X = design(a, core + ['M50', 'D50'] + LIFE_CONT, cats + LIFE_CATS); r = ols(a[v], X)
    for t in ['M50', 'D50']:
        j = X.columns.get_loc(t); b = float(r['b'][j]); se = float(r['se'][j])
        print('A2_path', v, '~', t, '%.4f [%.4f,%.4f] p%.4f' % (b, b - Z*se, b + Z*se, 2*stats.norm.sf(abs(b/se))))
        rows.append({'analysis': 'A2_path|%s~%s' % (v, t), 'n': len(a), t + '_beta': b, t + '_low': b - Z*se, t + '_high': b + Z*se, t + '_p': float(2*stats.norm.sf(abs(b/se)))})
    OUT['sd_' + v] = float(S[v].std())

# ---------- A3: discordant cells ----------
mM, mD = cc.M50.median(), cc.D50.median()
cell = np.where(cc.M50.ge(mM), 'late', 'early').astype(object) + '_clock/' + np.where(cc.D50.lt(mD), 'short', 'long') + '_gap'
cc = cc.assign(cell=cell)
desc = cc.groupby('cell').agg(n=('attenuation', 'size'), att_mean=('attenuation', 'mean'), att_sd=('attenuation', 'std'),
        att_median=('attenuation', 'median'), M50_mean=('M50', 'mean'), D50_mean=('D50', 'mean'),
        age_mean=('age_at_research_stage', 'mean'), male_frac=('sex', 'mean'), bmi_mean=('bmi', 'mean'))
desc['att_se'] = desc.att_sd / np.sqrt(desc.n)
print('== A3 cells'); print(desc.round(4).to_string())
OUT['cells'] = desc.reset_index().to_dict('records')
ref = 'early_clock/long_gap'
for adj, (ad, ac) in {'core': ([], []), 'core+BMI': (['bmi'], [])}.items():
    a = cc.dropna(subset=core + cats + ad + ['attenuation']).copy()
    X = design(a, core + ad, cats + ac)
    for c_ in sorted(a.cell.unique()):
        if c_ != ref: X['cell=' + c_] = (a.cell == c_).astype(float)
    r = ols(a.attenuation, X)
    names = [c for c in X.columns if c.startswith('cell=')]
    for c_ in names:
        j = X.columns.get_loc(c_); b = float(r['b'][j]); se = float(r['se'][j])
        print('A3', adj, c_, 'vs', ref, '%.5f [%.5f,%.5f] p%.3f' % (b, b-Z*se, b+Z*se, 2*stats.norm.sf(abs(b/se))))
        rows.append({'analysis': 'A3_cells|%s|%s_vs_%s' % (adj, c_[5:], ref), 'n': len(a), 'cell_beta': b, 'cell_low': b-Z*se, 'cell_high': b+Z*se, 'cell_p': float(2*stats.norm.sf(abs(b/se)))})
    # key discordant contrast: late_clock/long_gap minus early_clock/short_gap
    i1 = X.columns.get_loc('cell=late_clock/long_gap'); i2 = X.columns.get_loc('cell=early_clock/short_gap')
    L = np.zeros(len(r['b'])); L[i1] = 1; L[i2] = -1
    b = float(L @ r['b']); se = float(np.sqrt(L @ r['V'] @ L))
    print('A3', adj, 'DISCORDANT late/long minus early/short %.5f [%.5f,%.5f] p%.3f' % (b, b-Z*se, b+Z*se, 2*stats.norm.sf(abs(b/se))))
    rows.append({'analysis': 'A3_discordant|%s|late_long_minus_early_short' % adj, 'n': len(a), 'cell_beta': b, 'cell_low': b-Z*se, 'cell_high': b+Z*se, 'cell_p': float(2*stats.norm.sf(abs(b/se)))})
# joint model within the 484 discordant people only
dis = cc[cc.cell.isin(['late_clock/long_gap', 'early_clock/short_gap'])]
fitm('A3_discordant_only|joint', dis, ['M50', 'D50'])

# ---------- A4: kept (core complete) vs dropped among >=2-night people ----------
kk = set(map(tuple, cc[K].values))
c['kept'] = [tuple(x) in kk for x in c[K].values]
print('== A4 eligible=%d kept=%d dropped=%d' % (len(c), c.kept.sum(), (~c.kept).sum()))
need = core + cats + ['M50', 'D50', 'attenuation']
miss = {v: int(c.loc[~c.kept, v].isna().sum()) for v in need}
print('A4 missing among dropped:', miss); OUT['dropped_missing'] = miss
cmpv = ['age_at_research_stage', 'sex', 'bmi', 'total_scan_vat_area', 'attenuation', 'M50', 'D50', 'calories_kcal', 'fat_pct', 'protein_pct', 'n_nights', 'sleep_hours', 'activity', 'ahi']
smd = []
for v in cmpv:
    if v not in c.columns: continue
    x1 = c.loc[c.kept, v].dropna(); x0 = c.loc[~c.kept, v].dropna()
    d = (x1.mean() - x0.mean()) / np.sqrt((x1.var() + x0.var()) / 2) if len(x0) > 1 else np.nan
    smd.append({'var': v, 'kept_n': len(x1), 'kept_mean': x1.mean(), 'dropped_n': len(x0), 'dropped_mean': x0.mean(), 'smd': d})
smd = pd.DataFrame(smd); print(smd.round(4).to_string()); OUT['kept_vs_dropped'] = smd.to_dict('records')
for v in ['alcohol_current_frequency', 'sex']:
    print('A4 dist', v); print(pd.crosstab(c[v].fillna(-99), c.kept, normalize='columns').round(3).to_string())

# ---------- A5: measurement-error (2-3 nights) correction ----------
nk = n.merge(cc[K], on=K)[K + ['M50', 'D50']].dropna()
g = nk.groupby(K)
ki = g.size(); dev = nk[['M50', 'D50']] - g[['M50', 'D50']].transform('mean')
Sw = (dev.T.values @ dev.values) / (len(nk) - len(ki))   # pooled within-person night covariance
pm = g[['M50', 'D50']].mean()
Sb = np.cov(pm.values.T)
icc = {t: float((Sb[i, i] - Sw[i, i] * np.mean(1 / ki)) / (Sb[i, i] - Sw[i, i] * np.mean(1 / ki) + Sw[i, i])) for i, t in enumerate(['M50', 'D50'])}
kbar = float(ki.mean()); rel = {t: float(kbar * icc[t] / (1 + (kbar - 1) * icc[t])) for t in icc}
print('== A5 nights per person mean %.2f; single-night ICC %s; reliability of person mean %s' % (kbar, icc, rel))
print('A5 within-night cov', Sw.round(4).tolist())
OUT['A5'] = {'icc_single_night': icc, 'reliability_mean': rel, 'mean_nights': kbar, 'Sw': Sw.tolist()}

def corrected(a, nights):
    X = design(a, core + ['M50', 'D50'], cats); r = ols(a.attenuation, X)
    W = X.drop(columns=['M50', 'D50']).to_numpy(float)
    T = a[['M50', 'D50']].to_numpy(float)
    R = T - W @ np.linalg.lstsq(W, T, rcond=None)[0]           # timing residualised on covariates
    So = R.T @ R / len(R)
    gg = nights.groupby(K); k_ = gg.size(); d_ = nights[['M50', 'D50']] - gg[['M50', 'D50']].transform('mean')
    Sw_ = (d_.T.values @ d_.values) / (len(nights) - len(k_))
    kk_ = a[K].merge(k_.rename('k').reset_index(), on=K, how='left')['k'].to_numpy(float)
    Se = Sw_ * np.nanmean(1 / kk_)
    St = So - Se
    bj = np.array([r['b'][X.columns.get_loc('M50')], r['b'][X.columns.get_loc('D50')]])
    bc = np.linalg.solve(St, So @ bj)
    # single-exposure models
    out = {'joint_obs': bj.tolist(), 'joint_corr': bc.tolist()}
    for i, t in enumerate(['M50', 'D50']):
        X1 = design(a, core + [t], cats); r1 = ols(a.attenuation, X1)
        W1 = X1.drop(columns=[t]).to_numpy(float); x = a[t].to_numpy(float)
        rx = x - W1 @ np.linalg.lstsq(W1, x, rcond=None)[0]
        lam = 1 - Se[i, i] / (rx @ rx / len(rx))
        b1 = float(r1['b'][X1.columns.get_loc(t)])
        out[t + '_only_obs'] = b1; out[t + '_only_corr'] = b1 / lam; out[t + '_lambda'] = float(lam)
    return out

est = corrected(cc, nk)
print('A5 point', {k: np.round(v, 5) for k, v in est.items()})
rng = np.random.default_rng(20261128)
ids = cc[K].reset_index(drop=True); boots = []
nk_idx = nk.set_index(K)
for bi in range(300):
    sel = rng.integers(0, len(ids), len(ids))
    bid = ids.iloc[sel].copy(); bid['bootid'] = np.arange(len(bid))
    a = cc.merge(bid, on=K)
    nb = nk.merge(bid, on=K)
    a['participant_id'] = a['bootid']; nb['participant_id'] = nb['bootid']
    try:
        e = corrected(a, nb[K + ['M50', 'D50']]); boots.append([e['joint_corr'][0], e['joint_corr'][1], e['M50_only_corr'], e['D50_only_corr']])
    except Exception as ex:
        pass
B = np.array(boots); lo, hi = np.percentile(B, [2.5, 97.5], axis=0)
labs = ['joint_M50_corr', 'joint_D50_corr', 'M50_only_corr', 'D50_only_corr']
pt = [est['joint_corr'][0], est['joint_corr'][1], est['M50_only_corr'], est['D50_only_corr']]
for l, p_, a_, b_ in zip(labs, pt, lo, hi):
    print('A5 %s %.5f boot95 [%.5f,%.5f] (reps %d)' % (l, p_, a_, b_, len(B)))
    rows.append({'analysis': 'A5_me_corrected|' + l, 'n': len(cc), 'corr_beta': p_, 'corr_low': a_, 'corr_high': b_})
OUT['A5'].update({'point': est})

pd.DataFrame(rows).to_csv('final_estimates.csv', index=False)
open('final_results.json', 'w').write(json.dumps(OUT, indent=1, default=float))
print('DONE')
