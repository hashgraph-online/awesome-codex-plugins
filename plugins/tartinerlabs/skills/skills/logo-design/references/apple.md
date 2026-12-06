# Apple Platforms: App Icons

An app icon is the logo's symbol adapted to a shape and material the system controls. Start from the symbol-only variant (`rules/logo-system.md`) and give the system flat, unmasked artwork; it adds the corner shape, the Liquid Glass material, and the shadows.

## Canvas

| Platform | Master size | Shape the system applies |
|---|---|---|
| iOS, iPadOS, macOS | 1024×1024 px | Rounded rectangle |
| watchOS | 1088×1088 px | Circle |
| visionOS | 1024×1024 px | Circle, with a background and one or two layers shown in depth |
| tvOS | 800×480 px | Rounded rectangle, two to five parallax layers |

- **Supply square, unmasked artwork.** Pre-rounded corners produce jagged edges and weaker highlights once the system masks them again.
- **The background is opaque and reaches every edge.** Foreground layers may be translucent.
- **Keep the mark centred,** with room around it. The mask and the highlights use the edges.

## Layered Icons

- **Icon Composer is the preferred format** for iPhone, iPad, Mac, and Apple Watch: a background plus one or more foreground layers, in at most four groups. Xcode 26 and later build from it and generate flattened icons for earlier OS releases.
- **Export each layer as its own SVG** from the logo source, with text converted to paths (`rules/svg-craft.md`). PNG layers work but do not scale as cleanly.
- **Leave the mask out of the layers.** Export the shapes only.
- **A single flat image is the fallback.** The system splits it into foreground and background itself, and applies the glass material only to large, simple shapes.
- **tvOS uses an image stack** in the asset catalog, not Icon Composer.
- **A project that still uses an `AppIcon` asset catalog** keeps working. Move to the layered file when the icon is being redrawn anyway, and check the result on the oldest supported OS.

## Appearances

iOS, iPadOS, and macOS show the icon in default, dark, clear, and tinted appearances, each in light and dark. The system generates any variant that is not supplied.

- **Check all of them.** A mark that depends on two colours to be read disappears when tinted or clear, which is the one-colour test again (`rules/one-colour.md`).
- **Keep the same shapes in every variant.** Change the colours, not the drawing. App Review requires icon variants to be similar.
- **In an asset catalog,** the dark variant has a transparent background and the tinted variant is greyscale.

## What Makes It Work

- **Simple, filled, overlapping shapes** with clearly defined edges. Very thin lines do not take the material and vanish at small sizes.
- **A solid or gently graded background.** Avoid photos, screenshots, and copies of interface elements.
- **No shadows, bevels, glows, or highlights of your own.** The system adds them, and two sets look wrong.
- **Lettering only when it is the brand** (a monogram). The app's name already appears under the icon.
- **No pictures of Apple hardware,** and nothing from another platform.

## Before Submitting

- The team holds the rights to everything in the icon, and it uses no other developer's icon or brand
- The icon suits a general audience
- Alternate icons, when the app offers them, follow the same rules and are reviewed too
