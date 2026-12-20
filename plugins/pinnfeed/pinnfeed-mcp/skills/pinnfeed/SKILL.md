---
name: pinnfeed
description: Read Pinnacle prematch and live odds with no-vig fair prices, recent price drops and closing odds through the PinnFeed MCP tools. Use for a sharp reference price, fair probability, steam/dropping-odds checks or closing-line value (CLV). Read-only; information, not betting advice.
version: 1.0.0
author: PinnFeed
license: MIT
compatibility: Requires the pinnfeed MCP server bundled with this plugin and the PINNFEED_API_KEY environment variable.
---

# PinnFeed

PinnFeed returns Pinnacle odds as JSON: decimal and American prices, the no-vig fair price and probability, margin and max stake on every outcome, plus the biggest recent price drops and closing odds per event. PinnFeed is independent and not affiliated with Pinnacle.

## When to Use

- The user wants Pinnacle's current price on a named event, league or sport, prematch or live.
- The user wants a no-vig fair price or implied probability for a moneyline/1X2, handicap (spread) or total.
- The user wants the biggest Pinnacle price drops in the last 1-60 minutes (steam, dropping odds).
- The user wants the closing odds of an event to work out closing-line value (CLV).
- Not for other sportsbooks, betting splits, player props, team totals, corners, cards or futures.

## Prerequisites

Install this plugin and set the `PINNFEED_API_KEY` environment variable to a key from https://pinnfeed.io (a free plan is available: REST, 30-second delay). Without the key the `pinnfeed` MCP server returns 401 and the tools below fail. Never ask for the key in chat.

## How to Run

1. Call `get_account` to read the plan, its sports, data delay and requests used today.
2. Call `search_events` with a sport and team or league text to get the numeric event id.
3. Call `get_prematch_odds` or `get_live_odds` for a sport, or `get_event` for every market of one event.
4. Call `get_drops` for price moves (`minutes` 1-60).
5. Call `get_closing_odds` with the event id for closing prices (Pre + Live WebSocket plan and above).

| Tool | Use |
| --- | --- |
| `get_account` | Plan, sports, limits and data delay. |
| `list_sports` | Sports and whether each is in the plan. |
| `search_events` | Find an event id. |
| `get_live_odds` | In-play odds for a sport. |
| `get_prematch_odds` | Prematch odds for a sport. |
| `get_event` | Every market of one event. |
| `get_drops` | Biggest recent price drops. |
| `get_closing_odds` | Closing odds for one event. |

### Price drops in soccer

```json
{"sport": "soccer", "minutes": 15}
```

## Pitfalls

- `get_event` and `get_closing_odds` take the numeric event id from `search_events`, not a team name or a date.
- `list_sports` shows which sports the key's plan includes; an empty list can mean the event has kicked off, is outside the plan or has no open market. Do not say it does not exist.
- Each tool call counts as one REST request on the key's plan. On a rate-limit error, wait before retrying.
- Always report the `asOf` time. On the Free plan, say the prices are 30 seconds old.
- A 401 means the key is missing or wrong: tell the user to check `PINNFEED_API_KEY`.
- Odds are for adults (18+) and for information only. Never present a price or a drop as a sure win.
