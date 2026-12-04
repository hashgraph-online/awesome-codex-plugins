# In-App Events

Timely events inside an app or game — competitions, challenges, live experiences, premieres, new seasons — shown as cards on the product page, in search, and in the Today, Games, and Apps tabs. An event is a separate way to get in front of users and editors between app updates, and an approved event can be attached to a featuring nomination (`nomination.md`).

Sources, checked December 2026:
- https://developer.apple.com/app-store/in-app-events/
- https://developer.apple.com/help/app-store-connect/offer-in-app-events/overview-of-in-app-events/
- https://developer.apple.com/help/app-store-connect/reference/in-app-events/in-app-event-media-and-audio-specifications/
- https://developer.apple.com/help/app-store-connect/manage-submissions-to-app-review/submit-an-in-app-event/

## What Qualifies

- **Good candidates:** challenges, competitions, live events, new content or media, major updates, new seasons — something that happens at a time and is worth opening the app for
- **Not events:** recurring activities such as daily tasks or rewards; price promotions that add no new content, features, or goods; general awareness campaigns for the app

A steady rhythm of real events is worth more than one large launch; each is another chance to be surfaced.

## Metadata

| Field | Limit / options |
|---|---|
| Reference name | 64 characters, internal only |
| Event name | 30 characters, title case — name the actual event ("June Leaderboard Climb"), not a tagline or call to action |
| Short description | 50 characters, shown on the event card |
| Long description | 120 characters, shown on the details page |
| Badge | Challenge, Competition, Live Event, Major Update, New Season, Premiere, Special Event — pick the one that describes what happens, not the most exciting |
| Purpose | Appropriate for all users, Attract new users, Keep active users informed, Bring back lapsed users — not shown to users; Apple uses it to decide who sees the event |
| Priority | High or Normal — the product page orders events by start time, with High ahead of Normal |
| In-app purchase | Flag when the event requires one; subscription apps only flag an extra per-event cost |
| Deep link | Prefer a universal link; no URL shorteners. Test it by pasting into Notes |

Localize the metadata for each language the app supports; the primary language is shown otherwise.

## Timing and Limits

- **Duration:** 15 minutes to 31 days
- **Promotion:** the event can appear up to 14 days before it starts
- **Regional start dates:** all within 48 hours of each other
- **Counts:** up to 10 published at once and 15 approved per app. Apple's 2021 material quoted 5 and 10 — trust the current Help pages
- **After it ends:** the details page stays reachable by link for a while, then the event is archived

## Media

| Asset | Ratio | Size |
|---|---|---|
| Event card image or video | 16:9 | 1920×1080 to 3840×2160 |
| Details page image or video | 9:16 | 1080×1920 to 2160×3840 |

- Images: .jpg, .jpeg, or .png. Videos: .mov, .m4v, or .mp4 at 30 or 60 fps; maximum file size 500MB
- Videos autoplay and repeat — make them loop seamlessly
- Apple publishes no safe-area numbers; preview the card in App Store Connect so text overlays do not cover key content
- **App Review rejects:** text or logos inside the media, borders or gradients, all caps, repeated punctuation, unverifiable claims ("the best", "#1"), the words "game event", and specific prices

## In the App

- The deep link lands on the event, not the home screen
- Before the start date, the link opens a page that builds anticipation rather than an error
- New users get the app's onboarding first, then the event
- Always give a way back to the rest of the app

## Submitting

- **Roles:** Account Holder, Admin, App Manager, or Marketing
- **Path:** App Store Connect → Apps → the app → In-App Events → the event → Add for Review
- **App build:** an app that has never been approved must submit its first event with the first version. After that, events can be reviewed without a new app version
- **2026 changes:** Apple announced in June 2026 that events can go in a separate submission while an app version is under review, and that creative assets can be shared between custom product pages and events. Apple said these would roll out over the year — confirm they are live before relying on them
- Submit early enough that the event is approved before its promotion window should start

## Measuring

App Analytics reports event impressions, details-page views, app opens, notification opt-ins, and downloads filtered by event, along with acquisition sources. Compare purposes and badges across events to learn what brings users back.

## Gaps

Apple's pages state no video duration limit, safe-area dimensions, or review time, and name only iOS and iPadOS 15 or later plus Apple Games. Do not promise event placement on macOS, visionOS, tvOS, or watchOS without checking Apple's current pages.
