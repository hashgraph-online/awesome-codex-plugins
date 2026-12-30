# Narrative Blueprints (`theo-talk` English Edition)

Each blueprint pairs a **3-second scannable Markdown skeleton** with **effortless, flowing senior-coworker prose**.

---

## Blueprint 1: PR Triage & Production Bottleneck

> **Bottom line:** ship the buffering and DOM-window patch (`PR #512`) today, and close both the Canvas rewrite (`PR #508`) and the overnight WebAssembly log engine (`PR #519`). The tab dies purely on synchronous DOM reflows, and 44 lines fix that exact seam. One condition before merging: cap the in-memory buffer array itself, otherwise the freeze comes right back the moment someone leaves the tab in the background.

### Why the tab dies specifically during live deploys

On a quiet stream, stray log lines slip past unnoticed, but during an active deploy the WebSocket fires `800 lines/s` and the component synchronously appends to the DOM on every message. Because a standard display only paints `60 frames/s`, Chrome burns over seven hundred heavy layout passes every second that no human eye can ever see.

That snowballs immediately because nothing prunes old rows. Within seconds the page holds thousands of DOM nodes, every new insert costs more than the last, the main thread locks up, and clicks and scrolls queue behind a `6 second` wall.

The small buffering patch (`PR #512`) removes the choke point directly: it collects incoming lines in a plain array, flushes roughly 13 lines once per animation frame, and keeps only the latest `500 lines` in the DOM, dropping frame lag from `6 seconds` down to `15 milliseconds`.

```mermaid
flowchart LR
  WS["Socket fires 800 lines/s"] -->|"sync insert per line into growing DOM"| Dead["Main thread locked, tab frozen 6s"]
  WS -->|"buffer in memory until frame (PR #512)"| Batch["1 light insert (~13 lines/frame)"]
  Batch -->|"keep only last 500 lines in DOM"| Fast["15ms response, native search & copy intact"]

  classDef base fill:#1e1e1e,stroke:#e9ecef,color:#f8f9fa,stroke-width:2px
  classDef bad fill:#2b1515,stroke:#ff6b6b,color:#ffc9c9,stroke-width:2px
  classDef win fill:#132a1a,stroke:#51cf66,color:#d3f9d8,stroke-width:2px
  class WS base
  class Dead bad
  class Batch,Fast win
  linkStyle 0 stroke:#ff6b6b,stroke-width:2px
  linkStyle 1,2 stroke:#51cf66,stroke-width:2px
```

### Three PRs: shipping relief vs. maintenance tax

| Option | What it actually changes | Main risk in prod | Call |
| :--- | :--- | :--- | :--- |
| **Frame batching + 500-line DOM window (`PR #512`)** | Collapses hundreds of reflows into 1 batch/frame (`+44 lines`, `6s -> 15ms`) | Unbounded buffer grows in background tabs unless capped | **Ship today** |
| **Canvas/WebGL renderer (`PR #508`)** | Draws lines as pixels outside the DOM (`+1,900 lines`, 11 files) | Breaks native text selection, `Ctrl+C`, and `Ctrl+F` | **Close** |
| **Custom WebAssembly log engine (`PR #519`)** | Builds custom storage and indexing (`+24,000 lines` overnight) | Unreviewable black box that never touches the render bottleneck | **Close** |

Rewriting the log viewer onto Canvas (`PR #508`) attacks the same bottleneck, but at a brutal cost to daily usability. Canvas turns live text into a flat bitmap where the browser no longer sees characters, forcing the team to rebuild and maintain selection, `Ctrl+C`, and `Ctrl+F` forever. The team already got burned by that in the neighboring tab last month, and when 44 lines in plain DOM already hit `15ms`, breaking basic text ergonomics makes zero sense.

The overnight WebAssembly engine (`PR #519`) misses the real bottleneck entirely. It optimizes in-memory indexing while the browser is actually choking on DOM layout. Merging twenty-four thousand generated lines that nobody can honestly review for a problem that is not hurting today means volunteering to maintain an alien engine for nothing.

### Rollout plan

1. **Cap the buffer array inside `PR #512` before merging:** when a developer switches tabs, Chrome pauses `requestAnimationFrame` while the WebSocket keeps pushing `800 lines/s`. Without trimming the buffer itself, ten minutes in the background piles up nearly half a million lines and freezes the tab the second they switch back.
2. **Verify background recovery on a live deploy and ship:** open an active stream, switch away for two minutes, switch back, and confirm instant scrolling plus working `Ctrl+C` and `Ctrl+F`.
3. **Close `PR #508` and `PR #519` with a clear note:** point `PR #508` to last month's copy/search regression, and if historical log search is genuinely needed, open a small scoped ticket for server-side filtering instead of a custom WASM engine.

> **The catch:** at `800 lines/s`, a 500-line screen window flies past in under a second, so a failing stack trace scrolls away before anyone can read it. Follow up with a tiny PR adding auto-pause on scroll-up and keeping the last `20k-30k` lines in a plain JS array loaded into the DOM only when paused.
