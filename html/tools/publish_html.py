#!/usr/bin/env python3
"""Move the lwarp result of one language from <work> into the site folder.
Usage: publish_html.py <work dir> <out dir> <lang>
 - main-html.html -> index.html; chN.html stay; main-html-images/ -> img/ (backslashes in paths fixed)
 - cosmology.css, book.js, antique.css, fonts -> <out>/assets/ ; lwarp's own CSS is not published (the links are written here)
 - pictures used by the pages (pictures/*.png) are copied
 - language switch (uk <-> en) and a link to the PDF are injected into every page
 - for uk the folder en/ inside <out> is never touched
"""
import html, re, shutil, sys
from pathlib import Path
work, out, lang = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
HTML = Path(__file__).resolve().parents[1]
ROOT = HTML.parent
out.mkdir(parents=True, exist_ok=True)
# clean what this script writes
for p in list(out.glob('ch*.html')) + [out / 'index.html']:
    p.unlink(missing_ok=True)
for d in ('img', 'assets', 'pictures'):
    shutil.rmtree(out / d, ignore_errors=True)
for p in out.glob('lwarp*.css'):
    p.unlink()
imgdir = work / 'main-html-images'      # lwarpmk may leave lateximagetemp-N.pdf (still converting) and 0-byte SVG behind: copy only finished SVG
if imgdir.exists():
    (out / 'img').mkdir()
    for f in imgdir.iterdir():
        if f.suffix == '.svg':
            if f.stat().st_size < 100: sys.exit('empty image (not converted yet): ' + f.name)
            else: shutil.copy(f, out / 'img' / f.name)
shutil.copytree(HTML / 'assets', out / 'assets')
SW = {'uk': ('EN', '../' if False else 'en/', 'Cosmology_en.pdf'), 'en': ('UK', '../', 'Cosmology.pdf')}
other_label = 'English' if lang == 'uk' else 'Українська'
other_href = 'en/' if lang == 'uk' else '../'
pdf_href = '../Cosmology.pdf' if lang == 'uk' else '../../Cosmology_en.pdf'
pdf_label = 'PDF'
used = set()
# Listings: lwarp takes the text from the PDF, so the indentation and the empty lines are lost and copied Python/YAML does
# not run. All whitespace is put back from the .tex source; the code itself must match it character by character.
LISTINGS = [re.sub(r'^[ \t]*\n|\s+$', '', m.group(2)) for f in sorted((work / 'chapters').rglob('*.tex'))
            for m in re.finditer(r'\\begin\{(minted|verbatim)\}(?:\[[^\]]*\])?(?:\{\w+\})?(.*?)\\end\{\1\}',
                                 f.read_text(encoding='utf-8').replace('\r\n', '\n'), re.S)]
LISTINGS = {re.sub(r'\s+', '', s): s for s in LISTINGS}


def restore_spaces(m):
    toks = re.findall(r'<[^>]*>|&#?\w+;|[^<&]|[<&]', m.group(2))
    plain = [k if k[0] == '<' and len(k) > 1 else html.unescape(k) for k in toks]
    key = ''.join(c for c in plain if len(c) == 1 and not c.isspace())
    src = LISTINGS.get(key)
    if src is None:
        sys.exit('listing not found in the .tex sources: ' + key[:80])
    out, i = [], 0
    for k, c in zip(toks, plain):
        if len(c) > 1:
            out.append(k)                       # tag
        elif not c.isspace():
            j = i
            while src[j].isspace():
                j += 1
            out.append(src[i:j] + k)
            i = j + 1
    return m.group(1) + ''.join(out) + '\n' + m.group(3)


# Contents entries are a flex row (number | title): a formula in the title became a row item of its own and fell under
# the number. The whole title goes into one span.
TOC_ENTRY = re.compile(r'(<a\b[^>]*\bclass="toc\w+"[^>]*>\s*<span class="sectionnumber">[^<]*</span>)'
                       r'(?!<span class="toctitle">)((?:(?!</a>).)+?)(</a>)', re.S)
pages = sorted(work.glob('ch*.html')) + [work / 'main-html.html']
for p in pages:
    t = p.read_text(encoding='utf-8')
    t = re.sub(r'(<pre class="verbatim">\n?)(.*?)(</pre>)', restore_spaces, t, flags=re.S)
    t = t.replace('main-html-images\\', 'img/').replace('main-html-images/', 'img/')
    # lwarp bug: the heading of a \part is cut by a comment line (the title ends up inside <!-- -->): put it together
    t = re.sub(r'(<h2 [^>]*>[^<]*<span)\s*((?:<a id="[^"]*"></a>\s*)*)<!--\s*(class="sectionnumber">.*?</h2>)\s*\.{3,}[^\n]*\n-->',
               lambda m: m.group(2) + m.group(1) + ' ' + m.group(3), t, flags=re.S)
    t = t.replace('main-html.html', 'index.html')
    t = re.sub(r'(src|href)="([^"]*)\\([^"]*)"', lambda m: '%s="%s/%s"' % (m.group(1), m.group(2), m.group(3)), t)
    # lwarp writes its own stylesheet link (whatever it is called): drop it, our styles are linked here
    t = re.sub(r'<link[^>]*rel="stylesheet"[^>]*/?>\s*', '', t)
    t = t.replace('</head>',
        '<link rel="stylesheet" type="text/css" href="assets/cosmology.css" />\n<link rel="stylesheet" type="text/css" href="assets/bar.css" />\n<link rel="stylesheet" type="text/css" id="antique-css" href="assets/antique.css" />\n<script>try{if(localStorage.getItem("cosmology-style")==="modern")document.getElementById("antique-css").disabled=true,document.documentElement.classList.add("modern")}catch(e){}</script>\n<script defer src="assets/book.js"></script>\n</head>', 1)
    # the language switch of the Ukrainian site appears only when the English edition is enabled (marker file html/en_enabled)
    show_switch = lang == 'en' or (HTML / 'en_enabled').exists()
    sims_href = ('../index.html#sims' if lang == 'uk' else '../../index.html#sims')
    sims_label = 'Симуляції' if lang == 'uk' else 'Simulations'
    bar = '<div class="sitebar">'
    if show_switch:
        bar += '<a href="%s" class="langswitch" hreflang="%s">%s</a>' % (other_href, 'en' if lang == 'uk' else 'uk', other_label)
    bar += '<a href="%s">%s</a><a href="%s">%s</a></div>' % (sims_href, sims_label, pdf_href, pdf_label)
    if '<nav class="topnavigation">' in t:
        t = t.replace('<nav class="topnavigation">', bar + '\n<nav class="topnavigation">', 1)
    else:      # the home page (title + contents) has no navigation bar: the same bar goes right after <body>
        t = t.replace('<body>', '<body>\n' + bar, 1)
    for m in re.finditer(r'src="(pictures/[^"]+)"', t):
        used.add(m.group(1))
    t = TOC_ENTRY.sub(r'\1<span class="toctitle">\2</span>\3', t).replace('toctitle">&#x2003;', 'toctitle">')
    # the em space after the number of a part/chapter heading shows as a stray gap in the centred heading
    t = re.sub(r'(<h[23] [^>]*><span class="sectionnumber">[^<]*?)&#x2003;(</span>)', r'\1\2', t)
    # search (Pagefind, run by build-html.ps1): only the text of the chapter pages is indexed
    if re.fullmatch(r'ch\d+\.html', p.name):
        mt = re.search(r'<title>(.*?)</title>', t, re.S)
        title = (mt.group(1).split(' \u2014 ', 1)[-1] if mt else p.name).strip().replace('"', '&quot;')
        t = t.replace('<main class="bodycontainer">', '<main class="bodycontainer" data-pagefind-body '
                      'data-pagefind-meta="title[data-title]" data-title="%s">' % title, 1)
        t = t.replace('<h1>', '<h1 data-pagefind-ignore>', 1)
    name = 'index.html' if p.name == 'main-html.html' else p.name
    (out / name).write_text(t, encoding='utf-8', newline='\n')
for rel in used:
    s = work / rel
    if s.exists():
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(s, out / rel)
(out.parent if lang == 'en' else out).joinpath('.nojekyll').write_text('')
print('published %d pages, %d pictures -> %s' % (len(pages), len(used), out))
