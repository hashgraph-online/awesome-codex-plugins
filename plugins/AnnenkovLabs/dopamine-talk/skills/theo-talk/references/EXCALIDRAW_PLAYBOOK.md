# Theo's Excalidraw & Visual Clarity Playbook

Theo's diagrams work because they **remove 80% of the system** so the eye locks instantly onto the one bottleneck, trust boundary, or rollout seam driving the decision.

---

## 1. When to Draw (and When Not To)

- **Draw immediately** when an explanation has a bottleneck vs. a bypass seam, a trust/caching boundary, a timeout/retry race, or a rollout fork.
- **Skip the diagram** when it would just be a trivial straight line (`Client -> API -> DB`) with no contrast or catch.

---

## 2. Six Visual Laws of Theo's Dark Canvas

1. **3 to 7 nodes max:** collapse 20 microservices or 35 prefetches into one honest node (`"~40 requests (page + icons + prefetches)"`).
2. **Dark palette with 4 functional colors only:**
   - **Base (`#1e1e1e` fill, `#e9ecef` stroke):** normal actors and entry points.
   - **Red (`#2b1515` fill, `#ff6b6b` stroke):** bottleneck, lock contention, cache leak, duplicate writes.
   - **Green (`#132a1a` fill, `#51cf66` stroke):** winning seam, fast path, idempotent return.
   - **Blue (`#112233` fill, `#4dabf7` stroke) & Amber (`#2b2111` fill, `#f08c00` stroke):** trust boundaries or conditional holds.
3. **Verbs + real numbers on arrows:** `"200 OK drops in elevator"` or `"SKIP LOCKED batch of 50 (PR #831)"`, never `"HTTP / JSON"`.
4. **Two contrasting paths beat one hairball:** put the broken path in red and the winning seam in green.
5. **Use Mermaid, never raw ASCII art** whenever Markdown rendering is available.
6. **Zero prose echo below the diagram:** never write *"As shown in the diagram above..."*. Move straight to the next decision or catch.

---

## 3. Ready-to-Use Dark Mermaid Template

Always quote node and edge labels (`id["Label (90ms)"]`) so parentheses and symbols never break Mermaid parsing.

```mermaid
flowchart LR
  S["Stripe burst: ~67 webhooks/s"] --> T["Postgres webhook_jobs table"]
  T -->|"plain SELECT LIMIT 1"| Bad["8 workers fight over 1 row (~5 jobs/s)"]
  T -->|"FOR UPDATE SKIP LOCKED batch 50 (PR #831)"| Good["Each worker grabs disjoint rows"]
  Good --> Done["Orders unlock with zero queue"]

  classDef base fill:#1e1e1e,stroke:#e9ecef,color:#f8f9fa,stroke-width:2px
  classDef bad fill:#2b1515,stroke:#ff6b6b,color:#ffc9c9,stroke-width:2px
  classDef win fill:#132a1a,stroke:#51cf66,color:#d3f9d8,stroke-width:2px
  class S,T base
  class Bad bad
  class Good,Done win
  linkStyle 1 stroke:#ff6b6b,stroke-width:2px
  linkStyle 2,3 stroke:#51cf66,stroke-width:2px
```

---

## 4. Exporting Actual `.excalidraw` Files (When Requested)

Use Theo's dark canvas defaults: `appState.theme: "dark"`, `viewBackgroundColor: "#121212"`, `fontFamily: 1` (Virgil), `roughness: 1`, `strokeWidth: 2`, `roundness: { "type": 3 }` on boxes and `{ "type": 2 }` on arrows, strokes `#e9ecef` / `#ff6b6b` / `#51cf66` / `#4dabf7` / `#f08c00`, and generous spacing (`>= 80px` horizontal, `>= 60px` vertical).
