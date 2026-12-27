"""Audio pipeline — TTS (azure-tts preferred, edge-tts fallback, #630), Whisper ASR, SRT generation.

Provides:
    - :class:`AudioPipeline` — generates TTS audio via the configured engine
      chain (azure-tts first; edge-tts is the fallback), transcribes via
      Whisper, generates SRT subtitles, and proofreads SRT for brand name
      correctness.

Usage::

    pipeline = AudioPipeline()
    results = pipeline.generate_all("Hello world", voice="zh-CN-YunxiNeural", output_dir="/tmp/out")
"""

from __future__ import annotations

import json
import logging
import os
import re
import subprocess
from pathlib import Path
from typing import Any, cast

from automedia.engines import resolve_engine_chain
from automedia.engines.base import BaseASREngine, BaseTTSEngine
from automedia.engines.implementations.tts_edge import EdgeTTSEngine

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DEFAULT_VOICE: str = "zh-CN-YunxiNeural"
#: Last-resort ASR model when the config names none.  ``tiny`` is fast but its
#: Chinese output is unusable even as a validation signal (see #376), and the
#: transcript is never shown to a viewer anymore — subtitles come from the
#: script (``generate_srt_from_script``).
DEFAULT_WHISPER_MODEL: str = "small"
DEFAULT_LANGUAGE: str = "zh"

#: ``口播：`` / ``旁白：`` / ``画外音：``（含 ``口播文案：``）——标签本体不念，
#: 标签之后到行尾才是口播（#654）。加粗标记先由 emphasis 剥离，因此
#: ``**口播**：`` / ``- **口播**：`` 无需在此单独处理。
#: #878：盲审稿把标签包进方括号（``[口播]：`` / ``【旁白】：``），旧正则要求
#: 标签紧跟冒号，方括号挡在中间 ⇒ 整稿被判成"无口播标签"，走词表层清洗，
#: 于是 ``【黄金开头】`` / ``[口播]：`` 一路进了 TTS 与 SRT。方括号改为可选。
_SPOKEN_LABEL_RE = re.compile(
    r"[\[【]?\s*(?:口播|旁白|画外音)(?:文案)?\s*[\]】]?\s*[:：]"
)


# ---------------------------------------------------------------------------
# Structured spoken-line extraction (#654)
# ---------------------------------------------------------------------------


def _labelled_spoken_segments(text: str) -> list[str]:
    """口播标签之后到行尾（或下一个标签之前）的文本，按原顺序。

    无标签时返回空列表。舞台指示在标签搜索**之前**剥掉：``[音效：口播：大声]``
    这类括号内的「口播：」不是标签，``[切]`` 后面的说明文字也不是口播（#654）。
    """
    from automedia.core.text_cleaning import (
        strip_emoji,
        strip_emphasis_markers,
        strip_stage_directions,
        strip_structure_labels,
        trim_line_edges,
    )

    spoken: list[str] = []
    for raw in (text or "").splitlines():
        line = strip_stage_directions(strip_emphasis_markers(raw.strip()))
        if not line:
            continue
        labels = list(_SPOKEN_LABEL_RE.finditer(line))
        if not labels:
            continue
        for position, match in enumerate(labels):
            end = match.end()
            stop = labels[position + 1].start() if position + 1 < len(labels) else len(line)
            # #878: a section tag can sit *after* the spoken text
            # (``…改稿。【正文】``) rather than before the label, so peeling
            # the label alone still leaves ``【正文】`` / ``【高潮/反转】`` in
            # the cue.  Strip the structure from the collected segment too.
            segment = trim_line_edges(
                strip_emoji(strip_structure_labels(line[end:stop]))
            )
            if segment:
                spoken.append(segment)
    return spoken


def has_spoken_labels(text: str) -> bool:
    """稿件是否带口播标签（``口播：`` / ``旁白：`` / ``画外音：`` / ``口播文案：``）。

    用来区分「结构化分镜稿」（只念标签后的口播）与自由格式稿（整段走
    ``strip_narration_markup``）。附录标题 ``**口播文案**（可复制）：`` 中间
    夹着「（可复制）」，不是标签，因此不会把整段复读再收一遍（#836）。
    """
    return bool(_labelled_spoken_segments(text))


def extract_spoken_lines(text: str) -> list[str]:
    """只返回真正被念出来的行。

    分镜脚本里同一行可能是口播、也可能是舞台指示，而舞台指示不一定待在
    方括号里：``- **[切]** 创作者对镜说话，语速快`` 的后半截在括号外面，
    ``strip_narration_markup`` 的词表层清洗（#390/#455/#459）保不住它，
    「快切手机播客页面」「语速快」因此漏进了 SRT（#654）。这里升级为
    结构判断，规则按优先级：

    1. 文本中存在口播标签 ⇒ 只收集标签之后到行尾的文本，逐行保持原顺序；
       一行里有多个标签时全部收集。``[画面：…]`` / ``[切]`` 等舞台指示在
       标签搜索**之前**先剥掉——它们后面的文字不是口播（这正是本次 bug）。
    2. 完全没有口播标签的自由格式稿件 ⇒ 退回既有行为
       ``strip_narration_markup(整段)``。
    3. 两条路径产出的每一行再过一道行尾修剪（:func:`trim_line_edges`）。
    """
    from automedia.core.text_cleaning import strip_narration_markup, trim_line_edges

    source = text or ""
    if not source.strip():
        return []

    spoken = _labelled_spoken_segments(source)
    if spoken:
        return spoken

    # 自由格式：没有任何口播标签 → 退回词表层清洗（原 #390/#455 行为）。
    cleaned = strip_narration_markup(source)
    return [trimmed for line in cleaned.splitlines() if (trimmed := trim_line_edges(line))]


# ---------------------------------------------------------------------------
# AudioPipeline
# ---------------------------------------------------------------------------


class AudioPipeline:
    """Audio production pipeline: TTS → ASR → SRT → proofread.

    Each method shells out to external CLI tools (edge-tts, whisper) via
    subprocess and produces files on disk.
    """

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        """Initialise the pipeline with an optional configuration dict.

        Parameters
        ----------
        config:
            Full pipeline configuration dictionary.  Engines are resolved
            from ``config["engines"]``.  When ``None`` or absent, the
            built-in defaults are used.
        """
        self._config: dict[str, Any] = config or {}
        self._tts_engine: BaseTTSEngine | None = None
        self._asr_engine: BaseASREngine | None = None
        self._tts_chain: list[BaseTTSEngine] | None = None
        self._asr_chain: list[BaseASREngine] | None = None
        self._tts_fallback: bool = False
        self._asr_fallback: bool = False
        # Provenance of the last successful generate_tts call (#630): which
        # engine actually produced the audio and in what format. Empty until
        # a synthesis succeeds.
        self.last_engine_name: str = ""
        self.last_output_format: str = ""

    # ------------------------------------------------------------------
    # Engine resolution (lazy)
    # ------------------------------------------------------------------

    def _tts_engine_chain(self) -> list[BaseTTSEngine]:
        """Return the ordered, available TTS engine chain (cached).

        The chain comes from ``config["engines"]["tts"]`` (``default`` +
        ``fallback``).  When no engine in the chain is available the list is
        empty and callers fall back to the direct edge-tts subprocess call.
        """
        if self._tts_chain is None:
            try:
                resolved = resolve_engine_chain("tts", self._config or None)
            except Exception:
                logger.warning("TTS engine chain resolution failed", exc_info=True)
                resolved = []
            self._tts_chain = [cast(BaseTTSEngine, engine) for engine in resolved]
        return self._tts_chain

    def _asr_engine_chain(self) -> list[BaseASREngine]:
        """Return the ordered, available ASR engine chain (cached)."""
        if self._asr_chain is None:
            try:
                resolved = resolve_engine_chain("asr", self._config or None)
            except Exception:
                logger.warning("ASR engine chain resolution failed", exc_info=True)
                resolved = []
            self._asr_chain = [cast(BaseASREngine, engine) for engine in resolved]
        return self._asr_chain

    def _get_tts_engine(self) -> BaseTTSEngine | None:
        """Resolve and cache the first available TTS engine.

        Backward-compatible single-engine accessor.  Returns ``None`` when no
        engine in the chain is available, so callers fall back to the direct
        subprocess approach.
        """
        chain = self._tts_engine_chain()
        if chain:
            self._tts_engine = chain[0]
            return self._tts_engine
        if not self._tts_fallback:
            logger.warning(
                "TTS engine not available, falling back to direct edge-tts subprocess call"
            )
        self._tts_fallback = True
        return None

    def _get_asr_engine(self) -> BaseASREngine | None:
        """Resolve and cache the first available ASR engine.

        Backward-compatible single-engine accessor.  Returns ``None`` when no
        engine in the chain is available, so callers fall back to the direct
        subprocess approach.
        """
        chain = self._asr_engine_chain()
        if chain:
            self._asr_engine = chain[0]
            return self._asr_engine
        if not self._asr_fallback:
            logger.warning(
                "ASR engine not available, falling back to direct whisper subprocess call"
            )
        self._asr_fallback = True
        return None

    # ------------------------------------------------------------------
    # TTS: edge-tts
    # ------------------------------------------------------------------

    def generate_tts(
        self,
        text: str,
        voice: str = DEFAULT_VOICE,
        output_path: str = "",
    ) -> str:
        """Generate TTS audio via edge-tts CLI.

        Parameters
        ----------
        text:
            Text to synthesize.
        voice:
            Edge-TTS voice identifier (e.g. ``"zh-CN-YunxiNeural"``).
        output_path:
            Destination path for the generated MP3 file.

        Returns
        -------
        str
            Absolute path to the generated MP3 file.

        Raises
        ------
        subprocess.CalledProcessError
            If the edge-tts command fails.
        ValueError
            If *text* is empty.
        """
        if not text:
            raise ValueError("text must not be empty")

        if not output_path:
            raise ValueError("output_path must not be empty")

        # Ensure parent directory exists
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        # V4 的适配层记录（#472）：edge-tts CLI 不回传实际使用的 voice 参数，
        # 这里按"调用参数即实际参数"登记（参数非空时引擎原样使用它）。speed /
        # pitch 本流水线从未配置，恒为 0.0——V4 的语速判据据此如实 skip。
        # 风险注记：若未来引擎在内部改写参数，这里的登记值会滞后于实际值。
        self.last_voice_params = {"voice_id": voice, "rate": 0.0, "pitch": 0.0}
        self.last_engine_name = ""
        self.last_output_format = ""

        # Try the engine chain first; fall back to direct subprocess call
        chain = self._tts_engine_chain()
        if chain:
            last_exc: Exception | None = None
            for engine in chain:
                try:
                    result = engine.synthesize(text, voice=voice, output_path=output_path)
                except Exception as exc:
                    logger.warning(
                        "TTS engine %s failed: %s — trying next engine",
                        engine.engine_name,
                        exc,
                    )
                    last_exc = exc
                else:
                    # #630: record the engine that actually produced the audio.
                    self.last_engine_name = str(getattr(engine, "engine_name", "") or "")
                    self.last_output_format = str(getattr(engine, "output_format", "") or "")
                    return result
            if last_exc is not None:
                raise last_exc

        # Fallback: direct edge-tts subprocess call (backward compat)
        cmd = [
            "edge-tts",
            "--voice",
            voice,
            "--text",
            text,
            "--write-media",
            output_path,
        ]

        logger.info("edge-tts: generating TTS → %s", output_path)
        proc = subprocess.run(  # noqa: S603 — trusted internal command
            cmd,
            capture_output=True,
            text=True,
            timeout=120,
        )
        if proc.returncode != 0:
            logger.error("edge-tts failed (rc=%d): %s", proc.returncode, proc.stderr)
            if os.path.isfile(output_path):
                os.remove(output_path)
            raise subprocess.CalledProcessError(proc.returncode, cmd, proc.stdout, proc.stderr)

        logger.info("edge-tts: wrote %s", output_path)
        self.last_engine_name = EdgeTTSEngine.engine_name
        self.last_output_format = EdgeTTSEngine.output_format
        return os.path.abspath(output_path)

    # ------------------------------------------------------------------
    # ASR: whisper
    # ------------------------------------------------------------------

    def transcribe_audio(
        self,
        audio_path: str,
        language: str = DEFAULT_LANGUAGE,
    ) -> dict[str, Any]:
        """Transcribe audio via Whisper CLI and return structured result.

        Parameters
        ----------
        audio_path:
            Path to the audio file (MP3, WAV, etc.).
        language:
            Language code for Whisper (e.g. ``"zh"``, ``"en"``).

        Returns
        -------
        dict
            Whisper JSON output with at least the keys:
            - ``text``: str — full transcription text
            - ``segments``: list[dict] — per-segment data with ``start``,
              ``end``, and ``text`` fields.

        Raises
        ------
        subprocess.CalledProcessError
            If the whisper command fails.
        FileNotFoundError
            If *audio_path* does not exist.
        """
        if not os.path.isfile(audio_path):
            raise FileNotFoundError(f"audio file not found: {audio_path}")

        # Try the engine chain first; fall back to direct subprocess call
        chain = self._asr_engine_chain()
        if chain:
            last_exc: Exception | None = None
            for engine in chain:
                try:
                    return engine.transcribe(audio_path, language=language)
                except Exception as exc:
                    logger.warning(
                        "ASR engine %s failed: %s — trying next engine",
                        engine.engine_name,
                        exc,
                    )
                    last_exc = exc
            if last_exc is not None:
                raise last_exc

        # Fallback: direct whisper subprocess call (backward compat)
        audio_dir = os.path.dirname(os.path.abspath(audio_path))

        cmd = [
            "whisper",
            audio_path,
            "--model",
            DEFAULT_WHISPER_MODEL,
            "--language",
            language,
            "--output_format",
            "json",
            "--output_dir",
            audio_dir,
        ]

        logger.info("whisper: transcribing %s", audio_path)
        result = subprocess.run(  # noqa: S603 — trusted internal command
            cmd,
            capture_output=True,
            text=True,
            timeout=600,
        )
        if result.returncode != 0:
            logger.error("whisper failed (rc=%d): %s", result.returncode, result.stderr)
            raise subprocess.CalledProcessError(
                result.returncode, cmd, result.stdout, result.stderr
            )

        # Whisper writes a .json file alongside the audio.
        audio_stem = Path(audio_path).stem
        json_path = os.path.join(audio_dir, f"{audio_stem}.json")

        if not os.path.isfile(json_path):
            logger.warning("whisper JSON not found at %s, returning stdout parse", json_path)
            # Fallback: try parsing stdout
            try:
                return json.loads(result.stdout)
            except json.JSONDecodeError:
                return {"text": result.stdout.strip(), "segments": []}

        with open(json_path, encoding="utf-8") as fh:
            data: dict[str, Any] = json.load(fh)

        logger.info("whisper: transcribed %d segments", len(data.get("segments", [])))
        return data

    # ------------------------------------------------------------------
    # SRT generation
    # ------------------------------------------------------------------

    def generate_srt(
        self,
        transcription: dict[str, Any],
        output_path: str,
    ) -> str:
        """Generate an SRT subtitle file from Whisper transcription output.

        Parameters
        ----------
        transcription:
            Whisper JSON output (must contain ``segments`` key with each
            segment having ``start``, ``end``, and ``text``).
        output_path:
            Destination path for the ``.srt`` file.

        Returns
        -------
        str
            Absolute path to the generated SRT file.
        """
        segments = transcription.get("segments", [])
        if not segments:
            logger.warning("generate_srt: no segments in transcription")

        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        # #878: the transcript is a *last-resort* SRT source (the script path is
        # preferred), but when it is used it must not carry script scaffolding
        # either — the blind-review SRT carried ``【黄金开头】`` / ``[口播]：``
        # / ``【正文】`` verbatim because this path applied no cleaning at all.
        # Run each segment through the shared narration cleaner; a segment that
        # held nothing but scaffolding produces no cue.
        from automedia.core.text_cleaning import strip_narration_markup

        lines: list[str] = []
        written = 0
        for seg in segments:
            text = strip_narration_markup(str(seg.get("text", ""))).strip()
            if not text:
                continue
            written += 1
            start = self._seconds_to_srt_time(seg.get("start", 0.0))
            end = self._seconds_to_srt_time(seg.get("end", 0.0))
            lines.append(f"{written}")
            lines.append(f"{start} --> {end}")
            lines.append(text)
            lines.append("")  # blank line separator

        srt_content = "\n".join(lines)

        with open(output_path, "w", encoding="utf-8") as fh:
            fh.write(srt_content)

        logger.info("generate_srt: wrote %d cues → %s", written, output_path)
        return os.path.abspath(output_path)

    # ------------------------------------------------------------------
    # Script-derived subtitles (#376)
    # ------------------------------------------------------------------

    #: Longest caption cue, in characters.  Two lines of 9 CJK characters fit a
    #: phone screen without shrinking the type; longer cues get split.
    _SRT_CUE_MAX_CHARS: int = 18

    #: Shortest acceptable cue.  A hard wrap can leave a 2-character tail
    #: ("做法") flashing for a third of a second; such fragments are merged
    #: back into their predecessor.
    _SRT_CUE_MIN_CHARS: int = 6

    #: Characters that end a phrase, so a cue may end right after one of them.
    #: Counting characters alone cut 「内容发布自动化」 in half (#667): the cue
    #: ended on 「…和内容」 and the next one opened on 「发布自动化…」, one spoken
    #: breath split across two captions with no ASR anchor for either.
    _SRT_CUE_BREAK_CHARS: str = "、，。；：！？,.;:!?"

    def generate_srt_from_script(
        self,
        script: str,
        total_duration: float,
        output_path: str,
    ) -> str:
        """Build subtitles from the **script text**, allocating time by length.

        The project rule is "subtitles come from the script; Whisper is for
        validation only".  Feeding a ``tiny`` Whisper transcript straight into
        the SRT produced captions like 「新浩新浩 导映短视频脚本…」 — wrong
        characters and Traditional forms that every viewer would see (#376).

        Cue text therefore comes from the script verbatim; only the *timing* is
        estimated, in proportion to each cue's character count.

        Parameters
        ----------
        script:
            Narration text as spoken (markdown markers are stripped).
        total_duration:
            Measured audio duration in seconds; cues are distributed over it.
        output_path:
            Destination ``.srt`` path.

        Returns
        -------
        str
            Absolute path to the SRT, or ``""`` when there is nothing to write.
        """
        cues = self.split_caption_cues(script)
        if not cues or total_duration <= 0:
            logger.warning(
                "generate_srt_from_script: nothing to write (cues=%d, duration=%.2f)",
                len(cues),
                total_duration,
            )
            return ""
        return self._write_timed_cues(self._distribute_cues(cues, 0.0, total_duration), output_path)

    def generate_srt_from_scenes(
        self,
        scenes: list[dict[str, Any]],
        output_path: str,
    ) -> str:
        """Build subtitles from narration-aligned scenes.

        Uses each scene's measured ``start``/``duration`` (the ffprobe cut
        points) and splits its text into cues proportionally — the most
        accurate timing available without an ASR pass.  A scene whose duration
        is not positive keeps its text as a zero-length cue at its start: the
        words are still spoken by the narrator, so dropping them would make the
        captions disagree with the audio (#496).
        """
        timed: list[tuple[float, float, str]] = []
        for scene in scenes:
            text = str(scene.get("text", "") or "")
            start = float(scene.get("start", 0.0) or 0.0)
            duration = float(scene.get("duration", 0.0) or 0.0)
            cues = self.split_caption_cues(text)
            if not cues:
                continue
            if duration <= 0:
                # 无实测时长不等于没有口播：旧实现整场丢弃，末句字幕凭空
                # 消失（#496）。保留文字，零长度 cue 如实表示"时长未知"。
                logger.warning(
                    "generate_srt_from_scenes: scene has no positive duration "
                    "(scene=%s, start=%.3f, duration=%.3f) — emitting its text "
                    "as a zero-length cue instead of dropping it",
                    scene.get("id"),
                    start,
                    duration,
                )
                timed.extend((start, start, cue) for cue in cues)
                continue
            timed.extend(self._distribute_cues(cues, start, duration))
        if not timed:
            logger.warning("generate_srt_from_scenes: no timed cues produced")
            return ""
        return self._write_timed_cues(timed, output_path)

    def split_caption_cues(self, text: str) -> list[str]:
        """Split narration into caption-sized cues, preserving the words.

        Sentence punctuation ends a cue; over-long sentences are broken at
        :data:`_SRT_CUE_BREAK_CHARS` (comma, enumeration comma, colon, …)
        instead of being sliced at :data:`_SRT_CUE_MAX_CHARS` (#667) — a hard
        wrap mid-phrase left cues like 「…和内容」+「发布自动化…」 that no ASR
        anchor could match.  A clause with no punctuation falls back to the
        character wrap.  The entry text first goes through
        :func:`extract_spoken_lines` (#654): lines labelled ``口播：`` /
        ``旁白：`` contribute only what follows the label — stage directions
        such as ``[切] 创作者对镜说话，语速快`` or ``「播客≠硬广！」+ 快切…``
        never reach the captions — while free-form scripts fall back to
        ``strip_narration_markup`` (#390): bracketed production cues are
        stripped *before* the sentence split, otherwise a cue break lands
        inside the bracket and the subtitle opens with "音效：".
        """
        cleaned = "\n".join(extract_spoken_lines(text or ""))
        if not cleaned:
            return []

        cues: list[str] = []
        for sentence in re.findall(r"[^。！？!?；;\n]+[。！？!?；;]?", cleaned):
            sentence = sentence.strip()
            if not sentence:
                continue
            while len(sentence) > self._SRT_CUE_MAX_CHARS:
                # Prefer breaking *after* the punctuation nearest the limit so
                # a cue never splits a phrase — and never swallows the mark.
                split_at = self._last_cue_break(sentence)
                if split_at is not None:
                    cues.append(sentence[: split_at + 1].strip())
                    sentence = sentence[split_at + 1 :].strip()
                else:
                    cues.append(sentence[: self._SRT_CUE_MAX_CHARS].strip())
                    sentence = sentence[self._SRT_CUE_MAX_CHARS :].strip()
            if sentence:
                cues.append(sentence)

        # Fold sub-second tails back into the previous cue so the caption does
        # not flash a two-character fragment.
        merged: list[str] = []
        for cue in cues:
            if (
                merged
                and len(cue) < self._SRT_CUE_MIN_CHARS
                and len(merged[-1]) + len(cue) <= self._SRT_CUE_MAX_CHARS + 6
            ):
                merged[-1] += cue
                continue
            merged.append(cue)
        return merged

    def _last_cue_break(self, sentence: str) -> int | None:
        """Index of the natural break nearest the cue limit, or ``None``.

        Scans backwards from :data:`_SRT_CUE_MAX_CHARS` so the cue still fills
        the screen, and stops at :data:`_SRT_CUE_MIN_CHARS`: a mark sitting at
        the very start of the sentence must not produce a two-character cue.
        """
        for idx in range(self._SRT_CUE_MAX_CHARS - 1, self._SRT_CUE_MIN_CHARS - 1, -1):
            if idx < len(sentence) and sentence[idx] in self._SRT_CUE_BREAK_CHARS:
                return idx
        return None

    @staticmethod
    def _distribute_cues(
        cues: list[str],
        start: float,
        duration: float,
    ) -> list[tuple[float, float, str]]:
        """Allocate *duration* across *cues* in proportion to their length."""
        weights = [max(1, len(cue)) for cue in cues]
        total = sum(weights)
        timed: list[tuple[float, float, str]] = []
        cursor = start
        for cue, weight in zip(cues, weights, strict=True):
            span = duration * weight / total
            timed.append((cursor, cursor + span, cue))
            cursor += span
        return timed

    @staticmethod
    def _write_timed_cues(
        timed: list[tuple[float, float, str]],
        output_path: str,
    ) -> str:
        """Serialise ``(start, end, text)`` cues to an SRT file."""
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        lines: list[str] = []
        for idx, (start, end, text) in enumerate(timed, start=1):
            lines.append(str(idx))
            lines.append(
                f"{AudioPipeline._seconds_to_srt_time(start)} --> "
                f"{AudioPipeline._seconds_to_srt_time(end)}"
            )
            lines.append(text)
            lines.append("")
        with open(output_path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
        logger.info("Script-derived SRT: wrote %d cues → %s", len(timed), output_path)
        return os.path.abspath(output_path)

    # ------------------------------------------------------------------
    # SRT proofreading (brand name check + sentence optimization)
    # ------------------------------------------------------------------

    def proofread_srt(
        self,
        srt_path: str,
        brand_name: str,
    ) -> bool:
        """Proofread an SRT file for brand name correctness.

        Checks that *brand_name* appears in the SRT with consistent and
        correct spelling.  If the brand name is mentioned in the SRT but
        misspelled, returns ``False``.

        This is a local heuristic check (no LLM call) that:
        1. Verifies *brand_name* is present if expected.
        2. Checks for common misspellings (Levenshtein distance ≤ 2 for
           names ≥ 5 chars, exact match for shorter names).

        Parameters
        ----------
        srt_path:
            Path to the SRT file.
        brand_name:
            Expected brand name to verify.

        Returns
        -------
        bool
            ``True`` if the brand name is correctly spelled (or absent,
            which means no brand mention to check). ``False`` if a
            misspelling is detected.
        """
        if not os.path.isfile(srt_path):
            logger.error("proofread_srt: file not found: %s", srt_path)
            return False

        with open(srt_path, encoding="utf-8") as fh:
            content = fh.read()

        # Strip SRT timestamps and sequence numbers for text-only analysis
        text = self._strip_srt_metadata(content)

        if not brand_name:
            return True

        # If brand name exactly matches somewhere, it's fine
        if brand_name.lower() in text.lower():
            return True

        # Check for near-miss misspellings (fuzzy match)
        return self._check_brand_spelling(text, brand_name)

    # ------------------------------------------------------------------
    # One-stop: TTS → ASR → SRT
    # ------------------------------------------------------------------

    def generate_all(
        self,
        text: str,
        voice: str = DEFAULT_VOICE,
        output_dir: str = "",
    ) -> dict[str, str]:
        """Run the full TTS → ASR → SRT pipeline.

        Parameters
        ----------
        text:
            Text content to synthesize.
        voice:
            Edge-TTS voice identifier.
        output_dir:
            Directory for all output files.

        Returns
        -------
        dict[str, str]
            Mapping of output type to file path:
            - ``"mp3"``: path to generated MP3
            - ``"json"``: path to Whisper JSON transcription
            - ``"srt"``: path to generated SRT file
        """
        if not output_dir:
            raise ValueError("output_dir must not be empty")

        os.makedirs(output_dir, exist_ok=True)

        # 1. TTS
        mp3_path = os.path.join(output_dir, "output.mp3")
        self.generate_tts(text, voice=voice, output_path=mp3_path)

        # 2. ASR
        transcription = self.transcribe_audio(mp3_path)

        # 3. Write Whisper JSON for reference
        json_path = os.path.join(output_dir, "transcription.json")
        with open(json_path, "w", encoding="utf-8") as fh:
            json.dump(transcription, fh, ensure_ascii=False, indent=2)

        # 4. SRT
        srt_path = os.path.join(output_dir, "output.srt")
        self.generate_srt(transcription, output_path=srt_path)

        return {
            "mp3": os.path.abspath(mp3_path),
            "json": os.path.abspath(json_path),
            "srt": os.path.abspath(srt_path),
        }

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _seconds_to_srt_time(seconds: float) -> str:
        """Convert seconds to SRT timestamp format ``HH:MM:SS,mmm``.

        Rounds to whole milliseconds *before* decomposing: rounding the
        fractional part alone could emit ``,1000`` (e.g. 11.9996s →
        ``00:00:11,1000``), which is not a valid SRT timestamp and some players
        reject the cue.
        """
        total_ms = max(0, round(seconds * 1000))
        hours, rem = divmod(total_ms, 3_600_000)
        minutes, rem = divmod(rem, 60_000)
        secs, millis = divmod(rem, 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

    @staticmethod
    def _strip_srt_metadata(content: str) -> str:
        """Remove SRT sequence numbers and timestamps, keeping only text."""
        lines = content.split("\n")
        text_lines: list[str] = []
        for line in lines:
            stripped = line.strip()
            # Skip empty lines, sequence numbers (pure digits), and timestamps
            if not stripped:
                continue
            if re.match(r"^\d+$", stripped):
                continue
            if re.match(r"\d{2}:\d{2}:\d{2},\d{3}\s*-->\s*\d{2}:\d{2}:\d{2},\d{3}", stripped):
                continue
            text_lines.append(stripped)
        return " ".join(text_lines)

    @staticmethod
    def _check_brand_spelling(text: str, brand_name: str) -> bool:
        """Check that *brand_name* is spelled correctly in *text*.

        Returns ``True`` if no misspelling is found, ``False`` if a
        near-miss is detected.
        """
        # Extract all word-like tokens from the text
        words = re.findall(r"[\w\u4e00-\u9fff]+", text, re.UNICODE)

        # For short brand names (<=4 chars), require exact match
        if len(brand_name) <= 4:
            for word in words:
                if word.lower() != brand_name.lower() and _is_similar(word, brand_name, max_dist=1):
                    return False
            return True

        # For longer brand names, check with Levenshtein distance ≤ 2
        for word in words:
            if word.lower() == brand_name.lower():
                continue  # exact match, fine
            if _is_similar(word, brand_name, max_dist=2):
                return False  # near-miss → misspelling

        return True


# ---------------------------------------------------------------------------
# Module-level helper functions
# ---------------------------------------------------------------------------


def _levenshtein_distance(s1: str, s2: str) -> int:
    """Compute Levenshtein edit distance between two strings."""
    if len(s1) < len(s2):
        return _levenshtein_distance(s2, s1)

    if len(s2) == 0:
        return len(s1)

    prev_row = list(range(len(s2) + 1))
    for i, c1 in enumerate(s1):
        curr_row = [i + 1]
        for j, c2 in enumerate(s2):
            cost = 0 if c1.lower() == c2.lower() else 1
            curr_row.append(
                min(
                    curr_row[j] + 1,  # insertion
                    prev_row[j + 1] + 1,  # deletion
                    prev_row[j] + cost,  # substitution
                )
            )
        prev_row = curr_row

    return prev_row[-1]


def _is_similar(word: str, brand_name: str, max_dist: int = 2) -> bool:
    """Check if *word* is a near-miss of *brand_name* (case-insensitive)."""
    if abs(len(word) - len(brand_name)) > max_dist:
        return False
    return _levenshtein_distance(word.lower(), brand_name.lower()) <= max_dist
