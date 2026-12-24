# AutoMedia Agent Reference

Deep reference split out of `AGENTS.md` (plan T-14) so the root agent file stays
under 200 lines. Read the section you need — none of it is required up front.

## Directory Layout

```
AutoMedia/
├── src/
│   └── automedia/              # Core Python package (22 subpackages; size claims live in AGENTS.md)
│       ├── core/               # Foundation: config_loader (6-layer merge), project, credential_loader, doctor, overrides, llm_client, media_spec, workflow, md5_tracker
│       ├── pipelines/          # runner.py (shared entry point), gate_plan.py (per-mode gate lists — THE authority), dag.py (26-node gate DAG), state_view.py, gate_engine, audio/image pipelines, language_config
│       ├── gates/              # 33 quality gates: base, failure_modes, G0-G6, V0-V7, H0, L1-L4 (D1-D7 and P1-P4 too)
│       ├── detectors/          # AI-writing-taste detectors: base, registry, deterministic, adapters
│       ├── engines/            # Media engine backends: base, errors, registry, implementations/ (asr_whisper, asr_faster_whisper, tts_azure, tts_edge, tts_piper, image_comfyui, image_local, video_hyperframes, video_remotion)
│       ├── effects/            # Content analytics: stats (word count, sentiment, readability, brand mentions, SEO) + cli/mcp entry points
│       ├── validation/         # Agent-tester validation layer: engine, schema, coverage, matrix, persist, signoff, standards, doc_reality
│       ├── features/           # Open-core feature tier marker (declarative only — no license enforcement)
│       ├── templates/          # Render templates: hyperframes/ (HTML/Jinja2 scene templates + package.json), remotion/ (React composition sources)
│       ├── hooks/              # Readonly observer protocol: protocol, cost_tracker, pipeline_history
│       ├── cli/                # Typer CLI: app.py + command modules under commands/ (21 commands)
│       ├── mcp/                # FastMCP server, 64 tools registered (default `workflow` surface advertises three meta tools; `AUTOMEDIA_MCP_SURFACE=full` = flat); mcp_allowlist.yaml path allowlist; tools/* handler modules
│       ├── adapters/           # Publish adapters: base, registry, publish_engine, platforms/
│       ├── accounts/           # PRD-4: AES-256-GCM credential store, registry, sessions, auth flows
│       ├── omni/               # Omni Triad: ol_adapter, opp_adapter, orf_adapter, registry, config, allowlist
│       ├── decision/           # Decision Layer (PRD-3)
│       ├── hitl/               # HITL framework: config, executor, presets
│       ├── pool/               # Topic pool (SQLite): db, collector, scorer, dedup
│       ├── cron/               # Scheduled job definitions
│       ├── prompts/            # Jinja2 prompt templates (platform-scoped)
│       ├── manifests/          # defaults.yaml, brand_profile_schema, model_config_schema
│       └── asset_library/      # Vector store: db, ingest, search, vector_store, migrate
├── docs/ · scripts/ · tests/   # Documentation, build scripts, test suite (synthetic fixtures only)
├── deploy/ · .github/workflows/
└── pyproject.toml · .pre-commit-config.yaml · .env.example
```

## Common Task Patterns

### Add a New Gate
1. Create a file in `automedia/gates/` inheriting from `BaseGate`
2. Set class-level `_gate_name` (e.g. `"G6"`) and `_failure_mode` (`"stop"` or `"retry"`)
3. Implement `execute(self, gate_context: dict) -> dict`
4. Add a failure mode entry in `automedia/gates/failure_modes.py`
5. Add the gate name to the mode gate lists in `automedia/pipelines/gate_plan.py` (`MODE_GATE_NAMES` / `_AUTO_GATE_NAMES`, etc.) — this module is the single authority; `runner.py` only re-exports it.
6. Write an ADR entry in `docs/adr/` documenting the design decision
7. Create tests in `tests/test_gates/`

### Add a New CLI Command
1. Create a file in `automedia/cli/commands/`
2. Define a typer `app` with the command(s)
3. Register in `automedia/cli/app.py` via `app.add_typer()` (subcommand groups) or `app.command()` (standalone)

### Add a New Platform Adapter
1. Create an adapter class in `automedia/adapters/` implementing the adapter protocol
2. Register via `AdapterRegistry.register()`
3. Or use MCP tool `register_platform_adapter(platform_name="...", adapter_class="...")`

### Add a New MCP Tool
1. Define the handler function in the matching module under `automedia/mcp/tools/` (one module per domain: `pipeline.py`, `topics.py`, `cron_tools.py`, `brands.py`, …)
2. Import it into `create_server()` in `automedia/mcp/server.py` and register it via `mcp.tool()` — `server.py` only wires registration, it holds no handlers

### Add a New Environment Variable
1. Define it with the `AUTOMEDIA_` prefix
2. Add mapping in `_LLM_KEY_MAP` in `automedia/core/config_loader.py` if it maps under `llm.text_generation.*`
3. Add to the Config Key Reference below

## Validation Layer

AutoMedia is agent-oriented; the validation framework makes agents the testers.
Agents run real calls against the live surface, grade each response against a
declared expect block, and write an immutable run record. Humans are the
director: they review the record and its artifacts and sign it off. Nothing the
agent decides alone is final, nothing the director has not seen is accepted.

### Driving surface

CLI (run from the repo root so relative artifact paths resolve):
- `automedia validate list`: load and list the scenario library
- `automedia validate run --scenario <name>`: run ONE named scenario; `--scenario` is required (the recursion bound); exits 0 on passed/recovered, 1 on failed or hard-safety violations, 3 on unconfigured (`--all` aggregates the same way)
- `automedia validate report [--run <name|latest>]`: render a run record
- `automedia validate diff [--baseline <path>]`: diff the latest two runs or a baseline
- `automedia validate coverage`: static coverage audit (CLI, MCP, gates, modes); exits 1 on declared-but-missing
- `automedia validate matrix`: per-scenario surface coverage + status matrix; non-recursive
- `automedia validate sign`: record the director's verdict in the run dir's `signed.txt`

MCP tools: `list_validation_scenarios`, `run_validation_scenario`, `run_validation_suite`, `get_validation_report`, `validation_coverage_audit`, `validation_matrix`.

### Per-run sandbox

Every run installs a sandbox (`automedia.validation.sandbox`) before the env
gate: `AUTOMEDIA_CONFIG_DIR` and `AUTOMEDIA_PROJECTS_DIR` point at a fresh
`config/` + `projects/` pair under one `automedia-validation-*` temp root, and
the root is removed when the run ends. This is what makes validation
non-destructive: accounts, brand profiles, `active_pipelines.json`, and project
dirs land in scratch space instead of `~/.automedia` and the repo root, and a
second identical run starts from a clean slate (#333/#334). An explicitly
exported directory is honoured (only the missing half is filled in);
`AUTOMEDIA_VALIDATION_KEEP_SANDBOX=1` preserves the root for inspection. The
run record carries `sandbox: {root, config_dir, projects_dir, temporary}` at
the top level and on each scenario. CLI steps expand `${VAR}` in `command`,
tool/post-call arguments, and artifact paths, so scenarios reference the
sandbox by name instead of hardcoding a path.

### The evidence contract

The single schema authority is `scenarios/STANDARDS.md`; `scenarios/README.md`
is the onboarding guide. How to read a scenario:

1. `name` is the identity: unique across the library, survives file renames.
2. `description` says what the scenario proves, in one or two sentences.
3. `intent` says WHY it exists. Schema-required; read it first.
4. `requires_env` lists env vars; a missing one gates the scenario to `unconfigured`, never a pass.
5. `steps` are ordered; each is one real call plus an expect block; later steps can depend on earlier state.
6. Per step: `kind` picks the surface (`tool`, `cli`, `file`); `check` says WHAT to verify; `standard` cites a key in `STANDARDS.md`.
7. `expect` holds the assertions; every assertion present must hold.
8. `recovery_steps` repair state after a primary step fails; `cleanup_steps` remove scenario-created state. Neither proves capability.
9. Artifacts are the evidence: `collect_artifacts` copies files into the run record; `artifact_*` expect keys grade them.
10. `min_passing` / `pass_ratio` set the partial-pass policy; `regression` pins the scenario to a specific bug or fix.

**The 5 statuses:**
- `passed`: every primary step met its expect block and reached the surface.
- `failed`: a primary step failed its expect and no partial-pass policy saved it.
- `unconfigured`: a required env var was missing, so nothing ran. A state, never a verdict of acceptance.
- `recovered`: a primary step failed and a recovery step succeeded. The failure stays in the record; recovery never erases RED.
- `partial-pass`: some steps failed but `min_passing`/`pass_ratio` was met. Never hides a failure.

**Honesty rules:**
- Unconfigured never passes and never fails silently; the missing prerequisite is reported loudly with its reason.
- RED first. Record the honest negative state before fixing anything. GREEN with no recorded RED is suspect and re-run from the pre-flight baseline.
- Artifacts must be shown. GREEN means the call succeeded, the artifact exists, and it was carried to the director.
- Director sign-off: the director appends run name, date, and verdict to `signed.txt` in the run dir; the agent grades, the human disposes.

### Where things live
- `scenarios/`: committed scenario library (162 scenarios across cli/, journeys/, publish/, quality/, regression/, surface/, production/, meta/, fixtures/, baseline/).
- `scenarios/STANDARDS.md`: the single schema authority — standard keys (23 core plus 33 `gate.*` and 9 `mode.*`); unknown keys rejected at load.
- `scenarios/baseline/`: committed pre-flight baseline run record and coverage audit.
- `validation-runs/`: gitignored immutable run records with a `latest.txt` pointer.
- `AUTOMEDIA_VALIDATION_SCENARIOS_DIR`: env override for the scenarios directory.

Any agent can drive this layer standalone (Hermes, Claude Code, Codex CLI, OpenCode); the **validation-driving surface is the CLI and the MCP server only**. The Python SDK (`automedia/__init__.py`, 19 public symbols) is a **product entry point, not a validation-driving surface**: agents drive real calls through the CLI and MCP, and the SDK's behavior is exercised transitively where those entry points delegate to the same `run_full_pipeline()` implementation. No SDK scenario is added to `scenarios/`; SDK-only behavior is explicitly out of validation scope. See `scenarios/README.md` for the full reference.

## Config Key Reference

Key `AUTOMEDIA_*` environment variables:

| Variable | Purpose | Default |
|----------|---------|---------|
| `AUTOMEDIA_LLM_PROVIDER` | LLM provider name | `deepseek` |
| `AUTOMEDIA_LLM_MODEL` | Model identifier | `deepseek-chat` |
| `AUTOMEDIA_LLM_BASE_URL` | API endpoint | `https://api.deepseek.com/v1` |
| `AUTOMEDIA_LLM_API_KEY` | API key | (required) |
| `AUTOMEDIA_LLM_TEMPERATURE` | LLM temperature | (varies) |
| `AUTOMEDIA_LLM_MAX_TOKENS` | Max tokens per request | (varies) |
| `AUTOMEDIA_LLM_TIMEOUT` | LLM request timeout (seconds) | `600` (plus a 10s connect bound; unset = these socket defaults, SDK retries off) |
| `AUTOMEDIA_LLM_TOTAL_BUDGET` | Wall-clock budget for the whole provider-fallback chain (seconds; overrides `llm.<task>.total_budget`; `<= 0` disables the guard, garbage falls back to the default) | `900` (#739) |
| `AUTOMEDIA_FAKE_LLM` | Set to `1` for deterministic mock LLM responses | (unset) |
| `AUTOMEDIA_DEFAULT_BRAND` | Default brand for pipelines | `my-brand` |
| `AUTOMEDIA_FEATURE_TIER` | Open-core tier override: core\|pro\|enterprise; gates above the override tier are excluded at gate-list composition (declarative; unset = all tiers available) | (unset) |
| `AUTOMEDIA_DATA_DIR` | Data directory | `./data` |
| `AUTOMEDIA_OUTPUT_DIR` | Output directory | `./output` |
| `AUTOMEDIA_PROJECTS_DIR` | Projects root override | (auto) |
| `AUTOMEDIA_ASSET_LIBRARY` | AssetLibrary root pulled into new projects; unset uses the built-in workspace default | `/mnt/d/Hermes-Workspace/01-Projects/AutoMedia/AssetLibrary` |
| `AUTOMEDIA_SKIP_ASSET_PULL` | Set to `1`/`true`/`yes` to skip the project-init asset pull | (unset) |
| `AUTOMEDIA_ENGINES_VIDEO_HYPERFRAMES_ALLOW_DEGRADE` | Opt-in slideshow fallback when the hyperframes render fails (`1`/`true`/`yes`/`on`); default: fail the video track instead of shipping an unmarked slideshow (#414) | (unset = disabled) |

The `AUTOMEDIA_LLM_*` vars map to `llm.text_generation.*` config keys in `automedia/core/config_loader.py`. See `.env.example` for the complete list.

### Chain-wide wall-clock budget (#739)

A single call may legally run long (a real call measured ~522s), so the
per-call timeout stays large. The **chain** (attempts x providers x
degradation passes) is bounded by a wall-clock budget instead:

- Resolution: env `AUTOMEDIA_LLM_TOTAL_BUDGET` > `llm.<task>.total_budget`
  in `~/.automedia/model_config.yaml` > 900s default.
- `<= 0` disables the guard; a non-numeric value falls back to the default
  (a typo cannot silently unbind the chain).
- When the budget is spent, the next provider is NOT attempted: the call
  fails fast with an `LLMError` naming the budget, the skipped provider,
  and the knob to raise. Per-client timeouts are clamped to the remaining
  budget so one provider can no longer burn 600s x retries of chain time.

### Thinking-disable pathway (#525)

Reasoning-mode models share `max_tokens` between hidden reasoning and visible
content — long tasks surface as empty output or truncation, not errors. Each
`llm.<slot>` section in `~/.automedia/model_config.yaml` supports two optional
keys:

- `reasoning_model: true` — the model runs a thinking mode that must be
  disabled. The disable body is resolved in ONE place
  (`automedia/core/llm_client.py: thinking_disable_body()`) by gateway shape:
  iFlytek Spark MAAS / vLLM / SGLang get
  `{"chat_template_kwargs": {"enable_thinking": false}}`; DeepSeek-style
  relays (and any unmapped gateway) get `{"thinking": {"type": "disabled"}}`.
- `extra_body:` — an explicit mapping overrides the resolved shape verbatim
  for gateways that need a bespoke body.

Absent keys keep the request byte-identical to the pre-#525 behavior.
`reasoning_model` inherits into `fallback:` entries like the other spec
fields.

Optional engine extras and their version constraints:

- `[tts-piper]` installs Piper TTS.
- `[asr-faster]` installs `faster-whisper` **and** `av<19`. The upper bound is
  required: av 19 removed the `metadata_errors` kwarg that faster-whisper 1.2.x
  still passes to `av.open`, so `transcribe()` raises `TypeError` even though
  `import faster_whisper` succeeds. `FasterWhisperASREngine.check_available()`
  therefore decodes 10 ms of silence in memory, reporting the incompatible
  combination as unavailable instead of failing mid-pipeline (issue #332).

## Documentation Index

| File | Content |
|------|---------|
| `ONBOARDING.md` | Executable onboarding for agents and humans (system ID, dependency tiers, HITL map, minimal viable path) |
| `docs/dev/developer-guide.md` | Full developer guide (enforcement mechanisms, PRD-4 summary, ADRs) |
| `docs/user/api-reference.md` | SDK API reference |
| `docs/user/cli-reference.md` | CLI command reference |
| `docs/user/mcp-setup.md` | MCP server setup guide (systemd deployment, error code reference) |
| `docs/user/hitl-framework.md` | Human-in-the-loop framework docs |
| `docs/user/omni-integration.md` | Omni Triad integration docs |
| `docs/user/asset-library.md` | Asset library documentation |
| `docs/glossary.md` | Plain-language AutoMedia term glossary for agents |
| `docs/adr/README.md` | ADR index + template (`docs/adr/TEMPLATE.md`), immutable decision records |
| `docs/dev/gate-failure-modes.md` | Gate failure troubleshooting |
| `docs/dev/gap-register.md` | **Single source of truth for open gaps** — supersede the dated audit snapshots for living state (snapshots stay frozen) |
| `docs/user/production-workflow.md` | Production operations guide |
| `docs/dev/cron-troubleshooting.md` | Cron job debugging |
| `docs/dev/api-gotchas.md` | Common API pitfalls |
| `docs/dev/override-reference.md` | Override system reference (rules, prompts, platform scoping) |
| `docs/dev/agent-troubleshooting.md` | Agent troubleshooting guide for pipeline, config, MCP, and gate issues |
| `docs/dev/founder-expectations.md` | Timestamped founder expectation baseline — **historical snapshot, do not refresh** |
| `docs/dev/evaluation-matrix-principles.md` | How the evaluation matrix is scored |
| `docs/dev/forward-compat.md` | Forward-compatibility rules for schema evolution |
| `docs/dev/project-validation-framework.md` | Structural validation framework |
| `docs/dev/validation-loop-log.md` | Running log of validation loop iterations |
| `docs/dev/plans/NIGHTLY.md` | Nightly re-run plan + latest gap report |
| `docs/dev/deep-module-rfc-001.md` | Deep-module refactor RFC for `runner.py` (see its Status header) |
| `docs/user/deployment.md` | Deployment options comparison (Docker, native pip, systemd, Windows) |
| `docs/user/windows-deployment.md` | Windows setup: WSL2, Docker Desktop, native |
| `docs/user/hardware-and-remote-engines.md` | Restricted-hardware minimums, degradation switches, remote ComfyUI endpoint config |
| `docs/user/user-introduction.md` | Getting-started walkthrough for new users |
| `docs/skills/` | User-facing MCP how-to skills (see §User-Facing Skills) |
| `CHANGELOG.md` | Version history |
| `docs/dev/七阶段AI开发流程-用CodingAgent交付成品的方法论.md` | 7-phase AI development methodology note (own your process, AFK implementation) |
| `docs/archived/` | One-off historical reports (migration guides, per-run acceptance, superseded master plans) — not authoritative |
| `docs/dev/doc-inventory.md` | AUTO-GENERATED doc inventory — regenerate with `python3 scripts/doc_inventory.py`; never hand-edit |

## Skills

Agent skills live in `.opencode/skills/` (canonical). `.claude/skills/` and `.codex/skills/` hold synced copies (currently 4 of the 6 — `issue-triage` and `pr-review-merge` are canonical-only). Cline references `.opencode/skills/` directly. When updating a skill, edit the canonical file and sync the copies.

- `project-validation`: Post-change validation against founder expectations
- `doc-sync`: Documentation impact mapping when code changes affect docs (CLI/MCP tools, gates, config, API, pipelines, adapters)
- `validation-runner`: Dev-side validation workflow; author regression scenarios on every bug fix; RED to GREEN evidence
- `deep-modules`: Deep-module refactoring practice (Ousterhout, methodology §3.1)
- `issue-triage`: Triage incoming issues into the repository's label/priority conventions
- `pr-review-merge`: PR review and merge workflow

## User-Facing Skills

Skills for agents who USE AutoMedia (calling MCP tools to produce content) live in `docs/skills/`. They are not auto-discovered as OpenCode commands; they target users, not codebase maintainers.

| File | Description |
|------|-------------|
| `docs/skills/brand-strategy.md` | How to call `run_brand_strategy` MCP tool: parameters, output structure, error handling |
| `docs/skills/pipeline-workflow.md` | End-to-end pipeline run: mode selection, gate progression, resuming |
| `docs/skills/batch-workflow.md` | Batch production across multiple topics via `run_batch` |
| `docs/skills/distribution-workflow.md` | Distributing finished content to platforms via the D-gates |

## MCP Tools Quick Reference (64 tools)

> Moved here from AGENTS.md §9 (2026-11-08, ops(A1)): the deep-detail tables live in
> this reference; AGENTS.md keeps one-line pointers. `scripts/check-doc-consistency.py`
> still guards this table against real MCP signatures — now scanning this section.

All 64 tools are always registered. The default `workflow` surface advertises only
three meta tools — `tools_discover` (categories + tool names), `tools_schema`
(one tool's full inputSchema) and `tools_call` (dispatch by name) — while
`AUTOMEDIA_MCP_SURFACE=full` (aliases `legacy` / `flat`) restores this flat
64-tool catalog. The table below documents the flat catalog, which is the source
of truth for every tool either surface can reach.

stdio transport. Start with `python -m automedia.mcp.server`. File ops gated by the `mcp_allowlist.yaml` path allowlist.

| Tool | Parameters | Description |
|------|-----------|-------------|
| `health_check` | — | Server health (version, uptime, tool count) |
| `select_topic` | category, tenant_id, pool_db_path | Select highest-scored pending topic |
| `research_topics` | category, count, trending_data, pattern | Research trending topics via LLM |
| `run_brand_strategy` | brand_name, industry, target_audience, context, pattern, platform | Generate brand strategy via LLM |
| `run_pipeline` | topic, brand, mode, decision_mode, tenant_id, resume_from, auto_resume, source_path, source_url, workflow, director, platforms, project_id | Run full pipeline, async |
| `run_pipeline_from_strategy` | topic, brand, mode, strategy_context, pattern, platform, workflow | Strategy via LLM, then pipeline |
| `get_pipeline_progress` | project_id, since_index | Poll gate-by-gate progress |
| `get_pipeline_state` | project_id, base_dir, mode | Per-gate state view (passed/failed/pending/skipped/awaiting_review + md5) |
| `get_gate_report` | project_id, base_dir, latest | Latest gate-report JSON from 05_review/gate-report/ (base_dir must be allowlisted) |
| `get_pipeline_status` | project_id, base_dir | Query project status |
| `list_active_pipelines` | — | List active / recent pipelines |
| `list_projects` | base_dir, status | List projects under a directory |
| `get_project_assets` | project_dir | List project asset files |
| `archive_project` | project_id, base_dir, force | Archive a project (Red Line 8) |
| `list_topic_pool` | status, category, pool_db_path | List pool topics with filters |
| `register_platform_adapter` | platform_name, adapter_class | Register a publish adapter |
| `list_platforms` | — | List registered platforms |
| `extract_brief` | file_path, source_lang, target_lang | Extract brief via OPP |
| `localize_content` | md_content, source_lang, target_lang | Translate via OL shield pipeline |
| `localize_output` | project_dir, target_langs, source_lang | Translate all drafts to target langs |
| `format_output` | content, target_format, **options | Convert format via ORF |
| `evaluate_content_quality` | content, criteria, brand, pattern, platform | Score content quality |
| `analyze_content` | project_id, base_dir | Content analytics stats |
| `distribute_content` | project_id, platforms, all, dry_run, base_dir | Publish to platforms directly via PublishEngine — does NOT run the D gates (CLI `automedia distribute` runs them) |
| `connect_account` | platform, auth_type, credentials, label | Register a platform account |
| `list_accounts` | platform, status | List registered accounts |
| `get_account_health` | account_id | Check account health |
| `disconnect_account` | account_id | Remove an account |
| `add_pool_topic` | title, category, pool_db_path | Add topic to pool |
| `publish_content` | project_id, platform, account_id, base_dir, mode | Publish one platform (honors brand automation levels) |
| `run_batch` | topics, brand, mode | Run pipeline sequentially |
| `add_cron_schedule` | name, expression, brand, category, count, platform, mode | Add a cron schedule |
| `list_cron_schedules` | platform, mode | List cron schedules |
| `remove_cron_schedule` | name | Remove a cron schedule |
| `get_cron_health` | — | Cron config health |
| `test_cron_schedule` | expression, count | Validate cron expression |
| `search_assets` | query, brand, limit, type, tags, lang, stage | Keyword + semantic asset search |
| `list_brands` | — | List configured brands |
| `add_brand` | name, industry, target_audience, aliases, blocked_words, brand_identity, tone_guidelines, cta_principles | Create a brand profile |
| `get_config` | key | Merged config, secrets redacted |
| `init_config` | project_dir | Init `.automedia/` + default config |
| `configure_llm` | provider, model, api_key | Configure LLM provider |
| `onboard` | brand_name, llm_provider, llm_key, base_url | One-step onboarding |
| `get_redlines` | — | List red-line constraints |
| `cancel_pipeline` | project_id | Cancel a running pipeline |
| `pause_pipeline` | project_id | Pause a running pipeline |
| `resume_pipeline` | project_id | Resume a paused pipeline |
| `retry_gate` | project_id, gate_name | Mark a gate for retry |
| `skip_gate` | project_id, gate_name | Mark a gate for skipping |
| `review_decision` | project_id, gate_name, action, reason, show_diff | Approve/reject a pipeline paused at H0 (live HITL; same-process only) |
| `health_engine` | — | Engine dependency health |
| `update_engine_config` | modality, setting, value | Update engine config |
| `help_mcp` | — | Categorized tool listing |
| `list_overridable_templates` | — | List overridable prompt templates + override status |
| `list_workflows` | — | List configured workflows from workflows.yaml |
| `approve_gate` | project_id, gate_name, modifications | Approve a paused gate in director mode (HITL) |
| `reject_gate` | project_id, gate_name, reason | Reject a paused gate (triggers failure handling) |
| `get_pending_approvals` | project_id | List gates awaiting human approval in director mode |
| `list_validation_scenarios` | — | List validation scenario library |
| `run_validation_scenario` | scenario_name, runs_root, save, context | Run one validation scenario |
| `run_validation_suite` | scenarios_dir, runs_root, save, context | Run the whole validation library; persist one suite record |
| `get_validation_report` | run_dir, runs_root | Read a persisted run record |
| `validation_coverage_audit` | — | Static coverage audit |
| `validation_matrix` | — | Validation matrix render |

## CLI Commands Quick Reference (21 commands)

> Moved here from AGENTS.md §10 (2026-11-08, ops(A1)).

| Command | Description |
|---------|-------------|
| `automedia run` | Run full production pipeline |
| `automedia pool` | Topic pool management (list, add, prune, attach-brief) |
| `automedia projects` | List and manage projects |
| `automedia distribute` | Distribute to platforms (D-gates: --platforms, --all, --dry-run) |
| `automedia effects` | Content analytics stats |
| `automedia adapter` | Platform adapter management |
| `automedia cron` | Execute scheduled cron jobs |
| `automedia account` | Account management (connect, add, login-capture, rotate, list, health, disconnect, remove) |
| `automedia archive` | Archive a project (Red Line 8: --force unless published) |
| `automedia demo` / `ui` | Credential-free sample run (fake LLM + local images, isolated sandbox); minimal local web UI (loopback only) |
| `automedia init` | Initialize configuration |
| `automedia doctor` | Check dependencies and environment health |
| `automedia omni` | Omni Triad operations (start, start-all, ingest, localize, format-output) |
| `automedia hitl` | Human-in-the-loop review operations |
| `automedia onboard` | Onboarding wizard |
| `automedia mcp` | MCP server management |
| `automedia history` | Pipeline execution history |
| `automedia pipeline` | Pipeline DAG export and state inspection (export-dag, state) |
| `automedia rollback` | Archive project, revert to draft |
| `automedia validate` | Validation suite (list, run, report, diff, coverage, matrix, sign) |


## Agent Governance: Roles

Moved from `AGENTS.md` §0 (2026-12-25 接入面减薄). `AGENTS.md` keeps the safety
clause, the conflict priority and the "read your contract first" rule; the full
role matrix lives here.

| Assigned role | Contract (single source of truth) | Read order (strict sequence) | Fixed return format | Never touch |
|---|---|---|---|---|
| Coder | `.agents/roles/coder.md` | root AGENTS.md §0 → nearest directory AGENTS.md → constitution → contract → assigned issue spec | 4-section PR description | main direct push, CI gates, roles/, constitution, expectations, secrets, new deps |
| Maintainer | `.agents/roles/maintainer.md` | root AGENTS.md §0 → constitution → contract → `docs/dev/DEBT.md` | verdict + basis + follow-up | landing code directly, changing API semantics, overriding Tester, bypassing PR |
| Tester | `.agents/roles/tester.md` | root AGENTS.md §0 → constitution → expectations INDEX → contract | fixed JSON verdict | product source, expectations, CI gates |
| User | `.agents/roles/user.md` | `docs/user/` → contract | issue four-section report | any repo write |
| Unclear / conflicting | — | — | `ESCALATE: <reason>` | stop all actions |

**Conflict priority (tiebreaker):** direct Owner instruction > role contract
(`.agents/roles/*.md`) > nearest directory `AGENTS.md` > `AGENTS.md` defaults —
the safety clause outranks everything. The 2nd/3rd ordering is a repo-local
convention (official agents.md behavior is "closest file wins; user prompt
overrides everything"). Hard boundaries are enforced by CI/rulesets, not prose.

**Self-drive (any agent/harness, any machine):** before any work run
`python3 scripts/agent/autonomy.py gate` — lease > clock; **exit 3 = not your
turn, stop** (not an error). The same script lists claimable items, claims one
(writes `status:claimed` + `owner:*` + a claim comment) and reports what this
machine is missing. Contract, blocker classes (E1–E6), harness-side checklist
and the DoD matrix reading: [autonomy.md](autonomy.md) (goals: [goals.md](goals.md)).

**Naming disambiguation:** the product pipeline gates are G0–G6 / D1–D7 / P1–P4.
The repo-governance SOP (`.agents/audit/`) uses its own separate governance
G0–G4 / D1–D8 / P0–P5 numbering — the two systems are unrelated.

## Cross-repo boundary

AutoInfo, the three Omni_* modules, and e2e-test-suite are **separate product
lines this repo does not own** — not modules, not fixtures, not dependencies.

- Do not modify those repos: no edits, no branches, no commits, no
  `git checkout/fetch/merge/push` inside their work trees.
- Do not open PRs or issues in their trackers; their issues/PRs/backlogs are
  never work items here — **even when a file in this repo mentions them**.
- Do not "fix it in passing" because a script here calls their CLI. A defect
  observed there belongs to them: file an issue **in this repo** naming the
  owning repo + evidence (file:line, command, output).
- A mention of another repo in this tree is **a reference, never scope**.

## Key Architecture Decisions

Moved from `AGENTS.md` §4 (2026-12-25 接入面减薄).

- **Gate Engine:** ordered gates with `failure_mode`: `"stop"` halts the pipeline, `"rewrite"` retries. Preset order: pre-gate → CW → G0-G3 → G6 → V0-V7 → H0 (G4/G5 and L1-L4 stay registered but are in no preset; L1-L4 run via their lifecycle commands). Nine modes (`auto`, `text_only`, `text_with_cover`, `video_only`, `qa_only`, `image-carousel`, `social-thread`, `short-video`, `repurpose`) select gate subsets; D-gates (D1-D7) run standalone via CLI/MCP, P-gates (P1-P4) end repurpose. See `automedia/pipelines/gate_plan.py`.
- **6-Layer Configuration:** built-in `defaults.yaml` → project `.automedia/` → user `~/.automedia/` → override rules → override prompts → `AUTOMEDIA_*` env vars + explicit overrides. See `automedia/core/config_loader.py`.
- **GateHook Observer Protocol:** readonly observers; never mutate or skip gates. Lifecycle: `before_gate()`, `after_gate()`, `on_gate_failed()`; each returns `None`. See `automedia/hooks/protocol.py`.
- **MD5 Tracking:** gates write product checksums to `pipeline_md5.json` in the project dir. See `automedia/core/md5_tracker.py`.
- **External Scheduling:** no built-in scheduler; external crond calls `automedia cron run --due` (dispatches every schedule entry due now; `automedia cron run <job>` remains the explicit single-job path). See `automedia/cron/`.
- **Three-Entry-Point Design:** CLI, MCP, and SDK all delegate to `run_full_pipeline()`; MCP also exposes Omni triad tools (extract, translate, convert).
- **Gate Auto-Registration:** `BaseGate` subclasses auto-register in the global `GateRegistry` singleton via `__init_subclass__`.
- **Gate order — one authority:** `pipelines/gate_plan.py` (`MODE_GATE_NAMES`, 9 modes) declares the ordered gate list every mode executes. `pipelines/dag.py` (`AUTO_GATE_DAG`, 18 nodes) describes the dependency EDGES among the same gates and powers topological/downstream/state queries; a test pins the DAG's topological order to the plan for every mode. `runner._MODE_MAP` is that same plan object, re-exported.

## Project Overview numbers (moved from AGENTS.md §1)

- **Size:** 68,000+ LOC across 260+ Python files (`src/automedia/` core) · 165,000+ LOC across 600+ Python files (repo, `.py` only, git-tracked) · 1,000+ git-tracked files (as-of 2026-10-24; `scripts/check-doc-consistency.py` derives and gates these)
- **Key Dependencies:** typer (CLI), mcp (Python SDK), Pydantic 2.x, PyYAML, tenacity, Pillow
- **Windows prerequisites:** the per-platform install table lives in README only — Python 3.11+ Windows row is `winget install Python.Python.3.11` (README.md:138); deliberately not duplicated (single source, avoid drift).
