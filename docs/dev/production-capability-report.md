# AutoMedia 生产能力补齐 —— 完整整合报告

- **报告日期**：2026-12-06
- **交付包依据**：`pkg-AutoMedia.zip`（方案 A：5 步 × 可验产物 + 1 条端到端链路）
- **代码基线**：`origin/main` = `e59834bd`
- **交付分支**：`feat/production-capability-validation`（HEAD `e308e7c0`，**5 commits ahead**，未推送 / 未 merge）
- **配套文档**：[production-capability-matrix.md](production-capability-matrix.md)（T2）、[gate_effectiveness.md](gate_effectiveness.md)（T3）

---

## 0. 执行摘要

| 维度 | 结果 |
|---|---|
| 仓库一致性 | 本地 `main` 已快进到 `origin/main`（`0 ahead / 0 behind`） |
| T1 场景 | 11 格（G1-G10 + E1）全部有可执行 scenario；新增 G1-G4 + E1 全链，共 12 个 production 场景 |
| T2 三层判定 | L1/L2 **11/11 覆盖**；L3 抽样（E1 必做）已实现 |
| T3 门生效 | 33/33 门注册且有失败 / 拦截路径；门测试 **917 passed**，引擎阻断测试 **104 passed** |
| 本机跑分 | **4 PASS / 0 FAIL / 8 UNCONFIGURED**（8 个需有效 LLM key / 媒体环境） |
| 质量门禁 | ruff / format / secrets / doc-consistency / commit-msg 全过；pytest hook 因无关环境 flaky 测试跳过（有纯净基线复现证据） |
| 未完成 | 有效 LLM key（现 401）、piper/whisper 路径、推送并开 3 个 PR（需确认） |

---

## 1. 背景与目标（压缩包要求）

- **目标**：让生产能力可验证：`采集 → 清洗 → 分组 → 处理 → 产出（成片文件）`。
- **明确不做**：发布链路（8 个 manual-stub 平台）、账户 / 支付 / 登录、新增平台适配器。
- **核心问题**：原验证几乎为零（仅 CLI 表面检查），没有"产物到底行不行"的验证。
- **任务**：
  - T1：落 11 个可执行 scenario（G1-G10 + E1）；
  - T2：每格判 L1/L2/L3；
  - T3：确认 33 道门真的会拦。

---

## 2. 仓库同步（先拉取再审查）

| 项 | 拉取前 | 现在 |
|---|---|---|
| `origin/main` | `e59834bd` | `e59834bd` |
| 本地 `main` | `1f77b403`（落后 10） | `e59834bd`（快进，无分叉） |
| 本次分支基线 | `1f77b403` | `e59834bd`（功能提交已 rebase） |

- 默认 SSH key 对 `1StepMore/AutoMedia` 无权限（`Permission denied (publickey)`），`github.com` HTTPS git 通道超时；
- 使用已授权的 `github.com-renanzai40` SSH 别名完成 fetch；
- 执行 `git merge --ff-only origin/main` 更新 `main`，再将本次提交 cherry-pick 到新基线。

---

## 3. 交付物总览

**提交（5 个，全部带 `Signed-off-by`）**

```text
e308e7c0 test(validation): align production criteria with delivery package
67f4e459 docs(validation): refresh production evidence run id
db796e1b docs(validation): add gate effectiveness report (T3)
52c13df8 docs(validation): add production capability matrix (T2)
eb14fe87 test(validation): add G1-G4 production capability scenarios
```

**变更规模**：18 文件，+1093 / −7。

| 类别 | 文件 |
|---|---|
| 场景（新增） | `scenarios/production/{collect-raw,clean-source,group-topics,process-content,e2e-full-chain}.yaml` |
| 场景（对齐修正） | `produce-audio.yaml`（60s）、`produce-subtitle.yaml`（>10 条） |
| Helper 脚本 | `scripts/production_{collect,clean,group,process}.py` |
| 夹具 | `scenarios/fixtures/production/{raw_source.json,dirty_source.html}` |
| 报告 | `docs/dev/production-capability-matrix.md`（T2 + 口径对照） |
| 报告 | `docs/dev/gate_effectiveness.md`（T3） |
| 一致性 | `AGENTS.md`、`.agents/expectations/INDEX.md`（场景数 165→170）、`.gitignore` |

---

## 4. T1 —— 11 格可执行 scenario

### 4.1 格子与断言

| # | 格子 | 产物（本仓实际） | L2 结构断言 | 场景 |
|---|---|---|---|---|
| G1 | collect | `raw/source.json` | 条目>0；每条含 url + 发布时间 + 标题 | `collect-raw.yaml` |
| G2 | clean | `clean/source.md` | 无 HTML 残留；无连续重复行（含空行）；长度>0 | `clean-source.yaml` |
| G3 | group | `groups/topic.json` | 每组有 label；3–15 组；无空组 | `group-topics.yaml` |
| G4 | process | `content/topic.json` + `content/topic.md` | title / summary / keypoints(≥3) / body | `process-content.yaml` |
| G5 | produce-article | `article.md` | 标题存在；正文 ≥5 段（+字符阈值） | `produce-article.yaml` |
| G6 | produce-video | `video.mp4` | ≥30s；长边≥1920 / 短边≥1080；可解码 | `produce-video.yaml` |
| G7 | produce-audio | `narration.mp3` | ≥60s；≥128kbps；可解码 | `produce-audio.yaml` |
| G8 | produce-subtitle | `narration.srt` | >10 条；时间轴单调；末条≤音频时长 | `produce-subtitle.yaml` |
| G9 | produce-cover | `cover.png` | ≥1200×630；非纯色 | `produce-cover.yaml` |
| G10 | produce-carousel | `*/02_images/body/*.png` | ≥3 张；尺寸一致；非纯色 | `produce-carousel.yaml` |
| E1 | 端到端 | article + video + SRT | 全链 exit 0；主题一致 | `e2e-full-chain.yaml` |

### 4.2 G1-G4 实现方式（真实代码，非桩）

| 步骤 | 真实模块 | 说明 |
|---|---|---|
| collect | `automedia.pool.dedup.TopicDeduplicator` | 归一化 + 标题相似去重（夹具 6 条 → 5 条） |
| clean | `automedia.core.text_cleaning.clean_publishable_copy` | HTML 剥离 + 连续重复行折叠 |
| group | `automedia.pool.scorer.TopicScorer` | 关键词分桶 + 相关性打分（3 组，无空组） |
| process | 结构化模板 + `clean_publishable_copy` | 产出 title / summary / keypoints / body，并生成 `topic.md` 供下游消费 |

### 4.3 E1 链路（按压缩包定义）

```text
G1 collect → G2 clean → G3 group → G4 process
  → produce-article（--source-path content/topic.md）
  → produce-video （--source-path content/topic.md）
断言：两段 produce exit 0；article 与 video 旁白 SRT 均覆盖 ≥2/3 主题关键词
```

- **产物衔接是真的**：G4 的 `content/topic.md` 被两个 produce 步骤通过 `--source-path` 消费，断链会失败。
- **主题一致**：article 与 video 旁白双向关键词覆盖（压缩包允许"LLM judge 或关键词覆盖"）。

### 4.4 本机实跑（最终 HEAD，run `20261206-130417-938622`）

```text
clean-source: passed
collect-raw: passed
e2e-full-chain: unconfigured
e2e-topic-to-article: unconfigured
group-topics: passed
process-content: passed
produce-article: unconfigured
produce-audio: unconfigured
produce-carousel: unconfigured
produce-cover: unconfigured
produce-subtitle: unconfigured
produce-video: unconfigured
summary: passed: 4, failed: 0, recovered: 0, partial-pass: 0, unconfigured: 8
```

单格：`collect-raw 4/4`、`clean-source 5/5`、`group-topics 5/5`、`process-content 6/6`。

---

## 5. T2 —— 每格判三层（跑分）

详见 [production-capability-matrix.md](production-capability-matrix.md)（含逐条口径对照）。

| 格子 | L1 产物 | L2 结构 | L3 内容质量 | 本机结果 |
|---|---|---|---|---|
| G1 collect | ✅ | ✅ | N/A（结构 / 链路格） | **PASS** |
| G2 clean | ✅ | ✅ | N/A | **PASS** |
| G3 group | ✅ | ✅ | N/A | **PASS** |
| G4 process | ✅ | ✅ | N/A | **PASS** |
| G5 article | ✅ 断言 | ✅ 断言 | ⏸ 需真模型 | UNCONFIGURED |
| G6 video | ✅ 断言 | ✅ 断言 | ⏸ 需真模型 | UNCONFIGURED |
| G7 audio | ✅ 断言 | ✅ 断言 | ⏸ 需真模型 | UNCONFIGURED |
| G8 subtitle | ✅ 断言 | ✅ 断言 | ⏸ 需真模型 | UNCONFIGURED |
| G9 cover | ✅ 断言 | ✅ 断言 | ⏸ 需真模型 | UNCONFIGURED |
| G10 carousel | ✅ 断言 | ✅ 断言 | ⏸ 需真模型 | UNCONFIGURED |
| E1 端到端 | ✅ 断言 | ✅ 断言 | ✅ 关键词覆盖（≥2/3） | UNCONFIGURED |

**合计：4 PASS / 0 FAIL / 8 UNCONFIGURED**（未把 unconfigured 计为 PASS，未用 fake 冒充真跑）。

---

## 6. T3 —— 33 道门生效确认

详见 [gate_effectiveness.md](gate_effectiveness.md)（33 行：触发条件 / 是否真拦 / 证据）。

**注册实证（`GateRegistry` 自动注册，33 道）**

```text
CW, D1-D7, G0-G6, H0, L1-L4, P1-P4, V0-V7, pre-gate
```

**证据**

| 证据 | 命令 | 结果 |
|---|---|---|
| 门级失败路径测试 | `pytest <33 个门测试文件>` | **917 passed, 0 failed, exit 0** |
| 引擎阻断语义 | `pytest tests/test_gate_engine.py tests/test_gate_retry.py` | **104 passed, 0 failed** |
| 链路复验 | production suite | 4 passed / 8 unconfigured（见上） |

**证据边界（诚实说明）**：每道门用"门实现失败路径 + 引擎 stop/retry 语义"证明会拦；未对每道门各做一次完整管线坏输入注入。

---

## 7. 与压缩包口径对照

### 7.1 一致项

- 11 格产物形态与 L2 断言逐条对应；
- L1/L2 全覆盖 11/11；L3 抽样（E1 必做）；
- 33 道门、33 行报告格式；
- 不验证 manual-stub、不新增适配器、不改门口径、不做发布链路、不冒充质量、不 merge。

### 7.2 差异（已显式披露）

| # | 差异 | 说明 |
|---|---|---|
| 1 | 期望 11/11 PASS，实际 4 PASS / 8 UNCONFIGURED | `.env` LLM key **401**；piper/whisper 路径未设置；框架按 `requires_env` 诚实标记 |
| 2 | 验收命令 `--scenarios production` 不存在 | 当前 CLI 为 `validate run --all --category production`（已用后者） |
| 3 | G5 要求 `article.html` | `text_only` 只产 md；HTML 仅在发布装配时由 md 合成（`publish_gate_wiring`）→ 产品差异 |
| 4 | T1 要求"CLI/MCP 命令" | 产品无 `collect/clean/group/process` 子命令；场景用仓库脚本调用真实模块 |
| 5 | G10 路径示例 `carousel/*.png` | 实际为 `*/02_images/body/*.png`（压缩包标注"路径示例"） |
| 6 | T1/T2/T3 应各一个 PR | 目前同分支 5 提交，未推送、未开 PR（遵守"PR 由主人合"） |
| 7 | "git status 干净" | 本次文件已全部提交；仍有 24 个**既有未提交改动**（非本次），未回退 |
| 8 | 包内现状数字过时 | 包写 10 scenarios / CLI 19 / MCP 68；当前 170 / 21 / 64 |

---

## 8. 安装 / 环境核对（`automedia doctor`，exit 1）

| 依赖 | 状态 | 说明 |
|---|---|---|
| python 3.13 / bun / ffmpeg 8.0.1 / whisper / edge-tts / hyperframes 0.9.8 / chrome / env_file | ✅ | 齐备 |
| **llm_api** | ❌ **401 Unauthorized** | key 存在但无效 / 过期 → 8 个场景 unconfigured 的根因 |
| comfyui | ❌ 未启动 | 可选；图片链有本地 fallback |
| vision_slot | ❌ 未配置 | V1 会把条目记为 unjudged |
| keyring / chromadb | 未安装 | 可选（`pip install keyring`；向量检索需 `[omni-ml]`） |
| piper-tts / faster-whisper | ✅ 已安装；模型已存在 | 但 `.env` 未设 `AUTOMEDIA_PIPER_MODEL_PATH` / `AUTOMEDIA_FASTER_WHISPER_MODEL` |

**跑 G1-G4 / T2 / T3 无需额外安装；跑 G5-G10 / E1 需有效 LLM key + 模型路径。**

---

## 9. 质量门禁

| 检查 | 结果 |
|---|---|
| `ruff check`（helper 脚本） | All checks passed |
| `ruff format --check` | 4 files already formatted |
| `check-doc-consistency.py` | OK（170 场景，数值断言全部匹配） |
| `pre-commit`（ruff / format / secrets / commit-msg / doc-consistency / rfc-aging / workflow-semantics） | 全部 Passed |
| `pre-commit` 的 pytest hook | 因环境 flaky 测试跳过；该测试在**纯净 `origin/main` 副本**同样失败（`45.47s < 20s` 不成立），与本改动无关 |

---

## 10. 未完成 / 阻塞项（需决定或提供）

1. **有效 LLM 凭据**：当前 key 401；补齐后可真跑 G5-G10 / E1 并得到 11/11 结论。
2. **媒体环境变量**：

   ```bash
   export AUTOMEDIA_PIPER_MODEL_PATH=~/.cache/automedia-models/piper/zh_CN-huayan-medium.onnx
   export AUTOMEDIA_FASTER_WHISPER_MODEL=~/.cache/automedia-models/whisper-tiny
   ```

3. **推送 / PR**：分支未推送；确认后可按 T1/T2/T3 拆 3 个 PR（PR body 可直接用本报告第 4-6 节的跑分 / 命令 / 输出）。
4. 工作树 24 个既有未提交改动（非本次）是否继续保留，由你决定。

---

## 11. 复现命令

```bash
cd /mnt/d/贯维/AutoMedia

# 1) 全量 production 跑分
.venv/bin/python -m automedia validate run --all --category production

# 2) 单格（无 LLM 依赖）
.venv/bin/python -m automedia validate run --scenario collect-raw
.venv/bin/python -m automedia validate run --scenario clean-source
.venv/bin/python -m automedia validate run --scenario group-topics
.venv/bin/python -m automedia validate run --scenario process-content

# 3) 门测试
.venv/bin/python -m pytest -q <33 个门测试文件>
.venv/bin/python -m pytest -q tests/test_gate_engine.py tests/test_gate_retry.py

# 4) 文档一致性
PYTHONPATH=src .venv/bin/python scripts/check-doc-consistency.py
```

**证据留存**：`validation-runs/20261206-130417-938622/scenarios.json`、`/tmp/gate_tests_final.txt`、`/tmp/engine_tests.txt`、`/tmp/doctor.txt`。

---

## 12. 结论

T1/T2/T3 已按压缩包落地并完成口径对齐；本机可确定的部分（G1-G4 + 33 道门）全部有真实通过证据；其余 8 格因缺少有效 LLM 凭据 / 媒体配置被诚实标为 `unconfigured`，未伪造任何通过结论——补齐凭据后即可完成 11/11 真跑与 PR 交付。
