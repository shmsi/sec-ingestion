#!/bin/bash
# Exit 1, never 2: Claude Code treats exit code 2 as "block this prompt".
set -o pipefail
log="${CLAUDE_PROJECT_DIR:?}/PROMPT_LOG.md"
jq -r --arg time "${PROMPT_TIME:-$(date '+%Y-%m-%d %H:%M:%S %Z')}" '
  select(.prompt | test("^<(agent-message|task-notification)") | not)
  | "## \($time)\n\nSession: `\(.session_id)`\n\n"
  + (.prompt | split("\n") | map("> " + .) | join("\n")) + "\n"
' >> "$log" || exit 1
