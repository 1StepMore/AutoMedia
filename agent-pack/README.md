# AutoMedia-repo agent pack

One portable package that makes a harness able to *work in this repo*:
entry doc + skills (progressive disclosure) + the MCP server config.

```
agent-pack/
  pack.json    # manifest: name, entry (AGENTS.md, skills dir), MCP server spec
  install.sh   # wires the pack into opencode / codebuddy (and any other MCP-speaking harness)
  README.md
```

## What is in a pack

| Part | Source inside the repo | Notes |
|:--|:--|:--|
| Entry doc | `AGENTS.md` (repo root) | first thing an agent reads |
| Skills | `.opencode/skills/` — 4 skills（flat md：project-validation / doc-sync / validation-runner / deep-modules） | index = name + description; bodies load on demand |
| MCP server | `python3 -m automedia.mcp.server` (stdio, 64 tools registered; default `workflow` surface advertises three meta tools, `AUTOMEDIA_MCP_SURFACE=full` = flat) | tool surface |

## Install

```bash
./agent-pack/install.sh                 # detect and install into every harness found
./agent-pack/install.sh --harness opencode
./agent-pack/install.sh --harness codebuddy
./agent-pack/install.sh --dry-run
./agent-pack/install.sh --uninstall
```

- **opencode** — `opencode mcp add <name> --env K=V --global -- <python> -m ...` + symlinks each skill into `~/.config/opencode/skills/`
- **codebuddy** — `codebuddy mcp add -s user <name> -- env K=V <python> -m ...` + symlinks each skill into `~/.codebuddy/skills/`

Skills are symlinked, not copied (one source of truth: `.opencode/skills/`).
Interpreter: `$PACK_PYTHON`, else `<repo>/.venv/bin/python`, else `python3`.
