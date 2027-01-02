# River Review

**レビューを、組織の判断資産へ。**  
Review Judgment as Code for AI-assisted development.

[![Documentation](https://img.shields.io/badge/docs-available-blue)](https://river-review.the3396.com/)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/13339/badge)](https://www.bestpractices.dev/projects/13339)
[![OpenSSF Scorecard](https://api.securityscorecards.dev/projects/github.com/s977043/river-review/badge)](https://securityscorecards.dev/viewer/?uri=github.com/s977043/river-review)

![River Review logo](assets/logo/river-review-logo.svg)

日本語が正本です。[English README](./README.en.md)

River Review は、レビュー基準を **versioned / repo-owned な Skill** として管理し、計画・差分・テスト・既存レビューの根拠を横断して実行する OSS です。Claude Code / Codex のローカルレビューと GitHub Actions に、同じチームの判断基準を持ち込めます。人間の承認や自動マージの代行はしません。

**[レビュー例を見る](https://river-review.the3396.com/guides/plan-conformance-demo/)**（インストール・API キー不要）。入力エラー時に HTTP 400 を返す計画に対し、実装は 500 を返しています。計画・差分・指摘例を見比べられます。

- **Skills define judgment**—チームがレビュー観点を所有し、fixture / golden output で評価する。
- **Gates execute judgment**—計画・差分・検証証跡を対象に、現在利用可能なレビューゲートで判断基準を適用する。
- **Riverbed remembers judgment**—決定とフィードバックを記録し、不要な指摘の再発を抑える。

[設計思想](https://river-review.the3396.com/explanation/concept/) / [機能と実行モデル](https://river-review.the3396.com/explanation/what-is-river-review/) / [既知の制限](https://river-review.the3396.com/reference/known-limitations/)

## 指摘の例

上のレビュー例で期待する指摘の 1 件を要約したものです。指摘は、重要度・位置・根拠・修正案を揃えて返します。

```text
[critical] src/api/users.js:8（confidence: high）
入力エラーに HTTP 500 を返している。計画の要件 3 は HTTP 400 を返すと定めている。
根拠: plan.md 要件 3 / diff.patch の res.status(500)
修正案: return res.status(400).json({ error: "invalid id" });
```

テストは通っていても、計画とのずれは残ります。こうした判断を Skill に書き、fixture で期待する指摘を固定できます。ほかの例は [代表スキルのショーケース](https://river-review.the3396.com/guides/representative-skills/) と [ユースケース集](https://river-review.the3396.com/use-cases/) にあります。

## はじめる

Claude Code または Codex にログインします。Git リポジトリで追跡中のファイルを編集し、`git diff` で差分を確認してください。スラッシュコマンドは Claude Code 内で、`codex plugin` はターミナルで実行します。

### Claude Code（最短）

```text
/plugin marketplace add s977043/river-review
/plugin install river-review@river-review-marketplace
/reload-plugins
/river-review:review-local
```

### Codex

```text
codex plugin marketplace add s977043/river-review
codex plugin marketplace list
codex plugin add river-review@river-review-marketplace
```

そのリポジトリで Codex の新しいセッションを開き、「`$river-review:river-review-code` で現在の差分をレビューして」と依頼します。

通常のプラグイン利用では、**River Review 専用の LLM API キーは不要**です。GitHub Actions や standalone `river run` のヘッドレス実行では、設定した LLM プロバイダーの API キーが必要です。

導入手順の詳細は [プラグインを導入する](https://river-review.the3396.com/guides/plugin/install/)、GitHub Actions 設定は [クイックスタート](https://river-review.the3396.com/guides/quickstart/) を参照してください。npm パッケージの公開は配布方針に含まれず、リポジトリ内の開発用 CLI は `npm run river -- ...` で実行します。

導入前に確認すること（Claude Code 版）:

- **hook が作業ツリーを書き換える**: Write / Edit / MultiEdit の後に、導入先プロジェクトの prettier が変更ファイルを `--write` で整形する。Stop hook は Review Artifact を `$TMPDIR/river-review-task-checkpoint/` に出力し、作業ツリーには書かない。
- **無効化**: `claude plugin disable river-review@river-review-marketplace` を実行する。
- **アンインストール**: `claude plugin uninstall river-review@river-review-marketplace` を実行する。
- **整形済みのファイル**: hook は整形前の内容を控えない。`git diff` で確認し、必要なら自分で戻す。
- **`/river-review:review-local` の対象**: 追跡中のファイルの未コミットの変更である。未追跡のファイルは `git add` するまで対象外になる。未コミットの変更が無いときだけ、`git fetch` を実行してから `origin/<デフォルトブランチ>...HEAD` の差分を対象にする。

hook の動作条件は [更新・無効化・アンインストール](https://river-review.the3396.com/guides/plugin/update-and-uninstall/)、レビュー対象の条件は [プラグインを導入する](https://river-review.the3396.com/guides/plugin/install/) を参照してください。

実際に動かした記録は [v1.151.0 の初回実走の記録](docs/evidence/first-run-v1.151.0/README.md) にあります。最小の fixture を作るスクリプト、実測の出力、版と実行条件、確かめていない範囲を載せています。各ケースを 1 回ずつ試した記録です（Gate 0 は同梱 CLI のオフライン実行、ほかは Claude Code）。マーケットプレイス経由の導入と Codex での実走は含みません。観測が期待どおりだったかの判定は AI の一次判定で、一部は未判定です。人による確認はまだです。v1.151.0 より後の版では再実走していません。

<!-- x-release-please-start-version -->

最新リリース: [v1.154.0](https://github.com/s977043/river-review/releases/latest)

<!-- x-release-please-end -->

## 得られるもの

得られるもの（プラグイン名で名前空間化されます）:

- コマンド: `/river-review:setup-team` / `/river-review:review-local` / `/river-review:review-team` / `/river-review:challenge`。`/river-review:skill` / `/river-review:check` / `/river-review:pr` / `/river-review:qa`（Beta）。
- スキル: `river-review`（オーケストレーター） / `river-review-code` / `river-review-security` / `river-review-security-audit`。`river-review-performance` / `river-review-architecture` / `river-review-testing` / `river-review-frontend`。`river-review-docs` / `adversarial-review` / `review-team` / `unknown-coverage-review`。

スキルは `/river-review:<skill-name>` で呼び出せます。Codex はスキルだけを配布します。それぞれの内容は [コマンド・エージェント・スキル](https://river-review.the3396.com/guides/plugin/commands-and-skills/) にまとめています。

スキルを追加する前に、[Starter Cookbook](https://river-review.the3396.com/guides/starter-cookbook/) で既存の観点を試してください。プロジェクト固有の基準は [Skill作成チュートリアル](https://river-review.the3396.com/tutorials/creating-your-first-skill/) に沿って作成できます。

## QA の証拠を監査する（Beta）

River Review は QA を実行しません。Host（利用者やエージェント）が実行した QA の結果を証拠 JSON として受け取り、不足・矛盾・古い revision を監査します（[ADR-017](docs/adr/017-qa-evidence-intake.md)）。Beta の機能であり、証拠の形式はマイナーバージョンで変わることがあります。監査結果と完了判定のファイル形式は Experimental で、予告なく変わることがあります。

Claude Code では `/river-review:qa` から試せます。変換スクリプトと CLI はプラグインに同梱しています。現時点では AC の母集団を渡す経路が無いため、どの AC も verified になりません。コマンド、出力の読み方、制限は [プラグインから QA の証拠を監査する](https://river-review.the3396.com/guides/plugin/qa-evidence/) を参照してください。

## ドキュメント

- **初回導入**：[Quickstart](https://river-review.the3396.com/guides/quickstart/)
- **導入を判断する**：[AI コードレビューツールの比較と選び方](https://river-review.the3396.com/comparison/ai-code-review-tools/) / [ユースケース集](https://river-review.the3396.com/use-cases/)
- **レビュー運用**：[2段構えレビューゲート](https://river-review.the3396.com/guides/two-stage-review-gate/)
- **GitHub Actions**：[GitHub Actionsガイド](https://river-review.the3396.com/guides/github-actions/)
- **Skill一覧とスキーマ**：[Skill Catalog](https://river-review.the3396.com/reference/skills-catalog/) / [Schema](https://river-review.the3396.com/reference/skill-schema/)
- **CLIの仕様**：[CLIリファレンス](https://river-review.the3396.com/reference/runner-cli-reference/)
- **トラブルシューティング**：[Troubleshooting](https://river-review.the3396.com/guides/troubleshooting/)
- **ロードマップ**：[ROADMAP.md](./ROADMAP.md) / [Issues](https://github.com/s977043/river-review/issues)

公式ドキュメントの正本は `pages/` です。`docs/` は開発・保守資料であり、公式サイトには掲載しません。ただし両ディレクトリとも公開GitHubリポジトリ上で閲覧可能です。[ドキュメント管理方針](docs/policy/DOCUMENTATION.md)

### 活用事例

[例外の握りつぶしを題材にレビュー基準をテストする（Qiita）](https://qiita.com/mine_take/items/9e228e518be155b01bd9)では、指摘してほしい差分と、指摘してほしくない差分を対にして、期待する判断を残す手順を紹介しています。[CodeRabbit 日本公式の紹介投稿](https://x.com/coderabbitaija/status/2133010482642477081)（Advent Calendar 2026、15日目）

## FAQ

**ESLint・型チェック・静的解析の代わりですか？** いいえ。River Review は計画と実装、テストと期待値など、複数アーティファクトを跨ぐレビュー判断を補完します。

**レビュー結果が自動承認になりますか？** いいえ。findings と verdict は判断材料であり、最終承認・GO / NO-GO は人間・呼び出し側の責務です。

その他は [FAQ](https://river-review.the3396.com/guides/faq/) と [セキュリティモデル](https://river-review.the3396.com/explanation/security-model/) を参照してください。

## コントリビューションとセキュリティ

バグ報告、改善提案、ドキュメントの貢献を歓迎します。

- [導入・使い方の質問](https://github.com/s977043/river-review/discussions/categories/q-a)
- [貢献ガイド](.github/CONTRIBUTING.md) / [行動規範](.github/CODE_OF_CONDUCT.md)
- [脆弱性の非公開報告](.github/SECURITY.md)（公開Issueへ脆弱性情報を投稿しない）
- [公開の実践進化方針](https://river-review.the3396.com/guides/governance/practice-evolution/)

## ライセンス

コードは [LICENSE-CODE](LICENSE-CODE)（MIT）、ドキュメントやメディアは [LICENSE-CONTENT](LICENSE-CONTENT)（CC BY 4.0）を参照してください。ルートの [LICENSE](LICENSE) 本文は MIT です。ただし設定ファイル等への適用範囲については、LICENSE-CODE / LICENSE-CONTENT の説明に Apache-2.0 への不一致があり、[Issue #2721](https://github.com/s977043/river-review/issues/2721) で確認中です。
