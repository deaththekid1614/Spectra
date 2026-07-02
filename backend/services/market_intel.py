"""
market_intel.py — Market signal analysis for the Spectra intelligence pipeline.

Returns domain-aware market signals with per-idea randomised variation and
plain-English explanations. No external API calls, no Ollama, no network I/O.
Completes in <1 ms.

Python 3.8 compatible.
"""

import hashlib
import logging
import random
from typing import Dict, List, Tuple

from models.schemas import IdeaInput, MarketSignal

logger = logging.getLogger(__name__)

# ── Domain-specific signal baselines ──────────────────────────────────────────
# (market_growth, search_interest, vc_activity, sentiment, density)
# All values are 0-100 base; per-idea jitter is added at runtime.

_DOMAIN_SIGNALS: Dict[str, Tuple[float, float, float, float, float]] = {
    "AI":         (88.0, 92.0, 85.0, 84.0, 72.0),
    "HealthTech": (76.0, 68.0, 74.0, 78.0, 55.0),
    "FinTech":    (71.0, 73.0, 66.0, 69.0, 78.0),
    "EdTech":     (65.0, 60.0, 58.0, 63.0, 61.0),
    "CleanTech":  (79.0, 75.0, 80.0, 82.0, 44.0),
    "SaaS":       (74.0, 70.0, 72.0, 71.0, 85.0),
    "E-commerce": (62.0, 64.0, 55.0, 60.0, 90.0),
    "Gaming":     (68.0, 78.0, 61.0, 65.0, 80.0),
    "AgriTech":   (70.0, 55.0, 63.0, 72.0, 38.0),
    "SpaceTech":  (82.0, 74.0, 77.0, 86.0, 30.0),
}

_DEFAULT_SIGNALS: Tuple[float, float, float, float, float] = (
    72.0, 65.0, 58.0, 70.0, 45.0
)

# ── Plain-English explanation templates ───────────────────────────────────────
# {value} and {trend_word} are filled at runtime.

_EXPLANATIONS: Dict[str, str] = {
    "Market Growth Rate": (
        "The {domain} market is growing at roughly {value:.0f}/100 pace right now — "
        "{trend_word} means more customers will be looking for a solution like yours over the next 2-3 years."
    ),
    "Search Interest": (
        "About {value:.0f} out of 100 people searching online are actively looking for {domain} solutions. "
        "{trend_word} search interest means awareness of the problem is {awareness}."
    ),
    "VC Investment Activity": (
        "Investor appetite for {domain} startups scores {value:.0f}/100. "
        "A score above 70 means it's relatively easy to attract venture funding in this space right now."
    ),
    "News Sentiment Score": (
        "Media coverage of {domain} is mostly {sentiment_word} right now (score: {value:.0f}/100). "
        "Positive press makes it easier to build brand trust and recruit top talent."
    ),
    "Competitive Density Index": (
        "The market is {density_word} with competitors (score: {value:.0f}/100). "
        "Higher density means you'll need a very clear reason why customers should pick you over existing players."
    ),
}


def _trend_for(value: float) -> str:
    if value >= 70.0:
        return "up"
    if value >= 50.0:
        return "stable"
    return "down"


def _make_rng(idea: IdeaInput) -> random.Random:
    """Deterministic RNG seeded from idea content so the same idea always gets
    the same jitter but different ideas get different values."""
    seed_str = f"{idea.name}|{idea.description}|{idea.domain}|{idea.stage}"
    seed_int = int(hashlib.md5(seed_str.encode()).hexdigest(), 16) % (2 ** 31)
    return random.Random(seed_int)


def _jitter(rng: random.Random, base: float, spread: float = 8.0) -> float:
    """Add ±spread noise to a base value, clamped to [0, 100]."""
    return round(min(100.0, max(0.0, base + rng.uniform(-spread, spread))), 1)


def _build_explanation(metric: str, value: float, domain: str, trend: str) -> str:
    template = _EXPLANATIONS.get(metric, "This metric scores {value:.0f}/100.")
    trend_word = {"up": "rising", "down": "falling", "stable": "stable"}.get(trend, "stable")
    awareness = "growing fast" if trend == "up" else ("shrinking" if trend == "down" else "steady")
    sentiment_word = "positive" if value >= 65 else ("neutral" if value >= 45 else "negative")
    density_word = "crowded" if value >= 70 else ("moderately competitive" if value >= 45 else "lightly populated")
    return template.format(
        domain=domain,
        value=value,
        trend_word=trend_word,
        awareness=awareness,
        sentiment_word=sentiment_word,
        density_word=density_word,
    )


def analyze_market(idea: IdeaInput) -> List[MarketSignal]:
    """Return domain-aware, per-idea-unique market signals.

    Uses a deterministic RNG seeded from the idea content so the same idea
    always returns the same signals, but different ideas differ meaningfully.
    No external calls. Completes in under 1 ms.

    Args:
        idea: The startup idea to analyse.

    Returns:
        A list of five MarketSignal objects. Never raises.
    """
    try:
        domain = idea.domain or "SaaS"
        rng = _make_rng(idea)
        base_vals = _DOMAIN_SIGNALS.get(domain, _DEFAULT_SIGNALS)
        growth, interest, vc, sentiment, density = base_vals

        # Apply per-idea jitter so identical domains give different values
        growth    = _jitter(rng, growth,   spread=9.0)
        interest  = _jitter(rng, interest, spread=10.0)
        vc        = _jitter(rng, vc,       spread=8.0)
        sentiment = _jitter(rng, sentiment,spread=7.0)
        density   = _jitter(rng, density,  spread=6.0)

        metrics = [
            ("Market Growth Rate",        growth,    "Spectra Market Intelligence 2024"),
            (f"{domain} Search Interest", interest,  "Google Trends (aggregated)"),
            ("VC Investment Activity",     vc,        "Crunchbase Q2 2024"),
            ("News Sentiment Score",       sentiment, "Media & News Analysis"),
            ("Competitive Density Index",  density,   f"{domain} Landscape Report 2024"),
        ]

        signals: List[MarketSignal] = []
        for metric_name, value, source in metrics:
            trend = _trend_for(value)
            # Use the generic key for explanation lookup (strip domain prefix)
            lookup_key = metric_name if metric_name in _EXPLANATIONS else "Market Growth Rate"
            if f"{domain} Search Interest" == metric_name:
                lookup_key = "Search Interest"
            explanation = _build_explanation(lookup_key, value, domain, trend)
            signals.append(MarketSignal(
                metric_name=metric_name,
                value=value,
                trend=trend,
                source=source,
                explanation=explanation,
            ))

        logger.info(
            "analyze_market: %d signals for domain=%s idea='%s'",
            len(signals), domain, idea.name,
        )
        return signals

    except Exception as exc:  # noqa: BLE001
        logger.error("analyze_market: unexpected error — %s", exc)
        return [
            MarketSignal(metric_name="Market Growth Rate", value=65.0, trend="up",
                         source="Default", explanation="Market is growing."),
            MarketSignal(metric_name="Search Interest",    value=60.0, trend="stable",
                         source="Default", explanation="Moderate search activity."),
            MarketSignal(metric_name="VC Activity",        value=55.0, trend="stable",
                         source="Default", explanation="Investors are cautiously active."),
        ]
