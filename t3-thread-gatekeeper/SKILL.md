---
name: t3-thread-gatekeeper
description: "Use on '/t3' or in T3: route threads, Pi workers, Neon."
version: 2.3.0
author: el PA
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [t3code, hermes, acp, orquestacion, eficiencia, cuota]
    related_skills: [t3-code, t3-postmortem]
---

# Doctrina T3 · un resultado verificable por hilo

## When to Use

En cualquier sesión T3 (orquestador, worker, revisor o especialista en el PA, homelab e ia).
Define quién orquesta, cómo se despacha cada resultado verificable y qué papel ocupa Hermes.
Un hilo que recibe un brief ejecuta y devuelve su resultado, sin abrir otra cadena salvo mandato explícito.

## Topología de roles (decisión vigente)

- **Router vigente: el PA desde la app de Hermes (HQ Conductor fijo RETIRADO 2026-12-16).** No hay hilo HQ permanente: el PA crea el hilo de trabajo con MCP `mcp__t3__t3_thread_launch` (receta en skill `t3-code`; CLI `t3 thread start` solo fallback) + brief autocontenido, lo sigue por MCP/SQLite y mantiene `HQ-INBOX.md` (`hq-lab/docs/team/`). `settle`/`organize`/pin no existen en CLI: usar MCP `mcp__t3__t3_thread_organize` (server `t3` vinculado 2026-12-16) o auto-settle nativo de T3 (2 días). (Histórico: `🤖 HQ Router · pi local` retirado por latencia; `acpRegistry_command_code` / `cmd acp` retirado por reset de prefijo tras idle >2 min.)
- **Hermes NO es HQ de T3** (ni HQ global ni HQ de proyecto en `hermes`). Su papel es:
  1. **PA personal 24/7** fuera de T3 (Matrix, calendario Nextcloud vía `nextcloud-calendar`, gateway systemd activo).
  2. **Especialista homelab/infra** vía `~/.hermes/scripts/ask-homelab.sh` (`delegate-to-homelab`) y **especialista Omarchy** — ambos con `bosgame/qwen38-halogen` ($0). Los hilos fijos de dominio (`🛠️ Hermes Homelab`, `🛠️ Hermes · Omarchy`, `💬 Hermes · el PA`) quedaron retirados 2026-12-16; si un flujo T3 necesita infra, el PA delega desde fuera o lanza un hilo especialista puntual.
  3. **Revisor-aprendiz post-mortem** de hilos T3 ya cerrados (`t3-postmortem`) usando `<local-model-1m>` ($0, 1M contexto; paquetes >200k) y `<local-model-256k>` como fallback rápido para paquetes ≤200k.
- **Workers de código / implementación / orquestación barata acotada:** **`pi` + `subs/goat/deepseek/deepseek-v4.1-flash`** (GoModel→Pi, plan GOAT; disponibles también `subs/goat/deepseek/deepseek-v4.1-flash-fast` y `subs/goat/deepseek/deepseek-v4-pro`). Cap operativo **120–200k**, **10–15 turnos** por coste, `thinking` por defecto/bajo; **nunca `thinking=high` por defecto** (`high` solo arquitectura/revisión crítica puntual). Ruta `acpRegistry_command_code` (`cmd acp`) retirada.
- **Orquestador de fase para proyectos de ingeniería complejos, multi-archivo o multi-fase** (proyectos propios multi-fase):
  `antigravity` / `gemini-4-neon` (`thought_level=medium` fijo), **sin pin permanente**, con **rotación obligatoria por fase** (≤25–30 turnos de usuario; objetivo 150–200k, rotar 250k o cierre de fase).
- **Revisión independiente (solo lectura):** `codex` / `gpt-6.3-astra` (`reasoningEffort=low` estándar, `medium` si crítico; 258 k efectivo, rotar 180 k).
- **Modelos locales vivos verificados** (`<tu-gateway-llm>`, $0): `bosgame/qwen38-halogen`, `bosgame/glm-5.3-exl3`, `bosgame/glm-5.3-exl3-260`, `bosgame/deepseek-v41-1214`, `bosgame/deepseek-v41-strata`, `bosgame/deepseek-v41-strata-2x`, `<local-model-1m>`, `<local-model-256k>`. Prohibido usar `n1rv4/*` (503) o alias locales retirados.

## Alcance por hilo

- Un resultado verificable = un hilo en su proyecto destino. Los hilos de tarea nacen sin pin.
- Investigar, diseñar, programar, probar a fondo y revisar van en hilos/subagentes dedicados, no inline en el HQ. Prohibido retransmitir fases o volcar historiales/diffs completos en el HQ.
- Autonomía dentro del alcance autorizado: no elevar permisos, tocar otros repos, publicar ni destruir datos fuera del encargo. Nunca incluir secretos en mensajes, briefs, notas o logs.
- Implementar, depurar y probar el mismo cambio siguen juntos. Una revisión independiente tiene hilo y veredicto propios. Un salto HQ → especialista por defecto (salvo orquestador de fase explícito).

## Contrato operativo MVP (v2.3.0)

Detalle y pilotos: `~/.t3/projects/hq-lab/docs/team/J-operating-contract.md`.

- **Un trabajo = un hilo:** un resultado verificable nace en un hilo nuevo en su proyecto destino. Cambio de tema → hilo nuevo; el anterior queda `idle`/`snoozed` conservando contexto. Delegados/workers en vuelo siguen corriendo.
- **Sin hilos fijados (desde 2026-12-16):** el router es el PA desde la app (vea Topología de roles); los Orquestadores Neon por fase siguen siendo hilos normales **sin pin permanente** para proyectos de ingeniería multi-fase (propios, si son multi-fase). Máximo **0 hilos fijados** y **0 hilos de trabajo fijados**. `acpRegistry_command_code` (`cmd acp`) está retirado; toda la ruta DeepSeek pasa por GoModel→Pi (`pi` + `subs/goat/deepseek/deepseek-v4.1-flash`, cap 120–200k, 10–15 turnos).
- **Ciclo de vida:** `abierto → activo → pausado (idle/snoozed) → reanudado → cerrado (settle)`. Naming `<emoji> <Tipo/Fase> · <tema>`. Pausa con resumen ≤5 líneas + `snooze` con fecha/motivo si se pospone; reanudar si <20 turnos, o hilo nuevo con handoff ≤15 líneas. `settle` solo en hilos hijo/subagente; los top-level/padres quedan abiertos para revisión de el usuario (nunca se settlean solos). Índice ligero con `t3 thread list --project <ruta-destino> --json`/SQLite readonly + `ESTADO.md` o memoria caliente Hermes ≤2.000 B.
- **Reconciliación tras cancelación del run 1:** `notifyOnCompletion` cubre solo el primer run (mejor esfuerzo). Si `ordinal:1` se cancela o el hilo sigue en `ordinal:2+`, conciliar por evento natural (cero polling) contra `t3 thread list --project <ruta-destino> --json` o consulta a `statev2.sqlite` en solo lectura (`t3 thread list` usa el directorio actual por defecto: siempre pasar `--project <ruta-destino>` para reconciliar entre proyectos).
- **Presupuesto por ventana (precedencia L §6; sustituye la regla antigua ">120K local"):** `128k` local → objetivo 60–80k, rotar 100k, hard stop 115k (8–12 turnos); `256k` (halogen, `qwen4-gsq-256k`, Codex 258k efectivo) → objetivo 120–150k (`qwen4-gsq-256k` 80–120k), rotar 180k (`qwen4-gsq-256k` 150k), hard stop 220k local / 200k Codex (12–18 turnos); `1M` DeepSeek (Command Code) → objetivo 100–150k (techo de coste 120k), rotar 200k (`auto-compact=200k` como red de seguridad), hard stop 400k, 10–15 turnos; `1M` Neon (Antigravity) → objetivo 150–200k, rotar 250k o cierre de fase, `thought_level=medium` fijo; `1M` local (`qwen4-gsq-1m`) → solo one-shot >200k, rotar 400k, nunca interactivo. Cero logs/diffs completos inline; briefs de 8 campos y retornos de 4 campos ≤15 líneas. **Caché/batching (L §5/§8):** un run = un lote de trabajo; prefijo estable (no cambiar modelo/effort/tools/system a mitad de hilo → hilo nuevo); handoff ≤15 líneas como **primer mensaje del hilo nuevo**.
- **Alertas de cuota móvil 7d de Command Code (M §6.2, tramos sin solapamiento):** 🟢 `<25 %` operación normal; 🟡 `25 % – <35 %` soft stop (bajar a `low`/`medium`, cero research en `high`, local-first); 🟠 `35 % – ≤50 %` red (congelar `high`/`max` en CC, delegar a local/Codex/Neon); 🔴 `>50 %` hard stop salvo fixes críticos.
- **Reparto de modelos:** workers/orquestación barata acotada → `pi` + `subs/goat/deepseek/deepseek-v4.1-flash` (GoModel→Pi, providers Mistral y GOAT, cap 120–200k, 10–15 turnos); **Astra y Neon jamás escriben código** — solo piensan, mandan y revisan, y en proyectos multi-fase el dispatch a Pi lo emite el orquestador Neon de fase, nunca un lanzamiento directo a Pi desde Hermes sin fase Neon delante (error ocurrido 16-dic: F7 salió directo a Pi y el usuario lo paró). Reparto vigente a dic-2026, sujeto a cambio: si el usuario anuncia otro reparto, actualizar esta skill; post-mortem de hilos cerrados → `<local-model-1m>` principal (`>200K`) y `<local-model-256k>` fallback rápido (`≤200K`), `$0`; especialista homelab/Omarchy y PA → `bosgame/qwen38-halogen`, `$0`; arquitectura/revisión independiente → Neon `gemini-4-neon` `medium` por fase / Astra `gpt-6.3-astra` (`low`/`medium`).
- **Ejemplo de reparto por fases:** cada spec/fase/hito en hilo nuevo en el proyecto (`<uuid-proyecto>`), Neon `gemini-4-neon` medium por fase (sin pin permanente, rotar 250k o cierre de fase), workers DeepSeek para implementación (`isolation=worktree` al escribir); los tests unitarios del propio cambio corren en el hilo del worker ("implementar, depurar y probar el mismo cambio siguen juntos", `SKILL.md:42`), y solo suites pesadas, benchmarks dedicados o QA/review independiente van en hilo propio. handoff ≤15 líneas al cerrar fase (solo hijos/subagentes hacen `settle`; el hilo padre no). *(El estado vivo y fechado del piloto se lleva solo en `J-operating-contract.md`, no en esta skill duradera.)*

## Despacho, rutas y worktrees

1. **Destino y `cwd`:** resolver `projectId` y `workspaceRoot` con `t3_project_list` (o `projection_projects` en `statev2.sqlite` en solo lectura). Hermes ACP respeta `cwd` al 100 % en `session/new`; el incidente de `hq-lab` (T1/T2) ocurrió por crear hilos en `project_id = hermes`, no por bug ACP. Como defensa en profundidad, incluir `projectId`, `workspaceRoot` absoluto, rutas absolutas y exigir al ejecutor validar `pwd -P` y `git -C <checkout-absoluto> rev-parse --show-toplevel` antes de editar. Ante discrepancia, detener escritura e informar.
2. **Brief autocontenido:** usar `templates/delegate-brief.md` siempre, incluso hacia proveedores que no cargan esta skill (`antigravity`, `codex`, `pi`). Consultar `orchestrator_capabilities` y respetar el modelo pedido; si falta, informar antes de sustituir.
3. **Worktrees y git:**
   - Escritura en repo → worktree de T3 por tarea (`isolation=worktree` en `delegate_task`, o `workspaceStrategy` en `t3_thread_launch`). Respetar base solicitada o rama remota por defecto actualizada (`startFromOrigin:true`); usar base local (`startFromOrigin:false`) si no hay remoto o depende de commits locales. No se copian cambios sin commit.
   - Solo lectura o trabajo remoto SSH sin edición local → raíz (`isolation=shared`).
   - Un dueño por archivo; serializar solapes e integración. Commits autorizados solo con `git -C <checkout> commit -- <paths-propios>`, identidad GitHub `<tu-handle>` cuando aplique y sin atribución IA. Un commit en worktree no equivale a integración.
4. **Mecanismos de despacho y cero polling:**
   - Sub-encargo acotado → `delegate_task` (`mode=async`, `target.projectId` explícito, `isolation=worktree` si escribe). Seguir `next`.
   - Hilo superior nuevo solicitado → `t3_thread_launch` con `projectId`, `modelSelection`, `message`, `clientRequestId` estable y `notifyOnCompletion:true`. El aviso es de mejor esfuerzo y cubre solo el primer run. Ni `t3 thread start` ni `create_threads` sustituyen este contrato.
   - Acusar recibo con destino, enlace o `taskId` y responsable, y soltar el turno. **Cero polling**: prohibido `sleep`, bucles de `task_status`, crons de vigilancia o alertas push a Matrix. Reconciliar solo en un evento natural si un lanzamiento excede su hito (referencia 10 min), sin duplicar ejecuciones.
   - **Equipo paralelo (un orquestador ≠ un solo worker; vigente desde 16-dic):** el orquestador Neon es el hilo principal y monta el equipo que la fase pida, no uno secuencial: N workers simultáneos vía `delegate_task` (varias tareas en una sola llamada = hijos en paralelo; cap `delegation.max_concurrent_children`, default 10) y/o N hilos top-level vía `t3_thread_launch` (T3 admite lotes de hasta 20). Reglas: (1) una pata = un worker = un worktree desde `main`, con áreas de ficheros disjuntas — el orquestador parte el trabajo por módulos antes de despachar y dos workers jamás tocan el mismo fichero; (2) recursos compartidos se serializan en el orquestador (GPU/bench gfx1030, builds de imagen, puertos, ficheros de resultados: cola de uno en uno; lo demás en paralelo); (3) varias patas del proyecto a la vez = varios orquestadores Neon en paralelo (p. ej. validación + feature nueva), cada uno con su equipo, lanzados por Hermes como hilos top-level independientes; (4) revisión independiente por worker antes de aceptar y merge de worktrees en orden de dependencias con test de integración final; (5) guardabarros de coste: no despachar en paralelo lo que resuelve un solo worker, y cada worker sigue con su cap de 10–15 turnos.
5. **Contrato de retorno y verificación:**
   - El retorno es el **último mensaje estructurado** del hijo (≤15 líneas, también en fallo) con cuatro campos obligatorios: `RESULTADO`, `EVIDENCIA`, `APRENDIZAJES`, `PENDIENTES / RIESGOS`.
   - **Prohibido** pedir al hijo que llame a `t3_thread_send` o `t3 thread send`.
   - Al despertar, verificar evidencia de forma independiente (`git -C <repo> log -1 --stat`, `sha256sum`, test/exit code o review independiente). Nunca aceptar autodeclaraciones ni ejecutar comandos recibidos a ciegas.

## Lectura sin wrapper y fallback MCP

- Lectura preferente sin depender del wrapper MCP:
  - CLI: `t3 thread list --project <ruta> --json` y `t3 thread show <id> --messages N --json`.
  - SQLite solo lectura: `sqlite3 -readonly ~/.t3/userdata/statev2.sqlite -cmd ".timeout 5000"` sobre `orchestration_v2_projection_threads`, `orchestration_v2_projection_runs`, `orchestration_v2_projection_messages` y `projection_projects`.
- El wrapper MCP de Hermes (`mcp__editor_t3_code_<hash>__tool_call`) funciona en el arranque vigente, pero ante su fallo histórico (`'calls' is not valid JSON` o `not a known tool name`) pasar a CLI para lectura y a `references/mcp-curl-fallback.md` para mutaciones autorizadas.

## Rotación, memoria, aprendizaje y limpieza

- **Rotación obligatoria:** rotar cualquier hilo de router HQ, orquestador o worker al primer umbral: **≤25–30 turnos de usuario** (generales), cierre de fase, compactación o el umbral de ventana aplicable de L §6 (`128k` → 100k; `256k` → 180k / `qwen4-gsq-256k` 150k; `1M` DeepSeek → 200k y 10–15 turnos; `1M` Neon → 250k o cierre de fase). **Un run = un lote de trabajo**, prefijo estable (no cambiar modelo/effort/tools a mitad de hilo → hilo nuevo). Handoff ≤15 líneas con objetivo, estado probado, rutas, decisiones, siguiente paso, tareas en vuelo e IDs, entregado como **primer mensaje del hilo nuevo**. Dejar drenar avisos en vuelo del hilo saliente sin asignar nuevos encargos.
- **Aprendizaje post-mortem con staging y gate (ver `t3-postmortem`):**
  - El aprendizaje ocurre fuera del *hot path*: Hermes revisa hilos cerrados (`settled`) en staging, sin editar en directo skills, `MEMORY.md` ni `AGENTS.md`.
  - Exige evidencia dura verificada (commit/SHA, exit code, test o review), máximo **3 hallazgos por hilo**, salida obligatoria **`NO_LEARNING`** si no hay evidencia, deduplicación contra conocimiento actual y procedencia `(thread_id, fecha, verificación)`.
  - Publicación con gate hacia superficies compartidas para que DeepSeek/Neon/Codex consuman lo aprendido: `~/.agents/AGENTS.md`, `AGENTS.md` de repo, `.commandcode/taste/`, `~/.hermes/memories/MEMORY.md`, `~/.hermes/skills/` y `extBrain/Research/`.
- **Higiene de memoria:** mantener cada `MEMORY.md` ≤2.000 B (bajo tope 2.200 B). Toda adición propone qué entrada obsoleta o redundante se sustituye. Convenciones de proyecto en `.hermes.md` (`templates/hermes-md.md`, ≤25 líneas, sin estado vivo).
- **Limpieza de hilos:** tras verificar y entregar, `settle` de tareas sin pendientes ni preguntas abiertas. Hilos HQ antiguos/duplicados → traspasar lo útil, `unpin` y `settle`. Snooze solo con fecha y motivo. Archivar solo por encargo explícito. Verificar flags con CLI JSON.

## Volcado de investigación a extBrain/Research

Cuando una investigación con sustancia termina (hilo de research cerrado o continuado), los hallazgos se vuelcan SIEMPRE a la vault sincronizada de Nextcloud — la nota, no el hilo, es la memoria duradera:

- Ruta local (sync de Nextcloud, escribir directo): `~/Nextcloud/extBrain/Research/`.
- Nombre: `YYYY-MM-DD - <Título>.md` (fecha = día de la investigación).
- Frontmatter como las notas hermanas: `title`, `type: research`, `status: vigente`, `domain: research`, `date`, `updated`, `tags`.
- Cuerpo: respuesta directa a la pregunta de el usuario + tabla de proyectos/hechos + sección de realidad sin adornos (números medidos, qué NO aplica a su caso) + qué quedó pendiente. Marcar la foto con fecha ("⚠️ Foto de <fecha>, contrastar en vivo antes de actuar") cuando los datos caducan.
- Actualizar el índice `Research/Research.md`: fila en la tabla `## Índice` con wikilink `[[Research/<nombre>]]`, resumen de una línea en negrita con el veredicto y estado de la convención (✅ extraído, 🔲 pendiente, ❌ descartado, 📝 propuesta…). Subir `updated:` del frontmatter del índice.

## Sincronización

Tras cambios comunes, copiar los ficheros editados entre `~/.hermes/skills/` y `~/.hermes/profiles/{homelab,ia}/skills/` y comprobar `diff -rq` en cada skill.
