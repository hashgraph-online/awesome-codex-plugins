# An item of a plan or a punch list

One top-level checkbox per item; all detail as indented plain `-` sub-bullets. Never a nested
checkbox: only the top line is a box, so the gate counts one open item per task. A draft holds the
same lines under its title, with no box and no indentation.

Every item carries its own **Verify** line, plus a **Commit** line in repository mode or an artifact
receipt in artifact mode. An **Evidence** line is optional: what shows the work to a reviewer at a
glance. A file it names is a backtick name in the item's evidence folder. check off leaves the tick
alone, report names a missing file, and block keeps the stop open. An item without an Evidence line
is complete as it is.

```text
- [ ] **1. <title>.**
  - <what to build, plainly>
  - Verify: <the commands that must pass before ticking>
  - Evidence: <what shows the work> `file.png` kind: <key>
  - Commit: `<type: message>`
```

In artifact mode record the receipt in the run's `receipts/` folder instead of a conventional git
subject.

Order is dependency order: top to bottom, nothing is built twice.
