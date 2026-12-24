#!/usr/bin/env bash
# AutoInfo agent pack installer (portable across harnesses).
#
# Reads ./pack.json (entry doc + skills dir + MCP server spec) and wires the
# pack into the harness(es) you name:
#   opencode  -> `opencode mcp add --global` + skills symlinked into ~/.config/opencode/skills/
#   codebuddy -> `codebuddy mcp add -s user` + skills symlinked into ~/.codebuddy/skills/
#
# Usage:
#   ./agent-pack/install.sh                       # detect and install into every harness found
#   ./agent-pack/install.sh --harness opencode    # one harness
#   ./agent-pack/install.sh --dry-run             # print what would happen
#   ./agent-pack/install.sh --uninstall           # remove the links + MCP entry
#   PACK_PYTHON=/path/to/python ./agent-pack/install.sh   # override interpreter
set -euo pipefail

PACK_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$PACK_DIR/.." && pwd)"
DRY_RUN=0
UNINSTALL=0
HARNESS=""

while [ $# -gt 0 ]; do
  case "$1" in
    --harness) HARNESS="${2:-}"; shift 2 ;;
    --dry-run) DRY_RUN=1; shift ;;
    --uninstall) UNINSTALL=1; shift ;;
    -h|--help) sed -n '2,16p' "$0"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

run() {
  if [ "$DRY_RUN" = "1" ]; then echo "+ $*"; else "$@"; fi
}

read_pack() {  # read_pack <python-expr over `p` dict>  (prints lines)
  python3 - "$PACK_DIR/pack.json" "$1" <<'PY'
import json, sys
p = json.load(open(sys.argv[1], encoding="utf-8"))
expr = sys.argv[2]
v = eval(expr, {"p": p})
if isinstance(v, (list, tuple)):
    for x in v:
        print(x)
elif isinstance(v, dict):
    for k, val in v.items():
        print(f"{k}={val}")
else:
    print(v)
PY
}

PACK_NAME="$(read_pack "p['name']")"
SKILLS_DIR="$(read_pack "p['entry']['skills_dir']")"
MCP_NAME="$(read_pack "p['mcp']['name']")"
MCP_CMD="$(read_pack "' '.join(p['mcp']['command'])")"
MCP_ENV="$(read_pack "p['mcp'].get('env', {})")"
# ${REPO_ROOT} in pack.json is resolved against the repo this pack ships in.
MCP_CMD="${MCP_CMD//\$\{REPO_ROOT\}/$REPO_ROOT}"
MCP_ENV="${MCP_ENV//\$\{REPO_ROOT\}/$REPO_ROOT}"

if [ -n "${PACK_PYTHON:-${AUTOINFO_PYTHON:-}}" ]; then
  PY="${PACK_PYTHON:-$AUTOINFO_PYTHON}"
elif [ -x "$REPO_ROOT/.venv/bin/python" ]; then
  PY="$REPO_ROOT/.venv/bin/python"
else
  PY="python3"
fi
# If the pack's command starts with python3, use the resolved interpreter.
MCP_CMD="${MCP_CMD/#python3/$PY}"

# Two skill shapes are supported: <name>/SKILL.md directories (opencode style)
# and flat <name>.md files (AutoMedia style -> wrapped as <name>/SKILL.md links).
SKILL_LINKS=()   # pairs: "link-path|source-path"
if [ -d "$REPO_ROOT/$SKILLS_DIR" ]; then
  for d in "$REPO_ROOT/$SKILLS_DIR"/*/; do
    [ -f "$d/SKILL.md" ] && SKILL_LINKS+=("$(basename "$d")|$d")
  done
  for f in "$REPO_ROOT/$SKILLS_DIR"/*.md; do
    [ -f "$f" ] || continue
    base="$(basename "$f" .md)"
    case "$base" in README) continue ;; esac
    SKILL_LINKS+=("$base/SKILL.md|$f")
  done
fi

install_skills() {  # install_skills <target-skills-dir>
  local target="$1"
  local item name src
  run mkdir -p "$target"
  for item in "${SKILL_LINKS[@]:-}"; do
    [ -z "$item" ] && continue
    name="${item%%|*}"
    src="${item#*|}"
    if [ "$UNINSTALL" = "1" ]; then
      if [ -L "$target/$name" ] || [ -L "$target/$name/SKILL.md" ]; then run rm -f "$target/$name"; fi
    else
      case "$name" in
        */SKILL.md) run mkdir -p "$target/$(dirname "$name")" ;;
      esac
      run ln -sfn "$src" "$target/$name"
    fi
  done
}

ENV_ARGS_OPENCODE=()
ENV_WRAP_CODEBUDDY=()
while IFS= read -r kv; do
  [ -z "$kv" ] && continue
  ENV_ARGS_OPENCODE+=(--env "$kv")
  ENV_WRAP_CODEBUDDY+=(env "$kv")
done <<< "$MCP_ENV"

do_opencode() {
  if ! command -v opencode >/dev/null 2>&1; then echo "opencode not found — skipped"; return; fi
  install_skills "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/skills"
  if [ "$UNINSTALL" = "1" ]; then
    echo "(opencode mcp entry: remove manually with 'opencode mcp remove $MCP_NAME --global' if present)"
  elif opencode mcp list 2>/dev/null | grep -q "$MCP_NAME"; then
    echo "opencode: MCP '$MCP_NAME' already configured — left as is"
  else
    run opencode mcp add "$MCP_NAME" "${ENV_ARGS_OPENCODE[@]}" --global -- $MCP_CMD
  fi
}

do_codebuddy() {
  if ! command -v codebuddy >/dev/null 2>&1; then echo "codebuddy not found — skipped"; return; fi
  install_skills "$HOME/.codebuddy/skills"
  if [ "$UNINSTALL" = "1" ]; then
    run codebuddy mcp remove "$MCP_NAME" || true
  elif codebuddy mcp ls 2>/dev/null | grep -q "$MCP_NAME"; then
    echo "codebuddy: MCP '$MCP_NAME' already configured — left as is"
  else
    # codebuddy's -e is variadic and would swallow the positional name, so the
    # env vars go through `env K=V ...` as the server command instead.
    run codebuddy mcp add -s user "$MCP_NAME" -- "${ENV_WRAP_CODEBUDDY[@]}" $MCP_CMD
  fi
}

case "$HARNESS" in
  opencode) do_opencode ;;
  codebuddy) do_codebuddy ;;
  all|"")
    do_opencode
    do_codebuddy
    ;;
  *) echo "unknown harness: $HARNESS (expected opencode|codebuddy|all)" >&2; exit 2 ;;
esac

echo "pack=$PACK_NAME skills=${#SKILL_LINKS[@]} mcp=$MCP_NAME cmd='$MCP_CMD'"
