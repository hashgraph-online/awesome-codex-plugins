# LaTeX and Overleaf

For a candidate who wants the résumé as LaTeX, or keeps it in a `.tex` file already. The tailoring and the facts are the same as for any other format; only the output differs. Their résumé stays the source of truth: a `.tex` file never adds a fact.

## From the tailored résumé

1. **Tailor first** and get their OK on the content, as for any résumé.
2. **Write the `.tex` yourself**: a one-column résumé on the `article` class, with only packages every TeX install ships (geometry or fullpage, titlesec, enumitem, hyperref, xcolor, tabularx, babel, fancyhdr, fontawesome5 for contact icons). With pdfLaTeX, put `\input{glyphtounicode}` and `\pdfgentounicode=1` in the preamble so the PDF's text can be read by machines; XeLaTeX does that on its own.
3. **The ATS rules still hold**: standard section names in the résumé's language, one column, no images or colored text in the body, empty sections dropped, contact details in the body rather than a header.
4. **Escape what LaTeX treats as special**, in every text field: `&` `%` `$` `#` `_` `{` `}` take a backslash (`\&`, `\%` and so on); `~` becomes `\textasciitilde{}`, `^` becomes `\textasciicircum{}`, and `\` becomes `\textbackslash{}`. A link goes in `\href{…}{…}` unescaped, and only an `http:`, `https:` or `mailto:` link.
5. **The script decides the engine.** Latin, Greek and Cyrillic text works with pdfLaTeX and `babel`. Chinese, Japanese or Korean needs XeLaTeX with `fontspec`, `xeCJK` and a font for that script; Arabic, Hebrew or an Indic script needs XeLaTeX (or LuaLaTeX) with a font for it too. On Overleaf, set the compiler to match.
6. **Compile** with `tectonic` (preferred), `pdflatex` or `xelatex` if one is installed and you can run commands. Never install a TeX engine without asking first: say how big the download is and where it comes from. Otherwise they upload the `.tex` to Overleaf (New Project → Upload Project) and compile there.
7. **Check the PDF** like any other: the page count, the ATS checks, and every fact against the résumé.

## Their own `.tex`, tailored in place

Only when they ask: their file is the design, and their résumé or master file is still where the facts come from.

- Work on a copy; never overwrite their file.
- Change only bullet text and the values in skill lists. Keep the preamble, macros, colors, spacing, section titles, dates, employers and job titles as they are unless they ask.
- A commented-out line stays commented out: an entry they hid is not yours to bring back.
- Rewrite inside their markup: keep `\textbf{}`, `\emph{}` and their own macros where they were, and escape the special characters in the new text.
- Before compiling, check every changed line against the résumé: nothing added that isn't on it, no title or date changed.

## Handing over the LaTeX

The `.tex`, the PDF if you compiled one, the changes as a list (old → new), and what you couldn't do (no TeX engine, a package missing on their install).<!--local--> Both files go in `output/<company>-<role>/` as `cv.tex` and `cv.pdf`.<!--/local-->
