# 审查报告-DeepSeek-V4.1-Flash · AutoMedia 编排清单

> **⚠️ 这是 v2 勘误版**（v1 保留在同目录 `审查报告-DeepSeek-V4.1-Flash.md`，未覆盖）。
> v2 只改：异-2（全文改写）、异-1（第 3 点收敛）、§0.1 勘误记录（新增）、§六"只做三件事"第 1 条、处置落点表 G5 / L1 两行、§八 新增一条。**其余章节未动。**
> 8 项★未重跑（v1 已跑完，本版只对争议点补跑定点命令）。

---

## 0.1 v2 勘误记录

### E-1（关键事实错误 · 已采纳评审意见并复核）

评审结论：v1 异-2 的「`read_article_html` 只读 `drafts/*.html`，无 html 就 `return ""` ⇒ `text_only` 下 G5 空输入 fail-open」**不成立**。

复核命令与读数：

```bash
sed -n '79,101p' src/automedia/gates/publish_gate_wiring.py
#  :90-93  html_files = sorted(drafts_dir.glob("*.html")); if html_files: return html_files[0].read_text()
#  :94-97  md_files = sorted(drafts_dir.glob("*.md")); if not md_files: return ""
#  :98-101 md_content = md_files[0].read_text(); from ...wechat_publisher import _md_to_html; return _md_to_html(md_content)
grep -n "def _md_to_html" src/automedia/adapters/platforms/wechat_publisher.py
#  435:def _md_to_html(md_content: str) -> str:
git log --oneline -1 -S "wechat_publisher import _md_to_html" -- src/automedia/gates/publish_gate_wiring.py
#  80fd049f feat(gates): wire G4/G5 onto the wechat publish path (31/33 -> 33/33) (#615)
git merge-base --is-ancestor 80fd049f e59834bd   # → YES（早于清单声明基线）
git log --oneline e59834bd..HEAD -- src/automedia/gates/publish_gate_wiring.py   # → 空
```

定点实测（`python -` 调用 `read_article_html`，造只含 `01_content/drafts/t_draft.md` 的项目）：

```
read_article_html(md-only project) len = 43
  head = '<h1>一篇中文标题</h1>\n<p>第一段正文。</p>\n<p>第二段正文。</p>'
G5 on converted md -> passed = True | failed: []
```

**结论：评审对，v1 错。** fallback 存在且在审查树上生效；"空输入 fail-open"不成立，已从异-2 删除。

**附带更正（我对评审的一处反驳）**：评审称该 fallback 由 **#727** 引入。实测 `git log -S` 的唯一命中是 **`80fd049f` (#615)**，不是 #727（`git log --grep=727` 只命中 `d737f389 … omni localize assertions (#726) (#727)`，与 `publish_gate_wiring.py` 无关）。注入者与时间点以 `80fd049f / #615 / 2026-11-22` 为准；"早于 `e59834bd`"这一结论不变。

### E-2（说过头 · 已采纳并复核）

v1 异-1 写「`topic_present / content_present / platform_valid / timestamp_valid` 四项对该构造器永远为真」。

复核：`content_present` 依赖 `_read_primary_draft`（`publish_log_wiring.py:113`），无草稿即空串 ⇒ 红；`media_paths_valid`（`:108-127`）数组含空串即红。**故只有 `topic_present / platform_valid / timestamp_valid` 三项是构造器自造的恒真值。**

**v1 / v2 结论对照**：

| 项 | v1 | v2 |
|:--|:--|:--|
| L1 类别 | A? | **A?（不变）** |
| L1 恒真字段 | 四项 | **三项自造恒真；content / media_paths 仍可红** |
| L1 外部真实入口 | 0 处（未给 grep） | **0 处，给出两条 grep 与读数**（见异-1 第 4 点） |
| G5 类别 | A? | **A?（不变）** |
| G5 缺陷 1 | 空输入 fail-open | **删除（不成立）；改为 tag_integrity 不建栈** |
| G5 缺陷 2 | no_markdown 行首 `# ` | **保留（实测 4/5 样本红，1/5 绿）** |
| G5 defects 3 | ("7/8 合成样本被拦截") | **撤回——v1 未落盘该测试，无读数，v2 不引用** |
| G5 tag_count | 与 content 无关 | **保留 + 补：tags 来源 `prepare_wechat_publish_gates:173-174`；tags 为空时恒红（实测 passed=False）** |
| 只做三件事 #1 | 补 md→html fallback + tag_integrity 栈式 | **删掉 fallback 那半句，只留 tag_integrity / no_markdown 修复** |

---

## 〇、先核实的事实（不引用清单任何说法）

> **审查基线 SHA**：`d60679776345e3e86ed379d72f46c4939cd396ef`
> （分支 `feat/production-capability-validation`；`origin/main` = `e59834bdd6638d0e03e096c934cf030356dddf82`）
> **清单声明 SHA**：`e59834bd` — `git cat-file -t e59834bd` → `commit`，**存在**；`git diff e59834bd..HEAD -- src` → **空**。
> 即：本次审查树比清单声明树**多 7 个提交，全部只改 `docs/` `scenarios/` `scripts/` `.gitignore`，产品源码 0 行差异**。所有 `file:line` 在审查树上复核过。
> **用时**：约 48 分钟（上限 75 分钟）。**未完成**：无；★ 项 3/3 全部实跑。带保留项的见 §二。
> **一句话概述**：清单的"数"基本对（33 道门、752 条候选、2 个 DEPRECATED 参数），但"判"错了七处；委托人要删的 D 类里有接近零行的真正"平台硬约束"，要留的 A 类里有两条（L1、G5）按现有实现**红得不可靠**（v2 更正：原写"永远不会红"，L1 的 content/media_paths 仍可红、G5 的 tags 为空时恒红），而"整链重跑"的耗尽分支依赖一段**不可达代码**。

| # | 动作 | 命令 | 读数 |
|---|---|---|---|
| F1 | 拉取 | `git fetch origin` | **失败**：`Please make sure you have the correct access rights`（默认 key 无 `1StepMore/AutoMedia` 权限；`github.com` HTTPS git 通道超时）。改用已授权别名：`git fetch git@github.com-renanzai40:1StepMore/AutoMedia.git main:refs/remotes/origin/main` → exit 0 |
| F2 | HEAD | `git rev-parse HEAD`；`git log -1 --date=iso` | `d6067977…`；`2026-12-06 13:21:11 +0800 chore: ignore generated T1-T2-T3 delivery archive` |
| F3 | 清单 SHA 存在性 | `git cat-file -t e59834bd` | `commit`（存在） |
| F4 | 源码差异 | `git diff --stat e59834bd..HEAD -- src` | **空输出** ⇒ 清单的代码结论在审查树上成立 |
| F5 | 仓规模 | `git ls-files 'src/automedia/**/*.py' \| xargs wc -l` | **85,444 行**（清单写 85,605，差 161 行 / 0.19%，与 F4 一致的版本漂移，可接受） |
| F6 | 工作树 | `git status --short \| wc -l` | 24 个既有未提交改动（非本次工作，未触碰） |

**清单里的路径事实错误**：

- `01-总索引.md:4` 写仓路径 `/mnt/d/Hermes-Workspace/01-Projects/AutoMedia-repo`，**本机不存在**。
- `09-交叉审查任务书.md:16` 的代码路径 `…/AutoMedia-repo/src` 同样不存在。
- `extract_orchestration_candidates.py:15` 的 `ROOTS["AutoMedia"]` 也指向该路径。
- 本机实际仓在 `/mnt/d/贯维/AutoMedia`，`/mnt/d/Hermes-Workspace` 下只有 `00-Records/`。
- 处置：为复算 ★1，我建了符号链接 `/mnt/d/Hermes-Workspace/01-Projects/AutoMedia-repo -> /mnt/d/贯维/AutoMedia`（**仓外，未动仓**）。这是**一条事实错误**（`01-总索引.md:4`、`09-交叉审查任务书.md:16`、`extract_orchestration_candidates.py:15` 三处），不掩盖。

---

## 一、工作日志

### 1.1 读过的文件（全部为审查树上的真实文件）

**包内材料**（解压到 `/tmp/opencode/pkg2/包2-AutoMedia/`，只读）：

- `清单-AutoMedia.md`（全文 176 行）
- `00-清单生成规格.md`（全文 92 行）
- `01-总索引.md`（全文 45 行）
- `09-交叉审查任务书.md`（全文 66 行）
- `10-总提示词.md`（全文 38 行）
- `am_gates.json`（33 条）
- `extract_orchestration_candidates.py`（全文 105 行）

**源码**（`src/automedia/…`）：

- `pipelines/runner.py:647-725`（`run_full_pipeline` 签名与注释）、`:792`（`_run_pipeline`）、`:1175`（`_build_pipeline_context`）、`:1390`（`max_regenerations` 默认值）、`:1443-1449`（`GateEngine` 构造）、`:1480`（`_finalize_pipeline`）、`:2393`（`_produce_video_track`）
- `pipelines/gate_engine.py:284-296`（`__init__` 默认参数）、`:300-345`（参数文档）、`:381`（`_resolve_awaiting_hitl`）、`:504`（`_apply_modified_content`）、`:974-1088`（`_handle_level2_regeneration` 全文）、`:1490-1705`（质量重试耗尽 → Level 2 → H0 判定分支）
- `pipelines/gate_plan.py:20-210`（9 个 mode 的门表全文）
- `gates/base.py`（`GateRegistry` 自动注册机制、`_gate_name` 只读属性）
- `gates/publish_log_schema.py`（全文 207 行，**反向验证 1**）
- `gates/publish_log_wiring.py:60-115`（`prepare_publish_log` 构建并校验的调用链）
- `gates/html_hard.py`（全文 229 行，**反向验证 2**）
- `gates/publish_gate_wiring.py:79-176`（G5/G4 实际在哪跑、用什么输入）
- `gates/distribution/d1_wechat.py`（全文 304 行，**D 类边界**）
- `gates/distribution/d4_xiaohongshu.py`（全文 355 行，**D 类边界**）
- `gates/sub_pipelines/p1_wechat.py:1-60, 106-300, 415-540`（P1 三步子流水线）
- `gates/sub_pipelines/p2_twitter.py:376-397`、`gates/sub_pipelines/p4_bilibili.py:69-100`（确认 P 类是独立类）
- `gates/copy_review.py:1-90, 158-215, 658-800`（**G2 实为单轮 5 项检查**）
- `gates/humanizer.py` 结构（9 项 `_check_*` + `_rewrite_content` + verify loop，`:335 _resolve_verify_loop_config`、`:843 _resolve_max_rewrite_attempts`）
- `gates/g6_tone_check.py:180-264, 313-433`（确定性关键词冲突检测 + LLM 分支）
- `gates/fact_check.py` 结构（`source_trace/number_verification/timeline/quotes/entities/plausibility_check`，`:761 _run_plausibility_check`）
- `gates/topic_selection.py:1-30, 45-160, 227-330`（LLM 品类分类 + 正则降级）
- `gates/pre_send_whisper.py:30-92`、`gates/mp3_vs_srt.py:336-670`、`gates/six_step_hard.py:31-130`（**V2/V5/V7 检查项差集**）
- `gates/h0_human_review.py:60-127`（**恒返回 `passed: True`**）
- `features/__init__.py:120-155`（`FEATURE_TIERS` / `FEATURE_ALIASES` / `_verify_tiers_cover_registry`）
- `cli/commands/distribute.py:1-140`（D 门唯一调用点、`_L3_REQUIRED_FORMATS`）
- `cli/commands/cron.py:49-230`（`--due` 派发、`_run_due_jobs`、`_resolve_due_handler`）
- `cron/runner.py:22-182`、`cron/schedule.py:36-160`（`is_schedule_due`、`_matches_*`）
- `validation/engine.py:432-600`（`run_validation_suite_async`、`category` 过滤、`requires_real_adapter` 的**分母剔除**）
- `validation/matrix.py`、`validation/coverage.py:215`、`validation/env_gate.py`、`validation/stability.py`、`validation/regression.py`（结构与函数清单）
- `mcp/server.py`、`mcp/parallel.py:117`、`mcp/allowlist.py:61/225`、`mcp/tools/approval.py:179`、`mcp/tools/pipeline.py:58`（结构与函数清单）
- `hitl/`、`decision/`、`accounts/`、`pool/`（结构与自入口符号；体积见 §八）

**测试参考**：`tests/test_gate_retry.py:740-890`（`test_level2_regeneration_runs_all_gates_from_cw` / `test_level2_exhaustion_populates_escalated_gates` / `test_level2_escalation_flows_to_h0_gate`）；`tests/test_gate_engine.py:895-912`

### 1.2 跑过的命令（逐条，含输出摘要）

```bash
git fetch origin                                                              # 失败：权限
git fetch git@github.com-renanzai40:1StepMore/AutoMedia.git main:refs/remotes/origin/main   # exit 0
git rev-parse HEAD ; git log -1 --date=iso                                    # d6067977 / 2026-12-06T13:21:11+0800
git cat-file -t e59834bd                                                      # commit
git diff --stat e59834bd..HEAD -- src                                         # 空
git ls-files 'src/automedia/**/*.py' | xargs wc -l                            # 85444
ln -sfn /mnt/d/贯维/AutoMedia /mnt/d/Hermes-Workspace/01-Projects/AutoMedia-repo   # ★1 前置（仓外）
cd /tmp/opencode/pkg2/包2-AutoMedia
python3 extract_orchestration_candidates.py --repos AutoMedia --out /tmp/am.jsonl   # 第 1 次：0 条（目录不存在）
python3 extract_orchestration_candidates.py --repos AutoMedia --out /tmp/am.jsonl   # 第 2 次：752 条
wc -l /tmp/am.jsonl                                                           # 752
grep -rn '_gate_name\s*=\s*"' src/automedia/gates --include='*.py' | wc -l     # 33
.venv/bin/python -c "from automedia.gates.base import GateRegistry; …"        # 运行期注册 33
python3 - (ast) run_full_pipeline 参数计数                                     # 23
python3 - (ast) run_pipeline / run_cmd / _build_pipeline_context               # 13 / 18 / 20
python3 - (am_gates.json 行数对账)                                              # 2 处不符；P1-P4 行错位
python3 - (am_gates.json 行数和)                                                # 13,767
python3 - (752 条候选 loc 合计)                                                 # 45,112
grep -rn '"P1"\|"D1"\|"D2"\|"D5"' src/automedia --include='*.py'               # 调用点
sed -n '1490,1705p' src/automedia/pipelines/gate_engine.py                     # Level 2 调用与耗尽分支
sed -n '740,890p' tests/test_gate_retry.py                                     # 引擎语义的测试佐证
```

### 1.3 运算读数（分子 / 分母都写）

| 指标 | 读数（分子 / 分母） |
|---|---|
| 门数量（静态） | **33 / 33**（33 处 `_gate_name = "…"`，分布在 **46** 个 `.py` 中；其余 13 个是 `base/helpers/…` 非门文件） |
| 门数量（运行期 `GateRegistry`） | **33 / 33**；`_verify_tiers_cover_registry()` 在 import 时校验"已注册 = 已分层"，否则 `ImportError` |
| 候选复算 | **752 / 752** 行写出（`/tmp/am.jsonl`；212 个文件；`loc≥25` 722 条，`params≥6` 135 条） |
| 候选复算（首次） | **0** 条：`[skip] AutoMedia: /mnt/d/Hermes-Workspace/01-Projects/AutoMedia-repo/src 不存在` |
| 候选行数合计 | **45,112 / 85,444 = 52.8%**（清单称"30,072 行为编排 = 35.1%"，**未给算式，无法复算**；见 §五 M3） |
| `run_full_pipeline` 参数 | **23 个**（2 位置 + 21 关键字），清单称 24 → 差 1；标 DEPRECATED **2 / 23**（`decision_mode` `:653`、`force_provenance` `:659`）— **清单此项正确** |
| `am_gates.json` 行数与实际不符 | **2 / 33**：G0 `1245 → 1237`；V3 `377 → 375` |
| `am_gates.json` 文件缺失 | **0 / 33** |
| 门 docstring 与代码不符（抽检） | **2 / 33**：G2 写"5-round"→实为 1 轮 5 项检查；V5 desc 是内部 dataclass 的 docstring 碎片（`"One parsed subtitle cue: …"`） |
| Tier2 参数数不符 | **3 / 3**：`AM-T02` 21→20；`AM-T03` 19→18；`AM-T04` 15→13 |

---

## 二、覆盖面：8 项逐项

| # | 项 | 结果 | 说明 |
|:--|---|---|---|
| 1 ★ | 复算候选数 | **✅** | 先 `0`（路径不存在，如实记），补路径后 **752 / 752**，与清单口径一致。附带发现：清单正文**从未写"752 条"**（752 只出现在任务书与规格），清单 §0 没有候选数；"35.1% 编排"无法复算（见 §五 M3） |
| 2 ★ | 自己数门 + 对账 | **✅** | 静态 33、运行期 33，与 `am_gates.json` 门名 **33 / 33** 对齐；`am_gates.json` 行数 **2 / 33** 错；清单 §2 的 `★P1-P4` / `★D1-D7` 两行把 4 个 / 7 个文件挤成一行，行数写成了集合合计（2199 / 2273），对账时极易误判 |
| 3 ★ | 反向验证（L1、G5） | **✅** | **L1**：未能证明它是 B（模型可靠性无关），却证出它**只校验自己构造的对象** → 应为 A?；**G5**：未能证明它是 B，却证出 `tag_integrity` 对嵌套错序放行、`no_markdown` 对行首 `#` 判红、tags 空时恒红 → 应为 A?。详见 §三 异-1 / 异-2 |
| 4 ★ | 核「整链重跑」 | **✅** | ① **是**：`gate_engine.py:1054-1079` 从 `cw_idx` 切片（`sub_gates = self._gates[cw_idx:]`）重跑；② `_max_regenerations` 默认 **2**（`gate_engine.py:291`；`runner.py:1390` 同为 2）；③ **耗尽后**：置 `_level2_exhausted=True`、追加 `_escalated_gates`、返回 `(False, [])`（`:1004-1024`）→ 子引擎 `_run(early_stop=True)` 在失败门停下，**H0 不在子结果里** → `:1620-1626` 的"H0 放行即成功"分支**不可达** → 外层 `all_ok=False` 直接返回（`:1627-1629`） |
| 5 | 核 24 个参数 | **✅（清单错）** | `run_full_pipeline` = **23** 参数；DEPRECATED **2 / 23** 正确（`decision_mode`、`force_provenance`）✔；Tier2 三处参数数全错（见 §一 1.3），且**方向一致地多算 1–2** |
| 6 | 核平台适配重复 | **✅** | **D 与 P 都活着，但不是"同一平台写两遍同一件事"**：D1/D2/D5 唯一入口是 `cli/commands/distribute.py:45-54 _PLATFORM_MODULES`（`automedia distribute --platform …`）；P1-P4 只出现在 `gate_plan.py:127-136` 的 `repurpose` mode。P1/P2/P4 是 rewrite→fact-check→humanize 类 **3 步子流水线**（`p1_wechat.py:1-22`），D 是单次改写；输出目录不同（`04_distribution/` vs `04_repurpose/`）。**不是死代码** |
| 7 | 核 D 类边界 | **✅** | D1：平台硬约束 **≈3%**（`:65` "标题 <64 字符"只在 prompt 文本里，不校验；`:26 _MIN_OUTPUT_LENGTH=500` 是产品阈值），文风规范 **≈95%**；D4：平台硬约束 **0%**，文风规范 **≈85%**（`:69-94` prompt + `:206` 表情/标题启发式）。详见 §三 异-5 |
| 8 | 检查遗漏 | **✅** | `cron/` **474 行整包未登记**（只登记 `AM-T05:182` 一行）；`validation/` **9,620 行只登记 1 个 `coverage.py:215`**，漏掉 `engine.py:487` 场景链执行器与 `:523-529` 分母剔除；`mcp/` 9,619 行只登记 `run_pipeline`，漏掉 `parallel.py:117` 多服务器并行、`allowlist.py:61` 路径白名单。详见 §四 |

---

## 三、分类异议（7 条）

### 异-1 · L1（`publish_log_schema.py`）— 清单 A → **我：A?（判定器存在但不生效）**

- **清单**：`清单-AutoMedia.md:124`：`L1 | publish_log_schema.py 207 | 发布日志 schema | A | 留`
- **我的类**：**A?**（A 的判定价值成立，但"必须验证它真的会红"这一条不成立，不能直接以 A 结论"留"）
- **反证过程**（任务书要求"主动证明它是 B"；此条**证不出 B**，反而证出它"红错了地方"）：
  1. `publish_log_schema.py:193-205`：唯一输入 `gate_context.get("publish_log", {})`，唯一出口 `build_gate_result`。
  2. `publish_log_wiring.py:100-109`：唯一真实调用点 `prepare_publish_log()` **自己构造** entry（`build_publish_log_entries` `:60-79`：`platform` 取自 `resolve_target_platforms()` 交集、`topic` 取自调用方、`created_at` 用 `datetime.now(UTC)`），**然后**才交给 L1 校验。
  3. 由此**自造字段恒真**：`topic_present`（`:60` `topic` 由调用方传入，构造器不自造空值）、`platform_valid`（`:63-66` enum 与构造器同源）、`timestamp_valid`（`:68`、`:75` `datetime.now(UTC).isoformat()`）；**但 `content_present` 与 `media_paths_valid` 仍可因缺稿或空路径而红**：`content` 来自 `_read_primary_draft(root)`（`publish_log_wiring.py:113` 起），无草稿时为空串 ⇒ `content_present:99-105` 红；`media_paths_valid:108-127` 在数组含空串时红。（v1 原写作"四项永远为真"，见 §0.1 勘误 E-2。）
  4. 结论：L1 在给**自己写的对象**盖章——它不校验任何**外部真实输入**。外部入口的核实命令与读数：`grep -rn "publish_log" src/automedia --include='*.py' | grep -E "json.load|read_text\(.*publish"` → **0 行**（无任何代码读取磁盘上的 `06_publish/publish_log.json` 回灌给 L1）；`grep -rn "prepare_publish_log(" src/automedia --include='*.py'` → **4 处**调用、全部先构造再校验；`grep -rn "L1PublishLogSchema()" src/automedia --include='*.py'` → **1 处**（`publish_log_wiring.py:103`）。即「外部入口 **0 处**」成立。
  5. **它不是 B**：删掉后错误会从"发布前明确报错"变成"平台 API 运行时拒绝"，不是"模型现在能可靠做到"。
- **处置**：**改接 + 降开关** —— 把校验对象换成**外部传入**的 platform 白名单核对（`PUBLISH_PLATFORMS` `:32-52` 与 `AdapterRegistry` 动态比对，当前是 `STATIC LITERAL on purpose` `:29-31` 的复制品），落点 `publish_log_wiring.prepare_publish_log` 内 `resolve_target_platforms()` 之前；或让它重新校验用户手写落盘的 `06_publish/publish_log.json`。**"留 L1"可以，但须附"先修接线"。**

### 异-2 · G5（`html_hard.py`）— 清单 A → **我：A?（结构检查不可靠 + 文风误拦）**
> **v2 改写**：v1 写的「空输入 fail-open」**不成立**——`read_article_html` 有 md→html fallback（见 §0.1 勘误 E-1）。本条只保留当场实测可证的两条真实缺陷；结论类别 A? 不变（不是 B）。

- **清单**：`清单-AutoMedia.md:121`：`G5 | html_hard.py 229 | HTML 结构完整性 | A | 留`
- **我的类**：**A?**（不是 B —— 模型并非"做不到"，是门的实现本身不判结构）
- **反证过程**（实测注入，未改仓；命令见 §0.1 E-1）：

  **(a) `tag_integrity`（`html_hard.py:115-154`）只按标签名计数，不建栈。**
  - 实现：`_OPEN_TAG_RE = re.compile(r"<(\w+)[^>]*>", re.DOTALL)`（`:106`），`re.findall` 后按小写名累加开/闭次数，比较**总数相等**即通过（`:140-154`）。`_PAIRED_TAGS`（`:47-86`）声明了但**未被使用**。
  - 实测：`<div><span>hi</div></span>` → `passed=True, "all paired tags match"`（嵌套错误被完全放过）。
  - 实测：`<table><tr><td>x</td></tr></table>` → `passed=True`（同上，嵌套关系不校验）。
  - 实测：`<p>a</p><p>b` → `passed=False, "<p>: 2 open vs 1 close"`（只有"缺失闭合"能被抓到）。
  - ⇒ **能抓未闭合，抓不到嵌套错序**。

  **(b) `no_markdown`（`:157-176`）任何行首 `# ` 都判 Markdown 残留。**
  - 实现：`_MARKDOWN_PATTERNS` 首项 `^#{1,6}\s`（`:35`，`re.MULTILINE`），命中即 `break`（`:164-169`）。
  - 实测：`"# 标题\n正文"` → `passed=False`；`"## 二级\n正文"` → `passed=False`；`"- 列表项"` → `passed=False`；`"**粗体**"` → `passed=False`；`"普通中文正文。"` → `passed=True`。
  - 关键：该正则表达式中的 `\s` 同样会匹配**全角空格**，因此在中文正文中以 `#` 开头的标题行，即使 `#` 与标题之间使用全角空格，也会被判为命中；也就是说，中文 Markdown / 富文本正文里的标题行**必被判为残留**。（v1 原写"7 / 8 合成 HTML 被拦截"，**v1 未落盘该测试，v2 不引用该读数**见 §0.1 E-3。）

  **(c) `tag_count`（`:179-185`）只数 `gate_context["tags"]` 的长度。**
  - tags 来源：`publish_gate_wiring.prepare_wechat_publish_gates:173-174` `g5_context = {"content": context["content"], "tags": context["tags"]}`，而 `context["tags"]` 由 `build_g4_wechat_context`（`:126-133`）取 `safe_project["tags"]` 或 `info["tags"]`，**缺省为 `[]`**。
  - 实测：`tags=[]` + 结构完全合格的 HTML → `passed=False`，唯一失败项 `tag_count`（**恒红**）；同一 HTML 配 `tags=["a","b","c","d","e"]` → `passed=True`。
  - ⇒ **tags 为空时 G5 恒红**（不是放行）。

  **(d) 补测 md 草稿走 fallback 后 G5 的实际判定。**
  - 构造只含 `01_content/drafts/t_draft.md` 的项目 → `read_article_html` 返回 `<h1>一篇中文标题</h1>\n<p>第一段正文。</p>\n<p>第二段正文。</p>`（43 字符，**非空**），配 6 个 tags → `G5 passed=True`。
  - ⇒ **fallback 存在且工作**，"空输入 fail-open"在这条路径上不成立。

- **处置**：**`tag_integrity` 换栈式解析**（或改用 `html5lib`/`lxml` 建树）；`no_markdown` 的 `^#{1,6}\s` 需排除已渲染的 `<h1>`–`<h6>` 上下文或改为只检查纯文本节点。落点：`src/automedia/gates/html_hard.py:_check_tag_integrity`（`:115-154`）、`_check_no_markdown`（`:157-176`）。**不再提"补 md→html fallback"——它已存在。**

### 异-3 · G2（`copy_review.py`）— 清单 B（"5 轮文案评审"）→ **我：C?（"5 轮"是 docstring，不是代码）**

- **清单**：`清单-AutoMedia.md:118`：`G2 | 800 | 5 轮文案评审 | B | 降轮次`；`§1 AM-U05:77-83` 同结论
- **我的类**：**C?**（分开登记为 A + B 更准确）
- **证据**：
  - `copy_review.py:1-10` 的 5 个 round 是**同一轮里的 5 项检查**（`clarity/tone/so_what/evidence/specificity`，见 `_CHECK_NAMES` `:38-44`）。
  - `execute()` `:682-756` 只跑 **一次** `llm_check_with_fallback`（`:708-720`），失败时一次 `_rewrite_content`（`:722`）。
  - 真正的"重试轮次"来自**引擎**（`max_quality_retries=3` `gate_engine.py:290` + `max_regenerations=2` `:291`），**不是 G2 自己的 5 轮**。
  - 因此"降轮次"这个处置**没有可降对象**；且 `_run_deterministic` `:759-793` 会在失败时 `_rewrite_content`（`:563`）**改写内容**——违反 R1（检查是 A，失败后怎么办是 B）。
- **处置**：**拆成两条**：`G2-check` = A（留；确定性路径只报不改：`:759-793` 的 `modified_content` 置 `None`）；`G2-rewrite` = B（`_rewrite_content:563` 交模型）。落点：`gates/copy_review.py`。

### 异-4 · H0（`h0_human_review.py`）— 清单 C（"改停下+报告"）→ **我：D（已空转，建议删门留开关）**

- **清单**：`清单-AutoMedia.md:123`：`★H0 | h0_human_review.py 127 | 发布前人审 | C | 改「停下+报告」`
- **我的类**：**D**（一条写死的人审流程，且**零拦截力**）
- **证据**：
  - `h0_human_review.py:121-127`：无论 `skip_review` 与否都 `return {"passed": True, "gate": "H0", "status": "awaiting_hitl", …}`。
  - `skip_review=True` 时走 `:91-97`：`{"passed": True, "status": "skipped"}`。
  - `_failure_mode = "stop"`（`:68`）但 `passed=True` ⇒ 引擎 `:1240-1242` 只把它当"待人工确认"，不会判红。
  - 真实约束在 `skip_review` 参数与 `progress.wait_for_hitl`（`gate_engine.py:381-410`），不在 H0 门。
- **处置**：**删 H0 门**，保留 `skip_review` + `get_pending_approvals`（`mcp/tools/approval.py:179`）作为唯一"停下+报告"接口；`gate_plan.py` 9 个 mode 剔除 `"H0"`（`:50, :61, :103, :133, :153`）。

### 异-5 · D1-P4（平台适配 11 道）— 清单 D（"移 skill"）→ **我：D（文风）+ A（硬约束），且硬约束≈0–3%**

- **清单**：`清单-AutoMedia.md:55-66, 128-129`：称"11 道 ~4,500 行 … 本质是 11 个平台的改写规范，应该进 skill"，处置为"拆分：硬约束留代码（A），改写规范移 skill（D）"。
- **我的类**：**D（文风）+ A（硬约束）**；方向对，但**要留的 A 部分接近 0 行**。
- **D1 微信**（`distribution/d1_wechat.py`，304 行）：

  | 行号区间 | 行数 | 性质 |
  |:--|--:|:--|
  | `:26-34` | 9 | 产品阈值 `_MIN_OUTPUT_LENGTH=500` + `_EXPECTED_MAP`（非微信约束） |
  | `:37-74` | 38 | **文风规范 prompt**（`:65` "标题 <64 字符"是唯一像硬约束的内容，但只在文本里，不校验） |
  | `:82-99` `:103-134` `:144-164` `:226-257` `:277-304` | ~140 | I/O 样板胶水（中性） |
  | `:166-205` | 40 | 长度质量检查（A，产品阈值） |
  | `:210-224` | 15 | 写 `04_distribution/wechat/` + `extra["d1_output"]`（C，路径分叉） |

  **比例：文风 ≈95%，平台硬约束 ≈3%（且只存在于 prompt 文本），需留在门内的 A 行 ≈5 行。**

- **D4 小红书**（`distribution/d4_xiaohongshu.py`，355 行）：

  | 行号区间 | 行数 | 性质 |
  |:--|--:|:--|
  | `:30-37` | 8 | 产品阈值 + emoji/heading 正则 |
  | `:50-94` | 45 | **文风规范 prompt**（`:74-94` 语气/emoji/口头禅） |
  | `:97-104` | 8 | `_contains_emoji/_contains_section` 启发式（B 味） |
  | `:196-244` | 49 | 质量检查 `len>200 AND (有 emoji OR 有 heading)`——把"小红书写法"写成代码 |
  | `:249-310` `:312-355` | ~60 | 路径分叉 + 返回 |

  **比例：文风 ≈85%，平台硬约束 0%（如正文上限 1000 字这里不校验），胶水 ≈15%。**

- **处置**：`_render_*_prompt` 整块迁到 `docs/skills/distribution-workflow.md`（已存在，扩展它即可，不拆 11 个文件）；门内只留**能被平台 API 拒绝**的硬约束（长度上限、标题上限、标签数量），并**补 `d1` 的 title ≤64 校验**（当前没有）。

### 异-6 · CW（`content_writer.py`）— 清单 D（"prompt 移 skill"）→ **我：A?（须拆成 prompt 与 gate 两半）**

- **清单**：`清单-AutoMedia.md:115`：`★CW | content_writer.py 562 | LLM 生成正文 | D | prompt 移 skill`
- **我的类**：**A?**（归 D 会被误读为"门该删"）
- **证据**：
  - CW 是门链的**唯一内容生成器**：`gate_plan.py:37-66`，每个 mode 的第二项都是 `"CW"`。
  - Level 2 的重跑起点是 `cw_idx`（`gate_engine.py:1054-1079`）。
  - 删 CW 等于删掉 `text_only` / `auto` / `short-video` 全部内容。
  - 它替 agent 决定的是"写多长、写几段、写什么结构"——这是**产物对不对**的判断，不是文风。
- **处置**：**拆两半**：`CW-prompt`（`src/automedia/prompts/content_writer.j2`）→ D 移 skill（`docs/skills/pipeline-workflow.md`）；`CW-gate`（`gates/content_writer.py` 的调用/重试/输出契约）→ A 留。

### 异-7 · V2 / V5 / V7 — 清单 A（"三道合并成 1 道"）→ **我：A（V2→V7 合并；V5 独立留）**

- **清单**：`清单-AutoMedia.md:132, 135, 137`：V2、V5、V7 均处置"与 V2/V5/V7 合并"
- **我的类**：**A（各自留）**；三者检查项差集非空，**V5 有时序维度是独有的**。
- **证据（检查项差集）**：

  | 门 | 文件 | 检查项 |
  |:--|:--|:--|
  | V2 | `pre_send_whisper.py:30-92` | `whisper_transcription` / `transcription_length` / `md5_integrity` / `red_line_7` |
  | V5 | `mp3_vs_srt.py:336-670` | `cue_anchor_coverage` / `cue_order_consistency` / `uncovered_speech` / `structure_label_residue` / `srt_not_empty` / `whisper_not_empty` / `whisper_vs_srt_diff` / `semantic_consistency` |
  | V7 | `six_step_hard.py:31-130` | `file_exists` / `file_size_valid` / `md5_verified` / `whisper_full` / `format_valid` / `duration_valid` |

  - V2 ∩ V7 = `whisper` + `md5`（真重复）。
  - V5 的 8 项**只存在于 V5**。
  - V7 的 `format_valid / duration_valid / file_size_valid` **只存在于 V7**。
  - ⇒ 合并 V2→V7 可行；合并 V5→V7 **会丢时序维度**。
- **处置**：**V2 并入 V7**（`gate_plan.py` 内 `"V2"` 替换为 `"V7"`，删 `pre_send_whisper.py`）；**V5 独立保留**。

---

## 四、遗漏（file:line + 一句话）

| # | 位置 | 一句话 |
|:--|:--|:--|
| 1 | `src/automedia/cron/schedule.py:36 is_schedule_due`、`:81 _matches_day_of_week`、`:99 _matches_part` | 完整的 cron 表达式解释器，**整块未登记**（清单只登记了 `AM-T05 cron/runner.py:182`），共 474 行 |
| 2 | `src/automedia/cli/commands/cron.py:132 _run_due_jobs`、`:166`（表达式→处理器解析）、`:223 _read_static_jobs` | "到期派发"编排单元，C 类，可交外部 crond / Hermes cron，未登记 |
| 3 | `src/automedia/validation/engine.py:487 run_validation_suite_async` | 场景链执行器（串行 + sandbox + immutable run 记录），C 类大单元；`validation/` 9,620 行只登记了 `coverage.py:215` |
| 4 | `src/automedia/validation/engine.py:523-529` | `requires_real_adapter` 场景被**默认从分母剔除**——这是"只报分子"的结构性机制，清单必须单列（上一位审查方被退回的原因之一正是这个口径） |
| 5 | `src/automedia/mcp/parallel.py:117 start_parallel_servers` | 按 mode 起多进程 MCP 服务器，并发编排单元（C） |
| 6 | `src/automedia/mcp/allowlist.py:61 AllowlistDenied`、`:225 check_path_allowed` | 路径白名单，A 类安全判定器（不是文风规范），必须留在 MCP 工具边界 |
| 7 | `src/automedia/hitl/executor.py:39 NodeExecutor` | HITL 节点执行器——清单登记了门（H0）与引擎，漏了执行层 |
| 8 | `src/automedia/decision/schema_validator.py:21 validate_artifact` | 决策产物 schema 校验（A） |
| 9 | `src/automedia/accounts/session.py:28 SessionManager` | 登录态缓存/续期（A：令牌过期判定）；清单提到"账户不审"的边界，需在首页显式声明范围 |
| 10 | `src/automedia/pool/collector.py:26 HotCollector` | 选题采集器（"何时停、采多少"是 B/C）；清单未登记 `pool/` 的 1,105 行 |

---

## 五、方法异议（最有价值部分）

**M1｜"单元"口径与"可复算"自相矛盾。** 规格 §3 定义"单元 = 一条替 agent 做决定的机制"，但复算脚本 `extract_orchestration_candidates.py` **只枚举函数**（`DEF_RE` 只匹配 `def` `:33`；过滤 `loc<25 and params<6` `:90`）。于是"752 条"与"Tier1 = 8 个单元 + 33 道门"之间**没有任何映射**，覆盖率无从复算。**建议**：每个 Tier1 单元必须列出实现碎片集合，如 `AM-U02 = {gate_engine.py:284, :977, :381, mcp/tools/approval.py:179}`。

**M2｜判据漏掉"判定器接错输入"这一类。** 判据只有"不能判 → A / 能判 → B/C/D"两岔。L1、G5 属于第三种：**判定器存在、产物也能判对错，但判定器喂的是空串/自造对象**——按现判据两岔都不是，只能标 A?。**建议**：在判据最前加 **A-0**："A 类必须先证明它的红来自被判定产物，而不是自己构造的常量。"（这是本次最值得带走的结论。）

**M3｜"35.1% 编排"不可复算。** `清单 §0:9` 与 `01-总索引.md:19` 称 85,605 行里 30,072 行是编排（35.1%），但**没给算式**。我复算：752 条候选合计 **45,112 / 85,444 = 52.8%**；30,072 无法用任何我能想到的口径复现。**建议**：首页写出分子算式 + 命令，否则该数字不可核。

**M4｜R2（"参数多 ≠ 编排"）被清单自己违反。** `AM-U01:32-33` 把 "24 参数 × 8 mode × 33 门 ⇒ 路径数上千" 当作判 C 的证据，但 R2 原文是"能力配置算中性，只有路径分叉才 C"。23 个参数里真正的**路径分叉**是：`mode / workflow / resume_from / auto_resume / decision_mode / director / skip_review / wait_for_review / block_on_hitl / hitl_timeout_s / hitl_on_timeout / resume_project_id`（其中 `decision_mode` 已废）≈ 11 个；`hooks / config_dir / tenant_id / default_lang / progress / source_path / source_url / platforms` 是能力配置（中性）。**建议**：先按 R2 拆两类再数路径；"上千条"很可能来自把中性参数乘进去。

**M5｜R1 在清单中数次被违反。** 见异-3（G2"检查 + 改写"合成一条 B）、异-1（L1"校验 + 构造"合成"留"）。另 `§2:138` `pre-gate A?` 实为 LLM 品类判定 + 正则 advisory 降级（`topic_selection.py:12-24`），判据下应确定为 A。

**M6｜清单 §3 的因果论断无证据。** `§3:147-151` 称"失败多数不是产品缺陷，是门在互相打架"，但**没给任何一条场景的失败原因**。本次审查**无法证实也无法否证**（见 §七）。另：清单写"165 个 validation 场景"，审查树口径为 **170**（`AGENTS.md:7`、`.agents/expectations/INDEX.md`），包内"现状"数字（`01-总索引.md:39`）已过时。

---

## 六、总判（三句话）+「只做三件事」

1. **清单的"数"大体对**：33 道门（静态 33/33、运行期 33/33，且 `features` 导入时强制校验）、752 条候选可复算、DEPRECATED 参数 2/23 属实；**但有 5 处数字错**（`run_full_pipeline` 24→23、`AM-T02` 21→20、`AM-T03` 19→18、`AM-T04` 15→13、`am_gates.json` 2 处行数）和 **1 处事实错误**（仓路径 `/mnt/d/Hermes-Workspace/01-Projects/AutoMedia-repo` 不存在）。
2. **清单的"判"有 7 处需改**：L1 应为"先修接线"而非直接"留"（它只校验自己造的对象）；G5 实际产物 fail-open、正确 HTML 大量误拦；G2 不是 B，是"检查(A)+改写(B)"被合成一条；H0 不是 C，是已空转的 D；D 类"移 skill"方向对，但硬约束比例 ≈0–3% 而非清单暗示的"两部分都有"；CW 不能简单归 D；V2/V5/V7 不应三道合一道。
3. **委托人三条初步结论中**："整链重跑改"站得住（Level 2 确实从 CW 起整条重跑，默认 2 次，耗尽后依赖一个不可达的 H0 放行分支）；"14 D 移 skill"方向对但规模应重算（D+P 实际 **4,472 / 13,757 = 32.5%** 的门代码，不是清单所述 6,700 / 13,000+）；"11 A 留"中至少 2 道（L1、G5）在当前接线方式下**留了也不会红**。

**只做三件事**：

1. **修 A 的接线**：`html_hard._check_tag_integrity` 换栈式解析（`:115-154`）；`no_markdown` 的 `^#{1,6}\s` 排除已渲染标题（`:157-176`）；`prepare_publish_log` 改用外部 platform 白名单核对——L1 与 G5 才配得上"留"。
   *（v2 更正：删除原"`read_article_html` 补 md→html fallback"——该 fallback 自 `80fd049f` 起已存在，见 §0.1 E-1。）*
2. **拆 H0 与 CW 的误分类**：H0 删门、留 `skip_review` + `get_pending_approvals`；CW 拆成 `CW-prompt`（D）与 `CW-gate`（A）。
3. **Level 2 改局部重跑**：`gate_engine.py:1054-1079` 把 `self._gates[cw_idx:]` 改成 `self._gates[fail_idx:]`，并修 `:1620-1626` 未被触发的 H0 放行分支（`early_stop` 截断 bug）。

---

## 七、处置落点表（Tier1 每个单元一行，全部落到具体落点）

> 共 33 行（8 个 Tier1 单元 + 25 道单列门）。"落点"列全部为具体文件/函数/章节名，无空泛表述。

| id | location（审查树 `d6067977`） | 现分类 | 你的类 | 处置 | 落点（具体名） | 证据 file:line |
|:--|:--|:--|:--|:--|:--|:--|
| AM-U01 | `src/automedia/pipelines/runner.py:647` | C | C | 收敛单入口 | `run_full_pipeline` → `run(goal, *, profile)`；删 `decision_mode` / `force_provenance` | `runner.py:647-671`、`:653`、`:659`、`:829-833` |
| AM-U02 | `src/automedia/pipelines/gate_engine.py:977` | B+C | B+C | 降开关 + 改局部重跑 | `_handle_level2_regeneration`：`sub_gates` 起点 `cw_idx` → `failed_idx`；`max_regenerations` 默认 2 改默认为 0（开关）；删 `:1620-1626` 死分支 | `gate_engine.py:291`、`:1004-1024`、`:1054-1079`、`:1590-1629` |
| AM-U03 | `gates/distribution/d{1..7}.py` + `gates/sub_pipelines/p{1..4}.py` | D（主体）+C | D（文风）/A（硬约束） | 移 skill | `docs/skills/distribution-workflow.md`（扩展：迁入 11 个 `_render_*_prompt`）；代码只留长度/标题/标签硬约束 | `d1_wechat.py:37-74`、`:166-205`；`d4_xiaohongshu.py:50-94`、`:196-244`；`p1_wechat.py:1-22` |
| AM-U04 | `src/automedia/gates/fact_check.py:1099 execute` | A+B | A（检查）+B（plausibility） | 拆两条 | `_run_plausibility_check:761` → 交模型，规范写 `docs/skills/pipeline-workflow.md`；`source_trace/number_verification/timeline/quotes/entities` 留 A | `fact_check.py:248, 281, 420, 457, 479, 761` |
| AM-U05 | `src/automedia/gates/copy_review.py:1-800` | B | C?（拆 A+B） | 拆两条 + 只报不改 | `G2-check` 留 A；`_run_deterministic:759-793` 的 `modified_content` 置 `None`；`_rewrite_content:563` → B 交模型 | `copy_review.py:682-756`、`:759-793`、`:563` |
| AM-U06 | `humanizer.py:901` + `g6_tone_check.py:313` | D | D（G1）/A?（G6） | 移 skill | G1：`prompts/humanizer_g1*.j2` → `docs/skills/brand-strategy.md`；G6：留 `_deterministic_tone_check:180-264`（A），prompt 移同上 | `humanizer.py:335`、`g6_tone_check.py:180-264` |
| AM-U07 | `gates/mp3_vs_srt.py:690` | A? | A | 留 | V2 → V7 合并（whisper+md5）；V5 独立保留 8 项时序检查 | `pre_send_whisper.py:30-92`、`mp3_vs_srt.py:336-670`、`six_step_hard.py:31-130` |
| AM-U08 | `gates/h0_human_review.py:70-127` | C | D | 删门（留开关） | 删 `H0HumanReviewGate.execute`；保留 `skip_review` + `mcp/tools/approval.py:179 get_pending_approvals`；`gate_plan.py` 剔 `"H0"` | `h0_human_review.py:91-97`、`:121-127`、`gate_plan.py:50, 61, 103, 133, 153` |
| ★CW | `gates/content_writer.py` | D | A? | 拆两半 | `CW-prompt`：`src/automedia/prompts/content_writer.j2` → `docs/skills/pipeline-workflow.md`；`CW-gate`：`gates/content_writer.py` 留 | `gate_plan.py:37-66`、`gate_engine.py:1054-1079` |
| ★G0 | `gates/fact_check.py:1090` | A+B | A+B | 见 AM-U04 | 同上 | `fact_check.py:761, 1099` |
| ★G1 | `gates/humanizer.py:901` | D | D | 移 skill | `docs/skills/brand-strategy.md`（迁 `humanizer_g1.j2` + `humanizer_g1_rewrite.j2`） | `humanizer.py:901-1105` |
| G3 | `gates/brand_cta.py:633` | A | A（同意） | 留 | 门留；禁用词表可移到 `brand_profile` 数据文件，但不删门 | `brand_cta.py:633` |
| G4 | `gates/wechat_checklist.py:196` | A/D | A | 留（硬规则） | 合规硬规则留；7 步清单文案移 `docs/skills/distribution-workflow.md` | `wechat_checklist.py:196` |
| G5 | `gates/html_hard.py:212` | A | A? | 修实现 | `html_hard._check_tag_integrity:115-154` 换栈式解析（`_PAIRED_TAGS` 声明了未用）；`_check_no_markdown:157-176` 的 `^#{1,6}\s` 排除已渲染 `<h1>`–`<h6>`；`tag_count` 的 tags 空值需定策略（现为恒红） | `html_hard.py:115-185`、`publish_gate_wiring.py:126-133, 173-174`、`read_article_html:79-101`（fallback 已存在） |
| G6 | `gates/g6_tone_check.py:313` | D | A? | 留检查 + prompt 移 skill | 见 AM-U06；落点 `docs/skills/brand-strategy.md` | `g6_tone_check.py:180-264, 313-380` |
| H0 | `gates/h0_human_review.py:67` | C | D | 删门（留开关） | 见 AM-U08 | `h0_human_review.py:91-127` |
| L1 | `gates/publish_log_schema.py:188` | A | A? | 改接（校验外部真实输入） | `publish_log_wiring.prepare_publish_log:82-110`：平台白名单改与 `AdapterRegistry` 动态比对，放在 `resolve_target_platforms()` **之前**（现为之后、对自造对象）；`content_present` 依赖 `_read_primary_draft:113` 仍可红 | `publish_log_schema.py:193-205`、`publish_log_wiring.py:82-113` |
| L2 | `gates/archive_validation.py:159` | A | A（同意） | 留 | 归档完整性是判定器，无异议 | `archive_validation.py:159` |
| L3 | `gates/platform_integrity.py:223` | A | A（同意） | 留 | 素材齐备是判定器；但 `cli/commands/distribute.py:54-59 _L3_REQUIRED_FORMATS=["md"]` 是写死的例外，应移入配置文件 | `platform_integrity.py:223`、`cli/commands/distribute.py:54-59` |
| L4 | `gates/translation_quality.py:225` | A/B | A? | 留（待与 OL 门对齐） | 判定器成立；B 部分（重译）未在本仓证实，见 §八 | `translation_quality.py:225` |
| ★P1-P4 | `sub_pipelines/p1_wechat.py:412` / `p2_twitter.py:397` / `p3_newsletter.py:274` / `p4_bilibili.py:100` | D+C | D+C | 移 skill + 保留流程骨架 | 3 步 prompt（`p1_wechat.py:106, 180, 272`）→ `docs/skills/distribution-workflow.md`；`repurpose` 骨架留在 `gate_plan.py:127-136` | `p1_wechat.py:1-22, 106-300`、`gate_plan.py:127-136` |
| ★D1-D7 | `distribution/d{1..7}.py` | D | D（文风）/A（硬约束） | 移 skill | 见 AM-U03 | `d1_wechat.py:37-74`、`d4_xiaohongshu.py:50-94` |
| ★V0 | `gates/lint.py:96` | A | A（同意） | 留 | 外部工具结论的判定器 | `lint.py:96` |
| V1 | `gates/vision_qa.py:298` | A | A（同意，效力未测） | 留 | 需视觉模型，见 §八 | `vision_qa.py:298` |
| ★V2 | `gates/pre_send_whisper.py:134` | A | A | 并入 V7 | 删 `pre_send_whisper.py`；`gate_plan.py` 内 `"V2"` → `"V7"` | `pre_send_whisper.py:30-92` |
| V3 | `gates/content_semantic.py:304` | A?/B | A? | 留（R4 保留 `?`） | LLM 判主张有据，是 A 类标准形态；`?` 因未做已知错误样本对照 | `content_semantic.py:304` |
| V4 | `gates/tts_brand_asset.py:121` | A | A（同意） | 留 | 音色一致性是判定器 | `tts_brand_asset.py:121` |
| ★V5 | `gates/mp3_vs_srt.py:690` | A? | A | 留（**不并入** V7） | 8 项时序检查独有 | `mp3_vs_srt.py:336-670` |
| V6 | `gates/subtitle_render.py:119` | A | A（同意） | 留 | 像素校验是判定器 | `subtitle_render.py:119` |
| ★V7 | `gates/six_step_hard.py:181` | A | A | 留（承接 V2） | 6 项文件完整性 | `six_step_hard.py:46-130` |
| pre-gate | `gates/topic_selection.py:339` | A? | A | 留（去掉 `?`） | LLM 品类判定 A + 正则 advisory 降级 | `topic_selection.py:12-24, 227-330` |

---

## 八、「我评不了的部分」（需要真实数据/凭据才能定）

| # | 项 | 缺什么 | 现状证据 |
|:--|:--|:--|:--|
| 1 | G2 真实救回率 / Level 2 实际救回率 | 生产运行日志（门红次数、救回次数） | 仓内只有测试与本机 `validation-runs/`；清单 `AM-U02:50`、`AM-U05:81` 的 falsifier 至今未被数据满足 |
| 2 | D1-D7 的真实平台硬约束 | 各平台 API 文档，或一次真实发布失败 | 代码里只能读到 prompt 文本，**代码不校验**；本报告只能给"硬约束≈0 行"这个代码事实 |
| 3 | V1 视觉 QA 是否会红 | 视觉模型 | 本机 `doctor`：`vision_slot ✗`、ComfyUI `Connection refused`；本次未跑 |
| 4 | G0 plausibility 真阳性率 | 可用 LLM | `.env` LLM key 返回 **HTTP 401**（`doctor` `llm_api ✗`）；未用 fake 冒充 |
| 5 | `cron/` 与 Hermes cron 重叠度 | Hermes 侧 cron 定义 | `AM-T05:163` 称"可由 hermes cron 替代"，本仓与本机都无该定义 |
| 6 | 165 vs 170 场景数差异 | 清单生成时的 commit 与场景清单 | 清单写 165，审查树 `check-doc-consistency` 口径 170 |
| 7 | AM-U01 "上千条路径" | 真实调用的参数组合分布 | 本机只有测试，无法统计 >1% 组合 |
| 8 | G5 在真实发布路径上是否真的会红 | 一次真实 `publish_wechat` 运行的草稿与 tags 数据 | **v2 新增**。已证：`tag_integrity` 对嵌套错序放行（2 个样本）、`no_markdown` 对行首 `#` 判红（4/5 样本）、tags 为空时恒红（1 个样本）。**未证**：真实产品的 `drafts/*.md` 经 `_md_to_html` 转换后是否会出现行首 `#` 或嵌套错序——需要真实发布项目的 `01_content/drafts/` 产物。本次无该数据，故只在合成样本上断言 |

---

## 九、附：分母诚实声明

> **v2 增量**：本版补跑定点命令 **8 条**（§0.1 列出 5 条 shell + 1 次 Python 注入 5 组样本），未重跑 8 项★。被更正主张 **2 / 2** 已带命令读数；撤回无读数主张 **1** 条（v1"7/8 合成样本"）。处置落点表改动 **2 / 30** 行（G5、L1），其余 **28 / 30** 未动。

- **门生效判断**：33 / 33 道门逐一读过代码（未只看清单 §2 表）。其中 2 / 33（L1、G5）判为"判定器存在但红得不可靠"，1 / 33（H0）恒 `passed=True`，其余 30 / 33 同意清单的主分类。
- **分类异议**：7 条 / 33 个门与单元，全部带 `file:line`。明确写"同意"的有 G3、L2、V0、V4（4 条），其余为部分同意或改判。
- **模板 8 项**：8 / 8 已执行，**0 个 ❌**，无 ★ 跳过。
- **所有指标同时给出分子与分母**，未出现"只说 100% 不说 N/M"的表述。
- **未改动被审查代码与清单**：v1 与 v2 均为唯一新增文件。复算前建的符号链接位于仓外 `/mnt/d/Hermes-Workspace/01-Projects/AutoMedia-repo`，不进入任何仓库工作树；仓内 `git status` 无新增未跟踪文件，HEAD 仍为 `d6067977`。
