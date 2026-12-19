#!/usr/bin/env python3
"""Fix the COPIES of the chapters in <work>/chapters for the lwarp build (the originals are never touched).
Usage: prepare_html.py <work dir>"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from tblr2tabularx import convert_tables
work = Path(sys.argv[1])
FIXES = [
    (r'\\text\{--\}', '\\text{–}'),     # MathJax does not turn -- into an en dash
    (r'\\text\{---\}', '\\text{—}'),
    # $\Lambda$CDM in a heading -> plain text ΛCDM (math in the side contents is typeset before MathJax gets lwarp's macros)
    (r'(?m)^(\\(?:chapter|section|subsection)\*?\{[^\n]*?)\$\\Lambda\$CDM', None),
]   # (regex, replacement) pairs applied to every chapter copy; grows as lwarp errors show up

def brace_breaks_to_space(t):
    """tblr cells like {Значення\\\\при $z=0$} (a forced line break inside braces): a space, tabularx cannot do it."""
    def fix(m):
        blk, out, d, i = m.group(0), [], 0, 0
        while i < len(blk):
            c = blk[i]
            if blk.startswith('\\\\', i) and d >= 1:
                out.append(' '); i += 2; continue
            if c == '\\': out.append(blk[i:i + 2]); i += 2; continue
            d += (c == '{') - (c == '}'); out.append(c); i += 1
        return ''.join(out)
    return re.sub(r'\\begin\{(long)?tblr\}.*?\\end\{(long)?tblr\}', fix, t, flags=re.S)

n = 0
tabs = 0
for f in sorted((work / 'chapters').rglob('*.tex')):
    t = f.read_text(encoding='utf-8').replace('\r\n', '\n')
    o = t
    for rx, rep in FIXES:
        if rep is None:      # heading fix, may occur twice in one line
            while re.search(rx, t):
                t = re.sub(rx, lambda m: m.group(1) + 'ΛCDM', t)
        else:
            t = re.sub(rx, lambda m, rep=rep: rep, t, flags=re.S)
    # MathJax's \text does not make dashes of -- and ---: \text{(r_d --- phrase)} printed three hyphens
    t = re.sub(r'\\text\{([^{}]*)\}', lambda m: '\\text{' + m.group(1).replace('---', '—').replace('--', '–') + '}', t)
    t = re.sub(r'\\SetCell\[[^\]]*?(c\s*=\s*\d+)[^\]]*\]', lambda m: '\\SetCell[' + m.group(1) + ']', t)   # keep only the column span
    t = re.sub(r'\\begin\{(long)?tblr\}\{([XQlcr|]+)\}', lambda m: '\\begin{%stblr}{colspec={%s}}' % (m.group(1) or '', m.group(2)), t)   # {XXX} -> {colspec={XXX}}
    t = re.sub(r'\\(?:top|mid|bottom)rule\b(?:\s*\[[^\]]*\])?', r'\\hline', t)   # booktabs rules: \noalign breaks lwarp's tabularx
    t = brace_breaks_to_space(t)
    t, conv, skipped = convert_tables(t)
    tabs += conv
    for why, line in skipped: print('  tblr NOT converted (%s): %s line %d -> image' % (why, f.name, line))
    if t != o:
        f.write_text(t, encoding='utf-8', newline='\n'); n += 1
print('prepare_html: %d chapter copies fixed, %d tables -> tabularx' % (n, tabs))
