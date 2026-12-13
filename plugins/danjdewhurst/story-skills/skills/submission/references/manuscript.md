# Build the manuscript or sample

Confirm author/authors and contact first. Check pitch against `story build . --format metadata` and AI disclosure against current policies with editorial-review. Identify exact `dist/` file to send and remind author to check attachment rules.

- `story build . --format docx --shunn` for Word, `story build . --format shunn` for Markdown (add `--pdf` with installed engine). Shunn omits matter and uses continuous text with # breaks for short-story/flash. Check running heads and override `surname` or `short-title` as needed. Word/PDF default to US Letter. Use `--paper a4` if required.
- For sample pages, use `story build . --format docx --to <chapter>` or `--max-words <n>` as the market requests. Check the actual page count, the front and back matter and the last complete paragraph. Use the chapter's frontmatter number, which may differ from the printed number. Keep sample files out of `story apply`.
