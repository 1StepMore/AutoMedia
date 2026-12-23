"""Quality gates — all concrete gate implementations are imported here for auto-registration in
GateRegistry.

Gate naming convention: G3-G5 (copy), V0,V1,V2,V4,V6,V7 (video/quality), L1-L4
(lifecycle), D1-D7 (distribution), P1-P4 (repurpose sub-pipelines), H0 (human review).
"""

from structlog import get_logger

# Sub-pipeline repurpose gates (P-series)
# Text-track gates (G3-G5)
from automedia.gates._context import GateContext
from automedia.gates.archive_validation import L2ArchiveValidation
from automedia.gates.brand_cta import G3BrandCTA

# Distribution gates (D-series)
from automedia.gates.distribution import (
    D1Gate,
    D2Gate,
    D3ZhihuRewrite,
    D4Gate,
    D5BilibiliRewrite,
    D6YouTubeGate,
    D7Gate,
)

# HITL gates
from automedia.gates.h0_human_review import H0HumanReviewGate
from automedia.gates.html_hard import G5HtmlHard

# Video-track gates (surviving V-series)
from automedia.gates.lint import V0Lint
from automedia.gates.platform_integrity import L3PlatformIntegrity
from automedia.gates.pre_send_whisper import V2PreSendWhisper

# Lifecycle gates (L1-L4)
from automedia.gates.publish_log_schema import L1PublishLogSchema
from automedia.gates.six_step_hard import V7SixStepHard
from automedia.gates.sub_pipelines import P1WechatGate, P3NewsletterGate, P4BilibiliRepurpose

# Sub-pipeline repurpose gates (P-series)
from automedia.gates.sub_pipelines.p2_twitter import P2TwitterGate
from automedia.gates.subtitle_render import V6SubtitleRender
from automedia.gates.translation_quality import L4TranslationQuality
from automedia.gates.tts_brand_asset import V4TTSBrandAsset
from automedia.gates.vision_qa import V1VisionQA
from automedia.gates.wechat_checklist import G4WechatChecklist

log = get_logger(__name__)

__all__ = [  # noqa: RUF022 - entries grouped by category; order intentional
    # Sub-pipeline repurpose gates
    "P1WechatGate",
    "P2TwitterGate",
    "P3NewsletterGate",
    # Distribution gates
    "D1Gate",
    "D2Gate",
    "D3ZhihuRewrite",
    "D4Gate",
    "D5BilibiliRewrite",
    "D6YouTubeGate",
    "D7Gate",
    # Repurpose gates
    "P4BilibiliRepurpose",
    # Text-track gates (G3-G5)
    "G3BrandCTA",
    "G4WechatChecklist",
    "G5HtmlHard",
    # Video-track gates (surviving V-series)
    "V0Lint",
    "V1VisionQA",
    "V2PreSendWhisper",
    "V4TTSBrandAsset",
    "V6SubtitleRender",
    "V7SixStepHard",
    # Lifecycle gates
    "L1PublishLogSchema",
    "L2ArchiveValidation",
    "L3PlatformIntegrity",
    "L4TranslationQuality",
    # HITL gate
    "H0HumanReviewGate",
    # Context
    "GateContext",
]
