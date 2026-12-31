# Changelog

## [0.1.1] - 2026-12-23

### Fixed

- The request builder checks a report's maximum window when no end date is given, because Amazon treats a missing end date as now.

## [0.1.0] - 2026-12-20

### Added

- Report discovery, eligibility checks, request planning, job recovery and schedule previews for selling partners.
- A dated report type catalog and optional Python examples for offline request validation and secure delivery to encrypted storage.
- Guidance for Kuudo's hosted Selling Partner server: the `reports_*` tools, per-block scope, polling across blocks and client-side downloads, with signed-link rules a hosted session can follow.
- Settlement guidance that identifies the marketplace and account type from the file or from Finances transactions, because the report listing can't.
- Expected waiting times by report type, and when a running job counts as slow.
- Separate handling for `CANCELLED` jobs with no data, `FATAL` jobs that repeat a recent request and `FATAL` jobs whose data isn't ready yet.
- Handling for lookups that mix restricted and unrestricted types.
- Download errors that separate a bad destination, an unreachable host and an expired link.
- Report-specific rules from each of Amazon's report pages, including one-store-only reports, request caps, seller-fulfilled-only reports, vendor time zone and store availability.
