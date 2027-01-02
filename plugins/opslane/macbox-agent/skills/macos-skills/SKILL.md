---
name: macos-skills
description: Build, debug and review native macOS desktop apps in SwiftUI and AppKit. Use for multiwindow behavior, menu bar utilities, document editing, keyboard commands, sandboxed file access and desktop testing.
---

# Native Mac app development

Identify the desktop task first. What happens when the user opens a second window, invokes a menu command, closes the last window or relaunches? For a review, trace the existing behavior and cite concrete defects. For implementation, wire the change through the UI, state and persistence, then test it.

## Pick the right owner

Inspect the macOS target, deployment version, entitlements, app entry point and existing tests. Distinguish native macOS from Catalyst. Follow the existing SwiftUI or AppKit architecture and check API availability against the target.

| Experience | Starting point | State to isolate |
|---|---|---|
| Multiple independent windows | WindowGroup or NSWindowController | Selection, navigation, filters and undo per window |
| One utility window | Window with a stable ID or a retained window controller | Reopen and focus the existing instance |
| Document editor | DocumentGroup or NSDocument | File identity, dirty state and undo per document |
| Menu bar utility | MenuBarExtra or NSStatusItem | Long-lived service outside the transient popover |
| Preferences | Settings scene or existing settings controller | Shared user preferences separate from document state |

Preserve the deployment target. Use the project's existing fallback when a scene API is unavailable. For an AppKit bridge, keep delegates alive, update an existing view when inputs change and detach observers during teardown.

## Implement desktop behavior

- **Commands.** Route actions through the responder chain or focused scene values. Disable commands without a valid target. Share actions across menus, toolbars and shortcuts. Preserve text editing shortcuts and expose destructive operations through Undo when possible.
- **Windows.** Distinguish close, hide and quit. Verify Dock reopen after the last window closes. Restore stable document or item identifiers and handle deleted items. Test resizing and keyboard focus after a sheet closes.
- **Menu bar apps.** Decide whether the Dock icon belongs in the product. Keep Settings and Quit reachable for an accessory app. Avoid creating another timer or event monitor each time the menu opens. Test reopening while background work is in flight.
- **Files.** For sandboxed apps, check the selected-file entitlement and request only the access the task needs. Use the system picker. For persistent access, store a security-scoped bookmark with the appropriate entitlement. Resolve stale bookmarks, refresh them when possible and offer reselection on failure. Balance each successful startAccessingSecurityScopedResource() with stopAccessingSecurityScopedResource() after asynchronous I/O finishes. Keep the sandbox enabled.
- **Responsiveness.** Keep AppKit mutations on the main actor. Move expensive decoding and indexing off it. Handle cancellation and window closure before publishing results. Prefer system controls, respect full keyboard access and provide accessibility labels for icon-only actions.

## Verify a real desktop scenario

For example, open documents A and B, focus B and press Command-S. Verify only B is saved. Close B, check that Save now targets A, then close A and ensure Save is disabled. Repeat with an unsaved document and cancel the close. Use disposable files.

On a Mac, use the existing test plan or adapt this command to a trusted checkout and a shared native scheme. Use `-workspace` for a workspace.

```sh
xcodebuild test -project Editor.xcodeproj -scheme Editor -destination 'platform=macOS'
```

For a Swift package, `swift test` exercises package tests on supported hosts. It cannot establish window behavior. Verify desktop interaction in a local Mac session or existing macOS UI tests. Check signing or notarization only against an appropriate distribution artifact.

Source review requires no login. For requested remote verification of a native Mac project, review `macbox build --dry-run` for sensitive files, then use `macbox build --scheme Editor` or `macbox test --scheme Editor` with the actual scheme. [Remote setup](https://api.macbox.ai/guide/) requires sign-in. Remote jobs upload project files and use Mac minutes. macbox supports unsigned Mac builds and tests. Its live viewer, simulator controls and screenshot command are iOS-only.

Report the tested macOS version, scheme and results when known. Separate source inspection, automated tests and hands-on checks. List any unverified desktop behavior.
