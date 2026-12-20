# Security Policy

## Reporting a vulnerability

Please report security issues privately through GitHub Security Advisories:
https://github.com/miguelangelxramirez/simreceipt/security/advisories/new

Do not open a public issue for a vulnerability. You can expect a first reply within 7 days.

## Scope

simreceipt is a local tool: it runs `xcrun simctl` on your Mac, reads simulator screenshots, and writes images, a GIF and markdown to `.simreceipt/` in your project. It makes no network requests and handles no credentials. Reports about command injection through arguments, unsafe file writes, or the plugin manifests are in scope.

## Supported versions

Only the latest release receives fixes.
