# Changelog

## [1.19.0](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.18.0...automedia-v1.19.0) (2026-12-01)


### Features

* **accounts:** add/rotate/remove surface + master-key lifecycle docs ([#354](https://github.com/1StepMore/AutoMedia/issues/354)) ([83b8526](https://github.com/1StepMore/AutoMedia/commit/83b8526e8b6a39e6fcc6f8bf3b919755f8b42477))
* **accounts:** interactive browser login-capture into the encrypted credential store ([82dc594](https://github.com/1StepMore/AutoMedia/commit/82dc59441a7211ef771c4126225e99da3d38a211)), closes [#353](https://github.com/1StepMore/AutoMedia/issues/353)
* **adapters:** dry-run publish engine, contract suite, credentials matrix ([#465](https://github.com/1StepMore/AutoMedia/issues/465)) ([f359923](https://github.com/1StepMore/AutoMedia/commit/f359923603504f9f383ab0801897e61f62422c33))
* **adapters:** Xiaohongshu browser publish + Easy/Hard platform capability matrix ([#353](https://github.com/1StepMore/AutoMedia/issues/353)) ([df22e39](https://github.com/1StepMore/AutoMedia/commit/df22e395e3ac960df0381a6e52138ae5fd7b8a50))
* **brand:** feed cta_principles to the content-writer gate ([11b8c54](https://github.com/1StepMore/AutoMedia/commit/11b8c54ca8b77596e7e7ce01bcccbd034032ccd9))
* **brand:** let add_brand set gate-consumed fields ([52eaea7](https://github.com/1StepMore/AutoMedia/commit/52eaea7e81c616ecde1ff1fbd8ea7d523701ddf9))
* **cli:** add --skip-review for unattended runs ([71631f0](https://github.com/1StepMore/AutoMedia/commit/71631f0d0a62029a1f1cbf38926d9125d4187b44))
* **cli:** credential-free demo mode for onboarding and smoke tests ([#360](https://github.com/1StepMore/AutoMedia/issues/360)) ([578f69b](https://github.com/1StepMore/AutoMedia/commit/578f69bcf50d3c6c531565fd8c6e2b444fb2a591))
* **doctor:** add vision_slot check to flag text-only vision models ([#649](https://github.com/1StepMore/AutoMedia/issues/649)) ([4537d3d](https://github.com/1StepMore/AutoMedia/commit/4537d3d17712ee2d70073f2993f5496c239564b0))
* **engines:** Azure Speech TTS engine with fallback-chain integration ([#356](https://github.com/1StepMore/AutoMedia/issues/356)) ([2eadb52](https://github.com/1StepMore/AutoMedia/commit/2eadb52fb961ae3dcaa96f77c80b62d2156bbaa6))
* **gap:** 产物位置改由 Agent 自由决定——扫描器认 AUTOMEDIA_PROJECTS_DIR ([2df31ad](https://github.com/1StepMore/AutoMedia/commit/2df31ad64206fd25edc03ab7b38c403b917d63e3))
* **gates:** judge the pre-gate topic category with an LLM (B26/C4) ([#686](https://github.com/1StepMore/AutoMedia/issues/686)) ([3f07664](https://github.com/1StepMore/AutoMedia/commit/3f07664db03af277963d889a053b792452be4d21))
* **gates:** judge the V5 semantic layer instead of reporting a fake pass (B26/C5) ([#688](https://github.com/1StepMore/AutoMedia/issues/688)) ([5d1f420](https://github.com/1StepMore/AutoMedia/commit/5d1f42031b7e8ec00ac61b21adda71a1ed08de2b))
* **gates:** report why a gate skipped and whether its inputs exist ([#315](https://github.com/1StepMore/AutoMedia/issues/315)) ([d58a956](https://github.com/1StepMore/AutoMedia/commit/d58a956db99d45c33164a056c1344562f8d11ecd)), closes [#285](https://github.com/1StepMore/AutoMedia/issues/285)
* **gates:** wire G4/G5 onto the wechat publish path (31/33 -&gt; 33/33) ([#615](https://github.com/1StepMore/AutoMedia/issues/615)) ([80fd049](https://github.com/1StepMore/AutoMedia/commit/80fd049fd359dd4204c1cfa22f2f03061a341d6f))
* **hitl:** return awaiting_review and exit 3 instead of blocking off-TTY ([#108](https://github.com/1StepMore/AutoMedia/issues/108)) ([#111](https://github.com/1StepMore/AutoMedia/issues/111)) ([8b8c8ec](https://github.com/1StepMore/AutoMedia/commit/8b8c8ecb9094b4b516869ce1ab60bf05c5fbeabb))
* **lifecycle:** gate distribution on L3 ([615cced](https://github.com/1StepMore/AutoMedia/commit/615cced93809595fd7eb4b8bbd9a3d6e9a29967d))
* **lifecycle:** gate the archive entry points on L2 ([f4ff3e9](https://github.com/1StepMore/AutoMedia/commit/f4ff3e95a081a5e83e18acaba27b1a54826b7264))
* **lifecycle:** produce publish_log and gate publishing on L1 ([0eaf429](https://github.com/1StepMore/AutoMedia/commit/0eaf4297715369c2767301c20ff31e00122749ea))
* light productization batch — onboarding, platform prompts, remote engines, gap register ([e9d5f76](https://github.com/1StepMore/AutoMedia/commit/e9d5f76661ea3e300d384be7309ac0f961f8d783))
* **mcp:** add authenticated HTTP transport and a working allowlist override ([33d1d03](https://github.com/1StepMore/AutoMedia/commit/33d1d031f29d18d6d8e5c5c1db3e44ca96d2c898))
* **mcp:** persist topic pool by default ([aecfef4](https://github.com/1StepMore/AutoMedia/commit/aecfef4ec26ad4e628c259ebec1898f1137c6932))
* **mcp:** retire the four deprecated tool aliases (68 -&gt; 64 tools) ([#437](https://github.com/1StepMore/AutoMedia/issues/437)) ([170115b](https://github.com/1StepMore/AutoMedia/commit/170115b2e7e230fbbe44c85c977cd25f1a60d1d7))
* **pipeline:** produce the video track before the V gates and report skipped honestly ([380d2fd](https://github.com/1StepMore/AutoMedia/commit/380d2fd8ee2e066f46ee6ddd3b64cb7df106db23))
* **pipelines:** offline keyword extraction behind V3 ([#471](https://github.com/1StepMore/AutoMedia/issues/471)) ([#490](https://github.com/1StepMore/AutoMedia/issues/490)) ([01aa57b](https://github.com/1StepMore/AutoMedia/commit/01aa57b597639db948368375e45d92ba4546c024))
* **pipelines:** pluggable VLM client for V1 frame judging ([#473](https://github.com/1StepMore/AutoMedia/issues/473)) ([#492](https://github.com/1StepMore/AutoMedia/issues/492)) ([9586033](https://github.com/1StepMore/AutoMedia/commit/95860332b7a770670cd740d78982aa04e2d8e148))
* **pipelines:** real lint executor behind V0 — SRT structure, monotonic times, script fields ([#470](https://github.com/1StepMore/AutoMedia/issues/470)) ([#489](https://github.com/1StepMore/AutoMedia/issues/489)) ([71fc193](https://github.com/1StepMore/AutoMedia/commit/71fc193bb4e3c3a793c3c548a3eb9746068b5b46))
* **pipelines:** voice-params producer behind V4 — TTS adapter records actual voice ([#472](https://github.com/1StepMore/AutoMedia/issues/472)) ([#491](https://github.com/1StepMore/AutoMedia/issues/491)) ([89e6917](https://github.com/1StepMore/AutoMedia/commit/89e691782bb57e58ea3bd56f92a11cd1a459a14f))
* **project:** pull standard video asset pack on init ([#265](https://github.com/1StepMore/AutoMedia/issues/265)) ([acd48ac](https://github.com/1StepMore/AutoMedia/commit/acd48ac17963afcdd9986073da9d3977a4d7d6f8))
* **report:** add remediation column to gate-report ([7ae61b9](https://github.com/1StepMore/AutoMedia/commit/7ae61b93f4307c52b7b2c7be362676e48a44eb61))
* **report:** self-contained HTML gate report ([16c149b](https://github.com/1StepMore/AutoMedia/commit/16c149b863384973c7e338b6434faa9fdbd0d1b0))
* **topics:** persist research_topics into the pool ([e0b8224](https://github.com/1StepMore/AutoMedia/commit/e0b82249e099474ff5840ae5b0534433af47e5a5))
* **trace:** stamp the in-flight correlation id onto MCP tool responses ([b1c48a0](https://github.com/1StepMore/AutoMedia/commit/b1c48a0ebd4f4fdbca2f303ca8bd821b5d666daf)), closes [#13](https://github.com/1StepMore/AutoMedia/issues/13)
* **ui:** minimal local web UI over the SDK ([#358](https://github.com/1StepMore/AutoMedia/issues/358)) ([6b3d4b1](https://github.com/1StepMore/AutoMedia/commit/6b3d4b1cfbef74c8de5404de2b4eac3c725f9451))
* **validation:** gate scenario threshold changes behind a waiver ledger (A7) ([f1081a0](https://github.com/1StepMore/AutoMedia/commit/f1081a0ce580f68705164f092d8af00f55aca59f))
* **validation:** orientation-agnostic 1080p floor for expect.media ([#656](https://github.com/1StepMore/AutoMedia/issues/656)) ([54145a1](https://github.com/1StepMore/AutoMedia/commit/54145a1ff5d7f4619c584a8e2a0a904600d64590))
* **validation:** prove production artifacts end to end ([#329](https://github.com/1StepMore/AutoMedia/issues/329)) ([9255242](https://github.com/1StepMore/AutoMedia/commit/925524298eb2651e07c072014915d927260a5abc))
* **video:** fail instead of silently degrading to slideshow, unify V-gate criteria ([#414](https://github.com/1StepMore/AutoMedia/issues/414)) ([#439](https://github.com/1StepMore/AutoMedia/issues/439)) ([ef436e4](https://github.com/1StepMore/AutoMedia/commit/ef436e4a706de080eeed6fda1f35c12d8f53122b))
* **video:** narration-aligned multi-scene hyperframes with motion-grammar templates ([#351](https://github.com/1StepMore/AutoMedia/issues/351)) ([bc1048a](https://github.com/1StepMore/AutoMedia/commit/bc1048a2a19d10f23a308ca8a4a145f80da94f23))
* **video:** remotion-track engine with WSL renderer + engine selection switch ([#351](https://github.com/1StepMore/AutoMedia/issues/351)) ([96cce09](https://github.com/1StepMore/AutoMedia/commit/96cce09d3817c07450e6368fe565dce314af77f5))
* **vision:** make the VLM channel configurable (headers + max_tokens) for DeepSeek-V4.1-Flash ([#674](https://github.com/1StepMore/AutoMedia/issues/674)) ([de7fb4d](https://github.com/1StepMore/AutoMedia/commit/de7fb4d7d5391fd75f0ed2cc005402f600fb5b89))


### Bug Fixes

* **asr:** settle HF_ENDPOINT to hf-mirror before whisper model downloads ([#512](https://github.com/1StepMore/AutoMedia/issues/512)) ([#514](https://github.com/1StepMore/AutoMedia/issues/514)) ([7890807](https://github.com/1StepMore/AutoMedia/commit/7890807826300649f02590ba5505bd9db1d88e42))
* **brand:** read the correct aliases key ([dfeb8be](https://github.com/1StepMore/AutoMedia/commit/dfeb8becf31bea2978cdc2929ac3e529c85c491b))
* **changelog:** drop the hand-written [1.8.0] section before release ([#113](https://github.com/1StepMore/AutoMedia/issues/113)) ([895f5af](https://github.com/1StepMore/AutoMedia/commit/895f5af5399520d338a90e943dabb754dd12acb7))
* **changelog:** restore the 1.9.0 section to the commits it actually shipped ([#258](https://github.com/1StepMore/AutoMedia/issues/258)) ([b4eb081](https://github.com/1StepMore/AutoMedia/commit/b4eb08165459414c20cd2f615d3cb2396dcc5f8a))
* **ci:** pin uv, bound the lock's Python range, and floor anyio ([#94](https://github.com/1StepMore/AutoMedia/issues/94)) ([392809b](https://github.com/1StepMore/AutoMedia/commit/392809bf98e139398af12101f8689c8211c11fe8))
* **ci:** pin uv, bound the lock's Python range, and floor anyio ([#94](https://github.com/1StepMore/AutoMedia/issues/94)) ([8d0c2eb](https://github.com/1StepMore/AutoMedia/commit/8d0c2eba978128e07529536d3ba1a60ba995f810))
* **ci:** scope the uv lock to Linux/py3.13 and bump anyio for the nightly ([#91](https://github.com/1StepMore/AutoMedia/issues/91)) ([847b447](https://github.com/1StepMore/AutoMedia/commit/847b447c636ef676244e3ec32de95fba8ce87688))
* **ci:** scope the uv lock to Linux/py3.13 and bump anyio for the nightly ([#91](https://github.com/1StepMore/AutoMedia/issues/91)) ([fbafcc7](https://github.com/1StepMore/AutoMedia/commit/fbafcc7315191ecef1d4bd6a0aa163d7abbc7be4))
* **ci:** stop the publish workflow racing itself on every release ([#114](https://github.com/1StepMore/AutoMedia/issues/114)) ([b04f58f](https://github.com/1StepMore/AutoMedia/commit/b04f58f0be430d0d6f559ca039ea6711fd06bb3a))
* **cli:** judge doctor fallback completeness the way the runtime resolves keys ([#101](https://github.com/1StepMore/AutoMedia/issues/101)) ([3d881bb](https://github.com/1StepMore/AutoMedia/commit/3d881bb66ea5013a86f83f4a07c743e2587f63ee))
* **cli:** judge doctor fallback completeness the way the runtime resolves keys ([#101](https://github.com/1StepMore/AutoMedia/issues/101)) ([fa26731](https://github.com/1StepMore/AutoMedia/commit/fa26731c33e2004ac8eeda396ef443bf7976e863))
* **cli:** non-zero exit on gate failure ([a1e2f67](https://github.com/1StepMore/AutoMedia/commit/a1e2f6763ca8a2411f345b7947b6eb77b4b6275b))
* **cli:** pin demo image chain to the local Pillow engine ([#698](https://github.com/1StepMore/AutoMedia/issues/698)) ([#700](https://github.com/1StepMore/AutoMedia/issues/700)) ([9a9413a](https://github.com/1StepMore/AutoMedia/commit/9a9413ac32bb90705d4590d29e14033dbb7deffd))
* **cli:** refuse to emit MCP config when the mcp extra is missing ([#702](https://github.com/1StepMore/AutoMedia/issues/702)) ([#708](https://github.com/1StepMore/AutoMedia/issues/708)) ([a9a14a0](https://github.com/1StepMore/AutoMedia/commit/a9a14a0ed524cbd043395b3aef0ae2fbd9a43c5b))
* **cli:** reject bad --mode in a callback so typer 0.29 works ([#457](https://github.com/1StepMore/AutoMedia/issues/457)) ([9f27048](https://github.com/1StepMore/AutoMedia/commit/9f270480129d5addb1320303ffa8e0a766edc5ab))
* **cli:** render lazily-registered commands under their real names ([#696](https://github.com/1StepMore/AutoMedia/issues/696)) ([#697](https://github.com/1StepMore/AutoMedia/issues/697)) ([e67d1a4](https://github.com/1StepMore/AutoMedia/commit/e67d1a489418d8369e046b501b4ede076441df9f))
* **cli:** report an unconfigured account store instead of a traceback ([#706](https://github.com/1StepMore/AutoMedia/issues/706)) ([#707](https://github.com/1StepMore/AutoMedia/issues/707)) ([26b494c](https://github.com/1StepMore/AutoMedia/commit/26b494ca21e63ada51308a06fe2a208b46342da8))
* **cli:** resolve --platform for run so short-video uses the douyin script template ([#630](https://github.com/1StepMore/AutoMedia/issues/630)) ([#636](https://github.com/1StepMore/AutoMedia/issues/636)) ([dc5a1e7](https://github.com/1StepMore/AutoMedia/commit/dc5a1e708112625e36e4b5b15c7eae621bad926d))
* **config:** honor AUTOMEDIA_CONFIG_DIR in load_config layers 3/4/5 ([#478](https://github.com/1StepMore/AutoMedia/issues/478)) ([#486](https://github.com/1StepMore/AutoMedia/issues/486)) ([14a5063](https://github.com/1StepMore/AutoMedia/commit/14a5063ec67b787bf9a0b610c74d144826821043))
* **config:** stop the stale pipeline.image.comfyui block masking engines ([#164](https://github.com/1StepMore/AutoMedia/issues/164)) ([#165](https://github.com/1StepMore/AutoMedia/issues/165)) ([2ba0254](https://github.com/1StepMore/AutoMedia/commit/2ba02549e2bfa038bb09c10a122e035cc43bb709))
* **core:** .env 惰性加载，import 期不再污染 os.environ（[#207](https://github.com/1StepMore/AutoMedia/issues/207)） ([#218](https://github.com/1StepMore/AutoMedia/issues/218)) ([19dd582](https://github.com/1StepMore/AutoMedia/commit/19dd5824a5f30a2a16bebdb24a272e2d60037c57))
* **core:** declare SHA1 slug digest as non-security in project.py ([#234](https://github.com/1StepMore/AutoMedia/issues/234)) ([c85f689](https://github.com/1StepMore/AutoMedia/commit/c85f689a1255c5b83d16ff253f6148c157c5c461))
* **core:** give the project layout one source of truth ([#312](https://github.com/1StepMore/AutoMedia/issues/312)) ([26568da](https://github.com/1StepMore/AutoMedia/commit/26568da3d03635d8f38d6fa248c42c6d0b2c9af3)), closes [#284](https://github.com/1StepMore/AutoMedia/issues/284)
* **core:** guard POSIX-only pwd lookup with sys.platform so win32 mypy passes ([#547](https://github.com/1StepMore/AutoMedia/issues/547)) ([#549](https://github.com/1StepMore/AutoMedia/issues/549)) ([66468f9](https://github.com/1StepMore/AutoMedia/commit/66468f9fdb693b49fdba296236407949b493a0a2))
* **core:** name the empty provider when model config is corrupted ([#467](https://github.com/1StepMore/AutoMedia/issues/467)) ([#485](https://github.com/1StepMore/AutoMedia/issues/485)) ([c5c1874](https://github.com/1StepMore/AutoMedia/commit/c5c1874ab69d6040d3269bc1a5784c6a98cb6208))
* **core:** pin UTF-8 and atomic writes for pipeline_md5.json (T2-1) ([ff8b6f7](https://github.com/1StepMore/AutoMedia/commit/ff8b6f70faf08e12eb1e47581f2da7d3d443b885))
* **core:** report .env resolution and warn on HOME mismatch ([#542](https://github.com/1StepMore/AutoMedia/issues/542)) ([#544](https://github.com/1StepMore/AutoMedia/issues/544)) ([d54b4ea](https://github.com/1StepMore/AutoMedia/commit/d54b4eaebc8bd45fa952ae9c2c67c47ac6b2238f))
* **core:** 素材库默认路径不再写死开发机绝对路径 ([#729](https://github.com/1StepMore/AutoMedia/issues/729)) ([#730](https://github.com/1StepMore/AutoMedia/issues/730)) ([0082d26](https://github.com/1StepMore/AutoMedia/commit/0082d26dc9cc14c709b9131eacfdce6633bd1b15))
* **cron:** --due dispatch and fire pool bridge ([8dfe128](https://github.com/1StepMore/AutoMedia/commit/8dfe128da03cf7e2e5003bd57efd5cdb4ea9cd1f))
* **cw:** 品牌语气/身份注入改用 schema 字段名 + CTA 口径对齐 ([#149](https://github.com/1StepMore/AutoMedia/issues/149)) ([a0cbd15](https://github.com/1StepMore/AutoMedia/commit/a0cbd1565f2a8c2bbb69dff313c893a73d5c93c4))
* **deps:** bump Pillow to 13 for pip-audit ([#254](https://github.com/1StepMore/AutoMedia/issues/254)) ([9b2dbcc](https://github.com/1StepMore/AutoMedia/commit/9b2dbccb61f721f305a7eb0fae7b1674a21a23ad))
* **deps:** correct the openai extra bound rationale in pyproject.toml ([#177](https://github.com/1StepMore/AutoMedia/issues/177)) ([fe56e70](https://github.com/1StepMore/AutoMedia/commit/fe56e706cc1801169d20ca9143eccbda76d78c6f))
* **deps:** declare tzdata on Windows so pytest collection survives ([#734](https://github.com/1StepMore/AutoMedia/issues/734)) ([11d4333](https://github.com/1StepMore/AutoMedia/commit/11d4333d8f7276f7eabb7c2b0876d3c2caf99c5d)), closes [#732](https://github.com/1StepMore/AutoMedia/issues/732)
* **doctor:** bounded LLM probe; stop the false-positive ([81491aa](https://github.com/1StepMore/AutoMedia/commit/81491aa579c9eab3f3d059a0c102f1813b9bb562))
* **engines:** comfyui 出图改走原生分辨率 + ESRGAN 放大（修图文轨崩坏与超时） ([#161](https://github.com/1StepMore/AutoMedia/issues/161)) ([dcc145a](https://github.com/1StepMore/AutoMedia/commit/dcc145abf823b744a32b9cb0a225558b60c5eef6))
* **engines:** fall back to next video engine on retryable failures ([#576](https://github.com/1StepMore/AutoMedia/issues/576)) ([#581](https://github.com/1StepMore/AutoMedia/issues/581)) ([7e7b063](https://github.com/1StepMore/AutoMedia/commit/7e7b063506bfbbb68a82573905e8e3b7c054d54e))
* **engines:** fallback cards draw topic copy, never SD quality tags ([#463](https://github.com/1StepMore/AutoMedia/issues/463)) ([#484](https://github.com/1StepMore/AutoMedia/issues/484)) ([f2679c3](https://github.com/1StepMore/AutoMedia/commit/f2679c3665daebb2f00f56ecdfde505fb12d488b))
* **engines:** hyperframes 引擎按真实 CLI 接口调用（位置参数 + cli_path/npx 解析） ([#162](https://github.com/1StepMore/AutoMedia/issues/162)) ([#163](https://github.com/1StepMore/AutoMedia/issues/163)) ([8c433ad](https://github.com/1StepMore/AutoMedia/commit/8c433ad0b53e41a042025a59d301aa0cdfb2e163))
* **engines:** hyperframes 默认超时 3600s + 超时终止整棵进程树 ([#584](https://github.com/1StepMore/AutoMedia/issues/584)) ([7255940](https://github.com/1StepMore/AutoMedia/commit/7255940beab8758a9ad367d83d91d1c7494241f0))
* **engines:** inject pinned ffmpeg/ffprobe dirs into hyperframes PATH ([#575](https://github.com/1StepMore/AutoMedia/issues/575)) ([#583](https://github.com/1StepMore/AutoMedia/issues/583)) ([7c503e9](https://github.com/1StepMore/AutoMedia/commit/7c503e9e8f55c9bd83177dd8b1dda67af2d137cb))
* **engines:** lead the TTS chain with azure-tts and record provenance ([#630](https://github.com/1StepMore/AutoMedia/issues/630)) ([#641](https://github.com/1StepMore/AutoMedia/issues/641)) ([fb8db14](https://github.com/1StepMore/AutoMedia/commit/fb8db14314bee9443ce2cb852a9099eef8debd42))
* **engines:** pin asr-faster below av 19 and probe decoding ([#332](https://github.com/1StepMore/AutoMedia/issues/332)) ([#338](https://github.com/1StepMore/AutoMedia/issues/338)) ([05b6af0](https://github.com/1StepMore/AutoMedia/commit/05b6af05b6b6e7e0fe83cdb4b634ed9ca9a8b86a))
* **engines:** raise Azure TTS default output to 192 kbps (AutoMedia[#603](https://github.com/1StepMore/AutoMedia/issues/603)) ([#604](https://github.com/1StepMore/AutoMedia/issues/604)) ([ab92677](https://github.com/1StepMore/AutoMedia/commit/ab926771497f4fd4fd7e1a30a51513be4a34ed18))
* **engines:** replace glob slideshow input with a concat list ([#505](https://github.com/1StepMore/AutoMedia/issues/505)) ([#506](https://github.com/1StepMore/AutoMedia/issues/506)) ([d85ea0f](https://github.com/1StepMore/AutoMedia/commit/d85ea0f2da3de74249fe54107c1953b6d998b99b))
* **engines:** resolve ffmpeg/ffprobe from the own tools dir and pin discoveries ([#510](https://github.com/1StepMore/AutoMedia/issues/510)) ([#513](https://github.com/1StepMore/AutoMedia/issues/513)) ([2e2cc4f](https://github.com/1StepMore/AutoMedia/commit/2e2cc4f6576e87b79cf70250388df0f4f1b0310a))
* **engines:** video chain fallback + job-level blocked_by for missing renders ([#476](https://github.com/1StepMore/AutoMedia/issues/476)) ([#488](https://github.com/1StepMore/AutoMedia/issues/488)) ([7f5be3b](https://github.com/1StepMore/AutoMedia/commit/7f5be3b4d604fc25b6dd29242ae9344965188d70))
* **engines:** warn when a configured chain candidate is dropped ([#541](https://github.com/1StepMore/AutoMedia/issues/541)) ([#543](https://github.com/1StepMore/AutoMedia/issues/543)) ([77aac2c](https://github.com/1StepMore/AutoMedia/commit/77aac2c23defaa4ccb44b3e45a80fa61fae19ae0))
* **g0:** share the HOOK CLAIMS ban list and add deterministic hedged criteria ([#520](https://github.com/1StepMore/AutoMedia/issues/520)) ([#528](https://github.com/1StepMore/AutoMedia/issues/528)) ([310a1a2](https://github.com/1StepMore/AutoMedia/commit/310a1a2151659f19fbe79157b9d93280ad5d108c))
* **g3:** drop the industry wordlist that gated brand identity ([5e82e59](https://github.com/1StepMore/AutoMedia/commit/5e82e5942963d1a307d14d61c289b70b527929f2))
* **g3:** 品牌身份判定改用档案声明值，未声明时回退默认短语 ([#146](https://github.com/1StepMore/AutoMedia/issues/146)) ([8caae26](https://github.com/1StepMore/AutoMedia/commit/8caae26545f7aa593f3800dae53ccfd15f65a5d3))
* **gap:** scan_projects 支持 extra_root + --scan-root CLI 参数 ([cc2083b](https://github.com/1StepMore/AutoMedia/commit/cc2083b4303aafb3c13b3cd8aa67d1cd53f7dc8b))
* **gate-report:** name the failing check when a gate has no error ([#477](https://github.com/1StepMore/AutoMedia/issues/477)) ([#479](https://github.com/1StepMore/AutoMedia/issues/479)) ([9bc5352](https://github.com/1StepMore/AutoMedia/commit/9bc5352e49bfdea344f5b8ad3e4131f0afefb5af))
* **gates:** cap G1 targeted rewrite with budget, no-progress stop and 180s timeout ([#651](https://github.com/1StepMore/AutoMedia/issues/651)) ([#653](https://github.com/1StepMore/AutoMedia/issues/653)) ([39f0874](https://github.com/1StepMore/AutoMedia/commit/39f0874cddbfbdf02a652855062f51c63e199923))
* **gates:** demand the exact [TIMESTAMP] literal so P4 retries converge ([#608](https://github.com/1StepMore/AutoMedia/issues/608)) ([e88f5a6](https://github.com/1StepMore/AutoMedia/commit/e88f5a6fa6e752375e5fe11718ca7e476cb1d39e))
* **gates:** G0 无出处数字先重写一次，仍失败才拦停 + 生成侧限制仅用来源数字（[#219](https://github.com/1StepMore/AutoMedia/issues/219)） ([#224](https://github.com/1StepMore/AutoMedia/issues/224)) ([d4c2a99](https://github.com/1StepMore/AutoMedia/commit/d4c2a9913f6016a4bd3b57aca80385c6d6de9919))
* **gates:** G3 tolerates dict/list/None brand_identity instead of crashing ([#460](https://github.com/1StepMore/AutoMedia/issues/460)) ([#480](https://github.com/1StepMore/AutoMedia/issues/480)) ([048eb62](https://github.com/1StepMore/AutoMedia/commit/048eb627258c19ffed01993fe8ea9a2d8d231445))
* **gates:** G3 品牌身份改为「首段出现一次」判据 + 未声明时 skip（[#202](https://github.com/1StepMore/AutoMedia/issues/202)） ([#211](https://github.com/1StepMore/AutoMedia/issues/211)) ([22957ae](https://github.com/1StepMore/AutoMedia/commit/22957ae6a1555043fced68dddc35c72f356969a7))
* **gates:** give G1 judge failures a real targeted rewrite ([#640](https://github.com/1StepMore/AutoMedia/issues/640), plan A) ([#650](https://github.com/1StepMore/AutoMedia/issues/650)) ([3e24c55](https://github.com/1StepMore/AutoMedia/commit/3e24c553d4980c4358086c1035b4e8c154331ec2))
* **gates:** hedge hook-claim tokens deterministically after the G0 rewrite (AutoMedia[#598](https://github.com/1StepMore/AutoMedia/issues/598)) ([#601](https://github.com/1StepMore/AutoMedia/issues/601)) ([6db80f9](https://github.com/1StepMore/AutoMedia/commit/6db80f98fac9e71171b29f2403ca3ad518093372))
* **gates:** hedge outcome-promise tokens at the image-track publish boundary ([#623](https://github.com/1StepMore/AutoMedia/issues/623)) ([8c9869c](https://github.com/1StepMore/AutoMedia/commit/8c9869c5516619b7adba50f944f9b07dac762e74))
* **gates:** judge V3 semantic consistency with an LLM, keep word-list numbers advisory ([#661](https://github.com/1StepMore/AutoMedia/issues/661)) ([cdaf261](https://github.com/1StepMore/AutoMedia/commit/cdaf261ba7c7dae0c4486b9bee0c8dac52dd908b))
* **gates:** judge V5 by cue anchoring, order and residue, not similarity ([#469](https://github.com/1StepMore/AutoMedia/issues/469)) ([#475](https://github.com/1StepMore/AutoMedia/issues/475)) ([885e55b](https://github.com/1StepMore/AutoMedia/commit/885e55b06b2f2b583f3cddd674b3257b3c64cbcb))
* **gates:** level-2 media stage, Chinese copy judgement, script identity window ([#374](https://github.com/1StepMore/AutoMedia/issues/374), [#375](https://github.com/1StepMore/AutoMedia/issues/375), [#379](https://github.com/1StepMore/AutoMedia/issues/379)) ([#385](https://github.com/1StepMore/AutoMedia/issues/385)) ([72dd49e](https://github.com/1StepMore/AutoMedia/commit/72dd49e4fe6b55a91c60584ef55f74a9605bd0aa))
* **gates:** make the engine verdict an aggregate, not a latch ([6337484](https://github.com/1StepMore/AutoMedia/commit/6337484f93e21924ce722d5c328fd1e7e11f2b4e))
* **gates:** make V7 MD5 verification recompute the actual digest ([#274](https://github.com/1StepMore/AutoMedia/issues/274)) ([4f40432](https://github.com/1StepMore/AutoMedia/commit/4f4043280a83ae137deb600fa7d1c6c41727bb53)), closes [#270](https://github.com/1StepMore/AutoMedia/issues/270)
* **gates:** narrow L2 Red Line 8 exemption to archive_status only (AutoMedia[#587](https://github.com/1StepMore/AutoMedia/issues/587)) ([#592](https://github.com/1StepMore/AutoMedia/issues/592)) ([12f597a](https://github.com/1StepMore/AutoMedia/commit/12f597a013aac3c65a0eb47e918dec7a5d5ab8b6))
* **gates:** record per-entry vision-qa evidence for V1 pass and fail ([#638](https://github.com/1StepMore/AutoMedia/issues/638)) ([#643](https://github.com/1StepMore/AutoMedia/issues/643)) ([59637ce](https://github.com/1StepMore/AutoMedia/commit/59637ceda158d494f70f8f0b4807b470a7b00772))
* **gates:** record unreadable VLM verdicts as unjudged, not unrelated ([#638](https://github.com/1StepMore/AutoMedia/issues/638)) ([#645](https://github.com/1StepMore/AutoMedia/issues/645)) ([71e3af9](https://github.com/1StepMore/AutoMedia/commit/71e3af9f436acd59b84a175af76d60b655e0e010))
* **gates:** report V1 review instead of pass on partial vision coverage ([#498](https://github.com/1StepMore/AutoMedia/issues/498)) ([#503](https://github.com/1StepMore/AutoMedia/issues/503)) ([9fc5a3d](https://github.com/1StepMore/AutoMedia/commit/9fc5a3db44deeed638a540996d5c1855aa6fb379))
* **gates:** rewrite Chinese officialese words so G1 retries converge (AutoMedia[#594](https://github.com/1StepMore/AutoMedia/issues/594)) ([#595](https://github.com/1StepMore/AutoMedia/issues/595)) ([3e0d60f](https://github.com/1StepMore/AutoMedia/commit/3e0d60f036b45f03c983cdac7bb92b13c7227c6e))
* **gates:** scope G0 plausibility to verifiable assertions and stop cascade-skipping downstream gates ([#626](https://github.com/1StepMore/AutoMedia/issues/626)) ([#634](https://github.com/1StepMore/AutoMedia/issues/634)) ([fee6226](https://github.com/1StepMore/AutoMedia/commit/fee6226997f924b0221bd731f37eadea20778381))
* **gates:** skip copy review when the mode has no article ([#335](https://github.com/1StepMore/AutoMedia/issues/335)) ([#339](https://github.com/1StepMore/AutoMedia/issues/339)) ([29d9b6a](https://github.com/1StepMore/AutoMedia/commit/29d9b6a325fb17b918f48ed0fcf88baf91bcc25c))
* **gates:** split long CJK sentences during G2 rewrite so retries converge (AutoMedia[#597](https://github.com/1StepMore/AutoMedia/issues/597)) ([#600](https://github.com/1StepMore/AutoMedia/issues/600)) ([b0f4a12](https://github.com/1StepMore/AutoMedia/commit/b0f4a12a9985787d59c24bdb0e22481bb65460c4))
* **gates:** stop empty quality retries when G1 LLM judge marks non-retryable ([#640](https://github.com/1StepMore/AutoMedia/issues/640)) ([#642](https://github.com/1StepMore/AutoMedia/issues/642)) ([74e288a](https://github.com/1StepMore/AutoMedia/commit/74e288ac1f416dcd4f222d42bcb03e388718832d))
* **gates:** surface why a gate failed in history and logs ([#452](https://github.com/1StepMore/AutoMedia/issues/452)) ([aba8a0e](https://github.com/1StepMore/AutoMedia/commit/aba8a0ec7bda48c748ee09eaeaeff13b80fd8c0e)), closes [#442](https://github.com/1StepMore/AutoMedia/issues/442)
* **gates:** 判定 V5 字幕以旁白原文为基准，ASR 降为独立诊断项（[#392](https://github.com/1StepMore/AutoMedia/issues/392)） ([#400](https://github.com/1StepMore/AutoMedia/issues/400)) ([5717715](https://github.com/1StepMore/AutoMedia/commit/5717715f405f5195c01e88752324b5df652903e9))
* **gates:** 给 writer prompt 补上品牌名指令，与 G3 brand_name_present 配对 ([#236](https://github.com/1StepMore/AutoMedia/issues/236)) ([#238](https://github.com/1StepMore/AutoMedia/issues/238)) ([4851660](https://github.com/1StepMore/AutoMedia/commit/48516603677479e097d4570a2bc51e2f058b9c12))
* **gates:** 识别中文 CTA + 旁白/字幕剔除舞台提示（[#388](https://github.com/1StepMore/AutoMedia/issues/388), [#390](https://github.com/1StepMore/AutoMedia/issues/390)） ([#396](https://github.com/1StepMore/AutoMedia/issues/396)) ([2367ab9](https://github.com/1StepMore/AutoMedia/commit/2367ab96d66c0f711c2c119f1894de398bfdfdab))
* **hitl:** make an H0 review pause resolvable, bounded, and fail-closed ([#105](https://github.com/1StepMore/AutoMedia/issues/105)) ([7dae1a4](https://github.com/1StepMore/AutoMedia/commit/7dae1a448aeaa5d194868cb1f79ea30e01187567))
* **hitl:** make the live-HITL marker per-run so runs cannot read each other's marker ([27a5f64](https://github.com/1StepMore/AutoMedia/commit/27a5f64c63c5f41176be9a7f43bda49d3db5b526)), closes [#17](https://github.com/1StepMore/AutoMedia/issues/17)
* **hitl:** never report a successful review for a finished pipeline (T2-3) ([d1a3a48](https://github.com/1StepMore/AutoMedia/commit/d1a3a48c2ed6075ac14eff2ba2b7b34ece52c1c4))
* **hitl:** scope awaiting-gate history scan to the rerun's project id ([#507](https://github.com/1StepMore/AutoMedia/issues/507)) ([#509](https://github.com/1StepMore/AutoMedia/issues/509)) ([f737130](https://github.com/1StepMore/AutoMedia/commit/f737130a43073d11896fdf55dc60a58630d92f49))
* **hooks:** enforce the GateHook readonly contract ([#294](https://github.com/1StepMore/AutoMedia/issues/294)) ([f458598](https://github.com/1StepMore/AutoMedia/commit/f4585988da6b25be4b7a5542486f540b0071b31d)), closes [#278](https://github.com/1StepMore/AutoMedia/issues/278)
* **hyperframes:** render at the platform frame size and verify the output ([#511](https://github.com/1StepMore/AutoMedia/issues/511)) ([#519](https://github.com/1StepMore/AutoMedia/issues/519)) ([c903d8e](https://github.com/1StepMore/AutoMedia/commit/c903d8ef9a53316d991c023ad859703533913195))
* **lifecycle:** real source_lang + advisory L4 in MCP localize ([398daea](https://github.com/1StepMore/AutoMedia/commit/398daeaf41628d6d471b4f6bffe5862e8221c6af))
* **lint:** resolve vulture findings and stale mypy ignores ([#88](https://github.com/1StepMore/AutoMedia/issues/88)) ([86836b1](https://github.com/1StepMore/AutoMedia/commit/86836b1354abf8c0d265fdd8aa95beef8187aaae))
* **lint:** resolve vulture findings via whitelist and drop stale mypy ignores ([#88](https://github.com/1StepMore/AutoMedia/issues/88)) ([0a41523](https://github.com/1StepMore/AutoMedia/commit/0a4152302511dfe5427679e5c28e08f5834641cc))
* **llm:** add the thinking-disable pathway via extra_body ([#525](https://github.com/1StepMore/AutoMedia/issues/525)) ([#527](https://github.com/1StepMore/AutoMedia/issues/527)) ([368d1da](https://github.com/1StepMore/AutoMedia/commit/368d1da4f006c4043f9a8c7fedf1891377f06e7d))
* **llm:** bound structured-completion wall-clock and consume llm timeout ([#621](https://github.com/1StepMore/AutoMedia/issues/621)) ([#622](https://github.com/1StepMore/AutoMedia/issues/622)) ([19305ea](https://github.com/1StepMore/AutoMedia/commit/19305ea33b4c14c938fe3fef6223403f9b278eea))
* **llm:** escalate truncated empty completions and record provenance ([#624](https://github.com/1StepMore/AutoMedia/issues/624)) ([e4abbdf](https://github.com/1StepMore/AutoMedia/commit/e4abbdfadef419fc6bbdcf1cd9f6896d00938326))
* **llm:** escalate truncated structured outputs and record provenance ([#625](https://github.com/1StepMore/AutoMedia/issues/625)) ([#631](https://github.com/1StepMore/AutoMedia/issues/631)) ([b97459e](https://github.com/1StepMore/AutoMedia/commit/b97459eca5aaef07697fc8502756333d362dedf6))
* **llm:** fallback 分支丢掉 timeout，AUTOMEDIA_LLM_TIMEOUT 在兜底链上不生效 ([#733](https://github.com/1StepMore/AutoMedia/issues/733)) ([#738](https://github.com/1StepMore/AutoMedia/issues/738)) ([bc26211](https://github.com/1StepMore/AutoMedia/commit/bc26211851b385a3471bd39d164506c8a53ff5d6))
* **llm:** map AUTOMEDIA_LLM_TIMEOUT to llm.text_generation.timeout ([#606](https://github.com/1StepMore/AutoMedia/issues/606)) ([50ed211](https://github.com/1StepMore/AutoMedia/commit/50ed21103a76a2598632f68849f54c42437965ec))
* **llm:** provider fallback 链全局墙钟预算 AUTOMEDIA_LLM_TOTAL_BUDGET ([#739](https://github.com/1StepMore/AutoMedia/issues/739)) ([5cc2dd3](https://github.com/1StepMore/AutoMedia/commit/5cc2dd31ae39be0dcf3220130a8ffd598f45f7c5))
* **llm:** route LengthFinishReasonError into structured fallback + map reasoning model env ([#560](https://github.com/1StepMore/AutoMedia/issues/560)) ([#563](https://github.com/1StepMore/AutoMedia/issues/563)) ([fdc705f](https://github.com/1StepMore/AutoMedia/commit/fdc705f2d808abb954f74a3f5cb211ab141bbcfc))
* **llm:** 兜底档空值不再覆盖主配置，并让 doctor 逐档试构造（[#206](https://github.com/1StepMore/AutoMedia/issues/206)） ([#209](https://github.com/1StepMore/AutoMedia/issues/209)) ([158a8c0](https://github.com/1StepMore/AutoMedia/commit/158a8c0a3db7362fa735f5611e56585dbc86d525))
* **llm:** 结构化输出加字段级容错 + 一次二次修复 ([#221](https://github.com/1StepMore/AutoMedia/issues/221)) ([#222](https://github.com/1StepMore/AutoMedia/issues/222)) ([c256aed](https://github.com/1StepMore/AutoMedia/commit/c256aed5607aaac44d5569faf8624b33af64b93a))
* **llm:** 超时对象取 SDK 自己的 Timeout —— openai 3.61 内部改用 httpx2 ([#744](https://github.com/1StepMore/AutoMedia/issues/744)) ([#745](https://github.com/1StepMore/AutoMedia/issues/745)) ([5592bfc](https://github.com/1StepMore/AutoMedia/commit/5592bfce28bf1a86e314a82b5cf99e2e44a30c32))
* **llm:** 跨 provider fallback 不再继承主块 api_key（[#407](https://github.com/1StepMore/AutoMedia/issues/407)） ([#408](https://github.com/1StepMore/AutoMedia/issues/408)) ([42b901c](https://github.com/1StepMore/AutoMedia/commit/42b901c18c1766080406de93abee8f1f6efca322))
* **lock:** regenerate uv.lock on the default PyPI index ([89b1038](https://github.com/1StepMore/AutoMedia/commit/89b103851363d6da5aea773aac7fe0fea3ef0f54))
* **make:** guard python targets against a wrong interpreter ([#536](https://github.com/1StepMore/AutoMedia/issues/536)) ([#538](https://github.com/1StepMore/AutoMedia/issues/538)) ([e7faaf0](https://github.com/1StepMore/AutoMedia/commit/e7faaf0d1d3c0fbf41426456c073538c73ee2fd0))
* **manifests:** 模型配置写入安全：空值拒写、时间戳备份、真实用户目录守卫（[#208](https://github.com/1StepMore/AutoMedia/issues/208)） ([#215](https://github.com/1StepMore/AutoMedia/issues/215)) ([55751e0](https://github.com/1StepMore/AutoMedia/commit/55751e08fee4cf43fa3ea339014c34357b8ca0c9))
* **mcp:** declare the distribute-vs-publish boundary on all three surfaces ([#346](https://github.com/1StepMore/AutoMedia/issues/346)) ([4bc6754](https://github.com/1StepMore/AutoMedia/commit/4bc67548bc08058eec7970ce6aaa1e36a42d525a))
* **mcp:** fail-closed allowlist for caller-supplied paths (T2-2) ([af54d1e](https://github.com/1StepMore/AutoMedia/commit/af54d1e356b3ec75365e883b004726042e634ef1))
* **mcp:** gate single-platform publish on the requested platform ([#92](https://github.com/1StepMore/AutoMedia/issues/92)) ([b2e6389](https://github.com/1StepMore/AutoMedia/commit/b2e6389b5f0380a81e562189e0bd63708b311abd))
* **mcp:** gate single-platform publish on the requested platform ([#92](https://github.com/1StepMore/AutoMedia/issues/92)) ([58ebd0e](https://github.com/1StepMore/AutoMedia/commit/58ebd0e0364ffcbc2d2337e9a997d735652bf350))
* **mcp:** make factory-state list_projects work and surface ALLOWLIST_DENIED ([#715](https://github.com/1StepMore/AutoMedia/issues/715)) ([386c4ff](https://github.com/1StepMore/AutoMedia/commit/386c4ff534bbcb28d8c41765947e89b3e47e2a43))
* **mcp:** make the os.replace retry deadline-bounded, not a fixed attempt count ([#179](https://github.com/1StepMore/AutoMedia/issues/179)) ([acabf86](https://github.com/1StepMore/AutoMedia/commit/acabf862a2b4a4f701b2be269e0f3e5a0abbdb3b))
* **mcp:** make the tool layer importable and installable on Windows ([2f764d3](https://github.com/1StepMore/AutoMedia/commit/2f764d350c4d466e6196255eb95f020caaa88ae1))
* **mcp:** skip H0 human-review gate for agent-driven pipeline runs ([#347](https://github.com/1StepMore/AutoMedia/issues/347)) ([c5f88cd](https://github.com/1StepMore/AutoMedia/commit/c5f88cd57f828f9a34c997185ee6a462b9fd79bb))
* **mcp:** stop losing active_pipelines entries to a writer race ([#173](https://github.com/1StepMore/AutoMedia/issues/173)) ([6c48355](https://github.com/1StepMore/AutoMedia/commit/6c483555e965f76878203467c10394bd4dc544d4))
* **mcp:** surface tool failures as protocol-level isError ([#704](https://github.com/1StepMore/AutoMedia/issues/704)) ([#709](https://github.com/1StepMore/AutoMedia/issues/709)) ([0926d4c](https://github.com/1StepMore/AutoMedia/commit/0926d4c18be9eb5a37679549f5cfb7156cfcf484))
* **media:** platform frame size, script subtitles, per-scene assets, visible degradation ([#376](https://github.com/1StepMore/AutoMedia/issues/376), [#377](https://github.com/1StepMore/AutoMedia/issues/377), [#378](https://github.com/1StepMore/AutoMedia/issues/378), [#383](https://github.com/1StepMore/AutoMedia/issues/383)) ([#386](https://github.com/1StepMore/AutoMedia/issues/386)) ([5ceb9a9](https://github.com/1StepMore/AutoMedia/commit/5ceb9a9786f41a2b8c2512d1ebdb1cd310aafa6b))
* **media:** record the narrated draft's provenance and let the subtitle cell read it (AutoMedia[#599](https://github.com/1StepMore/AutoMedia/issues/599)) ([#602](https://github.com/1StepMore/AutoMedia/issues/602)) ([11d26a4](https://github.com/1StepMore/AutoMedia/commit/11d26a40888d36f4702a04d3b5065cc532769da6))
* **media:** smoke-probe CLI availability; keep audio when transcription fails ([#344](https://github.com/1StepMore/AutoMedia/issues/344)) ([5a79027](https://github.com/1StepMore/AutoMedia/commit/5a79027971b86f1434109690e89c20e7e6c9da74))
* **narration:** drop emoji instead of speaking them and keep the last SRT cue whole ([#496](https://github.com/1StepMore/AutoMedia/issues/496)) ([#501](https://github.com/1StepMore/AutoMedia/issues/501)) ([05c2b3a](https://github.com/1StepMore/AutoMedia/commit/05c2b3afa40570b3a13fbf3f5c003beffb0a721e))
* **narration:** drop section-heading words in label form, not prose ([#461](https://github.com/1StepMore/AutoMedia/issues/461)) ([#487](https://github.com/1StepMore/AutoMedia/issues/487)) ([d165f0e](https://github.com/1StepMore/AutoMedia/commit/d165f0e2e7601b4a298eaa03430a93ccd31fe96e))
* **narration:** strip [Source: …] citations before TTS/subtitles ([#664](https://github.com/1StepMore/AutoMedia/issues/664)) ([93c2a57](https://github.com/1StepMore/AutoMedia/commit/93c2a57a7f7ab74e32a64bf9625a95e85fb507f3))
* **omni:** reject empty localize output + stamp L4 frontmatter at the adapter layer (AutoMedia[#588](https://github.com/1StepMore/AutoMedia/issues/588)) ([#593](https://github.com/1StepMore/AutoMedia/issues/593)) ([ae628af](https://github.com/1StepMore/AutoMedia/commit/ae628aff60cdc74f1a8423f3a0eccb378ad141da))
* **pipeline:** bound LLM peer-disconnect stalls ([#733](https://github.com/1StepMore/AutoMedia/issues/733)) ([#735](https://github.com/1StepMore/AutoMedia/issues/735)) ([1f77b40](https://github.com/1StepMore/AutoMedia/commit/1f77b403bd2ef3d03a5de2f54ee440b104462ce8))
* **pipeline:** downgrade an auto run that owes a video but produced none ([e536ffa](https://github.com/1StepMore/AutoMedia/commit/e536ffa98341eac0fb4a513237884fd0bcf70fd6))
* **pipeline:** rehydrate the draft when resuming past CW ([#273](https://github.com/1StepMore/AutoMedia/issues/273)) ([35f39e5](https://github.com/1StepMore/AutoMedia/commit/35f39e533984b527bee06896456ff11e42fb9086)), closes [#269](https://github.com/1StepMore/AutoMedia/issues/269)
* **pipelines:** clean image-track copy at the draft-to-publish boundary ([#464](https://github.com/1StepMore/AutoMedia/issues/464)) ([#481](https://github.com/1StepMore/AutoMedia/issues/481)) ([837b4ea](https://github.com/1StepMore/AutoMedia/commit/837b4eab37a9d2e8eaba5daf6b37b788b127489c))
* **pipelines:** detect non-converging quality retries and record candidates ([#637](https://github.com/1StepMore/AutoMedia/issues/637)) ([#639](https://github.com/1StepMore/AutoMedia/issues/639)) ([48ea7ed](https://github.com/1StepMore/AutoMedia/commit/48ea7ed99792fb5f0d779a6ba9d42035820ed58e))
* **pipelines:** give short-video its cover and a 04_subtitle SRT ([#495](https://github.com/1StepMore/AutoMedia/issues/495)) ([#500](https://github.com/1StepMore/AutoMedia/issues/500)) ([75e510e](https://github.com/1StepMore/AutoMedia/commit/75e510e8c4f025ad5f6d7be6aa68d90229b48060))
* **pipelines:** timeline ffprobe/ffmpeg find_tool resolution ([#574](https://github.com/1StepMore/AutoMedia/issues/574)) ([#578](https://github.com/1StepMore/AutoMedia/issues/578)) ([37166d9](https://github.com/1StepMore/AutoMedia/commit/37166d983d5df978f01dcefc2826598dd2fe7fb1))
* **pipeline:** stop narration and SRT from reading script structure aloud ([#455](https://github.com/1StepMore/AutoMedia/issues/455)) ([#459](https://github.com/1StepMore/AutoMedia/issues/459)) ([b35d4c9](https://github.com/1StepMore/AutoMedia/commit/b35d4c95d921c9c2a88eac45442ce1e05a7097e4))
* **pipeline:** strip emphasis markup from narration and SRT cues ([#451](https://github.com/1StepMore/AutoMedia/issues/451)) ([9c3bc34](https://github.com/1StepMore/AutoMedia/commit/9c3bc34be15e12e489498894f77ea53cf0cc44d5)), closes [#444](https://github.com/1StepMore/AutoMedia/issues/444)
* **pipeline:** wire gate_engine retry config into GateEngine ([#272](https://github.com/1StepMore/AutoMedia/issues/272)) ([842fca4](https://github.com/1StepMore/AutoMedia/commit/842fca4f30d5ec465b910cc285dc12872bc6a377)), closes [#268](https://github.com/1StepMore/AutoMedia/issues/268)
* **pipeline:** wire workflow prompt overrides through to load_prompt ([#298](https://github.com/1StepMore/AutoMedia/issues/298)) ([5f54ed7](https://github.com/1StepMore/AutoMedia/commit/5f54ed7a567449a94be9f82771a1c2da886d8424)), closes [#281](https://github.com/1StepMore/AutoMedia/issues/281)
* **pool:** close SQLite connections so Windows teardown stops locking ([07679df](https://github.com/1StepMore/AutoMedia/commit/07679dfb7cd5bcd3c2b77d075f9659afbd02823a))
* **portability:** 去掉两处 GNU-only 用法，macOS 上不再必踩 ([#737](https://github.com/1StepMore/AutoMedia/issues/737)) ([75c5668](https://github.com/1StepMore/AutoMedia/commit/75c5668978a9e586cb4d6d0de036c20d3c9d01fb))
* **prompts:** ban unverifiable outcome promises in hooks and anchor G0 rewrites to token-level hedging ([#520](https://github.com/1StepMore/AutoMedia/issues/520)) ([#522](https://github.com/1StepMore/AutoMedia/issues/522)) ([423257c](https://github.com/1StepMore/AutoMedia/commit/423257ce9f8e3d9ce1fbf3b1633a63d01d08f6db))
* **prompts:** make content_writer length mode-driven, not a fixed range ([#349](https://github.com/1StepMore/AutoMedia/issues/349)) ([#370](https://github.com/1StepMore/AutoMedia/issues/370)) ([bd95b9a](https://github.com/1StepMore/AutoMedia/commit/bd95b9a64635900c980a555cf6184b6a01c834e0))
* **release-please:** bump the package version file on release via extra-files ([16ec6e7](https://github.com/1StepMore/AutoMedia/commit/16ec6e758cabc82c11b0fa884c7dbea7bf43856d))
* **release-please:** bump the package version file on release via extra-files ([f22f351](https://github.com/1StepMore/AutoMedia/commit/f22f351a65397587f5eaa5904de56cafcaaddbb2))
* **release:** parse changelog-sections as the array release-please requires ([#118](https://github.com/1StepMore/AutoMedia/issues/118)) ([28b6f1e](https://github.com/1StepMore/AutoMedia/commit/28b6f1e0c0e04f426449b4031399f81e0310367e)), closes [#117](https://github.com/1StepMore/AutoMedia/issues/117)
* **release:** stop internal-only commits forcing public PyPI releases ([#116](https://github.com/1StepMore/AutoMedia/issues/116)) ([2d0d5f4](https://github.com/1StepMore/AutoMedia/commit/2d0d5f4890dbf86a14a87c0d29ea85ea97e34456))
* **remotion:** render at the platform frame size and verify the output ([#511](https://github.com/1StepMore/AutoMedia/issues/511)) ([#523](https://github.com/1StepMore/AutoMedia/issues/523)) ([eb1b3f1](https://github.com/1StepMore/AutoMedia/commit/eb1b3f19a5625fc46a5623bb5fbe81a27d24e950))
* **report:** keep remediation fields in gate-report ([be8c8c8](https://github.com/1StepMore/AutoMedia/commit/be8c8c819bf363b58822bfa3989043ebaab6dd87))
* **runner:** align production presets with producible inputs ([beb80cc](https://github.com/1StepMore/AutoMedia/commit/beb80cc208f3c2bb3f210edeb1a725ee840b511a))
* **scenarios:** skip H0 review in the 9 journey runs and correct the H0 docstring ([#100](https://github.com/1StepMore/AutoMedia/issues/100)) ([f6e2033](https://github.com/1StepMore/AutoMedia/commit/f6e20332c297ef8a12944af0788707f7747e53a2))
* **scenarios:** skip H0 review in the 9 journey runs and correct the H0 docstring ([#100](https://github.com/1StepMore/AutoMedia/issues/100)) ([30c3da0](https://github.com/1StepMore/AutoMedia/commit/30c3da09a6ad1a7830cec2a20f602262eb08f082))
* **slug:** cap Latin-only slugs so long topics stay creatable ([#264](https://github.com/1StepMore/AutoMedia/issues/264)) ([5370cb1](https://github.com/1StepMore/AutoMedia/commit/5370cb18bfd594ddd563110f9478cf859fbea731)), closes [#263](https://github.com/1StepMore/AutoMedia/issues/263)
* **slug:** 中英混排 topic 保留中文段，避免不同 topic 撞同一目录（[#256](https://github.com/1StepMore/AutoMedia/issues/256)） ([#257](https://github.com/1StepMore/AutoMedia/issues/257)) ([e73925a](https://github.com/1StepMore/AutoMedia/commit/e73925a3eba98eb1ba579424ed1dc41290531763))
* **style:** apply pre-commit ruff-format to 4 files left behind by [#543](https://github.com/1StepMore/AutoMedia/issues/543)/[#544](https://github.com/1StepMore/AutoMedia/issues/544) ([#548](https://github.com/1StepMore/AutoMedia/issues/548)) ([#550](https://github.com/1StepMore/AutoMedia/issues/550)) ([86b84e0](https://github.com/1StepMore/AutoMedia/commit/86b84e02a40fe8bb1e7fbd0dcc4caa136a5d7539))
* **subtitle:** extract only spoken lines for SRT cues ([#654](https://github.com/1StepMore/AutoMedia/issues/654)) ([#655](https://github.com/1StepMore/AutoMedia/issues/655)) ([5e819c6](https://github.com/1StepMore/AutoMedia/commit/5e819c62a64f691e078c7c45010b57d9d074e706))
* **text-cleaning:** also strip the plural [Sources: …] citation marker ([#664](https://github.com/1StepMore/AutoMedia/issues/664)) ([#689](https://github.com/1StepMore/AutoMedia/issues/689)) ([9817eb8](https://github.com/1StepMore/AutoMedia/commit/9817eb8699fc4866ada8231b69c40c75658df403))
* **types:** clear the mypy errors blocking the CI lint job ([584733b](https://github.com/1StepMore/AutoMedia/commit/584733bd8fa178f6955de03f7289989ee23b4de0))
* **types:** satisfy ruff ANN401 on the FastMCP dispatch wrapper ([1c45033](https://github.com/1StepMore/AutoMedia/commit/1c45033a42ed3b9d1bfc6bd5f1481dbdba22512c))
* **ui:** route the selected platform into the media spec ([#494](https://github.com/1StepMore/AutoMedia/issues/494)) ([#499](https://github.com/1StepMore/AutoMedia/issues/499)) ([48e02c0](https://github.com/1StepMore/AutoMedia/commit/48e02c002415e20cb6f58b03a4b81aea68fe7474))
* **ui:** 进度实时更新 + 递归脱敏嵌套密钥 + 缺 master key 时账号区不再 500 ([#384](https://github.com/1StepMore/AutoMedia/issues/384)) ([79b2d16](https://github.com/1StepMore/AutoMedia/commit/79b2d16d42daf72495bd769b04efe39ab2332a11))
* **validate:** anchor step cwd and default runs-root to the repository root ([#718](https://github.com/1StepMore/AutoMedia/issues/718)) ([#720](https://github.com/1StepMore/AutoMedia/issues/720)) ([5bfb8f0](https://github.com/1StepMore/AutoMedia/commit/5bfb8f0b683a463c468f9c03c754fe7af3673931))
* **validate:** assert the honest refusals instead of a red expect.success ([#719](https://github.com/1StepMore/AutoMedia/issues/719)) ([#721](https://github.com/1StepMore/AutoMedia/issues/721)) ([0392f66](https://github.com/1StepMore/AutoMedia/commit/0392f66cadb3c3d9c1d6cc2f251b226fa05d5981))
* **validation:** correct phantom gate declarations and teach the audit reachability ([#99](https://github.com/1StepMore/AutoMedia/issues/99)) ([fbc7631](https://github.com/1StepMore/AutoMedia/commit/fbc7631c4bb2f8da91ca333ca7214303ecf583ae))
* **validation:** correct phantom gate declarations and teach the audit reachability ([#99](https://github.com/1StepMore/AutoMedia/issues/99)) ([e60f53f](https://github.com/1StepMore/AutoMedia/commit/e60f53f7ef7e342c4bd6aceec112836e93df413f))
* **validation:** deterministic fake-LLM draft content for mode journeys ([154c275](https://github.com/1StepMore/AutoMedia/commit/154c275180e00cade537806a4db36b9af8f8d489))
* **validation:** feature-tier scenario asserts pro-gate inclusion ([54d5653](https://github.com/1StepMore/AutoMedia/commit/54d56532f6f967ae5a31d4a90d8db98f85747664))
* **validation:** grade subtitle text against the narrated script ([#336](https://github.com/1StepMore/AutoMedia/issues/336)) ([#341](https://github.com/1StepMore/AutoMedia/issues/341)) ([9063f89](https://github.com/1StepMore/AutoMedia/commit/9063f89461f143afa604a316b8c297f091a629a2))
* **validation:** keep the coverage audit platform-independent and guard it ([#365](https://github.com/1StepMore/AutoMedia/issues/365)) ([#367](https://github.com/1StepMore/AutoMedia/issues/367)) ([ea9d019](https://github.com/1StepMore/AutoMedia/commit/ea9d019e05c044c6a2dcb5bc6ae189735c307b43))
* **validation:** pin the scenario child PATH to the running interpreter's bin dir ([#676](https://github.com/1StepMore/AutoMedia/issues/676)) ([#679](https://github.com/1StepMore/AutoMedia/issues/679)) ([569913c](https://github.com/1StepMore/AutoMedia/commit/569913cc49902d88f98a68d7b4d9d1216a4b9e22))
* **validation:** read last status across recent runs, not only latest.txt (AutoMedia[#591](https://github.com/1StepMore/AutoMedia/issues/591)) ([#596](https://github.com/1StepMore/AutoMedia/issues/596)) ([ad73aeb](https://github.com/1StepMore/AutoMedia/commit/ad73aeb40b07c699d8712761e7ac2c3b0faab05d))
* **validation:** reject caller env values with unresolved ${...} references ([#566](https://github.com/1StepMore/AutoMedia/issues/566)) ([#616](https://github.com/1StepMore/AutoMedia/issues/616)) ([e7b64b4](https://github.com/1StepMore/AutoMedia/commit/e7b64b45236d9aac9e4d6df91ed3989c9ebee05d))
* **validation:** resolve bare POSIX utilities for CLI steps on Windows ([#633](https://github.com/1StepMore/AutoMedia/issues/633)) ([02eb6c9](https://github.com/1StepMore/AutoMedia/commit/02eb6c973f715c1bf3da3c6715cc2c541af06bf7))
* **validation:** sandbox every run's config and projects dirs ([#333](https://github.com/1StepMore/AutoMedia/issues/333), [#334](https://github.com/1StepMore/AutoMedia/issues/334)) ([#340](https://github.com/1StepMore/AutoMedia/issues/340)) ([759e798](https://github.com/1StepMore/AutoMedia/commit/759e798d843dc345778fe290cf328465ed5ca95f))
* **validation:** seed every llm task slot and report vacuous vision QA ([#646](https://github.com/1StepMore/AutoMedia/issues/646)) ([#648](https://github.com/1StepMore/AutoMedia/issues/648)) ([72d3c23](https://github.com/1StepMore/AutoMedia/commit/72d3c2369d00062a75b7dfeec329db6d5ce3ba65))
* **validation:** seed minimal model_config.yaml into owned sandbox config ([#466](https://github.com/1StepMore/AutoMedia/issues/466)) ([#483](https://github.com/1StepMore/AutoMedia/issues/483)) ([8554bde](https://github.com/1StepMore/AutoMedia/commit/8554bde4b618a74647f0aacec85aa31808eed152))
* **validation:** strip ANSI styling from captured CLI output ([#366](https://github.com/1StepMore/AutoMedia/issues/366)) ([#369](https://github.com/1StepMore/AutoMedia/issues/369)) ([efdf0d4](https://github.com/1StepMore/AutoMedia/commit/efdf0d41fb86532fe7a747ab6ca5e792a4550a6e))
* **validation:** suppress bandit B108 on the live-HITL marker constants ([#24](https://github.com/1StepMore/AutoMedia/issues/24)) ([733e214](https://github.com/1StepMore/AutoMedia/commit/733e214f01a8d4b42ba8535b50d363997e618324))
* **validation:** suppress bandit B108 on the live-HITL marker constants ([#24](https://github.com/1StepMore/AutoMedia/issues/24)) ([c33617e](https://github.com/1StepMore/AutoMedia/commit/c33617ee52299aaaf4360c7d896f454454e9a25a))
* **validation:** suppress bandit B108 on the pinned fixture entry ([#433](https://github.com/1StepMore/AutoMedia/issues/433)) ([9a3cecd](https://github.com/1StepMore/AutoMedia/commit/9a3cecd21f03730b007c81b881ac55bf5b80ff40)), closes [#432](https://github.com/1StepMore/AutoMedia/issues/432)
* **validation:** trust flags, record shape, audit freshness ([5c846b6](https://github.com/1StepMore/AutoMedia/commit/5c846b61927a5385b90c87b7ec27cbac9f6c65d1))
* **validation:** win32 CLIAdapter tolerant decode + platform-aware shlex ([#559](https://github.com/1StepMore/AutoMedia/issues/559)) ([2f190e3](https://github.com/1StepMore/AutoMedia/commit/2f190e3462e6980e5fc54329d4bd48739513c73f))
* **validation:** 沙箱不再用占位 model 覆盖其它层已给出的值，混配时 fail-fast ([#743](https://github.com/1StepMore/AutoMedia/issues/743)) ([6c984cf](https://github.com/1StepMore/AutoMedia/commit/6c984cfdfad1084b9e21137e6eb34e8310df2e1b))
* **video:** cap one endless scene sentence and drop table dumps ([#660](https://github.com/1StepMore/AutoMedia/issues/660)) ([#690](https://github.com/1StepMore/AutoMedia/issues/690)) ([49114c8](https://github.com/1StepMore/AutoMedia/commit/49114c855832b95be297fd2a5e5f6f8c12af6fca))
* **video:** clamp per-scene on-screen text and drop the duplicated title line ([#660](https://github.com/1StepMore/AutoMedia/issues/660)) ([#662](https://github.com/1StepMore/AutoMedia/issues/662)) ([b266063](https://github.com/1StepMore/AutoMedia/commit/b266063378a87a486cd32307ca33ee6c66379b11))
* **video:** generate the first scene image instead of reusing the cover ([#677](https://github.com/1StepMore/AutoMedia/issues/677)) ([#680](https://github.com/1StepMore/AutoMedia/issues/680)) ([c00b46c](https://github.com/1StepMore/AutoMedia/commit/c00b46c1014ef942e83dd55779369679ce363606))
* **video:** judge frames against on-screen text, fix V5 residue/anchor false positives ([#670](https://github.com/1StepMore/AutoMedia/issues/670) [#671](https://github.com/1StepMore/AutoMedia/issues/671) [#672](https://github.com/1StepMore/AutoMedia/issues/672)) ([9a176da](https://github.com/1StepMore/AutoMedia/commit/9a176dae12058546408d7284179af3089d9e30bf))
* **video:** keep the scene image prompt inside SD1.5's CLIP window ([#681](https://github.com/1StepMore/AutoMedia/issues/681)) ([#683](https://github.com/1StepMore/AutoMedia/issues/683)) ([fea5c82](https://github.com/1StepMore/AutoMedia/commit/fea5c82103fb66de251268e31d09d8499f4ca35e))
* **video:** retry flaky VLM verdicts, split cues on punctuation, break titles at boundaries ([#666](https://github.com/1StepMore/AutoMedia/issues/666) [#667](https://github.com/1StepMore/AutoMedia/issues/667) [#668](https://github.com/1StepMore/AutoMedia/issues/668)) ([3a831ad](https://github.com/1StepMore/AutoMedia/commit/3a831ad83826ae4f17a6bbb5a99196688bf162df))
* **video:** 修复 vision_entries 抽帧的 subprocess 捕获——真实环境 None.decode 崩溃（[#387](https://github.com/1StepMore/AutoMedia/issues/387) 后续） ([#403](https://github.com/1StepMore/AutoMedia/issues/403)) ([d03f3ce](https://github.com/1StepMore/AutoMedia/commit/d03f3ceff184ea9d75e615365b448130dd46f618))
* **video:** 发现本地 GSAP，HyperFrames 不再因 CDN 不可达而整轮渲染失败 ([#399](https://github.com/1StepMore/AutoMedia/issues/399)) ([d343ec2](https://github.com/1StepMore/AutoMedia/commit/d343ec25a742db44d45ae252f88c94db685b6942))
* **video:** 给 V1 真实 entries 生产者——逐场抽帧、面板短路、未判定如实记账（[#387](https://github.com/1StepMore/AutoMedia/issues/387)） ([#402](https://github.com/1StepMore/AutoMedia/issues/402)) ([3f4d392](https://github.com/1StepMore/AutoMedia/commit/3f4d392ccbea9395bb342c824584070979f7cc64))
* **vlm:** extract the verdict JSON from prose-wrapped answers ([#516](https://github.com/1StepMore/AutoMedia/issues/516)) ([#517](https://github.com/1StepMore/AutoMedia/issues/517)) ([2a6fe9b](https://github.com/1StepMore/AutoMedia/commit/2a6fe9b3e7536dac4d674a66d0e1526367d1a79f))
* **win32:** make the local pre-commit suite pass on Windows ([#605](https://github.com/1StepMore/AutoMedia/issues/605)) ([5fbfd78](https://github.com/1StepMore/AutoMedia/commit/5fbfd786a2dea74ef3d16554da3dab78b8a52a4f))
* **win32:** make the rollback-behavior scenario runnable on Windows ([#564](https://github.com/1StepMore/AutoMedia/issues/564)) ([#614](https://github.com/1StepMore/AutoMedia/issues/614)) ([836d003](https://github.com/1StepMore/AutoMedia/commit/836d00357215d745ff1a2832f396b5abaa108834))
* 中文 topic 生成 slug 不再硬失败 ([#228](https://github.com/1StepMore/AutoMedia/issues/228)) + doctor 的 chrome 检查与真实渲染路径同源 ([#227](https://github.com/1StepMore/AutoMedia/issues/227)) ([#229](https://github.com/1StepMore/AutoMedia/issues/229)) ([2649484](https://github.com/1StepMore/AutoMedia/commit/2649484fd4c64cf1df6c9821cb53eaaed015686f))


### Dependencies

* **deps-dev:** update openai requirement ([#172](https://github.com/1StepMore/AutoMedia/issues/172)) ([d8cbcce](https://github.com/1StepMore/AutoMedia/commit/d8cbcceb82a7578a3fa4626ee6980200e05b2d1f))
* **deps:** bump aiohttp from 3.14.3 to 3.14.4 ([#250](https://github.com/1StepMore/AutoMedia/issues/250)) ([3f0fcfd](https://github.com/1StepMore/AutoMedia/commit/3f0fcfd22fb9f2f6e3fbf483e42e16a34b7cc12d))
* **deps:** bump bridgecrewio/checkov-action ([#171](https://github.com/1StepMore/AutoMedia/issues/171)) ([3539112](https://github.com/1StepMore/AutoMedia/commit/353911263a92226f8e72326edaca12f6ccd4b5cc))
* **deps:** bump bridgecrewio/checkov-action ([#201](https://github.com/1StepMore/AutoMedia/issues/201)) ([f845e5f](https://github.com/1StepMore/AutoMedia/commit/f845e5f7db9f272d4d28ce64f08a9b5393886d2d))
* **deps:** bump bridgecrewio/checkov-action ([#241](https://github.com/1StepMore/AutoMedia/issues/241)) ([1660b8e](https://github.com/1StepMore/AutoMedia/commit/1660b8e8853d295608d55b45f57221b33ce1e254))
* **deps:** bump bridgecrewio/checkov-action ([#328](https://github.com/1StepMore/AutoMedia/issues/328)) ([83f2b1b](https://github.com/1StepMore/AutoMedia/commit/83f2b1b36f04bba6fd47900b7501167fa9f3f938))
* **deps:** bump bridgecrewio/checkov-action ([#348](https://github.com/1StepMore/AutoMedia/issues/348)) ([17d24e4](https://github.com/1StepMore/AutoMedia/commit/17d24e4e76e2bdb6a7cfd47d6d0c29074a5a97c5))
* **deps:** bump bridgecrewio/checkov-action ([#443](https://github.com/1StepMore/AutoMedia/issues/443)) ([be412b7](https://github.com/1StepMore/AutoMedia/commit/be412b7a734e5b87dd605068f2eecd0840a893b0))
* **deps:** bump bridgecrewio/checkov-action ([#551](https://github.com/1StepMore/AutoMedia/issues/551)) ([17d06e2](https://github.com/1StepMore/AutoMedia/commit/17d06e2f92f720d465f6b4ecfc66c2d9670230aa))
* **deps:** bump certifi from 2026.6.17 to 2026.10.19 ([#252](https://github.com/1StepMore/AutoMedia/issues/252)) ([1e20a6e](https://github.com/1StepMore/AutoMedia/commit/1e20a6edffbf54d690964b46cb57b41c2b758b1e))
* **deps:** bump filelock from 3.29.7 to 4.2.1 ([#307](https://github.com/1StepMore/AutoMedia/issues/307)) ([e6abaaa](https://github.com/1StepMore/AutoMedia/commit/e6abaaab0e3a844e82fae010c360b49b15943eca))
* **deps:** bump litellm from 1.91.1 to 1.91.5 ([#170](https://github.com/1StepMore/AutoMedia/issues/170)) ([0f0057d](https://github.com/1StepMore/AutoMedia/commit/0f0057d9b2b973065ae0fb745fefa53ffb1b3f46))
* **deps:** bump litellm from 1.91.5 to 1.100.4 ([#331](https://github.com/1StepMore/AutoMedia/issues/331)) ([bab036c](https://github.com/1StepMore/AutoMedia/commit/bab036c0d0a0901e9e24342be99af175d8b7571d))
* **deps:** bump mcp from 1.28.1 to 1.30.0 ([#217](https://github.com/1StepMore/AutoMedia/issues/217)) ([22648ea](https://github.com/1StepMore/AutoMedia/commit/22648ea6e5d543cb22f906bfefa478062f34caae))
* **deps:** bump multidict from 6.7.1 to 6.9.1 ([#189](https://github.com/1StepMore/AutoMedia/issues/189)) ([fc62f89](https://github.com/1StepMore/AutoMedia/commit/fc62f89d07fc885a6eed31287a93c5f95b66726d))
* **deps:** bump opentelemetry-api from 1.43.0 to 1.45.1 ([#292](https://github.com/1StepMore/AutoMedia/issues/292)) ([d7427e9](https://github.com/1StepMore/AutoMedia/commit/d7427e9ffa3ff7a90390d09737951340c14cb7f0))
* **deps:** bump opentelemetry-api from 1.45.1 to 1.45.2 ([#529](https://github.com/1StepMore/AutoMedia/issues/529)) ([b2859e2](https://github.com/1StepMore/AutoMedia/commit/b2859e2459082489d31206960ba22948d7fb2788))
* **deps:** bump pyjwt from 2.13.0 to 2.15.0 ([#167](https://github.com/1StepMore/AutoMedia/issues/167)) ([b906dea](https://github.com/1StepMore/AutoMedia/commit/b906dea934388f4fca37c0f962e4e11a8222f1eb))
* **deps:** bump setuptools to 84.2.1 in uv.lock ([#450](https://github.com/1StepMore/AutoMedia/issues/450)) ([8fe9629](https://github.com/1StepMore/AutoMedia/commit/8fe9629a565c1c448938cf09800f890a197d7894))
* **deps:** bump soupsieve from 2.8.4 to 2.9 ([#176](https://github.com/1StepMore/AutoMedia/issues/176)) ([42b24ff](https://github.com/1StepMore/AutoMedia/commit/42b24ffcac2f715b1596e464e25b19935a4b1a8d))
* **deps:** bump soupsieve from 2.9 to 4.0 ([#526](https://github.com/1StepMore/AutoMedia/issues/526)) ([2532ded](https://github.com/1StepMore/AutoMedia/commit/2532ded4ee56c873b9a17bfb0216b48b7039de85))
* **deps:** bump urllib3 from 2.7.0 to 2.8.0 ([#169](https://github.com/1StepMore/AutoMedia/issues/169)) ([18d17e6](https://github.com/1StepMore/AutoMedia/commit/18d17e698411f43039276b2f1fc4815d743a8992))
* **deps:** bump virtualenv from 21.14.9 to 21.14.13 ([#302](https://github.com/1StepMore/AutoMedia/issues/302)) ([a047976](https://github.com/1StepMore/AutoMedia/commit/a0479768fb979f514795f799a26abe42660c85d4))
* **deps:** bump virtualenv from 21.6.0 to 21.7.13 ([#168](https://github.com/1StepMore/AutoMedia/issues/168)) ([81d119d](https://github.com/1StepMore/AutoMedia/commit/81d119d7eef54e5b0b872d0ce96a590b18fe5d23))
* **deps:** bump virtualenv from 21.7.13 to 21.14.9 ([#293](https://github.com/1StepMore/AutoMedia/issues/293)) ([2fe9401](https://github.com/1StepMore/AutoMedia/commit/2fe940151a63e7753e2510c8810ad7f379be2119))


### Documentation

* agent documentation stack alignment ([faf1108](https://github.com/1StepMore/AutoMedia/commit/faf1108d683a504befc290e9f434ff26f1e485b8))
* **changelog:** normalize release sections to canonical links and drop merge duplicates ([#109](https://github.com/1StepMore/AutoMedia/issues/109)) ([a295cf6](https://github.com/1StepMore/AutoMedia/commit/a295cf645865082570bce9df92e841b823e0aec0))
* **cli-reference:** 补 projects get-assets 与 validate sign 的参数表 ([#711](https://github.com/1StepMore/AutoMedia/issues/711)) ([#712](https://github.com/1StepMore/AutoMedia/issues/712)) ([c6a8ef6](https://github.com/1StepMore/AutoMedia/commit/c6a8ef68f602cf7dd68262e7eaa19aaa03079c31))
* correct founder-expectations collection claims ([fd9a52f](https://github.com/1StepMore/AutoMedia/commit/fd9a52fd4c5e6a256c48a19e9a831e6d78fcc431))
* correct publish_log path to 06_publish ([b11b132](https://github.com/1StepMore/AutoMedia/commit/b11b1329560b266325248fb4b6a51651bb646404))
* cross-repo boundary clause + fix 'edit the canonical copy in AutoInfo' wording ([#474](https://github.com/1StepMore/AutoMedia/issues/474)) ([#493](https://github.com/1StepMore/AutoMedia/issues/493)) ([df1cb54](https://github.com/1StepMore/AutoMedia/commit/df1cb54695217558ad0e52bd8b4b366e42c10cd2))
* **decision,hitl:** mark dormant scaffolds; rewrite project-validation skill (A4, A1) ([eb51c7f](https://github.com/1StepMore/AutoMedia/commit/eb51c7f2e74605d1bbf683011c98de16da6c7f2b))
* gate the size claims the [#280](https://github.com/1StepMore/AutoMedia/issues/280) fix left ungated ([#308](https://github.com/1StepMore/AutoMedia/issues/308)) ([194b338](https://github.com/1StepMore/AutoMedia/commit/194b338f5b0ef5d7080edbd3e779c3f4e471b00c))
* **hitl:** mark dormant surfaces honestly; fix ghost references (T1-1, T1-2, A2/A3) ([be94da6](https://github.com/1StepMore/AutoMedia/commit/be94da6d472a7f3b092b8bf98fb193d4af9a756c))
* **issues:** let the bug template name any lock, not only a scenario ([952dc54](https://github.com/1StepMore/AutoMedia/commit/952dc54de69002d8c1a58a0e2edbbfdabc264082))
* **loop-log:** add the 2026-09-13 fix-retro block, four pitfalls, and the CI-red event ([723739c](https://github.com/1StepMore/AutoMedia/commit/723739cdc359904b3964b70dadeb19315e6efa0b))
* **mcp:** describe every MCP tool parameter ([#713](https://github.com/1StepMore/AutoMedia/issues/713)) ([07f0891](https://github.com/1StepMore/AutoMedia/commit/07f0891d57fdb79d3135e3c36fb16e058e98c796)), closes [#705](https://github.com/1StepMore/AutoMedia/issues/705)
* **mkdocs:** add ADR-006 and ADR-007 to the nav ([#289](https://github.com/1StepMore/AutoMedia/issues/289)) ([7793719](https://github.com/1StepMore/AutoMedia/commit/7793719ee8016c089fa62a4145616354e77db3e0)), closes [#276](https://github.com/1StepMore/AutoMedia/issues/276)
* move generated doc inventory into docs/dev/ ([#409](https://github.com/1StepMore/AutoMedia/issues/409)) ([a0e9f76](https://github.com/1StepMore/AutoMedia/commit/a0e9f7667b97a151eff5955c8d6100268be2da58))
* **nightly:** 收敛为单一权威文档，删除 docs/NIGHTLY.md 镜像（[#199](https://github.com/1StepMore/AutoMedia/issues/199)） ([#210](https://github.com/1StepMore/AutoMedia/issues/210)) ([969940f](https://github.com/1StepMore/AutoMedia/commit/969940fe74e9910a18919fcb0f1a5983fefd570d))
* **onboarding:** make the quickstart match the code ([#699](https://github.com/1StepMore/AutoMedia/issues/699)) ([#701](https://github.com/1StepMore/AutoMedia/issues/701)) ([c93eb2e](https://github.com/1StepMore/AutoMedia/commit/c93eb2ecfc46c05a1d399dbe042236f0ec32ec0a))
* **plan:** mark the A6 completion in the execution log ([9a661c1](https://github.com/1StepMore/AutoMedia/commit/9a661c1664bc4a7fc22c898b94d9e3fc60cb11c4))
* **plan:** record the 2026-10-30 execution log in the remediation plan ([7b2e8d9](https://github.com/1StepMore/AutoMedia/commit/7b2e8d92d569883683657a566945478348159814))
* **plan:** record the A1/A4-A7 execution log in the remediation plan ([6872abd](https://github.com/1StepMore/AutoMedia/commit/6872abd79b60b69b5aa6423191cc4b83180bebba))
* **readme:** point badges and links at the canonical 1StepMore/AutoMedia repo ([8518790](https://github.com/1StepMore/AutoMedia/commit/85187900fc103ba86d5f16f6e848f41d6fb77db4))
* refresh size claims and gate them against the tree ([#296](https://github.com/1StepMore/AutoMedia/issues/296)) ([9ef545e](https://github.com/1StepMore/AutoMedia/commit/9ef545ea30fe255b33c6cf67e6b832fb5ef9c335)), closes [#280](https://github.com/1StepMore/AutoMedia/issues/280)
* register demo/ui in CLI command tables (consistency gate) ([76b5f5f](https://github.com/1StepMore/AutoMedia/commit/76b5f5fd6c6c5dfdad8d25d20dd94dc67bb93273))
* register the new user docs in mkdocs nav + GAP-SEC-2 status correction ([efbf07f](https://github.com/1StepMore/AutoMedia/commit/efbf07fa12868ed7a7c87f0bf5e4947028a538df))
* **repo:** point ownership and publishing docs at canonical 1StepMore/AutoMedia ([b2de3d2](https://github.com/1StepMore/AutoMedia/commit/b2de3d280812559df1255cecda7e3980afcdeee5))
* **repo:** point remaining user-facing links at canonical 1StepMore/AutoMedia ([f20ad96](https://github.com/1StepMore/AutoMedia/commit/f20ad96cc1fa1894ccd15b415bd6f6864cf71238))
* **scenarios:** record the repo-infra exemption from the regression flywheel ([9050510](https://github.com/1StepMore/AutoMedia/commit/905051098d9ada1c98161543067945646f6f8e00))
* **skills:** document the maintainer-only skill exception ([#128](https://github.com/1StepMore/AutoMedia/issues/128)) ([64b66f7](https://github.com/1StepMore/AutoMedia/commit/64b66f7f7fb8cafa1c5591902f53c1a7ffae6b3f))
* **skills:** keep local-only maintainer skills out of the repo ([#127](https://github.com/1StepMore/AutoMedia/issues/127)) ([f03802b](https://github.com/1StepMore/AutoMedia/commit/f03802b5036ef4282279b18056165e7ae8d3fd25))
* source-generated counts and inventory gate ([4f88384](https://github.com/1StepMore/AutoMedia/commit/4f88384a53f55f2868da68b6e3aebd1d592b7a3b))
* sync the generic doc-architecture playbook and pin its hash ([#410](https://github.com/1StepMore/AutoMedia/issues/410)) ([#417](https://github.com/1StepMore/AutoMedia/issues/417)) ([90ed000](https://github.com/1StepMore/AutoMedia/commit/90ed0000ff20c0b67122206ef07c72bbac0a5771))
* **validation:** correct the stale expected-RED claims on the trace-propagation scenario ([#25](https://github.com/1StepMore/AutoMedia/issues/25)) ([c4b7df2](https://github.com/1StepMore/AutoMedia/commit/c4b7df23f038a3e6f69fdd002eccd01132935eaa))
* **validation:** correct the stale expected-RED claims on the trace-propagation scenario ([#25](https://github.com/1StepMore/AutoMedia/issues/25)) ([f93c339](https://github.com/1StepMore/AutoMedia/commit/f93c3391355c2bde5a7a3c67e8353615aea0c2c7))
* **validation:** prune the standards vocabulary to the citation set (A5) ([7939190](https://github.com/1StepMore/AutoMedia/commit/793919049dd92fc07b264db9bce036302c9ed5ce))
* **validation:** SDK scope and meta tagging ([ec6208e](https://github.com/1StepMore/AutoMedia/commit/ec6208eb26f3b3455d2d03fbb9002ce700e94f99))
* 入库 docs/NIGHTLY.md（不眠计划冻结区镜像）+ 忽略渲染副本 ([#203](https://github.com/1StepMore/AutoMedia/issues/203)) ([d179702](https://github.com/1StepMore/AutoMedia/commit/d179702ebc0fdfa4827c750650854cbbd0f1e006))
* 对齐漂移计数与门描述（2026-10-18 漂移审计） ([#231](https://github.com/1StepMore/AutoMedia/issues/231)) ([2cfd451](https://github.com/1StepMore/AutoMedia/commit/2cfd4517e1711ba156f3dbd649c469b1a24c5b93))
* 平台支持声明（Windows/Linux 已验证，macOS 未验证） ([#736](https://github.com/1StepMore/AutoMedia/issues/736)) ([5a38b2f](https://github.com/1StepMore/AutoMedia/commit/5a38b2f0130092fb05f5b9ef08990284ef01a751))

## [1.18.0](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.17.5...automedia-v1.18.0) (2026-11-26)


### Features

* **doctor:** add vision_slot check to flag text-only vision models ([#649](https://github.com/1StepMore/AutoMedia/issues/649)) ([4537d3d](https://github.com/1StepMore/AutoMedia/commit/4537d3d17712ee2d70073f2993f5496c239564b0))
* **gates:** judge the pre-gate topic category with an LLM (B26/C4) ([#686](https://github.com/1StepMore/AutoMedia/issues/686)) ([3f07664](https://github.com/1StepMore/AutoMedia/commit/3f07664db03af277963d889a053b792452be4d21))
* **gates:** judge the V5 semantic layer instead of reporting a fake pass (B26/C5) ([#688](https://github.com/1StepMore/AutoMedia/issues/688)) ([5d1f420](https://github.com/1StepMore/AutoMedia/commit/5d1f42031b7e8ec00ac61b21adda71a1ed08de2b))
* **gates:** wire G4/G5 onto the wechat publish path (31/33 -&gt; 33/33) ([#615](https://github.com/1StepMore/AutoMedia/issues/615)) ([80fd049](https://github.com/1StepMore/AutoMedia/commit/80fd049fd359dd4204c1cfa22f2f03061a341d6f))
* **validation:** orientation-agnostic 1080p floor for expect.media ([#656](https://github.com/1StepMore/AutoMedia/issues/656)) ([54145a1](https://github.com/1StepMore/AutoMedia/commit/54145a1ff5d7f4619c584a8e2a0a904600d64590))
* **vision:** make the VLM channel configurable (headers + max_tokens) for DeepSeek-V4.1-Flash ([#674](https://github.com/1StepMore/AutoMedia/issues/674)) ([de7fb4d](https://github.com/1StepMore/AutoMedia/commit/de7fb4d7d5391fd75f0ed2cc005402f600fb5b89))


### Bug Fixes

* **cli:** pin demo image chain to the local Pillow engine ([#698](https://github.com/1StepMore/AutoMedia/issues/698)) ([#700](https://github.com/1StepMore/AutoMedia/issues/700)) ([9a9413a](https://github.com/1StepMore/AutoMedia/commit/9a9413ac32bb90705d4590d29e14033dbb7deffd))
* **cli:** refuse to emit MCP config when the mcp extra is missing ([#702](https://github.com/1StepMore/AutoMedia/issues/702)) ([#708](https://github.com/1StepMore/AutoMedia/issues/708)) ([a9a14a0](https://github.com/1StepMore/AutoMedia/commit/a9a14a0ed524cbd043395b3aef0ae2fbd9a43c5b))
* **cli:** render lazily-registered commands under their real names ([#696](https://github.com/1StepMore/AutoMedia/issues/696)) ([#697](https://github.com/1StepMore/AutoMedia/issues/697)) ([e67d1a4](https://github.com/1StepMore/AutoMedia/commit/e67d1a489418d8369e046b501b4ede076441df9f))
* **cli:** report an unconfigured account store instead of a traceback ([#706](https://github.com/1StepMore/AutoMedia/issues/706)) ([#707](https://github.com/1StepMore/AutoMedia/issues/707)) ([26b494c](https://github.com/1StepMore/AutoMedia/commit/26b494ca21e63ada51308a06fe2a208b46342da8))
* **cli:** resolve --platform for run so short-video uses the douyin script template ([#630](https://github.com/1StepMore/AutoMedia/issues/630)) ([#636](https://github.com/1StepMore/AutoMedia/issues/636)) ([dc5a1e7](https://github.com/1StepMore/AutoMedia/commit/dc5a1e708112625e36e4b5b15c7eae621bad926d))
* **engines:** fall back to next video engine on retryable failures ([#576](https://github.com/1StepMore/AutoMedia/issues/576)) ([#581](https://github.com/1StepMore/AutoMedia/issues/581)) ([7e7b063](https://github.com/1StepMore/AutoMedia/commit/7e7b063506bfbbb68a82573905e8e3b7c054d54e))
* **engines:** hyperframes 默认超时 3600s + 超时终止整棵进程树 ([#584](https://github.com/1StepMore/AutoMedia/issues/584)) ([7255940](https://github.com/1StepMore/AutoMedia/commit/7255940beab8758a9ad367d83d91d1c7494241f0))
* **engines:** inject pinned ffmpeg/ffprobe dirs into hyperframes PATH ([#575](https://github.com/1StepMore/AutoMedia/issues/575)) ([#583](https://github.com/1StepMore/AutoMedia/issues/583)) ([7c503e9](https://github.com/1StepMore/AutoMedia/commit/7c503e9e8f55c9bd83177dd8b1dda67af2d137cb))
* **engines:** lead the TTS chain with azure-tts and record provenance ([#630](https://github.com/1StepMore/AutoMedia/issues/630)) ([#641](https://github.com/1StepMore/AutoMedia/issues/641)) ([fb8db14](https://github.com/1StepMore/AutoMedia/commit/fb8db14314bee9443ce2cb852a9099eef8debd42))
* **engines:** raise Azure TTS default output to 192 kbps (AutoMedia[#603](https://github.com/1StepMore/AutoMedia/issues/603)) ([#604](https://github.com/1StepMore/AutoMedia/issues/604)) ([ab92677](https://github.com/1StepMore/AutoMedia/commit/ab926771497f4fd4fd7e1a30a51513be4a34ed18))
* **gates:** cap G1 targeted rewrite with budget, no-progress stop and 180s timeout ([#651](https://github.com/1StepMore/AutoMedia/issues/651)) ([#653](https://github.com/1StepMore/AutoMedia/issues/653)) ([39f0874](https://github.com/1StepMore/AutoMedia/commit/39f0874cddbfbdf02a652855062f51c63e199923))
* **gates:** demand the exact [TIMESTAMP] literal so P4 retries converge ([#608](https://github.com/1StepMore/AutoMedia/issues/608)) ([e88f5a6](https://github.com/1StepMore/AutoMedia/commit/e88f5a6fa6e752375e5fe11718ca7e476cb1d39e))
* **gates:** give G1 judge failures a real targeted rewrite ([#640](https://github.com/1StepMore/AutoMedia/issues/640), plan A) ([#650](https://github.com/1StepMore/AutoMedia/issues/650)) ([3e24c55](https://github.com/1StepMore/AutoMedia/commit/3e24c553d4980c4358086c1035b4e8c154331ec2))
* **gates:** hedge hook-claim tokens deterministically after the G0 rewrite (AutoMedia[#598](https://github.com/1StepMore/AutoMedia/issues/598)) ([#601](https://github.com/1StepMore/AutoMedia/issues/601)) ([6db80f9](https://github.com/1StepMore/AutoMedia/commit/6db80f98fac9e71171b29f2403ca3ad518093372))
* **gates:** hedge outcome-promise tokens at the image-track publish boundary ([#623](https://github.com/1StepMore/AutoMedia/issues/623)) ([8c9869c](https://github.com/1StepMore/AutoMedia/commit/8c9869c5516619b7adba50f944f9b07dac762e74))
* **gates:** judge V3 semantic consistency with an LLM, keep word-list numbers advisory ([#661](https://github.com/1StepMore/AutoMedia/issues/661)) ([cdaf261](https://github.com/1StepMore/AutoMedia/commit/cdaf261ba7c7dae0c4486b9bee0c8dac52dd908b))
* **gates:** narrow L2 Red Line 8 exemption to archive_status only (AutoMedia[#587](https://github.com/1StepMore/AutoMedia/issues/587)) ([#592](https://github.com/1StepMore/AutoMedia/issues/592)) ([12f597a](https://github.com/1StepMore/AutoMedia/commit/12f597a013aac3c65a0eb47e918dec7a5d5ab8b6))
* **gates:** record per-entry vision-qa evidence for V1 pass and fail ([#638](https://github.com/1StepMore/AutoMedia/issues/638)) ([#643](https://github.com/1StepMore/AutoMedia/issues/643)) ([59637ce](https://github.com/1StepMore/AutoMedia/commit/59637ceda158d494f70f8f0b4807b470a7b00772))
* **gates:** record unreadable VLM verdicts as unjudged, not unrelated ([#638](https://github.com/1StepMore/AutoMedia/issues/638)) ([#645](https://github.com/1StepMore/AutoMedia/issues/645)) ([71e3af9](https://github.com/1StepMore/AutoMedia/commit/71e3af9f436acd59b84a175af76d60b655e0e010))
* **gates:** rewrite Chinese officialese words so G1 retries converge (AutoMedia[#594](https://github.com/1StepMore/AutoMedia/issues/594)) ([#595](https://github.com/1StepMore/AutoMedia/issues/595)) ([3e0d60f](https://github.com/1StepMore/AutoMedia/commit/3e0d60f036b45f03c983cdac7bb92b13c7227c6e))
* **gates:** scope G0 plausibility to verifiable assertions and stop cascade-skipping downstream gates ([#626](https://github.com/1StepMore/AutoMedia/issues/626)) ([#634](https://github.com/1StepMore/AutoMedia/issues/634)) ([fee6226](https://github.com/1StepMore/AutoMedia/commit/fee6226997f924b0221bd731f37eadea20778381))
* **gates:** split long CJK sentences during G2 rewrite so retries converge (AutoMedia[#597](https://github.com/1StepMore/AutoMedia/issues/597)) ([#600](https://github.com/1StepMore/AutoMedia/issues/600)) ([b0f4a12](https://github.com/1StepMore/AutoMedia/commit/b0f4a12a9985787d59c24bdb0e22481bb65460c4))
* **gates:** stop empty quality retries when G1 LLM judge marks non-retryable ([#640](https://github.com/1StepMore/AutoMedia/issues/640)) ([#642](https://github.com/1StepMore/AutoMedia/issues/642)) ([74e288a](https://github.com/1StepMore/AutoMedia/commit/74e288ac1f416dcd4f222d42bcb03e388718832d))
* **llm:** bound structured-completion wall-clock and consume llm timeout ([#621](https://github.com/1StepMore/AutoMedia/issues/621)) ([#622](https://github.com/1StepMore/AutoMedia/issues/622)) ([19305ea](https://github.com/1StepMore/AutoMedia/commit/19305ea33b4c14c938fe3fef6223403f9b278eea))
* **llm:** escalate truncated empty completions and record provenance ([#624](https://github.com/1StepMore/AutoMedia/issues/624)) ([e4abbdf](https://github.com/1StepMore/AutoMedia/commit/e4abbdfadef419fc6bbdcf1cd9f6896d00938326))
* **llm:** escalate truncated structured outputs and record provenance ([#625](https://github.com/1StepMore/AutoMedia/issues/625)) ([#631](https://github.com/1StepMore/AutoMedia/issues/631)) ([b97459e](https://github.com/1StepMore/AutoMedia/commit/b97459eca5aaef07697fc8502756333d362dedf6))
* **llm:** map AUTOMEDIA_LLM_TIMEOUT to llm.text_generation.timeout ([#606](https://github.com/1StepMore/AutoMedia/issues/606)) ([50ed211](https://github.com/1StepMore/AutoMedia/commit/50ed21103a76a2598632f68849f54c42437965ec))
* **llm:** route LengthFinishReasonError into structured fallback + map reasoning model env ([#560](https://github.com/1StepMore/AutoMedia/issues/560)) ([#563](https://github.com/1StepMore/AutoMedia/issues/563)) ([fdc705f](https://github.com/1StepMore/AutoMedia/commit/fdc705f2d808abb954f74a3f5cb211ab141bbcfc))
* **mcp:** surface tool failures as protocol-level isError ([#704](https://github.com/1StepMore/AutoMedia/issues/704)) ([#709](https://github.com/1StepMore/AutoMedia/issues/709)) ([0926d4c](https://github.com/1StepMore/AutoMedia/commit/0926d4c18be9eb5a37679549f5cfb7156cfcf484))
* **media:** record the narrated draft's provenance and let the subtitle cell read it (AutoMedia[#599](https://github.com/1StepMore/AutoMedia/issues/599)) ([#602](https://github.com/1StepMore/AutoMedia/issues/602)) ([11d26a4](https://github.com/1StepMore/AutoMedia/commit/11d26a40888d36f4702a04d3b5065cc532769da6))
* **narration:** strip [Source: …] citations before TTS/subtitles ([#664](https://github.com/1StepMore/AutoMedia/issues/664)) ([93c2a57](https://github.com/1StepMore/AutoMedia/commit/93c2a57a7f7ab74e32a64bf9625a95e85fb507f3))
* **omni:** reject empty localize output + stamp L4 frontmatter at the adapter layer (AutoMedia[#588](https://github.com/1StepMore/AutoMedia/issues/588)) ([#593](https://github.com/1StepMore/AutoMedia/issues/593)) ([ae628af](https://github.com/1StepMore/AutoMedia/commit/ae628aff60cdc74f1a8423f3a0eccb378ad141da))
* **pipelines:** detect non-converging quality retries and record candidates ([#637](https://github.com/1StepMore/AutoMedia/issues/637)) ([#639](https://github.com/1StepMore/AutoMedia/issues/639)) ([48ea7ed](https://github.com/1StepMore/AutoMedia/commit/48ea7ed99792fb5f0d779a6ba9d42035820ed58e))
* **pipelines:** timeline ffprobe/ffmpeg find_tool resolution ([#574](https://github.com/1StepMore/AutoMedia/issues/574)) ([#578](https://github.com/1StepMore/AutoMedia/issues/578)) ([37166d9](https://github.com/1StepMore/AutoMedia/commit/37166d983d5df978f01dcefc2826598dd2fe7fb1))
* **subtitle:** extract only spoken lines for SRT cues ([#654](https://github.com/1StepMore/AutoMedia/issues/654)) ([#655](https://github.com/1StepMore/AutoMedia/issues/655)) ([5e819c6](https://github.com/1StepMore/AutoMedia/commit/5e819c62a64f691e078c7c45010b57d9d074e706))
* **text-cleaning:** also strip the plural [Sources: …] citation marker ([#664](https://github.com/1StepMore/AutoMedia/issues/664)) ([#689](https://github.com/1StepMore/AutoMedia/issues/689)) ([9817eb8](https://github.com/1StepMore/AutoMedia/commit/9817eb8699fc4866ada8231b69c40c75658df403))
* **validation:** pin the scenario child PATH to the running interpreter's bin dir ([#676](https://github.com/1StepMore/AutoMedia/issues/676)) ([#679](https://github.com/1StepMore/AutoMedia/issues/679)) ([569913c](https://github.com/1StepMore/AutoMedia/commit/569913cc49902d88f98a68d7b4d9d1216a4b9e22))
* **validation:** read last status across recent runs, not only latest.txt (AutoMedia[#591](https://github.com/1StepMore/AutoMedia/issues/591)) ([#596](https://github.com/1StepMore/AutoMedia/issues/596)) ([ad73aeb](https://github.com/1StepMore/AutoMedia/commit/ad73aeb40b07c699d8712761e7ac2c3b0faab05d))
* **validation:** reject caller env values with unresolved ${...} references ([#566](https://github.com/1StepMore/AutoMedia/issues/566)) ([#616](https://github.com/1StepMore/AutoMedia/issues/616)) ([e7b64b4](https://github.com/1StepMore/AutoMedia/commit/e7b64b45236d9aac9e4d6df91ed3989c9ebee05d))
* **validation:** resolve bare POSIX utilities for CLI steps on Windows ([#633](https://github.com/1StepMore/AutoMedia/issues/633)) ([02eb6c9](https://github.com/1StepMore/AutoMedia/commit/02eb6c973f715c1bf3da3c6715cc2c541af06bf7))
* **validation:** seed every llm task slot and report vacuous vision QA ([#646](https://github.com/1StepMore/AutoMedia/issues/646)) ([#648](https://github.com/1StepMore/AutoMedia/issues/648)) ([72d3c23](https://github.com/1StepMore/AutoMedia/commit/72d3c2369d00062a75b7dfeec329db6d5ce3ba65))
* **validation:** win32 CLIAdapter tolerant decode + platform-aware shlex ([#559](https://github.com/1StepMore/AutoMedia/issues/559)) ([2f190e3](https://github.com/1StepMore/AutoMedia/commit/2f190e3462e6980e5fc54329d4bd48739513c73f))
* **video:** cap one endless scene sentence and drop table dumps ([#660](https://github.com/1StepMore/AutoMedia/issues/660)) ([#690](https://github.com/1StepMore/AutoMedia/issues/690)) ([49114c8](https://github.com/1StepMore/AutoMedia/commit/49114c855832b95be297fd2a5e5f6f8c12af6fca))
* **video:** clamp per-scene on-screen text and drop the duplicated title line ([#660](https://github.com/1StepMore/AutoMedia/issues/660)) ([#662](https://github.com/1StepMore/AutoMedia/issues/662)) ([b266063](https://github.com/1StepMore/AutoMedia/commit/b266063378a87a486cd32307ca33ee6c66379b11))
* **video:** generate the first scene image instead of reusing the cover ([#677](https://github.com/1StepMore/AutoMedia/issues/677)) ([#680](https://github.com/1StepMore/AutoMedia/issues/680)) ([c00b46c](https://github.com/1StepMore/AutoMedia/commit/c00b46c1014ef942e83dd55779369679ce363606))
* **video:** judge frames against on-screen text, fix V5 residue/anchor false positives ([#670](https://github.com/1StepMore/AutoMedia/issues/670) [#671](https://github.com/1StepMore/AutoMedia/issues/671) [#672](https://github.com/1StepMore/AutoMedia/issues/672)) ([9a176da](https://github.com/1StepMore/AutoMedia/commit/9a176dae12058546408d7284179af3089d9e30bf))
* **video:** keep the scene image prompt inside SD1.5's CLIP window ([#681](https://github.com/1StepMore/AutoMedia/issues/681)) ([#683](https://github.com/1StepMore/AutoMedia/issues/683)) ([fea5c82](https://github.com/1StepMore/AutoMedia/commit/fea5c82103fb66de251268e31d09d8499f4ca35e))
* **video:** retry flaky VLM verdicts, split cues on punctuation, break titles at boundaries ([#666](https://github.com/1StepMore/AutoMedia/issues/666) [#667](https://github.com/1StepMore/AutoMedia/issues/667) [#668](https://github.com/1StepMore/AutoMedia/issues/668)) ([3a831ad](https://github.com/1StepMore/AutoMedia/commit/3a831ad83826ae4f17a6bbb5a99196688bf162df))
* **win32:** make the local pre-commit suite pass on Windows ([#605](https://github.com/1StepMore/AutoMedia/issues/605)) ([5fbfd78](https://github.com/1StepMore/AutoMedia/commit/5fbfd786a2dea74ef3d16554da3dab78b8a52a4f))
* **win32:** make the rollback-behavior scenario runnable on Windows ([#564](https://github.com/1StepMore/AutoMedia/issues/564)) ([#614](https://github.com/1StepMore/AutoMedia/issues/614)) ([836d003](https://github.com/1StepMore/AutoMedia/commit/836d00357215d745ff1a2832f396b5abaa108834))


### Dependencies

* **deps:** bump bridgecrewio/checkov-action ([#551](https://github.com/1StepMore/AutoMedia/issues/551)) ([17d06e2](https://github.com/1StepMore/AutoMedia/commit/17d06e2f92f720d465f6b4ecfc66c2d9670230aa))


### Documentation

* **cli-reference:** 补 projects get-assets 与 validate sign 的参数表 ([#711](https://github.com/1StepMore/AutoMedia/issues/711)) ([#712](https://github.com/1StepMore/AutoMedia/issues/712)) ([c6a8ef6](https://github.com/1StepMore/AutoMedia/commit/c6a8ef68f602cf7dd68262e7eaa19aaa03079c31))
* **mcp:** describe every MCP tool parameter ([#713](https://github.com/1StepMore/AutoMedia/issues/713)) ([07f0891](https://github.com/1StepMore/AutoMedia/commit/07f0891d57fdb79d3135e3c36fb16e058e98c796)), closes [#705](https://github.com/1StepMore/AutoMedia/issues/705)
* **onboarding:** make the quickstart match the code ([#699](https://github.com/1StepMore/AutoMedia/issues/699)) ([#701](https://github.com/1StepMore/AutoMedia/issues/701)) ([c93eb2e](https://github.com/1StepMore/AutoMedia/commit/c93eb2ecfc46c05a1d399dbe042236f0ec32ec0a))

## [1.17.5](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.17.4...automedia-v1.17.5) (2026-11-16)


### Bug Fixes

* **core:** guard POSIX-only pwd lookup with sys.platform so win32 mypy passes ([#547](https://github.com/1StepMore/AutoMedia/issues/547)) ([#549](https://github.com/1StepMore/AutoMedia/issues/549)) ([66468f9](https://github.com/1StepMore/AutoMedia/commit/66468f9fdb693b49fdba296236407949b493a0a2))
* **core:** report .env resolution and warn on HOME mismatch ([#542](https://github.com/1StepMore/AutoMedia/issues/542)) ([#544](https://github.com/1StepMore/AutoMedia/issues/544)) ([d54b4ea](https://github.com/1StepMore/AutoMedia/commit/d54b4eaebc8bd45fa952ae9c2c67c47ac6b2238f))
* **engines:** warn when a configured chain candidate is dropped ([#541](https://github.com/1StepMore/AutoMedia/issues/541)) ([#543](https://github.com/1StepMore/AutoMedia/issues/543)) ([77aac2c](https://github.com/1StepMore/AutoMedia/commit/77aac2c23defaa4ccb44b3e45a80fa61fae19ae0))
* **style:** apply pre-commit ruff-format to 4 files left behind by [#543](https://github.com/1StepMore/AutoMedia/issues/543)/[#544](https://github.com/1StepMore/AutoMedia/issues/544) ([#548](https://github.com/1StepMore/AutoMedia/issues/548)) ([#550](https://github.com/1StepMore/AutoMedia/issues/550)) ([86b84e0](https://github.com/1StepMore/AutoMedia/commit/86b84e02a40fe8bb1e7fbd0dcc4caa136a5d7539))

## [1.17.4](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.17.3...automedia-v1.17.4) (2026-11-14)


### Bug Fixes

* **make:** guard python targets against a wrong interpreter ([#536](https://github.com/1StepMore/AutoMedia/issues/536)) ([#538](https://github.com/1StepMore/AutoMedia/issues/538)) ([e7faaf0](https://github.com/1StepMore/AutoMedia/commit/e7faaf0d1d3c0fbf41426456c073538c73ee2fd0))

## [1.17.3](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.17.2...automedia-v1.17.3) (2026-11-14)


### Bug Fixes

* **g0:** share the HOOK CLAIMS ban list and add deterministic hedged criteria ([#520](https://github.com/1StepMore/AutoMedia/issues/520)) ([#528](https://github.com/1StepMore/AutoMedia/issues/528)) ([310a1a2](https://github.com/1StepMore/AutoMedia/commit/310a1a2151659f19fbe79157b9d93280ad5d108c))
* **llm:** add the thinking-disable pathway via extra_body ([#525](https://github.com/1StepMore/AutoMedia/issues/525)) ([#527](https://github.com/1StepMore/AutoMedia/issues/527)) ([368d1da](https://github.com/1StepMore/AutoMedia/commit/368d1da4f006c4043f9a8c7fedf1891377f06e7d))


### Dependencies

* **deps:** bump opentelemetry-api from 1.45.1 to 1.45.2 ([#529](https://github.com/1StepMore/AutoMedia/issues/529)) ([b2859e2](https://github.com/1StepMore/AutoMedia/commit/b2859e2459082489d31206960ba22948d7fb2788))
* **deps:** bump soupsieve from 2.9 to 4.0 ([#526](https://github.com/1StepMore/AutoMedia/issues/526)) ([2532ded](https://github.com/1StepMore/AutoMedia/commit/2532ded4ee56c873b9a17bfb0216b48b7039de85))

## [1.17.2](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.17.1...automedia-v1.17.2) (2026-11-13)


### Bug Fixes

* **asr:** settle HF_ENDPOINT to hf-mirror before whisper model downloads ([#512](https://github.com/1StepMore/AutoMedia/issues/512)) ([#514](https://github.com/1StepMore/AutoMedia/issues/514)) ([7890807](https://github.com/1StepMore/AutoMedia/commit/7890807826300649f02590ba5505bd9db1d88e42))
* **engines:** replace glob slideshow input with a concat list ([#505](https://github.com/1StepMore/AutoMedia/issues/505)) ([#506](https://github.com/1StepMore/AutoMedia/issues/506)) ([d85ea0f](https://github.com/1StepMore/AutoMedia/commit/d85ea0f2da3de74249fe54107c1953b6d998b99b))
* **engines:** resolve ffmpeg/ffprobe from the own tools dir and pin discoveries ([#510](https://github.com/1StepMore/AutoMedia/issues/510)) ([#513](https://github.com/1StepMore/AutoMedia/issues/513)) ([2e2cc4f](https://github.com/1StepMore/AutoMedia/commit/2e2cc4f6576e87b79cf70250388df0f4f1b0310a))
* **gates:** report V1 review instead of pass on partial vision coverage ([#498](https://github.com/1StepMore/AutoMedia/issues/498)) ([#503](https://github.com/1StepMore/AutoMedia/issues/503)) ([9fc5a3d](https://github.com/1StepMore/AutoMedia/commit/9fc5a3db44deeed638a540996d5c1855aa6fb379))
* **hitl:** scope awaiting-gate history scan to the rerun's project id ([#507](https://github.com/1StepMore/AutoMedia/issues/507)) ([#509](https://github.com/1StepMore/AutoMedia/issues/509)) ([f737130](https://github.com/1StepMore/AutoMedia/commit/f737130a43073d11896fdf55dc60a58630d92f49))
* **hyperframes:** render at the platform frame size and verify the output ([#511](https://github.com/1StepMore/AutoMedia/issues/511)) ([#519](https://github.com/1StepMore/AutoMedia/issues/519)) ([c903d8e](https://github.com/1StepMore/AutoMedia/commit/c903d8ef9a53316d991c023ad859703533913195))
* **prompts:** ban unverifiable outcome promises in hooks and anchor G0 rewrites to token-level hedging ([#520](https://github.com/1StepMore/AutoMedia/issues/520)) ([#522](https://github.com/1StepMore/AutoMedia/issues/522)) ([423257c](https://github.com/1StepMore/AutoMedia/commit/423257ce9f8e3d9ce1fbf3b1633a63d01d08f6db))
* **remotion:** render at the platform frame size and verify the output ([#511](https://github.com/1StepMore/AutoMedia/issues/511)) ([#523](https://github.com/1StepMore/AutoMedia/issues/523)) ([eb1b3f1](https://github.com/1StepMore/AutoMedia/commit/eb1b3f19a5625fc46a5623bb5fbe81a27d24e950))
* **vlm:** extract the verdict JSON from prose-wrapped answers ([#516](https://github.com/1StepMore/AutoMedia/issues/516)) ([#517](https://github.com/1StepMore/AutoMedia/issues/517)) ([2a6fe9b](https://github.com/1StepMore/AutoMedia/commit/2a6fe9b3e7536dac4d674a66d0e1526367d1a79f))

## [1.17.1](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.17.0...automedia-v1.17.1) (2026-11-11)


### Bug Fixes

* **narration:** drop emoji instead of speaking them and keep the last SRT cue whole ([#496](https://github.com/1StepMore/AutoMedia/issues/496)) ([#501](https://github.com/1StepMore/AutoMedia/issues/501)) ([05c2b3a](https://github.com/1StepMore/AutoMedia/commit/05c2b3afa40570b3a13fbf3f5c003beffb0a721e))
* **pipelines:** give short-video its cover and a 04_subtitle SRT ([#495](https://github.com/1StepMore/AutoMedia/issues/495)) ([#500](https://github.com/1StepMore/AutoMedia/issues/500)) ([75e510e](https://github.com/1StepMore/AutoMedia/commit/75e510e8c4f025ad5f6d7be6aa68d90229b48060))

## [1.17.0](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.16.0...automedia-v1.17.0) (2026-11-11)


### Features

* **pipelines:** offline keyword extraction behind V3 ([#471](https://github.com/1StepMore/AutoMedia/issues/471)) ([#490](https://github.com/1StepMore/AutoMedia/issues/490)) ([01aa57b](https://github.com/1StepMore/AutoMedia/commit/01aa57b597639db948368375e45d92ba4546c024))
* **pipelines:** pluggable VLM client for V1 frame judging ([#473](https://github.com/1StepMore/AutoMedia/issues/473)) ([#492](https://github.com/1StepMore/AutoMedia/issues/492)) ([9586033](https://github.com/1StepMore/AutoMedia/commit/95860332b7a770670cd740d78982aa04e2d8e148))
* **pipelines:** real lint executor behind V0 — SRT structure, monotonic times, script fields ([#470](https://github.com/1StepMore/AutoMedia/issues/470)) ([#489](https://github.com/1StepMore/AutoMedia/issues/489)) ([71fc193](https://github.com/1StepMore/AutoMedia/commit/71fc193bb4e3c3a793c3c548a3eb9746068b5b46))
* **pipelines:** voice-params producer behind V4 — TTS adapter records actual voice ([#472](https://github.com/1StepMore/AutoMedia/issues/472)) ([#491](https://github.com/1StepMore/AutoMedia/issues/491)) ([89e6917](https://github.com/1StepMore/AutoMedia/commit/89e691782bb57e58ea3bd56f92a11cd1a459a14f))


### Bug Fixes

* **config:** honor AUTOMEDIA_CONFIG_DIR in load_config layers 3/4/5 ([#478](https://github.com/1StepMore/AutoMedia/issues/478)) ([#486](https://github.com/1StepMore/AutoMedia/issues/486)) ([14a5063](https://github.com/1StepMore/AutoMedia/commit/14a5063ec67b787bf9a0b610c74d144826821043))
* **core:** name the empty provider when model config is corrupted ([#467](https://github.com/1StepMore/AutoMedia/issues/467)) ([#485](https://github.com/1StepMore/AutoMedia/issues/485)) ([c5c1874](https://github.com/1StepMore/AutoMedia/commit/c5c1874ab69d6040d3269bc1a5784c6a98cb6208))
* **engines:** fallback cards draw topic copy, never SD quality tags ([#463](https://github.com/1StepMore/AutoMedia/issues/463)) ([#484](https://github.com/1StepMore/AutoMedia/issues/484)) ([f2679c3](https://github.com/1StepMore/AutoMedia/commit/f2679c3665daebb2f00f56ecdfde505fb12d488b))
* **engines:** video chain fallback + job-level blocked_by for missing renders ([#476](https://github.com/1StepMore/AutoMedia/issues/476)) ([#488](https://github.com/1StepMore/AutoMedia/issues/488)) ([7f5be3b](https://github.com/1StepMore/AutoMedia/commit/7f5be3b4d604fc25b6dd29242ae9344965188d70))
* **gate-report:** name the failing check when a gate has no error ([#477](https://github.com/1StepMore/AutoMedia/issues/477)) ([#479](https://github.com/1StepMore/AutoMedia/issues/479)) ([9bc5352](https://github.com/1StepMore/AutoMedia/commit/9bc5352e49bfdea344f5b8ad3e4131f0afefb5af))
* **gates:** G3 tolerates dict/list/None brand_identity instead of crashing ([#460](https://github.com/1StepMore/AutoMedia/issues/460)) ([#480](https://github.com/1StepMore/AutoMedia/issues/480)) ([048eb62](https://github.com/1StepMore/AutoMedia/commit/048eb627258c19ffed01993fe8ea9a2d8d231445))
* **narration:** drop section-heading words in label form, not prose ([#461](https://github.com/1StepMore/AutoMedia/issues/461)) ([#487](https://github.com/1StepMore/AutoMedia/issues/487)) ([d165f0e](https://github.com/1StepMore/AutoMedia/commit/d165f0e2e7601b4a298eaa03430a93ccd31fe96e))
* **pipelines:** clean image-track copy at the draft-to-publish boundary ([#464](https://github.com/1StepMore/AutoMedia/issues/464)) ([#481](https://github.com/1StepMore/AutoMedia/issues/481)) ([837b4ea](https://github.com/1StepMore/AutoMedia/commit/837b4eab37a9d2e8eaba5daf6b37b788b127489c))
* **ui:** route the selected platform into the media spec ([#494](https://github.com/1StepMore/AutoMedia/issues/494)) ([#499](https://github.com/1StepMore/AutoMedia/issues/499)) ([48e02c0](https://github.com/1StepMore/AutoMedia/commit/48e02c002415e20cb6f58b03a4b81aea68fe7474))
* **validation:** seed minimal model_config.yaml into owned sandbox config ([#466](https://github.com/1StepMore/AutoMedia/issues/466)) ([#483](https://github.com/1StepMore/AutoMedia/issues/483)) ([8554bde](https://github.com/1StepMore/AutoMedia/commit/8554bde4b618a74647f0aacec85aa31808eed152))


### Documentation

* cross-repo boundary clause + fix 'edit the canonical copy in AutoInfo' wording ([#474](https://github.com/1StepMore/AutoMedia/issues/474)) ([#493](https://github.com/1StepMore/AutoMedia/issues/493)) ([df1cb54](https://github.com/1StepMore/AutoMedia/commit/df1cb54695217558ad0e52bd8b4b366e42c10cd2))

## [1.16.0](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.15.1...automedia-v1.16.0) (2026-11-10)


### Features

* **adapters:** dry-run publish engine, contract suite, credentials matrix ([#465](https://github.com/1StepMore/AutoMedia/issues/465)) ([f359923](https://github.com/1StepMore/AutoMedia/commit/f359923603504f9f383ab0801897e61f62422c33))


### Bug Fixes

* **gates:** judge V5 by cue anchoring, order and residue, not similarity ([#469](https://github.com/1StepMore/AutoMedia/issues/469)) ([#475](https://github.com/1StepMore/AutoMedia/issues/475)) ([885e55b](https://github.com/1StepMore/AutoMedia/commit/885e55b06b2f2b583f3cddd674b3257b3c64cbcb))
* **pipeline:** stop narration and SRT from reading script structure aloud ([#455](https://github.com/1StepMore/AutoMedia/issues/455)) ([#459](https://github.com/1StepMore/AutoMedia/issues/459)) ([b35d4c9](https://github.com/1StepMore/AutoMedia/commit/b35d4c95d921c9c2a88eac45442ce1e05a7097e4))

## [1.15.1](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.15.0...automedia-v1.15.1) (2026-11-09)


### Bug Fixes

* **cli:** reject bad --mode in a callback so typer 0.29 works ([#457](https://github.com/1StepMore/AutoMedia/issues/457)) ([9f27048](https://github.com/1StepMore/AutoMedia/commit/9f270480129d5addb1320303ffa8e0a766edc5ab))
* **gates:** surface why a gate failed in history and logs ([#452](https://github.com/1StepMore/AutoMedia/issues/452)) ([aba8a0e](https://github.com/1StepMore/AutoMedia/commit/aba8a0ec7bda48c748ee09eaeaeff13b80fd8c0e)), closes [#442](https://github.com/1StepMore/AutoMedia/issues/442)
* **pipeline:** strip emphasis markup from narration and SRT cues ([#451](https://github.com/1StepMore/AutoMedia/issues/451)) ([9c3bc34](https://github.com/1StepMore/AutoMedia/commit/9c3bc34be15e12e489498894f77ea53cf0cc44d5)), closes [#444](https://github.com/1StepMore/AutoMedia/issues/444)


### Dependencies

* **deps:** bump setuptools to 84.2.1 in uv.lock ([#450](https://github.com/1StepMore/AutoMedia/issues/450)) ([8fe9629](https://github.com/1StepMore/AutoMedia/commit/8fe9629a565c1c448938cf09800f890a197d7894))

## [1.15.0](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.14.4...automedia-v1.15.0) (2026-11-09)


### Features

* **mcp:** retire the four deprecated tool aliases (68 -&gt; 64 tools) ([#437](https://github.com/1StepMore/AutoMedia/issues/437)) ([170115b](https://github.com/1StepMore/AutoMedia/commit/170115b2e7e230fbbe44c85c977cd25f1a60d1d7))
* **video:** fail instead of silently degrading to slideshow, unify V-gate criteria ([#414](https://github.com/1StepMore/AutoMedia/issues/414)) ([#439](https://github.com/1StepMore/AutoMedia/issues/439)) ([ef436e4](https://github.com/1StepMore/AutoMedia/commit/ef436e4a706de080eeed6fda1f35c12d8f53122b))


### Dependencies

* **deps:** bump bridgecrewio/checkov-action ([#443](https://github.com/1StepMore/AutoMedia/issues/443)) ([be412b7](https://github.com/1StepMore/AutoMedia/commit/be412b7a734e5b87dd605068f2eecd0840a893b0))

## [1.14.4](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.14.3...automedia-v1.14.4) (2026-11-08)


### Bug Fixes

* **validation:** suppress bandit B108 on the pinned fixture entry ([#433](https://github.com/1StepMore/AutoMedia/issues/433)) ([9a3cecd](https://github.com/1StepMore/AutoMedia/commit/9a3cecd21f03730b007c81b881ac55bf5b80ff40)), closes [#432](https://github.com/1StepMore/AutoMedia/issues/432)

## [1.14.3](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.14.2...automedia-v1.14.3) (2026-11-08)


### Bug Fixes

* **llm:** 跨 provider fallback 不再继承主块 api_key（[#407](https://github.com/1StepMore/AutoMedia/issues/407)） ([#408](https://github.com/1StepMore/AutoMedia/issues/408)) ([42b901c](https://github.com/1StepMore/AutoMedia/commit/42b901c18c1766080406de93abee8f1f6efca322))


### Documentation

* move generated doc inventory into docs/dev/ ([#409](https://github.com/1StepMore/AutoMedia/issues/409)) ([a0e9f76](https://github.com/1StepMore/AutoMedia/commit/a0e9f7667b97a151eff5955c8d6100268be2da58))
* sync the generic doc-architecture playbook and pin its hash ([#410](https://github.com/1StepMore/AutoMedia/issues/410)) ([#417](https://github.com/1StepMore/AutoMedia/issues/417)) ([90ed000](https://github.com/1StepMore/AutoMedia/commit/90ed0000ff20c0b67122206ef07c72bbac0a5771))

## [1.14.2](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.14.1...automedia-v1.14.2) (2026-11-05)


### Bug Fixes

* **video:** 修复 vision_entries 抽帧的 subprocess 捕获——真实环境 None.decode 崩溃（[#387](https://github.com/1StepMore/AutoMedia/issues/387) 后续） ([#403](https://github.com/1StepMore/AutoMedia/issues/403)) ([d03f3ce](https://github.com/1StepMore/AutoMedia/commit/d03f3ceff184ea9d75e615365b448130dd46f618))

## [1.14.1](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.14.0...automedia-v1.14.1) (2026-11-05)


### Bug Fixes

* **gates:** level-2 media stage, Chinese copy judgement, script identity window ([#374](https://github.com/1StepMore/AutoMedia/issues/374), [#375](https://github.com/1StepMore/AutoMedia/issues/375), [#379](https://github.com/1StepMore/AutoMedia/issues/379)) ([#385](https://github.com/1StepMore/AutoMedia/issues/385)) ([72dd49e](https://github.com/1StepMore/AutoMedia/commit/72dd49e4fe6b55a91c60584ef55f74a9605bd0aa))
* **gates:** 判定 V5 字幕以旁白原文为基准，ASR 降为独立诊断项（[#392](https://github.com/1StepMore/AutoMedia/issues/392)） ([#400](https://github.com/1StepMore/AutoMedia/issues/400)) ([5717715](https://github.com/1StepMore/AutoMedia/commit/5717715f405f5195c01e88752324b5df652903e9))
* **gates:** 识别中文 CTA + 旁白/字幕剔除舞台提示（[#388](https://github.com/1StepMore/AutoMedia/issues/388), [#390](https://github.com/1StepMore/AutoMedia/issues/390)） ([#396](https://github.com/1StepMore/AutoMedia/issues/396)) ([2367ab9](https://github.com/1StepMore/AutoMedia/commit/2367ab96d66c0f711c2c119f1894de398bfdfdab))
* **media:** platform frame size, script subtitles, per-scene assets, visible degradation ([#376](https://github.com/1StepMore/AutoMedia/issues/376), [#377](https://github.com/1StepMore/AutoMedia/issues/377), [#378](https://github.com/1StepMore/AutoMedia/issues/378), [#383](https://github.com/1StepMore/AutoMedia/issues/383)) ([#386](https://github.com/1StepMore/AutoMedia/issues/386)) ([5ceb9a9](https://github.com/1StepMore/AutoMedia/commit/5ceb9a9786f41a2b8c2512d1ebdb1cd310aafa6b))
* **ui:** 进度实时更新 + 递归脱敏嵌套密钥 + 缺 master key 时账号区不再 500 ([#384](https://github.com/1StepMore/AutoMedia/issues/384)) ([79b2d16](https://github.com/1StepMore/AutoMedia/commit/79b2d16d42daf72495bd769b04efe39ab2332a11))
* **video:** 发现本地 GSAP，HyperFrames 不再因 CDN 不可达而整轮渲染失败 ([#399](https://github.com/1StepMore/AutoMedia/issues/399)) ([d343ec2](https://github.com/1StepMore/AutoMedia/commit/d343ec25a742db44d45ae252f88c94db685b6942))
* **video:** 给 V1 真实 entries 生产者——逐场抽帧、面板短路、未判定如实记账（[#387](https://github.com/1StepMore/AutoMedia/issues/387)） ([#402](https://github.com/1StepMore/AutoMedia/issues/402)) ([3f4d392](https://github.com/1StepMore/AutoMedia/commit/3f4d392ccbea9395bb342c824584070979f7cc64))

## [1.14.0](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.13.0...automedia-v1.14.0) (2026-11-04)


### Features

* **accounts:** add/rotate/remove surface + master-key lifecycle docs ([#354](https://github.com/1StepMore/AutoMedia/issues/354)) ([83b8526](https://github.com/1StepMore/AutoMedia/commit/83b8526e8b6a39e6fcc6f8bf3b919755f8b42477))
* **accounts:** interactive browser login-capture into the encrypted credential store ([82dc594](https://github.com/1StepMore/AutoMedia/commit/82dc59441a7211ef771c4126225e99da3d38a211)), closes [#353](https://github.com/1StepMore/AutoMedia/issues/353)
* **adapters:** Xiaohongshu browser publish + Easy/Hard platform capability matrix ([#353](https://github.com/1StepMore/AutoMedia/issues/353)) ([df22e39](https://github.com/1StepMore/AutoMedia/commit/df22e395e3ac960df0381a6e52138ae5fd7b8a50))
* **cli:** credential-free demo mode for onboarding and smoke tests ([#360](https://github.com/1StepMore/AutoMedia/issues/360)) ([578f69b](https://github.com/1StepMore/AutoMedia/commit/578f69bcf50d3c6c531565fd8c6e2b444fb2a591))
* **engines:** Azure Speech TTS engine with fallback-chain integration ([#356](https://github.com/1StepMore/AutoMedia/issues/356)) ([2eadb52](https://github.com/1StepMore/AutoMedia/commit/2eadb52fb961ae3dcaa96f77c80b62d2156bbaa6))
* light productization batch — onboarding, platform prompts, remote engines, gap register ([e9d5f76](https://github.com/1StepMore/AutoMedia/commit/e9d5f76661ea3e300d384be7309ac0f961f8d783))
* **ui:** minimal local web UI over the SDK ([#358](https://github.com/1StepMore/AutoMedia/issues/358)) ([6b3d4b1](https://github.com/1StepMore/AutoMedia/commit/6b3d4b1cfbef74c8de5404de2b4eac3c725f9451))
* **video:** narration-aligned multi-scene hyperframes with motion-grammar templates ([#351](https://github.com/1StepMore/AutoMedia/issues/351)) ([bc1048a](https://github.com/1StepMore/AutoMedia/commit/bc1048a2a19d10f23a308ca8a4a145f80da94f23))
* **video:** remotion-track engine with WSL renderer + engine selection switch ([#351](https://github.com/1StepMore/AutoMedia/issues/351)) ([96cce09](https://github.com/1StepMore/AutoMedia/commit/96cce09d3817c07450e6368fe565dce314af77f5))


### Bug Fixes

* **mcp:** skip H0 human-review gate for agent-driven pipeline runs ([#347](https://github.com/1StepMore/AutoMedia/issues/347)) ([c5f88cd](https://github.com/1StepMore/AutoMedia/commit/c5f88cd57f828f9a34c997185ee6a462b9fd79bb))
* **prompts:** make content_writer length mode-driven, not a fixed range ([#349](https://github.com/1StepMore/AutoMedia/issues/349)) ([#370](https://github.com/1StepMore/AutoMedia/issues/370)) ([bd95b9a](https://github.com/1StepMore/AutoMedia/commit/bd95b9a64635900c980a555cf6184b6a01c834e0))
* **types:** clear the mypy errors blocking the CI lint job ([584733b](https://github.com/1StepMore/AutoMedia/commit/584733bd8fa178f6955de03f7289989ee23b4de0))
* **validation:** keep the coverage audit platform-independent and guard it ([#365](https://github.com/1StepMore/AutoMedia/issues/365)) ([#367](https://github.com/1StepMore/AutoMedia/issues/367)) ([ea9d019](https://github.com/1StepMore/AutoMedia/commit/ea9d019e05c044c6a2dcb5bc6ae189735c307b43))
* **validation:** strip ANSI styling from captured CLI output ([#366](https://github.com/1StepMore/AutoMedia/issues/366)) ([#369](https://github.com/1StepMore/AutoMedia/issues/369)) ([efdf0d4](https://github.com/1StepMore/AutoMedia/commit/efdf0d41fb86532fe7a747ab6ca5e792a4550a6e))


### Dependencies

* **deps:** bump bridgecrewio/checkov-action ([#348](https://github.com/1StepMore/AutoMedia/issues/348)) ([17d24e4](https://github.com/1StepMore/AutoMedia/commit/17d24e4e76e2bdb6a7cfd47d6d0c29074a5a97c5))


### Documentation

* register demo/ui in CLI command tables (consistency gate) ([76b5f5f](https://github.com/1StepMore/AutoMedia/commit/76b5f5fd6c6c5dfdad8d25d20dd94dc67bb93273))
* register the new user docs in mkdocs nav + GAP-SEC-2 status correction ([efbf07f](https://github.com/1StepMore/AutoMedia/commit/efbf07fa12868ed7a7c87f0bf5e4947028a538df))

## [1.13.0](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.12.0...automedia-v1.13.0) (2026-10-31)


### Features

* **gap:** 产物位置改由 Agent 自由决定——扫描器认 AUTOMEDIA_PROJECTS_DIR ([2df31ad](https://github.com/1StepMore/AutoMedia/commit/2df31ad64206fd25edc03ab7b38c403b917d63e3))
* **validation:** gate scenario threshold changes behind a waiver ledger (A7) ([f1081a0](https://github.com/1StepMore/AutoMedia/commit/f1081a0ce580f68705164f092d8af00f55aca59f))


### Bug Fixes

* **core:** pin UTF-8 and atomic writes for pipeline_md5.json (T2-1) ([ff8b6f7](https://github.com/1StepMore/AutoMedia/commit/ff8b6f70faf08e12eb1e47581f2da7d3d443b885))
* **engines:** pin asr-faster below av 19 and probe decoding ([#332](https://github.com/1StepMore/AutoMedia/issues/332)) ([#338](https://github.com/1StepMore/AutoMedia/issues/338)) ([05b6af0](https://github.com/1StepMore/AutoMedia/commit/05b6af05b6b6e7e0fe83cdb4b634ed9ca9a8b86a))
* **gap:** scan_projects 支持 extra_root + --scan-root CLI 参数 ([cc2083b](https://github.com/1StepMore/AutoMedia/commit/cc2083b4303aafb3c13b3cd8aa67d1cd53f7dc8b))
* **gates:** skip copy review when the mode has no article ([#335](https://github.com/1StepMore/AutoMedia/issues/335)) ([#339](https://github.com/1StepMore/AutoMedia/issues/339)) ([29d9b6a](https://github.com/1StepMore/AutoMedia/commit/29d9b6a325fb17b918f48ed0fcf88baf91bcc25c))
* **hitl:** never report a successful review for a finished pipeline (T2-3) ([d1a3a48](https://github.com/1StepMore/AutoMedia/commit/d1a3a48c2ed6075ac14eff2ba2b7b34ece52c1c4))
* **mcp:** declare the distribute-vs-publish boundary on all three surfaces ([#346](https://github.com/1StepMore/AutoMedia/issues/346)) ([4bc6754](https://github.com/1StepMore/AutoMedia/commit/4bc67548bc08058eec7970ce6aaa1e36a42d525a))
* **mcp:** fail-closed allowlist for caller-supplied paths (T2-2) ([af54d1e](https://github.com/1StepMore/AutoMedia/commit/af54d1e356b3ec75365e883b004726042e634ef1))
* **media:** smoke-probe CLI availability; keep audio when transcription fails ([#344](https://github.com/1StepMore/AutoMedia/issues/344)) ([5a79027](https://github.com/1StepMore/AutoMedia/commit/5a79027971b86f1434109690e89c20e7e6c9da74))
* **validation:** grade subtitle text against the narrated script ([#336](https://github.com/1StepMore/AutoMedia/issues/336)) ([#341](https://github.com/1StepMore/AutoMedia/issues/341)) ([9063f89](https://github.com/1StepMore/AutoMedia/commit/9063f89461f143afa604a316b8c297f091a629a2))
* **validation:** sandbox every run's config and projects dirs ([#333](https://github.com/1StepMore/AutoMedia/issues/333), [#334](https://github.com/1StepMore/AutoMedia/issues/334)) ([#340](https://github.com/1StepMore/AutoMedia/issues/340)) ([759e798](https://github.com/1StepMore/AutoMedia/commit/759e798d843dc345778fe290cf328465ed5ca95f))


### Dependencies

* **deps:** bump bridgecrewio/checkov-action ([#328](https://github.com/1StepMore/AutoMedia/issues/328)) ([83f2b1b](https://github.com/1StepMore/AutoMedia/commit/83f2b1b36f04bba6fd47900b7501167fa9f3f938))
* **deps:** bump litellm from 1.91.5 to 1.100.4 ([#331](https://github.com/1StepMore/AutoMedia/issues/331)) ([bab036c](https://github.com/1StepMore/AutoMedia/commit/bab036c0d0a0901e9e24342be99af175d8b7571d))


### Documentation

* **decision,hitl:** mark dormant scaffolds; rewrite project-validation skill (A4, A1) ([eb51c7f](https://github.com/1StepMore/AutoMedia/commit/eb51c7f2e74605d1bbf683011c98de16da6c7f2b))
* **hitl:** mark dormant surfaces honestly; fix ghost references (T1-1, T1-2, A2/A3) ([be94da6](https://github.com/1StepMore/AutoMedia/commit/be94da6d472a7f3b092b8bf98fb193d4af9a756c))
* **plan:** mark the A6 completion in the execution log ([9a661c1](https://github.com/1StepMore/AutoMedia/commit/9a661c1664bc4a7fc22c898b94d9e3fc60cb11c4))
* **plan:** record the 2026-10-30 execution log in the remediation plan ([7b2e8d9](https://github.com/1StepMore/AutoMedia/commit/7b2e8d92d569883683657a566945478348159814))
* **plan:** record the A1/A4-A7 execution log in the remediation plan ([6872abd](https://github.com/1StepMore/AutoMedia/commit/6872abd79b60b69b5aa6423191cc4b83180bebba))
* **validation:** prune the standards vocabulary to the citation set (A5) ([7939190](https://github.com/1StepMore/AutoMedia/commit/793919049dd92fc07b264db9bce036302c9ed5ce))

## [1.12.0](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.11.1...automedia-v1.12.0) (2026-10-27)


### Features

* **validation:** prove production artifacts end to end ([#329](https://github.com/1StepMore/AutoMedia/issues/329)) ([9255242](https://github.com/1StepMore/AutoMedia/commit/925524298eb2651e07c072014915d927260a5abc))

## [1.11.1](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.11.0...automedia-v1.11.1) (2026-10-24)


### Dependencies

* **deps:** bump filelock from 3.29.7 to 4.2.1 ([#307](https://github.com/1StepMore/AutoMedia/issues/307)) ([e6abaaa](https://github.com/1StepMore/AutoMedia/commit/e6abaaab0e3a844e82fae010c360b49b15943eca))

## [1.11.0](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.10.5...automedia-v1.11.0) (2026-10-24)


### Features

* **gates:** report why a gate skipped and whether its inputs exist ([#315](https://github.com/1StepMore/AutoMedia/issues/315)) ([d58a956](https://github.com/1StepMore/AutoMedia/commit/d58a956db99d45c33164a056c1344562f8d11ecd)), closes [#285](https://github.com/1StepMore/AutoMedia/issues/285)

## [1.10.5](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.10.4...automedia-v1.10.5) (2026-10-24)


### Bug Fixes

* **core:** give the project layout one source of truth ([#312](https://github.com/1StepMore/AutoMedia/issues/312)) ([26568da](https://github.com/1StepMore/AutoMedia/commit/26568da3d03635d8f38d6fa248c42c6d0b2c9af3)), closes [#284](https://github.com/1StepMore/AutoMedia/issues/284)

## [1.10.4](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.10.3...automedia-v1.10.4) (2026-10-23)


### Bug Fixes

* **pipeline:** wire workflow prompt overrides through to load_prompt ([#298](https://github.com/1StepMore/AutoMedia/issues/298)) ([5f54ed7](https://github.com/1StepMore/AutoMedia/commit/5f54ed7a567449a94be9f82771a1c2da886d8424)), closes [#281](https://github.com/1StepMore/AutoMedia/issues/281)


### Dependencies

* **deps:** bump virtualenv from 21.14.9 to 21.14.13 ([#302](https://github.com/1StepMore/AutoMedia/issues/302)) ([a047976](https://github.com/1StepMore/AutoMedia/commit/a0479768fb979f514795f799a26abe42660c85d4))


### Documentation

* gate the size claims the [#280](https://github.com/1StepMore/AutoMedia/issues/280) fix left ungated ([#308](https://github.com/1StepMore/AutoMedia/issues/308)) ([194b338](https://github.com/1StepMore/AutoMedia/commit/194b338f5b0ef5d7080edbd3e779c3f4e471b00c))

## [1.10.3](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.10.2...automedia-v1.10.3) (2026-10-23)


### Dependencies

* **deps:** bump opentelemetry-api from 1.43.0 to 1.45.1 ([#292](https://github.com/1StepMore/AutoMedia/issues/292)) ([d7427e9](https://github.com/1StepMore/AutoMedia/commit/d7427e9ffa3ff7a90390d09737951340c14cb7f0))
* **deps:** bump virtualenv from 21.7.13 to 21.14.9 ([#293](https://github.com/1StepMore/AutoMedia/issues/293)) ([2fe9401](https://github.com/1StepMore/AutoMedia/commit/2fe940151a63e7753e2510c8810ad7f379be2119))

## [1.10.2](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.10.1...automedia-v1.10.2) (2026-10-23)


### Bug Fixes

* **hooks:** enforce the GateHook readonly contract ([#294](https://github.com/1StepMore/AutoMedia/issues/294)) ([f458598](https://github.com/1StepMore/AutoMedia/commit/f4585988da6b25be4b7a5542486f540b0071b31d)), closes [#278](https://github.com/1StepMore/AutoMedia/issues/278)


### Documentation

* **mkdocs:** add ADR-006 and ADR-007 to the nav ([#289](https://github.com/1StepMore/AutoMedia/issues/289)) ([7793719](https://github.com/1StepMore/AutoMedia/commit/7793719ee8016c089fa62a4145616354e77db3e0)), closes [#276](https://github.com/1StepMore/AutoMedia/issues/276)
* refresh size claims and gate them against the tree ([#296](https://github.com/1StepMore/AutoMedia/issues/296)) ([9ef545e](https://github.com/1StepMore/AutoMedia/commit/9ef545ea30fe255b33c6cf67e6b832fb5ef9c335)), closes [#280](https://github.com/1StepMore/AutoMedia/issues/280)

## [1.10.1](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.10.0...automedia-v1.10.1) (2026-10-23)


### Bug Fixes

* **gates:** make V7 MD5 verification recompute the actual digest ([#274](https://github.com/1StepMore/AutoMedia/issues/274)) ([4f40432](https://github.com/1StepMore/AutoMedia/commit/4f4043280a83ae137deb600fa7d1c6c41727bb53)), closes [#270](https://github.com/1StepMore/AutoMedia/issues/270)
* **pipeline:** rehydrate the draft when resuming past CW ([#273](https://github.com/1StepMore/AutoMedia/issues/273)) ([35f39e5](https://github.com/1StepMore/AutoMedia/commit/35f39e533984b527bee06896456ff11e42fb9086)), closes [#269](https://github.com/1StepMore/AutoMedia/issues/269)
* **pipeline:** wire gate_engine retry config into GateEngine ([#272](https://github.com/1StepMore/AutoMedia/issues/272)) ([842fca4](https://github.com/1StepMore/AutoMedia/commit/842fca4f30d5ec465b910cc285dc12872bc6a377)), closes [#268](https://github.com/1StepMore/AutoMedia/issues/268)

## [1.10.0](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.9.1...automedia-v1.10.0) (2026-10-23)


### Features

* **project:** pull standard video asset pack on init ([#265](https://github.com/1StepMore/AutoMedia/issues/265)) ([acd48ac](https://github.com/1StepMore/AutoMedia/commit/acd48ac17963afcdd9986073da9d3977a4d7d6f8))

## [1.9.1](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.9.0...automedia-v1.9.1) (2026-10-22)


### Bug Fixes

* **changelog:** restore the 1.9.0 section to the commits it actually shipped ([#258](https://github.com/1StepMore/AutoMedia/issues/258)) ([b4eb081](https://github.com/1StepMore/AutoMedia/commit/b4eb08165459414c20cd2f615d3cb2396dcc5f8a))
* **gates:** make the engine verdict an aggregate, not a latch ([6337484](https://github.com/1StepMore/AutoMedia/commit/6337484f93e21924ce722d5c328fd1e7e11f2b4e))
* **slug:** cap Latin-only slugs so long topics stay creatable ([#264](https://github.com/1StepMore/AutoMedia/issues/264)) ([5370cb1](https://github.com/1StepMore/AutoMedia/commit/5370cb18bfd594ddd563110f9478cf859fbea731)), closes [#263](https://github.com/1StepMore/AutoMedia/issues/263)
* **slug:** 中英混排 topic 保留中文段，避免不同 topic 撞同一目录（[#256](https://github.com/1StepMore/AutoMedia/issues/256)） ([#257](https://github.com/1StepMore/AutoMedia/issues/257)) ([e73925a](https://github.com/1StepMore/AutoMedia/commit/e73925a3eba98eb1ba579424ed1dc41290531763))

## [1.9.0](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.8.15...automedia-v1.9.0) (2026-10-21)


### Bug Fixes

* **deps:** bump Pillow to 13 for pip-audit ([#254](https://github.com/1StepMore/AutoMedia/issues/254)) ([9b2dbcc](https://github.com/1StepMore/AutoMedia/commit/9b2dbccb61f721f305a7eb0fae7b1674a21a23ad))


### Dependencies

* **deps:** bump aiohttp from 3.14.3 to 3.14.4 ([#250](https://github.com/1StepMore/AutoMedia/issues/250)) ([3f0fcfd](https://github.com/1StepMore/AutoMedia/commit/3f0fcfd22fb9f2f6e3fbf483e42e16a34b7cc12d))
* **deps:** bump bridgecrewio/checkov-action ([#241](https://github.com/1StepMore/AutoMedia/issues/241)) ([1660b8e](https://github.com/1StepMore/AutoMedia/commit/1660b8e8853d295608d55b45f57221b33ce1e254))
* **deps:** bump certifi from 2026.6.17 to 2026.10.19 ([#252](https://github.com/1StepMore/AutoMedia/issues/252)) ([1e20a6e](https://github.com/1StepMore/AutoMedia/commit/1e20a6edffbf54d690964b46cb57b41c2b758b1e))

## [1.8.15](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.8.14...automedia-v1.8.15) (2026-10-19)


### Bug Fixes

* **core:** declare SHA1 slug digest as non-security in project.py ([#234](https://github.com/1StepMore/AutoMedia/issues/234)) ([c85f689](https://github.com/1StepMore/AutoMedia/commit/c85f689a1255c5b83d16ff253f6148c157c5c461))
* **gates:** 给 writer prompt 补上品牌名指令，与 G3 brand_name_present 配对 ([#236](https://github.com/1StepMore/AutoMedia/issues/236)) ([#238](https://github.com/1StepMore/AutoMedia/issues/238)) ([4851660](https://github.com/1StepMore/AutoMedia/commit/48516603677479e097d4570a2bc51e2f058b9c12))

## [1.8.14](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.8.13...automedia-v1.8.14) (2026-10-18)


### Bug Fixes

* 中文 topic 生成 slug 不再硬失败 ([#228](https://github.com/1StepMore/AutoMedia/issues/228)) + doctor 的 chrome 检查与真实渲染路径同源 ([#227](https://github.com/1StepMore/AutoMedia/issues/227)) ([#229](https://github.com/1StepMore/AutoMedia/issues/229)) ([2649484](https://github.com/1StepMore/AutoMedia/commit/2649484fd4c64cf1df6c9821cb53eaaed015686f))


### Documentation

* 对齐漂移计数与门描述（2026-10-18 漂移审计） ([#231](https://github.com/1StepMore/AutoMedia/issues/231)) ([2cfd451](https://github.com/1StepMore/AutoMedia/commit/2cfd4517e1711ba156f3dbd649c469b1a24c5b93))

## [1.8.13](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.8.12...automedia-v1.8.13) (2026-10-17)


### Bug Fixes

* **llm:** 结构化输出加字段级容错 + 一次二次修复 ([#221](https://github.com/1StepMore/AutoMedia/issues/221)) ([#222](https://github.com/1StepMore/AutoMedia/issues/222)) ([c256aed](https://github.com/1StepMore/AutoMedia/commit/c256aed5607aaac44d5569faf8624b33af64b93a))

## [1.8.12](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.8.11...automedia-v1.8.12) (2026-10-17)


### Bug Fixes

* **gates:** G0 无出处数字先重写一次，仍失败才拦停 + 生成侧限制仅用来源数字（[#219](https://github.com/1StepMore/AutoMedia/issues/219)） ([#224](https://github.com/1StepMore/AutoMedia/issues/224)) ([d4c2a99](https://github.com/1StepMore/AutoMedia/commit/d4c2a9913f6016a4bd3b57aca80385c6d6de9919))

## [1.8.11](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.8.10...automedia-v1.8.11) (2026-10-17)


### Bug Fixes

* **core:** .env 惰性加载，import 期不再污染 os.environ（[#207](https://github.com/1StepMore/AutoMedia/issues/207)） ([#218](https://github.com/1StepMore/AutoMedia/issues/218)) ([19dd582](https://github.com/1StepMore/AutoMedia/commit/19dd5824a5f30a2a16bebdb24a272e2d60037c57))
* **manifests:** 模型配置写入安全：空值拒写、时间戳备份、真实用户目录守卫（[#208](https://github.com/1StepMore/AutoMedia/issues/208)） ([#215](https://github.com/1StepMore/AutoMedia/issues/215)) ([55751e0](https://github.com/1StepMore/AutoMedia/commit/55751e08fee4cf43fa3ea339014c34357b8ca0c9))


### Dependencies

* **deps:** bump mcp from 1.28.1 to 1.30.0 ([#217](https://github.com/1StepMore/AutoMedia/issues/217)) ([22648ea](https://github.com/1StepMore/AutoMedia/commit/22648ea6e5d543cb22f906bfefa478062f34caae))

## [1.8.10](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.8.9...automedia-v1.8.10) (2026-10-15)


### Bug Fixes

* **gates:** G3 品牌身份改为「首段出现一次」判据 + 未声明时 skip（[#202](https://github.com/1StepMore/AutoMedia/issues/202)） ([#211](https://github.com/1StepMore/AutoMedia/issues/211)) ([22957ae](https://github.com/1StepMore/AutoMedia/commit/22957ae6a1555043fced68dddc35c72f356969a7))

## [1.8.9](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.8.8...automedia-v1.8.9) (2026-10-15)


### Bug Fixes

* **llm:** 兜底档空值不再覆盖主配置，并让 doctor 逐档试构造（[#206](https://github.com/1StepMore/AutoMedia/issues/206)） ([#209](https://github.com/1StepMore/AutoMedia/issues/209)) ([158a8c0](https://github.com/1StepMore/AutoMedia/commit/158a8c0a3db7362fa735f5611e56585dbc86d525))


### Dependencies

* **deps:** bump bridgecrewio/checkov-action ([#201](https://github.com/1StepMore/AutoMedia/issues/201)) ([f845e5f](https://github.com/1StepMore/AutoMedia/commit/f845e5f7db9f272d4d28ce64f08a9b5393886d2d))


### Documentation

* **nightly:** 收敛为单一权威文档，删除 docs/NIGHTLY.md 镜像（[#199](https://github.com/1StepMore/AutoMedia/issues/199)） ([#210](https://github.com/1StepMore/AutoMedia/issues/210)) ([969940f](https://github.com/1StepMore/AutoMedia/commit/969940fe74e9910a18919fcb0f1a5983fefd570d))
* 入库 docs/NIGHTLY.md（不眠计划冻结区镜像）+ 忽略渲染副本 ([#203](https://github.com/1StepMore/AutoMedia/issues/203)) ([d179702](https://github.com/1StepMore/AutoMedia/commit/d179702ebc0fdfa4827c750650854cbbd0f1e006))

## [1.8.8](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.8.7...automedia-v1.8.8) (2026-10-06)


### Dependencies

* **deps:** bump multidict from 6.7.1 to 6.9.1 ([#189](https://github.com/1StepMore/AutoMedia/issues/189)) ([fc62f89](https://github.com/1StepMore/AutoMedia/commit/fc62f89d07fc885a6eed31287a93c5f95b66726d))

## [1.8.7](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.8.6...automedia-v1.8.7) (2026-10-05)


### Bug Fixes

* **deps:** correct the openai extra bound rationale in pyproject.toml ([#177](https://github.com/1StepMore/AutoMedia/issues/177)) ([fe56e70](https://github.com/1StepMore/AutoMedia/commit/fe56e706cc1801169d20ca9143eccbda76d78c6f))

## [1.8.6](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.8.5...automedia-v1.8.6) (2026-10-05)


### Dependencies

* **deps:** bump soupsieve from 2.8.4 to 2.9 ([#176](https://github.com/1StepMore/AutoMedia/issues/176)) ([42b24ff](https://github.com/1StepMore/AutoMedia/commit/42b24ffcac2f715b1596e464e25b19935a4b1a8d))

## [1.8.5](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.8.4...automedia-v1.8.5) (2026-10-05)


### Bug Fixes

* **config:** stop the stale pipeline.image.comfyui block masking engines ([#164](https://github.com/1StepMore/AutoMedia/issues/164)) ([#165](https://github.com/1StepMore/AutoMedia/issues/165)) ([2ba0254](https://github.com/1StepMore/AutoMedia/commit/2ba02549e2bfa038bb09c10a122e035cc43bb709))
* **mcp:** make the os.replace retry deadline-bounded, not a fixed attempt count ([#179](https://github.com/1StepMore/AutoMedia/issues/179)) ([acabf86](https://github.com/1StepMore/AutoMedia/commit/acabf862a2b4a4f701b2be269e0f3e5a0abbdb3b))
* **mcp:** stop losing active_pipelines entries to a writer race ([#173](https://github.com/1StepMore/AutoMedia/issues/173)) ([6c48355](https://github.com/1StepMore/AutoMedia/commit/6c483555e965f76878203467c10394bd4dc544d4))


### Dependencies

* **deps:** bump bridgecrewio/checkov-action ([#171](https://github.com/1StepMore/AutoMedia/issues/171)) ([3539112](https://github.com/1StepMore/AutoMedia/commit/353911263a92226f8e72326edaca12f6ccd4b5cc))
* **deps:** bump litellm from 1.91.1 to 1.91.5 ([#170](https://github.com/1StepMore/AutoMedia/issues/170)) ([0f0057d](https://github.com/1StepMore/AutoMedia/commit/0f0057d9b2b973065ae0fb745fefa53ffb1b3f46))
* **deps:** bump pyjwt from 2.13.0 to 2.15.0 ([#167](https://github.com/1StepMore/AutoMedia/issues/167)) ([b906dea](https://github.com/1StepMore/AutoMedia/commit/b906dea934388f4fca37c0f962e4e11a8222f1eb))
* **deps:** bump urllib3 from 2.7.0 to 2.8.0 ([#169](https://github.com/1StepMore/AutoMedia/issues/169)) ([18d17e6](https://github.com/1StepMore/AutoMedia/commit/18d17e698411f43039276b2f1fc4815d743a8992))
* **deps:** bump virtualenv from 21.6.0 to 21.7.13 ([#168](https://github.com/1StepMore/AutoMedia/issues/168)) ([81d119d](https://github.com/1StepMore/AutoMedia/commit/81d119d7eef54e5b0b872d0ce96a590b18fe5d23))

## [1.8.4](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.8.3...automedia-v1.8.4) (2026-10-04)


### Bug Fixes

* **engines:** comfyui 出图改走原生分辨率 + ESRGAN 放大（修图文轨崩坏与超时） ([#161](https://github.com/1StepMore/AutoMedia/issues/161)) ([dcc145a](https://github.com/1StepMore/AutoMedia/commit/dcc145abf823b744a32b9cb0a225558b60c5eef6))
* **engines:** hyperframes 引擎按真实 CLI 接口调用（位置参数 + cli_path/npx 解析） ([#162](https://github.com/1StepMore/AutoMedia/issues/162)) ([#163](https://github.com/1StepMore/AutoMedia/issues/163)) ([8c433ad](https://github.com/1StepMore/AutoMedia/commit/8c433ad0b53e41a042025a59d301aa0cdfb2e163))
* **g3:** drop the industry wordlist that gated brand identity ([5e82e59](https://github.com/1StepMore/AutoMedia/commit/5e82e5942963d1a307d14d61c289b70b527929f2))

## [1.8.3](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.8.2...automedia-v1.8.3) (2026-10-02)


### Bug Fixes

* **cw:** 品牌语气/身份注入改用 schema 字段名 + CTA 口径对齐 ([#149](https://github.com/1StepMore/AutoMedia/issues/149)) ([a0cbd15](https://github.com/1StepMore/AutoMedia/commit/a0cbd1565f2a8c2bbb69dff313c893a73d5c93c4))
* **g3:** 品牌身份判定改用档案声明值，未声明时回退默认短语 ([#146](https://github.com/1StepMore/AutoMedia/issues/146)) ([8caae26](https://github.com/1StepMore/AutoMedia/commit/8caae26545f7aa593f3800dae53ccfd15f65a5d3))
* **pipeline:** downgrade an auto run that owes a video but produced none ([e536ffa](https://github.com/1StepMore/AutoMedia/commit/e536ffa98341eac0fb4a513237884fd0bcf70fd6))


### Documentation

* **issues:** let the bug template name any lock, not only a scenario ([952dc54](https://github.com/1StepMore/AutoMedia/commit/952dc54de69002d8c1a58a0e2edbbfdabc264082))

## [1.8.2](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.8.1...automedia-v1.8.2) (2026-10-01)


### Documentation

* **scenarios:** record the repo-infra exemption from the regression flywheel ([9050510](https://github.com/1StepMore/AutoMedia/commit/905051098d9ada1c98161543067945646f6f8e00))

## [1.8.1](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.8.0...automedia-v1.8.1) (2026-10-01)


### Bug Fixes

* **ci:** stop the publish workflow racing itself on every release ([#114](https://github.com/1StepMore/AutoMedia/issues/114)) ([b04f58f](https://github.com/1StepMore/AutoMedia/commit/b04f58f0be430d0d6f559ca039ea6711fd06bb3a))
* **release:** parse changelog-sections as the array release-please requires ([#118](https://github.com/1StepMore/AutoMedia/issues/118)) ([28b6f1e](https://github.com/1StepMore/AutoMedia/commit/28b6f1e0c0e04f426449b4031399f81e0310367e)), closes [#117](https://github.com/1StepMore/AutoMedia/issues/117)
* **release:** stop internal-only commits forcing public PyPI releases ([#116](https://github.com/1StepMore/AutoMedia/issues/116)) ([2d0d5f4](https://github.com/1StepMore/AutoMedia/commit/2d0d5f4890dbf86a14a87c0d29ea85ea97e34456))


### Documentation

* **skills:** document the maintainer-only skill exception ([#128](https://github.com/1StepMore/AutoMedia/issues/128)) ([64b66f7](https://github.com/1StepMore/AutoMedia/commit/64b66f7f7fb8cafa1c5591902f53c1a7ffae6b3f))
* **skills:** keep local-only maintainer skills out of the repo ([#127](https://github.com/1StepMore/AutoMedia/issues/127)) ([f03802b](https://github.com/1StepMore/AutoMedia/commit/f03802b5036ef4282279b18056165e7ae8d3fd25))

## [1.8.0](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.7.1...automedia-v1.8.0) (2026-09-28)


### Features

* **hitl:** return awaiting_review and exit 3 instead of blocking off-TTY ([#108](https://github.com/1StepMore/AutoMedia/issues/108)) ([#111](https://github.com/1StepMore/AutoMedia/issues/111)) ([8b8c8ec](https://github.com/1StepMore/AutoMedia/commit/8b8c8ecb9094b4b516869ce1ab60bf05c5fbeabb))


### Bug Fixes

* **changelog:** drop the hand-written [1.8.0] section before release ([#113](https://github.com/1StepMore/AutoMedia/issues/113)) ([895f5af](https://github.com/1StepMore/AutoMedia/commit/895f5af5399520d338a90e943dabb754dd12acb7))


### Documentation

* **changelog:** normalize release sections to canonical links and drop merge duplicates ([#109](https://github.com/1StepMore/AutoMedia/issues/109)) ([a295cf6](https://github.com/1StepMore/AutoMedia/commit/a295cf645865082570bce9df92e841b823e0aec0))

## [1.7.1](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.7.0...automedia-v1.7.1) (2026-09-27)


### Bug Fixes

* **cli:** judge doctor fallback completeness the way the runtime resolves keys ([#101](https://github.com/1StepMore/AutoMedia/issues/101)) ([fa26731](https://github.com/1StepMore/AutoMedia/commit/fa26731c33e2004ac8eeda396ef443bf7976e863))
* **hitl:** make an H0 review pause resolvable, bounded, and fail-closed ([#105](https://github.com/1StepMore/AutoMedia/issues/105)) ([7dae1a4](https://github.com/1StepMore/AutoMedia/commit/7dae1a448aeaa5d194868cb1f79ea30e01187567))
* **scenarios:** skip H0 review in the 9 journey runs and correct the H0 docstring ([#100](https://github.com/1StepMore/AutoMedia/issues/100)) ([30c3da0](https://github.com/1StepMore/AutoMedia/commit/30c3da09a6ad1a7830cec2a20f602262eb08f082))
* **validation:** correct phantom gate declarations and teach the audit reachability ([#99](https://github.com/1StepMore/AutoMedia/issues/99)) ([e60f53f](https://github.com/1StepMore/AutoMedia/commit/e60f53f7ef7e342c4bd6aceec112836e93df413f))

## [1.7.0](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.6.0...automedia-v1.7.0) (2026-09-21)


### Features

* **audit:** append-only review-decision audit log at user level ([0180995](https://github.com/1StepMore/AutoMedia/commit/0180995605ecec0b32089afd4d6de8115ddc1967))
* **brand:** feed cta_principles to the content-writer gate ([11b8c54](https://github.com/1StepMore/AutoMedia/commit/11b8c54ca8b77596e7e7ce01bcccbd034032ccd9))
* **brand:** let add_brand set gate-consumed fields ([52eaea7](https://github.com/1StepMore/AutoMedia/commit/52eaea7e81c616ecde1ff1fbd8ea7d523701ddf9))
* **ci:** validation CI wiring (affected-area mapper + runner + workflows) ([02c6333](https://github.com/1StepMore/AutoMedia/commit/02c6333ff6b31d4de6cc30f72007382ae2ab997a))
* **cli+mcp:** add pipeline state view (CLI table + get_pipeline_state tool) ([b308083](https://github.com/1StepMore/AutoMedia/commit/b308083bdb6e5ac45f9df99d64fff730bfeaacc0))
* **cli:** add --skip-review for unattended runs ([71631f0](https://github.com/1StepMore/AutoMedia/commit/71631f0d0a62029a1f1cbf38926d9125d4187b44))
* **cli:** add automedia pipeline export-dag (Markdown + DOT, per-mode + per-run) ([eb50d8e](https://github.com/1StepMore/AutoMedia/commit/eb50d8e7a82fdcffec3001669c6dfa0d96127f11))
* **cli:** add real/stub/json filters to adapter list for platform audit ([4065f8c](https://github.com/1StepMore/AutoMedia/commit/4065f8c54ed53c9f9ee1f9296c46b65bfdd2dc42))
* **cli:** doctor reports advisory LLM configuration warnings ([#83](https://github.com/1StepMore/AutoMedia/issues/83)) ([33a80b2](https://github.com/1StepMore/AutoMedia/commit/33a80b2fb63ec9a012a3b7af0140731011c03d70))
* **config:** validate merged config shape/type before returning ([5802b5f](https://github.com/1StepMore/AutoMedia/commit/5802b5f42b3bfbd3a9de71c2e526aae207a5483c))
* **detectors:** ai-taste detector framework + G1 humanize-verify loop ([#62](https://github.com/1StepMore/AutoMedia/issues/62)) ([ba89e22](https://github.com/1StepMore/AutoMedia/commit/ba89e22b776be1bdf112c4470b951f9bd1c296aa))
* **detectors:** env-gated external detector adapter ([54b21fb](https://github.com/1StepMore/AutoMedia/commit/54b21fbf4c244435bda66ff26cc82cd46a9213f8))
* **detectors:** pluggable AI-taste detector framework (base+registry) ([5a9c85e](https://github.com/1StepMore/AutoMedia/commit/5a9c85e2576f01dce6c5572062aecab754f3a93b))
* **docs:** wire link/identifier/marker checks into doc gate; add generated doc inventory (doc-hardening-pass2 step 3+4) ([f0223f4](https://github.com/1StepMore/AutoMedia/commit/f0223f48c40c306e5ce425d1c1dc7f8500234b9b))
* **features:** add declarative FEATURE_TIERS and check_tier marker ([30ab64b](https://github.com/1StepMore/AutoMedia/commit/30ab64b9296bf4143989b95826c6242ed1673130))
* **features:** filter gates by tier at composition, no-op by default ([6dfc110](https://github.com/1StepMore/AutoMedia/commit/6dfc110ba82723cebafd26e8574d8d252d883cc3))
* **gates:** Chinese AI-taste detection (G1) + bidirectional fact-check (G0) ([#73](https://github.com/1StepMore/AutoMedia/issues/73)) ([4f5b219](https://github.com/1StepMore/AutoMedia/commit/4f5b21955ae2258ec6efbedc10f17fc9e82f759e))
* **gates:** G1 humanize-verify loop with detector_score (off by default) ([#62](https://github.com/1StepMore/AutoMedia/issues/62)) ([5c258e5](https://github.com/1StepMore/AutoMedia/commit/5c258e56460f06d4a363b7d6d05eeb41774f51e7))
* **lifecycle:** gate distribution on L3 ([615cced](https://github.com/1StepMore/AutoMedia/commit/615cced93809595fd7eb4b8bbd9a3d6e9a29967d))
* **lifecycle:** gate the archive entry points on L2 ([f4ff3e9](https://github.com/1StepMore/AutoMedia/commit/f4ff3e95a081a5e83e18acaba27b1a54826b7264))
* **lifecycle:** produce publish_log and gate publishing on L1 ([0eaf429](https://github.com/1StepMore/AutoMedia/commit/0eaf4297715369c2767301c20ff31e00122749ea))
* **llm:** add merge-preserving save_model_config writer ([#83](https://github.com/1StepMore/AutoMedia/issues/83)) ([239ccce](https://github.com/1StepMore/AutoMedia/commit/239cccea81fabc0cab8affa9c11183267b1ca1a2))
* **llm:** provider fallback chain for llm_complete family ([#71](https://github.com/1StepMore/AutoMedia/issues/71)) ([f048814](https://github.com/1StepMore/AutoMedia/commit/f0488144d5972541d29a352e11c375898a13a54b))
* **mcp:** add authenticated HTTP transport and a working allowlist override ([33d1d03](https://github.com/1StepMore/AutoMedia/commit/33d1d031f29d18d6d8e5c5c1db3e44ca96d2c898))
* **mcp:** add get_gate_report tool reading 05_review/gate-report ([c22462d](https://github.com/1StepMore/AutoMedia/commit/c22462de53ecc9d6eedc22029aa6892ff8e4effa))
* **mcp:** add review_decision on the live H0 path and make reject halt the pipeline ([0be8f87](https://github.com/1StepMore/AutoMedia/commit/0be8f87d01b463804835959af2362aeac36f5d26))
* **mcp:** persist topic pool by default ([aecfef4](https://github.com/1StepMore/AutoMedia/commit/aecfef4ec26ad4e628c259ebec1898f1137c6932))
* **pipeline:** produce the video track before the V gates and report skipped honestly ([380d2fd](https://github.com/1StepMore/AutoMedia/commit/380d2fd8ee2e066f46ee6ddd3b64cb7df106db23))
* **pipelines:** add canonical gate DAG with topo-order + downstream helpers (additive, zero behavior delta) ([9691823](https://github.com/1StepMore/AutoMedia/commit/9691823ef6ba6e2a7507ac1ca695ae202f4b35a6))
* **pipelines:** add gate-report writer rendering existing per-gate data ([ff86726](https://github.com/1StepMore/AutoMedia/commit/ff86726ffd8db0f4284aa2d0fa4d92f5b47901db))
* **pipelines:** aggregate per-gate pipeline state from history + md5 (read-only) ([11c7348](https://github.com/1StepMore/AutoMedia/commit/11c7348bcf7bba952dec2e23c09480a019e252a4))
* **pipelines:** auto-generate gate-report at end of every production run ([ece59fe](https://github.com/1StepMore/AutoMedia/commit/ece59fea37fbc2c5a8f856db41d8893796ae7372))
* **pipelines:** opt-in auto-resume from last passed gate (CLI/MCP/SDK) ([f354ee2](https://github.com/1StepMore/AutoMedia/commit/f354ee2e21d6d114a59e0db8b504aaac90f1a8a9))
* **pipelines:** persist per-gate before/after diff records under .automedia/gate_diffs ([a377daf](https://github.com/1StepMore/AutoMedia/commit/a377daf3ba4b56099510a400bb6a341da5b6cfef))
* **pipelines:** report downstream-affected gates on failure (new PipelineResult field) ([fe67768](https://github.com/1StepMore/AutoMedia/commit/fe6776840450f8d5ae6815c996c0a2b244412fc1))
* **report:** add remediation column to gate-report ([7ae61b9](https://github.com/1StepMore/AutoMedia/commit/7ae61b93f4307c52b7b2c7be362676e48a44eb61))
* **report:** self-contained HTML gate report ([16c149b](https://github.com/1StepMore/AutoMedia/commit/16c149b863384973c7e338b6434faa9fdbd0d1b0))
* **scenarios:** distribution D-gates journey proving D1-D7 ([#78](https://github.com/1StepMore/AutoMedia/issues/78)) ([6f70d83](https://github.com/1StepMore/AutoMedia/commit/6f70d83f40bd85dfe6dbbc1541b63774b50af165))
* **scenarios:** mode journeys proving all 9 pipeline modes ([#78](https://github.com/1StepMore/AutoMedia/issues/78)) ([22fed99](https://github.com/1StepMore/AutoMedia/commit/22fed99b83e083bccb752a80c6e9eb235829cb49))
* **scenarios:** validation scenario library (91 scenarios + standards handbook + baseline) ([fe1be17](https://github.com/1StepMore/AutoMedia/commit/fe1be17d8980dcf170521d831a5fad9420942e82))
* **scripts:** one-command AutoMedia MCP setup for agent clients ([eab6dfe](https://github.com/1StepMore/AutoMedia/commit/eab6dfecf026594f383f08188357e95a75da1fd5))
* **topics:** persist research_topics into the pool ([e0b8224](https://github.com/1StepMore/AutoMedia/commit/e0b82249e099474ff5840ae5b0534433af47e5a5))
* **trace:** stamp the in-flight correlation id onto MCP tool responses ([b1c48a0](https://github.com/1StepMore/AutoMedia/commit/b1c48a0ebd4f4fdbca2f303ca8bd821b5d666daf)), closes [#13](https://github.com/1StepMore/AutoMedia/issues/13)
* **validate:** automedia validate CLI + 4 MCP validation tools + report/diff/signoff/regression ([a7c9609](https://github.com/1StepMore/AutoMedia/commit/a7c96094c9e37a1a380e590ff428b60b2e94d6c1))
* **validation:** agent-tester validation engine (schema/loader/standards/adapters/expects/env-gate/engine/persist) ([a28ccbe](https://github.com/1StepMore/AutoMedia/commit/a28ccbe514e725a1f74f51903ba69608a638c8f0))
* **validation:** AutoInfo-style artifact-assertion matrix for validate matrix ([#86](https://github.com/1StepMore/AutoMedia/issues/86)) ([ae1c138](https://github.com/1StepMore/AutoMedia/commit/ae1c138e20ec1f68573e2ceb55d7adca4e7c8ad6))
* **validation:** AutoInfo-style matrix + hard safety + diff upgrade ([#86](https://github.com/1StepMore/AutoMedia/issues/86)) ([f09f927](https://github.com/1StepMore/AutoMedia/commit/f09f9271655cd450a3b105e125f30d3a3f595c52))
* **validation:** deterministic fake-LLM path ([893b8de](https://github.com/1StepMore/AutoMedia/commit/893b8de99dfed1740c45d4878d4ade0f5d6a0c1a))
* **validation:** director sign-off surface ([a28b73c](https://github.com/1StepMore/AutoMedia/commit/a28b73caf804346fd2807b99b86bb71315442f0e))
* **validation:** emit AX metrics ([ea776d7](https://github.com/1StepMore/AutoMedia/commit/ea776d7bdb155673af4ef62cb23846a2a1c4c058))
* **validation:** enforce standard check-types and non-empty expects ([afb13df](https://github.com/1StepMore/AutoMedia/commit/afb13df173e00b338489122d9f2dae12e58ca5c9))
* **validation:** error envelopes fail steps unless opted out ([ce6544b](https://github.com/1StepMore/AutoMedia/commit/ce6544b072f8fdbfde2b7feacae0fadb503fd97f))
* **validation:** error-quality assertions ([28c6fcb](https://github.com/1StepMore/AutoMedia/commit/28c6fcb3250b29ebe13ac58c930997bdd75eb63b))
* **validation:** evidence-backed coverage ([2ad0b93](https://github.com/1StepMore/AutoMedia/commit/2ad0b931e98023cc253b2b76b8f65e2f87873f74))
* **validation:** gate and mode coverage audit surfaces ([#78](https://github.com/1StepMore/AutoMedia/issues/78)) ([ad66950](https://github.com/1StepMore/AutoMedia/commit/ad6695033a8c77542ce1d51ae1920bc4d7e3c3cb))
* **validation:** gate/mode coverage audit + scenarios proving all 9 modes and D-gates ([#78](https://github.com/1StepMore/AutoMedia/issues/78)) ([168f47f](https://github.com/1StepMore/AutoMedia/commit/168f47fc5bb9ac9851bd327c3574e8b45bdd3ca6))
* **validation:** mark safety-critical scenarios hard and regenerate full-suite baseline ([5c59146](https://github.com/1StepMore/AutoMedia/commit/5c591467f6c5727f39f78ec1b1796af5e527706e))
* **validation:** suite run, persistence, sign-off ([99802b0](https://github.com/1StepMore/AutoMedia/commit/99802b07a6d9a8e90e05cf260ec041ab4720d736))
* **validation:** trace propagation assertion ([60d1f4f](https://github.com/1StepMore/AutoMedia/commit/60d1f4fcb1aed3f545e67e5d8608e5210c12eed0))
* **validation:** track gates and modes proven by scenarios ([#78](https://github.com/1StepMore/AutoMedia/issues/78)) ([5b2089c](https://github.com/1StepMore/AutoMedia/commit/5b2089c3eb7c74c189404b10fa437a16d71d72a9))
* **validation:** user-level dimension ([0f08c94](https://github.com/1StepMore/AutoMedia/commit/0f08c9447ea920d00e550c706dc64a1a3618afaa))


### Bug Fixes

* **accounts:** remove duplicate HealthStatus export (RUF068) ([11ff977](https://github.com/1StepMore/AutoMedia/commit/11ff977f55b6e714dee75944a8e158d4ad0c368d))
* **archive scenario:** expect PROJECT_ID ([174edbf](https://github.com/1StepMore/AutoMedia/commit/174edbf685443c421fb844bffbf00a18d4460aac))
* **archive scenario:** expect project_id (lowercase, matching CLI output) ([d3e39e2](https://github.com/1StepMore/AutoMedia/commit/d3e39e2ed5eae0973bd6b4fb69ffd82285b33ddb))
* **asset-library:** coerce VectorStore.count() result to int for strict mypy ([994ff1c](https://github.com/1StepMore/AutoMedia/commit/994ff1c923211f72fdaf7fa3627f5f46fd350067))
* **brand:** read the correct aliases key ([dfeb8be](https://github.com/1StepMore/AutoMedia/commit/dfeb8becf31bea2978cdc2929ac3e529c85c491b))
* **ci:** pin uv, bound the lock's Python range, and floor anyio ([#94](https://github.com/1StepMore/AutoMedia/issues/94)) ([8d0c2eb](https://github.com/1StepMore/AutoMedia/commit/8d0c2eba978128e07529536d3ba1a60ba995f810))
* **ci:** repair invalid Nightly workflow and clear RUF068 lint failure ([873b55b](https://github.com/1StepMore/AutoMedia/commit/873b55b03546b2f6d36673ec8ae42e12b253cffc))
* **ci:** scope the uv lock to Linux/py3.13 and bump anyio for the nightly ([#91](https://github.com/1StepMore/AutoMedia/issues/91)) ([fbafcc7](https://github.com/1StepMore/AutoMedia/commit/fbafcc7315191ecef1d4bd6a0aa163d7abbc7be4))
* **cli:** init preserves fallback chain + interactive fallback guidance ([#83](https://github.com/1StepMore/AutoMedia/issues/83)) ([95e7080](https://github.com/1StepMore/AutoMedia/commit/95e70806c48f6250ddbbdd1de838e39bbb8d33ff))
* **cli:** non-zero exit on gate failure ([a1e2f67](https://github.com/1StepMore/AutoMedia/commit/a1e2f6763ca8a2411f345b7947b6eb77b4b6275b))
* **cli:** onboard step preserves fallback chain + fallback guidance ([#83](https://github.com/1StepMore/AutoMedia/issues/83)) ([265934d](https://github.com/1StepMore/AutoMedia/commit/265934df5e9b86a165d189d3a597d62163927540))
* **cli:** pin archive project_id metavar for stable --help ([22cfbf5](https://github.com/1StepMore/AutoMedia/commit/22cfbf5c79ddbd7120757223f77b7068c099b40b))
* **cli:** surface project-scan errors instead of reporting not-found ([964ab56](https://github.com/1StepMore/AutoMedia/commit/964ab56aed90c755243679f37eb60540daba8e15))
* **cron:** --due dispatch and fire pool bridge ([8dfe128](https://github.com/1StepMore/AutoMedia/commit/8dfe128da03cf7e2e5003bd57efd5cdb4ea9cd1f))
* **deps:** bump cryptography/Pillow for CVEs and fix Nightly uv extras ([30c0a94](https://github.com/1StepMore/AutoMedia/commit/30c0a94d43b3210c5d4179c8b27e8ca42263b96e))
* **deps:** bump cryptography&gt;=50.0.0 and Pillow&gt;=12.2.0 for CVEs ([337ad48](https://github.com/1StepMore/AutoMedia/commit/337ad4875c903422024998b5901bb3b9b133d807))
* **doctor:** bounded LLM probe; stop the false-positive ([81491aa](https://github.com/1StepMore/AutoMedia/commit/81491aa579c9eab3f3d059a0c102f1813b9bb562))
* **gates:** rewrite removes sentence-initial patterns at every sentence start ([#75](https://github.com/1StepMore/AutoMedia/issues/75)) ([372adc0](https://github.com/1StepMore/AutoMedia/commit/372adc0ecf2606c1b8974219d2f7436e64b7a973))
* **hitl:** make the live-HITL marker per-run so runs cannot read each other's marker ([27a5f64](https://github.com/1StepMore/AutoMedia/commit/27a5f64c63c5f41176be9a7f43bda49d3db5b526)), closes [#17](https://github.com/1StepMore/AutoMedia/issues/17)
* **lifecycle:** real source_lang + advisory L4 in MCP localize ([398daea](https://github.com/1StepMore/AutoMedia/commit/398daeaf41628d6d471b4f6bffe5862e8221c6af))
* **lint:** resolve vulture findings and stale mypy ignores ([#88](https://github.com/1StepMore/AutoMedia/issues/88)) ([86836b1](https://github.com/1StepMore/AutoMedia/commit/86836b1354abf8c0d265fdd8aa95beef8187aaae))
* **lint:** resolve vulture findings via whitelist and drop stale mypy ignores ([#88](https://github.com/1StepMore/AutoMedia/issues/88)) ([0a41523](https://github.com/1StepMore/AutoMedia/commit/0a4152302511dfe5427679e5c28e08f5834641cc))
* **llm:** handle fenced-JSON structured output from schema-ignoring providers ([7c949cb](https://github.com/1StepMore/AutoMedia/commit/7c949cb46ff929e8ab98810ed8a94c5630bea958))
* **lock:** regenerate uv.lock on the default PyPI index ([89b1038](https://github.com/1StepMore/AutoMedia/commit/89b103851363d6da5aea773aac7fe0fea3ef0f54))
* **mcp:** configure_llm/onboard preserve LLM fallback via merge ([#83](https://github.com/1StepMore/AutoMedia/issues/83)) ([202b188](https://github.com/1StepMore/AutoMedia/commit/202b18821e9a7ff1b1ee8d8afc732d79b093062e))
* **mcp:** gate single-platform publish on the requested platform ([#92](https://github.com/1StepMore/AutoMedia/issues/92)) ([58ebd0e](https://github.com/1StepMore/AutoMedia/commit/58ebd0e0364ffcbc2d2337e9a997d735652bf350))
* **mcp:** make the tool layer importable and installable on Windows ([2f764d3](https://github.com/1StepMore/AutoMedia/commit/2f764d350c4d466e6196255eb95f020caaa88ae1))
* **pipelines:** apply gate modified_content before each quality retry ([e897c79](https://github.com/1StepMore/AutoMedia/commit/e897c7984c83d351bf67e5a16f4a359bfd714bf3))
* **pool:** close SQLite connections so Windows teardown stops locking ([07679df](https://github.com/1StepMore/AutoMedia/commit/07679dfb7cd5bcd3c2b77d075f9659afbd02823a))
* **pool:** PoolDB._open creates parent dir (OperationalError) (1StepMore/AutoMedia[#1](https://github.com/1StepMore/AutoMedia/issues/1)) ([3ef3a3b](https://github.com/1StepMore/AutoMedia/commit/3ef3a3b2bf4044e30b4cfa1158ca166635c4fa51))
* **release-please:** bump the package version file on release via extra-files ([f22f351](https://github.com/1StepMore/AutoMedia/commit/f22f351a65397587f5eaa5904de56cafcaaddbb2))
* **report:** keep remediation fields in gate-report ([be8c8c8](https://github.com/1StepMore/AutoMedia/commit/be8c8c819bf363b58822bfa3989043ebaab6dd87))
* **runner:** align production presets with producible inputs ([beb80cc](https://github.com/1StepMore/AutoMedia/commit/beb80cc208f3c2bb3f210edeb1a725ee840b511a))
* **security:** clear Nightly bandit findings and stabilize archive --help ([35e8672](https://github.com/1StepMore/AutoMedia/commit/35e86725416f5b2e490d9ea9405b65441d01182c))
* **security:** mark integrity-only MD5 digests usedforsecurity=False ([1df2561](https://github.com/1StepMore/AutoMedia/commit/1df2561e6ab0cbcd97e4f2e0d416dfafb5babe3b))
* **security:** restrict pipeline urlopen to http(s) schemes ([ebb2bbd](https://github.com/1StepMore/AutoMedia/commit/ebb2bbdc6465beae1b6f160f09da234db047db6d))
* **tests:** rename gate-report probe gate off G62 band (collides with retry_sites) ([72ed1ea](https://github.com/1StepMore/AutoMedia/commit/72ed1ea6517807ddf472d465659d80d4d4c0172d))
* **types:** enforce and satisfy strict typing on hardened modules ([1e5bd2b](https://github.com/1StepMore/AutoMedia/commit/1e5bd2bcdddf3d7bdfdeccd6d9a62474ef60f248))
* **types:** satisfy ruff ANN401 on the FastMCP dispatch wrapper ([1c45033](https://github.com/1StepMore/AutoMedia/commit/1c45033a42ed3b9d1bfc6bd5f1481dbdba22512c))
* **validation:** deterministic fake-LLM draft content for mode journeys ([154c275](https://github.com/1StepMore/AutoMedia/commit/154c275180e00cade537806a4db36b9af8f8d489))
* **validation:** feature-tier scenario asserts pro-gate inclusion ([54d5653](https://github.com/1StepMore/AutoMedia/commit/54d56532f6f967ae5a31d4a90d8db98f85747664))
* **validation:** final-wave review fixes — regression pin for update_engine_config defect + portable interpreter paths ([c5dddee](https://github.com/1StepMore/AutoMedia/commit/c5dddee281919e355b3e9c72640ad5e7294906d3))
* **validation:** gate_records_pass inspects entry status ([735d4cb](https://github.com/1StepMore/AutoMedia/commit/735d4cb9a5bb2a283a90b2933fcbc239443179b6))
* **validation:** immutable baseline regeneration ([170112a](https://github.com/1StepMore/AutoMedia/commit/170112acf460a7a3d672a7f3ebf5c76dfc273b6a))
* **validation:** immutable per-run artifact collection ([3f87adc](https://github.com/1StepMore/AutoMedia/commit/3f87adc423f6c40a47acbbe5d1a88e89a15a244b))
* **validation:** isolate account registry via AUTOMEDIA_CONFIG_DIR (1StepMore/AutoMedia[#1](https://github.com/1StepMore/AutoMedia/issues/1)) ([f32aec7](https://github.com/1StepMore/AutoMedia/commit/f32aec7fef91bfbf11bdf58f296e0db6458f168d))
* **validation:** silence checkov CKV_SECRET_6 false positive on synthetic fixture key ([#70](https://github.com/1StepMore/AutoMedia/issues/70)) ([e3fb971](https://github.com/1StepMore/AutoMedia/commit/e3fb97127a38c55acf3d95715903b2176aa82f6b))
* **validation:** suppress bandit B108 on the live-HITL marker constants ([#24](https://github.com/1StepMore/AutoMedia/issues/24)) ([c33617e](https://github.com/1StepMore/AutoMedia/commit/c33617ee52299aaaf4360c7d896f454454e9a25a))
* **validation:** trust flags, record shape, audit freshness ([5c846b6](https://github.com/1StepMore/AutoMedia/commit/5c846b61927a5385b90c87b7ec27cbac9f6c65d1))


### Documentation

* **acceptance:** first formal acceptance run report for 1.4.0 (84/0/7, real LLM) ([#76](https://github.com/1StepMore/AutoMedia/issues/76)) ([8c7b5ca](https://github.com/1StepMore/AutoMedia/commit/8c7b5caf07891729f07aba5b0233ee6da6c7be18))
* **adapters:** annotate real/notifier/manual-stub status across roadmap + founder expectations ([485b68a](https://github.com/1StepMore/AutoMedia/commit/485b68ab81f21e964cdac77bac605a40f60f110d))
* add ADR README, archived dir, doc-inventory rows to AGENTS.md doc index (doc-hardening-pass2 step 9) ([44f8f47](https://github.com/1StepMore/AutoMedia/commit/44f8f47e400c8007f3dd279ed46ceee407c3f6fb))
* add ADR TEMPLATE.md and README.md index to docs/adr/ ([42c33d1](https://github.com/1StepMore/AutoMedia/commit/42c33d1a5ba688e942758a1badcf79a960c54b7f))
* add graph-engineering rollout to CHANGELOG [Unreleased]; refresh stale surface-count docstrings (64-&gt;65, 90-&gt;105, 18-&gt;19) ([64a594f](https://github.com/1StepMore/AutoMedia/commit/64a594faf92f01dfad59beb4e03411deb72fa506))
* add graph-engineering source docs (research report + implementation plan, corrected versions) ([06301aa](https://github.com/1StepMore/AutoMedia/commit/06301aa183c19b05e2bdb5413f6f6c12aab3d7c5))
* agent documentation stack alignment ([faf1108](https://github.com/1StepMore/AutoMedia/commit/faf1108d683a504befc290e9f434ff26f1e485b8))
* **agents:** expand [mcp] install literal to satisfy red-line enforcement ([312b881](https://github.com/1StepMore/AutoMedia/commit/312b88162828ff9bc718c6695b5f0bea8a547e67))
* align 12 docs with graph-engineering ground truth (65/19 counts, _MODE_MAP compositions, ADR-006 index, --auto-resume/affected_downstream/pipeline state mentions) ([6eeaec2](https://github.com/1StepMore/AutoMedia/commit/6eeaec2e7c902e68881cd19c622e81d80006b203))
* archive one-off validation reports to docs/archived/ with status markers; drop mkdocs nav entry; index pointer ([4e43ea8](https://github.com/1StepMore/AutoMedia/commit/4e43ea897818f026d957157b143d98221713a835))
* **business:** correct verified factual errors vs codebase ([5dbd4f0](https://github.com/1StepMore/AutoMedia/commit/5dbd4f0e685a568d2b1b5536d135e21900aa2d17))
* correct founder-expectations collection claims ([fd9a52f](https://github.com/1StepMore/AutoMedia/commit/fd9a52fd4c5e6a256c48a19e9a831e6d78fcc431))
* correct publish_log path to 06_publish ([b11b132](https://github.com/1StepMore/AutoMedia/commit/b11b1329560b266325248fb4b6a51651bb646404))
* **eval:** add project evaluation pain points 2026-09-06 ([d47043b](https://github.com/1StepMore/AutoMedia/commit/d47043bbe3e629a92b0331980b7d0b053af8eec2))
* **gates:** document G1 verify-loop failure mode, env vars, and changelog ([#62](https://github.com/1StepMore/AutoMedia/issues/62)) ([f81c94a](https://github.com/1StepMore/AutoMedia/commit/f81c94a88b59b39d21cc8e616e0da6add619e9d1))
* **llm:** document fallback preservation + doctor LLM warnings ([#83](https://github.com/1StepMore/AutoMedia/issues/83)) ([4ee93cf](https://github.com/1StepMore/AutoMedia/commit/4ee93cf4c8a47d47c10bd738387dc30c4c4dea3d))
* **loop-log:** add the 2026-09-13 fix-retro block, four pitfalls, and the CI-red event ([723739c](https://github.com/1StepMore/AutoMedia/commit/723739cdc359904b3964b70dadeb19315e6efa0b))
* **readme:** concrete OpenClaw MCP configuration snippet ([522fca3](https://github.com/1StepMore/AutoMedia/commit/522fca3820f011c325ee7145c04724750490a288))
* **readme:** correct adapter real/stub counts and status table ([0613214](https://github.com/1StepMore/AutoMedia/commit/061321479c009eb7baa2b97aa1b6dae05f7c0d9f))
* **readme:** point badges and links at the canonical 1StepMore/AutoMedia repo ([8518790](https://github.com/1StepMore/AutoMedia/commit/85187900fc103ba86d5f16f6e848f41d6fb77db4))
* regenerate doc-inventory after graph-engineering doc updates (file sizes) ([2e45be9](https://github.com/1StepMore/AutoMedia/commit/2e45be9fbf7b6a4be6ca76dc52ab98e950445e1c))
* **repo:** point ownership and publishing docs at canonical 1StepMore/AutoMedia ([b2de3d2](https://github.com/1StepMore/AutoMedia/commit/b2de3d280812559df1255cecda7e3980afcdeee5))
* **repo:** point remaining user-facing links at canonical 1StepMore/AutoMedia ([f20ad96](https://github.com/1StepMore/AutoMedia/commit/f20ad96cc1fa1894ccd15b415bd6f6864cf71238))
* **repo:** re-point badges and URLs to canonical backup repo ([90a9113](https://github.com/1StepMore/AutoMedia/commit/90a9113cd861f40133598c60064bee361d0f8c98))
* **repo:** record canonical repo integration status through eab6dfe ([0adc027](https://github.com/1StepMore/AutoMedia/commit/0adc027710607269ab289932af482021f37fea34))
* **repo:** switch canonical remote to backup repo and document OIDC/Docker ownership ([7dcb1fe](https://github.com/1StepMore/AutoMedia/commit/7dcb1fee62dfb41d6c058d00701f124bb577a4b1))
* **roadmap:** correct verified factual errors vs codebase ([a39f7c0](https://github.com/1StepMore/AutoMedia/commit/a39f7c06991dfd025a098d8a5cc2c1e6ceb42234))
* **skills:** add validation-runner + deep-modules skills, extend doc-sync with ADR gate ([87cf369](https://github.com/1StepMore/AutoMedia/commit/87cf36950d8f243b45430d16282bb17ad874e727))
* **skills:** version all skills, sync issue-triage/pr-review-merge into claude+codex, extend doc-sync with inventory check (doc-hardening-pass2 step 8) ([09c146e](https://github.com/1StepMore/AutoMedia/commit/09c146eef3104a45594f7f57eccdbbb55dc7f53a))
* slim AGENTS.md 651 to 320 lines — index + progressive disclosure, keep red lines and tool tables (doc-hardening-pass2 step 5) ([1e2d8fe](https://github.com/1StepMore/AutoMedia/commit/1e2d8fe91799808c79b0721d491eb7ca4204c1b6))
* source-generated counts and inventory gate ([4f88384](https://github.com/1StepMore/AutoMedia/commit/4f88384a53f55f2868da68b6e3aebd1d592b7a3b))
* sync env/config/CLI/glossary/CHANGELOG docs with productization features ([4012b73](https://github.com/1StepMore/AutoMedia/commit/4012b737cea5daa6862e33f53655c5e2bde63fd4))
* **validation:** add loop governance section (contract, failure triage, archive map) ([#68](https://github.com/1StepMore/AutoMedia/issues/68)) ([fe3e50a](https://github.com/1StepMore/AutoMedia/commit/fe3e50ae12c2d76c7d870fb3e7d6b4115d3a4849))
* **validation:** AGENTS.md Validation Layer + doc drift fixes + guide + changelog ([b1c57c9](https://github.com/1StepMore/AutoMedia/commit/b1c57c9a83b75933a42159e85c7348b48bea3a61))
* **validation:** correct the stale expected-RED claims on the trace-propagation scenario ([#25](https://github.com/1StepMore/AutoMedia/issues/25)) ([f93c339](https://github.com/1StepMore/AutoMedia/commit/f93c3391355c2bde5a7a3c67e8353615aea0c2c7))
* **validation:** dedupe 2026-08-16 pit list — keep only new pit [#8](https://github.com/1StepMore/AutoMedia/issues/8) ([7c73ba9](https://github.com/1StepMore/AutoMedia/commit/7c73ba9534d2a9af103e1801ae3fb262c8cd7bef))
* **validation:** document proves_gates/proves_modes and gate/mode coverage audit ([#78](https://github.com/1StepMore/AutoMedia/issues/78)) ([f5e7f20](https://github.com/1StepMore/AutoMedia/commit/f5e7f2087e672f80dddabbb91322726c5049df65))
* **validation:** first-run loop log — env pitfalls (PATH, dir deps, fake-LLM limits) ([#69](https://github.com/1StepMore/AutoMedia/issues/69)) ([0a1722c](https://github.com/1StepMore/AutoMedia/commit/0a1722c09005e1621099c36af28838ae33fcd347))
* **validation:** loop-log 2026-08-16 — 100 场景第二轮 + DeepSeek 间歇截断坑 ([76b2d1b](https://github.com/1StepMore/AutoMedia/commit/76b2d1b2e5d87dd77ff21d03ae81b950679f78fb))
* **validation:** LOOP-LOG 2026-08-16 — 100 场景第二轮 + DeepSeek 间歇截断坑 ([07b5cff](https://github.com/1StepMore/AutoMedia/commit/07b5cffad2301fe70e3d82e97da29415bf7357a9))
* **validation:** mock-aware evidence semantics ([c7cc6b0](https://github.com/1StepMore/AutoMedia/commit/c7cc6b066f026d4f9f5a3705f00cdd26a39b8edb))
* **validation:** revive LOOP-LOG with fix-retro 复盘记录 section ([e9c291b](https://github.com/1StepMore/AutoMedia/commit/e9c291bd81feb963523421f900cb95922c68ef4a))
* **validation:** SDK scope and meta tagging ([ec6208e](https://github.com/1StepMore/AutoMedia/commit/ec6208eb26f3b3455d2d03fbb9002ce700e94f99))

## [1.6.0](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.5.0...automedia-v1.6.0) (2026-09-14)


### Features

* **audit:** append-only review-decision audit log at user level ([0180995](https://github.com/1StepMore/AutoMedia/commit/0180995605ecec0b32089afd4d6de8115ddc1967))
* **ci:** validation CI wiring (affected-area mapper + runner + workflows) ([02c6333](https://github.com/1StepMore/AutoMedia/commit/02c6333ff6b31d4de6cc30f72007382ae2ab997a))
* **cli+mcp:** add pipeline state view (CLI table + get_pipeline_state tool) ([b308083](https://github.com/1StepMore/AutoMedia/commit/b308083bdb6e5ac45f9df99d64fff730bfeaacc0))
* **cli:** add automedia pipeline export-dag (Markdown + DOT, per-mode + per-run) ([eb50d8e](https://github.com/1StepMore/AutoMedia/commit/eb50d8e7a82fdcffec3001669c6dfa0d96127f11))
* **cli:** add real/stub/json filters to adapter list for platform audit ([4065f8c](https://github.com/1StepMore/AutoMedia/commit/4065f8c54ed53c9f9ee1f9296c46b65bfdd2dc42))
* **cli:** doctor reports advisory LLM configuration warnings ([#83](https://github.com/1StepMore/AutoMedia/issues/83)) ([33a80b2](https://github.com/1StepMore/AutoMedia/commit/33a80b2fb63ec9a012a3b7af0140731011c03d70))
* **config:** validate merged config shape/type before returning ([5802b5f](https://github.com/1StepMore/AutoMedia/commit/5802b5f42b3bfbd3a9de71c2e526aae207a5483c))
* **detectors:** ai-taste detector framework + G1 humanize-verify loop ([#62](https://github.com/1StepMore/AutoMedia/issues/62)) ([ba89e22](https://github.com/1StepMore/AutoMedia/commit/ba89e22b776be1bdf112c4470b951f9bd1c296aa))
* **detectors:** env-gated external detector adapter ([54b21fb](https://github.com/1StepMore/AutoMedia/commit/54b21fbf4c244435bda66ff26cc82cd46a9213f8))
* **detectors:** pluggable AI-taste detector framework (base+registry) ([5a9c85e](https://github.com/1StepMore/AutoMedia/commit/5a9c85e2576f01dce6c5572062aecab754f3a93b))
* **docs:** wire link/identifier/marker checks into doc gate; add generated doc inventory (doc-hardening-pass2 step 3+4) ([f0223f4](https://github.com/1StepMore/AutoMedia/commit/f0223f48c40c306e5ce425d1c1dc7f8500234b9b))
* **features:** add declarative FEATURE_TIERS and check_tier marker ([30ab64b](https://github.com/1StepMore/AutoMedia/commit/30ab64b9296bf4143989b95826c6242ed1673130))
* **features:** filter gates by tier at composition, no-op by default ([6dfc110](https://github.com/1StepMore/AutoMedia/commit/6dfc110ba82723cebafd26e8574d8d252d883cc3))
* **gates:** Chinese AI-taste detection (G1) + bidirectional fact-check (G0) ([#73](https://github.com/1StepMore/AutoMedia/issues/73)) ([4f5b219](https://github.com/1StepMore/AutoMedia/commit/4f5b21955ae2258ec6efbedc10f17fc9e82f759e))
* **gates:** G1 humanize-verify loop with detector_score (off by default) ([#62](https://github.com/1StepMore/AutoMedia/issues/62)) ([5c258e5](https://github.com/1StepMore/AutoMedia/commit/5c258e56460f06d4a363b7d6d05eeb41774f51e7))
* **llm:** add merge-preserving save_model_config writer ([#83](https://github.com/1StepMore/AutoMedia/issues/83)) ([239ccce](https://github.com/1StepMore/AutoMedia/commit/239cccea81fabc0cab8affa9c11183267b1ca1a2))
* **llm:** provider fallback chain for llm_complete family ([#71](https://github.com/1StepMore/AutoMedia/issues/71)) ([f048814](https://github.com/1StepMore/AutoMedia/commit/f0488144d5972541d29a352e11c375898a13a54b))
* **mcp:** add get_gate_report tool reading 05_review/gate-report ([c22462d](https://github.com/1StepMore/AutoMedia/commit/c22462de53ecc9d6eedc22029aa6892ff8e4effa))
* **mcp:** add review_decision on the live H0 path and make reject halt the pipeline ([0be8f87](https://github.com/1StepMore/AutoMedia/commit/0be8f87d01b463804835959af2362aeac36f5d26))
* **pipelines:** add canonical gate DAG with topo-order + downstream helpers (additive, zero behavior delta) ([9691823](https://github.com/1StepMore/AutoMedia/commit/9691823ef6ba6e2a7507ac1ca695ae202f4b35a6))
* **pipelines:** add gate-report writer rendering existing per-gate data ([ff86726](https://github.com/1StepMore/AutoMedia/commit/ff86726ffd8db0f4284aa2d0fa4d92f5b47901db))
* **pipelines:** aggregate per-gate pipeline state from history + md5 (read-only) ([11c7348](https://github.com/1StepMore/AutoMedia/commit/11c7348bcf7bba952dec2e23c09480a019e252a4))
* **pipelines:** auto-generate gate-report at end of every production run ([ece59fe](https://github.com/1StepMore/AutoMedia/commit/ece59fea37fbc2c5a8f856db41d8893796ae7372))
* **pipelines:** opt-in auto-resume from last passed gate (CLI/MCP/SDK) ([f354ee2](https://github.com/1StepMore/AutoMedia/commit/f354ee2e21d6d114a59e0db8b504aaac90f1a8a9))
* **pipelines:** persist per-gate before/after diff records under .automedia/gate_diffs ([a377daf](https://github.com/1StepMore/AutoMedia/commit/a377daf3ba4b56099510a400bb6a341da5b6cfef))
* **pipelines:** report downstream-affected gates on failure (new PipelineResult field) ([fe67768](https://github.com/1StepMore/AutoMedia/commit/fe6776840450f8d5ae6815c996c0a2b244412fc1))
* **scenarios:** distribution D-gates journey proving D1-D7 ([#78](https://github.com/1StepMore/AutoMedia/issues/78)) ([6f70d83](https://github.com/1StepMore/AutoMedia/commit/6f70d83f40bd85dfe6dbbc1541b63774b50af165))
* **scenarios:** mode journeys proving all 9 pipeline modes ([#78](https://github.com/1StepMore/AutoMedia/issues/78)) ([22fed99](https://github.com/1StepMore/AutoMedia/commit/22fed99b83e083bccb752a80c6e9eb235829cb49))
* **scenarios:** validation scenario library (91 scenarios + standards handbook + baseline) ([fe1be17](https://github.com/1StepMore/AutoMedia/commit/fe1be17d8980dcf170521d831a5fad9420942e82))
* **scripts:** one-command AutoMedia MCP setup for agent clients ([eab6dfe](https://github.com/1StepMore/AutoMedia/commit/eab6dfecf026594f383f08188357e95a75da1fd5))
* **trace:** stamp the in-flight correlation id onto MCP tool responses ([b1c48a0](https://github.com/1StepMore/AutoMedia/commit/b1c48a0ebd4f4fdbca2f303ca8bd821b5d666daf)), closes [#13](https://github.com/1StepMore/AutoMedia/issues/13)
* **validate:** automedia validate CLI + 4 MCP validation tools + report/diff/signoff/regression ([a7c9609](https://github.com/1StepMore/AutoMedia/commit/a7c96094c9e37a1a380e590ff428b60b2e94d6c1))
* **validation:** agent-tester validation engine (schema/loader/standards/adapters/expects/env-gate/engine/persist) ([a28ccbe](https://github.com/1StepMore/AutoMedia/commit/a28ccbe514e725a1f74f51903ba69608a638c8f0))
* **validation:** AutoInfo-style artifact-assertion matrix for validate matrix ([#86](https://github.com/1StepMore/AutoMedia/issues/86)) ([ae1c138](https://github.com/1StepMore/AutoMedia/commit/ae1c138e20ec1f68573e2ceb55d7adca4e7c8ad6))
* **validation:** AutoInfo-style matrix + hard safety + diff upgrade ([#86](https://github.com/1StepMore/AutoMedia/issues/86)) ([f09f927](https://github.com/1StepMore/AutoMedia/commit/f09f9271655cd450a3b105e125f30d3a3f595c52))
* **validation:** deterministic fake-LLM path ([893b8de](https://github.com/1StepMore/AutoMedia/commit/893b8de99dfed1740c45d4878d4ade0f5d6a0c1a))
* **validation:** director sign-off surface ([a28b73c](https://github.com/1StepMore/AutoMedia/commit/a28b73caf804346fd2807b99b86bb71315442f0e))
* **validation:** emit AX metrics ([ea776d7](https://github.com/1StepMore/AutoMedia/commit/ea776d7bdb155673af4ef62cb23846a2a1c4c058))
* **validation:** enforce standard check-types and non-empty expects ([afb13df](https://github.com/1StepMore/AutoMedia/commit/afb13df173e00b338489122d9f2dae12e58ca5c9))
* **validation:** error envelopes fail steps unless opted out ([ce6544b](https://github.com/1StepMore/AutoMedia/commit/ce6544b072f8fdbfde2b7feacae0fadb503fd97f))
* **validation:** error-quality assertions ([28c6fcb](https://github.com/1StepMore/AutoMedia/commit/28c6fcb3250b29ebe13ac58c930997bdd75eb63b))
* **validation:** evidence-backed coverage ([2ad0b93](https://github.com/1StepMore/AutoMedia/commit/2ad0b931e98023cc253b2b76b8f65e2f87873f74))
* **validation:** gate and mode coverage audit surfaces ([#78](https://github.com/1StepMore/AutoMedia/issues/78)) ([ad66950](https://github.com/1StepMore/AutoMedia/commit/ad6695033a8c77542ce1d51ae1920bc4d7e3c3cb))
* **validation:** gate/mode coverage audit + scenarios proving all 9 modes and D-gates ([#78](https://github.com/1StepMore/AutoMedia/issues/78)) ([168f47f](https://github.com/1StepMore/AutoMedia/commit/168f47fc5bb9ac9851bd327c3574e8b45bdd3ca6))
* **validation:** mark safety-critical scenarios hard and regenerate full-suite baseline ([5c59146](https://github.com/1StepMore/AutoMedia/commit/5c591467f6c5727f39f78ec1b1796af5e527706e))
* **validation:** suite run, persistence, sign-off ([99802b0](https://github.com/1StepMore/AutoMedia/commit/99802b07a6d9a8e90e05cf260ec041ab4720d736))
* **validation:** trace propagation assertion ([60d1f4f](https://github.com/1StepMore/AutoMedia/commit/60d1f4fcb1aed3f545e67e5d8608e5210c12eed0))
* **validation:** track gates and modes proven by scenarios ([#78](https://github.com/1StepMore/AutoMedia/issues/78)) ([5b2089c](https://github.com/1StepMore/AutoMedia/commit/5b2089c3eb7c74c189404b10fa437a16d71d72a9))
* **validation:** user-level dimension ([0f08c94](https://github.com/1StepMore/AutoMedia/commit/0f08c9447ea920d00e550c706dc64a1a3618afaa))


### Bug Fixes

* **accounts:** remove duplicate HealthStatus export (RUF068) ([11ff977](https://github.com/1StepMore/AutoMedia/commit/11ff977f55b6e714dee75944a8e158d4ad0c368d))
* **archive scenario:** expect PROJECT_ID ([174edbf](https://github.com/1StepMore/AutoMedia/commit/174edbf685443c421fb844bffbf00a18d4460aac))
* **archive scenario:** expect project_id (lowercase, matching CLI output) ([d3e39e2](https://github.com/1StepMore/AutoMedia/commit/d3e39e2ed5eae0973bd6b4fb69ffd82285b33ddb))
* **asset-library:** coerce VectorStore.count() result to int for strict mypy ([994ff1c](https://github.com/1StepMore/AutoMedia/commit/994ff1c923211f72fdaf7fa3627f5f46fd350067))
* **ci:** repair invalid Nightly workflow and clear RUF068 lint failure ([873b55b](https://github.com/1StepMore/AutoMedia/commit/873b55b03546b2f6d36673ec8ae42e12b253cffc))
* **cli:** init preserves fallback chain + interactive fallback guidance ([#83](https://github.com/1StepMore/AutoMedia/issues/83)) ([95e7080](https://github.com/1StepMore/AutoMedia/commit/95e70806c48f6250ddbbdd1de838e39bbb8d33ff))
* **cli:** onboard step preserves fallback chain + fallback guidance ([#83](https://github.com/1StepMore/AutoMedia/issues/83)) ([265934d](https://github.com/1StepMore/AutoMedia/commit/265934df5e9b86a165d189d3a597d62163927540))
* **cli:** pin archive project_id metavar for stable --help ([22cfbf5](https://github.com/1StepMore/AutoMedia/commit/22cfbf5c79ddbd7120757223f77b7068c099b40b))
* **cli:** surface project-scan errors instead of reporting not-found ([964ab56](https://github.com/1StepMore/AutoMedia/commit/964ab56aed90c755243679f37eb60540daba8e15))
* **deps:** bump cryptography/Pillow for CVEs and fix Nightly uv extras ([30c0a94](https://github.com/1StepMore/AutoMedia/commit/30c0a94d43b3210c5d4179c8b27e8ca42263b96e))
* **deps:** bump cryptography&gt;=50.0.0 and Pillow&gt;=12.2.0 for CVEs ([337ad48](https://github.com/1StepMore/AutoMedia/commit/337ad4875c903422024998b5901bb3b9b133d807))
* **gates:** rewrite removes sentence-initial patterns at every sentence start ([#75](https://github.com/1StepMore/AutoMedia/issues/75)) ([372adc0](https://github.com/1StepMore/AutoMedia/commit/372adc0ecf2606c1b8974219d2f7436e64b7a973))
* **hitl:** make the live-HITL marker per-run so runs cannot read each other's marker ([27a5f64](https://github.com/1StepMore/AutoMedia/commit/27a5f64c63c5f41176be9a7f43bda49d3db5b526)), closes [#17](https://github.com/1StepMore/AutoMedia/issues/17)
* **llm:** handle fenced-JSON structured output from schema-ignoring providers ([7c949cb](https://github.com/1StepMore/AutoMedia/commit/7c949cb46ff929e8ab98810ed8a94c5630bea958))
* **mcp:** configure_llm/onboard preserve LLM fallback via merge ([#83](https://github.com/1StepMore/AutoMedia/issues/83)) ([202b188](https://github.com/1StepMore/AutoMedia/commit/202b18821e9a7ff1b1ee8d8afc732d79b093062e))
* **pipelines:** apply gate modified_content before each quality retry ([e897c79](https://github.com/1StepMore/AutoMedia/commit/e897c7984c83d351bf67e5a16f4a359bfd714bf3))
* **pool:** PoolDB._open creates parent dir (OperationalError) (1StepMore/AutoMedia[#1](https://github.com/1StepMore/AutoMedia/issues/1)) ([3ef3a3b](https://github.com/1StepMore/AutoMedia/commit/3ef3a3b2bf4044e30b4cfa1158ca166635c4fa51))
* **release-please:** bump the package version file on release via extra-files ([f22f351](https://github.com/1StepMore/AutoMedia/commit/f22f351a65397587f5eaa5904de56cafcaaddbb2))
* **security:** clear Nightly bandit findings and stabilize archive --help ([35e8672](https://github.com/1StepMore/AutoMedia/commit/35e86725416f5b2e490d9ea9405b65441d01182c))
* **security:** mark integrity-only MD5 digests usedforsecurity=False ([1df2561](https://github.com/1StepMore/AutoMedia/commit/1df2561e6ab0cbcd97e4f2e0d416dfafb5babe3b))
* **security:** restrict pipeline urlopen to http(s) schemes ([ebb2bbd](https://github.com/1StepMore/AutoMedia/commit/ebb2bbdc6465beae1b6f160f09da234db047db6d))
* **tests:** rename gate-report probe gate off G62 band (collides with retry_sites) ([72ed1ea](https://github.com/1StepMore/AutoMedia/commit/72ed1ea6517807ddf472d465659d80d4d4c0172d))
* **types:** enforce and satisfy strict typing on hardened modules ([1e5bd2b](https://github.com/1StepMore/AutoMedia/commit/1e5bd2bcdddf3d7bdfdeccd6d9a62474ef60f248))
* **types:** satisfy ruff ANN401 on the FastMCP dispatch wrapper ([1c45033](https://github.com/1StepMore/AutoMedia/commit/1c45033a42ed3b9d1bfc6bd5f1481dbdba22512c))
* **validation:** deterministic fake-LLM draft content for mode journeys ([154c275](https://github.com/1StepMore/AutoMedia/commit/154c275180e00cade537806a4db36b9af8f8d489))
* **validation:** feature-tier scenario asserts pro-gate inclusion ([54d5653](https://github.com/1StepMore/AutoMedia/commit/54d56532f6f967ae5a31d4a90d8db98f85747664))
* **validation:** final-wave review fixes — regression pin for update_engine_config defect + portable interpreter paths ([c5dddee](https://github.com/1StepMore/AutoMedia/commit/c5dddee281919e355b3e9c72640ad5e7294906d3))
* **validation:** gate_records_pass inspects entry status ([735d4cb](https://github.com/1StepMore/AutoMedia/commit/735d4cb9a5bb2a283a90b2933fcbc239443179b6))
* **validation:** immutable baseline regeneration ([170112a](https://github.com/1StepMore/AutoMedia/commit/170112acf460a7a3d672a7f3ebf5c76dfc273b6a))
* **validation:** immutable per-run artifact collection ([3f87adc](https://github.com/1StepMore/AutoMedia/commit/3f87adc423f6c40a47acbbe5d1a88e89a15a244b))
* **validation:** isolate account registry via AUTOMEDIA_CONFIG_DIR (1StepMore/AutoMedia[#1](https://github.com/1StepMore/AutoMedia/issues/1)) ([f32aec7](https://github.com/1StepMore/AutoMedia/commit/f32aec7fef91bfbf11bdf58f296e0db6458f168d))
* **validation:** silence checkov CKV_SECRET_6 false positive on synthetic fixture key ([#70](https://github.com/1StepMore/AutoMedia/issues/70)) ([e3fb971](https://github.com/1StepMore/AutoMedia/commit/e3fb97127a38c55acf3d95715903b2176aa82f6b))
* **validation:** suppress bandit B108 on the live-HITL marker constants ([#24](https://github.com/1StepMore/AutoMedia/issues/24)) ([c33617e](https://github.com/1StepMore/AutoMedia/commit/c33617ee52299aaaf4360c7d896f454454e9a25a))
* **validation:** trust flags, record shape, audit freshness ([5c846b6](https://github.com/1StepMore/AutoMedia/commit/5c846b61927a5385b90c87b7ec27cbac9f6c65d1))


### Documentation

* **acceptance:** first formal acceptance run report for 1.4.0 (84/0/7, real LLM) ([#76](https://github.com/1StepMore/AutoMedia/issues/76)) ([8c7b5ca](https://github.com/1StepMore/AutoMedia/commit/8c7b5caf07891729f07aba5b0233ee6da6c7be18))
* **adapters:** annotate real/notifier/manual-stub status across roadmap + founder expectations ([485b68a](https://github.com/1StepMore/AutoMedia/commit/485b68ab81f21e964cdac77bac605a40f60f110d))
* add ADR README, archived dir, doc-inventory rows to AGENTS.md doc index (doc-hardening-pass2 step 9) ([44f8f47](https://github.com/1StepMore/AutoMedia/commit/44f8f47e400c8007f3dd279ed46ceee407c3f6fb))
* add ADR TEMPLATE.md and README.md index to docs/adr/ ([42c33d1](https://github.com/1StepMore/AutoMedia/commit/42c33d1a5ba688e942758a1badcf79a960c54b7f))
* add graph-engineering rollout to CHANGELOG [Unreleased]; refresh stale surface-count docstrings (64-&gt;65, 90-&gt;105, 18-&gt;19) ([64a594f](https://github.com/1StepMore/AutoMedia/commit/64a594faf92f01dfad59beb4e03411deb72fa506))
* add graph-engineering source docs (research report + implementation plan, corrected versions) ([06301aa](https://github.com/1StepMore/AutoMedia/commit/06301aa183c19b05e2bdb5413f6f6c12aab3d7c5))
* agent documentation stack alignment ([faf1108](https://github.com/1StepMore/AutoMedia/commit/faf1108d683a504befc290e9f434ff26f1e485b8))
* **agents:** expand [mcp] install literal to satisfy red-line enforcement ([312b881](https://github.com/1StepMore/AutoMedia/commit/312b88162828ff9bc718c6695b5f0bea8a547e67))
* align 12 docs with graph-engineering ground truth (65/19 counts, _MODE_MAP compositions, ADR-006 index, --auto-resume/affected_downstream/pipeline state mentions) ([6eeaec2](https://github.com/1StepMore/AutoMedia/commit/6eeaec2e7c902e68881cd19c622e81d80006b203))
* archive one-off validation reports to docs/archived/ with status markers; drop mkdocs nav entry; index pointer ([4e43ea8](https://github.com/1StepMore/AutoMedia/commit/4e43ea897818f026d957157b143d98221713a835))
* **business:** correct verified factual errors vs codebase ([5dbd4f0](https://github.com/1StepMore/AutoMedia/commit/5dbd4f0e685a568d2b1b5536d135e21900aa2d17))
* **eval:** add project evaluation pain points 2026-09-06 ([d47043b](https://github.com/1StepMore/AutoMedia/commit/d47043bbe3e629a92b0331980b7d0b053af8eec2))
* **gates:** document G1 verify-loop failure mode, env vars, and changelog ([#62](https://github.com/1StepMore/AutoMedia/issues/62)) ([f81c94a](https://github.com/1StepMore/AutoMedia/commit/f81c94a88b59b39d21cc8e616e0da6add619e9d1))
* **llm:** document fallback preservation + doctor LLM warnings ([#83](https://github.com/1StepMore/AutoMedia/issues/83)) ([4ee93cf](https://github.com/1StepMore/AutoMedia/commit/4ee93cf4c8a47d47c10bd738387dc30c4c4dea3d))
* **loop-log:** add the 2026-09-13 fix-retro block, four pitfalls, and the CI-red event ([723739c](https://github.com/1StepMore/AutoMedia/commit/723739cdc359904b3964b70dadeb19315e6efa0b))
* **readme:** concrete OpenClaw MCP configuration snippet ([522fca3](https://github.com/1StepMore/AutoMedia/commit/522fca3820f011c325ee7145c04724750490a288))
* **readme:** correct adapter real/stub counts and status table ([0613214](https://github.com/1StepMore/AutoMedia/commit/061321479c009eb7baa2b97aa1b6dae05f7c0d9f))
* regenerate doc-inventory after graph-engineering doc updates (file sizes) ([2e45be9](https://github.com/1StepMore/AutoMedia/commit/2e45be9fbf7b6a4be6ca76dc52ab98e950445e1c))
* **repo:** re-point badges and URLs to canonical backup repo ([90a9113](https://github.com/1StepMore/AutoMedia/commit/90a9113cd861f40133598c60064bee361d0f8c98))
* **repo:** record canonical repo integration status through eab6dfe ([0adc027](https://github.com/1StepMore/AutoMedia/commit/0adc027710607269ab289932af482021f37fea34))
* **repo:** switch canonical remote to backup repo and document OIDC/Docker ownership ([7dcb1fe](https://github.com/1StepMore/AutoMedia/commit/7dcb1fee62dfb41d6c058d00701f124bb577a4b1))
* **roadmap:** correct verified factual errors vs codebase ([a39f7c0](https://github.com/1StepMore/AutoMedia/commit/a39f7c06991dfd025a098d8a5cc2c1e6ceb42234))
* **skills:** add validation-runner + deep-modules skills, extend doc-sync with ADR gate ([87cf369](https://github.com/1StepMore/AutoMedia/commit/87cf36950d8f243b45430d16282bb17ad874e727))
* **skills:** version all skills, sync issue-triage/pr-review-merge into claude+codex, extend doc-sync with inventory check (doc-hardening-pass2 step 8) ([09c146e](https://github.com/1StepMore/AutoMedia/commit/09c146eef3104a45594f7f57eccdbbb55dc7f53a))
* slim AGENTS.md 651 to 320 lines — index + progressive disclosure, keep red lines and tool tables (doc-hardening-pass2 step 5) ([1e2d8fe](https://github.com/1StepMore/AutoMedia/commit/1e2d8fe91799808c79b0721d491eb7ca4204c1b6))
* source-generated counts and inventory gate ([4f88384](https://github.com/1StepMore/AutoMedia/commit/4f88384a53f55f2868da68b6e3aebd1d592b7a3b))
* sync env/config/CLI/glossary/CHANGELOG docs with productization features ([4012b73](https://github.com/1StepMore/AutoMedia/commit/4012b737cea5daa6862e33f53655c5e2bde63fd4))
* **validation:** add loop governance section (contract, failure triage, archive map) ([#68](https://github.com/1StepMore/AutoMedia/issues/68)) ([fe3e50a](https://github.com/1StepMore/AutoMedia/commit/fe3e50ae12c2d76c7d870fb3e7d6b4115d3a4849))
* **validation:** AGENTS.md Validation Layer + doc drift fixes + guide + changelog ([b1c57c9](https://github.com/1StepMore/AutoMedia/commit/b1c57c9a83b75933a42159e85c7348b48bea3a61))
* **validation:** correct the stale expected-RED claims on the trace-propagation scenario ([#25](https://github.com/1StepMore/AutoMedia/issues/25)) ([f93c339](https://github.com/1StepMore/AutoMedia/commit/f93c3391355c2bde5a7a3c67e8353615aea0c2c7))
* **validation:** dedupe 2026-08-16 pit list — keep only new pit [#8](https://github.com/1StepMore/AutoMedia/issues/8) ([7c73ba9](https://github.com/1StepMore/AutoMedia/commit/7c73ba9534d2a9af103e1801ae3fb262c8cd7bef))
* **validation:** document proves_gates/proves_modes and gate/mode coverage audit ([#78](https://github.com/1StepMore/AutoMedia/issues/78)) ([f5e7f20](https://github.com/1StepMore/AutoMedia/commit/f5e7f2087e672f80dddabbb91322726c5049df65))
* **validation:** first-run loop log — env pitfalls (PATH, dir deps, fake-LLM limits) ([#69](https://github.com/1StepMore/AutoMedia/issues/69)) ([0a1722c](https://github.com/1StepMore/AutoMedia/commit/0a1722c09005e1621099c36af28838ae33fcd347))
* **validation:** loop-log 2026-08-16 — 100 场景第二轮 + DeepSeek 间歇截断坑 ([76b2d1b](https://github.com/1StepMore/AutoMedia/commit/76b2d1b2e5d87dd77ff21d03ae81b950679f78fb))
* **validation:** LOOP-LOG 2026-08-16 — 100 场景第二轮 + DeepSeek 间歇截断坑 ([07b5cff](https://github.com/1StepMore/AutoMedia/commit/07b5cffad2301fe70e3d82e97da29415bf7357a9))
* **validation:** mock-aware evidence semantics ([c7cc6b0](https://github.com/1StepMore/AutoMedia/commit/c7cc6b066f026d4f9f5a3705f00cdd26a39b8edb))
* **validation:** revive LOOP-LOG with fix-retro 复盘记录 section ([e9c291b](https://github.com/1StepMore/AutoMedia/commit/e9c291bd81feb963523421f900cb95922c68ef4a))
* **validation:** SDK scope and meta tagging ([ec6208e](https://github.com/1StepMore/AutoMedia/commit/ec6208eb26f3b3455d2d03fbb9002ce700e94f99))

## [1.5.0](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.4.1...automedia-v1.5.0) (2026-09-13)


### Features

* **audit:** append-only review-decision audit log at user level ([0180995](https://github.com/1StepMore/AutoMedia/commit/0180995605ecec0b32089afd4d6de8115ddc1967))
* **cli+mcp:** add pipeline state view (CLI table + get_pipeline_state tool) ([b308083](https://github.com/1StepMore/AutoMedia/commit/b308083bdb6e5ac45f9df99d64fff730bfeaacc0))
* **cli:** add automedia pipeline export-dag (Markdown + DOT, per-mode + per-run) ([eb50d8e](https://github.com/1StepMore/AutoMedia/commit/eb50d8e7a82fdcffec3001669c6dfa0d96127f11))
* **cli:** add real/stub/json filters to adapter list for platform audit ([4065f8c](https://github.com/1StepMore/AutoMedia/commit/4065f8c54ed53c9f9ee1f9296c46b65bfdd2dc42))
* **cli:** doctor reports advisory LLM configuration warnings ([#83](https://github.com/1StepMore/AutoMedia/issues/83)) ([33a80b2](https://github.com/1StepMore/AutoMedia/commit/33a80b2fb63ec9a012a3b7af0140731011c03d70))
* **config:** validate merged config shape/type before returning ([5802b5f](https://github.com/1StepMore/AutoMedia/commit/5802b5f42b3bfbd3a9de71c2e526aae207a5483c))
* **detectors:** ai-taste detector framework + G1 humanize-verify loop ([#62](https://github.com/1StepMore/AutoMedia/issues/62)) ([ba89e22](https://github.com/1StepMore/AutoMedia/commit/ba89e22b776be1bdf112c4470b951f9bd1c296aa))
* **detectors:** env-gated external detector adapter ([54b21fb](https://github.com/1StepMore/AutoMedia/commit/54b21fbf4c244435bda66ff26cc82cd46a9213f8))
* **detectors:** pluggable AI-taste detector framework (base+registry) ([5a9c85e](https://github.com/1StepMore/AutoMedia/commit/5a9c85e2576f01dce6c5572062aecab754f3a93b))
* **docs:** wire link/identifier/marker checks into doc gate; add generated doc inventory (doc-hardening-pass2 step 3+4) ([f0223f4](https://github.com/1StepMore/AutoMedia/commit/f0223f48c40c306e5ce425d1c1dc7f8500234b9b))
* **features:** add declarative FEATURE_TIERS and check_tier marker ([30ab64b](https://github.com/1StepMore/AutoMedia/commit/30ab64b9296bf4143989b95826c6242ed1673130))
* **features:** filter gates by tier at composition, no-op by default ([6dfc110](https://github.com/1StepMore/AutoMedia/commit/6dfc110ba82723cebafd26e8574d8d252d883cc3))
* **gates:** G1 humanize-verify loop with detector_score (off by default) ([#62](https://github.com/1StepMore/AutoMedia/issues/62)) ([5c258e5](https://github.com/1StepMore/AutoMedia/commit/5c258e56460f06d4a363b7d6d05eeb41774f51e7))
* **llm:** add merge-preserving save_model_config writer ([#83](https://github.com/1StepMore/AutoMedia/issues/83)) ([239ccce](https://github.com/1StepMore/AutoMedia/commit/239cccea81fabc0cab8affa9c11183267b1ca1a2))
* **mcp:** add get_gate_report tool reading 05_review/gate-report ([c22462d](https://github.com/1StepMore/AutoMedia/commit/c22462de53ecc9d6eedc22029aa6892ff8e4effa))
* **mcp:** add review_decision on the live H0 path and make reject halt the pipeline ([0be8f87](https://github.com/1StepMore/AutoMedia/commit/0be8f87d01b463804835959af2362aeac36f5d26))
* **pipelines:** add canonical gate DAG with topo-order + downstream helpers (additive, zero behavior delta) ([9691823](https://github.com/1StepMore/AutoMedia/commit/9691823ef6ba6e2a7507ac1ca695ae202f4b35a6))
* **pipelines:** add gate-report writer rendering existing per-gate data ([ff86726](https://github.com/1StepMore/AutoMedia/commit/ff86726ffd8db0f4284aa2d0fa4d92f5b47901db))
* **pipelines:** aggregate per-gate pipeline state from history + md5 (read-only) ([11c7348](https://github.com/1StepMore/AutoMedia/commit/11c7348bcf7bba952dec2e23c09480a019e252a4))
* **pipelines:** auto-generate gate-report at end of every production run ([ece59fe](https://github.com/1StepMore/AutoMedia/commit/ece59fea37fbc2c5a8f856db41d8893796ae7372))
* **pipelines:** opt-in auto-resume from last passed gate (CLI/MCP/SDK) ([f354ee2](https://github.com/1StepMore/AutoMedia/commit/f354ee2e21d6d114a59e0db8b504aaac90f1a8a9))
* **pipelines:** persist per-gate before/after diff records under .automedia/gate_diffs ([a377daf](https://github.com/1StepMore/AutoMedia/commit/a377daf3ba4b56099510a400bb6a341da5b6cfef))
* **pipelines:** report downstream-affected gates on failure (new PipelineResult field) ([fe67768](https://github.com/1StepMore/AutoMedia/commit/fe6776840450f8d5ae6815c996c0a2b244412fc1))
* **scenarios:** distribution D-gates journey proving D1-D7 ([#78](https://github.com/1StepMore/AutoMedia/issues/78)) ([6f70d83](https://github.com/1StepMore/AutoMedia/commit/6f70d83f40bd85dfe6dbbc1541b63774b50af165))
* **scenarios:** mode journeys proving all 9 pipeline modes ([#78](https://github.com/1StepMore/AutoMedia/issues/78)) ([22fed99](https://github.com/1StepMore/AutoMedia/commit/22fed99b83e083bccb752a80c6e9eb235829cb49))
* **scripts:** one-command AutoMedia MCP setup for agent clients ([eab6dfe](https://github.com/1StepMore/AutoMedia/commit/eab6dfecf026594f383f08188357e95a75da1fd5))
* **validation:** AutoInfo-style artifact-assertion matrix for validate matrix ([#86](https://github.com/1StepMore/AutoMedia/issues/86)) ([ae1c138](https://github.com/1StepMore/AutoMedia/commit/ae1c138e20ec1f68573e2ceb55d7adca4e7c8ad6))
* **validation:** AutoInfo-style matrix + hard safety + diff upgrade ([#86](https://github.com/1StepMore/AutoMedia/issues/86)) ([f09f927](https://github.com/1StepMore/AutoMedia/commit/f09f9271655cd450a3b105e125f30d3a3f595c52))
* **validation:** deterministic fake-LLM path ([893b8de](https://github.com/1StepMore/AutoMedia/commit/893b8de99dfed1740c45d4878d4ade0f5d6a0c1a))
* **validation:** director sign-off surface ([a28b73c](https://github.com/1StepMore/AutoMedia/commit/a28b73caf804346fd2807b99b86bb71315442f0e))
* **validation:** emit AX metrics ([ea776d7](https://github.com/1StepMore/AutoMedia/commit/ea776d7bdb155673af4ef62cb23846a2a1c4c058))
* **validation:** enforce standard check-types and non-empty expects ([afb13df](https://github.com/1StepMore/AutoMedia/commit/afb13df173e00b338489122d9f2dae12e58ca5c9))
* **validation:** error envelopes fail steps unless opted out ([ce6544b](https://github.com/1StepMore/AutoMedia/commit/ce6544b072f8fdbfde2b7feacae0fadb503fd97f))
* **validation:** error-quality assertions ([28c6fcb](https://github.com/1StepMore/AutoMedia/commit/28c6fcb3250b29ebe13ac58c930997bdd75eb63b))
* **validation:** evidence-backed coverage ([2ad0b93](https://github.com/1StepMore/AutoMedia/commit/2ad0b931e98023cc253b2b76b8f65e2f87873f74))
* **validation:** gate and mode coverage audit surfaces ([#78](https://github.com/1StepMore/AutoMedia/issues/78)) ([ad66950](https://github.com/1StepMore/AutoMedia/commit/ad6695033a8c77542ce1d51ae1920bc4d7e3c3cb))
* **validation:** gate/mode coverage audit + scenarios proving all 9 modes and D-gates ([#78](https://github.com/1StepMore/AutoMedia/issues/78)) ([168f47f](https://github.com/1StepMore/AutoMedia/commit/168f47fc5bb9ac9851bd327c3574e8b45bdd3ca6))
* **validation:** mark safety-critical scenarios hard and regenerate full-suite baseline ([5c59146](https://github.com/1StepMore/AutoMedia/commit/5c591467f6c5727f39f78ec1b1796af5e527706e))
* **validation:** suite run, persistence, sign-off ([99802b0](https://github.com/1StepMore/AutoMedia/commit/99802b07a6d9a8e90e05cf260ec041ab4720d736))
* **validation:** trace propagation assertion ([60d1f4f](https://github.com/1StepMore/AutoMedia/commit/60d1f4fcb1aed3f545e67e5d8608e5210c12eed0))
* **validation:** track gates and modes proven by scenarios ([#78](https://github.com/1StepMore/AutoMedia/issues/78)) ([5b2089c](https://github.com/1StepMore/AutoMedia/commit/5b2089c3eb7c74c189404b10fa437a16d71d72a9))
* **validation:** user-level dimension ([0f08c94](https://github.com/1StepMore/AutoMedia/commit/0f08c9447ea920d00e550c706dc64a1a3618afaa))


### Bug Fixes

* **accounts:** remove duplicate HealthStatus export (RUF068) ([11ff977](https://github.com/1StepMore/AutoMedia/commit/11ff977f55b6e714dee75944a8e158d4ad0c368d))
* **archive scenario:** expect PROJECT_ID ([174edbf](https://github.com/1StepMore/AutoMedia/commit/174edbf685443c421fb844bffbf00a18d4460aac))
* **archive scenario:** expect project_id (lowercase, matching CLI output) ([d3e39e2](https://github.com/1StepMore/AutoMedia/commit/d3e39e2ed5eae0973bd6b4fb69ffd82285b33ddb))
* **asset-library:** coerce VectorStore.count() result to int for strict mypy ([994ff1c](https://github.com/1StepMore/AutoMedia/commit/994ff1c923211f72fdaf7fa3627f5f46fd350067))
* **ci:** repair invalid Nightly workflow and clear RUF068 lint failure ([873b55b](https://github.com/1StepMore/AutoMedia/commit/873b55b03546b2f6d36673ec8ae42e12b253cffc))
* **cli:** init preserves fallback chain + interactive fallback guidance ([#83](https://github.com/1StepMore/AutoMedia/issues/83)) ([95e7080](https://github.com/1StepMore/AutoMedia/commit/95e70806c48f6250ddbbdd1de838e39bbb8d33ff))
* **cli:** onboard step preserves fallback chain + fallback guidance ([#83](https://github.com/1StepMore/AutoMedia/issues/83)) ([265934d](https://github.com/1StepMore/AutoMedia/commit/265934df5e9b86a165d189d3a597d62163927540))
* **cli:** pin archive project_id metavar for stable --help ([22cfbf5](https://github.com/1StepMore/AutoMedia/commit/22cfbf5c79ddbd7120757223f77b7068c099b40b))
* **cli:** surface project-scan errors instead of reporting not-found ([964ab56](https://github.com/1StepMore/AutoMedia/commit/964ab56aed90c755243679f37eb60540daba8e15))
* **deps:** bump cryptography/Pillow for CVEs and fix Nightly uv extras ([30c0a94](https://github.com/1StepMore/AutoMedia/commit/30c0a94d43b3210c5d4179c8b27e8ca42263b96e))
* **deps:** bump cryptography&gt;=50.0.0 and Pillow&gt;=12.2.0 for CVEs ([337ad48](https://github.com/1StepMore/AutoMedia/commit/337ad4875c903422024998b5901bb3b9b133d807))
* **mcp:** configure_llm/onboard preserve LLM fallback via merge ([#83](https://github.com/1StepMore/AutoMedia/issues/83)) ([202b188](https://github.com/1StepMore/AutoMedia/commit/202b18821e9a7ff1b1ee8d8afc732d79b093062e))
* **pipelines:** apply gate modified_content before each quality retry ([e897c79](https://github.com/1StepMore/AutoMedia/commit/e897c7984c83d351bf67e5a16f4a359bfd714bf3))
* **pool:** PoolDB._open creates parent dir (OperationalError) (1StepMore/AutoMedia[#1](https://github.com/1StepMore/AutoMedia/issues/1)) ([3ef3a3b](https://github.com/1StepMore/AutoMedia/commit/3ef3a3b2bf4044e30b4cfa1158ca166635c4fa51))
* **security:** clear Nightly bandit findings and stabilize archive --help ([35e8672](https://github.com/1StepMore/AutoMedia/commit/35e86725416f5b2e490d9ea9405b65441d01182c))
* **security:** mark integrity-only MD5 digests usedforsecurity=False ([1df2561](https://github.com/1StepMore/AutoMedia/commit/1df2561e6ab0cbcd97e4f2e0d416dfafb5babe3b))
* **security:** restrict pipeline urlopen to http(s) schemes ([ebb2bbd](https://github.com/1StepMore/AutoMedia/commit/ebb2bbdc6465beae1b6f160f09da234db047db6d))
* **tests:** rename gate-report probe gate off G62 band (collides with retry_sites) ([72ed1ea](https://github.com/1StepMore/AutoMedia/commit/72ed1ea6517807ddf472d465659d80d4d4c0172d))
* **types:** enforce and satisfy strict typing on hardened modules ([1e5bd2b](https://github.com/1StepMore/AutoMedia/commit/1e5bd2bcdddf3d7bdfdeccd6d9a62474ef60f248))
* **validation:** deterministic fake-LLM draft content for mode journeys ([154c275](https://github.com/1StepMore/AutoMedia/commit/154c275180e00cade537806a4db36b9af8f8d489))
* **validation:** feature-tier scenario asserts pro-gate inclusion ([54d5653](https://github.com/1StepMore/AutoMedia/commit/54d56532f6f967ae5a31d4a90d8db98f85747664))
* **validation:** gate_records_pass inspects entry status ([735d4cb](https://github.com/1StepMore/AutoMedia/commit/735d4cb9a5bb2a283a90b2933fcbc239443179b6))
* **validation:** immutable baseline regeneration ([170112a](https://github.com/1StepMore/AutoMedia/commit/170112acf460a7a3d672a7f3ebf5c76dfc273b6a))
* **validation:** immutable per-run artifact collection ([3f87adc](https://github.com/1StepMore/AutoMedia/commit/3f87adc423f6c40a47acbbe5d1a88e89a15a244b))
* **validation:** isolate account registry via AUTOMEDIA_CONFIG_DIR (1StepMore/AutoMedia[#1](https://github.com/1StepMore/AutoMedia/issues/1)) ([f32aec7](https://github.com/1StepMore/AutoMedia/commit/f32aec7fef91bfbf11bdf58f296e0db6458f168d))
* **validation:** trust flags, record shape, audit freshness ([5c846b6](https://github.com/1StepMore/AutoMedia/commit/5c846b61927a5385b90c87b7ec27cbac9f6c65d1))


### Documentation

* **adapters:** annotate real/notifier/manual-stub status across roadmap + founder expectations ([485b68a](https://github.com/1StepMore/AutoMedia/commit/485b68ab81f21e964cdac77bac605a40f60f110d))
* add ADR README, archived dir, doc-inventory rows to AGENTS.md doc index (doc-hardening-pass2 step 9) ([44f8f47](https://github.com/1StepMore/AutoMedia/commit/44f8f47e400c8007f3dd279ed46ceee407c3f6fb))
* add ADR TEMPLATE.md and README.md index to docs/adr/ ([42c33d1](https://github.com/1StepMore/AutoMedia/commit/42c33d1a5ba688e942758a1badcf79a960c54b7f))
* add graph-engineering rollout to CHANGELOG [Unreleased]; refresh stale surface-count docstrings (64-&gt;65, 90-&gt;105, 18-&gt;19) ([64a594f](https://github.com/1StepMore/AutoMedia/commit/64a594faf92f01dfad59beb4e03411deb72fa506))
* add graph-engineering source docs (research report + implementation plan, corrected versions) ([06301aa](https://github.com/1StepMore/AutoMedia/commit/06301aa183c19b05e2bdb5413f6f6c12aab3d7c5))
* agent documentation stack alignment ([faf1108](https://github.com/1StepMore/AutoMedia/commit/faf1108d683a504befc290e9f434ff26f1e485b8))
* **agents:** expand [mcp] install literal to satisfy red-line enforcement ([312b881](https://github.com/1StepMore/AutoMedia/commit/312b88162828ff9bc718c6695b5f0bea8a547e67))
* align 12 docs with graph-engineering ground truth (65/19 counts, _MODE_MAP compositions, ADR-006 index, --auto-resume/affected_downstream/pipeline state mentions) ([6eeaec2](https://github.com/1StepMore/AutoMedia/commit/6eeaec2e7c902e68881cd19c622e81d80006b203))
* archive one-off validation reports to docs/archived/ with status markers; drop mkdocs nav entry; index pointer ([4e43ea8](https://github.com/1StepMore/AutoMedia/commit/4e43ea897818f026d957157b143d98221713a835))
* **business:** correct verified factual errors vs codebase ([5dbd4f0](https://github.com/1StepMore/AutoMedia/commit/5dbd4f0e685a568d2b1b5536d135e21900aa2d17))
* **eval:** add project evaluation pain points 2026-09-06 ([d47043b](https://github.com/1StepMore/AutoMedia/commit/d47043bbe3e629a92b0331980b7d0b053af8eec2))
* **gates:** document G1 verify-loop failure mode, env vars, and changelog ([#62](https://github.com/1StepMore/AutoMedia/issues/62)) ([f81c94a](https://github.com/1StepMore/AutoMedia/commit/f81c94a88b59b39d21cc8e616e0da6add619e9d1))
* **llm:** document fallback preservation + doctor LLM warnings ([#83](https://github.com/1StepMore/AutoMedia/issues/83)) ([4ee93cf](https://github.com/1StepMore/AutoMedia/commit/4ee93cf4c8a47d47c10bd738387dc30c4c4dea3d))
* **readme:** concrete OpenClaw MCP configuration snippet ([522fca3](https://github.com/1StepMore/AutoMedia/commit/522fca3820f011c325ee7145c04724750490a288))
* **readme:** correct adapter real/stub counts and status table ([0613214](https://github.com/1StepMore/AutoMedia/commit/061321479c009eb7baa2b97aa1b6dae05f7c0d9f))
* regenerate doc-inventory after graph-engineering doc updates (file sizes) ([2e45be9](https://github.com/1StepMore/AutoMedia/commit/2e45be9fbf7b6a4be6ca76dc52ab98e950445e1c))
* **repo:** re-point badges and URLs to canonical backup repo ([90a9113](https://github.com/1StepMore/AutoMedia/commit/90a9113cd861f40133598c60064bee361d0f8c98))
* **repo:** record canonical repo integration status through eab6dfe ([0adc027](https://github.com/1StepMore/AutoMedia/commit/0adc027710607269ab289932af482021f37fea34))
* **repo:** switch canonical remote to backup repo and document OIDC/Docker ownership ([7dcb1fe](https://github.com/1StepMore/AutoMedia/commit/7dcb1fee62dfb41d6c058d00701f124bb577a4b1))
* **roadmap:** correct verified factual errors vs codebase ([a39f7c0](https://github.com/1StepMore/AutoMedia/commit/a39f7c06991dfd025a098d8a5cc2c1e6ceb42234))
* **skills:** add validation-runner + deep-modules skills, extend doc-sync with ADR gate ([87cf369](https://github.com/1StepMore/AutoMedia/commit/87cf36950d8f243b45430d16282bb17ad874e727))
* **skills:** version all skills, sync issue-triage/pr-review-merge into claude+codex, extend doc-sync with inventory check (doc-hardening-pass2 step 8) ([09c146e](https://github.com/1StepMore/AutoMedia/commit/09c146eef3104a45594f7f57eccdbbb55dc7f53a))
* slim AGENTS.md 651 to 320 lines — index + progressive disclosure, keep red lines and tool tables (doc-hardening-pass2 step 5) ([1e2d8fe](https://github.com/1StepMore/AutoMedia/commit/1e2d8fe91799808c79b0721d491eb7ca4204c1b6))
* source-generated counts and inventory gate ([4f88384](https://github.com/1StepMore/AutoMedia/commit/4f88384a53f55f2868da68b6e3aebd1d592b7a3b))
* sync env/config/CLI/glossary/CHANGELOG docs with productization features ([4012b73](https://github.com/1StepMore/AutoMedia/commit/4012b737cea5daa6862e33f53655c5e2bde63fd4))
* **validation:** dedupe 2026-08-16 pit list — keep only new pit [#8](https://github.com/1StepMore/AutoMedia/issues/8) ([7c73ba9](https://github.com/1StepMore/AutoMedia/commit/7c73ba9534d2a9af103e1801ae3fb262c8cd7bef))
* **validation:** document proves_gates/proves_modes and gate/mode coverage audit ([#78](https://github.com/1StepMore/AutoMedia/issues/78)) ([f5e7f20](https://github.com/1StepMore/AutoMedia/commit/f5e7f2087e672f80dddabbb91322726c5049df65))
* **validation:** loop-log 2026-08-16 — 100 场景第二轮 + DeepSeek 间歇截断坑 ([76b2d1b](https://github.com/1StepMore/AutoMedia/commit/76b2d1b2e5d87dd77ff21d03ae81b950679f78fb))
* **validation:** LOOP-LOG 2026-08-16 — 100 场景第二轮 + DeepSeek 间歇截断坑 ([07b5cff](https://github.com/1StepMore/AutoMedia/commit/07b5cffad2301fe70e3d82e97da29415bf7357a9))
* **validation:** mock-aware evidence semantics ([c7cc6b0](https://github.com/1StepMore/AutoMedia/commit/c7cc6b066f026d4f9f5a3705f00cdd26a39b8edb))
* **validation:** revive LOOP-LOG with fix-retro 复盘记录 section ([e9c291b](https://github.com/1StepMore/AutoMedia/commit/e9c291bd81feb963523421f900cb95922c68ef4a))
* **validation:** SDK scope and meta tagging ([ec6208e](https://github.com/1StepMore/AutoMedia/commit/ec6208eb26f3b3455d2d03fbb9002ce700e94f99))

## [1.4.1](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.4.0...automedia-v1.4.1) (2026-08-15)


### Bug Fixes

* **gates:** rewrite removes sentence-initial patterns at every sentence start ([#75](https://github.com/1StepMore/AutoMedia/issues/75)) ([c6f5800](https://github.com/1StepMore/AutoMedia/commit/c6f5800e2b0995e81d90b62b79d290c3353290dd))


### Documentation

* **acceptance:** first formal acceptance run report for 1.4.0 (84/0/7, real LLM) ([#76](https://github.com/1StepMore/AutoMedia/issues/76)) ([9ea4618](https://github.com/1StepMore/AutoMedia/commit/9ea4618259604e910b146267b9ebe7728044fba6))

## [1.4.0](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.3.0...automedia-v1.4.0) (2026-08-15)


### Features

* **gates:** Chinese AI-taste detection (G1) + bidirectional fact-check (G0) ([#73](https://github.com/1StepMore/AutoMedia/issues/73)) ([82c3bf4](https://github.com/1StepMore/AutoMedia/commit/82c3bf446167de39c29ec586897fd97a58db4927))
* **llm:** provider fallback chain for llm_complete family ([#71](https://github.com/1StepMore/AutoMedia/issues/71)) ([894e52d](https://github.com/1StepMore/AutoMedia/commit/894e52d6e640e17f6bd8e6884907071c8d33c849))

## [1.3.0](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.2.0...automedia-v1.3.0) (2026-08-15)


### Features

* **ci:** validation CI wiring (affected-area mapper + runner + workflows) ([f354ddb](https://github.com/1StepMore/AutoMedia/commit/f354ddbf1e3551df982475707efdd251fb0be33c))
* **scenarios:** validation scenario library (91 scenarios + standards handbook + baseline) ([2c11689](https://github.com/1StepMore/AutoMedia/commit/2c116895a71080d7cb6638c3d131eb4d727504ec))
* **validate:** automedia validate CLI + 4 MCP validation tools + report/diff/signoff/regression ([2bd1579](https://github.com/1StepMore/AutoMedia/commit/2bd1579c60dc1a42cb760686c46699c77f106e88))
* **validation:** agent-tester validation engine (schema/loader/standards/adapters/expects/env-gate/engine/persist) ([388584e](https://github.com/1StepMore/AutoMedia/commit/388584ef2c55554a20233b539b3bfbba42bf204d))


### Bug Fixes

* **llm:** handle fenced-JSON structured output from schema-ignoring providers ([37f2329](https://github.com/1StepMore/AutoMedia/commit/37f23294245c6edc9500ec7b2e21706eff18596d))
* **validation:** final-wave review fixes — regression pin for update_engine_config defect + portable interpreter paths ([13bf18b](https://github.com/1StepMore/AutoMedia/commit/13bf18b2238e82951463b41a46633b4eeb83626d))
* **validation:** silence checkov CKV_SECRET_6 false positive on synthetic fixture key ([#70](https://github.com/1StepMore/AutoMedia/issues/70)) ([5a1f94b](https://github.com/1StepMore/AutoMedia/commit/5a1f94bb3bb654f017e268557a1091cc0438af45))


### Documentation

* **validation:** add loop governance section (contract, failure triage, archive map) ([#68](https://github.com/1StepMore/AutoMedia/issues/68)) ([6847a73](https://github.com/1StepMore/AutoMedia/commit/6847a73c3b82792e8713adb3dd59f3f155f4b547))
* **validation:** AGENTS.md Validation Layer + doc drift fixes + guide + changelog ([2bafe2e](https://github.com/1StepMore/AutoMedia/commit/2bafe2ed0bef7b5ec97f8b863d72ee9c560fc615))
* **validation:** first-run loop log — env pitfalls (PATH, dir deps, fake-LLM limits) ([#69](https://github.com/1StepMore/AutoMedia/issues/69)) ([0c9644c](https://github.com/1StepMore/AutoMedia/commit/0c9644c621682bb101bfd5a83b76c76274345466))

## [1.2.0](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.1.0...automedia-v1.2.0) (2026-08-13)


### Features

* **adapters:** add is_stub metadata and list_publishable_platforms tool ([#43](https://github.com/1StepMore/AutoMedia/issues/43) Gap 3) ([f62d333](https://github.com/1StepMore/AutoMedia/commit/f62d333ffe286cf3d92a1492196faf79eda29a07))
* add .cursor/mcp.json for Cursor IDE MCP connection ([#54](https://github.com/1StepMore/AutoMedia/issues/54)) ([23e4c6b](https://github.com/1StepMore/AutoMedia/commit/23e4c6bef61b54a3e293d8e519851e8f700277a5))
* add automedia init --template full ([ee60395](https://github.com/1StepMore/AutoMedia/commit/ee603955ce567276c77535ca731f07a7bcf2c6ae))
* add doc-consistency introspection check script ([37832ad](https://github.com/1StepMore/AutoMedia/commit/37832ad15f7dea45b33c63dd8657182755296fd0))
* add list_workflows MCP tool, workflow pipeline param, director HITL preset, MCP approve/reject tools, GateEngine pause mode, director mode, and E2E tests ([629b92f](https://github.com/1StepMore/AutoMedia/commit/629b92f270629fad1f04a391eeb07a3baaa62083))
* add platforms param to run_pipeline tool chain ([#51](https://github.com/1StepMore/AutoMedia/issues/51) Bug 2) ([40c80b7](https://github.com/1StepMore/AutoMedia/commit/40c80b7e0b22e7a7725053dd9dacd518acfac87f))
* **cli:** add distribute command, MCP tool, cron, analytics, D-gate tests ([d1290cb](https://github.com/1StepMore/AutoMedia/commit/d1290cb4da83a281776c7967660b83502ac2dcf8))
* **cli:** cron scheduling + D-gate TDD tests ([e9bb95e](https://github.com/1StepMore/AutoMedia/commit/e9bb95e65e80f0f31bca10ecd11ead40b5b26a08))
* **core,scheduling:** add platform-aware cron filtering, workflows.yaml schema, WorkflowLoader, and pipeline integration ([b8adb5c](https://github.com/1StepMore/AutoMedia/commit/b8adb5ccba87631a8dc5112f82958ee3df027bd2))
* **core:** add media spec resolver, platform prompts, gate wiring, gate modifiers, list_overridable_templates tool ([ad0b79b](https://github.com/1StepMore/AutoMedia/commit/ad0b79b70c2c18a8fffb888df0b85c63ee89ecb6))
* **core:** add platform-scoped prompt resolution, media spec model, gate modifier schema, cron schema extension ([46c0df6](https://github.com/1StepMore/AutoMedia/commit/46c0df651bea1d9172b3b435201542332c638b1f))
* **distribution:** add D1-D7 standalone rewrite gates ([eabe7e4](https://github.com/1StepMore/AutoMedia/commit/eabe7e45112ff4e6d79bb370564477c80279642c))
* **engine:** GateEngine sub-pipeline infrastructure ([a68f96d](https://github.com/1StepMore/AutoMedia/commit/a68f96d830e80d187664c5a3189410b889426611))
* lazy-load CLI commands for 7-10x cold-start improvement ([00f8d17](https://github.com/1StepMore/AutoMedia/commit/00f8d170c62986098675cfedc70416be876da269))
* **llm:** implement AUTOMEDIA_FAKE_LLM mock intercept ([#48](https://github.com/1StepMore/AutoMedia/issues/48) Bug 2, [#50](https://github.com/1StepMore/AutoMedia/issues/50)) ([4c81330](https://github.com/1StepMore/AutoMedia/commit/4c81330dabe7e2ae05527d1435b7ab513f4fef5f))
* **mcp:** add get_redlines() tool exposing agent red-line constraints ([#42](https://github.com/1StepMore/AutoMedia/issues/42) Gap 7) ([db65b8b](https://github.com/1StepMore/AutoMedia/commit/db65b8b8f9035dbf90114fd5ae04c10cb1ae0d53))
* **mcp:** add init_config, configure_llm, and add_brand tool implementations ([d64097d](https://github.com/1StepMore/AutoMedia/commit/d64097d6d8dfb3f1e60c4df58bea580aa32ad44d))
* **mcp:** add list_platforms() tool for enumerating publish targets ([#44](https://github.com/1StepMore/AutoMedia/issues/44) Gap 4) ([27f722e](https://github.com/1StepMore/AutoMedia/commit/27f722eba310a3e288cafb299207858eb85d7ccc))
* **mcp:** register init_config, configure_llm, add_brand on MCP server ([a9f1eea](https://github.com/1StepMore/AutoMedia/commit/a9f1eea9cb57dbcf7fef4f6717219fc0a14a2e47))
* **mcp:** replace hardcoded instructions with dynamic tool-registry generation ([#42](https://github.com/1StepMore/AutoMedia/issues/42) Gap 1) ([cff628e](https://github.com/1StepMore/AutoMedia/commit/cff628e49ff82c131a124116e2176996621b8ac3))
* Phase 1 - foundation layer (tasks 1-8) ([a468efb](https://github.com/1StepMore/AutoMedia/commit/a468efb2a1970d45a1d45bebda231a5df30c0170))
* Phase 2 - gate modifier wiring, Docker profiles, session recovery (tasks 9-12) ([4164748](https://github.com/1StepMore/AutoMedia/commit/416474842a52df34beb13ee4c9b7b154a4d85284))
* Phase 3 - override_failure_mode application + CI deploy validation (tasks 13-14) ([2508154](https://github.com/1StepMore/AutoMedia/commit/2508154af54f220108ed029ee3ec182224db1d94))
* **pipeline:** add progress fields is_running/is_failed/elapsed_s and since_index param ([0b3c616](https://github.com/1StepMore/AutoMedia/commit/0b3c61674dc3842213ef77ff48a11653c459c38e))
* **pipeline:** effects analytics, G6 tone check gate ([5a0864a](https://github.com/1StepMore/AutoMedia/commit/5a0864ad1b437a5d3e5561cc33c102edf54ac298))
* **pipeline:** integration tests ([60684dd](https://github.com/1StepMore/AutoMedia/commit/60684dd372266bfb3b0d78830d37cd8ef23d02ed))
* **pipeline:** P1-P4 repurpose gates ([e5d1681](https://github.com/1StepMore/AutoMedia/commit/e5d16817e56133a418b1392954a45f682af4855a))
* **pipeline:** repurpose pipeline mode ([eedd05f](https://github.com/1StepMore/AutoMedia/commit/eedd05f54ac384558ccb55c6095fa1b30f7d2a07))
* sync YouTube/Bilibili/X platform configs, routing, and prompts ([61015fd](https://github.com/1StepMore/AutoMedia/commit/61015fdd80767d587efb46cec901790ff0f24acf))
* Wave 1 - MCP progress fix, PipelineHistoryHook, rollback types ([ccd1bcd](https://github.com/1StepMore/AutoMedia/commit/ccd1bcd970a8008f17f8b0ac44025936989e6f75))
* Wave 2 - welcome banner, init fix, path fixes, error output, doctor --fix ([b3e2835](https://github.com/1StepMore/AutoMedia/commit/b3e2835ffe8cd1e806af5e820fef8f1dbebdd9f4))
* Wave 3 - lazy imports, history CLI, rollback CLI, AGENTS.md/README sync ([ef32af8](https://github.com/1StepMore/AutoMedia/commit/ef32af8c5f6faf31adfd765dfb42cdd5af76a1ff))
* Wave 4 - rename MCP tools with backward-compatible aliases ([02aa41a](https://github.com/1StepMore/AutoMedia/commit/02aa41a8feaec1e01c4c203625a92a3b74018497))
* wire doc-consistency check into pre-commit and CI ([3fce735](https://github.com/1StepMore/AutoMedia/commit/3fce73546812e16a845247f299e0757928c9ccfe))


### Bug Fixes

* address issues [#56](https://github.com/1StepMore/AutoMedia/issues/56) [#57](https://github.com/1StepMore/AutoMedia/issues/57) [#58](https://github.com/1StepMore/AutoMedia/issues/58) [#59](https://github.com/1StepMore/AutoMedia/issues/59) [#60](https://github.com/1StepMore/AutoMedia/issues/60) ([fc57fe4](https://github.com/1StepMore/AutoMedia/commit/fc57fe49b3c9603139925179f03ad1f547c434bf))
* bump version assertion from 1.0.1 to 1.1.0 in test_cli.py ([#41](https://github.com/1StepMore/AutoMedia/issues/41)) ([d19e02f](https://github.com/1StepMore/AutoMedia/commit/d19e02fa363a4cc76805228422ce138e63894324))
* **docs:** add recommended install section to AGENTS.md ([#43](https://github.com/1StepMore/AutoMedia/issues/43) Gap 5) ([d1ed715](https://github.com/1StepMore/AutoMedia/commit/d1ed715719a601c702a66b8ab448763070b232cd))
* **docs:** correct tool counts, error shapes, code examples, and deprecation badges ([#45](https://github.com/1StepMore/AutoMedia/issues/45) P1-P3) ([ce03721](https://github.com/1StepMore/AutoMedia/commit/ce03721136ace8965fa879258b5d970c4ba6c8c3))
* **llm:** change structured fallback log from info to warning ([#48](https://github.com/1StepMore/AutoMedia/issues/48) Bug 3) ([2b22b23](https://github.com/1StepMore/AutoMedia/commit/2b22b2392813766091d049b54fce044480f96bd8))
* make adapter registration idempotent to fix 3.11 workflow tests ([5ac610d](https://github.com/1StepMore/AutoMedia/commit/5ac610d06fdeaf97b2f479f9168a8d412fbf2bb7))
* **mcp:** add deprecation warnings to 4 deprecated alias tools ([#42](https://github.com/1StepMore/AutoMedia/issues/42) Gap 6, [#43](https://github.com/1StepMore/AutoMedia/issues/43) Gap 7) ([78a62cc](https://github.com/1StepMore/AutoMedia/commit/78a62ccfa7c28da97c21272945347159907cb36d))
* **mcp:** remove redundant 'error: null' from list_brands success response ([#44](https://github.com/1StepMore/AutoMedia/issues/44) Gap 3) ([b988b03](https://github.com/1StepMore/AutoMedia/commit/b988b039cd12676c675560702ef406c2b916daed))
* **mcp:** remove redundant error_message key from error_response ([#42](https://github.com/1StepMore/AutoMedia/issues/42) Gap 4, [#44](https://github.com/1StepMore/AutoMedia/issues/44) Gap 6) ([08b732f](https://github.com/1StepMore/AutoMedia/commit/08b732f53e7a30e91019a12f678f6d634238a987))
* **project:** wire AUTOMEDIA_PROJECTS_DIR into Project.init() ([#48](https://github.com/1StepMore/AutoMedia/issues/48) Bug 1) ([4c81330](https://github.com/1StepMore/AutoMedia/commit/4c81330dabe7e2ae05527d1435b7ab513f4fef5f))
* resolve 113 masked test failures from tools-split regression ([145daf1](https://github.com/1StepMore/AutoMedia/commit/145daf1cdcc533957305d100dea5e5c52c6aa897))
* resolve remaining pre-existing CI failures — workflow adapter registration, chromium pkg ([e275f70](https://github.com/1StepMore/AutoMedia/commit/e275f70e305f5c7157a3078c8352b41064d63ec0))
* resolve test-collection blocking ([#65](https://github.com/1StepMore/AutoMedia/issues/65)) — restore gate_engine re-exports and fix mock gate-name collisions ([9b13793](https://github.com/1StepMore/AutoMedia/commit/9b13793579feabd30fd2be2113de382d2637c46d))
* restore check_path_allowed facade re-export per ADR-004 (incl. new structure test) ([0db38e9](https://github.com/1StepMore/AutoMedia/commit/0db38e93d3a5147890bae23c3f53b7f3ccaf8541))
* restore CI green — mcp pin, gitleaks token, Docker unzip, ruff debt, docs build ([a703dc3](https://github.com/1StepMore/AutoMedia/commit/a703dc32653c5237f142dc5ad1d03cc09781d4b2))
* Task 7 - move body/fallback paths under 02_images/, update AGENTS.md header ([762db1e](https://github.com/1StepMore/AutoMedia/commit/762db1ebf98dd7e9d8ec9e4998150787c88e94c6))
* update stale test assertions for issue closures ([#48](https://github.com/1StepMore/AutoMedia/issues/48) [#50](https://github.com/1StepMore/AutoMedia/issues/50) [#51](https://github.com/1StepMore/AutoMedia/issues/51)) ([e7a80a2](https://github.com/1StepMore/AutoMedia/commit/e7a80a2f8c5ef56a8ecedb356c15e3836578c930))


### Documentation

* add ADR step to new-gate checklist in AGENTS.md ([6c7caa2](https://github.com/1StepMore/AutoMedia/commit/6c7caa20cdc6a25219b5eebcc841ae74239c13e8))
* add ADR-005 issue-driven atomic commit discipline ([cd9d082](https://github.com/1StepMore/AutoMedia/commit/cd9d082a793b2bb5089d33eb2969d248e5b898f0))
* add agent-facing glossary for AutoMedia terms ([c326780](https://github.com/1StepMore/AutoMedia/commit/c3267804e8c04fa08cbec25bbd309790ce27d526))
* add AUTOMEDIA_FAKE_LLM and AUTOMEDIA_LLM_TIMEOUT to AGENTS.md and .env.example ([9f2d7a4](https://github.com/1StepMore/AutoMedia/commit/9f2d7a49f0463f24e03c5e8d0841721699620836))
* add deep-module refactor RFC-001 (friction-zone scan) ([f5ccf0d](https://github.com/1StepMore/AutoMedia/commit/f5ccf0d8b9805d492a92f8a2830daf11000f1e20))
* add doc-sync skill, remove brand-strategy from AGENTS.md ([e0f5df2](https://github.com/1StepMore/AutoMedia/commit/e0f5df2f422f9dc933758322da2c44c06346f38c))
* add Phase 1-4 entries to CHANGELOG (gate modifiers, Docker profiles, Windows docs, concurrency, onboarding) ([ed65ead](https://github.com/1StepMore/AutoMedia/commit/ed65eade790cf7b91cec3d34bf21cdcde0f8eb60))
* add user-facing skill guides for pipeline, distribution, batch workflows ([be94ed5](https://github.com/1StepMore/AutoMedia/commit/be94ed5327648ab4b734574a35a06f27e31e78bd))
* adopt 7-phase AI development methodology note as official doc ([e54c401](https://github.com/1StepMore/AutoMedia/commit/e54c401349dcb731c7dac8100f85c088d53a152f))
* create AGENT_QUICKSTART.md for agent onboarding ([#42](https://github.com/1StepMore/AutoMedia/issues/42) Gap 2) ([ff038a5](https://github.com/1StepMore/AutoMedia/commit/ff038a58cc3a826b02ea1ab0f42ef785132a3b50))
* create error-code-reference.md for MCP tools ([#45](https://github.com/1StepMore/AutoMedia/issues/45) P4) ([0eb3cd8](https://github.com/1StepMore/AutoMedia/commit/0eb3cd8840341a11c4fe2e8a45413fe822e16837))
* fix stale documentation across 5 doc files ([b808acd](https://github.com/1StepMore/AutoMedia/commit/b808acdd853ca19379149e427f6134c876674af5))
* Phase 4 - Windows docs + deployment overview (tasks 15-16) ([af682be](https://github.com/1StepMore/AutoMedia/commit/af682be670c42d4905dc2ebb2be3c46ae2e1beb5))
* reconcile MCP tool and CLI command counts to code reality (59/17) ([8a54aa8](https://github.com/1StepMore/AutoMedia/commit/8a54aa8c8e6adac2cb6d0357b098c989720ceba9))
* revive ADR system as single source of truth in docs/adr/ ([acbdd20](https://github.com/1StepMore/AutoMedia/commit/acbdd20c42f0b5695314fa4a17b52c95b64f3ed4))
* update all docs/dev and docs/user for distribution features ([5fcd39f](https://github.com/1StepMore/AutoMedia/commit/5fcd39f103a9f89a88c4e1f0b7c15b58a4f714b5))
* update all documentation for platform-workflow customization features ([88e8d0c](https://github.com/1StepMore/AutoMedia/commit/88e8d0cbedb92c9ecab59d28a0bb7516d976dbdf))
* update founder expectations with status badges, Decision Layer gap ([9557aaa](https://github.com/1StepMore/AutoMedia/commit/9557aaa9dce46202629dd96eaaa8f64795679af7))
* update platform counts to reflect bilibili onboarding ([f716993](https://github.com/1StepMore/AutoMedia/commit/f71699378010e94461fc44a3a9f91dbfa5d856fe))
* update README, CHANGELOG, AGENTS.md with distribution features ([62427ab](https://github.com/1StepMore/AutoMedia/commit/62427ab7bf1362b2654b111ea513d4d1cab09ecd))
* update validation master plan for current codebase ([cb49fbf](https://github.com/1StepMore/AutoMedia/commit/cb49fbf22223625174fca6b8aca6cd2eb5740b0c))
* update validation master plan for distribution features ([ff45cbb](https://github.com/1StepMore/AutoMedia/commit/ff45cbbc47bc6f01ccb3bb9190dc9bc8fec74909))

## [1.1.0](https://github.com/1StepMore/AutoMedia/compare/automedia-v1.0.0...automedia-v1.1.0) (2026-07-18)


### Features

* **accounts:** implement PRD-4 Agent Account & Publishing Management Layer ([09bf6d0](https://github.com/1StepMore/AutoMedia/commit/09bf6d0d88e48eb4a8671a4f70371df717683a27))
* **adapters:** add 7 manual-only stub adapters + fix twitter default ([8632d48](https://github.com/1StepMore/AutoMedia/commit/8632d486ff5f8b6d360e5e8724cbef73bcb7389a))
* **adapters:** implement adapter framework with WeChat + Feishu ([9245b40](https://github.com/1StepMore/AutoMedia/commit/9245b40dc555a1f6cc2a3335785e485e4a458388))
* add default hyperframes template files ([ff39225](https://github.com/1StepMore/AutoMedia/commit/ff3922559c117489e711bea47fbd07b764a501a6))
* add project-validation skill, framework doc, and core/cron tests ([8cbdfc9](https://github.com/1StepMore/AutoMedia/commit/8cbdfc90d34a61c94048c8b50a65be59b6b22c09))
* **asset-library:** implement Asset Library with SQLite + Chroma ([67975c5](https://github.com/1StepMore/AutoMedia/commit/67975c589bb8a6b9fbf9f0370f845f191d1cf36a))
* **cli:** add automedia mcp discover command ([5095177](https://github.com/1StepMore/AutoMedia/commit/5095177a3bac4e3be3e56c6a95e5626af413f5f9))
* **cli:** add comprehensive onboarding wizard ([1415ea7](https://github.com/1StepMore/AutoMedia/commit/1415ea7291e74f294ae32313f6d594f2b0138316))
* **cli:** implement full CLI layer (9 subcommands) ([19747e3](https://github.com/1StepMore/AutoMedia/commit/19747e3e0033c20d4375a4bd6cb335db5b5557c4))
* **cli:** implement W2 CLI commands and cron jobs ([2ba3d43](https://github.com/1StepMore/AutoMedia/commit/2ba3d43e75749bacc6b998a287065a7ef4183b3a))
* **cli:** register PRD-3 CLI commands for hitl/license/sop/tenant ([c299977](https://github.com/1StepMore/AutoMedia/commit/c29997711618f33ba279ff33cad5b71f2d55080c))
* **cli:** update init command to write nested model_config.yaml ([8913254](https://github.com/1StepMore/AutoMedia/commit/89132544959367a96ae310dc9ba2cdb28c4ee207))
* close F27, F20, F37 remaining gaps + F25 doc fix ([e8be7ad](https://github.com/1StepMore/AutoMedia/commit/e8be7ad44719982ef9c9bce1dd6dcd9a963910e0))
* close F27/F18/F25 gaps + add 9 platform adapters ([127d990](https://github.com/1StepMore/AutoMedia/commit/127d9907e9cacb11277bf86a567c2c38553b404b))
* **config:** add backward-compat mapping from pipeline.image.* to engines.image.* ([22c3425](https://github.com/1StepMore/AutoMedia/commit/22c3425f8e21a91543daf69876548cfba28a9161))
* **config:** implement overrides subsystem + brand/model schemas ([553ea51](https://github.com/1StepMore/AutoMedia/commit/553ea5193b8294430ed5a617d162aa499482c560))
* **core:** add dotenv .env file loading on import ([7cf0ee3](https://github.com/1StepMore/AutoMedia/commit/7cf0ee31b3b6b48c976633d42420c153b0650f63))
* **core:** add env var priority for credential resolution ([640de45](https://github.com/1StepMore/AutoMedia/commit/640de453ff89f77a8eeecf0e1d7857980556ed20))
* **core:** add get_user_config_dir() with AUTOMEDIA_CONFIG_DIR override ([94bc244](https://github.com/1StepMore/AutoMedia/commit/94bc2442e9e3f5b479b8f7871e18811cc5fb658b))
* **core:** add project directory compatibility scanner for W1-T32 ([61f627f](https://github.com/1StepMore/AutoMedia/commit/61f627f349c4e2437b238dd9662f7ff6c9a59d3f))
* **core:** add tenacity-based LLM retry/backoff ([33bd156](https://github.com/1StepMore/AutoMedia/commit/33bd156a72b2212d3b6ea822da16daccb86ef3eb))
* **core:** implement 3-layer credential_loader ([ebe8e39](https://github.com/1StepMore/AutoMedia/commit/ebe8e39f988f97c0f7dad4507f6f4a506caf22f7))
* **core:** implement 6-layer config_loader ([c01a7f3](https://github.com/1StepMore/AutoMedia/commit/c01a7f3d90ac2489582255755a6476f677a14328))
* **core:** implement LLM client for AI text generation ([05fe64a](https://github.com/1StepMore/AutoMedia/commit/05fe64adca3f10b0f45c5d390077d770c69888ac))
* **core:** implement pool DB, doctor, failure_modes + MiniMax cleanup ([b89bbfb](https://github.com/1StepMore/AutoMedia/commit/b89bbfb79e4875efe5319db04073de355d63083a))
* **core:** implement Project.init with path safety ([d0c5c14](https://github.com/1StepMore/AutoMedia/commit/d0c5c1492231fa3f7da6beba042358d5dc5bd0ae))
* **core:** initialize automedia package skeleton + gitignore ([8b823e9](https://github.com/1StepMore/AutoMedia/commit/8b823e9c90400544228ae6657784d36f861b7038))
* **cron:** implement jobs.yaml template with 4 scheduled jobs ([4e90861](https://github.com/1StepMore/AutoMedia/commit/4e9086199fd330ea9a008a795fb0764fb5a7a8a9))
* **decision:** implement PRD-3 Decision Layer SDK ([8109fa6](https://github.com/1StepMore/AutoMedia/commit/8109fa6246577d6e7e39e2475be9229d5beefd24))
* **deploy:** add MCP systemd service template and setup docs ([1c8bd85](https://github.com/1StepMore/AutoMedia/commit/1c8bd8586b8ce7e4ee13d8f1148e4572ed835228))
* **doctor:** add Chrome headless probe, CLI warning, and config key ([eb95965](https://github.com/1StepMore/AutoMedia/commit/eb959656a21447191900754dcb0f0b6c92a8e293))
* **engines:** add engine infrastructure (registry, errors, base, factory, config) ([6501968](https://github.com/1StepMore/AutoMedia/commit/65019680cd3c17ccf4d0adad8ce410658920f4c1))
* **engines:** implement 4 concrete engines (TTS, ASR, ComfyUI, HyperFrames) ([c43f326](https://github.com/1StepMore/AutoMedia/commit/c43f326110dc661206c95c0b021136a1aa07e346))
* **gates:** add expected_vs_actual gate result field — batch 1/6 ([6de9e79](https://github.com/1StepMore/AutoMedia/commit/6de9e798421219e50ac02160e35156ac6d8f8eb9))
* **gates:** add expected_vs_actual gate result field — batch 2/6 ([7cde4a5](https://github.com/1StepMore/AutoMedia/commit/7cde4a5366af2f842d52ab9469ae236b1aa309a5))
* **gates:** add expected_vs_actual gate result field — batch 3/6 ([26f672e](https://github.com/1StepMore/AutoMedia/commit/26f672ef9e02525639a761c94cdc3f7da7a09b94))
* **gates:** add expected_vs_actual gate result field — batch 4/6 ([bae8805](https://github.com/1StepMore/AutoMedia/commit/bae8805ed4108cdec94c8f4c8f2026ef5c7f206c))
* **gates:** add expected_vs_actual gate result field — batch 5/6 ([8976960](https://github.com/1StepMore/AutoMedia/commit/89769600b5c83bd2f08b44d69bdddc769946e6b8))
* **gates:** add expected_vs_actual gate result field — batch 6/6 ([3ccb366](https://github.com/1StepMore/AutoMedia/commit/3ccb36602c0c5fd9e3fc22d5fe77f4e70be4bdf0))
* **gates:** Add LLM evaluation path to G1 humanizer (G0 pattern, regex fallback) ([44cab68](https://github.com/1StepMore/AutoMedia/commit/44cab68d2ccdc1bf3e804201d9077786bd9ebe5f))
* **gates:** add RL6 gate naming enforcement and RL7 failure_modes completeness check ([2cee120](https://github.com/1StepMore/AutoMedia/commit/2cee120d788a7b4c360a745a8b71bc1e04da30ef))
* **gates:** implement BaseGate ABC + GateRegistry ([0b17e1d](https://github.com/1StepMore/AutoMedia/commit/0b17e1de0856b1e529acb2800543753af9190609))
* **gates:** implement ContentWriterGate for LLM-based article generation ([4819e6a](https://github.com/1StepMore/AutoMedia/commit/4819e6a0e30ce3360672398208b85c5b6d039e59))
* **gates:** implement G0 fact_check gate ([8d4c187](https://github.com/1StepMore/AutoMedia/commit/8d4c187ab1d5d46219d4b3c9d9d6a4cc340037dc))
* **gates:** implement G1 humanizer gate with 9 AI pattern detectors ([e2725d4](https://github.com/1StepMore/AutoMedia/commit/e2725d4c7de8db9c24529354f488ba6332aa7650))
* **gates:** implement G2 copy_review 5-round structural review ([96f871b](https://github.com/1StepMore/AutoMedia/commit/96f871b043b6c38c5531f4863615622104b1ce8f))
* **gates:** implement G3 brand_cta zero-tolerance gate ([367a600](https://github.com/1StepMore/AutoMedia/commit/367a600e3ec643b9817e8f74bb409de1cc9979c2))
* **gates:** implement G4 wechat_checklist + G5 html_hard gates ([359ce94](https://github.com/1StepMore/AutoMedia/commit/359ce94bd3b75dc28f3e360edaa60dda76d9a100))
* **gates:** implement L1-L3 lifecycle + topic_selection gates ([ea3f2c1](https://github.com/1StepMore/AutoMedia/commit/ea3f2c13124073764703a4876be4f9c7e154bfbc))
* **gates:** implement V0-V7 video track gates (8 gates) ([40b73da](https://github.com/1StepMore/AutoMedia/commit/40b73da1b83be4368c2f3b6f3c828dfec94e4edd))
* **hitl:** implement HITL Framework with 2 presets ([f07cacb](https://github.com/1StepMore/AutoMedia/commit/f07cacb6d48e84f0ce6fd18211e2f8b522d0108d))
* **hooks:** implement GateHook Protocol with read-only observer ([dfccdba](https://github.com/1StepMore/AutoMedia/commit/dfccdbaf28dec1a5835f209551971519a5ac9846))
* **hooks:** implement MD5 tracking for pipeline artifacts ([539a554](https://github.com/1StepMore/AutoMedia/commit/539a554096c66becb45bd11a852f3a3f6a6509c3))
* **hyperframes:** pass chrome_path as HYPERFRAMES_BROWSER_PATH env var ([70d7a05](https://github.com/1StepMore/AutoMedia/commit/70d7a05617e34e02f85015364a5271a7807cf6f5))
* **infra:** Wave 1 foundation — structured output fallback, Jinja2 prompts, decision_mode deprecation, baseline ([8bbcb82](https://github.com/1StepMore/AutoMedia/commit/8bbcb82b35d5baf9b8d0180368e985268358e4fa))
* **infra:** Wave 1-2 — LLM helpers, dead code removal (tenant/license/sop/decision CLI/dependency/preflight) ([e580c8a](https://github.com/1StepMore/AutoMedia/commit/e580c8ab4760c2d2a16f99da5607c3950684df31))
* **infra:** Wave 2-3 — D0 removal, Pydantic models, enhanced prompts, test mocks ([0360184](https://github.com/1StepMore/AutoMedia/commit/0360184169356d0e8265d2593f058b0874cdb099))
* **infra:** Waves 3-4 — MCP tools wiring, decision layer deletion, artifact preservation ([9a07712](https://github.com/1StepMore/AutoMedia/commit/9a0771259028d0064de042259481538c8413fb14))
* **infra:** Waves 5-8 — G0/G2 LLM conversion, cleanup, docs, final verification ([cab2c2a](https://github.com/1StepMore/AutoMedia/commit/cab2c2a55216d4934333108d2fc3f1b548380332))
* **license:** implement open-core license system ([00e042f](https://github.com/1StepMore/AutoMedia/commit/00e042fef2f8541ee6759a020c4b1614e469a164))
* **mcp:** add 4 new LLM-driven MCP tools (18→22 tools) ([af4c200](https://github.com/1StepMore/AutoMedia/commit/af4c2009f172bd5f550fc7865618e365144bca2c))
* **mcp:** add engine_health + update_engine_config tools, dynamic tool count ([a40ace5](https://github.com/1StepMore/AutoMedia/commit/a40ace5ecca3f9d81e20a6fef374b1c4001d1f93))
* **mcp:** add non-blocking run_pipeline and get_pipeline_progress tools ([677b28d](https://github.com/1StepMore/AutoMedia/commit/677b28d4ed2188a79638d1c612dec8179f1a6144))
* **mcp:** Add Pattern-A mode alongside 4 MCP tools (pattern='a'|'b') ([73abbb5](https://github.com/1StepMore/AutoMedia/commit/73abbb56b31030059d42a14b77865aedf76940e0))
* **mcp:** add search_assets, get_cron_health, test_cron_schedule tools ([b4a1261](https://github.com/1StepMore/AutoMedia/commit/b4a12614c243cd9b9857e5d2d4568fc856989f33))
* **mcp:** add server_types.py and mcp_error.py foundation ([28f0636](https://github.com/1StepMore/AutoMedia/commit/28f06362f117c0c2144b1b46b9f310f6fb6ccbc5))
* **mcp:** enhance register_platform_adapter stub with validation and docs ([9454310](https://github.com/1StepMore/AutoMedia/commit/9454310d97a804e537673d45f5afe5540cabafd1))
* **mcp:** implement MCP server with 8 tools + path allowlist ([fcea85d](https://github.com/1StepMore/AutoMedia/commit/fcea85d4add3279fcb4191553722fe24930cf065))
* **mcp:** pipeline control flags and retry metadata in GateEngine ([4594453](https://github.com/1StepMore/AutoMedia/commit/4594453bb322b8df6a0e271f5e473a178cb54663))
* **mcp:** pipeline control MCP tools and mcp_help introspection tool ([d8264ba](https://github.com/1StepMore/AutoMedia/commit/d8264bada2d5284ccfab37588a3fe788384be8d6))
* **mcp:** type constraints, structured errors, and E501 fixes on tools/accounts ([3f1750c](https://github.com/1StepMore/AutoMedia/commit/3f1750c071c23515dcf4f2f729a7fadbdde95f46))
* **omni:** implement PRD-2 Omni triad adapter subsystem ([12f3473](https://github.com/1StepMore/AutoMedia/commit/12f34739ea47354b33dc7185569a887a8e58d1ea))
* **pipeline:** Add LLM-generated detailed image prompts for ComfyUI ([e09390a](https://github.com/1StepMore/AutoMedia/commit/e09390a48865be1599ded324d8d35a77c5bc3c14))
* **pipeline:** add video production step in runner.py + full engine test suite (82 tests) ([a1b68ec](https://github.com/1StepMore/AutoMedia/commit/a1b68ec0e69210f0df764b4e46052d93a399ba82))
* **pipeline:** implement audio pipeline (edge-tts TTS + Whisper ASR) ([fb75291](https://github.com/1StepMore/AutoMedia/commit/fb75291b2ee6de58a23d739d3fa70c3588eb2616))
* **pipeline:** implement image pipeline (ComfyUI + PIL + Vision QA deg) ([a01036f](https://github.com/1StepMore/AutoMedia/commit/a01036f7c7bdbb74e7f30debec49b74ed0cee291))
* **pipelines:** add pipeline progress tracking with GateProgressEvent ([59aac4b](https://github.com/1StepMore/AutoMedia/commit/59aac4b7ae022a2d092ad9a10593b62e2c240c59))
* **pipelines:** implement GateEngine + run_full_pipeline runner ([01439f4](https://github.com/1StepMore/AutoMedia/commit/01439f407f71076316a3c3852be8e6b36a9b6f8d))
* **pool:** Add LLM semantic scoring alongside keyword correlation ([6d5879b](https://github.com/1StepMore/AutoMedia/commit/6d5879b00658424e392078aba462991a07d50ef1))
* **pool:** implement collector, scorer, dedup subsystems ([709e221](https://github.com/1StepMore/AutoMedia/commit/709e221984238aa70e42f6abd2269f93a53b5592))
* provision default hyperframes project in engine ([7a22f45](https://github.com/1StepMore/AutoMedia/commit/7a22f45f2773edea8bf3220762a1aedeb9004074))
* **sop:** implement SOP Runner with Jinja2 templates ([bdff39d](https://github.com/1StepMore/AutoMedia/commit/bdff39d4f2c20acf8cd28224dddf0c256b7aa61d))
* **tenant:** implement multi-tenant core subsystem ([043912f](https://github.com/1StepMore/AutoMedia/commit/043912faed2af8ac34ce0473ef9f27a9d6cff748))
* **test:** implement E2E test suite + 8 Red Line enforcement ([397635d](https://github.com/1StepMore/AutoMedia/commit/397635d556f5acce05bdc95d6f4d93cafcb6a471))


### Bug Fixes

* 3 real bugs found by real E2E workflow test ([0da4285](https://github.com/1StepMore/AutoMedia/commit/0da42857b4f82fea234850aa086825cf759cddce))
* 3 test isolation issues ([#27](https://github.com/1StepMore/AutoMedia/issues/27), [#28](https://github.com/1StepMore/AutoMedia/issues/28), [#29](https://github.com/1StepMore/AutoMedia/issues/29)) ([85c7087](https://github.com/1StepMore/AutoMedia/commit/85c70879e95723c9c471a1042a674724f9b47078))
* add continue-on-error to pip-audit & trivy (pre-existing dependency/infra issues) ([962d24c](https://github.com/1StepMore/AutoMedia/commit/962d24cfacf5e13da023fc30ceb63764bbaa9c88))
* **changelog:** register_omni_adapter → register_platform_adapter ([139c3da](https://github.com/1StepMore/AutoMedia/commit/139c3dacbfd7eafcd999d876133a0b0293274717))
* **ci:** add dev extras group with test dependencies (openai, mcp, cryptography) ([088086f](https://github.com/1StepMore/AutoMedia/commit/088086fe31d624777323c459a580b9b48ec8a024))
* **ci:** add missing build.py module with 4 build-mode decision agents ([ed98b17](https://github.com/1StepMore/AutoMedia/commit/ed98b17d98b4e31bb849eeee7b30c52a1f2fac21))
* **ci:** add missing Pillow dependency to fix CI import error ([1e15344](https://github.com/1StepMore/AutoMedia/commit/1e15344ab4eab330176f974d7901a815d00ee175))
* **ci:** align build.py agent implementations with E2E test expectations ([0333532](https://github.com/1StepMore/AutoMedia/commit/03335328cc1fbaffdabc0b2bc0719c887b80c19c))
* **ci:** align build.py agents with unit test expectations for fields, metadata, phase ([9f62e9d](https://github.com/1StepMore/AutoMedia/commit/9f62e9d62f7931bd0d44eeb7bb666f7ebc6b76b4))
* **ci:** disable rich ANSI color in CliRunner for test_omni_flag_in_help ([0a07b1b](https://github.com/1StepMore/AutoMedia/commit/0a07b1bb16cb75d00e8cc0d7b109b3673d563bf5))
* **ci:** fix mypy invalid --exit-zero flag and gitleaks shallow clone ([f84fcf1](https://github.com/1StepMore/AutoMedia/commit/f84fcf1061eab2f3669a007ab1cf07ef51af82cd))
* **ci:** guard ol_mcp import with ImportError for graceful degradation ([2adbc9b](https://github.com/1StepMore/AutoMedia/commit/2adbc9b250a55ed72ef10ee00858b76e46ea08db))
* **ci:** handle ImportError before FileNotFoundError for ol_mcp graceful degradation ([b8b042d](https://github.com/1StepMore/AutoMedia/commit/b8b042d51bf57cbe28541523a7c15313021d1eeb))
* **ci:** replace typing.override with typing_extensions.override for Python 3.11 compat ([110eb1b](https://github.com/1StepMore/AutoMedia/commit/110eb1b6bbd584024d496d66d1a085ba31707fdb))
* **ci:** strip ANSI codes from CliRunner output in test assertions ([f71aa59](https://github.com/1StepMore/AutoMedia/commit/f71aa5986185ecbe264df61300e08f57e5015024))
* **ci:** track dependency-graph.yaml in git (was excluded by .gitignore) ([3b80ff1](https://github.com/1StepMore/AutoMedia/commit/3b80ff1c2045c065c1fb145850a2032b60764da3))
* clean up .gitignore, git-tracked artifacts, and systemd config ([ebb9ba1](https://github.com/1StepMore/AutoMedia/commit/ebb9ba1425851bed369bb46a2f095784716d9fb4))
* **cli:** add retry kwargs to CLIPipelineProgress to prevent TypeError on quality retry ([#32](https://github.com/1StepMore/AutoMedia/issues/32)) ([15461b3](https://github.com/1StepMore/AutoMedia/commit/15461b322e45630b2742e61037aaba97bf5dd245))
* **cli:** fix typer._click import crash for typer&lt;0.12 ([472fac9](https://github.com/1StepMore/AutoMedia/commit/472fac9451ef058add362dfe3c0df1cb10d69108))
* **cli:** resolve 8 ruff lint errors across CLI commands ([34e2bc2](https://github.com/1StepMore/AutoMedia/commit/34e2bc286d0842d1b41ae266c6594df8273bdaf2))
* **cli:** validate empty string for --brand CLI option ([#33](https://github.com/1StepMore/AutoMedia/issues/33)) ([55ded78](https://github.com/1StepMore/AutoMedia/commit/55ded783ecbb993587479e0af70fd00d7ab9e22a))
* core quality improvements across all modules ([2189515](https://github.com/1StepMore/AutoMedia/commit/21895159918bac8d79497419a50291fe0eb06f37))
* **core:** fix env-to-config LLM key mapping and numeric type conversion ([409f283](https://github.com/1StepMore/AutoMedia/commit/409f28357a38799b8360b4340b143733ba7617cd))
* **deps:** add httpx as explicit dependency ([d35e119](https://github.com/1StepMore/AutoMedia/commit/d35e1198c17a14be695913b113b7db3ca808079a))
* **deps:** add missing click dependency, lazy-import httpx in oauth2 ([c0f043d](https://github.com/1StepMore/AutoMedia/commit/c0f043d8db40bfb4569adc7fc52bc2c683bc4fd7))
* **engines:** generate valid ComfyUI node-graph workflow instead of metadata dict ([b5054f1](https://github.com/1StepMore/AutoMedia/commit/b5054f148334717e750b1a518b7234b660abd8f1))
* fix project directory numbering — 03_subtitle→04_subtitle, 04_review→05_review, 05_publish→06_publish ([418e068](https://github.com/1StepMore/AutoMedia/commit/418e06850d3f08d3a0a885a0e31df72647d83cc9))
* **gates:** Change G2 enable_llm default to True (match G0) ([f2c5756](https://github.com/1StepMore/AutoMedia/commit/f2c5756508de0652871fc05c04b3e104f8e1dfba))
* **gates:** guard G3 brand_cta against None brand_profile crash ([#34](https://github.com/1StepMore/AutoMedia/issues/34)) ([ecd5849](https://github.com/1StepMore/AutoMedia/commit/ecd584991957de79b0068011dca7e85ce3c657f2))
* integrate D0 Gate, R9 status, force-provenance, pool migration ([c197e9f](https://github.com/1StepMore/AutoMedia/commit/c197e9f333f5dc190b469b7f75106359088ee437))
* **mcp:** add development paths to allowlist ([cabb524](https://github.com/1StepMore/AutoMedia/commit/cabb5247327d5e29a392b5488a1a682c715656c4))
* **mcp:** Add error handling to 2 tools + add pool_add_topic + publish_content tools ([33e1a4c](https://github.com/1StepMore/AutoMedia/commit/33e1a4c2bb6c5eb4b428801e196ef94ba2f5d7e4))
* **mcp:** clarify research_topics TAVILY dependency; feat(docs): native skill copies per agent ([938e16b](https://github.com/1StepMore/AutoMedia/commit/938e16bd72d7e79d09b1d06bdd25c79af5e89fae))
* **mcp:** migrate last old-format error, structure mcp_help with parameters, refresh docstrings ([7b998bb](https://github.com/1StepMore/AutoMedia/commit/7b998bb5b6f7b1a797f78f12f44927fecfe8198b))
* pre-existing test failures — GateRegistry isolation, E2E marker, name conflicts ([26ec2e7](https://github.com/1StepMore/AutoMedia/commit/26ec2e7f4c5fb9d9946b854294a79389ac7c4aad))
* remove dead loop in collector.py (leftover from prior refactor) ([620d857](https://github.com/1StepMore/AutoMedia/commit/620d857e7f9aaf99902908dde2e8c3b5b1998cd2))
* remove pip-audit --fail-on flag (removed in v2.10+), fix 13 mypy errors ([ec6cc8b](https://github.com/1StepMore/AutoMedia/commit/ec6cc8b457298aa8a3d237e566c6d6cc774aa2bb))
* replace assert with cast to fix ruff S101 ([cefb6f3](https://github.com/1StepMore/AutoMedia/commit/cefb6f3d38a93f64e9ff4a3bff6e1ee90bb16a65))
* resolve CI failures across lint, security scan, checkov, and docker build ([e38ac16](https://github.com/1StepMore/AutoMedia/commit/e38ac16518378930f8bf51f82e73eba86e3d1db9))
* resolve CI failures and bump to v1.0.1 ([3035c64](https://github.com/1StepMore/AutoMedia/commit/3035c64983d602accc8d1998e70dbdc889400cea))
* resolve G82 test conflict and connect research_topics to Tavily ([2e3a577](https://github.com/1StepMore/AutoMedia/commit/2e3a5775db4425c18f7bdf3964070569dd3a64a7))
* resolve mypy syntax error in gate_engine.py ([98cbd85](https://github.com/1StepMore/AutoMedia/commit/98cbd859ce92107a5f25352598ed4731b93d6836))
* resolve ruff import-ordering error and remove duplicate MIT License classifier ([86eeba8](https://github.com/1StepMore/AutoMedia/commit/86eeba8ead18e1bd2edb3c65ad298521ad967a5c))
* **security:** add _require_allowed() check to publish_content MCP tool ([52f2812](https://github.com/1StepMore/AutoMedia/commit/52f2812a34c54307da7322b5c71f9155d45b32ab))
* swap isinstance(threading.Lock) for behavioral check - Lock is a factory fn, not a class ([db1edc6](https://github.com/1StepMore/AutoMedia/commit/db1edc645d835493e7ef9f84435b5af2bbde5282))
* **tests:** remove broken image_pipeline tests tied to legacy PIL fallback ([98f5223](https://github.com/1StepMore/AutoMedia/commit/98f5223b7f64b5cee38bfcb08bba85407b4ce3f3))
* **tests:** resolve 20 _USER_CFG_DIR test failures — use sys.modules to bypass init_cmd name shadowing ([89baeb1](https://github.com/1StepMore/AutoMedia/commit/89baeb10018c7f8b912f75f05691bdef89a660ed))
* **tests:** resolve gate name collisions between test gate files ([#31](https://github.com/1StepMore/AutoMedia/issues/31)) ([df22df2](https://github.com/1StepMore/AutoMedia/commit/df22df23cc9f3d4a720931d9a66634fe15235dbc))
* **tests:** update gate and smoke tests for engine abstraction compat ([b85d0df](https://github.com/1StepMore/AutoMedia/commit/b85d0df7fe61a318b93f1dd2071cc09a55027b7d))
* update MCP tool count from 33 to 41 in server.py ([07f6950](https://github.com/1StepMore/AutoMedia/commit/07f69502b8a36ea7d011f8d8330948af42309450))
* **verification:** address Final Verification Wave findings ([184750d](https://github.com/1StepMore/AutoMedia/commit/184750d0506e3acb45921cd553207edc6dc71f47))


### Documentation

* add agent-orientation analysis — comprehensive codebase diagnosis and refactoring roadmap ([50f0817](https://github.com/1StepMore/AutoMedia/commit/50f081719064a1756550b3dea33fa79df65ca8b1))
* add CODE_OF_CONDUCT and convert CHANGELOG to English ([ef7c0aa](https://github.com/1StepMore/AutoMedia/commit/ef7c0aaec7435cf700dd49c05f11855ff7cd72b2))
* add full documentation set (11 files) ([1ba61b9](https://github.com/1StepMore/AutoMedia/commit/1ba61b9f857e95885b7e4eb642a181419fcefd1a))
* add PRD-2 and PRD-3 documentation ([20385fb](https://github.com/1StepMore/AutoMedia/commit/20385fb2bc862fd452c7af8f747032e36b89fe9d))
* archive agent-orientation-analysis, sync 8 dev docs with founder-expectations ([dad7b73](https://github.com/1StepMore/AutoMedia/commit/dad7b73c0f53bd36980c780adcad6255f3d98996))
* fix documentation errors across README, AGENTS.md, and docs/ ([838db1f](https://github.com/1StepMore/AutoMedia/commit/838db1f60166daa92f1a6657ae4febeeb119e74c))
* fix mkdocs.yml broken navigation entries (remove 4 non-existent file refs) ([6723641](https://github.com/1StepMore/AutoMedia/commit/6723641e4c6a1a1b8c9bed60a6dc52dc3d2e792f))
* fix outdated sections in coverage-gaps.md and decision-layer.md, add project-audit.md with engine abstraction design ([1233db1](https://github.com/1StepMore/AutoMedia/commit/1233db17a03dc92ec83e574a2c335442ba652973))
* improve docstring coverage to 100% module-level, 93.2% function-level ([622e3e1](https://github.com/1StepMore/AutoMedia/commit/622e3e16620a4cb08004fe6d24987be1fd02cead))
* pre-release doc freshness sweep ([f10d610](https://github.com/1StepMore/AutoMedia/commit/f10d6106862dfdfd6bb3860ad401239d55a8ae34))
* remove stale AGENTS.md references to removed modules (tenant/license/sop/decision) ([42906fa](https://github.com/1StepMore/AutoMedia/commit/42906fa02524e26f07a76340a957b9c0a0791e31))
* restructure documentation and update founder-expectations.md with D3 agent-oriented review ([a1d8d02](https://github.com/1StepMore/AutoMedia/commit/a1d8d025f8a55217b348ca060ade013e01633d00))
* restructure README to Docker-first, update AGENTS.md with agent-readiness improvements ([f578ef1](https://github.com/1StepMore/AutoMedia/commit/f578ef185976f6ae7e2e518d58bffe0e2c137ad0))
* sync with MCP changes — tool count 33→41, mode tables 4→8, skill policy, error format ([a8ded3d](https://github.com/1StepMore/AutoMedia/commit/a8ded3dd6d86770eba318b44e35a22ff772df365))
* translate Chinese documentation to English across 19 files ([7e74755](https://github.com/1StepMore/AutoMedia/commit/7e747557abfd231240068ab4b7746bcb2043f6d0))
* update CHANGELOG, README, AGENTS.md, and docs for PRD-4 accounts subsystem ([3a79418](https://github.com/1StepMore/AutoMedia/commit/3a79418e2b749b786a969c9753b9ee0b83af4472))
* update CHANGELOG, README, CLI reference, API reference ([0bd9acc](https://github.com/1StepMore/AutoMedia/commit/0bd9accb09b167403a7074b2fc344fabfbedfa48))
* update Documentation Index to reflect English-translated docs ([a2b0582](https://github.com/1StepMore/AutoMedia/commit/a2b05823516c469cafe455b838c06b0e805e66e3))
* update pip install references in docs/ ([22cee12](https://github.com/1StepMore/AutoMedia/commit/22cee1222668d8d4a27dbcb1250501970b712d40))
* update priority matrix - F37/F42 resolved, F42 search_assets implemented ([6b78fe6](https://github.com/1StepMore/AutoMedia/commit/6b78fe6be6ca0bcaf8e4d5bdbcda610b16b456c1))
* update PyPI project name in publish workflow comments ([f8d0d20](https://github.com/1StepMore/AutoMedia/commit/f8d0d20c5defdf5627ae360ff265f8bd10920b1c))
* update README and AGENTS.md with publish-ready links and counts ([c3773f9](https://github.com/1StepMore/AutoMedia/commit/c3773f9112311ab37fc90ae571c9bf9a88ba4cb1))

## [1.0.0] - 2026-07-07

### Added

#### Core Library

- **Three-Layer Entry Points**: Python SDK (`from automedia import run_full_pipeline`), CLI (`automedia`), MCP Server (`python -m automedia.mcp.server`) three ways to invoke the pipeline
- **Configuration System**: Six-layer priority config loading (`config_loader.py`), supports built-in defaults, project-level, user-level, overrides, environment variables
- **Project Management**: `Project.init()` creates standard directory structure, automatic slugify and safe path validation
- **Credential Management**: Four-layer credential loading (`credential_loader.py`): environment variables > keyring > oscreds.yaml > credentials.yaml
- **Health Checks**: `Doctor` class checks python/bun/ffmpeg/whisper/edge-tts/comfyui/chrome dependencies

#### Pipeline Orchestration

- **GateEngine**: Sequential Gate execution engine, supports "stop" and "rewrite" failure modes
- **`run_full_pipeline()`**: Complete pipeline execution function, supports mode/resume_from/config_dir/tenant_id parameters
- **Four Run Modes**: auto (full pipeline), text_only (copy only), video_only (video only), qa_only (QA only)

#### Gate System

- **BaseGate** abstract base class, auto-registers to `GateRegistry`
- **Copy Gates (G0-G5)**: Fact check, Humanizer (de-AI-ify), copy review, brand CTA, WeChat checks, HTML hard gate
- **Video Gates (V0-V7)**: Lint, Vision QA, Pre-Send Whisper, content semantic, TTS brand asset, MP3 vs SRT, subtitle render, six-step hard gate
- **Lifecycle Gates (L1-L3)**: Publish log schema, archive validation, platform integrity
- **Failure Mode Knowledge Base**: `failure_modes.py` records common failure reasons and fix steps for each Gate

#### Hook System

- **GateHook Protocol**: Readonly observer pattern, three methods: `before_gate`, `after_gate`, `on_gate_failed`
- **MD5 Tracking**: `md5_tracker.py` records and verifies MD5 hashes for each Gate's output (Red Line 7)

#### CLI

- `automedia run`: Execute pipeline, supports --mode, --resume-from, --timeout
- `automedia pool`: Topic pool management (list/add/prune/attach-brief)
- `automedia projects`: Project listing and details (list/get/get-assets)
- `automedia archive`: Project archive (Red Line 8 enforced)
- `automedia adapter`: Platform adapter management (list/create)
- `automedia cron`: Scheduled task execution and health check (run/check-health)
- `automedia init`: Interactive/minimal config initialization
- `automedia doctor`: Dependency and environment health check
- `automedia omni`: Omni Triad operations (extract/translate/convert)
- `automedia hitl`: Human-in-the-loop review flow (config/preset)
- `automedia license`: License management (check/features)
- `automedia sop`: SOP flow execution (generate)
- `automedia tenant`: Multi-tenant management (create/list/delete/invite/members/audit-log)
- `automedia solution`: Decision layer solutions (next-node/approve-node/complete-node/preflight-check/validate-artifact)
- `automedia onboard`: Guided configuration wizard (list)

Total 15 top-level commands, 50+ subcommands.

#### MCP Server

- 13 MCP tools: select_topic, run_pipeline, get_pipeline_progress, get_pipeline_status, list_projects, get_project_assets, archive_project, list_topic_pool, register_platform_adapter, extract_brief, localize_content, localize_output, format_output
- Path allowlist security mechanism
- stdio transport, compatible with Claude Desktop / OpenCode / Cline / Codex CLI / Hermes Agent

#### Adapter System

- **BasePlatformAdapter**: Abstract base class defining publish/validate/platform_name
- **AdapterRegistry**: Global singleton registry, supports register/get/list/clear
- **Template Generation**: `automedia adapter create` generates adapter template code

#### Topic Pool

- **PoolDB**: SQLite topic pool CRUD, supports schema creation and migration
- **Scoring and Dedup**: Basic scorer and deduplication logic

#### Tech Stack

- Python 3.11+
- Typer (CLI)
- Pydantic 2.x (data models)
- PyYAML (configuration)
- MCP official Python SDK (MCP Server)
- SQLite3 (topic pool)

#### Documentation

- **Developer Guide** (`docs/dev/developer-guide.md`)
- **API Reference** (`docs/user/api-reference.md`)
- **CLI Reference** (`docs/user/cli-reference.md`)
- **MCP Setup Guide** (`docs/user/mcp-setup.md`)
- **Runbook**: Gate failure modes / Cron debugging / API pitfalls / Production workflow

### Changed

- Hermes Agent v0.17 coupling fully decoupled, all 20 coupling points resolved (17 resolved, 3 isolated)
- `skill_view(name='...')` to pure Python class + typer CLI
- `execute_code` sandbox to pure Python execution
- Hermes cron to external crond + `automedia cron run`
- `~/.hermes/` to `~/.automedia/` config directory
- OpenCode Go binding to swappable provider (OpenAI/Anthropic)
- Brand hardcoding to brand-profile.yaml configuration
- MiniMax API dependency completely removed

### Removed

- Hermes Agent runtime dependency
- `sys.path.insert` hack
- All user home directory and workspace hardcoded paths removed
- `hermes.*` runtime API calls
- Hermes proprietary log format and cron jobs.json

### Security

- Path safety: `sanitize_path()` rejects path traversal (`..`, `~`, `//`)
- Archive red line: agents must not archive, only user `--force` can bypass
- MCP path allowlist
- Credentials are not written to config files, loaded via environment variables or keyring
- tenant_id field reserved (multi-tenant foundation)
