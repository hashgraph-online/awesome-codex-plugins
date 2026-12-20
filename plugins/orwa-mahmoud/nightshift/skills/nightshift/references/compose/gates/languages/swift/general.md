# Swift Package Manager — Package.swift

## Detect

`Package.swift` at the package root, per top-level package directory.

Match: stack

## Item gate

From the package root, run `swift build`. If the manifest declares a test
target, also run `swift test`. Use the exit status of each selected command.

## Site inspection

—

## Notes

Use a Swift toolchain compatible with the manifest's tools version and the
package's target platform. A package without test targets uses the build gate
alone. Resolve any dependencies and toolchain requirements before accepting
the gates.
