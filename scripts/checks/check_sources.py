#!/usr/bin/env python3
"""Звірка чисел книги з таблицями у вихідних текстах статей на arXiv.

Запуск:  python -X utf8 scripts/checks/check_sources.py [тека_кешу]
Завантажує архіви (Planck 2018 VI, DESI DR1, eBOSS DR16) у теку кешу
(за замовчуванням -- системна тимчасова), читає .tex просто з архіву
і друкує потрібні рядки таблиць. Лише стандартна бібліотека.
"""
import io, re, sys, tarfile, tempfile, urllib.request
from pathlib import Path

CACHE = Path(sys.argv[1] if len(sys.argv) > 1 else Path(tempfile.gettempdir())/'cosmology_sources')
SOURCES = {
    '1807.06209': ('Planck 2018 VI, стовпчики: TT | TE | EE | TT,TE,EE | +lensing | +BAO', [
        r'^\s*\\Omega_\{\\mathrm\{b\}\} h\^2&.*(\\pm.*){5}',
        r'^\s*\\Omega_\{\\mathrm\{c\}\} h\^2&.*(\\pm.*){5}',
        r'^\s*100\\theta_\{\\mathrm\{MC\}\}&.*(\\pm.*){5}',
        r'^\s*\\Omega_\{\\mathrm\{m\}\} h\^[23]&.*(\\pm.*){5}',
        r'^\s*\\mathrm\{Age\}.*(\\pm.*){4}']),
    '2404.03002': ('DESI DR1: z_eff | D_M/r_d | D_H/r_d | r | D_V/r_d', [
        r'^\s*(BGS|LRG|ELG|QSO|Lya QSO).*\\pm']),
    '2007.08991': ('eBOSS DR16: D_M/r_d і D_V/r_d (останні три: QSO, Lya-auto, Lya-QSO)', [
        r'^\$D_[MV]\(z\)/r.*\\pm']),
}


def fetch(arxiv_id):
    path = CACHE/f'{arxiv_id}.tar.gz'
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(f'https://arxiv.org/e-print/{arxiv_id}',
                                     headers={'User-Agent': 'Mozilla/5.0'})
        path.write_bytes(urllib.request.urlopen(req, timeout=120).read())
    return path


for arxiv_id, (title, patterns) in SOURCES.items():
    print(f'\n=== arXiv:{arxiv_id}  {title}')
    with tarfile.open(fetch(arxiv_id)) as tar:
        for m in tar:
            if not (m.isfile() and m.name.endswith('.tex')):
                continue
            for row in io.TextIOWrapper(tar.extractfile(m), 'utf-8', errors='replace'):
                if any(re.search(p, row) for p in patterns):
                    print('  ', row.strip()[:230])
