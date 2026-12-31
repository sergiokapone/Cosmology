#!/usr/bin/env python3
"""Синхронізація англійського перекладу з українським оригіналом (по абзацах).

Оригінал: chapters/<name>.tex (УКР, редагується вільно).
Переклад: chapters/en/<name>.tex -- той самий розбиток на блоки (абзаци, розділені
порожнім рядком); перед кожним блоком службовий рядок
    %%uk:<хеш оригіналу>          -- блок перекладено, оригінал не змінювався
    %%uk:<хеш> TODO               -- ще не перекладено (тіло = український текст,
                                     тому книга все одно збирається)
Блок без кирилиці (формули, tikz, \\input...) копіюється як є й перекладу не потребує.
Якщо абзац оригіналу змінено, його хеш змінюється: блок знову стає TODO, а старий
англійський варіант лишається коментарем `%%old| ...` -- його легко поправити.

Команди (з кореня проєкту):
  python tools/translate.py status [розділ ...]     таблиця покриття
  python tools/translate.py sync   [розділ ...]     оновити chapters/en/*.tex під оригінал
  python tools/translate.py todo   розділ [-n N] [-o файл]   вивести блоки TODO
  python tools/translate.py apply  файл             вставити переклади (формат todo)
  python tools/translate.py check  [розділ ...]     підозрілі місця (кирилиця, \\ref, $)
Розділ -- ім'я файла без .tex (01_friedmann), без аргументів -- усі.
"""
import re, sys, hashlib, difflib, argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'chapters'
DST = SRC / 'en'
CYR = re.compile('[А-Яа-яІіЇїЄєҐґ]')
MARK = re.compile(r'^%%uk:([0-9a-f]{8})( TODO)?\s*$')


def strip_comments(t):
    return '\n'.join(re.sub(r'(?<!\\)%.*$', '', l) for l in t.split('\n'))


def needs_tr(block):
    return bool(CYR.search(strip_comments(block)))


def h(block):
    return hashlib.sha1(re.sub(r'\s+', ' ', block.strip()).encode('utf-8')).hexdigest()[:8]


VERB = r'(minted|verbatim|Verbatim|lstlisting)'
VBEG = re.compile(r'^[^%]*\\begin\{' + VERB + r'\}')
VEND = re.compile(r'\\end\{' + VERB + r'\}')


def split_blocks(text):
    """Абзаци, розділені порожнім рядком; лістинг (minted, verbatim) порожніми рядками не ріжеться,
    інакше службовий рядок %%uk: потрапляє всередину коду й друкується в книзі."""
    blocks, cur, verb = [], [], False
    for l in text.replace('\r\n', '\n').split('\n'):
        if not verb and not l.strip():
            if cur:
                blocks.append('\n'.join(cur)); cur = []
            continue
        if not verb and VBEG.match(l):
            verb = True
        if verb and VEND.search(l):
            verb = False
        cur.append(l)
    if verb:
        sys.exit('Незакритий лістинг: ' + cur[0][:80])
    if cur:
        blocks.append('\n'.join(cur))
    return blocks


def read_src(name):
    return split_blocks((SRC / f'{name}.tex').read_text(encoding='utf-8'))


def read_dst(name):
    f = DST / f'{name}.tex'
    if not f.exists():
        return []
    out = []
    for b in split_blocks(f.read_text(encoding='utf-8')):
        first, _, rest = b.partition('\n')
        m = MARK.match(first)
        if m:
            out.append((m.group(1), bool(m.group(2)), rest))
        else:  # блок без позначки (дописаний вручну) -- ігноруємо при зіставленні
            out.append(('--------', False, b))
    return out


def fix_root(b):
    return b.replace('../Cosmology.tex', '../../Cosmology.tex')


def plan(name):
    """-> (список (hash, todo, body), статистика)"""
    S = read_src(name)
    E = read_dst(name)
    hs = [h(b) for b in S]
    he = [e[0] for e in E]
    res = [None] * len(S)
    dropped = 0
    sm = difflib.SequenceMatcher(None, hs, he, autojunk=False)

    def fresh(i, old=None):
        b = S[i]
        if not needs_tr(b):
            res[i] = (hs[i], False, fix_root(b))
        elif old is not None and not old[1] and CYR.search(strip_comments(old[2])) is None:
            oldtxt = '\n'.join('%%old| ' + l for l in old[2].split('\n'))
            res[i] = (hs[i], True, oldtxt + '\n' + b)
        else:
            res[i] = (hs[i], True, b)

    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'equal':
            for k in range(i2 - i1):
                e = E[j1 + k]
                res[i1 + k] = (hs[i1 + k], e[1], e[2])
        elif op == 'replace':
            n = j2 - j1
            for k in range(i2 - i1):
                fresh(i1 + k, E[j1 + k] if k < n else None)
            dropped += max(0, n - (i2 - i1))
        elif op == 'delete':      # є в оригіналі, немає в перекладі
            for i in range(i1, i2):
                fresh(i)
        elif op == 'insert':      # є в перекладі, немає в оригіналі
            dropped += j2 - j1
    tr = [i for i in range(len(S)) if needs_tr(S[i])]
    done = sum(1 for i in tr if not res[i][1])
    words = sum(len(S[i].split()) for i in tr)
    wleft = sum(len(S[i].split()) for i in tr if res[i][1])
    return res, dict(total=len(tr), done=done, dropped=dropped, words=words, wleft=wleft,
                     exists=(DST / f'{name}.tex').exists())


def en_tikz(body):
    """\\input{chapters/tikz/X} -> chapters/en/tikz/X, if an English copy of the figure exists (labels/captions inside .tikz)."""
    return re.sub(r'chapters/tikz/([\w.\-]+)',
                  lambda m: ('chapters/en/tikz/' + m.group(1)) if (DST / 'tikz' / m.group(1)).exists() else m.group(0), body)


def render(res):
    out = []
    for hh, todo, body in res:
        if hh == '--------':          # блок без позначки лишається як є
            out.append(body)
            continue
        out.append(f'%%uk:{hh}{" TODO" if todo else ""}\n{en_tikz(body)}')
    return '\n\n'.join(out) + '\n'


def names(args):
    allnames = sorted(p.stem for p in SRC.glob('*.tex'))
    if not args:
        return allnames
    bad = [a for a in args if a not in allnames]
    if bad:
        sys.exit('Немає такого розділу: ' + ', '.join(bad))
    return args


def cmd_status(a):
    tw = dw = 0
    print(f'{"розділ":28} {"блоків":>7} {"готово":>7} {"слів лишилось":>14}  стан')
    for n in names(a.names):
        res, st = plan(n)
        tw += st['words']; dw += st['words'] - st['wleft']
        left = st['total'] - st['done']
        note = 'немає файла' if not st['exists'] else ('OK' if left == 0 and not st['dropped'] else '')
        if st['dropped']:
            note += f' (зайвих блоків перекладу: {st["dropped"]})'
        print(f'{n:28} {st["total"]:7d} {st["done"]:7d} {st["wleft"]:14d}  {note}')
    pct = 100 * dw / tw if tw else 100
    print(f'Разом: перекладено {dw} із {tw} слів ({pct:.1f}%)')


def cmd_sync(a):
    DST.mkdir(exist_ok=True)
    for n in names(a.names):
        res, st = plan(n)
        text = render(res)
        f = DST / f'{n}.tex'
        if not f.exists() or f.read_text(encoding='utf-8') != text:
            f.write_text(text, encoding='utf-8', newline='\n')
            print(f'оновлено {f.relative_to(ROOT)}  (лишилось блоків: {st["total"] - st["done"]})')


def cmd_todo(a):
    n = a.name
    res, _ = plan(n)
    out = []
    for hh, todo, body in res:
        if todo:
            out.append(f'@@ {hh}\n{body}')
    if a.n:
        out = out[:a.n]
    text = '\n\n'.join(out) + '\n'
    if a.o:
        Path(a.o).write_text(text, encoding='utf-8', newline='\n')
        print(f'{len(out)} блоків -> {a.o}')
    else:
        sys.stdout.reconfigure(encoding='utf-8')
        print(text)


def cmd_apply(a):
    text = Path(a.file).read_text(encoding='utf-8').replace('\r\n', '\n')
    items = {}
    for m in re.finditer(r'^@@ ([0-9a-f]{8})\n(.*?)(?=^@@ [0-9a-f]{8}\n|\Z)', text, re.S | re.M):
        items[m.group(1)] = m.group(2).strip('\n')
    used = set()
    for f in sorted(DST.glob('*.tex')):
        res, ch = [], False
        for hh, todo, body in read_dst(f.stem):
            if todo and hh in items:
                todo, body = False, items[hh]
                used.add(hh); ch = True
            res.append((hh, todo, body))
        if ch:
            f.write_text(render(res), encoding='utf-8', newline='\n')
            print('записано', f.relative_to(ROOT))
    miss = set(items) - used
    if miss:
        print('Не знайдено блоків TODO для:', ', '.join(sorted(miss)))


def cmd_check(a):
    for n in names(a.names):
        f = DST / f'{n}.tex'
        if not f.exists():
            continue
        S = {h(b): b for b in read_src(n)}
        for hh, todo, body in read_dst(n):
            if todo or hh not in S:
                continue
            src = S[hh]
            if CYR.search(strip_comments(body)):
                print(f'{n} {hh}: у перекладі лишилась кирилиця')
            for pat in (r'\\ref\{[^}]*\}', r'\\cite\w*\{[^}]*\}', r'\\label\{[^}]*\}'):
                if sorted(re.findall(pat, src)) != sorted(re.findall(pat, body)):
                    print(f'{n} {hh}: не збігаються {pat[:8]}')
            if src.count('$') != body.count('$'):
                print(f'{n} {hh}: різна кількість $ ({src.count("$")} vs {body.count("$")})')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest='cmd', required=True)
    for c, fn in (('status', cmd_status), ('sync', cmd_sync), ('check', cmd_check)):
        q = sp.add_parser(c); q.add_argument('names', nargs='*'); q.set_defaults(fn=fn)
    q = sp.add_parser('todo'); q.add_argument('name'); q.add_argument('-n', type=int); q.add_argument('-o'); q.set_defaults(fn=cmd_todo)
    q = sp.add_parser('apply'); q.add_argument('file'); q.set_defaults(fn=cmd_apply)
    a = p.parse_args()
    a.fn(a)


if __name__ == '__main__':
    main()
