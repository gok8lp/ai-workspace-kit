[English](../../README.md) · [Türkçe](../../README.tr.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Português](README.pt.md) · [Русский](README.ru.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [العربية](README.ar.md) · [हिन्दी](README.hi.md)

# AI Workspace Kit

一个无需服务器的工具包，用一条命令装好你的 AI 工作方式：第二大脑知识库（笔记、知识、报告、回执）、skills、hooks、本地 MCP 服务器和辅助脚本。支持 Claude Code、Codex CLI 和 Gemini CLI，装了哪个就用哪个。

适合每天在终端里使用 AI 助手，并希望跨会话、跨客户端保留记忆、遵循统一工作规则的人。

![](../architecture.svg)

## 安装

1. 克隆仓库并安装（知识库会创建在指定文件夹中）：

```bash
git clone https://github.com/gok8lp/ai-workspace-kit
cd ai-workspace-kit
./install.sh --vault ~/Brain
```

2. 如想先试运行而不做任何改动，可在安装命令后加上 `--dry-run`。
3. 在知识库文件夹中打开你的 AI 客户端。

## 安装后会发生什么

- 创建第二大脑知识库：记忆笔记（`memory/`）、`knowledge/` 和 `reports/`。
- 安装自带的 skills（skill-manager、ai-team、agent-orchestration、original-work、brain-maintenance、brain-audit、brain-doctor、brain-sync、team-board）；第三方 skills 从其来源下载。
- 注册 hooks（skill router、leader guard、hafiza）和本地 MCP 服务器（context7、team-board——基于本地 SQLite 的消息板）。
- 在 bin 中加入脚本：brain-search、skill-sync、ai-limits、brain-maintenance。
- 启用工作规则：备份 → 修改 → 验证 → 回滚，且必须出具报告。git 同步为可选项。

完整说明：[英文 README](../../README.md)
