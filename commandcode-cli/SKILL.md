---
name: commandcode-cli
description: "Use for Command Code (cmd): GOAT, T3 ACP, bench, pitfalls."
version: 1
author: el PA
license: MIT
metadata:
  hermes:
    tags: [commandcode, cmd, llm, t3]
---

# Command Code (cmd) — CLI, GOAT y proveedor ACP en T3

## When to Use
Al instalar/usar `cmd`, medir su consumo o cuota GOAT, benchar tok/s, o diagnosticar el proveedor Command Code en T3. Regla general aplicable a cualquier CLI de agente: leer --help/docs y verificar side-effects antes de ejecutar nada — comandos "de lectura" pueden iniciar sesiones pagas.

## Setup verificado (dic 2026)
- CLI: `npm i -g command-code@latest` con `npm config set prefix ~/.npm-global` (npm de /usr no tiene permisos); symlink `~/.local/bin/cmd`. Login: `cmd login` (navegador, solo el usuario).
- Plan GOAT $10/mes: hasta $100 de uso en modelos abiertos, límites 5h/$20, semana/$50, mes/$100. Premium (Claude/GPT) NO entra en cuota: se cobra aparte y caro.
- Default de usuario ya fijado: `model = deepseek/deepseek-v4.1-flash` (`cmd config list`). Verificar antes de lanzar sesiones: una sesión por defecto en Claude cuesta ~$0.14 por arranque.
- Convención de el usuario: cuando dice «command code deepseek flash latest» / «DeepSeek flash latest» se refiere SIEMPRE a `deepseek/deepseek-v4.1-flash` ("DeepSeek V4.1 Flash"), que es el último; no elegir otro deepseek ni preguntar. Pitfall 16-dic: briefs inline viejos de orquestadores no-Hermes seguían poniendo `deepseek/deepseek-v4-flash` (V4 viejo) y los workers salían con él — en TODO brief inline escribir el id exacto `deepseek/deepseek-v4.1-flash`, nunca «latest» ni V4 a secas.
- T3: proveedor ACP `acpRegistry_command_code` vía ~/src/t3-command-code-harness (`COMMANDCODE_BIN=~/.local/bin/cmd ./install.sh`); edita ~/.t3/userdata/settings.json con backup. 113 modelos; NO reporta tokens por ACP a T3 (turnos salen con usage 0).

## Pitfalls
- **`cmd usage` y comandos interactivos sin TTY**: arrancan una sesión completa (system prompt ~79K al modelo default) antes de fallar con "requires a TTY" → coste real (~$0.14). Nunca ejecutar comandos interactivos de CLIs de agente por terminal pipeada.
- Uso/cuota: leer via web con geist (commandcode.ai/usage y /billing, sesión del usuario) o captura del usuario; la API /api/usage da 403 con apiKey.
- Bench tok/s: `cmd -p "..." --output-format json` emite JSONL con `model_request_end.usage` (inputTokens/outputTokens/cacheReadTokens) → tok/s = output/wall. Medido 1214: ~134-136 tok/s (incluye thinking, que es abundante por defecto).
- Logs locales de sesiones con usage: ~/.commandcode/projects/*/*.jsonl.
- Costes orientativos GOAT deepseek-v4.1-flash: ~$0.13/M in, $0.002/M cacheRead, $0.65/M out. Un bench de 50K in + 8K out ≈ $0.012.
