---
name: ios-skills
description: Implement, debug or review native iPhone and iPad features in SwiftUI or UIKit. Use for navigation, universal links, adaptive layouts, app lifecycle, accessibility and iOS regression tests. Works from source alone.
---

# iOS feature development

Start with the user action and an observable result. For a review, report findings with file and line references and a reproduction path. For a change, implement the smallest complete flow and add a regression check following the project's conventions.

## Trace the feature

1. Identify the iOS target, minimum OS, scheme and existing tests from project files. Prefer the workspace used by CI. Check which source files belong to the target. If the project is generated, edit its source manifest.
2. Trace the entry point through the owning scene, navigation state, model and persistence. Search for every way to enter the screen, including links, notifications and restoration. Keep UIKit and SwiftUI bridges consistent with the surrounding code.
3. Write one failing scenario before changing behavior. On a checkout without Xcode, describe the expected failure and add a test where possible. Distinguish static findings from reproduction.

## Choose checks that match the change

- **Navigation and links.** Parse external URLs into typed routes. Validate scheme, host, path and identifiers before mutating state. Handle a cold launch before authentication completes, a warm launch with an existing path and a repeated delivery. Verify Back returns to the intended parent. Check both the associated domains entitlement and AASA when a universal link fails to open the app.
- **Asynchronous content.** Give the screen or model ownership of its work. In SwiftUI, key asynchronous loading to the input that changes. In UIKit, check reusable views against their current item. Guard against a stale completion even when the underlying service ignores cancellation. Exercise loading, empty, offline, retry and rapid selection changes.
- **Layout.** Respect safe areas, keyboard and Dynamic Type. Check the smallest supported width and an iPad split view if the target supports iPad. Keep sidebar selection independent from compact navigation where needed. Check a long localized value and right-to-left direction before introducing truncation.
- **Interaction.** Use native controls with meaningful VoiceOver labels and values. Give UI tests stable identifiers separate from spoken labels. Include an accessible alternative to swipe-only actions. Check focus after dismissing a sheet and denied permission paths.
- **State.** Keep scene navigation separate from shared domain data. Move UI updates to the correct actor. Test background and foreground transitions and what survives process termination. Avoid raising the deployment target to use a newer API.

## Prove the behavior

Use the project's existing test command when available. For a trusted checkout on a Mac, inspect destinations with `xcodebuild -workspace Shop.xcworkspace -scheme Shop -showdestinations` and select an installed simulator. Adapt this example to the workspace, shared scheme and actual XCTest identifier. Use `-project` for a standalone project.

```sh
xcodebuild test -workspace Shop.xcworkspace -scheme Shop \
  -destination 'platform=iOS Simulator,id=SIMULATOR_UDID' \
  -only-testing:ShopUITests/CheckoutTests/testRetry
```

For a checkout retry, make the first request fail deterministically. Wait for the retry control to become hittable using a predicate expectation, tap once, and assert one order and one confirmation. Avoid sleeps and live transactions. A snapshot can verify layout. It cannot prove that a tap worked.

Local review needs no account. If the user wants remote verification, macbox sends project files to a Mac and consumes Mac minutes. Review `macbox build --dry-run` for sensitive files before upload. Follow the [setup guide](https://api.macbox.ai/guide/) if needed. Run `macbox test --scheme Shop --only-testing ShopUITests/CheckoutTests/testRetry` with the actual values. For an interactive iOS check, use `macbox run`, inspect `macbox ui describe`, interact using returned identifiers and stop your session with `macbox stop` when done.

Report what changed, the device and OS actually exercised, the assertion that passed or failed and the highest-risk untested path. Flag physical-device requirements explicitly.
