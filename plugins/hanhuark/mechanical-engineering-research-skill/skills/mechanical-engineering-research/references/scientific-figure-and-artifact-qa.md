# Scientific Figure And Artifact QA

Use this reference for publication figures, tables, Word files, PDFs, spreadsheets, slide decks, posters, and final deliverable audits.

## Figure Role

Give every figure or table one scientific job. Record the question it answers, claim it supports, source data, generation script, and manuscript location.

Prefer relationship-first schematics that show the physical system, raw observables, transformations or equations, model stages, outputs, and feedback. Distinguish physical causality from data flow. Include a representative raw case before aggregate/model results when it builds trust in the analysis.

## Final-Size Figure Check

Render at the actual manuscript or slide size and inspect:

- font family and legibility;
- clipping, overlap, marker occlusion, and annotation collisions;
- axis variable, units, range, scale, and significant digits;
- logical legend and category order;
- color and grayscale distinguishability;
- panel labels and cross-panel comparability;
- raster resolution and editable/vector source where appropriate;
- uncertainty representation and claim limits;
- caption completeness and consistency with the plotted data.

Do not encode one typeface, forced float specifier, or punctuation rule as universal. Follow the venue and verify the rendered result.

For multi-plot figures, assign one unique subfigure label to every plot. Place labels consistently outside the axes when the venue permits, with enough clearance from axis labels and neighboring content. Check that labels, legends, annotations, and curves do not overlap and that subplot spacing does not create excessive unused space. Increase the rendered font size or revise the layout when text is not legible at final publication width.

Write captions as complete, descriptive prose. State the measured or calculated quantities, operating conditions, subfigure mapping, line or marker conventions, uncertainty treatment, and important data-reduction choices needed to interpret the figure. Avoid terse fragments and constructions such as "Panel (a) shows." Refer to subfigures with `(a)`, `(b)`, and so forth inside the caption without calling them panels.

Keep the caption to what the figure is, not to what it shows. Results, interpretation, and the justification for a plotting or design choice belong in the section that argues from them; a caption that carries them duplicates that section, and the two copies drift apart under revision. Do not restate a value already printed on the figure. Retain the qualification that bounds what the figure supports, because evidence class travels with the claim: when a finding moves into the text, its bound moves with it, and a caption that names the protocol or calibration a dataset came from is still describing the figure. When a caption has to lose a finding, confirm the owning section already states it, move it if not, and then delete it from the caption rather than keeping both.

Use publication-facing condition labels in figures and legends rather than unexplained internal case identifiers. Label literature datasets with source-specific author-year identifiers when multiple sources are plotted; do not collapse them into a generic "literature" series.

Represent uncertainty only when its statistical meaning and relation to the plotted data are clear. Do not add a generic corner error bar or a label such as "max, k=2 uncertainty" unless the author requests that convention and the caption defines the quantity, coverage factor, and applicability. Prefer point-specific bars, bands, or a clearly explained representative indicator.

Pair each marker with the spread statistic of its own family: a mean with its standard deviation (SD), a median with its interquartile range (25th to 75th percentile). A mean drawn with percentile bars, or a median drawn with SD bars, mixes two descriptions of one distribution, and the marker can fall outside its own bar. Choose one pairing for the whole document when the author sets a convention, and apply it to every figure and table; otherwise use the median and interquartile range for strongly skewed quantities and the mean and SD for roughly symmetric ones. When a skewed quantity is plotted as mean and SD, check that no lower bar crosses a physical bound such as zero, and state in the caption how such a bar is drawn.

State in every caption what the bar is, what was sampled (frames, particles, hits, fixed time intervals, specimens, repeat runs), and the number of samples. SD and the interquartile range describe spread; the standard error and confidence intervals describe how well a mean is known. The standard error over consecutive time intervals of one record overstates precision when the intervals are correlated (JCGM 100:2008, 4.2.7). Keep within-condition spread separate from measurement uncertainty and from run-to-run repeatability, and do not let one stand in for another (Cumming, Fidler and Vaux, J. Cell Biol. 177 (2007) 7-11; Krzywinski and Altman, Nat. Methods 10 (2013) 921-922; Weissgerber et al., PLoS Biol. 13 (2015) e1002128).

## Manuscript Integration

- Cite and interpret every main figure and table.
- Place each item reasonably near its first substantive discussion.
- Keep evidence needed for the main conclusion in the main manuscript. Use supplements for derivations, preprocessing, robustness detail, and secondary diagnostics.
- Use labels and cross-references rather than hard-coded numbers.
- After moving or removing content, audit numbering, captions, permissions, and narrative roles.

## Artifact-Level QA

Use a format-specific skill or renderer when available. Inspect the delivered artifact, not only source text.

For Word/PDF:

- render every page or a complete contact sheet;
- check page count, headers/footers, broken glyphs, equations, cross-references, tracked changes/comments, metadata, and blank or clipped pages;
- scan for placeholders, prompts, revision residue, and hidden instructions.

## Default Word Format

When creating or reformatting a Word document and no journal, sponsor, institutional, or user-supplied template controls the format, use the following default:

- Times New Roman, 11 pt;
- black text;
- single line spacing; and
- Word's Normal margins: 1 in (2.54 cm) on all sides.

Treat this as the default document style, not as permission to override a supplied template or a target venue's requirements. Preserve deliberate exceptions needed for equations, figures, tables, captions, headers, footers, or accessibility.

For spreadsheets:

- inspect formulas, ranges, units, hidden sheets/rows, filters, named ranges, charts, error values, and source links;
- distinguish formulas from pasted values and verify representative calculations.

For presentations/posters:

- inspect every slide at presentation size;
- check content collisions, crop, media, notes, font substitution, aspect ratio, and transition logic;
- keep technical visuals dominant and move dense support material to backup slides.

Text extraction can detect content differences but cannot verify visual equivalence. Raster comparison can detect layout changes but cannot establish semantic equality. Use both when comparing clean and marked PDFs.

## Completion Gate

Report the exact artifact path, generation command, renderer or engine, test result, and any page/slide/sheet not visually checked. Do not call an artifact submission-ready when only the source compiled.
