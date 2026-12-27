# A world of pictures

A few pictures that lie inside each other, stand side by side or show the same place at another hour make one world, and [one take](take.md) flies through it.
Start with one rich picture and take it until it is perfect. Then follow the story: outward, inward, along and through time.

```json
"house": {"shows": "A hand-made model of a Victorian house, cut open like a doll's house, seen straight on, copper pipes linking all its rooms."},
"bench": {"around": {"house": [0.39, 0.17, 0.6]}, "shows": "It stands on a long workbench before a plain plaster wall, empty in the left 38 percent."},
"bath": {"within": {"house": [0.2, 0.235, 0.22]}, "shows": "The bathroom with its roll-top bath, copper pipes and green tiles."},
"night": {"from": "bench", "shows": "A quarter past three at night: every lamp is out, faint moonlight from the left."},
"house-night": {"within": {"night": [0.39, 0.17, 0.6]}, "shows": "The house by moonlight, its rooms dark blue-grey."}
```

A street, a belt or a shore to walk along is taken in stretches, and then the places where they meet:

```json
"monday": {"shows": "Four small houses of one terrace, square on, the lines between them at 0, 25, 50, 75 and 100 percent of the width."},
"tuesday": {"from": "monday", "shows": "Another four houses, further along, every horizontal at the same height, the first line exactly at the left edge. It rains."},
"monday-tuesday": {"joins": ["monday", "tuesday"], "shows": "Slates, gutter, kerb and road run through. The rain begins: over the width of a house the tarmac starts to shine."}
```

- **`around`** shrinks a picture into an empty frame and has its surroundings painted: to a fifth in the middle, or at `[left, top, width]`. Two journeys meet in one that
  keeps a place for each: `{"europe": […], "andes": […]}`.
- **`within`** enlarges a part of a picture and has it taken again, sharp, with nothing moved. Every part can be entered, again and again.
- **`from`** is the same frame at another moment: dusk, the leak, the repair. For another hour take the widest picture first and look `within` it for the closer ones, so
  the light agrees.
- **`joins`** lays the right half of one beside the left half of the next and has the cut painted away: slates, kerb, tablecloth and weather run through. Never show two stretches
  without it: every eye finds the line.
- **One line of sight.** Straight down, or straight ahead through the middle; say it in `look`, with the light always from the same side. A tilted camera cannot be nested.
- **Say what continues.** Whatever the frame cuts, a roof or a river, needs its other half in what is painted around it. Keep hands out of the close picture, or whole
  with their owner: a cut-off hand comes back as a giant's.
- **A step outward is up to five times as far, a step inward three to five times as near.** Each takes a minute. Four to eight pictures tell most stories.
- **Every resting place** is a picture you would hang on a wall, twice as large for sharp screens: `--sharpen` it. `design check` names the soft ones.
- **Show what throws a shadow.** Flags, a tree, a window: the eye looks for the cause, so let it hang or stand in sight, on the light's side. A shadow follows its thing's
  outline; one that ends in a ruler's line is a fault to paint away.
- **Look at each join** in `joins.png`. A straight edge, or a road that stops: `design pictures … --mend bench`. A middle that changed: `--only bench` takes it again.

`design pictures` measures where each picture really lies and how its tones differ, and writes both to `nest.js`. Copy that beside the page and prepare the pictures; 1400 px and `--quality .5` do for those the camera only passes.
