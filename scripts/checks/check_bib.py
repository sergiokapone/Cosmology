#!/usr/bin/env python3
"""Звірка references/references.bib з arXiv і Crossref: назва, перший автор, рік, журнал, том, сторінка.
Запуск з кореня проєкту: python scripts/checks/check_bib.py   (потрібен інтернет, ~20 с)
"""
import re, sys, json, time, html, difflib, unicodedata, urllib.request, urllib.parse
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

sys.stdout.reconfigure(encoding='utf-8')
UA = {'User-Agent': 'bib-check/1.0'}


def get(url):
    for k in range(3):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40).read()
        except Exception as e:
            err = e
            time.sleep(1.5)
    return err


def parse(t):
    for m in re.finditer(r'^@(\w+)\{([^,\s]+),(.*?)^\}', t, re.S | re.M):
        f = {}
        for k, a, b in re.findall(r'^\s*(\w+)\s*=\s*(?:"(.*?)"|\{(.*?)\})\s*,?\s*$', m[3], re.S | re.M):
            f[k.lower()] = a or b
        yield m[1].lower(), m[2], f


def norm(s):
    s = html.unescape(re.sub(r'<[^>]*>', '', s))
    s = re.sub(r'\\[a-zA-Z]+|[{}$\\~\'"`^]', ' ', s)
    s = unicodedata.normalize('NFKD', s)
    return re.sub(r'[^a-zа-яіїєґ0-9]+', ' ', ''.join(c for c in s if not unicodedata.combining(c)).lower()).strip()


def surname(a):
    a = re.split(r'\s+and\s+', a)[0]
    return norm(a.split(',')[0] if ',' in a else a.split()[-1])


def close(a, b):
    a, b = norm(a).replace(' ', ''), norm(b).replace(' ', '')
    return a in b or b in a or difflib.SequenceMatcher(None, a, b).ratio() > .85


B = list(parse(open('references/references.bib', encoding='utf-8').read()))
ids = [f['eprint'] for _, _, f in B if 'eprint' in f]
A = {}
for i in range(0, len(ids), 40):
    r = get('https://export.arxiv.org/api/query?max_results=60&id_list=' + ','.join(ids[i:i + 40]))
    n = {'a': 'http://www.w3.org/2005/Atom', 'x': 'http://arxiv.org/schemas/atom'}
    for e in ET.fromstring(r).findall('a:entry', n):
        k = re.sub(r'v\d+$', '', e.find('a:id', n).text.split('/abs/')[1])
        g = lambda p: (e.find(p, n).text if e.find(p, n) is not None else '')
        A[k] = dict(title=' '.join(g('a:title').split()), first=e.find('a:author/a:name', n).text.split()[-1],
                    year=g('a:published')[:4], jr=g('x:journal_ref'), doi=g('x:doi'))
dois = sorted({f['doi'] for _, _, f in B if 'doi' in f})
with ThreadPoolExecutor(4) as ex:
    C = dict(zip(dois, ex.map(lambda d: get('https://api.crossref.org/works/' + urllib.parse.quote(d)), dois)))
bad = 0
for typ, key, f in B:
    out = []
    if 'eprint' in f:
        a = A.get(f['eprint'])
        if not a:
            out.append(f'arXiv {f["eprint"]}: не знайдено')
        else:
            if not close(f.get('title', ''), a['title']):
                out.append(f'arXiv {f["eprint"]}: назва «{a["title"]}» ({a["first"]}, {a["year"]}; {a["jr"]}; {a["doi"]})')
            if a['first'] != 'Collaboration' and norm(a['first']) not in norm(f.get('author', '')) and norm(f.get('author', '')).split()[:1] != [norm(a['first'])]:
                out.append(f'arXiv: перший автор {a["first"]}')
    if 'doi' in f:
        r = C[f['doi']]
        try:
            w = json.loads(r)['message']
        except Exception:
            out.append(f'DOI {f["doi"]}: {str(r)[:60]}')
            w = None
        if w:
            ti = (w.get('title') or [''])[0]; jo = (w.get('container-title') or [''])[0]
            y = str(w.get('issued', {}).get('date-parts', [['']])[0][0])
            if ti and not close(f.get('title', ''), ti):
                out.append(f'DOI: назва «{ti}», {jo} {w.get("volume")}, {w.get("page") or w.get("article-number")} ({y})')
            au = (w.get('author') or [{}])[0].get('family', '')
            if au and norm(au) not in norm(f.get('author', '')):
                out.append(f'DOI: перший автор {au}')
            if f.get('year') and y and abs(int(f['year']) - int(y)) > 0:
                out.append(f'DOI: рік {y}, у bib {f["year"]}')
            if f.get('volume') and w.get('volume') and norm(f['volume']) != norm(w['volume']):
                out.append(f'DOI: том {w["volume"]}, у bib {f["volume"]}')
            p = (w.get('page') or w.get('article-number') or '').split('-')[0]
            if f.get('pages') and p and norm(re.split('-', f['pages'])[0]) != norm(p):
                out.append(f'DOI: сторінка {p}, у bib {f["pages"]}')
    if 'eprint' not in f and 'doi' not in f:
        out.append(f'без arXiv/DOI: {typ}, {f.get("author", "")[:50]}: {f.get("title", "")[:80]}, {f.get("journal", f.get("publisher", ""))} {f.get("volume", "")} {f.get("pages", "")} ({f.get("year", "")})')
    if out:
        bad += 1
        print(f'{key}: «{f.get("title", "")[:90]}»')
        for o in out:
            print('    ' + o)
print(f'\nзаписів {len(B)}, із зауваженнями {bad}')
