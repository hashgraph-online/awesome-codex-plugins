# Command catalogue

Use `story <command> --help` for all flags. Examples follow the task notes.

## Reports and project settings

- For CI, use `check --format github` for GitHub Actions annotations or `check --format gitlab` for GitLab Code Quality. Omit `--json` for both. GitLab Code Quality and GitLab issue prefills (`build --format html --note-url`) require 0.28.0 or later. Check `story --version` and the `STORY_VERSION` pin in `.gitlab-ci.yml` first.
- `report` for inventory and health, `next` for priorities before drafting, `doctor` for stale or broken records. When requested repair with `doctor --fix` (interrupted edits, migration, counts, indexes). Use `migrate` for old schema or missing v2 paths. Inspect remaining issues.
- `--json` gives apiVersion, command, ok, data, diagnostics and writes. Inspect severity, file, message, code and check. Successful exit alone cannot clear the book. For report, next and doctor inspect data.checks or error diagnostics. Doctor with fix reports data.fix and fails on remaining errors.
- `story list chapters --where status=draft --where pov=ilse` combines all filters. Equality includes list membership. Use `!=` for exclusion, key for presence, '!key' for absence. Extend saved `--query` filters with `--where`. Read `data.items[].file`.
- `progress` for targets, deadlines, session streaks and release dates. Use `--weeks` (1–52) for history and `--log` only if progress.md exists or requested (`--date YYYY-MM-DD` to backfill). Prioritize release-undrafted warnings. `submissions` reports tracker status and overdue responses. `passes` lists revision checks, `--init` creates ladder and `--start` or `--done` updates status.
- `story context <chapter-or-scene-id> --budget 6000` for filtered drafting context, `story knowledge <character-id> --at <chapter-id>` for known facts. Respect do not reveal. Use timeline for story order, pacing for hooks and outcomes, clues for fair play, prose and voices for style and dialogue, series for linked books. Check skipped language rules manually.
- `story diagram <kind>` for Mermaid relationships, locations, timeline, clues or arcs. Regenerate with `--out`. Use compare for draft changes and old paragraph labels, similarity for verbatim overlap only.

Only by request set `cli-defaults` (list entries such as `- command: build` with `format: html`, explicit flags win), `severity` (list entries such as `- warning: todo-markers` with `level: error` or `level: off`, never override native errors) or `checks` in story.md. For custom checks supply id, kind, where filters as for list, level (warning/error) and message. Check and continuity report custom-<id>. Validate first. Invalid `cli-defaults` or `severity` block most commands. Continuity skips malformed custom checks. Run check to inspect results.

<!-- command-reference -->
```shell
story reindex .
story wordcount . --write
story check .
story check . --strict
story check . --since main
story check . --format github
story check . --format gitlab
story validate .
story links .
story continuity .
story prose .
story voices .
story pacing .
story clues .
story timeline .
story grid .
story grid . --format csv
story passes .
story passes . --init
story passes . --start structure
story passes . --done structure
story passes . --chapter 2 --done line
story names 'Mira' 'Kelvos'
story mentions character sera-voss --path .
story mentions --path .
story list chapters --where status=draft --path .
story diagram relationships
story diagram locations --out dist/locations.mmd
story diagram timeline
story diagram clues
story diagram arcs
story progress . --log
story submissions . --days 60
story compare . --ref draft-1
story compare . --against ../book-draft-1
story snapshot draft-1 --path .
story snapshot --list --path .
story compare . --snapshot draft-1 --diff
story snapshot --restore draft-1 --dry-run --path .
story snapshot --restore draft-1 --only chapters/chapter-02.md --dry-run --path .
story compare . --ref beta-round-1 --anchor ch03-p12
story notes returned.docx --path .
story apply returned.docx --path . --ref sent-to-editor-1 --dry-run
story apply returned.docx --path . --ref sent-to-editor-1
story similarity . --against ../book-one
story similarity . --snapshot draft-1
story series .
story translation .
story translation . --record --chapter chapter-03
story init 'The Last Ember' --form novel
story init 'Embers of the Vale' --follows ../the-last-ember
story import draft.md --title 'Title'
story import draft.docx --title 'Title'
story collect . --dry-run
story collect .
story report .
story report . --actionable
story next .
story doctor .
story doctor . --fix --dry-run
story doctor . --fix
story migrate .
story add character 'Name'
story add character 'Пётр'
story add character '李明' --id li-ming
story add matter 'Dedication'
story add research 'Tidal bore timing' --source 'Tide tables 2024' --used-in chapter-03
story add research 'Night shift on a cardiac ward' --method interview --accuracy must-be-accurate --confidence medium --risk medical
story add matter 'Acknowledgments' --placement back
story rename character old-id 'New Name'
story rename character old-id 'New Name' --prose --dry-run
story rename character petr 'Пётр Иванов'
story rename character li-ming '李明华' --id li-minghua
story move chapter chapter-04 --number 5 --dry-run
story move chapter chapter-04 --number 5
story move scene chapter-03-scene-02 --chapter chapter-05
story move scene chapter-03-scene-02 --scene 1
story split chapter-07 --at 2 --dry-run
story split chapter-07 --at 'The ferry came at noon.' --title 'The Crossing'
story merge chapter-07 chapter-08
story remove promise old-promise
story impact die king-aldric chapter-05
story impact move scene chapter-03-scene-02 --chapter chapter-09
story impact remove character old-id --json
story export . --out dist/manuscript.md
story build . --format markdown
story build . --format epub
story build . --format docx
story build . --format shunn
story build . --format docx --shunn
story build . --format html
story build . --format print --trim 6x9
story build . --format narration
story build . --format metadata
story build . --format fountain
story build . --format twee
story build . --format ink
story build . --format ics
story build . --format codex
story build . --format post --chapter 3
story knowledge sera-voss --at chapter-04
story continuity . --json
story context chapter-04 --budget 6000
story add clue 'The silver locket' --planted chapter-02 --payoff chapter-05
story synopsis --pages 1
story synopsis --pages 3 --out dist/synopsis.md
story lsp --stdio
```
