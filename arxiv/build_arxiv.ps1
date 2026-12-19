<#
.SYNOPSIS
  Source package for arXiv (English edition) WITHOUT touching the chapters.
  pwsh -File arxiv\build_arxiv.ps1            # arxiv\submission\ + arxiv\cosmology-arxiv.zip + test build
  pwsh -File arxiv\build_arxiv.ps1 -NoTest    # only collect the sources

  What differs from the print build (all done here or in the one \ifdefined\BookArxiv switch in Cosmology.tex):
   - font: TeX Gyre Bonum (free Bookman clone) instead of the commercial Bookman Old Style (fonts/ is NOT shipped);
   - minted: arXiv does not run pygmentize from the submission, so the highlighted listings are built here once
     (finalizecache -> _minted/) and shipped; arXiv compiles with frozencache;
   - gnuplot curves (chapter 9): the .table files are generated here and shipped (pgfplots uses an existing .table);
   - main file is main.tex = wrapper (\BookLang=en, \BookArxiv); 00README.json says: compiler xelatex;
   - the bibliography: references.bib is shipped (arXiv runs biber); main.bbl is shipped too with -WithBbl.
  The test build then repeats what arXiv does: no -shell-escape, frozencache, only the files of the package.
#>
param([switch]$NoTest, [switch]$WithBbl)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$sub = Join-Path $PSScriptRoot 'submission'
if ((Test-Path 'D:\Programs\GnuPlot\bin') -and ($env:PATH -notlike '*GnuPlot*')) { $env:PATH = 'D:\Programs\GnuPlot\bin;' + $env:PATH }

python tools/translate.py sync | Out-Null
if (Test-Path $sub) { Remove-Item $sub -Recurse -Force }
New-Item -ItemType Directory $sub | Out-Null

# --- sources (no fonts/, no build products) ---
foreach ($f in 'Cosmology.tex','tikzstyles.tex') { Copy-Item $f $sub }
foreach ($d in 'lang','pictures','data') { Copy-Item $d (Join-Path $sub $d) -Recurse }
New-Item -ItemType Directory (Join-Path $sub 'references') | Out-Null
Copy-Item 'references\references.bib' (Join-Path $sub 'references')
Copy-Item 'chapters' (Join-Path $sub 'chapters') -Recurse
Get-ChildItem $sub -Recurse -Include *.aux,*.log,*.pdf:Zone.Identifier | Remove-Item -Force -ErrorAction SilentlyContinue

# --- wrapper: the language, the switch, minted cache mode (finalize.flag exists only during the local build) ---
@'
% arXiv entry point (compiler: xelatex, see 00README.json)
\IfFileExists{finalize.flag}%
  {\PassOptionsToPackage{finalizecache,cachedir=_minted}{minted}}%
  {\PassOptionsToPackage{frozencache,cachedir=_minted}{minted}}
\def\BookLang{en}
\def\BookArxiv{1}
\input{Cosmology}
'@ | Set-Content (Join-Path $sub 'main.tex') -Encoding utf8
@'
{
  "process": { "compiler": "xelatex" },
  "sources": [ { "filename": "main.tex", "usage": "toplevel" } ]
}
'@ | Set-Content (Join-Path $sub '00README.json') -Encoding utf8

if (-not $NoTest) {
    Push-Location $sub
    try {
        # 1) local pass: minted cache + gnuplot tables + biber (shell-escape allowed)
        New-Item finalize.flag -ItemType File | Out-Null
        xelatex -interaction=nonstopmode -shell-escape main.tex | Out-Null
        biber main | Out-Null
        xelatex -interaction=nonstopmode -shell-escape main.tex | Out-Null
        Remove-Item finalize.flag
        # 2) what arXiv does: clean aux, no shell-escape, frozen cache, existing gnuplot tables
        Remove-Item main.aux,main.toc,main.out,main.pdf,main.log,main.bcf,main.run.xml,main.xdv -ErrorAction SilentlyContinue
        xelatex -interaction=nonstopmode -no-shell-escape main.tex | Out-Null
        biber main | Out-Null
        xelatex -interaction=nonstopmode -no-shell-escape main.tex | Out-Null
        xelatex -interaction=nonstopmode -no-shell-escape main.tex | Out-Null
        $log = Get-Content main.log -Raw -ErrorAction SilentlyContinue
        $errs = ([regex]::Matches($log, '(?m)^!.*')).Count
        $pages = if ($log -match 'Output written on main\.pdf \((\d+) pages') { $matches[1] } else { '?' }
        $undef = ([regex]::Matches($log, 'undefined')).Count
        $miss  = ([regex]::Matches($log, 'Missing character')).Count
        "test build as arXiv: pages=$pages errors=$errs undefined=$undef missing-glyphs=$miss"
    } finally { Pop-Location }
}

# --- package: only what arXiv needs (no PDF, aux, logs, flags) ---
$zip = Join-Path $PSScriptRoot 'cosmology-arxiv.zip'
if (Test-Path $zip) { Remove-Item $zip }
$keep = Get-ChildItem $sub -Recurse -File | Where-Object {
    $_.Name -notmatch '\.(aux|log|pdf|toc|out|xdv|bcf|run\.xml|blg|flag|synctex\.gz|fls|fdb_latexmk)$' -and
    ($WithBbl -or $_.Name -ne 'main.bbl') }
Push-Location $sub
Compress-Archive -Path ($keep | ForEach-Object { Resolve-Path -Relative $_.FullName }) -DestinationPath $zip
Pop-Location
'{0}: {1:N1} MB, {2} files' -f $zip, ((Get-Item $zip).Length/1MB), $keep.Count
