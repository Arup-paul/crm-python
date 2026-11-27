#!/usr/bin/env bash
# PostToolUse hook (spec: agent-guardrails). After Claude writes or edits a backend Python file, run
# `ruff format` on it inside the dev container. It never blocks the edit: it always exits 0. On failure it
# tells the agent through `additionalContext`, because nobody sees the stderr of a hook that exits 0.
set -u

root="${CLAUDE_PROJECT_DIR:-}"

# 1. Which file? The harness sends the tool call as JSON on stdin. This runs on the host, outside Docker, so it
#    uses the host's python3 (standard library only): the one exception to "never the host Python".
rel="$(ROOT="$root" python3 -c '
import json, os, sys
try:
    path = json.load(sys.stdin)["tool_input"]["file_path"]
except Exception:
    print("!input")
    sys.exit()
root = os.environ.get("ROOT", "")
backend = os.path.realpath(os.path.join(root, "backend")) + os.sep
real = os.path.realpath(path)  # resolves "..", so backend/../x.py is not inside backend/
if not root or not real.startswith(backend) or not real.endswith(".py"):
    sys.exit()  # not ours: leave it alone
rel = real[len(backend):]  # host path -> path inside the container, relative to /app
if "migrations" in rel.split(os.sep)[:-1]:
    sys.exit()  # generated files are never formatted
print(rel)
' 2>/dev/null)"

report() {  # report <file> <reason>: tell the agent the file was not formatted, then exit 0
    F="$1" R="$2" python3 -c '
import json, os
msg = "ruff-format hook: %s was not formatted (%s)." % (os.environ["F"], os.environ["R"])
print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": msg}}))
'
    echo "ruff-format hook: $1 was not formatted ($2)" >&2
    exit 0
}

[ -z "$rel" ] && exit 0
[ "$rel" = "!input" ] && report "(unknown file)" "could not read the hook input"

# 2. Format it: in the running web container if there is one, otherwise in a throwaway one.
#    "--" stops a file named "-x.py" from being read as an option; the quotes keep spaces in one argument.
dc=(docker compose --project-directory "$root")
if [ -n "$("${dc[@]}" ps --status running --quiet web 2>/dev/null)" ]; then
    out="$("${dc[@]}" exec -T web ruff format -- "$rel" 2>&1)"
else
    out="$("${dc[@]}" run --rm --no-deps --pull never -T web ruff format -- "$rel" 2>&1)"
fi
status=$?

[ "$status" -eq 0 ] || report "$rel" "$(printf '%s\n' "$out" | grep -v '^[[:space:]]*$' | tail -n 1 | cut -c1-200)"
exit 0
