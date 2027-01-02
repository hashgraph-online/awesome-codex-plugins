# Jetpack Compose Notes

Consulte estas notas somente em um pedido isolado e explícito sobre Jetpack Compose. Para reconstruir telas de iPhone, siga o [roteiro único do ReOS](../../reos/SKILL.md).

## Default primitives

- Use `Scaffold`, `TopAppBar`, `BottomAppBar`, `NavigationBar`, `Column`, `Row`, `Box`, `LazyColumn`, and `LazyVerticalGrid` before custom layout containers.
- Use `Modifier.padding`, `fillMaxWidth`, `fillMaxSize`, `aspectRatio`, `clip`, and `background` to match visible structure.
- Use `Card`, `Surface`, or plain containers only when the screenshot actually shows a surfaced region.

## Styling guidance

- Use `TextStyle`, `fontSize`, `fontWeight`, `letterSpacing`, and `lineHeight` to approximate visible typography.
- Use `Color`, `Brush`, `shadow`, and `border` conservatively to match the screenshot.
- Prefer Material icons only when the reference looks like platform-default iconography.

## Interaction guidance

- Use `clickable` or Material button components with pressed-state styling when controls are visibly tappable.
- Use lazy containers only for screens that clearly overflow.
- Preserve Android-style spacing and density when platform cues point to Android.

## Avoid

- Avoid applying Material theming flourishes that are not visible in the screenshot.
- Avoid adding extra elevation or ripple emphasis beyond what the reference suggests.
