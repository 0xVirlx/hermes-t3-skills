#!/usr/bin/env bash
# Copy these skills into the Hermes skills directory.
set -euo pipefail
DEST="${HERMES_HOME:-$HOME/.hermes}/skills"
SRC="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$DEST/autonomous-ai-agents"
for d in t3-postmortem t3-thread-gatekeeper t3-workflows commandcode-cli pi-models-cost; do
  rm -rf "$DEST/$d"
  cp -r "$SRC/$d" "$DEST/$d"
  echo "installed: $DEST/$d"
done
rm -rf "$DEST/autonomous-ai-agents/t3-code"
cp -r "$SRC/autonomous-ai-agents/t3-code" "$DEST/autonomous-ai-agents/t3-code"
echo "installed: $DEST/autonomous-ai-agents/t3-code"
echo "Done. Restart your Hermes session to index the new skills."
