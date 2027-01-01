# Product photos (商品图)

From the user's own photo of a real product: a white-background main image for a shop listing, and scene (lifestyle) images that put the same product in a setting. The product must stay the product they sell: same shape and proportions, colours, pattern, logo and every printed word. A picture that shows something else is a return and a complaint, so fidelity comes before looks.

## 1. Look at the photo first

Before writing any prompt, look at the photo and write down what must not change, in words a model can follow: the shape (tall or squat, straight or tapered), every colour, patterns with their count ("five yellow stripes"), the logo and its place, the printed text word for word, the parts (handle on the right, a cap, a strap). Put this description in every prompt for this product. A count or a word in the prompt is something you can check afterwards; "keep it the same" alone is not.

Better photos give better results: the whole product in frame, sharp, in daylight, the label facing the camera. If the photo hides a side the image must show, ask for a photo of that side rather than letting the model invent it. Several photos of one product can go in as several `--ref`s; say in the prompt what each one shows.

## 2. White-background main image

Ask which shop it is for first: the rules differ, and they decide the shadow, the share of the frame and the size. As the shops' own help pages put them on 2026-12-10 (check the current page when it matters):

| Shop | Background | Product fills | Shadow | Size |
|---|---|---|---|---|
| Amazon | pure white 255, 255, 255 | 85% | not ruled out | 500 px minimum on the longest side, 1000+ for zoom |
| Google Merchant Center | not set | 75% to 90% | not ruled out | 500 × 500 minimum, about 1500 × 1500 recommended |
| 淘宝 白底图 | #ffffff | touches the edges (a square product all four, a tall one top and bottom, a wide one left and right) | none | 800 × 800 |
| 京东 白底图 | pure white | touches the edges, the same way | not stated | 1:1, over 480 × 480 |
| 拼多多 白底图 | pure white | fills the frame, no white margin | none | 480 × 480 |
| Shopify | not set | not set | not set | 2048 × 2048 suggested for square |

All of them: one product, no added text, logos, watermarks, borders or props.

Use a model whose "best for" covers editing an existing image, 1:1 unless the shop asks for another ratio. Make it at 2K when the shop has a minimum size: the image is cropped afterwards, and a 1K image cropped to fit the product can end up under it. In our test (one striped mug, three models) every model kept the pattern; they differed in the background and in the shape, see section 4.

> Image 1 is a photo of a product. Make an e-commerce main image of exactly this product: [the description from step 1]. Pure white background, seamless, no floor line or horizon, [only a soft contact shadow under the base / no shadow at all]. The product upright and centred, seen from the same angle as the photo, filling most of the frame. Even, soft studio light, the whole product in sharp focus. No props, no text, no watermark.

Then make the background truly white. Models return 250 to 254 where a shop checks for 255, and some return light grey. Fill from the four corners with ImageMagick:

```sh
magick in.png -fuzz 4% -fill white -draw "color 0,0 floodfill" -draw "color W,0 floodfill" -draw "color 0,H floodfill" -draw "color W,H floodfill" out.png
```

(W and H are the width and height minus 1.) Check the result: the corners read 255, 255, 255, and nothing white on the product itself (a white handle, the inside of a mug, a white label) was eaten into the background. When it was, the background was too grey to start with: lower the fuzz, or remake the image with a model that gives a whiter background, rather than raising the fuzz. Without ImageMagick, say so and deliver the image as made.

Then set how much of the frame the product fills. Models don't hit a share asked for in the prompt (our test image came back at 75%), so measure and crop: trim to the product, then put it back on a white square whose side is the product's longest side divided by the share (0.85 for Amazon; 1, touching the edges, for 淘宝, 京东 and 拼多多). Resize down to the shop's size last, never up past what was generated.

```sh
magick out.png -fuzz 2% -trim +repage product.png    # its width and height: magick identify product.png
magick product.png -background white -gravity center -extent SxS main.png    # S = longest side / share
```

Last, keep the image marked as AI-made. Some models embed a C2PA record saying so, and every edit above removes it; Google Merchant Center requires the IPTC field that says it and forbids removing it. Write it back on the final file:

```sh
exiftool -overwrite_original -XMP-iptcExt:DigitalSourceType="http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia" main.jpg
```

For Amazon, an image with a photorealistic person who was entirely AI-generated also needs `exiftool -overwrite_original -XMP-dc:Subject+=contains-synthetic-performer main.jpg`. Without exiftool, tell the user these fields are missing.

## 3. Scene images

Same product, a setting where it's used. Describe the place, the light, what's around it and where the camera is; keep the product description from step 1 word for word.

> Image 1 is a photo of a product. Put exactly this product, [the description from step 1], on [the place] in [the light]. [What's around it, out of focus]. Camera at [height], the product sharp in [part of the frame]. A photoreal lifestyle photo for an online shop. No text, no logos, no watermark.

- Make scenes from the original photo, not from the white image: every generation from a generated image drifts a little further.
- One scene per prompt. A batch of settings is a batch of separate requests; quote them together and ask once.
- A scene that will open a product video is made in the video's ratio (9:16 for a vertical clip), with space around the product for the camera to move; pass it to the video as `--first` (references/video.md).
- Props must not look like part of the product or carry other brands.
- 淘宝 and 天猫 scene images must not have a white background, and are 800 × 800. Most shops ban added text, logos and borders on every image, not just the main one.
- Mark the final file as AI-made, as in section 2.

## 4. Check every image against the photo

Side by side with the original: the shape and proportions, each colour, the pattern count, the logo and its place, every printed word letter by letter, the parts. Fix one detail by editing that image (name the detail and the change), not by generating again from scratch.

What our test showed (2026-12-10, one mug with five yellow stripes, a blue rim and a white handle, 1K, one try each): all three models kept the five stripes, the rim and the handle in both the white image and the scene. The differences were elsewhere. Seedream 5.5's white background came back light grey, and the corner fill then ate the mug's white stripes and its inside. Nano Banana 3's and GPT-Image 2.6 Sunburst's came back near white and filled cleanly. GPT-Image drew the mug taller and with a thicker rim than the photo; Nano Banana 3 stayed closest to it and was the cheapest. A plain pattern is the easy case: small print and logos weren't in this test, so check them closely.

Shops judge the result as a photo of what the buyer gets: Amazon asks for the real scale, quantity and colour; Etsy wants at least one unedited photo of the item in each listing and bans edits that make it look different; 淘宝, as reported in 2025, bans AI composites that misstate the product. A product the photo doesn't show can't be made up.
