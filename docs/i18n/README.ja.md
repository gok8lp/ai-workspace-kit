[English](../../README.md) · [Türkçe](../../README.tr.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Português](README.pt.md) · [Русский](README.ru.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [العربية](README.ar.md) · [हिन्दी](README.hi.md)

# AI Workspace Kit

サーバー不要のキットで、AI との作業環境を 1 コマンドで整えます。セカンドブレイン用の vault（ノート、知識、レポート、レシート）、skills、hooks、ローカル MCP サーバー、補助スクリプトが入ります。Claude Code、Codex CLI、Gemini CLI のうち、インストール済みのものに対応します。

ターミナルで毎日 AI アシスタントを使い、セッションやクライアントをまたいで記憶と一貫した作業ルールを保ちたい方向けです。

![](../architecture.svg)

## インストール

1. リポジトリをクローンしてインストールします（vault は指定したフォルダに作成されます）：

```bash
git clone https://github.com/gok8lp/ai-workspace-kit
cd ai-workspace-kit
./install.sh --vault ~/Brain
```

2. 変更を加えずに試すには、インストールコマンドに `--dry-run` を付けます。
3. vault フォルダで AI クライアントを開きます。

## インストールで変わること

- セカンドブレイン vault が作成されます：メモリーノート（`memory/`）、`knowledge/`、`reports/`。
- 独自の skills（skill-manager、ai-team、agent-orchestration、original-work、brain-maintenance、brain-audit、brain-doctor、brain-sync、team-board）が入り、サードパーティの skills は配布元からダウンロードされます。
- hooks（skill router、leader guard、hafiza）とローカル MCP サーバー（context7、team-board：ローカル SQLite のメッセージボード）が登録されます。
- bin にスクリプトが追加されます：brain-search、skill-sync、ai-limits、brain-maintenance。
- 作業ルールが適用されます：バックアップ → 変更 → 検証 → ロールバック、レポートは必須。git 同期は任意です。

詳細：[英語版 README](../../README.md)
