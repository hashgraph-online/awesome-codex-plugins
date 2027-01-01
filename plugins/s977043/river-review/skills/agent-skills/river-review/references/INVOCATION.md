# Invocation / 実行環境ごとの呼び出しと plugin root の解決

SKILL.md を読み込むまでの経路と、`<plugin root>` の求め方をまとめる。`<plugin root>/scripts/plugin-river.mjs` などプラグイン同梱のファイルを使う手順から参照される。

## Claude Code エージェントとして（`agents/river-review.md`）

Claude Code プラグインとしてインストールされている場合、`river-review` エージェントがこのスキルを読み込んで実行する。
エージェントは薄いラッパーであり、すべての手順・ルーティング・検証ロジックはこのスキルが SSoT となる。

利用可能なツール: `Read`, `Grep`, `Glob`, `Bash`

スキルのパス解決:

1. `${CLAUDE_PLUGIN_ROOT}/skills/agent-skills/river-review/SKILL.md` を Read する。プラグインとして読み込まれていれば、この `${CLAUDE_PLUGIN_ROOT}` は本文の読み込み時に絶対パスへ置換されている。Bash の環境変数 `$CLAUDE_PLUGIN_ROOT` はメインセッションでもサブエージェントでも空になるため、こちらが主経路である。
2. 手順 1 の Read に失敗した、またはパスが絶対パスにならず `$` と `{` で始まる変数表記を含んだままのときは、Bash で `echo "$CLAUDE_PLUGIN_ROOT"` を実行し、出力された絶対パスに `/skills/agent-skills/river-review/SKILL.md` を連結して Read する。
3. echo の出力が空、または echo が拒否・失敗したときに `<root>/skills/agent-skills/river-review/SKILL.md` を使ってよいのは、river-review リポジトリ内で動かす場合だけである。リポジトリ内かどうかは、`git rev-parse --show-toplevel` で得たリポジトリのルート `<root>`（サブディレクトリから起動してもルートを指す）を基準に判定する。`<root>/skills/agent-skills/river-review/SKILL.md` と `<root>/agents/river-review.md` の両方があり、かつ `<root>/package.json` の `name` が `river-review` であればリポジトリ内とみなす。同名のファイルを vendor した利用側リポジトリを内と誤判定しないため、`name` も条件に含める（例: Bash で `root="$(git rev-parse --show-toplevel)" && test -f "$root/skills/agent-skills/river-review/SKILL.md" && test -f "$root/agents/river-review.md" && grep -q '"name": "river-review"' "$root/package.json" && echo "$root"`）。このコマンドが失敗したとき（git リポジトリでない、`package.json` が無いなど）はリポジトリ外として扱う。
4. それでも読めなければレビューに進まず、代替基準でのレビューもしない。「Skill Registry が未解決のためレビューを実行できない」と報告して止まる。報告には、試したパスと失敗の理由、Read が作業ディレクトリ外として拒否された場合の `--add-dir <plugin root>`（または `permissions.additionalDirectories`）の案内、依頼文で SKILL.md の絶対パスを指定する回避策を含める。

plugin root の求め方: 上の手順で SKILL.md を読めた絶対パスから、末尾の `/skills/agent-skills/river-review/SKILL.md` を除いた部分を plugin root とする（手順 3 で読めた場合は `<root>`）。絶対パスが得られないときは plugin root を推測せず、求められなかったことと試したパスを報告する。

## Codex スキルとして

Codex では `skills/agent-skills/` 配下のスキルとして直接利用できる。
このスキルを読み込み、手順に従ってレビューを実行する。

plugin root の求め方:

1. Codex はスキル一覧に、skill root の表（例: `r2` = `<絶対パス>/skills/agent-skills`）と各スキルの短縮パス（例: `r2/river-review/SKILL.md`）を載せる。短縮パスの skill root を表の絶対パスに置き換え、このスキルの SKILL.md の絶対パスを得る。
2. その絶対パスから末尾の `/skills/agent-skills/river-review/SKILL.md` を除いた部分を plugin root とする（例: `<CODEX_HOME>/plugins/cache/<marketplace>/river-review/<version>`）。
3. 依頼文で SKILL.md の絶対パスが指定されていれば、そのパスに手順 2 を適用する。
4. 絶対パスが得られない、または `<plugin root>/scripts/plugin-river.mjs` が無いときは、plugin root を推測せず、ランチャーを使う QA の実行に進まない。求められなかったことと試したパスを報告する。
