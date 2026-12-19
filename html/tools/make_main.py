#!/usr/bin/env python3
"""Write <work>/main-html.tex: html/main-html.tex with the book body (parts, chapters, appendices,
glossary, bibliography) taken from Cosmology.tex, so the HTML book always has the print book's structure.
Usage: make_main.py <lang> <work dir> [chapter,chapter,...]   (the list keeps only these \\BookInput files)"""
import re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
lang, work = sys.argv[1], Path(sys.argv[2])
only = set(sys.argv[3].split(',')) if len(sys.argv) > 3 and sys.argv[3] else None
src = (ROOT / 'Cosmology.tex').read_text(encoding='utf-8')
body = src[src.index('\\part{\\PartBackground}'):src.index('\\end{document}')]
out = []
for line in body.split('\n'):
    if line.strip().startswith('%') or '\\bookmarksetup' in line:
        continue
    m = re.match(r'\\BookInput\{([^}]+)\}', line.strip())
    if m and only is not None and m.group(1) not in only:
        continue
    if m and m.group(1) == 'glossary':
        out.append('\\ForceHTMLPage')      # \chapter* does not start a new HTML page by itself
    out.append(line)
main = (ROOT / 'html' / 'main-html.tex').read_text(encoding='utf-8')
main = main.replace('%%CHAPTERS%%', '\n'.join(out))
(work / 'main-html.tex').write_text('\\def\\BookLang{%s}\n' % lang + main, encoding='utf-8', newline='\n')
