# 发布契约条款卡（publish-contract）

> 给 **agent** 读：下面这些判断必须由代码做。agent 可以决定“写什么、什么口吻、怎么组织”，但不能替代码裁决“能不能发、发之前必须过什么”。每条都以仓库代码为准；指不到代码的条款不写。

已核实 36 条判定点（H1=6 / H2=16 / H3=3 / H4=7 / H5=4）。

## 0. 先对齐：G 系列到底是什么（按代码，不按名字猜）

| 代号 | 代码里的类 | 实际判定内容 | 失败模式 | 代码 |
|:--|:--|:--|:--|:--|
| G0 | `G0FactCheck` | 对 `source_data` 做 5 步核查：来源域名回溯、数字、时间线、引语、实体 | `retry`，失败记录但 `continue_on_exhaustion=True`，不抹掉下游结论 | `src/automedia/gates/fact_check.py:1081` |
| G1 | `G1Humanizer` | 9 类 AI 文风模式检测 + 定向改写 | `retry` | `src/automedia/gates/humanizer.py:868` |
| G2 | `G2CopyReview` | 5 轮文案结构评审：clarity / tone / so-what / evidence / specificity | `retry` | `src/automedia/gates/copy_review.py:662` |
| G3 | `G3BrandCTA` | 品牌名、CTA、brand identity、blocked words、bridge sentence、CTA 方向同步 | `stop` | `src/automedia/gates/brand_cta.py:607` |
| G4 | `G4WechatChecklist` | 微信发布前 7 项：标题、摘要、无 Markdown、封面、标签数、正文图数、敏感词 | `stop` | `src/automedia/gates/wechat_checklist.py:177` |
| G5 | `G5HtmlHard` | HTML 结构完整性：标签闭合/嵌套、正文无 Markdown、标签数 | `stop` | `src/automedia/gates/html_hard.py:322` |
| G6 | `G6ToneCheckGate` | 品牌口吻一致性 | `retry` | `src/automedia/gates/g6_tone_check.py:295` |

G1 / G2 / G6 是“可重试的质量 rubric”，不是发布硬闸；G3 / G4 / G5 是 `stop`，G0 是“记录但不阻断下游”的事实核查。

---

## H1 不可逆闸（一旦放过去就收不回来）

### H1-1 未经明确 approve 的发布必须停；H0 超时按 reject
- **条款**：H0 未拿到人工 approve 时不得继续发布；未配置时 `on_timeout` 必须是 `reject`。
- **为什么**：错放过去就是把未复核内容直接推到平台，事后删除也收不回已触达的读者。
- **代码位置**：`src/automedia/gates/h0_human_review.py:54`
- **证据**：`tests/test_gates/test_h0_human_review.py:49`

### H1-2 归档只允许 `published` 状态
- **条款**：`archive_status != "published"` 时 L2 必须失败；只有显式 `force=True` 才能豁免这一条。
- **为什么**：错放过去会把未发布/未完成项目移出工作区，后续回滚和审计都失去原位。
- **代码位置**：`src/automedia/gates/archive_validation.py:38`
- **证据**：`tests/test_archive_validation.py:102`

### H1-3 CLI / MCP 都必须在归档前拒绝未发布项目
- **条款**：`automedia archive` 与 MCP `archive_project` 在状态非 `published` 且无 `--force`/`force=True` 时必须返回拒绝，而不是执行 rename。
- **为什么**：错放过去会产生不可逆的目录迁移，且与 Red Line 8 直接冲突。
- **代码位置**：`src/automedia/cli/commands/archive.py:92`
- **证据**：`tests/test_cli/test_cli.py:369`、`tests/test_l2_archive_wiring.py:253`

### H1-4 品牌与 CTA 不合规必须阻断发布
- **条款**：G3 任一检查失败时，发布链路必须按 `stop` 终止。
- **为什么**：错放过去会发布错品牌名、缺 CTA 或缺 identity 的内容，是品牌事故而不是文案瑕疵。
- **代码位置**：`src/automedia/gates/brand_cta.py:634`
- **证据**：`tests/test_brand_cta.py:82`

### H1-5 微信发布前 checklist 失败必须阻断，且发生在平台调用之前
- **条款**：G4 / G5 任一 `stop` 检查失败时，`prepare_wechat_publish_gates` 必须抛错，发布不得继续。
- **为什么**：错放过去会把不合规文章提交给平台，轻则被拒，重则账号被处罚。
- **代码位置**：`src/automedia/gates/publish_gate_wiring.py:154`
- **证据**：`tests/test_publish_gate_wiring.py:160`

### H1-6 L1 日志与微信 checklist 必须先于 `PublishEngine`
- **条款**：发布路径的顺序必须是：`prepare_publish_log`（L1）→ `prepare_wechat_publish_gates`（G4/G5）→ `PublishEngine.publish_all`。
- **为什么**：错放过去会在检查前就消耗凭证或发起网络请求，失败后仍可能留下半发布状态。
- **代码位置**：`src/automedia/mcp/tools/publishing.py:187`
- **证据**：`tests/test_publish_gate_wiring.py:160`

---

## H2 数据契约（字段、格式、平台硬约束）

### H2-1 发布日志必须有四个必填字段，平台必须在枚举内
- **条款**：`publish_log` 必须含 `topic`、`content`、`media_paths`、`platform`，且 `platform` ∈ 19 个发布目标。
- **为什么**：错放过去会让下游拿到缺字段或拼错平台名的条目，发布器无法可靠路由。
- **代码位置**：`src/automedia/gates/publish_log_schema.py:56`
- **证据**：`tests/test_publish_log_schema.py:140`

### H2-2 落盘日志损坏时不得当成“空日志”放行
- **条款**：`06_publish/publish_log.json` 存在但不是合法 JSON / 不是 list 或 `{"entries": [...]}` 时，必须抛 `PublishLogGateError`。
- **为什么**：错放过去会把损坏的审计记录当成“没有记录”，然后覆盖写入，丢失失败证据。
- **代码位置**：`src/automedia/gates/publish_log_wiring.py:150`
- **证据**：`tests/test_publish_log_wiring.py:663`

### H2-3 多平台分发必须覆盖声明的平台且不得拆散内容
- **条款**：L3 必须检查 `expected_platforms` 全部存在、没有 `content_platform_map` 式拆分、且 `unified_content` 非空。
- **为什么**：错放过去会得到缺平台的归档或按平台割裂的产物，无法作为统一交付物。
- **代码位置**：`src/automedia/gates/platform_integrity.py:38`
- **证据**：`tests/test_l3_distribute_wiring.py:347`

### H2-4 归档元数据必须含 title / platform / created_at
- **条款**：L2 的 `archive_metadata` 缺任一必填字段时必须失败。
- **为什么**：错放过去会产生无法检索、无法对账的归档。
- **代码位置**：`src/automedia/gates/archive_validation.py:84`
- **证据**：`tests/test_archive_validation.py:237`

### H2-5 事实主张必须能回溯到 `source_data`
- **条款**：G0 必须检查来源域名、关键数字、时间线、引语和实体；无 `source_data` 时只能标 `skipped`，不得声称“事实已核”。
- **为什么**：错放过去会让编造的数字/引语带着“已核查”的外观发布。
- **代码位置**：`src/automedia/gates/fact_check.py:248`
- **证据**：`tests/test_fact_check.py:119`

### H2-6 微信标题不得超长
- **条款**：G4 的 `title_length` 必须拒绝长度 > 9 的标题。
- **为什么**：错放过去会按项目既定微信约束提交超长标题（代码常量就是判定标准）。
- **代码位置**：`src/automedia/gates/wechat_checklist.py:79`
- **证据**：`tests/test_wechat_checklist.py:193`

### H2-7 微信摘要不得超长
- **条款**：G4 的 `digest_length` 必须拒绝长度 > 20 的摘要。
- **为什么**：错放过去会让摘要被平台截断或提交失败，破坏发布形态。
- **代码位置**：`src/automedia/gates/wechat_checklist.py:88`
- **证据**：`tests/test_wechat_checklist.py:212`

### H2-8 微信标签数不得少于 5
- **条款**：G4 的 `tag_count` 必须在 `< 5` 时失败。
- **为什么**：错放过去会发布标签不足的文章，影响平台分发与检索。
- **代码位置**：`src/automedia/gates/wechat_checklist.py:127`
- **证据**：`tests/test_wechat_checklist.py:271`

### H2-9 微信正文图必须在 3–6 张之间
- **条款**：G4 的 `body_image_count` 必须在 `[3, 6]` 之外时失败。
- **为什么**：错放过去会得到图片过少或过多的文章，不符合既定发布规格。
- **代码位置**：`src/automedia/gates/wechat_checklist.py:136`
- **证据**：`tests/test_wechat_checklist.py:283`

### H2-10 微信发布必须有封面
- **条款**：G4 的 `cover_exists` 必须在 `cover_image` 为空时失败。
- **为什么**：错放过去会提交无封面文章，平台侧展示直接残缺。
- **代码位置**：`src/automedia/gates/wechat_checklist.py:119`
- **证据**：`tests/test_wechat_checklist.py:259`

### H2-11 渲染 HTML 的标签必须正确闭合/嵌套
- **条款**：G5 的 `tag_integrity` 必须拒绝错序嵌套和未闭合的成对标签。
- **为什么**：错放过去会把结构损坏的 HTML 交给平台，渲染结果不可控。
- **代码位置**：`src/automedia/gates/html_hard.py:221`
- **证据**：`tests/test_html_hard.py:151`

### H2-12 正文文本节点不得残留 Markdown
- **条款**：G5 的 `no_markdown` 必须在正文文本节点发现 Markdown 时失败（标题内的疑似残留只告警）。
- **为什么**：错放过去会让 `**bold**`、`##` 这类源码直接出现在读者页面。
- **代码位置**：`src/automedia/gates/html_hard.py:253`
- **证据**：`tests/test_html_hard.py:186`

### H2-13 Twitter/X 单条推文不得超过 280 字符
- **条款**：D2 必须把任何 `len(tweet) > 280` 判为失败。
- **为什么**：错放过去会被平台 API 直接拒绝，线程发布中断。
- **代码位置**：`src/automedia/gates/distribution/d2_twitter.py:190`
- **证据**：`tests/test_distribution/test_d2_twitter.py:80`

### H2-14 Twitter/X 发布器必须按 280 字符切分长文
- **条款**：`_split_thread` 必须保证每个 chunk ≤ `TWEET_MAX_CHARS`（280）。
- **为什么**：错放过去会在发布器侧产生超长推文，绕过 D2 的检查。
- **代码位置**：`src/automedia/adapters/platforms/twitter_publisher.py:94`
- **证据**：`tests/test_platform_char_limits.py::test_split_thread_each_chunk_within_limit`、`::test_split_thread_single_short_text_returned_as_is`、`::test_split_thread_boundary_exactly_at_limit`、`::test_split_thread_no_character_explosion`

### H2-15 小红书标题必须截断到 20 字符
- **条款**：小红书发布器必须用 `title[:20]` 作为平台标题。
- **为什么**：错放过去会提交超长标题，平台侧截断点不可控。
- **代码位置**：`src/automedia/adapters/platforms/xiaohongshu_publisher.py:137`
- **证据**：`tests/test_platform_char_limits.py::test_xiaohongshu_title_slice_is_20_chars`、`::test_xiaohongshu_title_slice_semantics`

### H2-16 Instagram 文案上限为 2200 字符
- **条款**：Instagram 发布器必须把 caption 限制在 `IG_CAPTION_MAX_CHARS`（2200）。
- **为什么**：错放过去会被 Graph API 拒绝，整条发布失败。
- **代码位置**：`src/automedia/adapters/platforms/instagram_publisher.py:61`
- **证据**：`tests/test_platform_char_limits.py::test_instagram_caption_within_limit`、`::test_instagram_caption_title_longer_than_limit`、`::test_instagram_caption_empty_body_still_clamped`

---

## H3 幂等去重（重复执行不能产生第二份副作用）

### H3-1 选题标题相似度超过 0.75 视为重复
- **条款**：`TopicDeduplicator.is_duplicate` 必须在标题相似度 `> 0.75` 时返回 `True`。
- **为什么**：错放过去会把同一选题反复入库/发布，流量和品牌都被自己稀释。
- **代码位置**：`src/automedia/pool/dedup.py:34`
- **证据**：`tests/test_dedup.py:38`

### H3-2 热榜采集必须按标题去重且保留首次出现
- **条款**：`HotCollector` 收集结果必须按标题去重，保留第一条。
- **为什么**：错放过去会让同一热榜条目以多个来源重复进入选题池。
- **代码位置**：`src/automedia/pool/collector.py:78`
- **证据**：`tests/test_collector.py:88`

### H3-3 已归档目录不得再次归档
- **条款**：项目目录已以 `_archived` 结尾、或目标 `_archived` 目录已存在时，必须拒绝而不是再次 rename。
- **为什么**：错放过去会产生 `_archived_archived` 嵌套目录，回滚与清理都会失效。
- **代码位置**：`src/automedia/cli/commands/archive.py:100`
- **证据**：`tests/test_cli/test_cli.py:396`

---

## H4 安全边界（越权、泄密、内容禁区）

### H4-1 MCP 路径白名单为空时必须拒绝所有路径
- **条款**：`check_path_allowed` 在有效白名单为空时必须返回 `False`（fail-closed），不得默认放行。
- **为什么**：错放过去等于 MCP 可读写整台机器，一次误调用就能覆盖仓库外文件。
- **代码位置**：`src/automedia/mcp/allowlist.py:244`
- **证据**：`tests/test_mcp/test_allowlist_usability.py:84`

### H4-2 HTTP 形态的 MCP 未配置 token 时必须拒绝启动
- **条款**：`AUTOMEDIA_MCP_TRANSPORT=streamable-http` 且没有 `AUTOMEDIA_MCP_AUTH_TOKEN` 时，必须抛 `ValueError`。
- **为什么**：错放过去会暴露一个无鉴权的 HTTP 工具端点，风险远大于 stdio。
- **代码位置**：`src/automedia/mcp/transport.py:135`
- **证据**：`tests/test_mcp/test_transport_auth.py:40`

### H4-3 凭证库没有主密钥时必须拒绝初始化
- **条款**：`AccountStore` 在既无 `master_key` 参数、又无 `AUTOMEDIA_MASTER_KEY` 时必须抛 `ValueError`；落盘必须走 AES-256-GCM。
- **为什么**：错放过去会把平台凭证以明文或弱保护形式落盘。
- **代码位置**：`src/automedia/accounts/store.py:77`
- **证据**：`tests/test_accounts/test_store.py:432`

### H4-4 配置读取必须对密钥字段脱敏
- **条款**：MCP 配置工具返回的 dict 中，键名含 `key` / `secret` / `password` / `token` 的叶子必须替换为 `***REDACTED***`。
- **为什么**：错放过去会把 API key、app secret 原样回给调用方和日志。
- **代码位置**：`src/automedia/mcp/tools/_shared.py:442`
- **证据**：`tests/test_mcp/test_config_tool.py:65`

### H4-5 微信敏感词必须阻断发布
- **条款**：G4 的 `sensitive_words` 必须在正文命中敏感词表时失败。
- **为什么**：错放过去会提交平台明确禁止的内容，直接触发审核处罚。
- **代码位置**：`src/automedia/gates/wechat_checklist.py:145`
- **证据**：`tests/test_wechat_checklist.py:151`

### H4-6 品牌禁止词必须阻断发布
- **条款**：G3 的 `blocked_words_absent` 必须在正文出现 `brand_profile.blocked_words` 时失败。
- **为什么**：错放过去会发布品牌明确禁用的措辞，属于合规事故。
- **代码位置**：`src/automedia/gates/brand_cta.py:445`
- **证据**：`tests/test_brand_cta.py:136`

### H4-7 业务禁区选题必须由分类器判定并阻断
- **条款**：pre-gate 必须拒绝公益科普、政府工具、投资、金融、娱乐、体育等禁区；LLM 可用时以 `topic_category` 判定，正则只做兜底。
- **为什么**：错放过去会让工作室接下水印级/合规风险话题，人工事后拦截成本更高。
- **代码位置**：`src/automedia/gates/topic_selection.py:376`
- **证据**：`tests/test_topic_selection.py:327`

---

## H5 成本配额（跑飞之前必须自己停）

### H5-1 LLM 供应商链必须有墙钟总预算
- **条款**：`_llm_chain_budget` 必须在 `llm.<task>.total_budget` 或默认 900s 用尽时抛错，不得无限重试。
- **为什么**：错放过去会在供应商故障时把一次任务拖成数小时，烧掉时间和调用额度。
- **代码位置**：`src/automedia/core/llm_client.py:935`
- **证据**：`tests/test_llm_chain_budget.py:63`

### H5-2 G1 的定向改写次数必须有上限
- **条款**：G1 的 LLM-judge 改写必须受 `llm.text_generation.max_rewrite_attempts`（默认 2）约束，超限标记 `non_retryable`。
- **为什么**：错放过去会陷入“改一版再改一版”的无限循环，成本和延迟都失控。
- **代码位置**：`src/automedia/gates/humanizer.py:843`
- **证据**：`tests/gates/test_g1_rewrite_budget.py:62`

### H5-3 内容再生成次数必须有上限
- **条款**：GateEngine 的 level-2 再生成必须受 `max_regenerations`（默认 2）约束，耗尽后记录显式失败。
- **为什么**：错放过去会在质量闸失败后无限重跑 CW，单项目成本无上界。
- **代码位置**：`src/automedia/pipelines/gate_engine.py:302`
- **证据**：`tests/test_gate_engine.py:1026`

### H5-4 截断重试只允许一次且封顶 16000 tokens
- **条款**：`_escalated_budget` 只能把 `max_tokens` 升到 2 倍且不超过 16000；第二次截断必须停止升级。
- **为什么**：错放过去会为“模型把预算全花在思考上”反复加倍，单次调用成本失控。
- **代码位置**：`src/automedia/core/llm_client.py:372`
- **证据**：`tests/test_llm_client_structured_escalation.py:166`

---

## 已删除或明确不做

| 项 | 处置 | 原因 / 代码依据 |
|:--|:--|:--|
| 按美元金额的 LLM 成本硬上限 | 明确不做 | 仓库只有墙钟预算与次数预算（H5-1/H5-2/H5-3），没有 `max_cost` / `cost_cap` 一类配置 |
| 无 `source_data` 时的事实核验 | 明确不做 | G0 返回 `skipped` + `passed=True`，表示“未核验”，不产生事实通过的证据；返回 `verified: false`，下游可据此区分「通过」与「未核验」（`src/automedia/gates/fact_check.py:1121`） |
| 标题措辞、口吻、文章结构的好坏 | 不列为发布硬闸 | 由 G1/G2/G6 这类 `retry` rubric 评分，属于 agent/人的创作判断 |
| 选题价值、受众匹配、发布时间 | 不列为发布硬闸 | 代码只做禁区分类（H4-7）与去重（H3-1），其余归 agent/owner |
| 平台侧最终审核与限流结果 | 不在本仓裁决 | 发布器只做错误分类与有限重试，平台是否通过不在代码控制内（`src/automedia/adapters/publish_engine.py:57`） |
| 用 `--force` / `skip_review` / `on_timeout=approve` 绕过闸门 | 不作为 agent 的默认判断 | 这些是显式人工/配置决定；默认姿态是拒绝（H1-1/H1-3） |

## 与 Agent 的分工

| 判断 | 归谁 | 代码只保证什么 |
|:--|:--|:--|
| 选题方向、受众、发布时机 | agent / owner | 禁区分类 + 标题去重 |
| 标题用词、口吻、段落结构 | agent | 标题长度、摘要长度、CTA/identity、口吻 rubric |
| 事实来源选择与解释框架 | agent | `source_data` 的可追溯性（G0） |
| 用哪个平台、哪个账号 | agent / owner | 平台枚举、路径白名单、凭证预检 |
| 改写到什么程度 | agent | 改写次数与墙钟预算（H5） |
| 最终发布、归档、强制绕过 | 人类 | H0 默认拒绝、归档默认拒绝（H1） |

**一句话**：agent 负责“内容好不好”，代码负责“能不能发、发出去会不会收不回来、有没有越权和跑飞”。
