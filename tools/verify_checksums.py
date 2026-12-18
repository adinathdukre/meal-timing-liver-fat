"""Check that every script in this repository is the version used for the reported results.

The only change made for GitHub is a comment header at the top of each script, between the
'# ===== HEADER' and '# ===== END HEADER =====' lines. This tool removes that header and
compares the MD5 of the rest with the stored MD5 of that version.

Run from the repository root:  python tools/verify_checksums.py
"""
import hashlib
from pathlib import Path

ORIGINAL_MD5 = {
    'pipeline/02_raw_overlap.py': '7b45a406c2d6c6fdebec8f1e22764d22',
    'pipeline/03_onset_inspection.py': '4f675160d1886c60f98061b132f9a50c',
    'pipeline/04_resolve_events.py': 'd688588adce073b073ce94452e76727f',
    'pipeline/05_validate_onset.py': '66af7a4a1400dcfc9925fe9a8cf1a197',
    'pipeline/06_validate_all_nights.py': '598d7276d1663e09a70dd4dc0a66eb7c',
    'pipeline/07_covariate_time_audit.py': '4739e39f2d607a7069ce2b39f0a99212',
    'pipeline/08_construct_cohort.py': '57f1186a5234db12aa7dd7bd3c93dad8',
    'pipeline/09_feasibility_diagnostics.py': '18a691292ce908057cf47274f7d200d4',
    'pipeline/10_refine_nutrition_cohort.py': '44850a6ea9a02beefe451f61ca37a202',
    'pipeline/11_covariate_coding.py': '5634f92b995507a848e0ba79c788ba63',
    'pipeline/12_primary_models.py': '88d92c86d80f3692301b9690441ce0fc',
    'final_analyses/s0.py': '999838a73435174090448aa114956389',
    'final_analyses/fa.py': 'ddb843e36888d08fc3bc2c40846f3b60',
    'final_analyses/fb.py': 'cd464a332dde05712d2011b7f2e91aee',
    'final_analyses/fc.py': '37a6ae4a31f3f40194425cceacb0d73c',
}

END = '# ===== END HEADER =====\n'


def strip_header(text):
    if text.startswith('# ===== HEADER'):
        return text.split(END, 1)[1]
    return text


def main():
    root = Path(__file__).resolve().parent.parent
    ok = True
    for name, md5 in ORIGINAL_MD5.items():
        body = strip_header((root / name).read_text())
        got = hashlib.md5(body.encode()).hexdigest()
        status = 'OK' if got == md5 else 'DIFFERENT'
        ok &= got == md5
        print(f'{status:9s} {name}')
    print('All scripts match the versions used for the results.' if ok else 'Some scripts differ from the versions used for the results.')


if __name__ == '__main__':
    main()
