# React Native Notes

Consulte estas notas somente em um pedido isolado e explícito sobre React Native. Para reconstruir telas de iPhone, siga o [roteiro único do ReOS](../../reos/SKILL.md).

## Default primitives

- Use `SafeAreaView`, `View`, `Text`, `Image`, `ImageBackground`, `ScrollView`, `FlatList`, and `Pressable` before third-party layout abstractions.
- Use flexbox, `gap` where available, `padding`, `margin`, `borderRadius`, and `shadow` props to recreate visible geometry.
- Use `StyleSheet.create` for clarity unless the project already uses another styling system.

## Styling guidance

- Use explicit font sizing, weight, line height, and letter spacing when the screenshot depends on type precision.
- Use image placeholders sized to the visible frame when real assets are unavailable.
- Use an icon library only when the project already depends on it or the user explicitly asks for that package.
- Otherwise use local assets, simple vector shapes, text glyphs, or placeholders that preserve the visible size and alignment without adding a new dependency.

## Interaction guidance

- Use `Pressable` states for tappable controls.
- Use scrolling containers only when the reference implies overflow.
- Keep one screen self-contained and avoid introducing navigation libraries unless the user asks for an integrated app flow.

## Avoid

- Avoid adding default platform wrappers or header chrome that are not visible in the screenshot.
- Avoid adding new icon or UI packages just to imitate a screenshot detail.
- Avoid mixing multiple styling systems inside one delivered screen.
