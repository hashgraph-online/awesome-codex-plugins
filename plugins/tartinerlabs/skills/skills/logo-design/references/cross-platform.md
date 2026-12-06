# React Native, Expo, and Other Cross-Platform Apps

One logo, exported once per platform. The drawing rules come from [apple.md](apple.md) and [android.md](android.md); this file covers where a cross-platform project keeps the files.

## Expo

Expo reads the icons from the app config (`app.json` or `app.config.*`) and generates the native assets at build time.

| Key | Source image |
|---|---|
| `icon` | 1024×1024 PNG, square, opaque, corners left square. The default for both platforms. |
| `ios.icon` | A PNG path, an object with `light`, `dark`, and `tinted` images, or the path to an Icon Composer file |
| `android.adaptiveIcon.foregroundImage` | The mark inside the adaptive safe zone, on a transparent background |
| `android.adaptiveIcon.backgroundColor` or `backgroundImage` | The background layer. The colour defaults to white, so set it. |
| `android.adaptiveIcon.monochromeImage` | The single-shape mark for themed icons |

- **The iOS PNG must be exactly square with no transparent pixels.** The build fails or shows black corners otherwise.
- **Size the adaptive foreground like the native layer:** the mark within the centre 66 of a 108-unit canvas (about 61% of the width). An image that fills the canvas is cropped by the launcher.
- **Icon Composer files** are supported from Expo SDK 54. Check the SDK version in `package.json` before pointing `ios.icon` at one.
- **The splash screen** is configured through the `expo-splash-screen` config plugin: a 1024×1024 PNG of the symbol on a transparent background, an `imageWidth`, a `backgroundColor`, and a `dark` variant.
- **Read the installed SDK's own documentation** for the current keys; they change between SDK versions.

## Bare React Native, Flutter, and Others

- **Bare React Native** keeps the native projects in `ios/` and `android/`. Place the assets as [apple.md](apple.md) and [android.md](android.md) describe.
- **Flutter and similar stacks** usually generate both sets from one config through an icon package. Give it the same sources: a 1024 square, an adaptive foreground and background, and a monochrome layer.
- **Web output** (Expo web, Flutter web) also needs the favicon set in [web.md](web.md).
