"""
report_generator.py — Orchestration layer for the Spectra analysis pipeline.

Calls each specialist service in order, aggregates results, computes an
idea-specific viability score, and assembles the final AnalysisReport including
go_to_market_steps, accept_reasons, and reject_reasons.

All sub-services return instantly (local logic only). Each step is timed and
logged so any unexpected slowness is immediately visible.

Python 3.8 compatible.
"""

import hashlib
import logging
import random
import time
from typing import Any, Dict, List

from models.schemas import (
    AnalysisReport,
    CompetitorInfo,
    FinancialProjection,
    IdeaInput,
    MarketSignal,
    RiskItem,
)
from services.competitor_analyzer import find_competitors
from services.financial_model import project_financials
from services.market_intel import analyze_market
from services.risk_engine import analyze_risks

logger = logging.getLogger(__name__)


# ── Deterministic RNG ──────────────────────────────────────────────────────────

def _make_rng(idea: IdeaInput) -> random.Random:
    seed_str = (
        f"{idea.name}|{idea.description}|{idea.domain}|{idea.stage}"
        f"|{idea.team_size}|{idea.funding_goal}"
    )
    seed_int = int(hashlib.md5(seed_str.encode()).hexdigest(), 16) % (2 ** 31)
    return random.Random(seed_int)


# ── Scoring ────────────────────────────────────────────────────────────────────

_DOMAIN_BONUS: Dict[str, int] = {
    "AI": 10, "SaaS": 10,
    "HealthTech": 8,
    "FinTech": 5, "SpaceTech": 5, "CleanTech": 5,
    "EdTech": 3, "Gaming": 3, "E-commerce": 3, "AgriTech": 3,
}

_STAGE_BONUS: Dict[str, int] = {
    "idea": 0, "mvp": 5, "growth": 10,
}


def _compute_overall_score(
    idea: IdeaInput,
    competitors: List[CompetitorInfo],
    market_signals: List[MarketSignal],
    financials: List[FinancialProjection],
    risks: List[RiskItem],
    rng: random.Random,
) -> int:
    """Compute the composite viability score (0-100) per the spec.

    Base: 40-60 random
    + domain_bonus
    - competition_penalty (based on avg competitor similarity)
    + stage_bonus
    + team_bonus
    + funding_bonus
    Clamped 0-100.
    """
    # Base score: 40-60 random (seeded, so same idea → same base)
    score = rng.uniform(40.0, 60.0)

    # Domain bonus
    domain = idea.domain or "SaaS"
    score += _DOMAIN_BONUS.get(domain, 3)

    # Competition penalty: use average similarity of top competitors as a proxy
    if competitors:
        avg_sim = sum(c.similarity_score for c in competitors) / len(competitors)
        # High similarity (≥0.75) = many strong competitors → -15
        # Medium (≥0.55) = some competition → -5
        # Low (<0.55) = sparse field → no penalty
        if avg_sim >= 0.75:
            score -= 15
        elif avg_sim >= 0.55:
            score -= 5

    # Stage bonus
    stage = idea.stage if idea.stage in _STAGE_BONUS else "idea"
    score += _STAGE_BONUS[stage]

    # Team bonus
    team = idea.team_size or 1
    if team >= 5:
        score += 5
    elif team < 3:
        score -= 5

    # Funding bonus
    goal = idea.funding_goal or 0.0
    if goal > 1_000_000:
        score += 5
    elif goal < 200_000:
        score -= 5

    # Market signal boost: high-growth market adds up to +5
    if market_signals:
        avg_val = sum(s.value for s in market_signals) / len(market_signals)
        score += round((avg_val - 50.0) / 10.0, 1)  # ±5 range

    # Financial health: profitable year 5 = +5, loss = -3
    if financials:
        last = financials[-1]
        score += 5.0 if last.profit > 0 else -3.0

    # Risk penalty: high average severity hurts
    if risks:
        avg_sev = sum(r.severity for r in risks) / len(risks)
        score -= round((avg_sev - 2.5) * 2.0, 1)  # severity 5 → -5, severity 1 → +3

    return int(max(0, min(100, round(score))))


# ── Verdict ────────────────────────────────────────────────────────────────────

def _build_verdict(idea: IdeaInput, score: int, competitors: List[CompetitorInfo]) -> str:
    """Build a plain-English verdict that references the actual idea."""
    domain = idea.domain or "this space"
    name   = idea.name or "this idea"
    top_competitor = competitors[0].name if competitors else "established players"

    if score >= 80:
        return (
            f"'{name}' has strong potential. The {domain} market is active, "
            f"your timing looks good, and there's room to differentiate from players like {top_competitor}. "
            "Your biggest job now is execution — get your first 10 paying customers as fast as possible."
        )
    if score >= 65:
        return (
            f"'{name}' is a viable idea, but you'll need to work hard to stand out. "
            f"Competitors like {top_competitor} are already in {domain}, so you need a very clear answer "
            "to the question: 'Why would a customer pick you over them?' Find that answer before you scale."
        )
    if score >= 50:
        return (
            f"'{name}' could work, but there are real challenges ahead. "
            f"The {domain} space is competitive and the path to profitability is longer than average. "
            "Before spending more money, validate that real customers will pay for your specific solution "
            "— not just a version of it."
        )
    if score >= 35:
        return (
            f"Be careful with '{name}'. The market has significant obstacles, "
            f"and {top_competitor} and others are well-established in {domain}. "
            "This doesn't mean it's impossible, but you'll need a very specific niche where you can win, "
            "and you'll need to be lean with your spending until you find it."
        )
    return (
        f"'{name}' faces major headwinds right now. "
        f"The {domain} space is either very crowded, very risky, or both — and your current setup "
        "makes it hard to compete. Consider a significant pivot to a narrower problem, a different customer segment, "
        "or a different domain before investing further."
    )


# ── Go-to-market steps ─────────────────────────────────────────────────────────

_GTM_TEMPLATES: Dict[str, List[str]] = {
    "AI": [
        "1. Build a simple demo (even a fake UI backed by manual work) and share it in 3 AI communities (Reddit r/MachineLearning, Twitter/X, Product Hunt). Aim for 100 signups in week 1.",
        "2. Talk to 50 potential users this month. Ask: 'What's the most painful part of your current workflow that you'd pay to fix?' Let their answers shape your first real feature.",
        "3. Launch a free tier or 14-day trial. Make it effortless to start — no credit card, no sales call. Your first 100 users should be able to get value within 5 minutes.",
        "4. Find 5 businesses that would pay $200-500/month for your AI tool and personally onboard each one. Use their feedback to build your enterprise pricing tier.",
        "5. Publish a monthly case study showing a real result ('Company X saved 10 hours/week'). This content will do more for your sales pipeline than any ad campaign.",
    ],
    "HealthTech": [
        "1. Identify 10 private clinics or independent doctors who are not yet using digital tools. Call them directly. Offer a free 3-month pilot with a clear outcome metric (e.g., 20% reduction in no-shows).",
        "2. Partner with a well-known medical professional or hospital for credibility. Even a small pilot generates a case study that opens doors with larger health systems.",
        "3. Navigate regulation early: consult a healthcare regulatory lawyer to understand whether you need FDA clearance, and if so, start the process now rather than after product launch.",
        "4. Build a HIPAA-compliant infrastructure from day one (or equivalent regulation in your country). This is not optional — it's table stakes for any health data product.",
        "5. Start a LinkedIn content series where your team shares genuine insights about the healthcare problem you're solving. Build an audience of 1,000 healthcare professionals who trust you before you ask them to buy.",
    ],
    "FinTech": [
        "1. Define the single most painful financial problem your target customer faces (not 10 problems — one). Build the simplest possible solution to that one problem and charge for it.",
        "2. Partner with a Banking-as-a-Service provider (Synapse, Treasury Prime, or equivalent in your region) to handle licensing while you focus on product and customers.",
        "3. Recruit 20 beta users from your personal network. Offer them lifetime discounts in exchange for weekly feedback calls and permission to use their results as case studies.",
        "4. Attend 3 fintech events or accelerator demo days in the next 6 months. Half your best early customers will come from people you meet in person.",
        "5. Set up fraud monitoring and compliance checks before your 1,000th user, not after. Retroactively cleaning up fraud or compliance issues is 10x harder than preventing them.",
    ],
    "EdTech": [
        "1. Pick one specific learner type (e.g., 'working professionals who want to learn Python in 30 days') and build everything for them. Resist the temptation to serve everyone.",
        "2. Offer a 'cohort-based' version first (a live group learning experience) before investing in the automated platform. Cohorts are faster to build, generate better feedback, and have higher completion rates.",
        "3. Partner with 2-3 employers in your domain to agree to interview graduates of your program. Job placement is the best marketing for an edtech product.",
        "4. Publish free content (YouTube videos, blog posts) that solves small problems for your target learner. This builds trust and generates organic sign-ups before you spend on ads.",
        "5. Charge upfront for your first cohort. If people won't pay before they experience your product, they won't pay after either. Use early revenue to fund the next iteration.",
    ],
    "SaaS": [
        "1. Write down the 3 biggest reasons a potential customer would say no to buying your product. Build features that eliminate those objections. This is more valuable than adding new features.",
        "2. Create a 5-minute product demo video and put it on your homepage. Most B2B buyers make their decision before they ever talk to a salesperson.",
        "3. Find 10 potential customers on LinkedIn. Send them a personalised message offering a free 30-minute 'product feedback session'. This is your most valuable sales call — you're learning AND selling simultaneously.",
        "4. Set up a free trial with automatic email onboarding sequences. Track whether users reach your 'activation moment' (the point where they first get real value). Optimise relentlessly for that moment.",
        "5. Ask your first 10 customers for referrals. B2B SaaS grows primarily through word of mouth in the early years. A referral from a happy customer closes 5x faster than a cold lead.",
    ],
    "E-commerce": [
        "1. Before building a full store, test demand with a simple landing page. Run $200 in Facebook/Instagram ads targeting your ideal customer. If people don't click 'Buy Now', figure out why before investing in inventory.",
        "2. Source your first 20 orders manually — buy inventory yourself, pack boxes yourself, and deliver them yourself if needed. You'll learn more about your customers' expectations from these 20 orders than from any market research.",
        "3. Build an email list of 500 people before your official launch. Offer a discount or free gift for signing up. These early subscribers will be your most loyal customers.",
        "4. Negotiate with 3 micro-influencers (5,000-50,000 followers) in your niche to post honest reviews in exchange for free product. This generates authentic content and initial sales.",
        "5. Invest in photography and copywriting before investing in ads. The number one reason e-commerce stores fail is bad product images and unclear descriptions. People can't touch your product — your photos are your product.",
    ],
    "AgriTech": [
        "1. Visit 20 farms in person in the next 60 days. Observe what problems they face daily, not what they tell you in a survey. The real pain point is usually different from what farmers describe over the phone.",
        "2. Partner with one agricultural co-operative or farmer producer organisation (FPO). They have the distribution network and farmer trust that takes years to build independently.",
        "3. Build your product to work on a 2G connection and an entry-level Android phone. The farmer using your product may have never used an app before. Every step must be obvious.",
        "4. Offer your first 50 farmers a money-back guarantee tied to a measurable outcome (e.g., '10% higher yield or your money back'). This eliminates the risk barrier to adoption.",
        "5. Get your first government or NGO partnership. AgriTech companies that have a government endorsement grow 3x faster in India and other emerging markets because farmers trust official bodies.",
    ],
    "SpaceTech": [
        "1. Identify 5 commercial customers (agriculture companies, insurance firms, logistics companies) who need satellite data or launch services today. Close a paid pilot with at least one of them before your next funding round.",
        "2. Apply for ISRO IN-SPACe, NASA SBIR, or ESA BIC funding immediately. Non-dilutive government grants are the best way to fund early R&D in space without giving away equity.",
        "3. Build relationships with 2-3 launch providers now, even if your first launch is 2 years away. Launch slots get booked 18 months in advance and early relationships get better pricing.",
        "4. Hire or partner with someone who has previously worked at ISRO, NASA, or a major aerospace company. Their network and regulatory knowledge is worth more than any technology advantage in year 1.",
        "5. Start a technical blog or newsletter documenting your development process. The space community is small and tight-knit. Thought leadership content builds the relationships that turn into partnerships and customers.",
    ],
    "Gaming": [
        "1. Build a playable prototype in 2 weeks and share it with 50 people. Watch them play it without explaining anything. Every moment of confusion or frustration is a design problem to fix.",
        "2. Start a TikTok and YouTube channel showing your development process today — before the game is finished. The game dev community loves watching games being built. 10,000 followers = 1,000 day-one downloads.",
        "3. Launch an open beta on itch.io or Steam Early Access to get real players before spending money on marketing. Early players give better feedback than friends and family.",
        "4. Identify the 5 most popular games in your genre and play 50 hours of each. Write down every mechanic you'd improve. Your game must be better than existing options in at least 3 specific ways.",
        "5. Build a Discord community from your first 100 players. Your most engaged community members will create content, recruit new players, and give you instant feedback on every update.",
    ],
    "CleanTech": [
        "1. Identify one industrial customer (factory, warehouse, property developer) who has publicly committed to carbon reduction targets. Offer them a free audit and a pilot proposal. One design partner is worth 100 investor meetings.",
        "2. Research and apply for clean energy grants in your country. In India, MNRE and DST offer significant grants. In the US, the IRA created billions in clean energy incentives. This money doesn't require giving away equity.",
        "3. Calculate your product's ROI for a customer in concrete terms (e.g., 'saves $2,400/year in electricity for a 1,000 sq ft office'). Lead every conversation with this number. Sustainability alone won't close deals.",
        "4. Partner with a solar installer, EV fleet operator, or property manager as a channel partner. They already have the customer relationships and just need a better product to sell.",
        "5. Get your product certified by a recognised standards body (BIS in India, UL in the US, CE in Europe). Certification is often required for government procurement and large enterprise deals.",
    ],
}

_DEFAULT_GTM = [
    "1. Build a landing page describing your solution and run $200 in targeted ads to test interest before building anything.",
    "2. Talk to 50 potential customers this month. Ask them about their current pain, not about your solution.",
    "3. Build the simplest possible version of your product and charge for it from day one.",
    "4. Find 3 early adopters who will co-design the product with you in exchange for lifetime discounts.",
    "5. Measure one key metric (daily active users, revenue, or customer retention) and review it every week.",
]


# ── Accept / Reject reasons ────────────────────────────────────────────────────

def _build_accept_reasons(idea: IdeaInput, score: int, market_signals: List[MarketSignal]) -> List[str]:
    domain = idea.domain or "this space"
    name   = idea.name or "this idea"
    reasons = []

    if score >= 60:
        reasons.append(
            f"Strong market timing — the {domain} sector is attracting significant VC investment and "
            "growing search interest, which means the market is being educated by others' spending."
        )
    if idea.team_size and idea.team_size >= 3:
        reasons.append(
            f"The team has {idea.team_size} members, which suggests the founders are not doing this alone. "
            "Multi-founder teams have significantly higher survival rates than solo founders."
        )
    if idea.stage in ("mvp", "growth"):
        stage_map = {"mvp": "a working MVP", "growth": "a product already in growth stage"}
        reasons.append(
            f"The idea is past the concept phase — there's already {stage_map[idea.stage]}. "
            "Investors prefer to back ideas that have moved beyond a deck."
        )
    if market_signals and any(s.value >= 75 for s in market_signals):
        reasons.append(
            f"At least one key market signal (growth rate or VC activity) scores above 75/100 for {domain}, "
            "indicating this is a 'hot' space right now and exit opportunities may be available."
        )
    if idea.funding_goal and idea.funding_goal >= 500_000:
        reasons.append(
            f"The funding ask of ${idea.funding_goal:,.0f} is realistic for a seed-stage {domain} startup "
            "and gives enough runway to reach meaningful milestones."
        )
    if not reasons:
        reasons.append(
            f"'{name}' addresses a real problem in {domain}. If the founding team executes well and finds "
            "product-market fit, there is a path to a meaningful business."
        )
    return reasons[:4]


def _build_reject_reasons(idea: IdeaInput, score: int, competitors: List[CompetitorInfo]) -> List[str]:
    domain = idea.domain or "this space"
    name   = idea.name or "this idea"
    reasons = []

    if competitors:
        top = competitors[0]
        reasons.append(
            f"'{top.name}' ({top.funding_stage}) is already well-funded and operating in {domain}. "
            "An investor needs to understand why customers would choose '{name}' over an established player. "
            "Without a clear, defensible differentiator, this is a risky bet."
        )
    if score < 55:
        reasons.append(
            f"The overall viability score ({score}/100) suggests significant challenges. "
            "A score below 55 means multiple risk factors are stacked against the idea simultaneously — "
            "competition, market readiness, or financial sustainability."
        )
    if idea.stage == "idea":
        reasons.append(
            "The idea is still at concept stage with no evidence of customer interest or willingness to pay. "
            "Most investors prefer to see at least a prototype or early customer conversations before committing."
        )
    if not idea.team_size or idea.team_size < 2:
        reasons.append(
            "A solo founder is one of the top red flags for investors. Building a startup is extremely hard alone — "
            "there's no one to fill skills gaps, no one to challenge decisions, and key-person risk is very high."
        )
    if idea.funding_goal and idea.funding_goal < 100_000:
        reasons.append(
            f"The funding goal of ${idea.funding_goal:,.0f} is very low for a {domain} startup. "
            "This could signal the founders are underestimating the capital required to reach milestones, "
            "which is a warning sign about financial planning."
        )
    if not reasons:
        reasons.append(
            f"'{name}' is entering a competitive space. Without clear evidence of customer demand and a "
            f"defensible advantage in {domain}, it's hard to justify the investment risk."
        )
    return reasons[:4]


# ── Public API ─────────────────────────────────────────────────────────────────

def generate_full_report(idea: IdeaInput) -> AnalysisReport:
    """Run the Spectra analysis pipeline and return a fully populated report.

    All sub-services use local logic — no network I/O, no Ollama.
    The entire report completes in well under 100 ms.

    Each stage is individually timed and logged. Failures degrade gracefully
    to empty lists rather than aborting the report.

    Args:
        idea: The startup idea to analyse.

    Returns:
        A fully populated AnalysisReport. Never raises.
    """
    t_total = time.perf_counter()
    print(f"\n[Spectra] Starting analysis for: '{idea.name}' ({idea.domain} / {idea.stage})")

    rng = _make_rng(idea)

    # ── Stage 1: Competitors ───────────────────────────────────────────────────
    t0 = time.perf_counter()
    try:
        competitors = find_competitors(idea)
    except Exception as exc:  # noqa: BLE001
        logger.error("generate_full_report: find_competitors failed — %s", exc)
        competitors = []
    print(f"[Spectra]   competitors     : {len(competitors)} results  ({(time.perf_counter()-t0)*1000:.1f} ms)")

    # ── Stage 2: Market signals ────────────────────────────────────────────────
    t0 = time.perf_counter()
    try:
        market_signals = analyze_market(idea)
    except Exception as exc:  # noqa: BLE001
        logger.error("generate_full_report: analyze_market failed — %s", exc)
        market_signals = []
    print(f"[Spectra]   market_signals  : {len(market_signals)} signals  ({(time.perf_counter()-t0)*1000:.1f} ms)")

    # ── Stage 3: Risks ─────────────────────────────────────────────────────────
    t0 = time.perf_counter()
    try:
        risks = analyze_risks(idea, competitors, market_signals)
    except Exception as exc:  # noqa: BLE001
        logger.error("generate_full_report: analyze_risks failed — %s", exc)
        risks = []
    print(f"[Spectra]   risks           : {len(risks)} items  ({(time.perf_counter()-t0)*1000:.1f} ms)")

    # ── Stage 4: Financials ────────────────────────────────────────────────────
    t0 = time.perf_counter()
    try:
        financials = project_financials(idea)
    except Exception as exc:  # noqa: BLE001
        logger.error("generate_full_report: project_financials failed — %s", exc)
        financials = []
    print(f"[Spectra]   financials      : {len(financials)} years  ({(time.perf_counter()-t0)*1000:.1f} ms)")

    # ── Stage 5: Score + verdict ───────────────────────────────────────────────
    t0 = time.perf_counter()
    try:
        overall_score = _compute_overall_score(
            idea, competitors, market_signals, financials, risks, rng
        )
        verdict = _build_verdict(idea, overall_score, competitors)
    except Exception as exc:  # noqa: BLE001
        logger.error("generate_full_report: scoring failed — %s", exc)
        overall_score = 50
        verdict = "Analysis incomplete — an error occurred during scoring."
    print(f"[Spectra]   scoring         : {overall_score}/100  ({(time.perf_counter()-t0)*1000:.1f} ms)")

    # ── Stage 6: GTM + investor reasoning ────────────────────────────────────
    t0 = time.perf_counter()
    domain = idea.domain or "SaaS"
    go_to_market_steps = _GTM_TEMPLATES.get(domain, _DEFAULT_GTM)
    accept_reasons     = _build_accept_reasons(idea, overall_score, market_signals)
    reject_reasons     = _build_reject_reasons(idea, overall_score, competitors)
    print(f"[Spectra]   gtm+reasoning   : built  ({(time.perf_counter()-t0)*1000:.1f} ms)")

    total_ms = (time.perf_counter() - t_total) * 1000
    print(f"[Spectra] Total time: {total_ms:.1f} ms\n")

    report = AnalysisReport(
        idea=idea,
        competitors=competitors,
        market_signals=market_signals,
        financials=financials,
        risks=risks,
        overall_score=overall_score,
        verdict=verdict,
        go_to_market_steps=go_to_market_steps,
        accept_reasons=accept_reasons,
        reject_reasons=reject_reasons,
    )

    logger.info(
        "generate_full_report: completed '%s' — score=%d  total=%.1f ms",
        idea.name, overall_score, total_ms,
    )
    return report


def report_to_dict(report: AnalysisReport) -> Dict[str, Any]:
    """Serialise an AnalysisReport to a plain Python dict for JSON responses.

    Args:
        report: The report to serialise.

    Returns:
        A dict representation of the report. Never raises.
    """
    try:
        return report.model_dump()
    except AttributeError:
        # Pydantic v1 fallback
        return report.dict()
    except Exception as exc:  # noqa: BLE001
        logger.error("report_to_dict: serialisation error — %s", exc)
        return {"error": "Serialisation failed", "detail": str(exc)}
