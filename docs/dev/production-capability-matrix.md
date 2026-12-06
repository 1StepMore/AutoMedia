# Production Capability Matrix（11 格）

> 对应交付包 `pkg-AutoMedia.zip`（G1–G10 + E1）。本机证据日期 2026-12-06。

## 11 格跑分（本机实跑）

| 格子 | 场景 | L1 产物存在/可打开 | L2 结构断言 | L3 内容质量 | 本机结果 |
|---|---|---:|---:|---:|---|
| G1 collect 采集 | `scenarios/production/collect-raw.yaml` | ✅ `raw/source.json` 非空 | ✅ 条目>0 且每条含 url+发布时间+标题 | N/A（结构/链路格） | **PASS** (4/4) |
| G2 clean 清洗 | `scenarios/production/clean-source.yaml` | ✅ `clean/source.md` 非空 | ✅ 无 HTML 残留/无连续重复行/长度>0 | N/A | **PASS** (5/5) |
| G3 group 分组 | `scenarios/production/group-topics.yaml` | ✅ `groups/topic.json` 非空 | ✅ 每组有 label/组数3-15/无空组 | N/A | **PASS** (5/5) |
| G4 process 处理 | `scenarios/production/process-content.yaml` | ✅ `content/topic.json` 非空 | ✅ 含 title/summary/keypoints(>=3)/body | N/A | **PASS** (6/6) |
| G5 produce-article | `scenarios/production/produce-article.yaml` | ⏸ env-gated | ⏸ env-gated | ⏸ env-gated | **UNCONFIGURED**（缺 `AUTOMEDIA_LLM_API_KEY`） |
| G6 produce-video | `scenarios/production/produce-video.yaml` | ⏸ env-gated | ⏸ env-gated | ⏸ env-gated | **UNCONFIGURED**（缺 LLM/媒体依赖） |
| G7 produce-audio | `scenarios/production/produce-audio.yaml` | ⏸ env-gated | ⏸ env-gated | ⏸ env-gated | **UNCONFIGURED** |
| G8 produce-subtitle | `scenarios/production/produce-subtitle.yaml` | ⏸ env-gated | ⏸ env-gated | ⏸ env-gated | **UNCONFIGURED** |
| G9 produce-cover | `scenarios/production/produce-cover.yaml` | ⏸ env-gated | ⏸ env-gated | ⏸ env-gated | **UNCONFIGURED** |
| G10 produce-carousel | `scenarios/production/produce-carousel.yaml` | ⏸ env-gated | ⏸ env-gated | ⏸ env-gated | **UNCONFIGURED** |
| E1 端到端链路 | `scenarios/production/e2e-topic-to-article.yaml`（既有）+ `scenarios/production/e2e-full-chain.yaml`（按 zip 链路） | ⏸ env-gated | ⏸ env-gated | ✅ 已定义：关键词覆盖（≥2/3）作为确定性 L3 代理；真实 LLM 质量判定需真模型 | **UNCONFIGURED**（缺 LLM/媒体依赖） |

**合计（本机）**：4 PASS / 0 FAIL / 8 UNCONFIGURED（共 12 个 production 场景，覆盖 G1-G10+E1；G1-G4 新增为确定性可跑）。

## 命令

```bash
# 场景加载（确认 11 格均已注册）
.venv/bin/python -m automedia validate list | grep production

# 本机实跑（production 全类）
.venv/bin/python -m automedia validate run --all --category production

# 单格复现（G1-G4，无 LLM 依赖）
.venv/bin/python -m automedia validate run --scenario collect-raw
.venv/bin/python -m automedia validate run --scenario clean-source
.venv/bin/python -m automedia validate run --scenario group-topics
.venv/bin/python -m automedia validate run --scenario process-content
```

## 原始输出（摘要）

- `collect-raw`: `Status: passed (4/4 steps passed)`（run `20261206-032804-244712`）
- `clean-source`: `Status: passed (5/5 steps passed)`（run `20261206-032825-253779`）
- `group-topics`: `Status: passed (5/5 steps passed)`（run `20261206-032837-367351`）
- `process-content`: `Status: passed (6/6 steps passed)`（run `20261206-032846-886237`）
- production suite: `passed: 4, failed: 0, recovered: 0, partial-pass: 0, unconfigured: 8`（run `20261206-115450-700382`）

## 诚实说明

- G5-G10/E1 需要真实 `AUTOMEDIA_LLM_API_KEY`（及视频/音频链路本机依赖）；本机无 key，按框架标记 `unconfigured`，**不计为 PASS，也不伪造**。
- G1-G4 的 L3 不在本次声明为“内容质量通过”（它们是结构/链路格）；E1 的 L3 以关键词覆盖作为确定性代理，真实质量验收需真模型。

---

## 与交付包口径对照（逐条）

> 交付包 = `pkg-AutoMedia.zip` 内的 README（方案 A）。以下逐条核对“一致 / 差异”。

### A. 一致的项

| 交付包要求 | 本仓落点 | 结论 |
|---|---|---|
| G1 `raw/<source>.json`；条目>0；每条含 url+发布时间+标题 | `collect-raw.yaml` | 一致 |
| G2 `clean/<source>.md`；无 HTML 残留；无连续重复行（含空行）；长度>0 | `clean-source.yaml` | 一致（本轮收紧为严格连续重复判定） |
| G3 `groups/<topic>.json`；每组有 label；3–15 组；无空组 | `group-topics.yaml` | 一致 |
| G4 `content/<topic>.json`；title/summary/keypoints(≥3)/body | `process-content.yaml` | 一致 |
| G5 标题存在；正文 ≥5 段 | `produce-article.yaml` / `e2e-*.yaml` | 一致（另加 ≥500/≥800 字符断言） |
| G6 时长≥30s；≥1080p；可解码 | `produce-video.yaml` | 一致（长边≥1920、短边≥1080，方向无关） |
| G7 时长≥60s；可解码；码率≥128kbps | `produce-audio.yaml` | 一致（本轮把 duration 20→60 对齐） |
| G8 条数>10；时间轴单调；末条≤音频时长 | `produce-subtitle.yaml` | 一致（本轮把 min_cues 10→11 对齐“>10”） |
| G9 ≥1200×630；非纯色图 | `produce-cover.yaml` | 一致 |
| G10 ≥3 张；尺寸一致 | `produce-carousel.yaml` | 一致（路径为产品实际布局 `*/02_images/body/*.png`，交付包标注为“路径示例”） |
| E1 全链 exit 0；video 与 article 主题一致（LLM judge **或**关键词覆盖） | `e2e-full-chain.yaml` | 一致：G4 产出 `content/topic.md`，produce 阶段用 `--source-path` 消费；article + video 旁白 SRT 双向关键词覆盖 |
| T2 L1/L2 11 格全覆盖 | 12 个 production 场景 | 一致（断言齐备） |
| T3 33 道门；`gate_effectiveness.md` 33 行“触发/是否真拦/证据” | `docs/dev/gate_effectiveness.md` | 一致 |
| 不用“跑通一次”冒充质量达标 | 未宣称质量通过 | 一致 |
| 不改门口径凑绿；不新增平台适配器；不验证 manual-stub；不做发布链路；不 merge | — | 一致 |

### B. 差异与说明（诚实披露）

1. **验收命令**：交付包写 `automedia validation run --scenarios production`，当前仓库 CLI 已演进为
   `.venv/bin/python -m automedia validate run --all --category production`（无 `--scenarios` 选项）。
   本文所有跑分均用后者。
2. **“11/11 PASS”期望 vs 本机结果**：本机 **4 PASS / 0 FAIL / 8 UNCONFIGURED**。
   原因：`.env` 内 LLM key 返回 **401**（doctor `llm_api` ✗），且未设置 piper/whisper 模型路径；
   框架按 `requires_env` 标 `unconfigured`。**未用 fake 冒充，也未把 unconfigured 计为 PASS**。
3. **G5 `article.html`**：当前 `text_only` 只产出 `01_content/drafts/*_draft.md`；HTML 仅在发布装配时由
   `publish_gate_wiring.read_article_html` 从 md 合成，不是常驻产物。故 L2 以 Markdown 结构断言为准；
   `article.html` 记为**产品差异**（要落成产物需新增生产步骤，超出本次“落 scenario”范围）。
4. **G1-G4 执行入口**：当前产品没有 `automedia collect/clean/group/process` 子命令/MCP 工具；
   四个场景通过仓库内 `scripts/production_*.py` 调用真实模块（TopicDeduplicator / TopicScorer /
   text_cleaning）。若“必须调 CLI/MCP 命令”是硬口径，需要新增命令（未做，避免超出场景交付范围）。
5. **G10 产物路径**：交付包示例 `carousel/*.png`；产品实际为 `*/02_images/body/*.png`，按“路径示例”处理。
6. **交付格式**：T1/T2/T3 已拆成独立提交（同一分支），但**未各开 PR**（分支未推送；按“不 merge、PR 由主人合”）。
   所有提交带 `Signed-off-by`。
7. **`git status` 干净**：本次交付文件均已提交；工作树仍有 24 个**既有未提交改动**（非本次），
   按 AGENTS“不得覆盖他人进行中工作”未回退，故非字面干净。
8. **交付包“现状”数字已过时**：包内写 “10 scenarios / CLI 19 / MCP 68”；当前仓库为
   **170 scenarios / CLI 21 / MCP 64**（以当前仓库为口径，未按包内数字改仓）。
9. **T3 证据边界**：每道门用“门级失败路径测试 + 引擎 stop/retry 阻断语义测试”证明会拦
   （917 + 104 项测试通过），未对每道门各做一次完整管线坏输入注入。
