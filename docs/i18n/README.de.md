[English](../../README.md) · [Türkçe](../../README.tr.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Português](README.pt.md) · [Русский](README.ru.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [العربية](README.ar.md) · [हिन्दी](README.hi.md)

# AI Workspace Kit

Ein serverloses Kit, das deine Arbeitsweise mit KI per Einzelbefehl einrichtet: ein Second-Brain-Vault (Notizen, Wissen, Berichte, Belege), Skills, Hooks, lokale MCP-Server und Hilfsskripte. Es läuft mit Claude Code, Codex CLI und Gemini CLI, je nachdem, was installiert ist.

Für alle, die täglich KI-Assistenten im Terminal nutzen und ein dauerhaftes Gedächtnis sowie einheitliche Arbeitsregeln über Sitzungen und Clients hinweg wollen.

![](../architecture.svg)

## Installation

1. Repository klonen und installieren (der Vault wird im angegebenen Ordner angelegt):

```bash
git clone https://github.com/gok8lp/ai-workspace-kit
cd ai-workspace-kit
./install.sh --vault ~/Brain
```

2. Zum Ausprobieren ohne Änderungen kann der Installationsbefehl mit `--dry-run` gestartet werden.
3. Den KI-Client im Vault-Ordner öffnen.

## Was sich durch die Installation ändert

- Ein Second-Brain-Vault entsteht: Gedächtnisnotizen (`memory/`), `knowledge/` und `reports/`.
- Die eigenen Skills (skill-manager, ai-team, agent-orchestration, original-work, brain-maintenance, brain-audit, brain-doctor, brain-sync, team-board) werden installiert; Skills von Dritten werden aus ihrer Quelle heruntergeladen.
- Hooks (skill router, leader guard, hafiza) und lokale MCP-Server (context7, team-board, ein Nachrichtenbrett auf lokaler SQLite) werden eingetragen.
- Skripte in bin kommen hinzu: brain-search, skill-sync, ai-limits, brain-maintenance.
- Arbeitsregeln gelten: Backup → Änderung → Prüfung → Rollback, Bericht ist Pflicht. Git-Synchronisierung ist optional.

Alle Details: [englisches README](../../README.md)
