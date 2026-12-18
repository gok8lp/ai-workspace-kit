[English](../../README.md) · [Türkçe](../../README.tr.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Português](README.pt.md) · [Русский](README.ru.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [العربية](README.ar.md) · [हिन्दी](README.hi.md)

# AI Workspace Kit

Бессерверный набор, который одной командой разворачивает ваш рабочий порядок с ИИ: хранилище «второй мозг» (заметки, знания, отчёты, квитанции), навыки (skills), хуки, локальные MCP-серверы и вспомогательные скрипты. Работает с Claude Code, Codex CLI и Gemini CLI — с теми, что установлены.

Для тех, кто каждый день работает с ИИ-ассистентами в терминале и хочет постоянную память и единые правила работы между сессиями и клиентами.

![](../architecture.svg)

## Установка

1. Склонируйте репозиторий и запустите установку (хранилище создаётся в указанной папке):

```bash
git clone https://github.com/gok8lp/ai-workspace-kit
cd ai-workspace-kit
./install.sh --vault ~/Brain
```

2. Чтобы сначала попробовать без изменений, добавьте к команде установки `--dry-run`.
3. Откройте ИИ-клиент в папке хранилища.

## Что изменится после установки

- Создаётся хранилище «второй мозг»: заметки памяти (`memory/`), `knowledge/` и `reports/`.
- Устанавливаются собственные skills (skill-manager, ai-team, agent-orchestration, original-work, brain-maintenance, brain-audit, brain-doctor, brain-sync, team-board); сторонние skills скачиваются из первоисточника.
- Регистрируются хуки (skill router, leader guard, hafiza) и локальные MCP-серверы (context7, team-board — доска сообщений на локальной SQLite).
- Добавляются скрипты в bin: brain-search, skill-sync, ai-limits, brain-maintenance.
- Вступают в силу правила работы: резервная копия → изменение → проверка → откат, отчёт обязателен. Синхронизация через git необязательна.

Подробности: [README на английском](../../README.md)
