# New camera angles from one image (换视角)

One image of a scene becomes the same moment seen from another camera: the reverse of an over-the-shoulder shot, a high wide shot, a low angle, a side view, a close-up. Used for the shots a scene needs around one key image (a storyboard's other panels, first frames for the next clips), and for a product seen from another side.

## 1. Say where the camera goes, in camera words

Name the new camera position, not "a different angle": reverse shot over [whose] [left/right] shoulder; from about a second-floor window looking down; at knee height looking up; from the side, level with the face; a close-up of [what]. Add what's in the foreground (a blurred shoulder, a doorframe) and roughly how far apart people stand.

> Image 1 is a frame from a film. Show the same moment from [the new camera position]. [Who is where, facing which way; what is out of focus in the foreground.] The same place, [the details that make it that place: the sign, the light source and its colour, the weather], the same clothes, the same light and colour grade. [Ratio] photoreal film still. No text, no subtitles.

Keep the ratio of the clip the image will open. Use a model whose "best for" covers editing an existing image.

## 2. Keep the sides of the action

People must stay on the same side of the frame from one shot to the next (the 180-degree rule, `storyboard.md`): if she is on the left and he on the right in the source, she stays left and he right in the new shot, and a reverse shot puts the camera on the same side of the line between them. Say it in the prompt when the model gets it wrong, and check it on every result.

## 3. Faces the source doesn't show

A new angle shows what the source hid, and the model invents it: the face of someone seen from behind, the back of a product, the other side of the room. When that person or thing has a character sheet or a product photo, pass it as a second `--ref` and say in the prompt which image is whose face (`sheets.md`); otherwise the invented face is a new person in every shot. For a product, ask for a photo of the side you need rather than letting the model make one up (`product.md`).

## 4. Check

The place still reads as the same place (the sign, the light, the weather, the colours), the clothes and props match, the sides of the action hold, nothing the prompt didn't ask for appeared, and any text in the frame is no worse than in the source (garbled signs in the source stay garbled). Fix one thing by editing that image, not by generating again.

What our test showed (2026-12-10, Nano Banana 3, 1K, one try each, a 9:16 frame of a woman facing a man seen from behind on a rainy neon street): a reverse shot over her shoulder and a high wide shot both kept the street, the neon, the rain, the clothes and who stands on which side. The man's face, never shown in the source, was invented; with a sheet for him it would have been his.
