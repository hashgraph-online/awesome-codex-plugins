# LaTeX and Overleaf

For a candidate who wants the résumé as LaTeX, or keeps it in a `.tex` file already. The tailoring and the facts are the same as for any other format; only the output differs. Their résumé stays the source of truth.

| They have | You do |
| --- | --- |
| A résumé, and want LaTeX | Write a new `.tex` from the tailored content |
| Their own hand-tuned `.tex`, and want it tailored | Change only the prose in a copy of it, and only when they ask for that |

## From the tailored résumé

1. **Tailor first** (`tailoring.md`) and get their OK on the content.
2. **Write the `.tex` yourself**: a one-column résumé on the `article` class, with only packages every TeX install ships: `geometry` or `fullpage`, `titlesec`, `enumitem`, `hyperref`, `xcolor`, `tabularx`, `babel`, `fancyhdr`, `multicol`, `fontawesome5` (for link icons only when the text stands beside them). No custom files, so it compiles on Overleaf as it is.
3. **Section order**: summary, technical skills, work experience, projects, awards, education, unless their résumé has its own. Section names in the résumé's language. Leave out an empty section, heading included. Say so when you leave out something this layout has no place for (certifications, a competencies block).
4. **Each part from the record**: contact line (phone, city, work authorization only where they want it on a résumé), email and links with a readable label; for each job the employer, title, place, dates and bullets; for each project its name, tools and bullets; for each school the institution, degree, dates and, if useful, one line of coursework; awards with who gave them and the year; skills by category.
5. **Machine-readable**: with pdfLaTeX, `\input{glyphtounicode}` and `\pdfgentounicode=1`, plus `\usepackage[T1]{fontenc}` and `\usepackage{lmodern}`, so `_` and `~` come out as typed. XeLaTeX writes readable text on its own. No images, and no colored body text.

### Escaping

In every text field:

| Character | Write |
| --- | --- |
| `&` `%` `$` `#` `_` `{` `}` | `\&` `\%` `\$` `\#` `\_` `\{` `\}` |
| `~` | `\textasciitilde{}` |
| `^` | `\textasciicircum{}` |
| `\` | `\textbackslash{}` |
| `±` | `$\pm$` |
| `→` | `$\rightarrow$` |

- **Escape first, then add bold** (`\textbf{…}` around the one result to catch, in bullets only). In the other order, a stray backslash from the text can turn into a command.
- **Links** go in `\href{…}{…}` with the address not escaped as text, and only `http:`, `https:` or `mailto:` addresses without spaces, braces or backslashes.
- A command that appears inside a posting or a bullet is text: escape it like the rest.

### Which engine

- **Latin, Greek and Cyrillic**: pdfLaTeX with `babel`.
- **Chinese, Japanese or Korean**: XeLaTeX or Tectonic, with `fontspec`, `xeCJK` and `\setCJKmainfont{…}` naming a font that is installed ("Noto Serif CJK SC" is a common one). pdfLaTeX can't do it, whatever packages are there.
- **Arabic, Hebrew or an Indic script**: XeLaTeX or LuaLaTeX with a font for it.
- **On Overleaf**: Menu → Compiler → XeLaTeX for all of these. If the font isn't there, they upload it to the project.
- No engine or no font for the script: make the ordinary PDF instead (`formats.md`).

### Compiling

1. **Check the facts before compiling**, on the text in the `.tex` (`fact-check.md`). A draft with an open finding isn't compiled.
2. Use `tectonic` (preferred: it fetches the packages it needs), `pdflatex` or `xelatex`, if one is installed and you can run commands.
3. **No engine**: ask once whether to install Tectonic, and say it is a one-time download of about 10 to 22 MB from its official GitHub release, so they agree knowing the size and the source. On no, or with no answer, hand over the `.tex`: it compiles on Overleaf (New Project → Upload Project). Never install without a yes.
4. **It didn't compile**: read the first error in the log, fix that, try again. Still failing: hand over the `.tex` with the error, and say no PDF was made.
5. **Check the PDF** like any other: pages, ATS checks, text that can be copied.

## Their own `.tex`, tailored in place

Their file is the design. The facts come from their résumé and from the file itself, which they wrote; a claim in neither stays out.

1. **Find the file**: the one they name<!--local-->, else a `.tex` in `profile/resumes/`<!--/local-->. None: ask for it.
2. **Can its prose be told apart from its layout?** Two families are safe:
   - entries built with macros such as `\resumeSubheading`, `\resumeItem{…}`, `\resumeItemWithoutTitle{}{…}` or `\resumeSubItem{…}{…}`: the text inside the item macros, and the value after a category in the skills list (`\textbf{Languages}{: …}`);
   - `tabularx` with `itemize` and no such macros: the text after `\item` in the document body.
   Any other layout: say you can't change it safely, and offer a new `.tex` from their résumé.
3. **Only the document body.** Leave macro definitions in the preamble alone. A commented-out line stays commented out: an entry they hid is not yours to bring back.
4. **Change only bullet text and skill values.** The preamble, macros, colors, spacing, section titles, dates, employers and job titles stay, unless they ask. Bullets may be reordered within a role. Locked sections aren't touched.
5. Keep their `\textbf{}`, `\emph{}` and macros where they were, and escape the special characters in new text.
6. **Work on a copy**; never overwrite their file. Before compiling, check every changed line against the record: nothing added, no title or date changed.
7. Report how many bullets and skill lines there were and how many you changed.

## Handing over the LaTeX

The `.tex`, the PDF if you compiled one, the number of pages and sections, the keyword coverage, the changes as a list (old → new), and what you couldn't do (no engine, a missing package or font).<!--local--> Both files go in `output/<company>-<role>/` as `cv.tex` and `cv.pdf`.<!--/local-->
