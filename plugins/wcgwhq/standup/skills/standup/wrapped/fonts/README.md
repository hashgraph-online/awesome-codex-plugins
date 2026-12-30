# Display faces

The faces the Wrapped posters use. Allo and JetBrains Mono's latin half are the app's own files (`../../app/fonts/`, licences there). A face not in `FACES` (`../../standup_wrapped.py`) cannot reach a poster; it puts each inside the page, so the page stays one file and a saved PNG carries them.

| Family | Files | Subset |
| --- | --- | --- |
| Instrument Serif, italic only | `instrument-serif-latin{,-ext}-400-italic.woff2` | latin and latin-ext |
| Abril Fatface | `abril-fatface-latin{,-ext}-400-normal.woff2` | latin and latin-ext |
| Courier Prime | `courier-prime-latin-{400,700}-normal.woff2` | latin |
| Unbounded (variable weight) | `unbounded-latin-wght-normal.woff2` | latin |
| Inter Tight (variable weight), the Helvetica-like sans | `inter-tight-latin-wght-normal.woff2` | latin |
| Outfit (variable weight), the geometric sans | `outfit-latin-wght-normal.woff2` | latin |
| Caveat (variable weight), the hand | `caveat-latin-wght-normal.woff2` | latin |
| Space Mono | `space-mono-latin-{400,700}-normal.woff2` | latin |
| JetBrains Mono, its latin-ext half | `jetbrains-mono-latin-ext-{400,700}-normal.woff2` | latin-ext (licence: `../../app/fonts/OFL-jetbrains-mono.txt`) |

`band.woff2` is ours: one character, the black band over a hidden name (`covered()` in `../../standup_year.py`), so it is the same height in every face.

All the others are under the SIL Open Font License 1.1; each family's copyright line and licence text is in `licences/`. The files are the Fontsource builds (`@fontsource/<family>` and `@fontsource-variable/<family>` on npm), unchanged.

The two faces that set a person's own words (Instrument Serif, Abril Fatface) also have their latin-ext half. A character a face lacks falls back to Allo.
