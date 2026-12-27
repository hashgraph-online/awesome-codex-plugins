# Product screens

For an app, a dashboard or any tool people work in. The picture here is their own work, so the design is in what comes
first, what stays out of sight and how it behaves on a bad day.

## Plan the screens

1. List the jobs in the user's words, how often each comes up, and what goes wrong when it is done badly.
2. Choose what organises the product: the objects people handle, the hours of their day, or the decisions waiting for them.
   Describe the main screen each way in three lines, with real names and numbers, before choosing. The usual sidebar, cards and chart is what you get by not choosing.
3. For every screen, name the one thing it must make obvious, then the next action. Everything else is quieter than those two.
4. Give it a look of its own, from [looks](looks.md). The trade has one already: a harbour chart, a score, a ledger, the dial it trusts at night. Draw the work the way its
   people draw it, and let one thing on it answer the hand: a ship lifted from her berth turns the plan into a chart of where she would touch bottom.
5. Write each screen and state in `design.json`. The check opens every one, and the pictures land on one sheet:

```json
{
  "version": 1, "root": "site", "facts": ["design.md", "brief.md"],
  "screens": {
    "ward": {
      "open": "index.html",
      "never": {"loading": "The page keeps its own data."},
      "states": {
        "empty": {"storage": {"patients": []}},
        "error, no signal": {"offline": true, "do": [{"click": "text=Hand over"}]},
        "long names": {"open": "index.html?sample=long"},
        "evening": {"at": "2026-12-22T19:38", "dark": true}
      }
    },
    "orders": {"open": "http://localhost:5173/orders", "states": {
      "empty": {"network": {"*/api/orders*": {"json": []}}},
      "loading": {"network": {"*/api/orders*": "never"}},
      "error": {"network": {"*/api/orders*": 500}},
      "long": {"network": {"*/api/orders*": {"json": [{"id": 1, "customer": "Wilhelmina Featherstonehaugh-Cholmondeley"}]}}}
    }}
  },
  "accept": [{"rule": "endless-motion", "at": "#sea", "why": "It shows the tide now."}]
}
```

A state may set `open`, `at` (the clock), `storage`, `network`, `offline`, `dark` and `still`, then `do` a list of `click`, `hover`,
`type` (`["#name", "Ada"]`, in place of what the field held), `press` (`Enter`, `k`, `Shift+ArrowLeft`), `drag` (`["#card", "#done"]`, by finger on a phone), `lift` (a drag that is still in the hand), `file` (`["#csv", "till.csv"]`), `scroll` and `wait`: milliseconds, or
what must be there by then, such as `text=Saved`. Routes read `#/orders`. Each screen shows `empty`, `loading`, `error` and `long`, or says under `never` why it cannot happen there.
The steps run for every width, and on your server for real: answer what they would write under `network`. What the check presses by itself writes nothing.
An entry of `accept` takes the place `at` as the check prints it, or `*`; `"says": "stats.example"` keeps it to findings with those words, which a `script-error` needs, and `"screen": "ward (evening)"` to one screen or state.

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" --pretty design check --plan design.json --screen "ward (empty)"
python3 "{plugin_root}/scripts/zagrosi_skills.py" --pretty design look --plan design.json --out {scratch}
```

## Build the system first

Tokens, type, spacing and the few components the screens share come before any screen, in one file the others import. The face is a quiet sans with
tabular figures, compared in the app's own words with `design type --size 13`, also in one style, such as `--face "Archivo:ital,wdth,wght@1,88,400"`, and shipped with the app. The check
reports `drift`: a size, face or button only one screen has. Six text sizes, one accent, one radius, one shadow or none.

## Make it feel made

- **Density is kindness** to someone who uses it all day; air is kindness to someone who comes once. Decide which this is.
- **Rank with weight, size and place** before boxes and colour. Colour is for state. The most urgent thing may shout; nothing else does.
- **Numbers** align on their decimals, use tabular figures and carry units. A chart answers one question, says the answer in its title and
  labels its lines directly.
- **Act where the thing is.** Edit in place, undo instead of "Are you sure?", keep what was typed when something fails.
- **Say what happened** in the words of the job: "Handed to Tom at 19:42", not "Success", and where it covers nothing people press. An error says what to do next. An empty screen
  shows what it will hold and how to begin.
- **Hands and places:** gloves, sun, one thumb, a shared screen. Targets of 44 px, the main action within reach.
- **Speed is a look.** Answer a press within a tenth of a second, even if only to say it was heard. Movement takes 150 to 250 ms and starts
  from the thing that was pressed.
- **The keyboard** reaches everything, focus is always visible, and a dialog gives focus back.
- **Sample data** tells one believable story: dates are near today, names have awkward lengths. Compute every number from one small model of the day,
  never type it, and test that the screens agree. With `data-sample` on the body and the word "sample" in sight, the facts check leaves it alone: compare its
  numbers with the brief yourself.

## A product on a page

For software, the product is the best picture a website has. Build it in HTML and SVG, never as an image:

- One real screen, large, in a window with a radius of 20 and one wide soft shadow. Dark on a pale section, or pale on a photograph from the shoot.
- The data of one believable day: the names, times and odd lengths a customer would see, and the case the story told above.
- Its own type sizes, 12 to 17 px, and one thing in the accent: what the visitor should look at.
- It works. A row opens its detail, a sound plays, a filter filters. What cannot work is not drawn as a button.
- Around it, three or four close-ups of single moments beat a grid of features: a cropped card on its own ground, one line under each.
