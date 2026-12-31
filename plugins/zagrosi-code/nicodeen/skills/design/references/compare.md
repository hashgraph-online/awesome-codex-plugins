# What a change did to every screen

Run it on any change that people can see, above all one to a style, a token or a component that screens share. It opens each page as it was when the
branch started and as it is now, at 390, 820 and 1440 pixels, holds both still, and names what grew, moved, changed colour or words, came or went.

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" --pretty design compare
```

It takes the pages you name, or else the screens and states of `design.json`, or else up to 24 pages: the HTML files Git keeps, edited ones first, or
with a server or an address those that links lead to from `/`, three from each folder. Name those behind a `#/`. Then add what fits:

| The project | Add |
| --- | --- |
| needs its own server | `--serve "npm run dev -- --port {port}"`, which runs in a copy of each version |
| runs somewhere in both versions | `--before ADDRESS --after ADDRESS`, each with the path where the site starts |
| is compared with something else | `--before` with a Git revision or a folder, `./main` where a branch has its name |

Both copies talk to the services the project's settings name. If those hold real data, ask first.

## Act on the answer

1. **Wrong now, and not before:** a page that runs past its edge, an error in the console, a screen that no longer opens. Fix it; the command fails until then.
   It also fails on **Not compared**, where each line says why: a page or state you named opens in neither version, one you named or edited leads to
   another page, one hangs or its server fails, or a file it needs is not built or has no old version here. Do what the line says, and compare again.
2. **Outside the pages that were edited:** screens that changed though nobody touched them. For each, decide whether the user asked for it. If not, narrow the
   change to where it was meant, and compare again. If you can't tell, show it to them.
3. **As a result:** elements whose own words, files and styles are written as before, while the browser measured that something these go by is not: the
   room, a type size, the colour of the text, their place in a row. They moved, wrapped or took what is left. They need no work, unless one left the
   first screen, or no longer stays in sight, as a header does once `overflow` or `transform` is set around it.
4. **Different on each visit, so not compared:** say so to the user. It is unchecked, not unchanged. After **Looked at once only**, for steps that work a
   single time, nobody knows what differs by itself.
5. **out of sight** after a change: it is in something closed, such as a menu, or beyond an edge. To see it, compare a state of `design.json` that opens it.
6. **until somebody scrolls the page:** only the page as it opens looks different, such as a banner that leaves at the first scroll. In quoted words, `↵`
   is a line break that the page asks for.
7. **Nothing changed:** these pages load no changed file. If they should, name the right page or state. **Nothing in sight changed:** they look the same
   at rest, though they load the files it names. With a server nobody knows who loads those: name the screens that show them. For what a click opens,
   compare a state of `design.json`; hover and motion you have to try.

`--meant` makes it a check: name each screen or CSS selector that should change, or `nothing`, and any other change ends with exit code 1. In CI, check out
the whole history (`fetch-depth: 0`). Code 2 means that a name or an option was wrong, 126 that the browser or the server failed: neither says anything
about the screens.

Hover, focus, print styles and motion are not compared, nor is Safari, nor what changed on other sites: both versions get the same styles, scripts, fonts
and pictures from there, though each fetches its own data. What a script sets, such as the bars of a chart or cards packed into columns, counts as changed
as soon as the words, data or scripts of the page differ too, for nobody can measure why; if that is all, name it in `--meant` as well. For how a changed
screen looks, use `design look` and `design check`.

## Show it

`--out FOLDER` writes `index.html`, where a person sees each changed screen before and now, and `pull-request.md` with its pictures. The folder is
new or holds an earlier report, and Git ignores it. The last line of the answer is the `gh` command that posts text and pictures as a comment, with
GitHub CLI 2.99 or newer. Run it only when the user asked for that or says yes. To put them in the description instead, add the text to your draft and
give `gh pr create` the same `--attach` options.
