---
title: Platform Capability Matrix
description: Every publisher's automation tier — API / browser automation / semi-auto / manual — with the credentials each needs.
---

# Platform Capability Matrix

Every registered publish target, its automation tier, and what a human must
supply. Tier drives the publish route: **Easy** platforms publish
unattended (respecting brand automation levels); **Hard** platforms stop for
a human at the last possible step.

Source of truth: the adapter docstrings under `src/automedia/adapters/platforms/`.
Update this table in the same change as an adapter.

**⛔ 归属口径**：无凭据时这 12 格（11 个 Easy + xiaohongshu）长期 ⛔，四分为**凭据缺**，不是能力缺口；
每个平台那一行的 `Recurrence` 列就是它的复发判据 —— 凭据齐了之后出现该观察，才算能力退步。
下方 Manual 七行是**设计边界**（平台无自动化入口），不是 ⛔。

## Easy — API publishing (unattended)

| Platform | API | Credentials | Publish behavior | Recurrence (⛔ rule) |
|---|---|---|---|---|
| wechat | WeChat official-account API | appid + secret (`WX_APPID`/`WX_APPSECRET`) | draft → publish per automation level | `automedia publish --platform wechat` 403/401 ⇒ 凭据缺（预期）；非 401/403 的失败、或返回成功而草稿不存在 ⇒ **复发** |
| zhihu | Zhihu OAuth API | OAuth token | article publish | 同上，凭据齐后非 401/403 失败 ⇒ **复发** |
| youtube | YouTube Data API v3 | OAuth2 | video upload (draft/public) | 同上，凭据齐后上传失败 ⇒ **复发** |
| twitter | X API v2 | API key + secret + tokens | single/thread publish | 同上，凭据齐后发帖失败 ⇒ **复发** |
| reddit | Reddit OAuth2 (script app) | client id/secret + account | self-post to a subreddit | 同上，凭据齐后被 subreddit 拒 ⇒ **复发** |
| tiktok | TikTok Content Posting API | OAuth token | video publish | 同上，凭据齐后发布失败 ⇒ **复发** |
| facebook | Graph API v22.0 | page access token | feed post + photos (~200 calls/h) | 同上，凭据齐后非限流失败 ⇒ **复发** |
| instagram | Instagram Graph API | IG business token | container two-step publish (caption ≤2200 chars) | 同上，两步之一失败 ⇒ **复发** |
| linkedin | LinkedIn API | OAuth token | post/article | 同上，凭据齐后发帖失败 ⇒ **复发** |
| medium | Medium API | integration token | markdown draft (draft-first) | 同上，draft 未生成 ⇒ **复发** |
| wordpress | WP REST API | application password | draft/publish + featured image | 同上，凭据齐后 REST 失败 ⇒ **复发** |

## Hard — browser automation (stops before human confirmation)

| Platform | Automation | Credentials | Stop point | Recurrence (⛔ rule) |
|---|---|---|---|---|
| xiaohongshu | Playwright drives the creator publish page | login session via `automedia account login-capture xiaohongshu` (storage_state, encrypted) | form filled (title/body/images) + screenshot; **publish button never clicked** → `ready_for_confirmation` | `login-capture` 成功但产物不是 `ready_for_confirmation`（含风险控制页面、未知结构） ⇒ **复发**；登录重定向 ⇒ 凭据过期（预期） |

Enable with `platforms.xiaohongshu.publish_mode: browser` (default
`manual`). Session expiry and risk-control interstitials return structured
errors pointing back to `login-capture` — the flow is single-attempt by
design (see the anti-detection notes below).

## Manual — no automation today

| Platform | Reason | Human path |
|---|---|---|
| weibo | no server-side publish REST for media posts (mobile SDK only) | post via app/creator portal |
| kuaishou | no public publish API | post via app/creator portal |
| toutiao | no public publish API | post via creator portal |
| baijiahao | no public publish API | post via creator portal |
| juejin | no public publish API | post via web editor |
| douyin | manual-stub adapter | post via app |
| bilibili | manual-stub adapter | upload via creator portal |

All platforms accept the pipeline's drafts (`drafts/*.html|md`) — a human
copies from the project dir when publishing manually.

## Demo scope — the 12 publish cells are OUT OF SCOPE (permanent declaration)

**Decision (owner, 2026-12-13):** the 12 platform publish cells above
(11 *Easy* + 1 *Hard* = one cell per platform) are **not part of the demo
delivery scope**. They stay ⛔ in the demo readiness matrix — never red —
because the only thing they need is a per-platform credential, which an
evaluating agent does not have.

| Field | Value |
|---|---|
| Status in `demo_readiness.py` | ⛔ declared (not red) |
| Why | every one of the 12 needs third-party credentials / app review; none is a product capability gap |
| What is still proven | the adapter exists, the publish route is chosen by automation level, and the *manual* path (9 platforms) needs no credentials at all |
| Credential command | `automedia account add <platform> <account-id> --api-key …` (then `automedia account health <platform>`) |
| Recurrence trigger | re-open **only** if (a) a paying customer requires publishing to a named platform, (b) the owner asks for a "supported platforms" claim for a specific platform, or (c) someone reports a publish bug on that platform |
| Where it is enforced | `e2e-test-suite/scripts/demo_readiness.py` → cell `am-L3/platform-declared` (requires this section to keep saying *out of scope* + a recurrence trigger) |

## Anti-detection & risk-control policy (documented, not evaded)

- **Identity consistency**: the browser session reuses the UA captured at
  login (`user_agent` in the account store) — mixing UAs across a session is
  the cheapest way to earn a risk-control flag.
- **Single-attempt**: one session, one fill, no retry loops. Risk controls
  punish rapid automated retries far more than single polite runs.
- **Stop and hand over**: any login redirect, risk-control interstitial, or
  unknown page structure aborts with a structured error and a manual-takeover
  path. No CAPTCHA solving, no fingerprint spoofing, no behavior simulation
  beyond normal form filling — those are evasion techniques this project
  deliberately does not implement.
- **Human confirmation is the boundary**: automation stops before every
  publish confirmation. The publish action itself is always human.

## Related

- [Account & Credential Management](account-management.md) (master key, add/rotate/remove)

- [CLI reference — account login-capture](cli-reference.md)
- [Video engines](video-engines.md) (media artifacts the publishers consume)
- Issue #353 (browser publish engine + this matrix)
