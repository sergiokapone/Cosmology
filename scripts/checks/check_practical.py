#!/usr/bin/env python3
"""Чи працюють приклади з розділу 12 (CAMB, chi^2, конфігурація Cobaya).

Запуск:  python -X utf8 scripts/checks/check_practical.py
Код і YAML беруться просто з chapters/12_practical_guide.tex.
Потрібні camb, cobaya, scipy, matplotlib. Без --real Planck likelihood не потрібен:
замість нього стоїть заглушка, що лише просить у CAMB спектр TT.

Зі справжніми даними:  ... check_practical.py --real ТЕКА    (близько 2 хв)
  у ТЕЦІ мають лежати packages/ (cobaya-install planck_2018_highl_plik.TT --packages-path ТЕКА/packages)
  і COM_PowerSpect_CMB-TT-binned_R3.01.txt з Planck Legacy Archive. Шлях до ТЕКИ короткий: Windows обмежує 260 символів.
"""
import os, re, sys, tempfile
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


REAL = Path(sys.argv[sys.argv.index('--real') + 1]).resolve() if '--real' in sys.argv else None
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
    info.pop('sampler'), info.pop('output'), info.pop('packages_path')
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

if REAL:
    # орієнтовні значення параметрів завад (Planck 2018, TT); для найменшого chi^2 їх треба підганяти
    POINT = dict(H0=67.36, ombh2=.02237, omch2=.12, tau=.0544, logA=3.044, ns=.9649, A_planck=1., calib_100T=.9997,
                 calib_217T=.9982, A_cib_217=47., xi_sz_cib=.5, A_sz=5., ksz_norm=3., gal545_A_100=8.6,
                 gal545_A_143=10.6, gal545_A_143_217=23.5, gal545_A_217=91.9, ps_A_100_100=257., ps_A_143_143=47.,
                 ps_A_143_217=40., ps_A_217_217=104.)

    def real_step2():
        data = REAL/'COM_PowerSpect_CMB-TT-binned_R3.01.txt'
        exec(block('np.loadtxt').replace(data.name, data.as_posix()), ns)
        exec(block('def get_theory'), ns)
        r = ns['result']
        return f"chi2_min = {r.fun:.1f}, бінів {len(ns['ell_data'])}, tau = {r.x[3]:.3f}, 1e9 As exp(-2tau) = {np.exp(r.x[4] - 2*r.x[3])/10:.3f}"

    def real_like():
        from cobaya.model import get_model
        info = yaml.safe_load(block('planck_2018_highl_plik.TT'))
        info.pop('sampler'), info.pop('output')
        info['packages_path'] = str(REAL/'packages')
        extra = yaml.safe_load(block('k_break:'))
        out = [-2*sum(get_model(info).loglikes(POINT)[0])]
        info['theory'] = extra['theory']
        info['params'].update(extra['params'])
        m = get_model(info)
        for kb, dn in ((.1, 0.), (.1, .1), (.2, 1.)):
            out.append(-2*sum(m.loglikes(dict(POINT, k_break=kb, delta_n=dn))[0]))
        return 'chi2: LCDM %.1f; злам k=0.1, dn=0: %.1f; k=0.1, dn=0.1: %.1f; k=0.2, dn=1: %.1f' % tuple(out)

    report('справжні дані, крок 2', real_step2)
    report('справжній likelihood plik TT', real_like)
