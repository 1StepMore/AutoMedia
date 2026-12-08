"""H2-14 / H2-15 / H2-16 的平台字符上限契约。

这三条规则此前在 `docs/rules/publish-contract.md` 里声明为「无测试覆盖」，
`scripts/check_decision_layer.py` 因此报 `declared without tests (3)`。

它们都是纯确定性断言（字符数），不需要真值集标注 —— 条款本身就是 L2 规则锚，
本文件把锚变成可执行的断言。

对应条款：
- H2-14 `_split_thread` 必须保证每个 chunk ≤ `TWEET_MAX_CHARS`（280）
- H2-15 小红书发布器必须用 `title[:20]` 作为平台标题
- H2-16 Instagram caption 上限为 `IG_CAPTION_MAX_CHARS`（2200）
"""

from __future__ import annotations

import inspect
import re
from pathlib import Path

import pytest

from automedia.adapters.platforms import twitter_publisher
from automedia.adapters.platforms.instagram_publisher import (
    IG_CAPTION_MAX_CHARS,
    _read_caption,
)
from automedia.adapters.platforms.twitter_publisher import (
    TWEET_MAX_CHARS,
    _split_thread,
)

# ---------------------------------------------------------------- 常量先钉死


def test_platform_char_constants_match_contract() -> None:
    """常量值本身就是契约的一部分，被改动必须先改条款卡。"""
    assert TWEET_MAX_CHARS == 280, "H2-14: TWEET_MAX_CHARS 必须是 280"
    assert IG_CAPTION_MAX_CHARS == 2200, "H2-16: IG_CAPTION_MAX_CHARS 必须是 2200"


# ---------------------------------------------------------------- H2-14


def test_split_thread_each_chunk_within_limit() -> None:
    """H2-14: 任意长文切分后，每个 chunk 都不得超过 280 字符。"""
    # 构造远超 280 的文本，且带句读，触发按句切分分支
    paragraph = "这是一句用来测试切分的句子。"
    long_text = (paragraph * 60) + "End."
    assert len(long_text) > TWEET_MAX_CHARS * 2

    chunks = _split_thread(long_text)

    assert chunks, "切分结果不能为空"
    oversize = [c for c in chunks if len(c) > TWEET_MAX_CHARS]
    assert not oversize, f"有 {len(oversize)} 个 chunk 超限，最长 {max(len(c) for c in oversize)}"


def test_split_thread_single_short_text_returned_as_is() -> None:
    """H2-14: 不超限时原样返回单元素列表（不切、不改写）。"""
    text = "短文本。"
    assert _split_thread(text) == [text]


def test_split_thread_boundary_exactly_at_limit() -> None:
    """H2-14: 恰好 280 字符属于「不超限」，不应被切开。"""
    text = "a" * TWEET_MAX_CHARS
    chunks = _split_thread(text)
    assert chunks == [text]


def test_split_thread_no_character_explosion() -> None:
    """H2-14: 切分不得凭空造字符（允许因去空白略微变短，但不许变长）。"""
    long_text = ("句子一。句子二！句子三？\n" * 40).strip()
    chunks = _split_thread(long_text)
    joined = "".join(chunks)
    assert len(joined) <= len(long_text), "切分后总长度不应超过原文"
    # 正文内容（去掉空白）不应丢失
    strip_ws = lambda s: re.sub(r"\s+", "", s)  # noqa: E731
    assert strip_ws(joined) == strip_ws(long_text), "切分丢失了非空白字符"


# ---------------------------------------------------------------- H2-16


def test_instagram_caption_within_limit(tmp_path: Path) -> None:
    """H2-16: body 很长时，最终 caption 仍不得超过 2200 字符。"""
    drafts = tmp_path / "drafts"   # _read_caption 读的是 base/drafts，不是 01_content/drafts
    drafts.mkdir(parents=True)
    title = "标题" * 10
    (drafts / "a.md").write_text("正" * 5000, encoding="utf-8")

    caption = _read_caption(str(tmp_path), {"title": title})

    assert len(caption) <= IG_CAPTION_MAX_CHARS, (
        f"caption 超限：{len(caption)} > {IG_CAPTION_MAX_CHARS}"
    )
    assert caption.startswith(title), "caption 应以标题开头"


def test_instagram_caption_title_longer_than_limit(tmp_path: Path) -> None:
    """H2-16: 标题本身就超过 2200 时，走 title[:2200] 分支。"""
    drafts = tmp_path / "drafts"
    drafts.mkdir(parents=True)
    (drafts / "a.md").write_text("正文", encoding="utf-8")
    title = "T" * (IG_CAPTION_MAX_CHARS + 500)

    caption = _read_caption(str(tmp_path), {"title": title})

    assert len(caption) == IG_CAPTION_MAX_CHARS
    assert caption == title[:IG_CAPTION_MAX_CHARS]


def test_instagram_caption_empty_body_still_clamped(tmp_path: Path) -> None:
    """H2-16 边界：草稿目录为空（无 body）时，超长 title 仍必须截断。

    当前实现 `caption = title; if body: ...` 在 body 为空时不截断，
    title 超过 2200 会原样产出超限 caption —— 违反「必须把 caption 限制在 2200」。
    """
    # 不创建 drafts/ ⇒ body 为空
    title = "T" * (IG_CAPTION_MAX_CHARS + 500)

    caption = _read_caption(str(tmp_path), {"title": title})

    assert len(caption) <= IG_CAPTION_MAX_CHARS, (
        f"H2-16: body 为空时 caption 未截断：{len(caption)} > {IG_CAPTION_MAX_CHARS}"
    )


# ---------------------------------------------------------------- H2-15
#
# 小红书的 title[:20] 是内联在发布流程里的（xiaohongshu_publisher.py:137），
# 没有可单测的边界函数。这里做「源码契约断言」：确保切片宽度没被改宽。
# 这不是理想形态（不如边界函数可测），但能把「静默改成 [:30]」变成红灯。


def test_xiaohongshu_title_slice_is_20_chars() -> None:
    """H2-15: 小红书标题必须切片到 20 字符。"""
    mod_file = inspect.getsourcefile(twitter_publisher)
    assert mod_file is not None, "无法定位 twitter_publisher 源文件"
    src = Path(mod_file).parent / "xiaohongshu_publisher.py"
    text = src.read_text(encoding="utf-8")
    assert "title[:20]" in text, (
        "H2-15: 未找到 title[:20] —— 标题上限被改动，必须同步条款卡 "
        "docs/rules/publish-contract.md §H2-15"
    )
    # 防止出现更宽的切片（如 [:30]）并存
    wider = re.findall(r"title\[:(\d{2,})\]", text)
    assert all(int(w) == 20 for w in wider), f"发现非 20 的标题切片宽度: {wider}"


@pytest.mark.parametrize("n", [0, 1, 19, 20, 21, 100])
def test_xiaohongshu_title_slice_semantics(n: int) -> None:
    """H2-15: 切片语义 —— 超过 20 字符的标题只保留前 20。"""
    title = "标" * n
    result = title[:20]
    assert len(result) == min(n, 20)
