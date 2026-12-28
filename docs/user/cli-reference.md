---
title: CLI Reference
description: AutoMedia CLI command reference — usage and parameter descriptions for 19 subcommands.
---

# CLI Reference

## MCP-CLI Naming Equivalences

AutoMedia exposes the same functionality through both CLI commands and MCP
tools. Some operations use different names depending on the interface:

| Function | CLI Command | MCP Tool |
|----------|-------------|----------|
| Document extraction | `automedia omni ingest` | `extract_brief` |
| Content translation | `automedia omni localize` | `localize_content` |
| Format conversion | `automedia omni format-output` | `format_output` |

These pairs are **semantically equivalent** — they call the same underlying
implementation (:func:`automedia.pipelines.runner.run_full_pipeline` for
pipeline operations; the Omni adapter layer for extract/translate/convert).

## Commands Overview

| Command | Description |
|---------|-------------|
| `automedia run` | Execute production pipeline (single topic or batch via `--topics`) |
| `automedia pool` | Topic pool management (list, add, prune, attach-brief) |
| `automedia projects` | List and manage production projects |
| `automedia distribute` | Distribute pipeline content to platforms (D-gates with `--platforms`, `--all`, `--dry-run`) |
| `automedia effects` | Compute content analytics stats (word count, sentiment, readability, brand mentions, SEO) |
| `automedia adapter` | Platform adapter audit + templates (`list` with `--real`/`--stub`/`--json`, `create`) |
| `automedia cron` | Execute scheduled cron jobs and pipeline runs |
| `automedia account` | Platform account management |
| `automedia ui` | Minimal local web UI (loopback only) |
| `automedia archive` | Archive a project |
| `automedia init` | Initialize AutoMedia configuration |
| `automedia doctor` | Check system dependencies |
| `automedia omni` | Omni Triad operations (start, start-all, ingest, localize, format-output) |
| `automedia pipeline` | Pipeline DAG export and state inspection (export-dag, state) |
| `automedia hitl` | Human-in-the-loop review operations |
| `automedia mcp` | Generate MCP client configuration for various IDEs |
| `automedia onboard` | Onboarding wizard |
| `automedia history` | Show pipeline execution history for a project |
| `automedia rollback` | Roll back a project: archive it and revert status to draft |
| `automedia validate` | Run the agent-tester validation suite (list, run, report, diff, coverage, matrix, sign) |


## Global

```bash
automedia --help
automedia --version
```

## `automedia account`

Manage platform accounts for publishing.

```bash
# Connect a new account
automedia account connect wechat --auth-type cookie --label "Main WeChat"

# List all accounts
automedia account list

# List accounts filtered by platform
automedia account list --platform wechat

# Check account health
automedia account health acc_wechat_a1b2c3d4

# Disconnect an account
automedia account disconnect acc_wechat_a1b2c3d4

# Force disconnect without confirmation
automedia account disconnect acc_wechat_a1b2c3d4 --yes

# Capture a login session with a real browser (cookie auth, encrypted at rest)
automedia account login-capture xiaohongshu

# Non-interactive registration (script/agent friendly)
automedia account add zhihu --cred token=abc --auth-type api_key --label "Main"

# Rotate credentials without losing the account identity
automedia account rotate acc_zhihu_a1b2c3d4 --cred token=new-token

# Remove an account (alias of disconnect)
automedia account remove acc_zhihu_a1b2c3d4 --yes
```

### Subcommands

| Subcommand | Description |
|--------|------|
| `connect` | Register a new platform account (prompts for credentials) |
| `list` | List registered accounts, supports `--platform` and `--status` filtering |
| `health` | Check an account's health status and last check time |
| `disconnect` | Remove a platform account (requires confirmation unless `--yes`) |
| `login-capture` | Open a headed browser for interactive login, store session cookies into the encrypted account store (requires `pip install playwright && playwright install chromium`) |
| `add` | Register an account non-interactively (`--cred k=v` repeatable or `--from-json <file>`) |
| `rotate` | Replace an account's credentials, keeping its identity and history |
| `remove` | Remove a platform account (alias of `disconnect`) |


### account connect Arguments

| Argument | Type | Default | Description |
|------|------|--------|------|
| `platform` | `str` | required | Platform name (e.g. wechat, zhihu, xiaohongshu) |

### account connect Flags

| Flag | Type | Default | Description |
|------|------|--------|------|
| `--auth-type` | `str` | `api_key` | Authentication type (api_key, cookie, oauth2_client_cred) |
| `--label` | `str` | `""` | Human-readable label for the account |

After running the command, enter credentials as `key=value` pairs (one per line, empty line to finish):

```
  cookie=sessionid=abc123; token=xyz789
  user_agent=Mozilla/5.0...
```

### account list Flags

| Flag | Short | Type | Default | Description |
|------|------|------|--------|------|
| `--platform` | `-p` | `str \| None` | `None` | Filter by platform |
| `--status` | `-s` | `str \| None` | `None` | Filter by status (active, inactive, stale) |

### account health Arguments

| Argument | Type | Description |
|------|------|------|
| `account_id` | `str` | Account ID (required) |

### account disconnect Arguments

| Argument | Type | Description |
|------|------|------|
| `account_id` | `str` | Account ID (required) |

### account disconnect Flags

| Flag | Short | Type | Default | Description |
|------|------|------|--------|------|
| `--yes` | `-y` | `bool` | `False` | Skip confirmation prompt |

## `automedia run`

Execute the full content production pipeline.

```bash
automedia run --topic "AI Video Generation Tool Comparison" --brand my-brand

# Text-only mode
automedia run --topic "..." --brand my-brand --mode text_only

# Image carousel mode
automedia run --topic "..." --brand my-brand --mode image-carousel

# Short video mode
automedia run --topic "..." --brand my-brand --mode short-video

# Resume from a specific Gate
automedia run --topic "..." --brand my-brand --resume-from G3

# Tolerate a gate-blocked run in unattended automation (exit 0 on `partial`)
automedia run --topic "..." --brand my-brand --allow-partial

# Unattended run — auto-pass the H0 human-review gate
automedia run --topic "..." --brand my-brand --skip-review

# Pause at H0 and decide interactively in this terminal
automedia run --topic "..." --brand my-brand --wait-for-review

# Non-interactive run (agent, cron, CI): park at H0 immediately and exit 3
automedia run --topic "..." --brand my-brand

# Force the pre-1.8.0 blocking behaviour even when stdin is not a TTY
automedia run --topic "..." --brand my-brand --hitl-block

# Override the H0 pause budget and timeout policy for this run
automedia run --topic "..." --brand my-brand --hitl-timeout 600 --hitl-on-timeout reject

# Resume a parked project by id, consuming the decision written by `hitl approve`
automedia run --project-id <project_id> --resume-from H0

```

### Flags

| Flag | Short | Type | Default | Description |
|------|------|------|--------|------|
| `--topic` | `-t` | `str` | required | Content topic |
| `--topics` | | `str` | `None` | Comma-separated topics for batch mode (overrides `--topic`) |
| `--brand` | `-b` | `str` | `""` | Brand identifier. Optional when `--project-id` is given — taken from the parked project |
| `--mode` | `-m` | `str` | `auto` | Mode: auto, text_only, text_with_cover, video_only, qa_only, image-carousel, social-thread, short-video, repurpose |
| `--resume-from` | | `str \| None` | `None` | Resume from a specific Gate (skip preceding gates) |
| `--auto-resume` | | `bool` | `False` | Resume from the last passed gate (reads history.db) |
| `--project-id` | | `str \| None` | `None` | Resume an existing (parked) project by id instead of starting a fresh one. Loads the project's persisted identity so a decision delivered to `.hitl_state.json` is preserved |
| `--allow-partial` | | `bool` | `False` | Exit 0 when the pipeline stops at a gate (`partial`). A `failed` pipeline still exits non-zero. Does not change `awaiting_review`, which always exits 3 |
| `--skip-review` | | `bool` | `False` | Auto-pass the H0 human-review gate for unattended runs. Without it, H0 parks immediately (exit 3) when stdin is not a TTY, and waits for a human on an interactive terminal. Mutually exclusive with `--wait-for-review` and `--hitl-block` |
| `--wait-for-review` | | `bool` | `False` | Force the run to block at H0 even when stdin is not a TTY. On a TTY it prompts (`[a]pprove` / `[r]eject`); off a TTY it waits for an out-of-band `automedia hitl approve\|reject <project_id>` under `--hitl-timeout`. Mutually exclusive with `--skip-review` |
| `--hitl-block` | | `bool` | `False` | Explicit opt-in to the pre-1.8.0 blocking behaviour: wait at H0 when stdin is not a TTY instead of parking. Mutually exclusive with `--skip-review`; may be combined with `--wait-for-review`, in which case both force blocking and the prompt additionally runs |
| `--hitl-timeout` | | `float \| None` | `None` | Seconds to wait for an H0 decision before the timeout policy applies. Overrides `gate_engine.hitl_timeout_s` (default `3600`) |
| `--hitl-on-timeout` | | `str \| None` | `None` | Timeout policy for an undecided H0 pause: `reject` (default) or `approve`. Overrides `gate_engine.hitl_on_timeout` |
| `--decision-mode` | | `str` | `build` | (DEPRECATED) Decision mode for pipeline execution — no longer functional |
| `--verbose` | `-v` | `bool` | `False` | Show full error traceback for debugging |
| `--source-path` | | `str \| None` | `None` | Path to a source document (`.md`, `.txt`, `.pdf`). Content is loaded into the pipeline |
| `--source-url` | | `str \| None` | `None` | URL to fetch source content from. Content is loaded into the pipeline |

### Exit codes

| Code | Meaning |
|------|---------|
| `0` | Success: every gate passed |
| `1` | Failure: a stop-mode gate failed (`partial`, unless `--allow-partial`), a pipeline error (`failed`), or a `run`-level usage error |
| `2` | Usage error raised by typer/click itself (unknown flag, missing required option) |
| `3` | `awaiting_review`: the run parked at H0 awaiting a human decision; neither success nor failure |

`awaiting_review` never exits `0` or `1`. In batch mode (`--topics`) the exit
code follows the worst result: any `failed` topic exits 1, else any
`awaiting_review` topic exits 3, else 0.

### Park, decide, resume

Outside an interactive terminal the run parks at H0 in seconds instead of
waiting out `gate_engine.hitl_timeout_s`, and exits 3:

```bash
automedia run --topic "..." --brand my-brand          # parks at H0, exits 3
automedia hitl pending                                # list projects awaiting a decision
automedia hitl approve <project_id>                   # a human decides later
automedia run --project-id <project_id> --resume-from H0
```

The final command consumes the delivered decision and continues. `--resume-from
H0` requires `--project-id`: without a project id the runner mints a brand-new
project instead of resuming the parked one. `--topic` and `--brand` remain
required CLI options on resume.

The parked output names the ways to make an unattended run proceed: text mode
prints a `fix_hint` block, `--json` carries the same text in a `fix_hint` field.
It covers `--skip-review`, the persistent
`gate_engine.wait_for_hitl: false` (park even on a TTY), and
`--hitl-block --hitl-on-timeout approve` for a blocking run that auto-approves at
timeout.

## `automedia pool`

Manage the topic pool.

```bash
# List topics (filterable by status)
automedia pool list
automedia pool list --status pending

# Add a topic
automedia pool add --topic "AI Trends 2026" --url "https://..." --source weibo

# Clean up expired topics
automedia pool prune --days 7
```

### Subcommands

| Subcommand | Description |
|--------|------|
| `list` | List topics, supports `--status` filtering |
| `add` | Add a new topic, requires `--topic` |
| `attach-brief` | Attach a content brief to a topic |
| `prune` | Clean up expired topics from N days ago, defaults to 7 days |

### pool list Flags

| Flag | Short | Type | Default | Description |
|------|------|------|--------|------|
| `--status` | `-s` | `str \| None` | `None` | Filter by status (pending, selected, published) |
| `--db` | | `str \| None` | `None` | Pool SQLite file path |

### pool add Flags

| Flag | Short | Type | Default | Description |
|------|------|------|--------|------|
| `--topic` | `-t` | `str` | required | Topic title |
| `--url` | `-u` | `str` | `""` | Source URL |
| `--source` | `-s` | `str` | `""` | Source platform |
| `--db` | | `str \| None` | `None` | Pool SQLite file path |

### pool prune Flags

| Flag | Short | Type | Default | Description |
|------|------|------|--------|------|
| `--days` | `-d` | `int` | `7` | Delete pending topics older than N days |
| `--db` | | `str \| None` | `None` | Pool SQLite file path |

## `automedia projects`

View and manage projects.

```bash
# List all projects
automedia projects list

# Filter by status
automedia projects list --status published

# View specific project details
automedia projects get <project-id>

# List a project's asset files (paths in the project dir)
automedia projects get-assets <project-id>
```

### Subcommands

| Subcommand | Description |
|--------|------|
| `list` | List projects |
| `get` | View project details (JSON) |
| `get-assets` | Get project asset list |

### projects list Flags

| Flag | Short | Type | Default | Description |
|------|------|------|--------|------|
| `--status` | `-s` | `str \| None` | `None` | Filter by status |
| `--base-dir` | `-d` | `str` | `.` | Root directory to scan for projects |

### projects get Arguments

| Argument | Type | Description |
|------|------|------|
| `project_id` | `str` | Project ID (required) |

### projects get-assets Arguments

| Argument | Type | Description |
|------|------|------|
| `project_id` | `str` | Project ID to list assets for (required) |

### projects get-assets Flags

| Flag | Short | Type | Default | Description |
|------|------|------|--------|------|
| `--base-dir` | `-d` | `str` | `.` | Base directory to scan for projects |

## `automedia archive`

Archive a project (Red Line 8 mandatory constraint).

```bash
# Normal archive (status must be published)
automedia archive <project-id>

# Force archive (skip published check)
automedia archive <project-id> --force
```

### Arguments

| Argument | Type | Description |
|------|------|------|
| `project_id` | `str` | Project ID (required) |

### Flags

| Flag | Short | Type | Default | Description |
|------|------|------|--------|------|
| `--force` | `-f` | `bool` | `False` | Force archive, skip published status check |
| `--base-dir` | `-d` | `str` | `.` | Project root directory |

## `automedia distribute`

Distribute pipeline content to platforms via D1-D7 distribution gates.

```bash
# Distribute to specific platforms
automedia distribute <project-id> --platforms wechat,twitter

# Distribute to all platforms
automedia distribute <project-id> --all

# Dry run (preview without executing)
automedia distribute <project-id> --platforms wechat --dry-run

# Distribute via cron schedule
automedia distribute <project-id> --all --cron
```

### Arguments

| Argument | Type | Description |
|------|------|------|
| `project_id` | `str` | Project ID (required) |

### Flags

| Flag | Short | Type | Default | Description |
|------|------|------|--------|------|
| `--platforms` | `-p` | `str` | `""` | Comma-separated list of target platforms |
| `--all` | `-a` | `bool` | `False` | Distribute to all configured platforms |
| `--dry-run` | `-d` | `bool` | `False` | Preview distribution without executing |
| `--cron` | | `bool` | `False` | Run as cron job (suppresses interactive output) |

## `automedia effects`

Compute content analytics for a project.

```bash
# Compute all analytics for a project
automedia effects <project-id>

# Get analytics with summary
automedia effects <project-id> --summary
```

### Arguments

| Argument | Type | Description |
|------|------|------|
| `project_id` | `str` | Project ID (required) |

### Flags

| Flag | Short | Type | Default | Description |
|------|------|------|--------|------|
| `--summary` | `-s` | `bool` | `False` | Print a human-readable summary |

Analytics computed: word count, sentiment score, readability score, brand mention count, SEO scores (5 dimensions).

## `automedia adapter`

Manage platform adapters.

The `adapter` command family is **deprecated** for account and publish flows.
Those moved to `automedia account`. `adapter list` remains the sanctioned
platform-audit surface: every row carries its automation status derived from
the adapter's `is_stub` attribute.

```bash
# List all registered platform adapters with a real/stub status column
automedia adapter list

# Platform-audit filters (plan P1-1): only real-API automation, only manual stubs
automedia adapter list --real
automedia adapter list --stub

# Machine-readable audit output
automedia adapter list --json
automedia adapter list --json --real

# Create new adapter template
automedia adapter create --name youtube
```

Plain `automedia adapter list` prints one line per platform with its status:
20 registered adapters, 12 `real` (is_stub=False; 11 publish APIs plus the
feishu notifier) and 8 `stub` (is_stub=True; intentional manual-publish
stubs). `--real` filters to the 12 real-automation adapters, `--stub` to the 8
manual-publish stubs. `--json` emits the machine-readable payload instead:
`{"status", "adapters": [{name, is_stub}], "count", "filters"}`.

### Subcommands

| Subcommand | Description |
|--------|------|
| `list` | List registered platform adapters with a real/stub audit status column |
| `create` | Generate a new adapter template file |

### adapter list Flags

| Flag | Type | Default | Description |
|------|------|---------|-------------|
| `--real` | `bool` | `False` | Only platforms with real API automation (is_stub=False — 11 publish APIs + feishu notifier) |
| `--stub` | `bool` | `False` | Only intentional manual-publish stub platforms (is_stub=True — 8) |
| `--json` | `bool` | `False` | Machine-readable JSON output (also accepted app-level as `automedia --json adapter list`) |

`--real` and `--stub` are mutually exclusive: passing both together is an
error and the command exits with status 1.

### adapter create Flags

| Flag | Short | Type | Default | Description |
|------|------|------|--------|------|
| `--name` | `-n` | `str` | required | Platform name (e.g. youtube) |
| `--output-dir` | `-o` | `str` | `src/automedia/adapters/platforms` | Output directory |

## `automedia cron`

Run scheduled jobs and health checks.

```bash
# Run a specific job
automedia cron run <job-name>

# Run every schedule entry that is due right now (external crond contract)
automedia cron run --due

# Full system health check
automedia cron check-health
```

### Known Jobs

| Job Name | Description |
|----------|------|
| `pool-collect` | Collect new topics into the pool |
| `pool-score` | Score and rank topics |
| `pool-prune` | Clean up expired topics |
| `publish-check` | Check pending publish content |
| `watchdog` | 4-step system health check (alias for `check-health`) |
| `run-pipeline` | Execute scheduled pipeline runs from cron/jobs.yaml |
| `run-distribute` | Execute scheduled distribution commands from cron/jobs.yaml |

### cron run Arguments

| Argument | Type | Description |
|------|------|-------------|
| `job_name` | `str` | Job name. Optional when `--due` is given. |

### cron run Flags

| Flag | Type | Default | Description |
|------|------|--------|-------------|
| `--due` | `bool` | `false` | Dispatch **every** schedule entry due now |
| `--timeout` | `int` | `120` | Job timeout in seconds |

### `cron run --due` — the external crond contract

AutoMedia ships **no scheduler**. An external crond calls this command on a
fixed tick (e.g. every minute); `--due` reads the canonical schedule store and
dispatches every entry whose next fire time has passed:

```cron
* * * * * cd /srv/automedia && automedia cron run --due
```

Two schedule sources are consulted, both from the canonical store:

1. The static `jobs:` list (project `.automedia/`, falling back to the packaged
   `cron/jobs.yaml`) — dispatched to their in-process handlers.
2. The `pipeline_schedules:` list — `kind == "pipeline"` entries go through the
   pool→pipeline bridge; `kind == "distribute"` entries go through the
   distribution path.

Exit code is `1` if any dispatched entry failed, `0` otherwise. Text mode
prints `cron --due: N entries due, M failed.`; JSON mode returns
`{"status", "due", "failed", "now"}`.

Use `automedia cron run <job-name>` to force-run one named job regardless of
its schedule.

### cron check-health

Run a 4-step health check:

1. `.automedia/` config directory exists
2. `pool.db` accessible
3. Core dependencies: Python >= 3.11, ffmpeg available
4. `jobs.yaml` valid

### cron run-pipeline

Execute scheduled pipeline runs defined in `cron/jobs.yaml`.

```bash
# Run all pipeline schedules
automedia cron run-pipeline

# Run a specific schedule by name
automedia cron run-pipeline --name daily-wechat

# Run with explicit pool database path
automedia cron run-pipeline --pool-db /path/to/pool.db
```

#### cron run-pipeline Flags

| Flag | Short | Type | Default | Description |
|------|-------|------|---------|-------------|
| `--name` | `-n` | `str` | `""` | Schedule name (empty = run all schedules) |
| `--pool-db` | | `str` | `""` | Explicit path to topic pool SQLite database |

## `automedia init`

Initialize AutoMedia configuration.

```bash
# Interactive wizard
automedia init

# Minimal config (non-interactive)
automedia init --template minimal
```

### Flags

| Flag | Type | Default | Description |
|------|------|--------|------|
| `--template` | `str \| None` | `None` | Template mode: `minimal` |

The interactive wizard prompts for the following:

- LLM provider (`openai` / `anthropic`)
- API base URL
- API key (hidden input)

Reconfiguring preserves an existing LLM fallback chain in `model_config.yaml`; only the fields you change are updated.

## `automedia doctor`

System dependency and runtime environment health check.

```bash
automedia doctor
```

Checks: python, bun, ffmpeg, whisper, edge-tts, hyperframes, comfyui, chrome. Missing items are marked in red, but this does not block execution; the corresponding Gate will report an error at runtime.

When a model_config.yaml exists, doctor also reports advisory LLM configuration warnings (missing or incomplete fallback chain, primary model/endpoint mismatches) as yellow warnings; in --json mode these appear in the `llm` field. These warnings are advisory and do not affect the exit code.

## `automedia demo`

Produce a complete sample project with zero credentials — deterministic fake
LLM, local Pillow image engine, isolated sandbox (fresh `AUTOMEDIA_CONFIG_DIR`
and projects dir under `~/.automedia/demo`). Everything produced is synthetic
demo data for presentations and smoke tests.

```bash
automedia demo                       # text_with_cover sample run
automedia demo --mode text_only      # pick the pipeline mode
automedia demo --keep-env            # leave demo env vars set for follow-up commands
```

The run stops at H0 (awaiting_review) exactly like a production run, so
presentations show the real HITL behavior. A `DEMO.md` marker in the project
directory states that the content is synthetic.

**Where the output goes:** `automedia demo` writes the project to
`~/.automedia/demo/projects/<project_id>/` (draft, images and `gate-report/`),
with its sandbox config in `~/.automedia/demo/config/`. This is **outside the
repository checkout** — cleaning or re-cloning the repo does not remove it. The
base follows your home directory (`Path.home()`: `$HOME` on Linux/macOS,
`%USERPROFILE%` on Windows), and the demo overrides `AUTOMEDIA_CONFIG_DIR` /
`AUTOMEDIA_PROJECTS_DIR` for its own run, so a value you set yourself does not
relocate the demo output. To remove it, delete the whole folder:
`rm -rf ~/.automedia/demo` (everything inside is synthetic demo data).

## `automedia ui`

Minimal local web UI over the SDK — config + dependency view, one pipeline
run with live progress, project results, account metadata.

```bash
automedia ui                # http://127.0.0.1:8765 (loopback only)
automedia ui --port 9000
```

Requires the `[webui]` extra (`pip install '.[webui]'`). Binds 127.0.0.1
only, no authentication — do not expose the port. See
[web-ui](web-ui.md).

## `automedia omni`

Omni Triad operations: content extraction (OPP), localization translation (OL), format conversion (ORF),
plus launching the adapter MCP servers.

Each CLI subcommand has a corresponding MCP tool with a different name (see the
[MCP-CLI Naming Equivalences](#mcp-cli-naming-equivalences) table at the top of this page):

| CLI Subcommand | MCP Equivalent | Purpose |
|----------------|----------------|---------|
| `automedia omni start` | — | Start one Omni adapter server (`--mode parallel\|proxy\|sdk`) |
| `automedia omni start-all` | — | Start the main server plus OPP/OL/ORF adapters in parallel; blocks until Ctrl+C |
| `automedia omni ingest` | `extract_brief` | OPP document extraction |
| `automedia omni localize` | `localize_content` | OL translation |
| `automedia omni format-output` | `format_output` | ORF format conversion |

```bash
# Launch every adapter server in parallel (blocks; Ctrl+C to stop)
automedia omni start-all

# Start a single adapter server
automedia omni start --mode sdk

# Extract content brief
automedia omni ingest --file document.md

# Localization translation
automedia omni localize --content "Hello world" --source-lang en --target-lang zh

# Format conversion
automedia omni format-output --content "# Title" --target-format html
```

## `automedia pipeline`

Pipeline DAG export and per-gate state inspection (read-only views over the
canonical gate DAG in `automedia.pipelines.dag` and the project's
`history.db` / `pipeline_md5.json`).

### pipeline export-dag

Export pipeline-mode gate DAGs as Markdown gate tables and Graphviz DOT graphs.

```bash
# Render one mode (writes <mode>.md and <mode>.dot to the output directory)
automedia pipeline export-dag --mode auto --out ./dag

# Render every pipeline mode (one .md/.dot pair per mode)
automedia pipeline export-dag --all --out ./dag

# Overlay gates recorded in a project's history.db with a run marker
automedia pipeline export-dag --mode auto --project ./projects/<id> --out ./dag
```

#### pipeline export-dag Flags

| Flag | Description |
|------|-------------|
| `--mode, -m` | Pipeline mode to render (see `--all` for the full list) |
| `--all` | Render all pipeline modes |
| `--project, -p` | Project directory; overlays gates recorded in its history.db |
| `--out, -o` | Output directory for the rendered files (default: `.`) |

### pipeline state

Show the per-gate state (passed/failed/pending/awaiting_review + asset md5) for
a project, aggregated from its `history.db` and `pipeline_md5.json`. Rows are
grouped by track (copy, video, qa, lifecycle). A stop-mode gate whose last
history row is `started` with no terminal row is normally `pending`; for H0,
the one parkable gate, that same shape renders `awaiting_review` (the run
parked rather than died). A project without history prints an all-pending note
instead of an error.

```bash
# Plain-text track-grouped table
automedia pipeline state <project_id> --base-dir ./projects

# JSON payload: {"project_id": ..., "gates": [gate, status, track, md5, recorded_at]}
automedia pipeline state <project_id> --base-dir ./projects --json
```

#### pipeline state Arguments and Flags

| Argument / Flag | Description |
|------|-------------|
| `project_id` | Project ID (12-char hex) |
| `--base-dir, -d` | Base directory to scan for projects (default: `.`) |
| `--json` | Output JSON instead of the plain-text table |

## `automedia hitl`

Human-in-the-loop review management.

```bash
# View review configuration
automedia hitl config

# List presets
automedia hitl preset --list

# List pipelines parked waiting for a human decision
automedia hitl pending

# Deliver a decision to a project awaiting review (still blocked, or already exited)
automedia hitl approve <project_id>
automedia hitl reject <project_id>
```

### Subcommands

| Subcommand | Description |
|--------|------|
| `config` | Show the current HITL configuration summary |
| `preset` | List presets with `--list` or activate one with `--set <name>` |
| `pending` | List pipelines parked waiting for a human decision |
| `approve` | Approve a project whose review gate is awaiting a decision (live or already parked) |
| `reject` | Reject a project whose review gate is awaiting a decision (live or already parked) |

### hitl pending Flags

| Flag | Type | Default | Description |
|------|------|--------|------|
| `--base-dir` | `str \| None` | `None` | Directory to scan for projects |

### hitl approve / hitl reject Arguments and Flags

| Argument / Flag | Type | Description |
|------|------|-------------|
| `project_id` | `str` | Project ID parked at a review gate (required) |
| `--base-dir` | `str \| None` | Directory to scan for the project |

`approve` and `reject` write `.hitl_state.json` into the project directory, so
the decision is not tied to a live process. A run still blocked at H0 in
another process consumes the file on its next poll; a run that has already
exited (parked with exit code 3) leaves the decision for the next run against
that project to consume; resume it with `--project-id <project_id>`. Both
commands exit 1 when no gate on the project is awaiting a decision, or when a
previous decision has been delivered but not yet consumed.

## `automedia onboard`

Guided configuration wizard.

```bash
# Launch configuration wizard (all steps)
automedia onboard start

# Re-run a single step
automedia onboard start --step <name>

# Show which configs are set
automedia onboard status

# List all configurable items and their current values
automedia onboard list
```

`--step` accepts `llm`, `brand`, `pipeline`, `platforms`, `hitl`, `cron`, `omni`, `prompts`, or `all`.

The LLM step preserves an existing fallback chain in `model_config.yaml` and offers fallback guidance during the flow.

## `automedia mcp`

Generate ready-to-paste MCP client configuration for the MCP server.

```bash
# All supported clients at once
automedia mcp discover

# One client
automedia mcp discover --client claude
automedia mcp discover --client opencode
automedia mcp discover --client codexcli

# Raw JSON (no labels) — pipe into a config file
automedia mcp discover --client claude --json
```

### Supported Clients

| Client | Value | Where the snippet goes |
|--------|-------|------------------------|
| Claude Desktop / Claude Code | `claude` | `claude_desktop_config.json` or `CLAUDE.md` |
| OpenCode | `opencode` | `.opencode/package.json` under `mcpServers` |
| Codex CLI | `codexcli` | `~/.codex/config.json` or project `.codex/config.json` |
| all | `all` | Prints every configuration above, keyed by client |

### Arguments and Flags

| Argument / Flag | Type | Default | Description |
|------|------|--------|-------------|
| `--client, -c` | `str` | `all` | Target client: `claude`, `opencode`, `codexcli`, or `all` |
| `--json` | `bool` | `false` | Emit raw JSON without wrapper labels |

The generated snippet always points at `python -m automedia.mcp.server` using
the interpreter that runs the CLI. An unknown `--client` value exits with
code `1` and lists the valid options.

## `automedia history`

Show pipeline execution history for a project.

Displays a table of Timestamp, Action, and Details columns from the per-project
history database recorded by `PipelineHistoryHook`.

```bash
# Show the history for a project
automedia history <project_id> --base-dir ./projects

# Machine-readable JSON output
automedia history <project_id> --base-dir ./projects --json
```

### Arguments and Flags

| Argument / Flag | Description |
|------|-------------|
| `project_id` | Project ID to query history for |
| `--base-dir, -d` | Base directory to scan for projects (default: `.`) |
| `--json` | Output JSON instead of the plain-text table |

## `automedia rollback`

Roll back a project: archive it and revert its status to draft.

The project directory is renamed to `{name}_archived`, its status is set to
`"draft"`, and a `rolled_back` entry is appended to the project's pipeline
history database.

```bash
# Roll back a project (requires confirmation)
automedia rollback <project_id> --base-dir ./projects
```

Refuses to roll back a project that has no pipeline history or is already
archived.

### Arguments and Flags

| Argument / Flag | Description |
|------|-------------|
| `project_id` | Project ID to roll back |
| `--base-dir, -d` | Base directory to scan for projects (default: `.`) |

## `automedia validate`

Run the agent-tester validation suite: an agent runs real calls against the
live surface, grades each response against a declared expect block, and writes
an immutable run record for director sign-off.

```bash
# List the scenario library (load only, no engine run)
automedia validate list

# Run ONE named scenario (recursion bound: scenario_name is required)
automedia validate run --scenario <name>

# Render a run record (defaults to the latest run)
automedia validate report

# Diff the latest two runs, or against an explicit baseline
automedia validate diff [--baseline <path>]

# Static coverage audit (declared/used/covered/missing/phantom per surface)
automedia validate coverage

# Per-scenario surface coverage + status matrix
automedia validate matrix
```

### Subcommands

| Subcommand | Description |
|--------|------|
| `list` | Load and list the scenario library (load only, no engine run) |
| `run` | Run ONE named scenario via the engine; `--scenario` is required (the recursion bound); exits 0 on passed/recovered, 1 on failed or hard-safety violations, 3 on unconfigured (`--all` aggregates the same way) |
| `report` | Render a run record (verdicts table + per-scenario status lines) |
| `diff` | Diff the latest two runs, or against an explicit baseline |
| `coverage` | Run the coverage audit over the scenario library; exits 1 when `missing` is non-empty on any surface |
| `matrix` | Render the validation matrix: coverage grid + run-record assertion cards + diff classification |
| `sign` | Record the director's sign-off on a run (appends to `signed.txt`; missing run/empty or multi-line verdict exits 1) |

### validate sign Arguments

| Argument | Type | Description |
|------|------|------|
| `run` | `str` | Run directory name to sign; required (a missing or empty name exits 1) |

### validate sign Flags

| Flag | Type | Default | Description |
|------|------|--------|------|
| `--verdict` | `str` | `approved` | Free-form **single-line** verdict (e.g. `approved`, `rejected`); empty or multi-line exits 1 |
| `--signer` | `str` | `director` | Signer name recorded on the sign-off line |
| `--runs-root` | `str` | `validation-runs` | Directory of immutable run records (gitignored) |

### validate run Flags

| Flag | Type | Default | Description |
|------|------|--------|------|
| `--scenario` | `str` | required | Scenario name to run (required — the recursion bound) |
| `--env-gate` | `str` | `report` | `report` (default) shows unconfigured when required env vars are missing; `skip` runs the scenario even when env vars are missing |
| `--runs-root` | `str` | `validation-runs` | Directory for immutable run records (gitignored) |
