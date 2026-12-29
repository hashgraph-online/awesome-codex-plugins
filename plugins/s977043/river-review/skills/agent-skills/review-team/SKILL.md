---
id: review-team
name: review-team
description: |
  6つの専門レビュアーロールを並列実行し、consensusLevel（複数ロールの合意度）と
  Tech Lead レポート（top3指摘・blindSpots・consensusSummary）で結果を統合する
  マルチエージェントレビュー entry skill。
  Parallel multi-role review with consensus scoring (consensusLevel) and Tech
  Lead report. Use when a major release needs exhaustive multi-angle review,
  or when a single-perspective review is not enough and you want confidence
  that no reviewer angle was missed（重要リリース前の網羅レビュー・多視点の確証が
  欲しいとき）。
phase: [upstream, midstream, downstream]
severity: major
applyTo: ['**/*']
tags: [entry, routing, multi-agent, parallel, consensus, team, orchestration]
version: '0.1.1'
license: MIT
---

# Review Team（レビュー・チーム）

複数の専門レビュアーロールを**並列実行**し、複数ロールが同一箇所を指摘した「コンセンサス指摘」を自動的に浮かび上がらせるレビュー手法。

## When to Use / いつ使うか

- 重要リリース前の網羅的なレビューが必要なとき
- セキュリティ・バグ・テスト・依存関係を一度に確認したいとき
- 「どこから見ても問題ない」という確証が欲しいとき
- 単一視点のレビューでは不十分と感じるとき
- 実装前の設計書・仕様・計画を差分なしでレビューしたいとき（`/review-team <path>` でファイル全文を対象にする）

## Reviewer Roles / レビュアーロール

| ロール                | 担当領域                                                                      | 自動選択条件（auto モード）                                                                                                                                                        |
| --------------------- | ----------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `bug-hunter`          | ロジックエラー・境界値・null/undefined 参照・並行アクセス競合・エラー握り潰し | 常時                                                                                                                                                                               |
| `security-scanner`    | インジェクション・認証・機密漏洩                                              | リスクファイルまたはインフラ変更                                                                                                                                                   |
| `test-gap`            | テストカバレッジ・エッジケース                                                | テストファイルまたはアプリファイル3件以上                                                                                                                                          |
| `dependency-reviewer` | サプライチェーン・バージョンジャンプ                                          | package.json / lockfile 変更                                                                                                                                                       |
| `frontend-reviewer`   | アクセシビリティ・レンダリング・レスポンシブ・loading/error 状態の欠落        | .tsx/.jsx/.css/.scss/.sass/.less/.vue/.svelte/.blade.php/.html/.twig/.erb/.hbs/.mjml 変更（大文字小文字は区別しない。test は除く。docs/・pages/ では .tsx/.jsx/.vue/.svelte のみ） |
| `ci-cd-reviewer`      | ワークフロー・アクションのピン・権限                                          | `.github/workflows/` 変更                                                                                                                                                          |

### Stage / risk signal による選択（#1545 P1・任意）

`auto` モードは、上記のファイル種別ヒューリスティックに加えて、ホスト（PlanGate 等）が渡す **形式化された signal** でもロールを選択できる。signal は任意で、渡さない場合の挙動は従来と不変（後方互換）。signal は既存ロールのみへ写像し、新ロールは作らない。写像先を持たない Lens（devex 等）は Reviewer Lens Taxonomy（Issue #1545）の Gap として記録され、レビュアーは追加しない。

| signal 種別                                                   | 追加ロール                 |
| ------------------------------------------------------------- | -------------------------- |
| `stage: plan`                                                 | security-scanner, test-gap |
| `stage: design`                                               | frontend-reviewer          |
| `stage: exec` / `stage: release`                              | security-scanner           |
| `stage: verify`                                               | test-gap                   |
| `touchesAuth` / `changesPermissions` / `handlesSensitiveData` | security-scanner           |
| `databaseMigration` / `breakingChange`                        | security-scanner           |
| `changesUi` / `changesUserFlow`                               | frontend-reviewer          |
| `deploymentChange`                                            | ci-cd-reviewer             |

選択理由（`selectionReasons`）と required / skipped の状態は run 結果の `autoSelection` に記録される。`bug-hunter` は常に required、選択されなかったロールは `skipped` に入る。

> 実装 SSoT: `src/lib/reviewer-orchestrator.mjs` の `selectRolesAuto` / `computeAutoSelection`。本表と実装は二重管理のため、片方を変更したら同一 PR で両方を整合させる。

## Execution Flow / 実行フロー

```text
Step 1: ロール決定
  ├─ 明示指定あり → 指定ロールを使用
  └─ 指定なし → auto（差分内容から最適ロールを自動選択）

Step 2: 並列実行
  [bug-hunter] [security-scanner] [test-gap] ...（同時起動）
       ↓
  Union-Find クラスタリングで重複 finding を統合

Step 3: consensusLevel の付与（finding ごと）
  agreement.length ≥ 3 → "consensus" ★★★
  agreement.length = 2  → "multi"     ★★
  agreement.length ≤ 1  → "single"    ★

Step 4: Tech Lead レポートの生成（追加 LLM コストなし）
  top3Findings    : consensusLevel → severity → scope 順の上位3件
                    （consensusLevel が severity に優先する。severity は
                      consensusLevel が同値のときだけ効き、scope は上位2キーが
                      同値のときだけ in-diff を先に置く）
  highSeveritySingles: top3 に入らなかった critical / major の single
                    （該当があるときだけ出す。top3 の順は変えない。例:
                    minor の consensus 3 件の下に埋もれた critical の single）
  uncoveredAreas  : 変更に含まれるのに専門に見るロールが無い領域と対象ファイル
                    （該当があるときだけ出す。いまは DB マイグレーション
                    のみで、file-classifier の migration 分類で判定する）
  blindSpots      : 今回実行されなかったロール一覧
  consensusSummary: consensus / multi / single の件数集計
```

### Step 2 の統合規則 / Merge rules

次の 3 条件をすべて満たす 2 つの finding を「同じ指摘」とみなす。

1. `file` が同じ
2. 行（`lineStart`、無ければ `line`）の差が 2 以下
3. メッセージ（`message`、無ければ `title`）の先頭 80 文字を小文字にした文字列の編集距離が 10 以下

同じ指摘は連鎖でもまとめる（A と B、B と C が同じなら、A と C が直接は同じでなくても 1 つにする）。まとめた finding の値は次のとおり決める。

| 欄          | 値                                                             |
| ----------- | -------------------------------------------------------------- |
| 本文・位置  | 最初の finding のもの（検出器の finding があればそれ）         |
| `severity`  | 最も重いもの                                                   |
| `evidence`  | 全員の和集合（重複を除く）                                     |
| `agreement` | まとめた finding の `reviewerRole` の一覧                      |
| `scope`     | 1 つでも `in-diff` があれば `in-diff`、無ければ `pre-existing` |

どれともまとまらなかった finding は、`agreement` が自分の `reviewerRole` だけになる。

スキル駆動では、編集距離を機械的に測れないことがある。そのときは条件 3 を「同じ問題を指していると判断できる」に置き換える。判断に迷う組はまとめない。まとめすぎると、別の指摘が 1 件に減り、consensusLevel が実態より高く出るためである。

> 実装 SSoT: `src/lib/reviewer-orchestrator.mjs` の `findingsOverlap`（同じ指摘の判定）と `mergeFindings`（まとめた値の決め方）。本節と実装は二重管理のため、片方を変更したら同一 PR で両方を整合させる。

## Output Fields / 出力フィールド

### finding ごと

```json
{
  "title": "SQLインジェクションの可能性",
  "severity": "critical",
  "consensusLevel": "consensus",
  "agreement": ["bug-hunter", "security-scanner", "test-gap"],
  "reviewerRole": "bug-hunter",
  "scope": "in-diff"
}
```

### teamLeadReport（run 全体）

```json
{
  "teamLeadReport": {
    "top3Findings": [...],
    "highSeveritySingles": [...],
    "uncoveredAreas": [
      {
        "area": "database",
        "files": ["db/migrate/20261224_add_index.rb"],
        "reason": "DB マイグレーションを専門に見るロールがありません"
      }
    ],
    "blindSpots": [{ "role": "frontend-reviewer", "label": "Frontend Reviewer" }],
    "consensusSummary": { "consensus": 1, "multi": 3, "single": 8, "total": 12 }
  }
}
```

## Convergence Handoff / レビュー収束の判断

`consensusLevel` はレビュアー間の合意度です。指摘の真偽やループ終了を証明しません。

- 初回は変更範囲と必要な依存箇所を確認する。再レビューでは新しい差分を優先する。ただし認証や権限などの高リスク境界は省略しない。
- 前回と同じ指摘にはfinding identityと元の証拠を結び付ける。新しい証拠のない重複指摘を増やさない。未解決のcritical/majorは消さない。
- `reviewCoverage` が `partial` または `not_executed` の場合、指摘がゼロでも完了扱いしない。`llmNotExecuted: true` も同様に扱う。
- 3ラウンド続いて修正が必要なら、callerへ再計画を提案する。論点、再現手順、繰り返し指摘、レビュー対象を見直す。3ラウンドという値は停止条件ではない。
- `STOP_OSCILLATED` と `ESCALATE_HUMAN` は人間へ引き継ぐ。callerは `STOP_MAX_ITERATIONS` や費用上限を別途執行する。

River Reviewの役割は判定素材の提供までです。停止と再計画はcaller（PlanGate等）が担当します。判断規則は[ループ収束コントラクト](https://github.com/s977043/river-review/blob/main/pages/reference/loop-convergence-contract.md)を参照してください。

## How to Run / 実行方法

River Review は npm パッケージを公開しない（プロジェクト方針）。したがって `npx river-review` は使えない。実行環境ごとに次の手段を使う。

### プラグイン / エージェント環境（第一手段・CLI 不要）

Claude Code / Codex のプラグイン経由では、**エージェントがこのスキルの手順を直接実行する**。CLI は不要で、上記の Execution Flow（ロール決定 → 並列実行 → consensusLevel 付与 → Tech Lead レポート）をエージェント自身が再現する。

- スラッシュコマンド: `/review-team`、`/review-team bug-hunter,security-scanner`、または `/review-team docs/design.md`（ファイル全文が対象）
- CLI が無くても設計どおり動作する。CLI 実行を試みて失敗しても、スキル駆動のレビューで継続すること。

### コントリビューター（リポジトリ内）

リポジトリ内では `river` CLI をアクセラレータとして使える（任意）。

```bash
# 差分から自動選択（推奨）
npm run river -- run . --reviewers auto

# ロールを明示指定
npm run river -- run . --reviewers bug-hunter,security-scanner,test-gap

# JSON 出力（teamLeadReport を含む）
npm run river -- run . --reviewers auto --output json

# コスト事前確認
npm run river -- run . --reviewers auto --dry-run
```

CLI は必須でない。存在しない、または失敗した場合はスキル駆動のレビューで継続する。

### GitHub Actions

Actions では CLI が実行エンジンとして起動される。ワークフロー設定は Actions 用ドキュメントを参照する。

## Output Interpretation / 結果の読み方

1. **`consensus` 指摘を最優先で確認する** — 複数の独立したロールが同箇所を指摘したため信頼度が最も高い
2. **`multi` 指摘を次に確認する** — 2ロールが合意した指摘
3. **blindSpots を見て追加実行を検討する** — 未実行ロールが多い場合はそのロールを追加して再実行
   - **`uncoveredAreas` はロールを足しても埋まらない** — 専門のロールが無い領域なので、報告に「担当ロールが無い」と対象ファイルを書き、確認を人に渡す。データ損失・ロック・後方互換など事業への影響は機械では判定しないので、影響の有無を推測で書かない
4. **`single` 指摘はノイズ混入の可能性がある** — ロール固有の観点からの指摘なので文脈に応じて判断。ただし `highSeveritySingles` に出た critical / major の single は、合意が無くても確認する
5. **`scope` で対応範囲を切り分ける** — `in-diff` は本 PR が追加行で持ち込んだ問題、`pre-existing` は変更ファイル内だが追加行の外にある既存コードへの指摘。`pre-existing` は文脈参考として扱い、本 PR のスコープを超えた修正を招かないようにする。値が無い場合は fail-safe で `in-diff` 扱いになる。ファイル全文が対象のときは区別が無く、すべて `in-diff` になる

## Cost / コスト

- 実行ロール数 × 通常レビューコストが目安
- `auto` モードは差分に関係するロールのみを起動するため無駄がない
- Tech Lead レポートは追加 LLM コストなし（deterministic 計算）

## 他スキルとの関係

| スキル               | 関係                                                                               |
| -------------------- | ---------------------------------------------------------------------------------- |
| `adversarial-review` | 補完: adversarial は「どう壊れるか」に特化。review-team は「網羅的な多視点」に特化 |
| `river-review`       | 上位: river-review entry skill がロールを決定し review-team を起動する経路もある   |
