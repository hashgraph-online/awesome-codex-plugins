# SwiftUI Notes

Use SwiftUI when the user asks for iOS, SwiftUI, or Apple-native output.

## Default primitives

- Use `NavigationStack`, `TabView`, `ScrollView`, `List`, `VStack`, `HStack`, `ZStack`, and `LazyVGrid` before custom containers.
- Use `.safeAreaInset`, `.toolbar`, `.sheet`, and `.overlay` for visible system-style regions.
- Use `RoundedRectangle`, `UnevenRoundedRectangle`, `Capsule`, and `Circle` to match visible geometry.

## Styling guidance

- Map approximate type roles to semantic fonts first, then refine with `.font(.system(size:weight:design:))` when the screenshot needs tighter control.
- Use `.foregroundStyle`, `.background`, `.overlay`, `.shadow`, and `.opacity` for surface treatment.
- Match icon sizing with SF Symbols only when the screenshot clearly reads as system iconography. Otherwise use custom assets or placeholders.

## Interaction guidance

- Use `ButtonStyle` or pressed-state modifiers for visible tap feedback.
- Use `ScrollView` only when the screenshot implies content extends beyond the viewport.
- Use placeholder images sized to the visible frame when real media is unavailable.

## Avoid

- Avoid adding Apple-default chrome not visible in the screenshot.
- Avoid relying on adaptive list styling when the reference is clearly custom.
