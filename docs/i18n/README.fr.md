[English](../../README.md) · [Türkçe](../../README.tr.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Português](README.pt.md) · [Русский](README.ru.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [العربية](README.ar.md) · [हिन्दी](README.hi.md)

# AI Workspace Kit

Un kit sans serveur qui installe en une commande votre façon de travailler avec l'IA : un vault de second cerveau (notes, connaissances, rapports, reçus), des skills, des hooks, des serveurs MCP locaux et des scripts utilitaires. Il fonctionne avec Claude Code, Codex CLI et Gemini CLI, selon ce qui est installé.

Pour celles et ceux qui utilisent chaque jour des assistants IA en terminal et veulent une mémoire persistante et des règles de travail cohérentes d'une session et d'un client à l'autre.

![](../architecture.svg)

## Installation

1. Clonez le dépôt et lancez l'installation (le vault est créé dans le dossier indiqué) :

```bash
git clone https://github.com/gok8lp/ai-workspace-kit
cd ai-workspace-kit
./install.sh --vault ~/Brain
```

2. Pour essayer sans rien modifier, ajoutez `--dry-run` à la commande d'installation.
3. Ouvrez votre client IA dans le dossier du vault.

## Ce qui change après l'installation

- Un vault de second cerveau est créé : notes de mémoire (`memory/`), `knowledge/` et `reports/`.
- Les skills propres au kit (skill-manager, ai-team, agent-orchestration, original-work, brain-maintenance, brain-audit, brain-doctor, brain-sync, team-board) sont installés ; les skills tiers sont téléchargés depuis leur source.
- Des hooks (skill router, leader guard, hafiza) et des serveurs MCP locaux (context7, team-board, un tableau de messages sur SQLite local) sont enregistrés.
- Des scripts sont ajoutés dans bin : brain-search, skill-sync, ai-limits, brain-maintenance.
- Des règles de travail s'appliquent : sauvegarde → modification → vérification → rollback, rapport obligatoire. La synchronisation git est facultative.

Détails complets : [README en anglais](../../README.md)
