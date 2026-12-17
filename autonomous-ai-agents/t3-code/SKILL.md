---
name: t3-code
description: "Use for T3 Code: thread CLI, SQLite statev2 reads, ACP providers, worktrees, MCP fallback."
version: 2.0.0
author: el PA
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [t3code, hermes, acp, mcp, agents]
    related_skills: [t3-thread-gatekeeper, t3-postmortem, hermes-agent, claude-code, codex, opencode]
---

# T3 Code y Hermes en el PA

## When to Use

Para consultar proyectos, leer hilos cerrados, verificar resultados o interactuar con T3 Code desde el PA, homelab o ia. **Vía primaria: MCP server `t3` vinculado en Hermes (OAuth) — tools `mcp__t3__*` vía `tool_search`/`tool_describe`/`tool_call` (67 tools: threads, projects, organize/settle, PRs, issues, scheduled tasks). CLI y SQLite siguen válidos como fallback y para lecturas masivas.**

## Lanzar trabajo desde la app (el PA router) — verificado 2026-12-16

- **Regla de semántica:** cuando el usuario dice «seguimos con X en T3», **el PA dispatchea el hilo** (lanza el worker) y el usuario lo sigue desde la UI de T3; nunca asumir que él lo conducirá.
- **Receta de dispatch**: `mcp__t3__t3_thread_launch` con `{projectId: <UUID de t3_project_list>, title, message: <brief autocontenido con contexto + tareas + contrato RESULTADO/EVIDENCIA/APRENDIZAJES/PENDIENTES>, modelSelection: {instanceId:"pi", model:"subs/goat/deepseek/deepseek-v4.1-flash"}, runtimeMode:"full-access", workspaceStrategy:{type:"worktree", baseRef:"main"}, notifyOnCompletion:true, clientRequestId:<único>}`. `notifyOnCompletion` despierta al agente padre al acabar el primer run. **En proyectos complejos multi-fase el primer hilo de una fase NO es un worker Pi: es el orquestador Neon (`antigravity`/`gemini-4-neon`, thought_level medium, sin worktree porque no escribe código), y el brief de arriba va dentro de su mensaje o en fichero referenciado para que Neon lo reenvíe a sus workers Pi.**
- **Pitfall tool_call**: mensajes `message` largos con acentos/em-dashes dentro del JSON de `tool_call` provocan fallos de parseo (`Expecting ',' delimiter`) — redactar briefs en ASCII plano (sin tildes). Y OJO (verificado 16-dic): un `message` inline largo (~2 KB) revienta la serialización AUN en ASCII puro; la solución fiable es escribir el brief a un fichero (scratch o `hq-lab/docs/team/`) y lanzar el hilo con un mensaje corto que dé la ruta, o enviar el texto por CLI con `t3 thread send <id> - <<'EOF'`.
- **Pitfall workflows CLI**: `t3 workflow start` exige `--key` (obligatorio; misma key = mismo run).
- **Handoffs de fases**: viven en `hq-lab/docs/team/` y en el último mensaje del orquestador settled (leíble con `t3_thread_read` aunque esté settled) — de ahí sale el brief de la fase siguiente (p. ej. F7 salió del handoff de F6).
La política de roles, routing HQ, rotación y aprendizaje vive en `t3-thread-gatekeeper` y `t3-postmortem`.
**Hermes no es HQ de T3** (la orquestación en T3 corresponde a `pi` + `subs/goat/deepseek/deepseek-v4.1-flash` vía GoModel para ops/lab y a `antigravity` / `gemini-4-neon` medium para proyectos complejos; `cmd acp` retirado). Hermes sigue siendo proveedor ACP válido en T3 para especialista homelab (`hermesHomelab`), aprendiz post-mortem (`t3-postmortem`) y tareas locales acotadas; fuera de T3 es el PA personal 24/7 por Matrix y calendario Nextcloud.

## Resolver y leer hilos (CLI y SQLite sin wrapper)

Obtener `id` y `workspaceRoot` con `t3_project_list` o directamente desde SQLite en solo lectura. El directorio `~/.t3/projects/` no es un registro completo (omite proyectos en `~/src/`). Usar los IDs exactamente como los devuelve T3, sin quitar ni añadir prefijos.

### Vía 1 — CLI `t3` (lectura limpia de hilos y mensajes)

```bash
export PATH="$HOME/.t3/bin:$PATH"
project=~/.t3/projects/hq-lab
t3 thread list --project "$project" --json |
  jq '.[] | {threadId,projectId,status,pinned,settled,waitingForInput,pendingBackgroundTasks,link}'
t3 thread show "$thread_id" --messages 100 --json |
  jq '{thread: .thread | {threadId,projectId,status,settledAt,providerInstanceId,model,branch,worktreePath}, messages: (.messages | length)}'
```

Subcomandos de `t3 thread`: `list`, `start`, `send`, `show`, `configure` — no existe `read`. `show` toma el thread id como posicional y no necesita `--project`.

### Vía 2 — SQLite `statev2.sqlite` en solo lectura (índice, lineage, fallos y post-mortem)

```bash
sqlite3 -readonly ~/.t3/userdata/statev2.sqlite -cmd ".timeout 5000" \
  "SELECT project_id, title, workspace_root FROM projection_projects WHERE deleted_at IS NULL;"
```

La tabla de hilos NO tiene columna `status`: el estado se deriva de `payload_json` (`archivedAt`/`settledAt`/`snoozedAt`/`pinnedAt`) y del último run (`max(ordinal)` en `orchestration_v2_projection_runs`). La salida `-json` de sqlite3 trae caracteres de control crudos: parsea con `json.loads(..., strict=False)` o revienta. Para un estado global completo (todos los proyectos, vivos vs settled, digest para reorganizar), receta en `references/state-audit.md`.

Tablas activas en `statev2.sqlite`: `projection_projects`, `orchestration_v2_projection_threads`, `orchestration_v2_projection_runs`, `orchestration_v2_projection_run_attempts`, `orchestration_v2_projection_provider_turns`, `orchestration_v2_projection_messages` y `orchestration_v2_projection_subagents` (la tabla legacy `projection_threads` tiene 0 filas). Los subhilos hijos se agrupan por `json_extract(payload_json, '$.lineage.parentThreadId')`.

- No volcar conversaciones completas en contexto activo; `t3_thread_read` permite acotar `limit` y `maxCharsPerItem`.
- Leer el resultado de un delegado con `task_status` puede marcarlo entregado; correlacionar siempre ID y run.
- Comprobar el checkout efectivo por `worktreePath` o raíz registrada. En ACP, `session/new` respeta el `cwd` suministrado por T3 al 100 % (`acp_adapter/server.py` / `session.py`); el incidente histórico de `hq-lab` (T1/T2) ocurrió por lanzar hilos bajo `projectId = hermes`, no por bug ACP.

## Despacho con retorno (referencia de transporte)

- Comprobar herramientas y modelos de la sesión con `orchestrator_capabilities`. Para `delegate_task` usar `mode=async`, `task` autocontenida, `target` con `projectId`, `providerInstanceId` y `model`, `isolation=shared` para lectura o `worktree` para escribir. Conservar `taskId` y seguir `next`. No sondear ni pedir `t3_thread_send` desde el hijo.
- Hilo superior nuevo solicitado en el proyecto destino (`t3_thread_launch`):

```json
{
  "projectId": "<id-destino>",
  "clientRequestId": "<id-unico-estable>",
  "title": "Review · validar rutas",
  "message": "<brief de t3-thread-gatekeeper/templates/delegate-brief.md>",
  "modelSelection": {"instanceId":"codex","model":"gpt-6.3-astra","options":{"reasoningEffort":"low"}},
  "notifyOnCompletion": true
}
```

Para escritura añadir `"workspaceStrategy":{"type":"worktree","baseRef":"origin/main","startFromOrigin":true}` (o `startFromOrigin:false` si se parte de base local). Verificar destino y enlace tras lanzar; conservar `clientRequestId` ante reintentos. El aviso al lanzador es único, de mejor esfuerzo al fin del primer run. No usar `create_threads` ni `t3 thread start` como sustitutos sin retorno.

Arranque manual fuera del ciclo autónomo:
`t3 thread start "$project" "$brief" --title "$title" --provider "$provider" --model "$model" --worktree "$base"` (omitir `--worktree` en lectura; opciones con `--option id=value`; sin `--wait` en orquestadores).
No reinstalar alertas push de cambios de hilo por cron o Matrix (rechazadas expresamente por el usuario).

## Control MCP y fallback

- Usar herramientas MCP nativas expuestas. Las herramientas T3 opcionales no declaradas directamente (p. ej. `request_secret`) se invocan con el wrapper `mcp__editor_t3_code_<hash>__tool_call` pasando `{name, arguments}`; el `tool_call` directo de Hermes las rechaza como `not a known tool name`. `request_secret` con `delivery: "file"` devuelve una ruta de un solo uso válida solo en el comando; para sudo en la shell del agente sigue sirve de nada (el terminal bloquea `sudo -S`) — usa pkexec según la skill `omarchy`. El wrapper funciona en el arranque vigente, pero su fallo histórico (`'calls' is not valid JSON` / `not a known tool name`) está documentado: si reaparece, usar CLI/SQLite para lectura y `t3-thread-gatekeeper/references/mcp-curl-fallback.md` para mutaciones autorizadas. No asumir que `tool_search` garantiza disponibilidad ni que una shell nueva hereda el entorno ACP.
- `t3_thread_update` (`action=rename`, `threadId`, `title`) y `t3_thread_organize` (`action=pin|unpin|settle|unsettle|snooze|archive`). Leer estado antes y después. Un `completed` no acredita aceptación; no cerrar con preguntas o trabajos en vuelo.
- **MCP externo VINCULADO (2026-12-16):** `manage_connections` install con `mcp:true, name:t3, url:http://localhost:3773/mcp, auth:oauth` — OAuth 2.1 PKCE sin client secret; un navegador ya autenticado en el entorno aprueba sin código de pairing. El sign-in dura **30 días**: al expirar, re-autorizar por `manage_connections`; revocar en Settings → Sharing & access. Ojo: el bearer de `t3 auth session issue` NO vale para `/mcp` (401 `invalid_mcp_credential`) — no reintentarlo. Herramientas clave: `mcp__t3__t3_thread_launch/send/read/list/organize`, `t3_project_*`, `pull_request_*`, `schedule_task`, `orchestrator_capabilities`.

## Proveedores ACP custom, perfiles y recarga en caliente

- Los 3 proveedores ACP custom en `~/.t3/userdata/settings.json` están verificados:
  - `acpRegistry_hermes` (`hermes acp`) — perfil default (PA / tareas locales / post-mortem).
  - `hermesHomelab` (`hermes -p homelab acp`) — especialista infraestructura/homelab.
  - `pi` (`subs/goat/deepseek/deepseek-v4.1-flash` vía GoModel) — HQ operativo y workers de código (`acpRegistry_command_code` / `cmd acp` retirado).
- Comprobar adaptadores con `hermes acp --check`, `hermes -p homelab acp --check` y `hermes -p ia acp --check`.
- **Recarga en caliente:** T3 Code (`v0.1.17+`) recarga `providerInstances` de `settings.json` en caliente sin reiniciar T3 (verificado con `orchestrator_capabilities`).
- Las nuevas sesiones cargan contexto del proyecto (`.hermes.md`, `HERMES.md` o `AGENTS.md` según proveedor). Explicitar restricciones en el brief cuando se delegue a otros proveedores. Infra por `delegate-to-homelab`.

## Basura de sesiones T3 en el sidebar de Hermes

Cada hilo T3 que lanza Hermes deja basura por duplicado en el sidebar del desktop: (a) copias con primer mensaje `<t3_code_instructions>` — el título auto-generado varía (`T3 Code interaction mode instructions #N`, `T3 Code instructions review`, vacío...), así que el filtro `--title` NO basta: la firma fiable es `SELECT s.id FROM sessions s JOIN messages m ON m.session_id=s.id WHERE m.role='user' AND m.content LIKE '<t3_code_instructions>%'`, borrar por ID con `hermes sessions delete <id> --yes` (si protesta con unknown admissions, antes `hermes sessions discard <id>`); (b) cáscaras `source='acp'` con 0 mensajes y 0 tokens (handshakes huérfanos): `hermes sessions prune --source acp --max-messages 0 --max-tokens 0 --yes` por perfil, sin riesgo de telemetría (verificar antes SUM(tokens)=0). Repetir en TODOS los perfiles (default, homelab, ia). Snapshot previo: `sqlite3 state.db "VACUUM INTO 'backup.db'"` (vale con gateway vivo). Sesiones `cli` con 0 msgs también son basura.

**Cáscaras ACP periódicas (verificado 16-dic):** T3 Code sondea los proveedores ACP (`hermes acp` y `hermes -p homelab acp`) cada ~25 min: abre `session/new` y desconecta en 1-3 s sin mensaje (`end_reason='acp_disconnect'`, 0 msgs → sin título, porque el título se deriva del primer mensaje del usuario). Solución permanente instalada: timer systemd de usuario `hermes-prune-ghosts.timer` (~/.config/systemd/user/, cada 30 min, perfiles default+homelab+ia, solo cáscaras 0 msgs/0 tokens). Gestionar: `systemctl --user {list-timers,stop,disable} hermes-prune-ghosts.timer`. No hay auto-prune nativo de Hermes para esto.

## Telemetría

- `scripts/thread-telemetry.py` consulta en solo lectura el uso por turno en `statev2.sqlite` cuando está disponible (`antigravity`, `codex`).
- Los proveedores ACP/locales reportan `usageStatus: "unavailable"` en `statev2.sqlite`, pero `~/.hermes/state.db` (y `profiles/*/state.db`) sí registra `input_tokens`, `output_tokens` y `message_count` de Hermes, y `~/.commandcode/projects/*/*.jsonl` registra tokens y `costUsd` exacto de Command Code. Ausencia de datos en T3 no equivale a cero.

## Ubicación de proyectos (convención el usuario, 15-dic)

- Repo conducido desde T3 → vive en `~/.t3/projects/<name>` (crear con `t3_project_create` o `t3 project add`). Repo conducido por terminal/SSH/automatización → `~/src/`. `~/Projects/` quedó muerta (solo quedó `pi-optimal-compaction`, no es proyecto T3).
- Migrar un proyecto de sitio: `mv` del repo + MCP `t3_project_update` con el nuevo `workspaceRoot` (conserva hilos/scripts; verificado moviendo `geist`/`local-llm-gw`/`rook`). NUNCA `t3 project remove` + `add`: `remove` sin `--force` rechaza proyectos con hilos y `--force` BORRA los hilos.
- Ojo al mover repos con workers en vuelo: el `cwd` del worker desaparece y puede recrear el directorio viejo vacío (ghost) — revisar y `rmdir` tras migraciones.
