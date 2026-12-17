# Auditoría de estado global de T3 (digest «reorganizar ideas»)

Receta read-only para ver el estado completo de todos los proyectos e hilos sin pasar por la UI.

## 1. Volcar proyectos e hilos de una pasada

```bash
sqlite3 -readonly ~/.t3/userdata/statev2.sqlite -cmd ".timeout 5000" -json "
SELECT t.project_id, p.title AS proj, t.thread_id, t.title, t.updated_at, t.archived_at, t.payload_json
FROM orchestration_v2_projection_threads t
JOIN projection_projects p ON p.project_id = t.project_id
WHERE t.deleted_at IS NULL ORDER BY t.updated_at DESC;" > threads.json
```

**Pitfall**: la salida `-json` de sqlite3 contiene caracteres de control crudos — `json.loads` estándar falla; parsea con `json.loads(..., strict=False)`.

## 2. Estado del hilo: se deriva del payload, no hay columna status

Orden de derivación:
1. `archived_at` o `payload.archivedAt` → archived
2. `payload.settledAt` → settled (cerrado)
3. `payload.snoozedAt` → snoozed
4. resto → live

Otros campos útiles del payload: `pinnedAt`, `lineage.parentThreadId` (agrupar subhilos), `worktreePath`, `branch`, `modelSelection`.

## 3. Último run por hilo

```sql
SELECT thread_id, status, max(ordinal) FROM orchestration_v2_projection_runs GROUP BY thread_id;
```

Estados: completed / failed / interrupted / cancelled / queued / running. Un `failed` cuyos últimos mensajes dicen «prompt does not fit … tokens» es un hilo muerto por overflow de contexto: settlearlo o relanzarlo limpio, no enviarle más mensajes.

## 4. Backlog canónico: HQ-INBOX

`~/.t3/projects/hq-lab/docs/team/HQ-INBOX.md` es la lista viva de pendientes (la lleva el HQ Conductor). Leerla SIEMPRE antes de resumir «qué queda pendiente»: el listado de hilos a solo no da los siguientes pasos ni las decisiones. Contrastar las filas con la realidad — se quedan obsoletas (p. ej. «en marcha» sobre un hilo ya settled); verificar leyendo el último mensaje del hilo de cada fila antes de reportarla.

## 5. Qué NO es backlog

Los hilos fijados de dominio (HQ Conductor, Hermes Homelab, Hermes · Omarchy, Hermes · el PA) son fijos y persistentes: nunca cuentan como trabajo abierto ni se settlean.

## 6. Formato del digest al usuario

- Por proyecto: conteos live/settled/snoozed/archived.
- Hilos vivos ordenados por `updated_at`, marcando pinned.
- Cerrar con tres bloques: **cerrado recientemente** (con evidencia: commits, APPROVE), **pendientes reales** (de HQ-INBOX, filtrando filas obsoletas) y **hilos muertos a limpiar** (failed, o completed sin settle con trabajo ya verificado).
