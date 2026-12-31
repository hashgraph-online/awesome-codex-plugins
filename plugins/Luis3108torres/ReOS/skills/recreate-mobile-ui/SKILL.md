---
name: recreate-mobile-ui
description: Implement an authorized screen or original mockup in SwiftUI or another native mobile framework. Use for a single screen, its tokens and interactions.
---

## Uso no ReOS

Use este módulo dentro do [escopo do ReOS](../reos/SKILL.md). No fluxo iOS use SwiftUI e APIs públicas. Observe somente a interface acessível no app de referência. Para terceiros, use o comportamento como referência com projeto visual próprio. Reserve testes ativos, depuração, inspeção interna e perfis ao projeto próprio ou autorizado. O guia ReOS define quando usar este módulo e a saída que alimenta a próxima etapa. A referência visual é o design autorizado ou o mockup original do novo app. Use a trilha SwiftUI.

# Recreate Mobile UI

## Overview

Recreate a single mobile screen from a screenshot or mockup without inventing extra UI. Match visible structure, spacing, typography, color, radii, shadows, icon sizing, and interaction states as closely as the reference allows.

## Input Contract

- Require a screenshot or mockup.
- Accept an optional target framework: SwiftUI, Jetpack Compose, Flutter, or React Native.
- Accept an optional local `DESIGN.md` when the project already has a documented visual system.

## Output Contract

- Produce one self-contained mobile screen in the requested framework.
- Do not add or remove visible elements.
- Add pressed states for tappable controls.
- Add scroll behavior only when overflow is visually implied.
- Keep the layout resilient to shorter and taller device heights.

## Workflow

1. Inspect the image.
   Identify platform cues, navigation patterns, major regions, hierarchy, obvious component families, and any visible scrolling or modal presentation.
2. Select the framework path.
   Use the user-requested framework when provided. Otherwise follow the repo or project context. Read the matching framework reference before coding.
3. Extract tokens approximately.
   Infer palette, spacing rhythm, corner-radius scale, shadows, type roles, icon sizing, and image aspect ratios from the screenshot.
4. Build the structure first.
   Recreate the visible layout with native primitives before spending time on polish.
5. Apply styling and states.
   Match the extracted tokens, then add pressed states and overflow behavior only where the screenshot supports them.
6. Resolve ambiguity conservatively.
   Prefer visible silhouette, spacing, and hierarchy over invented semantics. Use `DESIGN.md` only as a tie-breaker.
7. Run the final fidelity review.
   Check the finished screen against `references/fidelity-checklist.md` before returning.

## Ambiguity Rules

- Treat the screenshot as the source of truth.
- Treat an explicit user instruction as higher priority than defaults.
- Treat a local `DESIGN.md` as a supporting reference, not a replacement for the screenshot.
- Use `references/style-families.md` only when the screenshot is incomplete and no stronger local source exists.
- Do not claim exact values when the image only supports approximation. Match the visual result instead.

## DESIGN.md Integration

- Read a local `DESIGN.md` only when one already exists or the user explicitly provides it.
- Use `DESIGN.md` to resolve missing values such as semantic color intent, type hierarchy naming, or component state behavior when the screenshot alone is ambiguous.
- Do not generate, update, or synthesize `DESIGN.md` in v1.
- Do not fetch remote design-system files automatically.

## Framework References

- SwiftUI: `references/swiftui.md`
- Jetpack Compose: `references/compose.md`
- Flutter: `references/flutter.md`
- React Native: `references/react-native.md`
- DESIGN.md handling: `references/design-md-integration.md`
- Fallback visual archetypes: `references/style-families.md`
- Final review: `references/fidelity-checklist.md`

## Guardrails

- Keep the task to one screen unless the user explicitly asks for more.
- Prefer native primitives over custom layout tricks when both can produce the same result.
- Do not introduce new third-party UI or icon dependencies solely to match a screenshot unless the repo already uses them or the user explicitly asks for them.
- Do not invent hidden flows, extra tabs, or missing panels.
- Do not turn a sparse screen into a dashboard.
- Do not force a branded style-family fallback when the screenshot already establishes the visual language.
