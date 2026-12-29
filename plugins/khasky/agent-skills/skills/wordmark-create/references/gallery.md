# The gallery

The page exists so that the user can compare, open one large, and answer with numbers. It shows the lettering and stays out of its way.

## What it delivers

```
index.html          the page
logos/<number>.svg  one file per variant, named by its number
```

Plain files that open from disk with no network and no build step. Where the host can publish a private page, publish the same files there. The working material (briefs, drawings, contact sheets) stays outside this folder.

## The page

- **Two sections:** saved ones with their old numbers, then the new ones. Each heading gives its count.
- **A card** holds the lettering on its real ground, the number, the name, one line that states the idea, and a button to mark it. The number is the largest text on the card.
- **Every card is the same size** and the lettering is fitted into it with equal margins, so that a wide one and a block can be compared.
- **Opening one** shows it as large as the window allows, on the same ground, with its number, name and idea. Next to it, the same lettering at about 180 and 90 pixels wide.
- **Moving between them** works by arrow keys, buttons and swipe, in the order of the page. The first has no "back" and the last no "next".
- **Marks** survive a reload, and a button shows only the marked ones with their count.
- **The address carries the number** of the open variant, so that a link points at it.
- **The interface** is one neutral sans serif in the user's language, in the two colors of the logos and a gray. No decoration, no praise, no introduction, no motion except the slide between variants.

On a phone the cards form one column, buttons are at least 44 pixels high, and the page does not scroll sideways.

## Numbers and names

A number belongs to one variant forever. New ones continue from the highest number ever shown, so the numbers of dropped variants stay unused. When a variant is drawn again after a request, it gets a new number.

A name is one to three words for the idea: the way the letters behave, or the feeling they give. It suits the subject's tone, does not joke when the subject does not, and is not used twice in any round. The line under it says what to look at, in one sentence, without praise.

## Order

The strongest and most different first, because many people judge the set by the first screen. Neighbors differ in kind, weight and layout. The hairline ones and the quietest go toward the end. Grouping by kind makes the page look like a font catalog and hides the good ones.

## Checks in the browser

Run them on the final files, at 1440 and at 390 pixels wide, each in a fresh page:

| Check | Passes when |
| --- | --- |
| Count | The number of cards equals the sum of both headings, and every number and name is unique |
| Pictures | After all of them have loaded, none is broken, and no request fails |
| Order | Opening one and moving forward four times shows the next four numbers, with the picture and the text in step |
| Back and close | Back, the close button and Escape work, and focus returns to the card |
| Address | Opening the page with a number in the address shows that variant |
| Marks | A mark is still there after a reload, and the filter shows exactly the marked ones |
| Edges | The first has no way back, the last no way forward |
| Layout | Nothing is cut off, overlapping or scrolling sideways |
| Errors | The console has none |

Wait for the pictures before counting the broken ones: a page measured while loading reports faults that are not there. When a fault appears once, repeat the check before believing it or dismissing it.

Look at a screenshot of the first screen and of one opened variant. Remove test marks and stop any server started for the checks.

## Publishing a new round

- Same address every round. The user keeps one link.
- Before replacing, confirm that the live version is the one published last. If someone changed it since, read it first.
- Replace the whole set, so that dropped variants leave the page. Keep the previous round's files locally: a dropped variant is sometimes asked for again.
- Say whether the published page itself was opened. A check of the local copy is reported as that.

## Saving the picks

Copy the file from the gallery. It is not traced or exported again.

- Name: the subject, `logo`, the number and the variant's name in plain Latin letters, joined by hyphens, in the folder the user named.
- A name already taken is reported, and nothing is overwritten.
- White lettering is invisible in a viewer with a white ground. For such a file, set the ground as a style on the root element. Browsers show it, most editors ignore it, and the letters stay on transparent ground. Mention this in the report.
- Render the saved file and the gallery file and compare: the pictures are identical.
- When the user lists a number twice, or a number whose name does not match, say so and save what can be identified for certain.
