# ルーティングルール

River Review のルーティングロジックの詳細です。

## キーワードマッチング

以下のキーワードは目安として使い、依頼の明示的な範囲・変更内容・対象ファイルと合わせて専門スキルを選択します。語が偶然含まれるだけではルーティングしません。

### セキュリティ監査 (river-review-security-audit)

- 日本語: セキュリティ監査, リポジトリ全体の監査, サブシステム監査, 脆弱性監査
- 英語: security audit, repository-wide security audit, subsystem security audit, full security audit
- 条件: 現在の diff を越える repository / subsystem / bounded source surface が明示されている
- `security audit` という語だけで `full-audit` を推測しない

### 設計・アーキテクチャ (river-review-architecture)

- 日本語: 設計, アーキテクチャ, ADR, 構成, モジュール, 依存関係
- 英語: design, architecture, ADR, structure, module, dependency

### セキュリティ (river-review-security)

- 日本語: セキュリティ, 脆弱性, 認証, 認可, 暗号化
- 英語: security, vulnerability, auth, authorization, encryption

### パフォーマンス (river-review-performance)

- 日本語: パフォーマンス, 最適化, 高速化, メモリ, キャッシュ
- 英語: performance, optimization, speed, memory, cache

### テスト (river-review-testing)

- 日本語: テスト, カバレッジ, 単体テスト, 結合テスト
- 英語: test, coverage, unit test, integration test

### フロントエンド (river-review-frontend)

- 日本語: UI, フロントエンド, アクセシビリティ, a11y, デザインシステム, デザイントークン, コンポーネント, Tailwind
- 英語: UI, frontend, accessibility, a11y, design system, design token, component, Tailwind

### 敵対的レビュー (adversarial-review)

- 日本語: 敵対的, 壁打ち, プレモーテム, 失敗分析, 攻撃, ウォーゲーム, 論理検証, バイアス
- 英語: adversarial, challenge, pre-mortem, war-game, logic, bias, devil's advocate

### ドキュメント (river-review-docs)

- 日本語: ドキュメント, ドキュメンテーション, README, 翻訳, i18n, 用語, 整合性, 使い方
- 英語: docs, documentation, README, translation, i18n, terminology, consistency, usage

### 一般コード (river-review-code) - デフォルト

上記のいずれにも該当しない場合、一般コードレビューを実行します。

## 優先度解決ルール

### 0. 明示的な security audit（最優先）

repository / subsystem / bounded source surface を対象にした security audit が明示されている場合、`river-review-security-audit` を選択する。

通常の PR / diff security review は `river-review-security` のまま維持する。
対象範囲が曖昧な場合は full audit に昇格させない。

### 1. 明示指定

ユーザーが観点名を直接指定した場合、そのカテゴリを最優先で選択する。

判定基準: 入力に「〜観点で」「〜の視点で」「〜を重点的に」が含まれ、かつ特定カテゴリのキーワードと結合している場合。

### 2. 複数カテゴリ該当時の重み付け

複数カテゴリが実質的に該当する場合、ユーザーが指定した観点を優先する。明示指定がない場合は、以下の順で優先度を決定する:

| 優先度 | 条件                                   | 例                                           |
| ------ | -------------------------------------- | -------------------------------------------- |
| 1      | severityがcritical/majorのカテゴリ     | セキュリティ(major) > テスト(minor)          |
| 2      | マッチしたキーワード数が多いカテゴリ   | 「脆弱性と認証」(2) > 「設計」(1)            |
| 3      | 入力テキスト内で後方に出現するカテゴリ | 「設計の**セキュリティ**」→ セキュリティ優先 |

同点の場合: 両カテゴリのスキルを併用する。無関係な観点まで広げず、対象範囲が重なる finding は最終出力で統合する。

### 2.5 変更ファイルからの併用（security）

依頼文に security のキーワードが無くても、変更ファイルのパスが認証・認可・決済・秘密情報・個人情報の領域を指すときは、`river-review-security` を併用に足す。依頼文で選んだ skill は置き換えない。

判定は CLI の `review route` に任せ、パスの語を手で照合しない（語彙の正本は `src/lib/sensitive-code-paths.mjs` の `findSensitiveCodePaths`）。

1. plugin root（[INVOCATION.md](./INVOCATION.md) の手順で求める）の `scripts/plugin-river.mjs` で、レビュー対象と同じ base を指定して次を実行する

   ```bash
   node <plugin root>/scripts/plugin-river.mjs review route --base <base> --format json
   ```

2. 出力の `matchedTriggers` に `fileType:sensitiveCode` があれば、`river-review-security` を併用に足す
3. 実行できなかったとき（ランチャーが無い、diff が取れない、コマンドが失敗した）は併用を足さず、レビュー結果に「変更ファイルからの security 判定は未実行」と理由を添えて書く

この判定はパスだけを見る。docs のみの変更や、パス名に現れない認証まわりの変更は拾わない。

### 3. フォールバック

上記いずれにも該当しない場合 → `river-review-code`（一般コードレビュー）。

### 4. ルーティング通知

複数カテゴリを併用する場合や、明示的な指定から別カテゴリへ振り分ける場合は、理由をユーザーに短く伝える。通常のデフォルト経路ではレビュー結果に含めればよく、毎回の進捗通知は不要。

```text
→ [river-review-security] にルーティングしました（理由: 「脆弱性」キーワード検出）
→ [river-review-security] を併用しました（理由: review route の fileType:sensitiveCode。例: app/Http/Controllers/Auth/LoginController.php）
```

ユーザーが観点や範囲を変更した場合は、新しい依頼を優先してルーティングし直す。
