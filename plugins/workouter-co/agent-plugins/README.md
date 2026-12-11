# Workouter for Codex

Build structured workouts and training plans with Codex and send them to your
Apple Watch through [Workouter](https://workouter.co). Describe a session in
plain language, such as "6 x 800 m at 5K pace with 2 minutes easy between",
and Codex builds the warmup, intervals, recoveries and cooldown, with time or
distance goals and heart-rate, pace or power alerts where your watch supports
them. It handles runs, rides, swims, HIIT, EMOMs, circuits and strength work,
and can lay out a multi-week plan whose workouts are scheduled for their dates.

Workouts run in Apple's Workout app on the watch.
Garmin delivery is coming soon.

This package is configuration only: one remote MCP server entry
(`https://workouter.co/api/mcp`) and its listing details. It ships no code, no
dependencies, no credentials and no background jobs.

## Requirements

- A Workouter account. You sign in with OAuth when Codex first connects.
- The Workouter iPhone app, signed in, with an Apple Watch paired, for
  workouts to reach the watch automatically. Without a registered watch,
  Workouter returns a link to open on your iPhone, which also needs the
  Workouter app.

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
