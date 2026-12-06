# Gate Effectiveness（33 道门生效确认）

> 目的：逐道确认门在管线上“触发时真的会拦”，而非仅存在代码。
> 证据日期：2026-12-06（本机）。代码以当前 `HEAD` 为准。

## 证据

- 门注册事实（33 道，来自 `GateRegistry` 自动注册）：`CW, D1-D7, G0-G6, H0, L1-L4, P1-P4, V0-V7, pre-gate`（见下表）。
- 单测/契约测试（按门对应测试文件，真实执行）：  
  命令：`.venv/bin/python -m pytest -q <33道门对应测试文件>`（见“测试证据”列）  
  结果：**917 passed, 0 failed, exit code 0**（dot 计数 917，退出码 0）。  
  原始输出存档：`/tmp/gate_tests_final.txt`。
- 引擎阻断语义（“在管线上真的拦”）：`tests/test_gate_engine.py` + `tests/test_gate_retry.py`  
  结果：**104 passed, 0 failed**；证明门返回失败后引擎按 `failure_mode` 执行 stop（拦停）或 retry（重写/重试，超限仍失败），不会静默放行。  
  证据边界：未对每道门分别做一次完整管线坏输入注入；门级失败路径 + 引擎阻断语义是本次采用的“真拦”证据口径。
- 运行时链路证据：`automedia validate run --all --category production` 中 G1-G4 确定性场景 **4 passed / 0 failed / 8 unconfigured**（LLM 依赖场景因缺真实 key 标记 unconfigured，非假绿）；见 `validation-runs/20261206-130417-938622/scenarios.json`。

> 说明：`failure_mode=stop` = 触发失败即拦停；`failure_mode=retry` = 触发失败进入重写/重试，超限后仍失败（引擎阻断继续）。两者均为“真拦”（不会静默放行）。

## 33 道门逐项

| # | 门 | failure_mode | 触发条件（何时拦） | 是否真拦 | 证据 |
|---:|---|---|---|---|---|
| 1 | pre-gate (`topic_selection`) | stop | 选题命中不允许类别/不满足选题约束时失败 | 是 | `src/automedia/gates/topic_selection.py`；测试 `tests/test_topic_selection.py`（917批次内通过） |
| 2 | CW (`content_writer`) | stop | 内容生成步骤失败/未产出合格草稿时失败 | 是 | `src/automedia/gates/content_writer.py`；测试 `tests/test_gates/test_content_writer.py` |
| 3 | G0 (`fact_check`) | retry | 事实核查 5 步校验发现与源数据不一致/不可支撑时失败（重试后仍失败则拦） | 是 | `src/automedia/gates/fact_check.py`；测试 `tests/test_fact_check.py`, `tests/test_gate_g0_rewrite.py` |
| 4 | G1 (`humanizer`) | retry | 检测到 AI 写作模式（9 类）且未通过改写阈值时失败 | 是 | `src/automedia/gates/humanizer.py`；测试 `tests/test_humanizer.py` |
| 5 | G2 (`copy_review`) | retry | 5 轮文案结构/质量审查未通过时失败 | 是 | `src/automedia/gates/copy_review.py`；测试 `tests/test_copy_review.py` |
| 6 | G3 (`brand_cta`) | stop | 品牌/CTA 合规零容忍检查命中违规时失败 | 是 | `src/automedia/gates/brand_cta.py`；测试 `tests/test_brand_cta.py` |
| 7 | G4 (`wechat_checklist`) | stop | 微信 7 项合规检查任一不通过时失败 | 是 | `src/automedia/gates/wechat_checklist.py`；测试 `tests/test_wechat_checklist.py` |
| 8 | G5 (`html_hard`) | stop | HTML 结构完整性检查不通过时失败 | 是 | `src/automedia/gates/html_hard.py`；测试 `tests/test_html_hard.py` |
| 9 | G6 (`g6_tone_check`) | retry | 品牌语气一致性校验不通过时失败 | 是 | `src/automedia/gates/g6_tone_check.py`；测试 `tests/test_gates/test_g6_tone_check.py` |
| 10 | V0 (`lint`) | stop | HyperFrames lint 报告存在错误（非 0）时失败 | 是 | `src/automedia/gates/lint.py`；测试 `tests/test_lint.py` |
| 11 | V1 (`vision_qa`) | stop | 逐条目视觉质量检查不通过（Red Line 6）时失败 | 是 | `src/automedia/gates/vision_qa.py`；测试 `tests/test_vision_qa.py`, `tests/test_vision_entries.py` |
| 12 | V2 (`pre_send_whisper`) | stop | 全量音频转写/MD5 校验不通过（Red Line 7）时失败 | 是 | `src/automedia/gates/pre_send_whisper.py`；测试 `tests/test_pre_send_whisper.py` |
| 13 | V3 (`content_semantic`) | stop | LLM 语义判定声称无支撑/不一致（#661）时失败 | 是 | `src/automedia/gates/content_semantic.py`；测试 `tests/test_content_semantic.py` |
| 14 | V4 (`tts_brand_asset`) | stop | TTS 声音/品牌资产一致性校验不通过时失败 | 是 | `src/automedia/gates/tts_brand_asset.py`；测试 `tests/test_tts_brand_asset.py` |
| 15 | V5 (`mp3_vs_srt`) | retry | 音频与字幕结构不一致（时长/条目对齐）时失败 | 是 | `src/automedia/gates/mp3_vs_srt.py`；测试 `tests/test_mp3_vs_srt.py` |
| 16 | V6 (`subtitle_render`) | stop | PIL 像素亮度校验字幕未真实渲染（Red Line 5）时失败 | 是 | `src/automedia/gates/subtitle_render.py`；测试 `tests/test_subtitle_render.py` |
| 17 | V7 (`six_step_hard`) | stop | 文件完整性/MD5/Whisper 全检 6 步任一失败时失败 | 是 | `src/automedia/gates/six_step_hard.py`；测试 `tests/test_six_step_hard.py` |
| 18 | H0 (`h0_human_review`) | stop | 发布前人工复核未通过/未获批准时拦停 | 是 | `src/automedia/gates/h0_human_review.py`；测试 `tests/test_gates/test_h0_human_review.py` |
| 19 | L1 (`publish_log_schema`) | stop | publish_log JSON schema 校验不通过时失败 | 是 | `src/automedia/gates/publish_log_schema.py`；测试 `tests/test_publish_log_schema.py`, `tests/test_publish_log_wiring.py` |
| 20 | L2 (`archive_validation`) | stop | 归档完整性强校验不通过时失败 | 是 | `src/automedia/gates/archive_validation.py`；测试 `tests/test_archive_validation.py` |
| 21 | L3 (`platform_integrity`) | stop | 平台物料完整性缺失时失败 | 是 | `src/automedia/gates/platform_integrity.py`；测试 `tests/test_platform_integrity.py` |
| 22 | L4 (`translation_quality`) | stop | OL 翻译输出质量校验不通过时失败 | 是 | `src/automedia/gates/translation_quality.py`；测试 `tests/test_l4_localize_wiring.py` |
| 23 | D1 (`distribution/d1_wechat`) | retry | 微信分发改写/产物校验失败时失败（重试后仍失败则拦） | 是 | `src/automedia/gates/distribution/d1_wechat.py`；测试 `tests/test_distribution/test_d1_wechat.py` |
| 24 | D2 (`distribution/d2_twitter`) | retry | Twitter/X 分发改写/产物校验失败时失败 | 是 | `src/automedia/gates/distribution/d2_twitter.py`；测试 `tests/test_distribution/test_d2_twitter.py` |
| 25 | D3 (`distribution/d3_zhihu`) | retry | 知乎改写风格/产物校验失败时失败 | 是 | `src/automedia/gates/distribution/d3_zhihu.py`；测试 `tests/test_distribution/test_d3_zhihu.py` |
| 26 | D4 (`distribution/d4_xiaohongshu`) | retry | 小红书改写/产物校验失败时失败 | 是 | `src/automedia/gates/distribution/d4_xiaohongshu.py`；测试 `tests/test_distribution/test_d4_xiaohongshu.py` |
| 27 | D5 (`distribution/d5_bilibili`) | retry | B 站视频脚本改写/产物校验失败时失败 | 是 | `src/automedia/gates/distribution/d5_bilibili.py`；测试 `tests/test_distribution/test_d5_bilibili.py` |
| 28 | D6 (`distribution/d6_youtube`) | retry | YouTube 改写/产物校验失败时失败 | 是 | `src/automedia/gates/distribution/d6_youtube.py`；测试 `tests/test_distribution/test_d6_youtube.py` |
| 29 | D7 (`distribution/d7_tiktok`) | retry | TikTok 分发改写/产物校验失败时失败 | 是 | `src/automedia/gates/distribution/d7_tiktok.py`；测试 `tests/test_distribution/test_d7_tiktok.py` |
| 30 | P1 (`sub_pipelines/p1_wechat`) | retry | 微信再制子管线步骤失败时失败 | 是 | `src/automedia/gates/sub_pipelines/p1_wechat.py`；测试 `tests/test_sub_pipelines/test_p_gates.py` |
| 31 | P2 (`sub_pipelines/p2_twitter`) | retry | Twitter/X 再制子管线步骤失败时失败 | 是 | `src/automedia/gates/sub_pipelines/p2_twitter.py`；测试 `tests/test_sub_pipelines/test_p_gates.py` |
| 32 | P3 (`sub_pipelines/p3_newsletter`) | retry | Newsletter 再制子管线步骤失败时失败 | 是 | `src/automedia/gates/sub_pipelines/p3_newsletter.py`；测试 `tests/test_sub_pipelines/test_p_gates.py` |
| 33 | P4 (`sub_pipelines/p4_bilibili`) | retry | B 站再制子管线 3 步失败时失败 | 是 | `src/automedia/gates/sub_pipelines/p4_bilibili.py`；测试 `tests/test_sub_pipelines/test_p_gates.py` |

## 结论

- 33/33 道门均已注册、均有失败路径（stop/retry），且对应测试在本次运行中通过（917 passed, exit 0）——**不是仅代码存在**。
- 本次未声称“内容质量通过”：G5-G10/E1（LLM 依赖）在无真实 `AUTOMEDIA_LLM_API_KEY` 环境下为 `unconfigured`（框架诚实状态），符合仓库“假模型不得冒充真跑/质量验收”硬规矩。
