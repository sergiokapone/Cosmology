"""tabularray (tblr) -> tabularx for lwarp (taken from ElMagConspect/tools/prepare_html.py).
Handles colspec X/Q/l/c/r, row{..}/cell{..} styles, \\SetCell[c=N], hlines. Unsupported tables are left alone
(the class then makes them an image)."""
import re
def wrap_ce(s):            # ElMag wraps \ce{}; not needed here
    return s, 0

KEEP_COLUMN_COLORS = False   # tblr column tints (Q[..,bg=..]): lwarp writes them as <div> inside <p> (invalid HTML)

class Unsupported(Exception): pass

def strip_comments(s):
    return re.sub(r'(?<!\\)%[^\n]*', '', s)

def split_commas(s):
    parts, cur, d = [], [], 0
    for c in s:
        if c in '{[': d += 1
        elif c in '}]': d -= 1
        if c == ',' and d == 0: parts.append(''.join(cur)); cur = []
        else: cur.append(c)
    parts.append(''.join(cur))
    return [p.strip() for p in parts if p.strip()]

def split_top(s, sep):
    """Split at top-level '&' or '\\\\' (outside braces and \\begin..\\end environments)."""
    parts, cur, depth, env, i = [], [], 0, 0, 0
    while i < len(s):
        c = s[i]
        if c == '\\':
            if s.startswith('\\\\', i):
                if sep == '\\\\' and depth == 0 and env == 0:
                    parts.append(''.join(cur)); cur = []; i += 2
                    m = re.match(r'[ \t]*\[[^\]\n]*\]', s[i:])
                    if m: i += m.end()
                    continue
                cur.append('\\\\'); i += 2; continue
            m = re.match(r'\\(begin|end)\{[^}]*\}', s[i:])
            if m:
                env += 1 if m.group(1) == 'begin' else -1
                cur.append(m.group(0)); i += m.end(); continue
            cur.append(s[i:i+2]); i += 2; continue
        if c == '{': depth += 1
        elif c == '}': depth -= 1
        elif c == '&' and sep == '&' and depth == 0 and env == 0:
            parts.append(''.join(cur)); cur = []; i += 1; continue
        cur.append(c); i += 1
    parts.append(''.join(cur))
    return parts

def strip_braces(v):
    v = v.strip()
    return v[1:-1] if v.startswith('{') and v.endswith('}') else v

def parse_selector(sel, n):
    """tabularray index selector -> set of 1-based indices (n = number of rows/columns)."""
    out = set()
    for tok in split_commas(strip_braces(sel)):
        tok = tok.strip()
        mo = re.fullmatch(r'(odd|even)\s*\[(\d+)\]', tok)           # odd[2]: every second row counted from row 2
        if mo: out |= set(range(int(mo.group(2)) + (mo.group(1) == 'even'), n + 1, 2))
        elif tok == 'odd': out |= set(range(1, n + 1, 2))
        elif tok == 'even': out |= set(range(2, n + 1, 2))
        elif re.fullmatch(r'\d+', tok): out.add(int(tok))
        else:
            m = re.fullmatch(r'(\d*)\s*-\s*(\d*|Z)', tok)
            if not m: raise Unsupported('selector ' + tok)
            a = int(m.group(1)) if m.group(1) else 1
            b = n if (m.group(2) in ('', 'Z')) else int(m.group(2))
            out |= set(range(a, b + 1))
    return out

MEASURE = re.compile(r'^\d*\.?\d+(cm|mm|pt|em|ex|in|\\linewidth|\\textwidth|\\hsize)$')
def parse_keys(val, allow_width=False):
    """'c, m, fg=white, bg=x, font=\\bfseries' -> dict(align, bg, fg, font, mode, width)."""
    st = {}
    for it in split_commas(strip_braces(val)):
        if '=' in it:
            k, v = [x.strip() for x in it.split('=', 1)]
            if k in ('bg', 'fg', 'font', 'mode'): st[k] = v
            else: raise Unsupported('key ' + k)
        elif it in ('l', 'c', 'r'): st['align'] = it
        elif it in ('m', 't', 'b', 'h', 'f'): pass
        elif re.fullmatch(r'\d*\.?\d+', it): pass                       # weight of X or a row height number
        elif MEASURE.match(it):
            if allow_width: st['width'] = it                            # Q[..,4cm,..]
        else: st['bg'] = it                                             # a bare colour means bg
    return st

ALIGN = {'l': '\\raggedright', 'c': '\\centering', 'r': '\\raggedleft'}
def col_spec(c, vlines, first, color=True):
    kind, al, w = c['kind'], c.get('align', 'l'), c.get('width')
    pre = ('\\columncolor{%s}' % c['bg']) if (c.get('bg') and color and KEEP_COLUMN_COLORS) else ''
    if kind in 'lcr' and not w and not pre: body = kind
    elif w: body = '>{%s%s\\arraybackslash}p{%s}' % (pre, ALIGN[al], w)
    else:   body = '>{%s%s\\arraybackslash}%s' % (pre, ALIGN[al], 'X' if kind in 'XQ' else kind)
    return ('|' if (vlines and first) else '') + body + ('|' if vlines else '')

def tblr_to_tabularx(opts, body):
    opts = strip_comments(opts)
    cols, rowstyles, cellstyles, hl, vl = None, [], [], False, False
    for item in split_commas(opts):
        m = re.match(r'(\w+)\s*((?:\{[^{}]*\}\s*)*)(?:=\s*(.*))?$', item, re.S)
        if not m: raise Unsupported('option ' + item[:30])
        key, sels, val = m.group(1), re.findall(r'\{([^{}]*)\}', m.group(2)), m.group(3)
        if key == 'colspec':
            cols = []
            cs = re.sub(r'\|\s*\[[^\]]*\]', '', strip_braces(val)).replace('|', '')   # |[1pt, white]: a styled rule
            for cm in re.finditer(r'([XQ])\s*\[((?:[^\[\]{}]|\{[^{}]*\})*)\]|([lcrXQ])', cs):
                if cm.group(3): cols.append({'kind': cm.group(3)}); continue
                d = parse_keys(cm.group(2), allow_width=True); d['kind'] = cm.group(1); cols.append(d)
        elif key in ('hline', 'vline'): pass                        # colour/width of single rules: not expressible in tabularx
        elif key == 'hlines': hl = True
        elif key == 'vlines': vl = True
        elif key == 'row' and len(sels) == 1: rowstyles.append((sels[0], parse_keys(val)))
        elif key == 'cell' and len(sels) == 2: cellstyles.append((sels[0], sels[1], parse_keys(val)))
        elif key == 'cells' and not sels: cellstyles.append(('-', '-', parse_keys(val)))   # every cell
        elif key in ('rowhead', 'rowfoot'): pass                    # repeated head/foot rows of longtblr: one HTML table
        else: raise Unsupported(key)
    if not cols: raise Unsupported('no colspec')
    # \hline in the body (tables without 'hlines'): taken off the start of a row and drawn before it
    rows, before, pending = [], [], 0
    for r in split_top(strip_comments(body), '\\\\'):
        m = re.match(r'(?:\s*\\hline\b)+', r)
        k = m.group(0).count('\\hline') if m else 0
        if m: r = r[m.end():]
        if not r.strip(): pending += k; continue
        rows.append(r); before.append(pending + k); pending = 0
    cells = [[c.strip() for c in split_top(r, '&')] for r in rows]
    width = max(len(c) for c in cells)
    cols += [{'kind': 'l'}] * (width - len(cols))       # tabularray adds missing columns (default l)
    ncol = len(cols)
    cells = [cs + [''] * (ncol - len(cs)) for cs in cells]
    nrow = len(cells)
    out = ['\\begin{tabularx}{\\linewidth}{%s}' % ''.join(col_spec(c, vl, i == 0) for i, c in enumerate(cols))]
    if hl: out.append('\\hline')
    for ri, cs in enumerate(cells, 1):
        rst = {}
        for sel, st in rowstyles:
            if ri in parse_selector(sel, nrow): rst.update(st)
        line = ['\\rowcolor{%s}' % rst['bg']] if 'bg' in rst else []
        # \SetCell[c=N]{opts} text & & ...: one cell spanning N columns (e.g. a group heading inside the table)
        ms = re.match(r'\\SetCell\s*\[\s*c\s*=\s*(\d+)\s*\]\s*\{([^{}]*)\}\s*(.*)$', cs[0], re.S) if cs else None
        if ms:
            n, sst, txt = int(ms.group(1)), parse_keys(ms.group(2)), ms.group(3).strip()
            t = wrap_ce(txt)[0] if txt else ''
            if t and sst.get('bg'): t = '\\cellcolor{%s}%s' % (sst['bg'], t)
            spec = ('|' if vl else '') + sst.get('align', 'c') + ('|' if vl else '')
            if before[ri - 1] and not hl: out.append('\\hline' * before[ri - 1])
            out.append(''.join(line) + '\\multicolumn{%d}{%s}{%s}' % (n, spec, t) + ' & '.join([''] * (ncol - n + 1))
                       + ' \\\\' + (' \\hline' if hl else ''))
            continue
        parts = []
        for ci, txt in enumerate(cs, 1):
            col = cols[ci - 1]
            st = {k: col[k] for k in ('fg', 'font') if k in col}
            st['align'] = col.get('align', 'l')
            st.update({k: v for k, v in rst.items() if k != 'bg'})
            for rsel, csel, cst in cellstyles:
                if ri in parse_selector(rsel, nrow) and ci in parse_selector(csel, ncol): st.update(cst)
            t = wrap_ce(txt)[0] if txt else ''
            if t and st.get('mode') == 'dmath': t = '$\\displaystyle ' + t + '$'
            elif t and st.get('mode') == 'math': t = '$' + t + '$'
            if t and st.get('font'):
                fnt = st['font']
                if '\\bfseries' in fnt: t = '\\textbf{%s}' % t
                if '\\itshape' in fnt: t = '\\textit{%s}' % t
                # size and family declarations have no inline form in lwarp (<div> inside <p>): dropped in HTML
            if t and st.get('fg'): t = '\\textcolor{%s}{%s}' % (st['fg'], t)
            if 'bg' not in rst and st.get('bg'): t = '\\cellcolor{%s}%s' % (st['bg'], t)   # only for cell{..}{..}={bg=..}
            if st['align'] != col.get('align', 'l') or col['kind'] in 'lcr' and st['align'] != col['kind']:
                spec = ('|' if (vl and ci == 1) else '') + st['align'] + ('|' if vl else '')   # plain c/l/r: lwarp does not parse >{\centering}
                t = '\\multicolumn{1}{%s}{%s}' % (spec, t)
            parts.append(t)
        if before[ri - 1] and not hl: out.append('\\hline' * before[ri - 1])     # with 'hlines' every row has one already
        out.append(''.join(line) + ' & '.join(parts) + ' \\\\' + (' \\hline' if hl else ''))
    if pending and not hl: out.append('\\hline' * pending)
    out.append('\\end{tabularx}')
    return '\n'.join(out)

def convert_tables(t):
    """Replace every convertible tblr environment; returns (text, converted, [(reason, line)])."""
    res, pos, conv, skipped = [], 0, 0, []
    for m in re.finditer(r'\\begin\{(long)?tblr\}', t):
        if m.start() < pos: continue
        env = 'longtblr' if m.group(1) else 'tblr'
        ls = t.rfind('\n', 0, m.start()) + 1
        if re.search(r'(?<!\\)%', t[ls:m.start()]): continue                 # commented-out table
        i = m.end()
        def skip_space(i):
            while i < len(t) and (t[i] in ' \t\n' or t[i] == '%'):             # spaces and comments: \begin{tblr}%
                if t[i] == '%': i = t.find('\n', i) if '\n' in t[i:] else len(t)
                else: i += 1
            return i
        i = skip_space(i)
        outer = None
        if t[i:i+1] == '[':                                                  # [outer, inner] spec
            if env == 'tblr':
                skipped.append(('outer specification [..]', t[:m.start()].count('\n') + 1)); continue
            j, d = i + 1, 1                                                  # longtblr: caption/label are kept
            while j < len(t) and d:
                d += (t[j] in '[{') - (t[j] in ']}'); j += 1
            outer = t[i+1:j-1]; i = skip_space(j)
        if t[i:i+1] != '{': continue
        j, d = i + 1, 1
        while j < len(t) and d:
            d += (t[j] == '{') - (t[j] == '}'); j += 1
        end = t.find('\\end{%s}' % env, j)
        if end < 0: continue
        try:
            new = tblr_to_tabularx(t[i+1:j-1], t[j:end])
        except Unsupported as e:
            skipped.append((str(e), t[:m.start()].count('\n') + 1)); continue
        if outer is not None:                                                # longtblr -> a table with its caption
            kv = {}
            for it in split_commas(strip_comments(outer)):
                if '=' in it:
                    k, v = [x.strip() for x in it.split('=', 1)]; kv[k] = strip_braces(v)
            head = '\\begin{table}[h]\\centering\n'
            if 'caption' in kv: head += '\\caption{%s}' % kv['caption']
            if 'label' in kv: head += '\\label{%s}' % kv['label']
            new = head + '\n' + new + '\n\\end{table}'
        res.append(t[pos:m.start()] + new); pos = end + len('\\end{%s}' % env); conv += 1
    res.append(t[pos:])
    return ''.join(res), conv, skipped

