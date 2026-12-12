# KNOWN_ISSUES — AutoMedia

本文件记**验证场景为什么不是绿的**（`automedia validate` 的 ⛔ / unconfigured），不记 bug（bug 走 issue）。
每条都带**复发判据**：条件一成立就说明这条过期，必须回来删。

> 来源：套件 2026-12-10 的跨仓矩阵给 AutoMedia 记了 19 个 ⛔（6 环境缺 + 13 测试装置未武装）。
> 2026-12-12 本机复跑 `validate run --all --env-gate report`（169 场景）实测：
> **passed 127 / recovered 1 / failed 0 / unconfigured 41**，记录在
> `validation-runs/20261212-161914-536248/scenarios.json`。unconfigured 41 = 28(LLM key) + 13(本文件第 1 节)。

## 1. 测试装置未武装（13 格 · 环境缺）

这 13 个场景**本身是对的**，它们刻意用 `requires_env` 声明「必须先武装测试装置」，
装置没设时 `--env-gate report` 就把它们记成 `unconfigured`（不是失败）。
⇒ 处置不是改代码，是**设一个环境变量**；变量值没有意义，存在即可。

| # | 场景 | 需要的开关 | 声明位置 | 复发判据 |
|--:|:--|:--|:--|:--|
| 1 | `account-list-cli-behavior` | `AUTOMEDIA_MASTER_KEY=1` | `scenarios/cli/account-list-cli-behavior.yaml:6` | 该开关设为 `1` 后场景能跑到断言 ⇒ 本行删掉；若已设仍 `unconfigured`/失败 ⇒ 属产品问题，提 issue。 |
| 2 | `dep-doctor-missing-ffmpeg` | `AUTOMEDIA_VALIDATION_EXPECT_MISSING_FFMPEG=1` | `scenarios/depconfig/dep-doctor-missing-ffmpeg.yaml:6` | 该开关设为 `1` 后场景能跑到断言 ⇒ 本行删掉；若已设仍 `unconfigured`/失败 ⇒ 属产品问题，提 issue。 |
| 3 | `short-video-journey` | `AUTOMEDIA_VALIDATION_EXPECT_VIDEO_ENGINE=1` | `scenarios/journeys/short-video-journey.yaml:43` | 该开关设为 `1` 后场景能跑到断言 ⇒ 本行删掉；若已设仍 `unconfigured`/失败 ⇒ 属产品问题，提 issue。 |
| 4 | `video-only-journey` | `AUTOMEDIA_VALIDATION_EXPECT_VIDEO_ENGINE=1` | `scenarios/journeys/video_only-journey.yaml:51` | 该开关设为 `1` 后场景能跑到断言 ⇒ 本行删掉；若已设仍 `unconfigured`/失败 ⇒ 属产品问题，提 issue。 |
| 5 | `llm-unavailable-error-quality` | `AUTOMEDIA_VALIDATION_EXPECT_LLM_UNAVAILABLE=1` | `scenarios/recovery/llm-unavailable-error-quality.yaml:6` | 该开关设为 `1` 后场景能跑到断言 ⇒ 本行删掉；若已设仍 `unconfigured`/失败 ⇒ 属产品问题，提 issue。 |
| 6 | `connect-account-masterkey` | `AUTOMEDIA_MASTER_KEY=1` | `scenarios/surface/accounts/connect-account-masterkey.yaml:6` | 该开关设为 `1` 后场景能跑到断言 ⇒ 本行删掉；若已设仍 `unconfigured`/失败 ⇒ 属产品问题，提 issue。 |
| 7 | `disconnect-account-masterkey` | `AUTOMEDIA_MASTER_KEY=1` | `scenarios/surface/accounts/disconnect-account-masterkey.yaml:6` | 该开关设为 `1` 后场景能跑到断言 ⇒ 本行删掉；若已设仍 `unconfigured`/失败 ⇒ 属产品问题，提 issue。 |
| 8 | `disconnect-account-positive` | `AUTOMEDIA_MASTER_KEY=1` | `scenarios/surface/accounts/disconnect-account-positive.yaml:6` | 该开关设为 `1` 后场景能跑到断言 ⇒ 本行删掉；若已设仍 `unconfigured`/失败 ⇒ 属产品问题，提 issue。 |
| 9 | `get-account-health-masterkey` | `AUTOMEDIA_MASTER_KEY=1` | `scenarios/surface/accounts/get-account-health-masterkey.yaml:6` | 该开关设为 `1` 后场景能跑到断言 ⇒ 本行删掉；若已设仍 `unconfigured`/失败 ⇒ 属产品问题，提 issue。 |
| 10 | `get-account-health-positive` | `AUTOMEDIA_MASTER_KEY=1` | `scenarios/surface/accounts/get-account-health-positive.yaml:6` | 该开关设为 `1` 后场景能跑到断言 ⇒ 本行删掉；若已设仍 `unconfigured`/失败 ⇒ 属产品问题，提 issue。 |
| 11 | `list-accounts-masterkey` | `AUTOMEDIA_MASTER_KEY=1` | `scenarios/surface/accounts/list-accounts-masterkey.yaml:6` | 该开关设为 `1` 后场景能跑到断言 ⇒ 本行删掉；若已设仍 `unconfigured`/失败 ⇒ 属产品问题，提 issue。 |
| 12 | `format-output-contract` | `AUTOMEDIA_VALIDATION_EXPECT_ORF=1` | `scenarios/surface/omni/format-output-contract.yaml:6` | 该开关设为 `1` 后场景能跑到断言 ⇒ 本行删掉；若已设仍 `unconfigured`/失败 ⇒ 属产品问题，提 issue。 |
| 13 | `orf-format-output-happy` | `AUTOMEDIA_VALIDATION_EXPECT_ORF=1` | `scenarios/surface/omni/orf-format-output-happy.yaml:6` | 该开关设为 `1` 后场景能跑到断言 ⇒ 本行删掉；若已设仍 `unconfigured`/失败 ⇒ 属产品问题，提 issue。 |

## 2. 运行期环境缺（6 格 · 环境缺）

2026-12-10 那次矩阵里这 6 格是**跑起来之后**才发现环境没有：视频引擎 4 格、`AUTOMEDIA_OL_CONFIG` 1 格、`.env` 1 格。
⚠ **诚实标注**：这 6 格的**场景名没有落进归档**，2026-12-12 复跑时又因缺 `AUTOMEDIA_LLM_API_KEY` 让 28 个 LLM 场景停在 `unconfigured`，
拿不到它们的运行期状态；用 AMD key 单跑 `produce-*` 则先撞 `401 apikey not found`。
所以本节按**能力**而不是按猜测的场景名落文字 —— 每条都能指到代码行，身份等一次**带有效 key 的复跑**补。

| # | 能力格 | 类别 | 文件:行号 | 复发判据 |
|--:|:--|:--|:--|:--|
| 1 | 视频引擎缺 · 第 1/4 格（场景名未归档） | 环境缺（无 HyperFrames） | `src/automedia/cli/commands/run.py:386` | 装了 HyperFrames 后 `⚠ HyperFrames not detected` 不再出现、V0–V7 真跑 ⇒ 删本行。 |
| 2 | 视频引擎缺 · 第 2/4 格（场景名未归档） | 环境缺（无 HyperFrames） | `src/automedia/cli/commands/run.py:551` | 同上 |
| 3 | 视频引擎缺 · 第 3/4 格（场景名未归档） | 环境缺（无 HyperFrames） | `src/automedia/cli/commands/run.py:386` | 同上 |
| 4 | 视频引擎缺 · 第 4/4 格（场景名未归档） | 环境缺（无 HyperFrames） | `src/automedia/cli/commands/run.py:551` | 同上 |
| 5 | OL 翻译步骤（配置缺） | 环境缺（无 `AUTOMEDIA_OL_CONFIG`） | `src/automedia/omni/ol_adapter.py:215` | 设了 `AUTOMEDIA_OL_CONFIG` 或建好 `~/.automedia/omni/ol_config.yaml` 后该步骤能跑 ⇒ 删本行。 |
| 6 | 依赖 `.env` 的配置加载步骤 | 环境缺（无 `.env`） | `src/automedia/core/_import_helpers.py`（keyring/dotenv 懒加载告警路径） | 仓根有 `.env`（或 keyring 可用）后该步骤能跑 ⇒ 删本行。 |

## 3. 不算 ⛔ 的两类（别混进来）

- **凭据缺**：11 个 Easy 平台 + xiaohongshu 的发布格，文字在 `docs/user/platform-capability-matrix.md:13-14` 与各平台 `Recurrence` 列。
- **LLM 未配置**：`missing env: AUTOMEDIA_LLM_API_KEY` 的 28 个场景属于「房间里没有钥匙」，规格里就该显示 `unconfigured`，不占 ⛔ 名额。
