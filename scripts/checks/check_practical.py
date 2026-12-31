#!/usr/bin/env python3
"""Чи працюють приклади з розділу 12 (CAMB, chi^2, конфігурація Cobaya).

Запуск:  python -X utf8 scripts/checks/check_practical.py
Код і YAML беруться просто з chapters/12_practical_guide.tex.
Потрібні camb, cobaya, scipy, matplotlib. Planck likelihood не завантажується:
замість нього стоїть заглушка, що лише просить у CAMB спектр TT.
"""
import os, re, tempfile
from pathlib import Path

os.environ.setdefault('MPLBACKEND', 'Agg')
import numpy as np
import yaml

TEX = Path(__file__).resolve().parents[2]/'chapters'/'12_practical_guide.tex'
text = TEX.read_text(encoding='utf-8')
blocks = [m.group(2) for m in re.finditer(
    r'\\begin\{minted\}\{(python|yaml)\}\n(.*?)\\end\{minted\}', text, re.S)]


def block(marker):
    return next(b for b in blocks if marker in b)


def report(name, func):
    try:
        print(f'[ OK ] {name}: {func()}')
    except Exception as e:                       # noqa: BLE001
        print(f'[FAIL] {name}: {type(e).__name__}: {str(e).strip()[:400]}')


os.chdir(tempfile.mkdtemp())
ns = {}


def step1():
    exec(block('results = camb.get_results(pars)\npowers  = results.get_cmb'), ns)
    dl = ns['Dl_TT']
    peaks = [l for l in range(100, 2400) if dl[l] == max(dl[l-60:l+61])]
    return f'піки TT при l = {peaks}'


def step2():
    # замість файла Planck -- сам теоретичний спектр: chi^2 має бути ~0
    ell = np.arange(50, 2000, 30)
    ns.update(ell_data=ell.astype(float), Dl_data=ns['Dl_TT'][ell], sigma=0.02*ns['Dl_TT'][ell])
    code = block('def get_theory').split('result = minimize')[0]
    exec(code, ns)
    return f"chi2(x0) = {ns['chi2'](ns['x0']):.3g}, точок {len(ell)}"


def cobaya_model(extra_params=(), theory=None):
    from cobaya.model import get_model
    info = yaml.safe_load(block('planck_2018_highl_plik.TT'))
    info.pop('sampler'), info.pop('output')
    info['theory'] = theory or {'camb': None}
    info['likelihood'] = {'stub': {
        'external': lambda _self=None: -0.5*float(_self.provider.get_Cl(ell_factor=True)['tt'][220])/5700,
        'requires': {'Cl': {'tt': 2000}}}}
    for marker in extra_params:
        info['params'].update(yaml.safe_load(block(marker))['params'])
    model = get_model(info)
    point = dict(zip(model.parameterization.sampled_params(),
                     model.prior.reference(random_state=1)))
    post = model.logposterior(point)
    return dict(zip(model.parameterization.derived_params(), np.round(post.derived, 4)))


report('крок 1, спектр CAMB', step1)
report('крок 2, chi^2', step2)
report('крок 3, базова конфігурація Cobaya', cobaya_model)
report('похідні omegam, omegab', lambda: cobaya_model(['omegam:']))
report('похідна sigma8', lambda: cobaya_model(['sigma8:\n']))
report('похідна S8 (з sigma8, omegam)', lambda: cobaya_model(['omegam:', 'sigma8:\n', 'S8:']))


def broken():
    """Зламаний спектр: клас BrokenPk і блок theory -- точно з книги."""
    Path('broken_pk.py').write_text(block('class BrokenPk'), encoding='utf-8')
    return cobaya_model(['k_break:'], theory=yaml.safe_load(block('k_break:'))['theory'])


report('зламаний спектр', broken)
