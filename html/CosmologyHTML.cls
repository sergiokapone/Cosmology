% ==============================================================================
%  CosmologyHTML.cls -- HTML (lwarp) variant of the preamble of Cosmology.tex.
%  The print sources are NOT touched: boxes, problems and other print-only things
%  get simple HTML analogues here (styled by html/assets/cosmology.css).
% ==============================================================================
\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{CosmologyHTML}[2026/12/19 lwarp variant of Cosmology.tex]
\LoadClass[a4paper]{book}
\RequirePackage{iftex}
\RequirePackage{etoolbox}
\RequirePackage[HTMLFilename={ch},mathjax]{lwarp}
\boolfalse{FileSectionNames}
\setcounter{FileDepth}{0}        % one HTML page per chapter
\setcounter{tocdepth}{1}
\setcounter{secnumdepth}{2}
\CSSFilename{cosmology.css}

% ---- language (same files as the print book) -----------------------------------
\ifdefined\BookLang\else\def\BookLang{uk}\fi
\def\BookHTML{1}                 % lang/*.tex: HTML flavour of a few macros
\input{lang/\BookLang}
\HTMLLanguage{\BookLang}
\makeatletter\AtBeginDocument{\def\LWR@printchaptername{}}\makeatother

% ---- fonts (matter for lateximage pictures and for what lwarp reads from the PDF) ----
\RequirePackage{fontspec}
\setmainfont{Bookman_Old_Style_Regular.ttf}[
    Path           = {./fonts/},
    BoldFont       = Bookman_Old_Style_Bold.ttf,
    ItalicFont     = Bookman_Old_Style_Italic.ttf,
    BoldItalicFont = Bookman_Old_Style_Bold_Italic.ttf]
\IfFontExistsTF{JetBrains Mono}{\setmonofont{JetBrains Mono}[RawFeature={-calt,-liga}]}{\setmonofont{FreeMono}}
\RequirePackage[\BookBabel]{babel}
\RequirePackage[unicode,psdextra]{hyperref}
\RequirePackage{csquotes}
\RequirePackage[dvipsnames,svgnames,table]{xcolor}
\RequirePackage{amsmath}
\RequirePackage[math-style=TeX,bold-style=TeX]{unicode-math}
\setmathfont{TeX Gyre Schola Math}
\AddToHook{begindocument/end}{\let\square\mdlgwhtsquare\let\Box\mdlgwhtsquare}
\RequirePackage{booktabs,multirow,array,tabularx,colortbl}
\RequirePackage{enumitem}
\RequirePackage{graphicx}\graphicspath{{pictures}}
\RequirePackage[justification=centering,labelsep=period]{caption}
\RequirePackage{subcaption}
\RequirePackage{currfile}

% ---- colours of the book ---------------------------------------------------------
\definecolor{boxbg}{RGB}{245,245,250}
\definecolor{accent}{RGB}{30,80,160}
\definecolor{planckblue}{RGB}{31,119,180}
\definecolor{theoryred}{RGB}{214,39,40}
\definecolor{darkgraylink}{RGB}{80, 85, 90}

% ---- tikz / pgfplots (as in Cosmology.tex) ------------------------------------------
\RequirePackage{pgfplots}
\pgfplotsset{compat=1.18}
\pgfkeys{/pgf/number format/.cd, dec sep={\BookDecSep}}
\RequirePackage{pgfplotstable}
\usetikzlibrary{decorations.text}
\usetikzlibrary{positioning, arrows.meta, shapes.geometric}
\input{tikzstyles}
\pgfplotstableread{data/plankdata.txt}\planckdata
\pgfplotstableread{data/LCDM.txt}\theorydata
\RequirePackage{minted}
\setminted{autogobble=false,breaklines,tabsize=4}
\begin{warpHTML}
\preto\pgfpicture{\catcode`\$=3 }   % inside pictures '$' must be a math shift (tikz calc)
\end{warpHTML}

% ---- tabularray: prepare_html.py turns tblr into tabularx (text tables); what it cannot convert becomes an image
\RequirePackage{tabularray}\UseTblrLibrary{booktabs}
\AtBeginDocument{\preto\tblr{\begin{lateximage}[table]}\appto\endtblr{\end{lateximage}}}   % fallback: a table prepare_html.py could not convert

% ---- bibliography ------------------------------------------------------------------------
\RequirePackage[backend=biber,style=phys,sorting=none,maxnames=4,eprint=true,autolang=other,doi=true]{biblatex}
% lwarp's \href takes its URL unexpanded (href="\thefield {doi}"): expand the field first (phys.bbx doi/url-link)
\DeclareFieldFormat{doi/url-link}{%
  \iffieldundef{doi}
    {\iffieldundef{url}{#1}{\begingroup\edef\x{\endgroup\noexpand\href{\thefield{url}}}\x{#1}}}
    {\begingroup\edef\x{\endgroup\noexpand\href{https://doi.org/\thefield{doi}}}\x{#1}}}
\defbibheading{bibintoc}{\ForceHTMLPage\chapter*{\bibname}\addcontentsline{toc}{chapter}{\bibname}}

\newcommand{\BookInput}[1]{%
  \IfFileExists{\BookChapDir/#1.tex}{\input{\BookChapDir/#1}}%
  {\ClassWarning{CosmologyHTML}{No \BookLang\space translation of #1, using Ukrainian}\input{chapters/#1}}}
% ---- print-only commands used by the chapters -----------------------------------------------
\providecommand{\Needspace}[1]{}
\providecommand{\FloatBarrier}{}
\providecommand{\tcbset}[1]{}
\providecommand{\nopagebreak}[1][]{}
\begin{warpHTML}
\AtBeginDocument{\renewcommand{\phantomsection}{}}
\end{warpHTML}

\newcommand{\glossbadge}[1]{\par\medskip\noindent\textbf{\large #1}\par}   % glossary letter heading
% unicode-math writes \mitLambda etc. into the .toc/.aux: MathJax must know them
\begin{warpHTML}
\CustomizeMathJax{\newcommand{\mitalpha}{\alpha}}
\CustomizeMathJax{\newcommand{\mitbeta}{\beta}}
\CustomizeMathJax{\newcommand{\mitgamma}{\gamma}}
\CustomizeMathJax{\newcommand{\mitdelta}{\delta}}
\CustomizeMathJax{\newcommand{\mitepsilon}{\epsilon}}
\CustomizeMathJax{\newcommand{\mitvarepsilon}{\varepsilon}}
\CustomizeMathJax{\newcommand{\mitzeta}{\zeta}}
\CustomizeMathJax{\newcommand{\miteta}{\eta}}
\CustomizeMathJax{\newcommand{\mittheta}{\theta}}
\CustomizeMathJax{\newcommand{\mitvartheta}{\vartheta}}
\CustomizeMathJax{\newcommand{\mitiota}{\iota}}
\CustomizeMathJax{\newcommand{\mitkappa}{\kappa}}
\CustomizeMathJax{\newcommand{\mitlambda}{\lambda}}
\CustomizeMathJax{\newcommand{\mitmu}{\mu}}
\CustomizeMathJax{\newcommand{\mitnu}{\nu}}
\CustomizeMathJax{\newcommand{\mitxi}{\xi}}
\CustomizeMathJax{\newcommand{\mitpi}{\pi}}
\CustomizeMathJax{\newcommand{\mitrho}{\rho}}
\CustomizeMathJax{\newcommand{\mitsigma}{\sigma}}
\CustomizeMathJax{\newcommand{\mittau}{\tau}}
\CustomizeMathJax{\newcommand{\mitupsilon}{\upsilon}}
\CustomizeMathJax{\newcommand{\mitphi}{\phi}}
\CustomizeMathJax{\newcommand{\mitvarphi}{\varphi}}
\CustomizeMathJax{\newcommand{\mitchi}{\chi}}
\CustomizeMathJax{\newcommand{\mitpsi}{\psi}}
\CustomizeMathJax{\newcommand{\mitomega}{\omega}}
\CustomizeMathJax{\newcommand{\mitGamma}{\mathit{\Gamma}}}
\CustomizeMathJax{\newcommand{\mitDelta}{\mathit{\Delta}}}
\CustomizeMathJax{\newcommand{\mitTheta}{\mathit{\Theta}}}
\CustomizeMathJax{\newcommand{\mitLambda}{\mathit{\Lambda}}}
\CustomizeMathJax{\newcommand{\mitXi}{\mathit{\Xi}}}
\CustomizeMathJax{\newcommand{\mitPi}{\mathit{\Pi}}}
\CustomizeMathJax{\newcommand{\mitSigma}{\mathit{\Sigma}}}
\CustomizeMathJax{\newcommand{\mitUpsilon}{\mathit{\Upsilon}}}
\CustomizeMathJax{\newcommand{\mitPhi}{\mathit{\Phi}}}
\CustomizeMathJax{\newcommand{\mitPsi}{\mathit{\Psi}}}
\CustomizeMathJax{\newcommand{\mitOmega}{\mathit{\Omega}}}
\end{warpHTML}
\renewcommand{\sidetocname}{\BookContentsName}
\renewcommand{\linkhomename}{\BookHomeName}
% ---- boxes and problems: simple HTML blocks -------------------------------------------------
\newenvironment{mathbox}[2][]{\begin{BlockClass}{cb-math}\textbf{\textit{#2}}\par}{\end{BlockClass}}
\newenvironment{keybox}[2][]{\begin{BlockClass}{cb-key}\textbf{\textit{#2}}\par}{\end{BlockClass}}
\newcounter{problemcounter}[chapter]
\renewcommand{\theproblemcounter}{\arabic{chapter}.\arabic{problemcounter}}
\newenvironment{problem}[1]{%
  \refstepcounter{problemcounter}%
  \begin{BlockClass}{cb-problem}\InlineClass{probnum}{\BookNo\,\theproblemcounter}\ \textbf{\textit{#1}}\par}%
  {\end{BlockClass}}
\endinput
