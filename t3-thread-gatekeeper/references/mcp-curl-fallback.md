# MCP local sin wrapper y lectura directa

El wrapper MCP de Hermes (`mcp__editor_t3_code_<hash>__tool_call`) funciona en el arranque vigente, pero ante su fallo histórico («calls is not valid JSON» o «not a known tool name»):
- **Lectura:** usar CLI (`t3 thread list --project <ruta> --json`, `t3 thread show <id> --messages N --json`) o SQLite en solo lectura (`sqlite3 -readonly ~/.t3/userdata/statev2.sqlite -cmd ".timeout 5000"`).
- **Mutación autorizada:** usar MCP directo de la propia sesión. Comprobar primero si la mutación ya se aplicó. Nunca tomar prestada la sesión de otro hilo.

Solo desde la sesión ACP autorizada y con su PID confirmado por filiación y contexto.
No listar entornos, imprimir cabeceras ni registrar trazas. Ejemplo Bash para el
endpoint local de el PA. Requiere `ACP_PID` y una variable `REQUEST` con el JSON de
`tools/call` (sin secretos). No adivinar el PID por el estado `running`. Si no se conoce
o falta permiso, detenerse y reportar el bloqueo. No sortear restricciones de T3.

```bash
(
  set +x
  set -euo pipefail
  [[ ${ACP_PID:-} =~ ^[0-9]+$ ]]
  url='' auth=''
  while IFS= read -r -d '' pair; do
    case "$pair" in
      T3_ACP_MCP_ENDPOINT=*) url=${pair#*=} ;;
      T3_ACP_MCP_AUTHORIZATION=*) auth=${pair#*=} ;;
    esac
  done < "/proc/$ACP_PID/environ"
  [[ $url == http://127.0.0.1:3773/mcp && $auth == 'Bearer '* ]]
  rpc() {
    { printf 'Authorization: %s\n' "$auth"
      if [[ -n ${sid:-} ]]; then printf 'Mcp-Session-Id: %s\n' "$sid"; fi
    } | curl -q -fsS --noproxy '*' --max-time 15 -H @- \
        -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
        "$url" "${@:2}" --data-binary "$1"
  }
  sid=''
  sid=$(rpc '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"hermes-pa","version":"1"}}}' -D - -o /dev/null |
    awk 'tolower($1)=="mcp-session-id:" {gsub(/\r/,"",$2);print $2}')
  [[ -n $sid ]]
  rpc '{"jsonrpc":"2.0","method":"notifications/initialized"}' -o /dev/null
  rpc "${REQUEST:?}" | sed -E 's/^data: *//; /^(event:|:)/d' |
    jq -e 'select(.id==2) | {ok:(.error==null and .result!=null and .result.isError!=true),threadId:.result.structuredContent.threadId,taskId:.result.structuredContent.taskId}'
)
```

Formato de `REQUEST` (sustituir antes de usar, solo para una acción autorizada):
`{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"t3_thread_organize","arguments":{"action":"settle","threadId":"<id>"}}}`.
La salida está limitada a estado e identificadores. Exigir `ok=true` y verificar con
`~/.t3/bin/t3 thread list --project <ruta> --json`. Ante timeout o respuesta ilegible,
reconciliar antes de reintentar. En `launch` reutilizar `clientRequestId`.
