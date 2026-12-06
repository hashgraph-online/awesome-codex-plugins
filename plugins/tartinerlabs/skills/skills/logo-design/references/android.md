# Android: Adaptive Icons and the Play Store Icon

Android launchers cut the icon into their own shape (circle, squircle, rounded square) and move its layers when the user drags it. Start from the symbol-only variant (`rules/logo-system.md`) and supply layers, not a finished shape.

## Adaptive Icon

| Layer | Canvas | Content |
|---|---|---|
| Background | 108×108 dp | A colour or simple pattern that fills the whole canvas |
| Foreground | 108×108 dp | The mark, between 48×48 and 66×66 dp, centred |
| Monochrome | 108×108 dp | The mark as a single flat shape, for themed icons |

- **The centre 66×66 dp is the safe zone.** The outer 18 dp on each side is cropped by the launcher's shape and used for motion, so nothing that matters goes there.
- **Vector drawables** are preferred for every layer. Convert the SVG paths rather than exporting PNGs.
- **No mask, and no drop shadow around the shape.** The launcher draws both.
- **Declare the layers** in `res/mipmap-anydpi-v26/ic_launcher.xml`. Legacy mipmap PNGs serve Android 7.1 and lower; include them only when the app still supports those versions.

```xml
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/ic_launcher_background" />
    <foreground android:drawable="@drawable/ic_launcher_foreground" />
    <monochrome android:drawable="@drawable/ic_launcher_monochrome" />
</adaptive-icon>
```

## Themed Icons

- **Supply the monochrome layer.** From Android 13 the launcher tints it with colours from the user's wallpaper. Newer versions theme an app automatically when the layer is missing, and the automatic result is rarely as clear as a drawn one.
- **Only the shape is used.** The system discards the colours, so the layer is the one-colour version of the mark (`rules/one-colour.md`). A mark that needs two colours to be read needs a redrawn monochrome layer, usually with a gap where the colours met.

## Play Store Icon

- **512×512 px, 32-bit PNG, sRGB, at most 1024 KB,** filling the full square
- **Leave the corners square and add no outer shadow.** Google Play applies a 30% corner radius and its own shadow.
- **Fill the background.** Transparent areas show the store's own background colour.
- **Material's keyline shapes** (square, circle, vertical and horizontal rectangle) help the icon sit evenly beside others. Treat them as a guide, not a requirement.

## Before Submitting

Google Play rejects icons that:
- Imitate interface signals, such as notification dots or download symbols
- Carry ranking, price, or promotional text ("#1", "Sale", "Free")
- Use emoji or repeated special characters
- Use another brand's logo without permission
