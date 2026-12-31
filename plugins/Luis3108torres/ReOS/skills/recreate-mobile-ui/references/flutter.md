# Flutter Notes

Consulte estas notas somente em um pedido isolado e explícito sobre Flutter. Para reconstruir telas de iPhone, siga o [roteiro único do ReOS](../../reos/SKILL.md).

## Default primitives

- Use `Scaffold`, `SafeArea`, `Column`, `Row`, `Stack`, `ListView`, `GridView`, and `CustomScrollView` before custom render logic.
- Use `Container`, `DecoratedBox`, `ClipRRect`, `Positioned`, and `Padding` to recreate visible surfaces and spacing.
- Use slivers only when the screenshot implies complex scrolling behavior.

## Styling guidance

- Use `TextStyle` with explicit size, weight, height, and letter spacing when the screenshot needs fidelity beyond the theme defaults.
- Use `BoxDecoration`, `BorderRadius`, `BoxShadow`, gradients, and borders only when they are visible in the reference.
- Prefer placeholders with the correct aspect ratio and shape for avatars or imagery.

## Interaction guidance

- Use `InkWell`, `GestureDetector`, or button widgets with visible pressed-state treatment for tappable controls.
- Use `SingleChildScrollView` or list-based scrolling only when overflow is implied.
- Keep the widget tree straightforward and screen-local in v1.

## Avoid

- Avoid turning theme setup into the deliverable when the task is a single-screen recreation.
- Avoid adding navigation or routes not visible in the screenshot.
