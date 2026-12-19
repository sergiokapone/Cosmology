<#
.SYNOPSIS
  Збірка PDF однією з мов: uk (оригінал), en (переклад) або обома.
  pwsh -File build.ps1 -Lang en            # Cosmology_en.pdf
  pwsh -File build.ps1 -Lang uk            # Cosmology.pdf
  pwsh -File build.ps1 -Lang both          # обидва
  -NoSync  не оновлювати chapters/en/ під оригінал перед англ. збіркою
  Неперекладені блоки в англ. версії лишаються українською (див. tools/translate.py status).
#>
param([ValidateSet('uk','en','both')][string]$Lang = 'both', [switch]$NoSync)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if ((Test-Path 'D:\Programs\GnuPlot\bin') -and ($env:PATH -notlike '*GnuPlot*')) { $env:PATH = 'D:\Programs\GnuPlot\bin;' + $env:PATH }  # pgfplots gnuplot
function Build($l) {
    if ($l -eq 'en') {
        if (-not $NoSync) { python tools/translate.py sync | Out-Null }
        latexmk -f -g Cosmology_en.tex
    } else {
        latexmk -f -g Cosmology.tex
    }
    "[$l] latexmk exit $LASTEXITCODE"
}
if ($Lang -in 'uk','both') { Build 'uk' }
if ($Lang -in 'en','both') { Build 'en' }
python tools/translate.py status | Select-Object -Last 1
