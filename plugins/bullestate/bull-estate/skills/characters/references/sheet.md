# Making a character sheet yourself

Only when `create_character` showed no sheet options, or the user wants another model. Later keyframes copy this picture, so it shows the approved person and nothing else.

## The method: a layout board plus the face

Image 1 is the server's layout board (a grey mannequin posed in three panels), Image 2 the face photo. The board fixes framing, crop and scale, so the model only dresses the figure and gives it the face. Without it, GPT Image tends to draw a second head and Seedream draws the front figure too large. The board's URL is in `get_model_params` for the sheet model.

## Settings

| | Model | Settings |
|---|---|---|
| Recommended | `image/gpt-image-2.5-sunburst` | `extras.image_size: { "width": 2560, "height": 1440 }`, `extras.quality: "high"` |
| When Sunburst refuses or fails | `image/seedream-5.5` | `aspect_ratio: "16:9"`, `extras.resolution: "2K"` (offer it; never switch silently) |
| Face portrait of a fictional presenter | `image/gpt-image-2.5-sunburst` | `extras.image_size: { "width": 1536, "height": 2048 }`, `extras.quality: "high"` |

`image_url` is the board; `extras.image_urls` is the face first, then a full-body or outfit photo.

## Layout

16:9, three equal panels with thin white lines between them, flat mid-grey backdrop, one soft even front light.

- **Left:** the outfit from the front, headless at the neck, at the same scale as the back view.
- **Centre:** the whole figure from behind, head to feet.
- **Right:** a large head-and-shoulders view facing the camera.

One face only: extra small faces compete with the big one and later models copy the wrong one. Mid-grey keeps exposure neutral, and scene light belongs to the shots.

## Prompt template

```text
Image 1 is the layout. Keep its exact composition: the three equal-width panels and white separators, the flat mid-grey backdrop and even front light, and in each panel the same framing, figure position and crop. In the left panel the figure has no head and grey backdrop fills the space above the neck; the centre figure is seen from behind at the same scale; the right panel is the large head-and-shoulders view. The mannequin sets only the layout and the pose: the body's shape, size and proportions and the rendering style come from the words below.
Replace the grey mannequin in every panel with this person, a real photographic person with natural skin texture. Image 2 is the only source of their face: the same face shape, brows, eyes, nose, lips, skin tone, marks and hairline, a full likeness. Ignore Image 2's background, light and clothes.
{Age as a number}, {build in plain physical words}, {hair: colour, length, texture, styling}. They wear {each garment, top to shoes: fit, colour, material, two or three details}. Arms relaxed at the sides, empty relaxed hands.
Left panel: the front of the outfit from the neck down to the shoes, headless exactly as the mannequin in Image 1. Centre panel: the whole figure from behind, head to shoes. Right panel: the face and shoulders, calm and friendly, eyes to the camera. The face appears only in the right panel; the clothes are identical in every view.
```

## Writing rules

- With a face photo, the face comes only from it; never describe the features in words as well.
- Build in plain physical words; the mannequin's average body does not override them.
- Plain clothes: no logos, printed words, name badges or sunglasses. A brokerage logo belongs in motion graphics, not on the jacket.
- Name buttons plainly ("two dark buttons").

## Fictional presenter

Make the face portrait first (front view, head and shoulders, white backdrop, even light, the brief's age, skin, eyes and hair, a friendly neutral expression). Once the user approves it, it becomes the face image above and the Character's profile picture.

## Check

Exactly one face, in the right panel; front and back at the same scale; the same clothes in every view; the likeness matches the photos. Show the sheet and wait for the user's approval before `update_character({ id, image_url })`.
