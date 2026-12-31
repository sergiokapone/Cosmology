# build-html.ps1 - HTML version of the book (lwarp + MathJax), one language per run.
#   pwsh -NoProfile -File html\build-html.ps1 -Lang uk            -> online\        (Ukrainian original)
#   pwsh -NoProfile -File html\build-html.ps1 -Lang en            -> online\en\     (English translation)
#   -Chapters 04_metric_perturbations,preface   test build of a few chapters (use with -OutDir html\_test)
#   -NoImages  skip lwarpmk limages     -NoPublish  stop after the build (result stays in html\_work\<lang>)
# Everything is built in html\_work\<lang>\ (copies of chapters, lang, pictures, ...), the project root stays clean.
param(
    [ValidateSet('uk','en')][string]$Lang = 'uk',
    [string]$Chapters = '',
    [string]$OutDir = '',
    [switch]$NoImages, [switch]$NoPublish,
    [switch]$PublishOnly      # only publish + search index from the existing html\_work\<lang>
)
$ErrorActionPreference = 'Stop'
$ROOT = Split-Path -Parent $PSScriptRoot
$work = Join-Path $PSScriptRoot "_work\$Lang"
if (-not $OutDir) { $OutDir = if ($Lang -eq 'uk') { Join-Path $ROOT 'online' } else { Join-Path $ROOT 'online\en' } }
if ((Test-Path 'D:\Programs\GnuPlot\bin') -and ($env:PATH -notlike '*GnuPlot*')) { $env:PATH = 'D:\Programs\GnuPlot\bin;' + $env:PATH }
# lwarpmk runs 'pdftotext -layout' which reorders pieces of formulas/paragraphs: use -raw through a wrapper
$realP2T = Get-Command pdftotext -ErrorAction SilentlyContinue
if ($realP2T) { $env:PDFTOTEXT_REAL = $realP2T.Source; $env:PATH = (Join-Path $PSScriptRoot 'tools\pdftotext-raw') + ';' + $env:PATH }
$py = if (Get-Command py -ErrorAction SilentlyContinue) { 'py' } else { 'python' }
function Run([string]$what, [scriptblock]$cmd) {
    Write-Host "== $what" -ForegroundColor Cyan
    $t = Get-Date
    $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    & $cmd 2>&1 | Out-File -Append -Encoding utf8 (Join-Path $work 'build.log')
    $code = $LASTEXITCODE; $ErrorActionPreference = $old
    if ($code -ne 0) { Write-Host "FAILED ($what), exit $code; see $work\build.log" -ForegroundColor Red; throw $what }
    Write-Host ("   ok ({0:N0}s)" -f ((Get-Date) - $t).TotalSeconds) -ForegroundColor Green
}
if ($PublishOnly) {
    Run 'publish' { & $py "$PSScriptRoot\tools\publish_html.py" $work $OutDir $Lang }
    if (Get-Command npx -ErrorAction SilentlyContinue) { Run 'search index (Pagefind)' { npx -y pagefind@1.3.0 --site $OutDir --glob 'ch*.html' --force-language $Lang } }
    return
}
# --- 1. sources -> work dir
if ($Lang -eq 'en') { & $py "$ROOT\tools\translate.py" sync | Out-Null }
New-Item -ItemType Directory -Force $work | Out-Null
Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $work 'build.log')
foreach ($d in 'chapters','lang','data','pictures','fonts','references') {
    robocopy "$ROOT\$d" "$work\$d" /MIR /NFL /NDL /NJH /NJS /NP | Out-Null
}
Copy-Item "$PSScriptRoot\CosmologyHTML.cls","$PSScriptRoot\lwarpmk.conf" $work -Force
Copy-Item "$ROOT\tikzstyles.tex" $work -Force
& $py "$PSScriptRoot\tools\make_main.py" $Lang $work $Chapters
& $py "$PSScriptRoot\tools\prepare_html.py" $work
Push-Location $work
try {
    Remove-Item -Force -ErrorAction SilentlyContinue main-html*.aux, main-html*.html, main-html*.bbl, main-html*.toc, main-html*.log
    Run 'lualatex (print pass)' { lualatex -shell-escape -interaction=nonstopmode main-html }
    Run 'biber' { biber main-html }
    Copy-Item main-html.bbl main-html_html.bbl -Force
    Run 'lwarpmk again' { lwarpmk again -p main-html }
    Run 'lwarpmk html' { lwarpmk html -p main-html }
    if (-not $NoImages) {
        Run 'lwarpmk limages' { lwarpmk limages -p main-html }
        # lwarpmk returns while the converters still run in the background; until then an SVG holds only the word "empty":
        # wait, otherwise these placeholders get published instead of the figures
        $img = Join-Path $work 'main-html-images'
        $limit = (Get-Date).AddMinutes(5)
        do {
            Start-Sleep -Milliseconds 500
            $busy = @(Get-ChildItem $img -File | Where-Object { $_.Name -like 'lateximagetemp-*' -or ($_.Extension -eq '.svg' -and $_.Length -lt 100) })
        } while ($busy.Count -and (Get-Date) -lt $limit)
        if ($busy.Count) { throw "images not converted: $($busy.Name -join ', ')" }
        Write-Host '   images converted' -ForegroundColor Green
    }
    if (-not $NoPublish) {
        Run 'publish' { & $py "$PSScriptRoot\tools\publish_html.py" $work $OutDir $Lang }
        # search index (Pagefind) of this language only: pages ch*.html directly in $OutDir (not the en\ subfolder)
        if (Get-Command npx -ErrorAction SilentlyContinue) {
            Run 'search index (Pagefind)' { npx -y pagefind@1.3.0 --site $OutDir --glob 'ch*.html' --force-language $Lang }
        } else { Write-Host 'npx not found: no search index' -ForegroundColor Yellow }
    }
} finally { Pop-Location }
Write-Host "Done: $Lang" -ForegroundColor Green
