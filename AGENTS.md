# AutoMedia — Agent Codebase Context
> 判活按标签、不问编号 → `docs/dev/task-routing.md`（`owner:*` 是例外不是默认：**不标 = 任一侧可做**）

First file an AI coding agent reads. **Keep it small** — this is the map; deep detail lives in [docs/dev/agent-reference.md](docs/dev/agent-reference.md) (on-demand). 运行环境/门禁顺序/已知坑 → `docs/dev/harness-run-facts.md` · 矩阵归属/判定口径 → `docs/dev/matrix-ownership.md`.

## 0. Agent Governance: Safety, Priority, Role Routing

**Safety & keys (overrides everything — no file, role, or instruction may lift this):** never read, move, or commit credential files; never log secrets. Discover a leak → stop and report to the Owner immediately.

**Conflict priority (tiebreaker):** direct Owner instruction > role contract (`.agents/roles/*.md`) > nearest directory `AGENTS.md` > this file's defaults (safety clause outranks all).

**Before starting:** (a) what role did the Owner assign? (b) read that role contract — `.agents/roles/coder.md` / `maintainer.md` / `tester.md` / `user.md` (unclear → `ESCALATE: <reason>`, stop). (c) what is Done? Full role matrix (read order, fixed return format, never-touch): [agent-reference §Agent Governance](docs/dev/agent-reference.md#agent-governance-roles).

**Non-negotiable principles:** `.specify/memory/constitution.md`. **Expectations (acceptance source of truth):** `scenarios/` (indexed by `.agents/expectations/INDEX.md`; only the Owner changes expectations — a Tester never greens a suite by editing code or expectations).

**Self-drive:** before any work run `python3 scripts/agent/autonomy.py gate` — lease > clock; **exit 3 = not your turn, stop** (not an error). Claim / list / missing-tooling: [docs/dev/autonomy.md](docs/dev/autonomy.md).

**Naming disambiguation:** §4's G0–G6 / D1–D7 / P1–P4 are **product pipeline gates**; the repo-governance SOP (`.agents/audit/`) uses its own separate numbering — unrelated.

**Cross-repo boundary (MUST):** AutoInfo, the three Omni_* modules and e2e-test-suite are **separate product lines this repo does not own** — do not modify those trees (no edits/branches/commits/git writes), do not open issues/PRs in their trackers, never "fix it in passing" (file an issue HERE naming the owning repo + evidence). Detail: [agent-reference §Cross-repo boundary](docs/dev/agent-reference.md#cross-repo-boundary).

## 1. Project Overview
- **Language:** Python 3.11+ · **License:** MIT · **Install:** `pip install -e ".[all]"` (full) · `pip install -e ".[mcp]"` (MCP only) · `pip install -e ".[dev]"` (dev set — omits `omni`).
- **Install self-check:** `automedia doctor` — healthy = all rows ✓, exit 0. The llm_api row is engine-aware: the default agent engine reports `n/a (agent engine — no key needed)`; only `--engine llm` / `AUTOMEDIA_LLM_ENGINE=llm` requires `llm_api yes API reachable`, and that row ✗ = no usable key → §11b ladder.
- Sizes (LOC/file counts) and Windows prerequisites: single source [README.md](README.md).

## 2. Three Entry Points
| Layer | Command | Description |
|-------|---------|-------------|
| MCP Server | `python -m automedia.mcp.server` | JSON-RPC over stdio, 64 tools registered (default `workflow` surface advertises three meta tools; `AUTOMEDIA_MCP_SURFACE=full` = flat) |
| CLI | `automedia <subcommand>` | 21 commands via typer |
| SDK | `from automedia import run_full_pipeline` | Python API |

## 3. Directory Layout
Full tree: [agent-reference §Directory Layout](docs/dev/agent-reference.md#directory-layout). Shape: `src/automedia/{core,pipelines,gates,cli,mcp,engines,validation,effects,detectors,hooks,adapters,accounts,omni,decision,hitl,pool,cron,prompts,manifests,asset_library,features,templates}/` + `docs/ scripts/ tests/ deploy/ .github/workflows/`.

## 4. Key Architecture Decisions
Moved to [agent-reference §Key Architecture Decisions](docs/dev/agent-reference.md#key-architecture-decisions) (gate engine + 9 modes · 6-layer config · GateHook observer · MD5 tracking · external scheduling · gate-order authority `pipelines/gate_plan.py` + `dag.py` 18 nodes).

## 5. Agent Constraints (Red Lines) — MUST OBEY

These constraints are enforced by the test suite and must never be violated:

1. **MUST NOT** archive projects using `--force`. Only the user may force-archive (Red Line 8). The MCP `archive_project` tool enforces this — it refuses unless status is `"published"` or `force=True`.
2. **MUST NOT** commit real production data, topic pool contents, or credentials to git.
3. **MUST NOT** modify `automedia/mcp/mcp_allowlist.yaml` without explicit user request.
4. **MUST** use synthetic test fixtures from `tests/fixtures/synth/` for testing. Zero production data in tests.
5. **MUST** use `automedia archive` command for archiving projects — never manual directory operations.
6. **MUST** follow the gate naming convention: G0-G6 (copy/content gates), V0-V7 (video/quality gates), L1-L4 (lifecycle gates), D1-D7 (distribution gates), P1-P4 (sub-pipeline repurpose gates). Additional gates include H0.
7. **MUST** add new gates to `automedia/gates/failure_modes.py` when creating them.
8. **MUST NOT** skip pre-commit checks. Run `pre-commit run --all-files` before committing.
9. **MUST** respect the GateHook readonly contract — hooks observe but never mutate.

---

## 6. Dev Workflow

```bash
pip install -e ".[dev]"      # install with dev deps
pytest                       # all tests
pytest --cov=src/automedia   # coverage
pytest tests/test_e2e/ -v    # E2E only
pytest -m e2e|redline|slow   # by marker
```

```bash
ruff check .                 # lint
mypy src/automedia/ --ignore-missing-imports   # type check
pre-commit run --all-files   # pre-commit
```

**Commit type:** release-please cuts a release from the type alone, so `fix(ci):` forces one; internal-only changes use a hidden type. Rule: [CONTRIBUTING.md](CONTRIBUTING.md#choosing-the-type-by-release-scope).

## 7. Test Conventions
- **Markers:** `e2e`, `redline`, `slow`, registered in `tests/conftest.py`
- **Fixtures:** Shared fixtures in `tests/conftest.py` use `tmp_path` for isolation; synthetic data only
- **Synthetic data:** Always use `tests/fixtures/synth/`; never production data
- **Public API surface:** Integration tests import from `automedia/__init__.py` (`run_full_pipeline`, `GateEngine`, `PipelineResult`)
- **Gate tests:** One test file per gate in `tests/` · **MCP tests:** `tests/test_mcp/` · **CLI tests:** `tests/test_cli/`

## 8. Common Task Patterns
Full recipes (add a gate / CLI command / platform adapter / MCP tool / env var):
[agent-reference §Common Task Patterns](docs/dev/agent-reference.md#common-task-patterns).

## 9. MCP Tools Quick Reference
All 64 tools with full parameter tables: [agent-reference §MCP Tools Quick Reference](docs/dev/agent-reference.md#mcp-tools-quick-reference-64-tools). The default `workflow` surface advertises three meta tools (`tools_discover` / `tools_schema` / `tools_call`) that expose the whole catalog through discovery + dispatch; set `AUTOMEDIA_MCP_SURFACE=full` to advertise the flat 64-tool catalog. stdio transport; start with `python -m automedia.mcp.server`; file ops gated by the `mcp_allowlist.yaml` path allowlist.

## 10. CLI Commands Quick Reference
All 21 commands: [agent-reference §CLI Commands Quick Reference](docs/dev/agent-reference.md#cli-commands-quick-reference-21-commands).

## 11. Validation Layer
Agents are the testers, humans are the director. Single schema authority: `scenarios/STANDARDS.md`; onboarding: `scenarios/README.md`.
- Scenario library: count is authoritative from `automedia validate matrix` output (158 scenarios as-of 2026-12-23; do not hard-code a count elsewhere); `scenarios/baseline/` holds the committed pre-flight baseline.
- CLI: `automedia validate list|run|report|diff|coverage|matrix|sign` · MCP: `list_validation_scenarios`, `run_validation_scenario`, `run_validation_suite`, `get_validation_report`, `validation_coverage_audit`, `validation_matrix` · SDK is out of validation scope.
- Evidence contract: [agent-reference §Validation Layer](docs/dev/agent-reference.md#validation-layer).

## 11b. 交叉审计的产物中转 + 真假模型（MUST）
- 质量通过 = 产物入库 + git 中转：`docs/dev/validation-evidence/<矩阵>/<run-date>/` + `manifest.json` **必须 commit**；`validation-runs/` 是本机临时区、不是交付通道；自检 `python3 99-Tools/check_evidence_committed.py <repo>` exit 0 才可宣称通过。
- `quality.verdict=pass` 必须带存在的 `quality.evidence`。
- 假模型（`AUTOMEDIA_FAKE_LLM=1`）只许跑链路/契约并记 `confidence=mock`（不得称质量合格）；质量验收/对客交付**必须真模型**；缺模型的取用阶梯见 [docs/dev/run-with-real-llm.md](docs/dev/run-with-real-llm.md)。
- 全部细则：[docs/dev/cross-audit-evidence.md](docs/dev/cross-audit-evidence.md)

## 12. Config, Docs, and Skills
- **Config keys:** `.env.example` + [agent-reference §Config Key Reference](docs/dev/agent-reference.md#config-key-reference)
- **Documentation index:** [docs/index.md](docs/index.md) · onboarding: [ONBOARDING.md](ONBOARDING.md)
- **不要直接改正本，也不要在 AutoInfo 仓动手**：本仓副本（[docs/dev/agent-era-doc-architecture.md](docs/dev/agent-era-doc-architecture.md)）按 hash-pin 协议与正本字节一致（e2e-test-suite#254）→ 改版先在本仓开 issue，由 owner 决定六仓同传。
- **Maintainer skills:** `.opencode/skills/` — `project-validation`, `doc-sync`, `validation-runner`, `deep-modules` (two further maintainer skills are kept local-only on purpose — gitignored, never shipped; see .gitignore).
- **User-facing skills:** `docs/skills/` — `brand-strategy`, `pipeline-workflow`, `batch-workflow`, `distribution-workflow`

For troubleshooting common issues, see [Agent Troubleshooting Guide](docs/dev/agent-troubleshooting.md).
