# hermes-t3-skills

Skills for [Hermes Agent](https://hermes-agent.nousresearch.com) to run a full engineering workflow on top of [T3 Code](https://t3.codes) — thread orchestration, cheap-worker dispatch, post-mortem learning, and durable workflows.

These are the battle-tested skills behind a personal setup where Hermes acts as the PA/router and T3 Code runs the coding threads: Hermes opens and steers T3 threads, dispatches cheap local-model workers for implementation, keeps expensive models for planning/review only, and runs silent post-mortems on closed threads to distill lessons back into skills.

## Skills

| Skill | What it does |
|---|---|
| `t3-code` | Core T3 Code integration: thread lifecycle via MCP + CLI, read-only SQLite state audits (`statev2.sqlite`), session-garbage cleanup, telemetry scripts. |
| `t3-thread-gatekeeper` | The routing/rulebook skill: who does what (PA vs orchestrator vs workers), model allocation per task, thread naming/lifecycle conventions, delegate-brief template, MCP curl fallback. |
| `t3-postmortem` | Silent post-mortem reviewer for closed threads: packages thread transcripts, runs them through a local model, and stages skill/memory improvement proposals with a hard evidence gate (never writes to live skills). |
| `t3-workflows` | Authoring and debugging durable T3 workflows (Effect-based definitions, concurrency pools, webhooks, schedules). |
| `commandcode-cli` | Pitfalls and conventions for the `cmd` (Command Code) CLI as a T3 ACP provider, incl. cost/usage probing. |
| `pi-models-cost` | Fix for `pi` crashing with `undefined (reading 'tiers')` on custom models: every model entry needs a `cost` block; gateway model-sync extension notes. |

## Install

```bash
git clone https://github.com/0xVirlx/hermes-t3-skills
cd hermes-t3-skills && ./install.sh
```

`install.sh` copies the skills into `~/.hermes/skills/` (or `$HERMES_HOME/skills/` if set). Restart your Hermes session afterwards so the new skills are indexed.

Manual install: copy each skill directory (keeping `autonomous-ai-agents/t3-code` nested) into `~/.hermes/skills/`.

## Before you use them

These skills were sanitized from a personal setup. Two things are environment-specific and you should adapt them:

1. **Placeholders** — `<tu-gateway-llm>`, `<local-model-256k>`, `<nodo-ollama>`, `<tu-handle>`, etc. stand for the original owner's hostnames, model aliases and identities. Replace them with your own, or delete the sentences that reference them if you don't have an equivalent.
2. **Model aliases** (`bosgame/*`, `subs/goat/*`, `antigravity/gemini-4-neon`, …) are examples of a local + subscription gateway naming scheme. The *pattern* (cheap local model for workers, strong hosted model for planning/review, $0 local model for post-mortems) is the transferable part.

The skills assume: Hermes Agent installed, T3 Code running locally (MCP endpoint + `~/.t3/userdata/statev2.sqlite`), and optionally `pi` and `cmd` CLIs wired as T3 providers.

## Layout

Mirrors `~/.hermes/skills/` so the copy is drop-in:

```
autonomous-ai-agents/t3-code/   # SKILL.md + references/ + scripts/
t3-thread-gatekeeper/           # SKILL.md + references/ + templates/
t3-postmortem/
t3-workflows/
commandcode-cli/
pi-models-cost/
```

## License

MIT
