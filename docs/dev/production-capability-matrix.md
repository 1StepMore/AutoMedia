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
