"""``runner._produce_media_assets`` 的行为锁定（健康度 P0-1 接线）。

中文说明：V0–V7 校验的是媒体产物，而产物必须在**第一个 V 门之前**产出。
本文件用假引擎/假外部命令锁定三段语义：

* **无内容 / 无命令 ⇒ 一个键都不写**（V 门据此报 ``skipped``，而非拿假数据通过）；
* **链路完整 ⇒ 写出 V2/V5/V7 的输入键**（V 门不再跳过，改为真实判定）；
* **幂等** ⇒ 重复调用只产出一次。

真实外部命令（edge-tts / whisper / ffmpeg）在本机不存在，因此"真实产出"
不可在此验证——产出的**正确性**由这里对文件与上下文的断言锁定。
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any, ClassVar
from unittest.mock import MagicMock, patch

import pytest

from automedia.core.md5_tracker import compute_md5
from automedia.engines.errors import EngineExecutionError, EngineUnavailableError
from automedia.gates._context import GateContext
from automedia.gates._result import missing_input_result
from automedia.pipelines.runner import _media_narration_text, _produce_media_assets

_AUDIO_PATH = "automedia.pipelines.audio_pipeline.AudioPipeline"
_IMAGE_PATH = "automedia.pipelines.image_pipeline.ImagePipeline"
_ENGINE_PATH = "automedia.engines.resolve_engine"
_AUDIO_ENGINE_PATH = "automedia.pipelines.audio_pipeline.resolve_engine_chain"
_WHICH_PATH = "shutil.which"
_SMOKE_PATH = "automedia.pipelines.runner._cli_smoke_probe"
_RUNNER_SUBPROCESS_RUN = "automedia.pipelines.runner.subprocess.run"


@pytest.fixture(autouse=True)
def _no_machine_azure_credentials(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> Iterator[None]:
    """把本机真实 Azure 凭据挡在门外（#630）。

    开发机的 ``~/.automedia/.env`` 可能带着真实 ``AUTOMEDIA_AZURE_SPEECH_KEY``
    overlay——azure-tts 引擎据此 ``check_available`` 返回 True，"工具全缺失"
    的语义就会因环境而异。本模块锁定的是裸机行为，统一指向空的 .env。
    """
    from automedia.core.env_overlay import reset_dotenv_overlay_cache
    from automedia.engines.implementations.tts_azure import (
        SPEECH_KEY_ENV,
        SPEECH_REGION_ENV,
    )

    monkeypatch.delenv(SPEECH_KEY_ENV, raising=False)
    monkeypatch.delenv(SPEECH_REGION_ENV, raising=False)
    monkeypatch.setenv("AUTOMEDIA_DOTENV_PATH", str(tmp_path / "empty.env"))
    reset_dotenv_overlay_cache()
    yield
    reset_dotenv_overlay_cache()


class _FakeAudioPipeline:
    """最小 TTS/ASR/SRT 替身：在磁盘上留下真实文件。"""

    instances: ClassVar[list[_FakeAudioPipeline]] = []

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self.config = config
        # #472 起 AudioPipeline 在每次合成后登记 voice 参数——替身同构。
        self.last_voice_params = {"voice_id": "zh-CN-YunxiNeural", "rate": 0.0, "pitch": 0.0}
        _FakeAudioPipeline.instances.append(self)

    def generate_tts(self, text: str, voice: str = "", output_path: str = "") -> str:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"fake-mp3")
        return os.path.abspath(output_path)

    def transcribe_audio(self, audio_path: str, language: str = "zh") -> dict[str, Any]:
        return {"text": "hello world", "segments": [{"start": 0.0, "end": 1.0, "text": "hello"}]}

    def generate_srt(self, transcription: dict[str, Any], output_path: str) -> str:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("1\n00:00:00,000 --> 00:00:01,000\nhello\n", encoding="utf-8")
        return os.path.abspath(output_path)

    def generate_srt_from_script(self, script: str, total_duration: float, output_path: str) -> str:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        body = " ".join(script.split()) or "script"
        path.write_text(f"1\n00:00:00,000 --> 00:00:01,000\n{body}\n", encoding="utf-8")
        return os.path.abspath(output_path)

    def generate_srt_from_scenes(self, scenes: list[dict[str, Any]], output_path: str) -> str:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        lines: list[str] = []
        for i, scene in enumerate(scenes, start=1):
            lines.append(f"{i}\n00:00:0{i - 1},000 --> 00:00:0{i},000\n{scene.get('text', '')}\n")
        path.write_text("\n".join(lines), encoding="utf-8")
        return os.path.abspath(output_path)


class _FakeImagePipeline:
    """最小图片替身：写出一张假帧。"""

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self.config = config

    def generate_fallback_frame(self, topic: str, project_dir: str) -> str:
        path = Path(project_dir) / "02_images" / "fallback" / "fallback_frame.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"fake-png")
        return str(path)

    def generate_scene_image(
        self,
        scene_text: str,
        width: int,
        height: int,
        output_path: str,
        **kwargs: Any,
    ) -> str:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"fake-scene")
        return str(path)

    def render_text_panel(
        self,
        text: str,
        width: int,
        height: int,
        output_path: str,
        **kwargs: Any,
    ) -> str:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"fake-panel")
        return str(path)


class _FakeVideoEngine:
    """最小视频引擎替身：写出一个假 mp4。"""

    def render(self, assets: dict[str, Any], output_path: str) -> str:
        assert assets.get("images") and assets.get("audio"), "render 需要图片与音频"
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"fake-mp4")
        return os.path.abspath(output_path)


class _FakeTTSEngine:
    """引擎替身：``check_available`` 为真，``synthesize`` 写真实文件。"""

    def check_available(self) -> tuple[bool, str]:
        return True, "fake tts available"

    def synthesize(self, text: str, voice: str = "", output_path: str = "") -> str:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"fake-mp3")
        return os.path.abspath(output_path)


class _FakeASREngine:
    """引擎替身：``check_available`` 为真，``transcribe`` 返回可控文本。"""

    def __init__(self, text: str = "hello world") -> None:
        self._text = text

    def check_available(self) -> tuple[bool, str]:
        return True, "fake asr available"

    def transcribe(self, audio_path: str, language: str | None = None) -> dict[str, Any]:
        if not self._text:
            return {"text": "", "segments": []}
        return {
            "text": self._text,
            "segments": [{"start": 0.0, "end": 1.0, "text": self._text}],
        }


def _fake_engine_resolver(asr_text: str = "hello world") -> Any:
    """按模态返回假引擎；``tts``/``asr`` 都可用，覆盖"无 CLI 有引擎"。"""

    def _resolve(modality: str, config: dict[str, Any] | None = None) -> Any:
        engines: dict[str, Any] = {
            "tts": _FakeTTSEngine(),
            "asr": _FakeASREngine(asr_text),
        }
        return engines[modality]

    return _resolve


def _fake_engine_chain_resolver(asr_text: str = "hello world") -> Any:
    """Chain-shaped wrapper: the pipelines resolve a list, the runner a single engine."""

    single = _fake_engine_resolver(asr_text)

    def _resolve_chain(modality: str, config: dict[str, Any] | None = None) -> Any:
        return [single(modality, config)]

    return _resolve_chain


def _video_context(tmp_path: Path, *, content: str = "real content") -> GateContext:
    """构造一个 video 模式的上下文。"""
    return GateContext(
        topic="t",
        brand="b",
        mode="video_only",
        project_dir=str(tmp_path),
        content=content,
    )


@pytest.fixture(autouse=True)
def _reset_fake_instances() -> None:
    """每个用例前清空替身实例记录。"""
    _FakeAudioPipeline.instances.clear()


class TestNarrationText:
    """内容来源优先级：CW 产出 → 源材料 → 空。"""

    def test_uses_content_when_present(self) -> None:
        assert _media_narration_text(_video_context(Path("."), content="body")) == "body"

    def test_placeholder_falls_back_to_source_material(self) -> None:
        """``video_only`` 的占位符不能当旁白，改用 ``source_content``。"""
        ctx = _video_context(Path("."), content="[content skipped in video_only mode]")
        ctx["source_content"] = "source body"
        assert _media_narration_text(ctx) == "source body"

    def test_empty_when_nothing_available(self) -> None:
        ctx = _video_context(Path("."), content="[content skipped in video_only mode]")
        assert _media_narration_text(ctx) == ""

    def test_markdown_headings_are_not_narrated(self) -> None:
        """标题是分节标记，不是口播内容（念出来就是"抖音短视频脚本冒号…"）。"""
        script = "## 抖音短视频脚本\n\n### 黄金开头\n\n三个人管六个账号。\n\n- 先定选题池"
        ctx = _video_context(Path("."), content=script)
        narration = _media_narration_text(ctx)
        assert "抖音短视频脚本" not in narration
        assert "黄金开头" not in narration
        assert narration == "三个人管六个账号。\n先定选题池"

    def test_only_headings_means_nothing_to_narrate(self) -> None:
        ctx = _video_context(Path("."), content="## 只有标题\n\n### 还是标题")
        assert _media_narration_text(ctx) == ""

    def test_storyboard_with_copy_appendix_narrates_spoken_lines_once(self) -> None:
        """#836：口播附录是整段复读，旁白不能念两遍，也不能带镜头规格。"""
        script = (
            "**时长**：约 45 秒｜竖屏 9:16\n\n"
            "## 镜头 1｜0:00-0:03 开场\n"
            "**口播**：第一句。\n"
            "[画面：手机怼脸]\n"
            "[切]\n\n"
            "## 镜头 2｜0:03-0:09\n"
            "**口播**：第二句。\n"
            "[音效：叮]\n\n"
            "---\n\n"
            "**口播文案**（可复制）：\n"
            "第一句。第二句。\n"
        )
        narration = _media_narration_text(_video_context(Path("."), content=script))
        assert narration == "第一句。\n第二句。"
        assert "竖屏 9:16" not in narration
        assert "口播文案" not in narration
        assert narration.count("第一句。") == 1


class TestNothingProducedPaths:
    """缺内容或缺命令 ⇒ 不写任何 V 门输入键（诚实跳过）。"""

    def test_no_content_writes_nothing(self, tmp_path: Path) -> None:
        ctx = _video_context(tmp_path, content="[content skipped in video_only mode]")
        _produce_media_assets(ctx)

        assert ctx.was_written("audio_path") is False
        assert ctx.was_written("video_path") is False
        assert ctx.was_written("required_files") is False
        # 且 V 门确实会跳过
        assert missing_input_result("V2", ctx, ("transcription",)) is not None
        # 且零产物的原因被登记，gate-report 据此显式呈现（issue #342）
        notes = ctx.get("_media_stage_notes")
        assert isinstance(notes, list) and notes[0]["event"] == "no_content"

    def test_missing_tools_writes_nothing(self, tmp_path: Path) -> None:
        ctx = _video_context(tmp_path)
        with patch(_WHICH_PATH, return_value=None):
            _produce_media_assets(ctx)

        assert ctx.was_written("audio_path") is False
        assert ctx.was_written("required_files") is False
        assert missing_input_result("V5", ctx, ("whisper_text", "srt_text")) is not None
        notes = ctx.get("_media_stage_notes")
        assert isinstance(notes, list) and notes[0]["event"] == "tools_missing"
        assert notes[0]["missing"] == ["edge-tts", "whisper"]


class TestFullChain:
    """链路完整 ⇒ 写出 V2/V5/V7 的输入键，且 V 门不再跳过。"""

    def _run(self, tmp_path: Path) -> GateContext:
        ctx = _video_context(tmp_path)
        with (
            patch(_WHICH_PATH, return_value="/usr/bin/fake"),
            patch(_SMOKE_PATH, return_value=True),
            patch(_AUDIO_PATH, _FakeAudioPipeline),
            patch(_IMAGE_PATH, _FakeImagePipeline),
            patch(_ENGINE_PATH, return_value=_FakeVideoEngine()),
        ):
            _produce_media_assets(ctx)
        return ctx

    def test_audio_and_video_paths_written(self, tmp_path: Path) -> None:
        ctx = self._run(tmp_path)

        assert os.path.isfile(str(ctx.get("audio_path")))
        assert os.path.isfile(str(ctx.get("subtitles_path")))
        assert os.path.isfile(str(ctx.get("video_path")))

    def test_gate_inputs_written(self, tmp_path: Path) -> None:
        ctx = self._run(tmp_path)

        assert ctx.get("transcription") == "hello world"
        assert ctx.get("whisper_text") == "hello world"
        assert ctx.get("srt_text")
        assert ctx.was_written("audio_path") is True

    def test_v2_v5_v7_no_longer_skipped(self, tmp_path: Path) -> None:
        """这三门所需的键全部产出 ⇒ ``missing_input_result`` 返回 ``None``。"""
        ctx = self._run(tmp_path)

        assert missing_input_result("V2", ctx, ("transcription",)) is None
        assert missing_input_result("V5", ctx, ("whisper_text", "srt_text")) is None
        assert (
            missing_input_result("V7", ctx, ("required_files", "file_sizes", "md5_records")) is None
        )

    def test_v7_artifact_ledger_records_expected_only(self, tmp_path: Path) -> None:
        """V7 的清单只登记真实文件；md5 只记 expected，actual 由 V7 现算。"""
        ctx = self._run(tmp_path)

        required = ctx.get("required_files")
        assert isinstance(required, list) and required
        assert all(os.path.isfile(p) for p in required)

        sizes = ctx.get("file_sizes")
        assert isinstance(sizes, dict)
        assert all(sizes[p] > 0 for p in required)

        records = ctx.get("md5_records")
        assert isinstance(records, dict)
        for path in required:
            assert records[path] == {"expected": compute_md5(path)}

    def test_gates_never_scored_stay_skipped(self, tmp_path: Path) -> None:
        """无可信生产者的门（V1/V3/V4/V6）仍须跳过——绝不写假数据。

        V0 自 #470 起有 lint_executor 真实生产者：链路产出 SRT 时
        ``lint_result`` 存在（不再是 input-less 门），V1 也由 #387 起的
        vision-entries 生产者覆盖（本链路无成片时 V1 仍如实 skip）。
        """
        ctx = self._run(tmp_path)

        # V0: SRT 已产出 → lint_result 已写 → missing_input_result 放行。
        if ctx.get("srt_text"):
            assert missing_input_result("V0", ctx, ("lint_result",)) is None
            lint_result = ctx["lint_result"]
            assert {"errors", "warnings", "syntax_ok"} <= set(lint_result)
        else:
            assert missing_input_result("V0", ctx, ("lint_result",)) is not None
        assert missing_input_result("V1", ctx, ("entries",)) is not None
        # V3 自 #471 起有条件生产者：无源材料的链路不写三件套 → 如实 skip。
        if ctx.get("source_content"):
            assert (
                missing_input_result(
                    "V3", ctx, ("source_keywords", "content_keywords", "source_texts")
                )
                is None
            )
        else:
            assert (
                missing_input_result(
                    "V3", ctx, ("source_keywords", "content_keywords", "source_texts")
                )
                is not None
            )
        # V4 自 #472 起有条件生产者：TTS 产物落盘即写 voice_id/segments。
        if ctx.get("audio_path"):
            assert missing_input_result("V4", ctx, ("voice_id", "segments")) is None
            assert ctx["voice_id"]
            assert ctx["expected_voice_id"]
        else:
            assert missing_input_result("V4", ctx, ("voice_id", "segments")) is not None
        assert (
            missing_input_result(
                "V6", ctx, ("avg_brightness", "contrast", "opacity", "pixel_valid")
            )
            is not None
        )


class TestIdempotence:
    """重复调用只产出一次（V 门前 + finalize 兜底两条路径共用）。"""

    def test_second_call_is_a_noop(self, tmp_path: Path) -> None:
        ctx = _video_context(tmp_path)
        with (
            patch(_WHICH_PATH, return_value="/usr/bin/fake"),
            patch(_SMOKE_PATH, return_value=True),
            patch(_AUDIO_PATH, _FakeAudioPipeline),
            patch(_IMAGE_PATH, _FakeImagePipeline),
            patch(_ENGINE_PATH, return_value=_FakeVideoEngine()),
        ):
            _produce_media_assets(ctx)
            first_path = ctx.get("audio_path")
            _produce_media_assets(ctx)

        assert len(_FakeAudioPipeline.instances) == 1
        assert ctx.get("audio_path") == first_path

    def test_failure_still_marks_done(self, tmp_path: Path) -> None:
        """中途失败也在 ``finally`` 里置位，避免反复重试。"""
        ctx = _video_context(tmp_path)
        with (
            patch(_WHICH_PATH, return_value="/usr/bin/fake"),
            patch(_SMOKE_PATH, return_value=True),
            patch(_AUDIO_PATH, side_effect=RuntimeError("boom")),
        ):
            _produce_media_assets(ctx)

        assert ctx.get("_media_stage_done") is True


class TestNarrationProvenance:
    """旁白落盘时写溯源（#599）：记录的必须是**真正被念的那份草稿**。

    复现的真实故障：同一次运行里存在三份草稿，SRT 正文与第二份逐字一致，
    但场景按 mtime 取到最新那份 ⇒ text_similarity 0.26。这里同时放一份"更新
    的草稿"，断言溯源仍指向 ``output_files`` 登记的那份。
    """

    def _run_chain(self, ctx: GateContext) -> None:
        with (
            patch(_WHICH_PATH, return_value="/usr/bin/fake"),
            patch(_SMOKE_PATH, return_value=True),
            patch(_AUDIO_PATH, _FakeAudioPipeline),
            patch(_IMAGE_PATH, _FakeImagePipeline),
            patch(_ENGINE_PATH, return_value=_FakeVideoEngine()),
        ):
            _produce_media_assets(ctx)

    def _draft(self, project: Path, name: str, body: str, mtime: float) -> Path:
        path = project / "01_content" / "drafts" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8", newline="\n")
        os.utime(path, (mtime, mtime))
        return path

    def test_records_the_draft_registered_by_cw(self, tmp_path: Path) -> None:
        narrated = self._draft(tmp_path, "20260101_000000_draft.md", "真正的旁白内容", 1_000_000)
        # 更新的一份"另一篇草稿"——旧实现按 mtime 会误取它。
        self._draft(tmp_path, "20260101_010000_draft.md", "后来重写的另一篇", 2_000_000)

        ctx = _video_context(tmp_path, content="真正的旁白内容")
        ctx["output_files"] = [{"type": "article", "path": str(narrated)}]
        self._run_chain(ctx)

        provenance = tmp_path / "04_audio" / "narration.provenance.json"
        assert provenance.is_file()
        payload = json.loads(provenance.read_text(encoding="utf-8"))
        assert payload["source_draft"] == "01_content/drafts/20260101_000000_draft.md"
        assert payload["source_sha256"] == hashlib.sha256(narrated.read_bytes()).hexdigest()
        assert payload["narration_chars"] == len("真正的旁白内容")
        assert payload["generated_at"]

    def test_relative_output_path_resolves_against_project_root(self, tmp_path: Path) -> None:
        self._draft(tmp_path, "20260101_000000_draft.md", "relative body", 1_000_000)

        ctx = _video_context(tmp_path, content="relative body")
        ctx["output_files"] = [
            {"type": "article", "path": "01_content/drafts/20260101_000000_draft.md"}
        ]
        self._run_chain(ctx)

        payload = json.loads(
            (tmp_path / "04_audio" / "narration.provenance.json").read_text(encoding="utf-8")
        )
        assert payload["source_draft"] == "01_content/drafts/20260101_000000_draft.md"

    def test_no_registered_draft_is_best_effort(self, tmp_path: Path) -> None:
        """没有可登记的草稿（如纯 source_content）⇒ 不写溯源，也不让管线失败。"""
        ctx = _video_context(tmp_path, content="source only")
        ctx["source_content"] = "source only"
        self._run_chain(ctx)

        assert os.path.isfile(str(ctx.get("audio_path")))
        assert not (tmp_path / "04_audio" / "narration.provenance.json").exists()

    def test_unwritable_provenance_does_not_fail_the_stage(self, tmp_path: Path) -> None:
        """溯源写失败必须只记 warning：音频/SRT 仍照常产出。"""
        draft = self._draft(tmp_path, "20260101_000000_draft.md", "body", 1_000_000)
        ctx = _video_context(tmp_path, content="body")
        ctx["output_files"] = [{"type": "article", "path": str(draft)}]

        with (
            patch.object(Path, "read_bytes", side_effect=OSError("read-only")),
            patch(_WHICH_PATH, return_value="/usr/bin/fake"),
            patch(_SMOKE_PATH, return_value=True),
            patch(_AUDIO_PATH, _FakeAudioPipeline),
            patch(_IMAGE_PATH, _FakeImagePipeline),
            patch(_ENGINE_PATH, return_value=_FakeVideoEngine()),
        ):
            _produce_media_assets(ctx)

        assert os.path.isfile(str(ctx.get("audio_path")))


class TestEngineAvailabilityFallback:
    """CLI 全缺失但引擎可用 ⇒ 媒体阶段继续；引擎与 CLI 全不可用才跳过。"""

    def _patch_engines_available(
        self, monkeypatch: pytest.MonkeyPatch, *, asr_text: str = "hello world"
    ) -> None:
        """把引擎解析器换成假实现，同时让所有 CLI 探测失败。"""
        resolver = _fake_engine_resolver(asr_text)
        chain_resolver = _fake_engine_chain_resolver(asr_text)
        monkeypatch.setenv("AUTOMEDIA_LLM_ENGINE", "llm")
        monkeypatch.setattr(shutil, "which", lambda _cmd, *args, **kwargs: None)
        monkeypatch.setattr(_ENGINE_PATH, resolver)
        monkeypatch.setattr(_AUDIO_ENGINE_PATH, chain_resolver)
        monkeypatch.setattr(
            "automedia.pipelines.image_pipeline.ImagePipeline.generate_fallback_frame",
            lambda self, topic, project_dir: "",
        )

    def test_engine_without_cli_still_produces_audio_and_subtitles(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """whisper CLI 缺失但 ASR 引擎可用 → narration.mp3 + narration.srt 仍产出。"""
        ctx = _video_context(tmp_path)
        self._patch_engines_available(monkeypatch)

        _produce_media_assets(ctx)

        assert os.path.basename(str(ctx.get("audio_path"))) == "narration.mp3"
        assert os.path.basename(str(ctx.get("subtitles_path"))) == "narration.srt"
        assert os.path.isfile(str(ctx.get("audio_path")))
        assert os.path.isfile(str(ctx.get("subtitles_path")))
        assert ctx.get("transcription") == "hello world"
        assert ctx.get("whisper_text") == "hello world"
        assert ctx.get("srt_text")

        required = ctx.get("required_files")
        assert required == [ctx.get("audio_path"), ctx.get("subtitles_path")]
        assert ctx.was_written("video_path") is False

    def test_neither_engine_nor_cli_returns_early_and_logs_tools_missing(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """引擎与 CLI 全不可用 ⇒ 一个键都不写，并保留 tools_missing 取证日志。"""
        ctx = _video_context(tmp_path)
        mock_log = MagicMock()

        def _unavailable(modality: str, config: dict[str, Any] | None = None) -> Any:
            raise EngineUnavailableError(
                engine_name=modality, reason="not installed", install_hint="install it"
            )

        monkeypatch.setattr(shutil, "which", lambda _cmd, *args, **kwargs: None)
        monkeypatch.setattr(_ENGINE_PATH, _unavailable)
        monkeypatch.setattr("automedia.pipelines.runner.log", mock_log)

        _produce_media_assets(ctx)

        assert ctx.was_written("audio_path") is False
        assert ctx.was_written("required_files") is False
        events = [
            call
            for call in mock_log.info.call_args_list
            if call.args and call.args[0] == "pipeline.media_stage.tools_missing"
        ]
        assert events, "tools_missing event was not logged"
        assert events[0].kwargs["missing"] == ["edge-tts", "whisper"]

    def test_engine_available_but_empty_transcript_registers_audio_only(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """转写为空 ⇒ 音频仍登记（不连坐），转写段键一个不写（issue #343）。

        中文说明：修复前这里 ``return`` 掉了整段——已落盘的 ``narration.mp3``
        既不进 ``audio_path`` 也不进 V7 清单，视频段因拿不到音频输入而被连带
        阻断。修复后音频即时登记；转写段的键（V2/V5 的输入）仍然一个不写，
        让 V2/V5 如实跳过而不是拿残缺输入失败。
        """
        ctx = _video_context(tmp_path)
        self._patch_engines_available(monkeypatch, asr_text="")

        _produce_media_assets(ctx)

        # 音频已落盘并登记
        assert os.path.isfile(str(ctx.get("audio_path")))
        assert ctx.was_written("audio_path") is True
        # 转写段（V2/V5 的输入）不写：V2/V5 如实跳过，而非拿残缺输入失败
        for key in ("transcription", "whisper_text", "subtitles_path", "srt_text"):
            assert ctx.was_written(key) is False
        assert missing_input_result("V2", ctx, ("transcription",)) is not None
        assert missing_input_result("V5", ctx, ("whisper_text", "srt_text")) is not None
        # V7 清单登记了音频本体
        assert ctx.get("required_files") == [ctx.get("audio_path")]
        # 零产出的原因被登记进 gate-report 的取证通道（issue #342）
        notes = ctx.get("_media_stage_notes")
        assert isinstance(notes, list) and notes[0]["event"] == "incomplete_audio_track"


class _BrokenTranscribeAudioPipeline:
    """TTS 成功、转写必崩的最小替身（issue #343 的实机样本形态）。"""

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self.config = config

    def generate_tts(self, text: str, voice: str = "", output_path: str = "") -> str:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"fake-mp3")
        return os.path.abspath(output_path)

    def transcribe_audio(self, audio_path: str, language: str = "zh") -> dict[str, Any]:
        raise RuntimeError("ImportError: compiled module files seem incompatible")

    def generate_srt(self, transcription: dict[str, Any], output_path: str) -> str:
        raise AssertionError("transcription failed — SRT must not be attempted")


class TestTranscriptionFailureKeepsAudio:
    """转写失败 ⇒ 音频保留、V2/V5 跳过、视频段仍拿到音频输入（issue #343）。"""

    def _run(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> GateContext:
        def _resolve(modality: str, config: dict[str, Any] | None = None) -> Any:
            return _FakeVideoEngine()

        ctx = _video_context(tmp_path)
        monkeypatch.setattr(shutil, "which", lambda _cmd: "/usr/bin/fake")
        monkeypatch.setattr(_SMOKE_PATH, lambda _cmd: True)
        monkeypatch.setattr(_AUDIO_PATH, _BrokenTranscribeAudioPipeline)
        monkeypatch.setattr(_IMAGE_PATH, _FakeImagePipeline)
        monkeypatch.setattr(_ENGINE_PATH, _resolve)
        _produce_media_assets(ctx)
        return ctx

    def test_audio_registered_and_transcription_keys_absent(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        ctx = self._run(tmp_path, monkeypatch)

        assert os.path.isfile(str(ctx.get("audio_path")))
        assert ctx.was_written("audio_path") is True
        for key in ("transcription", "whisper_text", "subtitles_path", "srt_text"):
            assert ctx.was_written(key) is False

    def test_video_segment_still_receives_audio_input(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """视频段不再被转写失败连带阻断：``_FakeVideoEngine.render`` 断言它
        拿到了图片与音频，写出了 ``video_path``。"""
        ctx = self._run(tmp_path, monkeypatch)

        assert os.path.isfile(str(ctx.get("video_path")))
        assert sorted(ctx.get("required_files")) == sorted(
            [ctx.get("audio_path"), ctx.get("video_path")]
        )

    def test_failure_is_recorded_in_the_media_notes(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        ctx = self._run(tmp_path, monkeypatch)

        notes = ctx.get("_media_stage_notes")
        assert isinstance(notes, list)
        assert any(n.get("event") == "transcription_failed" for n in notes)


class _BrokenTtsAudioPipeline:
    """构造成功、TTS 必崩的最小替身（命中 ``tts_failed`` 分支）。"""

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self.config = config

    def generate_tts(self, text: str, voice: str = "", output_path: str = "") -> str:
        raise RuntimeError("edge-tts exploded")

    def transcribe_audio(self, audio_path: str, language: str = "zh") -> dict[str, Any]:
        raise AssertionError("TTS failed — transcription must not be attempted")


class TestTtsFailureStopsTheTrack:
    """TTS 失败 ⇒ 无音频可登记，视频段无从谈起，但失败必须留痕。"""

    def test_tts_failure_registers_note_and_no_keys(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        ctx = _video_context(tmp_path)
        monkeypatch.setattr(shutil, "which", lambda _cmd: "/usr/bin/fake")
        monkeypatch.setattr(_SMOKE_PATH, lambda _cmd: True)
        with patch(_AUDIO_PATH, _BrokenTtsAudioPipeline):
            _produce_media_assets(ctx)

        assert ctx.was_written("audio_path") is False
        assert ctx.was_written("required_files") is False
        notes = ctx.get("_media_stage_notes")
        assert isinstance(notes, list) and notes[0]["event"] == "tts_failed"
        assert ctx.get("_media_stage_done") is True


class TestCliSmokeProbe:
    """CLI 冒烟探测：存在**且**真能跑才算可用（issue #343）。"""

    def test_missing_command_is_unavailable_without_running_it(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from automedia.pipelines.runner import _cli_smoke_probe

        def _boom(*_args: Any) -> None:
            raise AssertionError("probe must not execute a missing command")

        monkeypatch.setattr(shutil, "which", lambda _cmd, *args, **kwargs: None)
        monkeypatch.setattr(_RUNNER_SUBPROCESS_RUN, _boom)
        assert _cli_smoke_probe("whisper") is False

    def test_existing_but_crashing_command_is_unavailable(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """issue #343 的实机形态：命令在 PATH 上，一跑就 ImportError。"""
        from automedia.pipelines.runner import _cli_smoke_probe

        monkeypatch.setattr(shutil, "which", lambda _cmd: "/usr/bin/whisper")
        monkeypatch.setattr(
            _RUNNER_SUBPROCESS_RUN,
            MagicMock(return_value=MagicMock(returncode=1, stderr="ImportError: numpy")),
        )
        assert _cli_smoke_probe("whisper") is False

    def test_failing_probe_call_is_unavailable_not_raised(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from automedia.pipelines.runner import _cli_smoke_probe

        monkeypatch.setattr(shutil, "which", lambda _cmd: "/usr/bin/whisper")
        monkeypatch.setattr(
            _RUNNER_SUBPROCESS_RUN, MagicMock(side_effect=subprocess.TimeoutExpired("whisper", 60))
        )
        assert _cli_smoke_probe("whisper") is False

    def test_healthy_command_is_available(self, monkeypatch: pytest.MonkeyPatch) -> None:
        from automedia.pipelines.runner import _cli_smoke_probe

        monkeypatch.setattr(shutil, "which", lambda _cmd: "/usr/bin/whisper")
        monkeypatch.setattr(
            _RUNNER_SUBPROCESS_RUN,
            MagicMock(return_value=MagicMock(returncode=0, stderr="")),
        )
        assert _cli_smoke_probe("whisper") is True

    def test_engine_answer_short_circuits_the_cli_probe(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """引擎可用时根本不去碰 CLI——探测顺序不回退（引擎层优先）。"""
        from automedia.pipelines import runner as runner_mod

        def _boom(*_args: Any) -> None:
            raise AssertionError("engine availability must not fall through to the CLI probe")

        monkeypatch.setattr(_ENGINE_PATH, lambda _modality, _config=None: _FakeTTSEngine())
        monkeypatch.setattr(_SMOKE_PATH, _boom)
        assert runner_mod._media_modality_available("tts", None, "edge-tts") is True


class _FailingSceneImagePipeline(_FakeImagePipeline):
    """场景出图恒定失败 ⇒ 必须降级为文字面板，而不是放弃该场。"""

    def generate_scene_image(self, *args: Any, **kwargs: Any) -> str:
        raise EngineUnavailableError(
            engine_name="image", reason="no image engine available", install_hint="n/a"
        )


class _RecordingSceneImagePipeline(_FakeImagePipeline):
    """记录每次 ``generate_scene_image`` 调用，用于锁定"哪些场真的出图"（#677）。"""

    calls: ClassVar[list[dict[str, Any]]] = []

    def generate_scene_image(
        self,
        scene_text: str,
        width: int,
        height: int,
        output_path: str,
        **kwargs: Any,
    ) -> str:
        _RecordingSceneImagePipeline.calls.append(
            {"text": scene_text, "output": output_path, "index": kwargs.get("index")}
        )
        return super().generate_scene_image(scene_text, width, height, output_path, **kwargs)


class TestSceneMedia:
    """每场素材必须独立（#377）。此前是把同一张 fallback 帧复制 N 份。"""

    _CONTENT = "第一句口播在这里。第二句接着讲。第三句收尾。"

    def _run(
        self,
        tmp_path: Path,
        image_pipeline: type,
        mutate: Callable[[GateContext], None] | None = None,
    ) -> GateContext:
        ctx = _video_context(tmp_path, content=self._CONTENT)
        if mutate is not None:
            mutate(ctx)
        with (
            patch(_WHICH_PATH, return_value="/usr/bin/fake"),
            patch(_SMOKE_PATH, return_value=True),
            patch(_AUDIO_PATH, _FakeAudioPipeline),
            patch(_IMAGE_PATH, image_pipeline),
            patch(_ENGINE_PATH, return_value=_FakeVideoEngine()),
        ):
            _produce_media_assets(ctx)
        return ctx

    def test_each_scene_gets_its_own_asset(self, tmp_path: Path) -> None:
        ctx = self._run(tmp_path, _FakeImagePipeline)
        scene_media = ctx.get("scene_media")
        assert isinstance(scene_media, list)
        assert len(scene_media) >= 2
        # No file is reused across scenes — every path is distinct.
        assert len(set(scene_media)) == len(scene_media)

    def test_scene_image_failure_degrades_to_text_panel(self, tmp_path: Path) -> None:
        ctx = self._run(tmp_path, _FailingSceneImagePipeline)
        scene_media = ctx.get("scene_media")
        assert isinstance(scene_media, list) and scene_media
        # Panel files live under 02_images/scenes/ and are still distinct.
        assert all("scenes" in p for p in scene_media)
        assert len(set(scene_media)) == len(scene_media)

        notes = ctx.get("_media_stage_notes")
        assert isinstance(notes, list)
        assert any(note["event"] == "scene_image_failed" for note in notes)

    def test_cover_image_is_never_assigned_to_a_scene(self, tmp_path: Path) -> None:
        """#677：封面是标题卡，不能在场景槽位里复用（V1 会判 unrelated）。"""
        cover = tmp_path / "02_images" / "cover" / "cover.png"
        cover.parent.mkdir(parents=True, exist_ok=True)
        cover.write_bytes(b"fake-cover")
        _RecordingSceneImagePipeline.calls.clear()

        ctx = self._run(
            tmp_path,
            _RecordingSceneImagePipeline,
            mutate=lambda c: c.__setitem__("cover_image", str(cover)),
        )

        scene_media = ctx.get("scene_media")
        assert isinstance(scene_media, list) and scene_media
        # 每一场都真的走了出图；封面一次都没被塞进场景素材。
        assert len(_RecordingSceneImagePipeline.calls) == len(scene_media)
        assert str(cover) not in scene_media
        assert ctx.get("scene_media_kinds") == ["generated"] * len(scene_media)

    def test_carousel_images_are_still_reused_for_leading_scenes(self, tmp_path: Path) -> None:
        """#677：轮播复用保持不变——前 N 场用轮播图，其余照常出图。"""
        cover = tmp_path / "02_images" / "cover" / "cover.png"
        cover.parent.mkdir(parents=True, exist_ok=True)
        cover.write_bytes(b"fake-cover")
        first = tmp_path / "carousel-a.png"
        second = tmp_path / "carousel-b.png"
        first.write_bytes(b"fake-carousel-a")
        second.write_bytes(b"fake-carousel-b")
        _RecordingSceneImagePipeline.calls.clear()

        def _mutate(ctx: GateContext) -> None:
            ctx["cover_image"] = str(cover)
            ctx["carousel_images"] = [str(first), str(second)]

        ctx = self._run(tmp_path, _RecordingSceneImagePipeline, mutate=_mutate)

        scene_media = ctx.get("scene_media")
        kinds = ctx.get("scene_media_kinds")
        assert isinstance(scene_media, list) and isinstance(kinds, list)
        assert len(scene_media) >= 3, "need at least one generated scene after the carousel pair"
        assert scene_media[:2] == [str(first), str(second)]
        assert kinds[:2] == ["reused", "reused"]
        assert kinds[2:] == ["generated"] * (len(scene_media) - 2)
        assert len(_RecordingSceneImagePipeline.calls) == len(scene_media) - 2
        assert str(cover) not in scene_media


class TestVideoAssetsCarryPlatformSize:
    """``_collect_video_assets`` stamps the platform frame size onto the assets (#378)."""

    def _assets(self, tmp_path: Path, platforms: list[str]) -> dict[str, Any]:
        from automedia.core.media_spec import PLATFORM_MEDIA_SPECS
        from automedia.pipelines.runner import _collect_video_assets

        frame = tmp_path / "cover.png"
        frame.write_bytes(b"fake-png")
        audio = tmp_path / "a.mp3"
        audio.write_bytes(b"fake-mp3")
        ctx: dict[str, Any] = {
            "cover_image": str(frame),
            "audio_path": str(audio),
            "content": "body",
            "brand_platforms": platforms,
            "media_specs": {p: PLATFORM_MEDIA_SPECS[p] for p in platforms},
        }
        return _collect_video_assets(ctx)

    def test_douyin_assets_are_portrait(self, tmp_path: Path) -> None:
        assets = self._assets(tmp_path, ["douyin"])
        assert (assets["width"], assets["height"]) == (1080, 1920)
        assert assets["fps"] == 30

    def test_no_video_platform_leaves_the_size_to_the_engine(self, tmp_path: Path) -> None:
        """Without a video platform the size stays unset — the engine config wins."""
        assets = self._assets(tmp_path, [])
        assert "width" not in assets and "height" not in assets


class _DegradedVideoEngine(_FakeVideoEngine):
    """写出假 mp4 但如实声明降级（last_render_degraded=True）。"""

    last_render_degraded = True
    last_render_reason = "hyperframes render failed (exit code 1)"


class _FailingVideoEngine:
    """渲染直接失败（#414：不许静默降级成 slideshow）。"""

    def render(self, assets: dict[str, Any], output_path: str) -> str:
        raise EngineExecutionError(
            engine_name="hyperframes",
            details="hyperframes render failed (exit code 1): browser launch failed",
        )


class TestRenderFailureAndDegrade:
    """#414：渲染失败不产出成片；显式降级必须在产物元数据与注记里留痕。"""

    def _run(self, tmp_path: Path, engine: object) -> GateContext:
        ctx = _video_context(tmp_path)
        with (
            patch(_WHICH_PATH, return_value="/usr/bin/fake"),
            patch(_SMOKE_PATH, return_value=True),
            patch(_AUDIO_PATH, _FakeAudioPipeline),
            patch(_IMAGE_PATH, _FakeImagePipeline),
            patch(_ENGINE_PATH, return_value=engine),
        ):
            _produce_media_assets(ctx)
        return ctx

    def test_failed_render_produces_no_video_and_records_failure(self, tmp_path: Path) -> None:
        """引擎抛错 ⇒ 没有 output.mp4、video_path 不写、注记 video_render_failed。"""
        ctx = self._run(tmp_path, _FailingVideoEngine())

        assert ctx.was_written("video_path") is False
        assert not (tmp_path / "03_video" / "output.mp4").exists()
        notes = ctx.get("_media_stage_notes")
        assert isinstance(notes, list)
        failed = [n for n in notes if n["event"] == "video_render_failed"]
        assert failed and "exit code 1" in failed[0]["error"]
        # V1 如实 skip（entries 未产出），不拿假数据糊门
        assert missing_input_result("V1", ctx, ("entries",)) is not None

    def test_allowed_degrade_marks_artifact_with_sidecar(self, tmp_path: Path) -> None:
        """显式降级（引擎已按 allow_degrade 放行）⇒ 成片旁落 render-meta.json。"""
        ctx = self._run(tmp_path, _DegradedVideoEngine())

        assert ctx.was_written("video_path") is True
        meta_path = tmp_path / "03_video" / "render-meta.json"
        assert meta_path.is_file(), "degraded slideshow must carry its metadata sidecar"
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        assert meta["degraded"] is True
        assert meta["renderer"] == "slideshow"
        assert "exit code 1" in meta["reason"]
        notes = ctx.get("_media_stage_notes")
        assert isinstance(notes, list)
        assert any(n["event"] == "video_render_degraded" for n in notes)


class _CoverRecordingImagePipeline(_FakeImagePipeline):
    """记录封面生成调用，并在 ``02_images/cover/cover.png`` 落一张假图（#495）。"""

    calls: ClassVar[list[dict[str, Any]]] = []

    def generate_single_cover(
        self,
        topic: str,
        brand: str,
        project_dir: str,
        ratio: str = "16:9",
    ) -> str:
        _CoverRecordingImagePipeline.calls.append(
            {"topic": topic, "brand": brand, "project_dir": project_dir, "ratio": ratio}
        )
        path = Path(project_dir) / "02_images" / "cover" / "cover.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"fake-cover")
        return str(path)


class TestShortVideoCover:
    """#495：short-video 也必须产出封面（此前只有 text_with_cover 会写）。"""

    @pytest.fixture(autouse=True)
    def _clear_cover_calls(self) -> None:
        _CoverRecordingImagePipeline.calls.clear()

    def test_short_video_dispatches_cover_generation(self, tmp_path: Path) -> None:
        ctx = GateContext(
            topic="t",
            brand="b",
            mode="short-video",
            project_dir=str(tmp_path),
            content="",
        )
        with patch(_IMAGE_PATH, _CoverRecordingImagePipeline):
            _produce_media_assets(ctx)

        assert _CoverRecordingImagePipeline.calls, "short-video must invoke cover generation"
        cover = tmp_path / "02_images" / "cover" / "cover.png"
        assert cover.is_file()
        assert ctx.get("cover_image") == str(cover)

    def test_video_only_still_does_not_generate_a_cover(self, tmp_path: Path) -> None:
        """既有行为不变：``video_only`` 不产出封面。"""
        ctx = _video_context(tmp_path, content="")
        with patch(_IMAGE_PATH, _CoverRecordingImagePipeline):
            _produce_media_assets(ctx)

        assert _CoverRecordingImagePipeline.calls == []
        assert not (tmp_path / "02_images" / "cover" / "cover.png").exists()


class TestSubtitleMirror:
    """#495：SRT 同时落在 ``04_subtitle/``，``04_audio/`` 的副本仍是权威件。"""

    def _run(self, tmp_path: Path) -> GateContext:
        ctx = GateContext(
            topic="t",
            brand="b",
            mode="short-video",
            project_dir=str(tmp_path),
            content="real content",
        )
        with (
            patch(_WHICH_PATH, return_value="/usr/bin/fake"),
            patch(_SMOKE_PATH, return_value=True),
            patch(_AUDIO_PATH, _FakeAudioPipeline),
            patch(_IMAGE_PATH, _CoverRecordingImagePipeline),
            patch(_ENGINE_PATH, return_value=_FakeVideoEngine()),
        ):
            _produce_media_assets(ctx)
        return ctx

    def test_subtitle_copy_lands_in_04_subtitle_with_identical_text(self, tmp_path: Path) -> None:
        ctx = self._run(tmp_path)

        authoritative = tmp_path / "04_audio" / "narration.srt"
        mirrored = tmp_path / "04_subtitle" / "narration.srt"
        assert authoritative.is_file()
        assert mirrored.is_file(), "short-video must ship a 04_subtitle SRT"
        assert mirrored.read_text(encoding="utf-8") == authoritative.read_text(encoding="utf-8")
        assert ctx.get("subtitles_path") == str(authoritative)

    def test_subtitle_copy_failure_keeps_audio_srt_and_records_note(self, tmp_path: Path) -> None:
        # A regular file where the 04_subtitle directory should be makes the
        # mirror write fail; the audio-side SRT must survive and the failure
        # must be recorded instead of raised.
        (tmp_path / "04_subtitle").write_text("not a directory", encoding="utf-8")

        ctx = self._run(tmp_path)

        assert (tmp_path / "04_audio" / "narration.srt").is_file()
        assert ctx.was_written("subtitles_path") is True
        notes = ctx.get("_media_stage_notes")
        assert isinstance(notes, list)
        assert any(n["event"] == "subtitle_copy_failed" for n in notes)
