---
name: box
description: Build, test, screenshot and drive an iOS app on a real Mac with the box CLI or its MCP tools. Also use when the user wants a web page or local dev server checked in Safari on an iPhone simulator or Mac. Use for iOS/Xcode projects when this machine has no Xcode, or when the user mentions box.
---

# box

box sends the project folder (changed files only, `.gitignore` respected, `.env` never sent) to a Mac and runs Xcode there.

- `box web <url>` takes pictures of a public page in Safari on Mac and iPhone.
- `box web --interactive <url>` opens a Safari session that `box ui`, `box exec`, and `box pull --from sim-downloads` drive until `box stop`.
- `box tunnel` reaches your local dev server from the session Mac.

1. `box status` - if it exits 4 (not signed in), run `box login --no-browser`, give the user the link and code, then run
   `box login --no-browser --wait` again until it prints `signed in as`.
   In a team (GitHub organization) repository, run `box team activity` before starting to see what teammates and their agents did and what failed; `box team take <login>` picks up a teammate's last handoff, `box team handoff` leaves yours.
2. `box build --dry-run` shows what would be sent. `box build [--scheme S]` builds for the simulator.
3. `box test [--only-testing Target/Class/test]` runs tests. `box screenshot out.png` launches the app and saves a picture.
   `--dark` and `--locale ko_KR|ja|ar|…` (ar, he: right to left) show it in dark mode or another language (also on `box run`
   and `box ui`; the language changes only if the app lists it in CFBundleLocalizations or ships its .lproj, otherwise
   only the region does); `--record` also saves a video of the screen (screen.mp4).
   Compile errors are summarized as `file:line:col: message` with nearby lines, paths relative to the project.
4. `box run` builds and keeps the app open on a simulator for this folder (no `box build` before it: run builds). Two folders run at once, each on its own simulator; a third waits and says so, and the two keep running. `box status` lists each folder's session. Then `box ui describe` lists what is on screen, one short line per element (role, label, value, ref); `box ui find --text T` prints the one element that matches
   with its tap point; `box ui tap --id ID`, `box ui tap --label TEXT` or `box ui tap X Y`, `box ui type TEXT` (any language),
   `box ui swipe X1 Y1 X2 Y2`, `box ui button home|lock|side|siri`, `box ui screen out.png`, `box ui record start` then
   `box ui record stop` (screen.mp4). `box share` prints a live link a person opens without a box sign-in (`--view-only`).
5. `box exec -- <cmd>` runs a shell command on the Mac. `box build --device-build` makes an unsigned device build zip.
   `box debug --break File.swift:42 [--break increment] [--print count --print self.items[0].name] [--tap-label Add] [--stops 3]`
   launches the app under LLDB and prints the stack and the variables at each breakpoint stop (debug.txt); `--tap-id`/`--tap-label`
   taps an element after launch to reach code behind a button. It replaces the open `box run` session.
6. `box logs` follows the last job again; `box cancel` stops it (exit 130). Results are saved under `.box/out/<job>/`.
   `--json` prints one JSON event per line, the last one `{"t":"result",…,"billed_seconds":…}`.
   GitHub Actions without an API key: Linux jobs stay as they are, only the Mac (iOS) step runs on box. `box ci connect OWNER/NAME`
   lets that repository's workflow build on this account (GitHub's OIDC token proves the run), `box ci init` writes .github/workflows/box.yml
   (iOS test on pushes and pull requests, TestFlight from a tag), `box ci check-signing` says whether TestFlight runs have their key and
   certificate, `box ci repos` lists connections, `box ci disconnect OWNER/NAME` ends one.
7. A job that failed on box's side (the Mac, a time limit, a lost connection; it ends with `box: looks like our side`) or was charged wrong:
   `box report <job> --reason "<what went wrong>"` (alias `box bug`) opens a refund claim; `box claims` shows the result. Do not report
   your app's own compile errors or failing tests. Any other problem with box itself: `box feedback "<what happened>"`.
8. Ship it: `box share-build App.ipa|App.apk [--days 7] [--code 4821] [--group beta]` prints an install link testers open without an
   account (`box testers add beta a@x.com` makes the group it mails). `box ota init <name> --kind expo|capacitor` prints the
   update URL for the app; after `npx expo export` (or the web build), `box ota publish <name>
   --runtime <runtimeVersion> [--channel staging] [--private-key keys/private-key.pem]` sends only new files, and `box ota rollback`
   goes back. `box play upload app.aab --package <id> --key <service-account.json>` puts a build on the Play internal track.
   `box notify add <Slack or Discord webhook URL> [--on failed]` posts one line when a job ends. Only use a URL or key the user gave you.
9. After the app is sent to App Review, run `box review status --wait` as a background shell command or monitor (it can wait
   overnight; the MCP tool `review_status` answers at once, or within 50 s with `wait: true`). It ends when Apple's answer changes and prints it: `approved`, `in_review`, `waiting`,
   `not_submitted`, or `rejected no` (exit 1). On `waiting` or `in_review`, start it again. On `rejected`, Apple's API gives no
   reason text: get Apple's message from the person (App Store Connect, App Review, or Apple's mail), fix what it names, raise
   the build number and `box ship` again, then submit. On `approved`, stop.

Uploads with a GitHub organization's key may be for its owners only. If ship answers that an owner must approve the request, tell the user
and stop; an owner approves with `box team approve <id>` or the org_ship_decide tool (`box apple settings --ship-by` changes who may ship).

Exit codes: 0 ok, 1 build or tests failed (read the errors, fix, run again), 2 bad usage or a local problem,
3 box's side or the account. Do not retry exit 3 in a loop; tell the user what the message says.
4 not signed in yet: run `box login --no-browser`, give the user the link, then `box login --no-browser --wait` until it says signed in.

In cloud agents set the `BOX_API_KEY` secret instead of logging in. Never ask for a key in the chat or write it into the repo.
Full instructions: https://xenobox.dev/setup
