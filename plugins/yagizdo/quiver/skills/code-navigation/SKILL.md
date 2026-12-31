---
name: code-navigation
description: "LSP-first code navigation with grep fallback. Provides agents with a reusable strategy for semantic code exploration -- LSP goToDefinition/findReferences/documentSymbol when a language server responds, grep otherwise."
user-invocable: false
---

# Code Navigation

Reference skill for agents that search the broader codebase. Defines when to use LSP vs Grep/Glob and how to handle fallback.

## Navigation Hierarchy

Two tiers, highest precision first. Use the highest available tier for each operation.

| Tier | Tools | Available When | Best For |
|------|-------|---------------|----------|
| LSP | `goToDefinition`, `findReferences`, `documentSymbol` | Language server installed | Definition jump, reference finding, file structure |
| Grep/Glob/Read | Pattern matching + file reads | Always | File discovery, text patterns, config files, non-code content |

## Code Index Servers

A code-index MCP server the project installed (a code graph, a semantic search) is not a tier of this skill. Such a server describes itself to the model, and agents call it without being told to: measured 2026-12-30 across local transcripts, review agents that carry no navigation block called the installed index in over 100 runs, while the tool names this file used to list were called in none, because the server had renamed them. So no skill or agent names such a server's tools, and no flag reports whether one is installed. The navigation block below carries one sentence that keeps its fallback lines from reading as "grep only".

## LSP Operation Catalog

Three semantic operations where LSP outperforms grep. For everything else, use Grep/Glob/Read directly.

| Operation | Use When | Grep Fallback |
|-----------|----------|---------------|
| `goToDefinition` | Find where a function, class, or type is defined | Grep for `function {name}`, `class {name}`, `def {name}`, `const {name}` |
| `findReferences` | Find all callers or consumers of a symbol | Grep for the symbol name (noisier -- includes comments, strings, partial matches) |
| `documentSymbol` | Get a structural overview of a file's exports and symbols | Read the file and parse manually |

**Not covered by this skill** (Grep/Glob is already sufficient):
- File discovery -- use Glob
- Text pattern matching -- use Grep
- Content reading -- use Read

## Agent Instructions Block

Agents that search the broader codebase should include this block in their prompt. The dispatching skill passes `lsp_available: true|false` as part of the agent's context.

```
## Code Navigation Strategy

You have been provided an `lsp_available` flag in your context.

A code-index tool in your tool list (one the project installed through an MCP server) comes first for symbol lookups, callers, and change impact. Use it the way its own description says.

**When `lsp_available: true`:**
- For finding where a function/class/type is defined: use LSP goToDefinition first.
- For finding all callers or consumers of a symbol: use LSP findReferences first.
- For getting a structural overview of a file: use LSP documentSymbol first.
- If LSP returns empty or unhelpful results for any operation, inform the user:
  "LSP returned no results for {operation} on `{symbol}` -- falling back to grep-based search."
  Then use the grep equivalent from the catalog above.
- For file discovery and pattern matching: always use Grep/Glob regardless of LSP availability.

**When `lsp_available: false`:**
- Use Grep, Glob, and Read.
```

## Skill-Level Navigation Detection

Skills that dispatch code-exploration agents (`/plan`, `/quiver:review`) run this detection once before agent dispatch. The result is passed as the `lsp_available` flag to `quiver:code-navigator` and other agents that search the codebase.

### LSP Detection Flow

1. **Check project memory** for cached LSP preference.
   - If `lsp_confirmed` found: set `lsp_available=true`, skip to step 4.
   - A negative result is never cached (see step 3), so nothing else short-circuits here.

2. **Attempt an LSP probe.**
   - Try a lightweight LSP call (e.g., `documentSymbol` on any source file from the project root).
   - If LSP responds with results: set `lsp_available=true`, cache `lsp_confirmed` in project memory, skip to step 4.

3. **LSP not available -- continue with grep.**
   - Set `lsp_available=false`.
   - Detect the project language from manifest files (`package.json`, `Gemfile`, `requirements.txt`, `pubspec.yaml`, `go.mod`, `Cargo.toml`, `Package.swift`, etc.) and print one line naming the recommended server from the table below:

     `> LSP not available; using grep. Install {recommended_server} for {language} to enable go-to-definition and find-references.`

   - No `AskUserQuestion`. LSP is an enhancement, and a question here stops every skill that runs detection, including one another skill invoked with no user at the prompt. Do not cache the negative result: the probe is a single call, and a server installed later is picked up by the next run.

4. **Pass `lsp_available` flag** to all dispatched agents as part of their context.

### Language Server Recommendations

| Language | Recommended Server | Install Command |
|----------|-------------------|-----------------|
| TypeScript/JavaScript | typescript-language-server | `npm install -g typescript-language-server typescript` |
| Python | pyright | `npm install -g pyright` or `pip install pyright` |
| Go | gopls | `go install golang.org/x/tools/gopls@latest` |
| Rust | rust-analyzer | Install via rustup or IDE extension |
| Swift | sourcekit-lsp | Included with Xcode |
| Dart/Flutter | dart language-server | Included with Dart SDK |
| Ruby | solargraph | `gem install solargraph` |
| Java/Kotlin | jdtls | Install via IDE or manually |

### Memory Caching

LSP preference is stored in project memory:

- **File:** `lsp_preference.md` in the project's auto-memory directory
- **Content:** `lsp_confirmed`, which language server responded, date cached. Only a successful probe is written; an absent server is re-probed on every run.
- **Lifetime:** Persists across sessions. User can reset by saying "forget LSP preference" or by removing the file; installing a server needs no reset.

## For Agent Authors

If your agent searches the broader codebase (beyond files it already knows about), reference this skill:

1. Add the **Code Navigation Strategy** block from above to your agent's prompt.
2. Ensure the dispatching skill passes `lsp_available` to your agent.
3. Your agent does NOT need to handle LSP detection -- that is the skill's responsibility.
