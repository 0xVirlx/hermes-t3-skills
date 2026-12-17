#!/usr/bin/env python3
"""Telemetria de hilos T3: coste de contexto por turno de usuario desde statev2.sqlite (ro).

Uso: python3 thread-telemetry.py [n_top]
Da: mediana de tokens de entrada reenviados por turno de usuario (buckets) en hilos de pago,
y top hilos por tokens totales. Validado dic 2026: curva ~+15-20K tokens/turno; a ~30 turnos
el turno cuesta 3x lo de un hilo nuevo (base de la rotacion del gatekeeper).
OJO: los proveedores locales (custom:llm-local/*) NO reportan usage -> no salen aqui.
"""
import sqlite3, json, re, statistics as st, sys
from collections import defaultdict

DB = "file:~/.t3/userdata/statev2.sqlite?mode=ro"
db = sqlite3.connect(DB, uri=True)

# attempt -> ordinal de run (cada run = un turno de usuario); el ordinal va en el run_id
att2run = {}
for aid, rid in db.execute(
    "select attempt_id, run_id from orchestration_v2_projection_run_attempts"
):
    m = re.search(r"ordinal:(\d+)$", rid)
    att2run[aid] = int(m.group(1)) if m else None

run_usage = defaultdict(lambda: [0, 0])  # (thread, run_ordinal) -> [input, output]
for tid, att, pj in db.execute(
    "select thread_id, run_attempt_id, payload_json "
    "from orchestration_v2_projection_provider_turns "
    "where payload_json like '%turnTokenUsage%'"
):
    try:
        p = json.loads(pj)
    except Exception:
        continue
    u = p.get("turnTokenUsage") or {}
    if not u:
        continue
    ro = att2run.get(att)
    if ro is None:
        continue
    run_usage[(tid, ro)][0] += u.get("inputTokens", 0)
    run_usage[(tid, ro)][1] += u.get("outputTokens", 0)

titles = {
    t: (ti or "?", pi or "?")
    for t, ti, pi in db.execute(
        "select thread_id, title, provider_instance_id "
        "from orchestration_v2_projection_threads"
    )
}

buckets = defaultdict(list)
per_thread = defaultdict(list)
for (tid, ro), (inp, out) in run_usage.items():
    if inp == 0 and out == 0:
        continue
    pi = titles.get(tid, ("", ""))[1]
    if "local" in pi:  # locales no reportan; si reportaran, excluir de la curva de pago
        continue
    buckets[ro].append(inp)
    per_thread[tid].append((ro, inp))

print("== mediana de tokens de entrada reenviados por TURNO DE USUARIO (hilos de pago)")
for a, b in [(1, 5), (6, 10), (11, 15), (16, 20), (21, 30), (31, 40), (41, 60), (61, 100), (101, 10**9)]:
    v = [x for r, vals in buckets.items() if a <= r <= b for x in vals]
    if not v:
        continue
    lab = f"{a}-{b}" if b < 10**8 else f"{a}+"
    print(f"  turno {lab:>7}: n={len(v):4d} mediana={st.median(v):>10,.0f} p90={sorted(v)[int(len(v)*.9)]:>11,.0f}")

n_top = int(sys.argv[1]) if len(sys.argv) > 1 else 8
print(f"\n== top {n_top} hilos (tokens entrada totales, turnos usuario, provider | titulo)")
for s, n, (ti, pi) in sorted(
    ((sum(i for _, i in v), len(v), titles.get(t, ("?", "?"))) for t, v in per_thread.items()),
    reverse=True,
)[:n_top]:
    print(f"  {s/1e6:7.1f}M {n:4d}t  {pi[:16]:16s} {ti[:60]}")
