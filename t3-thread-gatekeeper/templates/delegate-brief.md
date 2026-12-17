# Brief de tarea · copiar los campos y las reglas en el mensaje

- Petición literal (omitir secretos) y objetivo único:
- Destino (projectId, workspaceRoot absoluto, raíz o worktree y base):
- Rol, proveedor/modelo e idioma:
- Propiedad (rutas exactas permitidas y exclusiones):
- Hechos comprobados y referencias:
- Hipótesis rebatibles:
- Límites de permisos, tiempo y dependencias:
- Aceptación medible y evidencia exigida:
- Retorno (orquestador receptor, mecanismo y correlación):

Comprueba destino y `cwd` antes de escribir (`pwd -P` y `git -C <checkout-absoluto> rev-parse --show-toplevel`). En worktree resuelve los paths autorizados contra su raíz absoluta y usa `git -C`. No toques archivos ajenos ni imprimas secretos. Sin subdelegar salvo mandato explícito; prohibido llamar a `t3_thread_send` o `t3 thread send`. Si hay commit autorizado, solo paths propios, identidad local del repo y sin atribución IA (en GitHub: `<tu-handle>`).
Último mensaje ≤15 líneas, también en fallo, con estos 4 campos obligatorios:
- RESULTADO: OK | PARCIAL | BLOQUEADO | FALLO — <1 frase>
- EVIDENCIA: <rutas absolutas, commit SHA, comandos y salidas clave>
- APRENDIZAJES: <0–2 bullets verificados o "ninguno">
- PENDIENTES / RIESGOS: <qué falta o bloquea>
