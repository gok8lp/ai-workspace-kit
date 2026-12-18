[English](../../README.md) · [Türkçe](../../README.tr.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Português](README.pt.md) · [Русский](README.ru.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [العربية](README.ar.md) · [हिन्दी](README.hi.md)

# AI Workspace Kit

Un kit sin servidor que instala con un solo comando tu forma de trabajar con IA: un vault de segundo cerebro (notas, conocimiento, informes, recibos), skills, hooks, servidores MCP locales y scripts de apoyo. Funciona con Claude Code, Codex CLI y Gemini CLI, los que tengas instalados.

Para quien usa a diario asistentes de IA en la terminal y quiere memoria persistente y reglas de trabajo coherentes entre sesiones y clientes.

![](../architecture.svg)

## Instalación

1. Clona el repositorio e instala (el vault se crea en la carpeta indicada):

```bash
git clone https://github.com/gok8lp/ai-workspace-kit
cd ai-workspace-kit
./install.sh --vault ~/Brain
```

2. Para probar antes sin cambiar nada, añade `--dry-run` al comando de instalación.
3. Abre tu cliente de IA dentro de la carpeta del vault.

## Qué cambia al instalar

- Se crea un vault de segundo cerebro: notas de memoria (`memory/`), `knowledge/` y `reports/`.
- Se instalan las skills propias (skill-manager, ai-team, agent-orchestration, original-work, brain-maintenance, brain-audit, brain-doctor, brain-sync, team-board); las de terceros se descargan de su fuente.
- Se registran hooks (skill router, leader guard, hafiza) y servidores MCP locales (context7, team-board, un tablero de mensajes en SQLite local).
- Se añaden scripts en bin: brain-search, skill-sync, ai-limits, brain-maintenance.
- Se aplican reglas de trabajo: copia de seguridad → cambio → verificación → rollback, con informe obligatorio. La sincronización con git es opcional.

Detalles completos: [README en inglés](../../README.md)
