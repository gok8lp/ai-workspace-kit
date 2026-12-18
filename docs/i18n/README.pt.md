[English](../../README.md) · [Türkçe](../../README.tr.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Português](README.pt.md) · [Русский](README.ru.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [العربية](README.ar.md) · [हिन्दी](README.hi.md)

# AI Workspace Kit

Um kit sem servidor que instala com um único comando o seu jeito de trabalhar com IA: um vault de segundo cérebro (notas, conhecimento, relatórios, recibos), skills, hooks, servidores MCP locais e scripts de apoio. Funciona com Claude Code, Codex CLI e Gemini CLI, conforme o que estiver instalado.

Para quem usa assistentes de IA no terminal todos os dias e quer memória persistente e regras de trabalho consistentes entre sessões e clientes.

![](../architecture.svg)

## Instalação

1. Clone o repositório e instale (o vault é criado na pasta indicada):

```bash
git clone https://github.com/gok8lp/ai-workspace-kit
cd ai-workspace-kit
./install.sh --vault ~/Brain
```

2. Para testar antes sem alterar nada, acrescente `--dry-run` ao comando de instalação.
3. Abra o seu cliente de IA dentro da pasta do vault.

## O que muda ao instalar

- É criado um vault de segundo cérebro: notas de memória (`memory/`), `knowledge/` e `reports/`.
- As skills próprias (skill-manager, ai-team, agent-orchestration, original-work, brain-maintenance, brain-audit, brain-doctor, brain-sync, team-board) são instaladas; as de terceiros são baixadas da fonte.
- São registrados hooks (skill router, leader guard, hafiza) e servidores MCP locais (context7, team-board, um quadro de mensagens em SQLite local).
- Scripts são adicionados em bin: brain-search, skill-sync, ai-limits, brain-maintenance.
- Passam a valer regras de trabalho: backup → alteração → verificação → rollback, com relatório obrigatório. A sincronização via git é opcional.

Detalhes completos: [README em inglês](../../README.md)
