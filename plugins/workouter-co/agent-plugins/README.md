# Workouter for Codex

Build structured workouts and training plans with Codex and request Apple
Watch delivery through [Workouter](https://workouter.co). Describe a session in
plain language, such as "6 x 800 m at 5K pace with 2 minutes easy between",
and Codex builds the warmup, intervals, recoveries and cooldown, with time or
distance goals and heart-rate, pace or power alerts where your watch supports
them. It handles runs, rides, swims, HIIT, EMOMs, circuits and strength work,
and can lay out a multi-week plan whose workouts are scheduled for their dates.

Workouts run in Apple's Workout app on the watch.
A Garmin watch needs the Workouter watch app from the Connect IQ Store, linked to your account.

This package is configuration only: one remote MCP server entry
(`https://workouter.co/api/mcp`) and its listing details. It ships no code, no
dependencies, no credentials and no background jobs.

## Requirements

- A Workouter account. You sign in with OAuth when Codex first connects.
  MCP tool calls require Pro access.
- The Workouter iPhone app, signed in, with an Apple Watch paired, for
  workouts to reach the watch automatically. Without a registered watch,
  use the handoff link when supplied. Check the Watch for the workout itself
  after requesting delivery. Saving a workout for later uses no transfer slot.

## Install

Install `workouter` from a Codex plugin directory that lists it, or add the
remote MCP server `https://workouter.co/api/mcp` to any MCP client. Setup for
each assistant is at <https://workouter.co/docs/mcp>.

## Permissions

Reading your profile and saved workouts, creating workouts and sending a
workout link by email are separate OAuth scopes, so you can grant only what
you want.

## Links

- Docs: <https://workouter.co/docs/mcp>
- Support: <https://workouter.co/contact>
- Privacy: <https://workouter.co/privacy>
- Terms: <https://workouter.co/terms>
