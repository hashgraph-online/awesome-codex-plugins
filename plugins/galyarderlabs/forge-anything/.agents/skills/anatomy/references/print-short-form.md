## Printable sheets (A4)

When the user wants the figure on paper (a handout, a poster, a PDF, an A4 or Letter sheet), print it from the finished figure instead of drawing again. Write a `sheet.mjs` next to the build: the poses to capture as `drive.mjs` actions, the parts as CSS selectors over the live SVG, and the words, every one of them true to the model. Then run `node scripts/print.mjs sheet.mjs --format all --png` and read every page.

- **poster** (the default): one page, the name set large, the question, big numbers, the figure with numbered pins and every part with one line.
- **drawing**: one page, a technical drawing with a parts list, a specification, an inset and a strip of steps with the working parts lit.
- **detailed**: 2–4 pages, scaled to the machine: an overview with pins and round close-ups; "How it works" with each step as a large lit still (six per page, the why in the last slot); and for complex figures an "Assemblies" page with up to four large close-ups of part groups (`assemblies` in the spec). A simple figure stays at 2 pages; `maxPages` caps it.

Offer all three when the user hasn't picked one. When the page shows a figure that has a PDF, put a link to it on the card with `pdfButton(href)` from `kit/pdf-button.mjs` inside the plate body (see `https://github.com/wheresryan22/anatomy/tree/main/examples/push-button/build.mjs`); print first, then rebuild the page. `https://github.com/wheresryan22/anatomy/tree/main/examples/raptor-engine/sheet.mjs` and `https://github.com/wheresryan22/anatomy/tree/main/examples/arcade-cabinet/sheet.mjs` are the references. Read `references/print.md` first.

