"""
financial_model.py — Five-year financial projection engine for Spectra.

Generates domain- and stage-aware projections with per-idea randomised variation
and plain-English notes. No external API calls, no Ollama, no network I/O.
Completes in <1 ms.

Python 3.8 compatible.
"""

import hashlib
import logging
import random
from typing import Dict, List

from models.schemas import FinancialProjection, IdeaInput

logger = logging.getLogger(__name__)

_BASE_YEAR = 2025

# ── Domain-specific revenue multipliers ──────────────────────────────────────
# Higher = faster-growing / higher-margin market.
_DOMAIN_MULTIPLIER: Dict[str, float] = {
    "AI":         1.7,
    "HealthTech": 1.3,
    "FinTech":    1.5,
    "EdTech":     1.2,
    "CleanTech":  1.3,
    "SaaS":       1.6,
    "E-commerce": 1.2,
    "Gaming":     1.35,
    "AgriTech":   1.1,
    "SpaceTech":  1.45,
}

# ── Domain-specific gross margin benchmarks (fraction, e.g. 0.75 = 75%) ──────
_DOMAIN_MARGIN: Dict[str, float] = {
    "AI":         0.75,  # High-margin software
    "SaaS":       0.73,
    "FinTech":    0.60,
    "EdTech":     0.65,
    "HealthTech": 0.50,  # Mix of software + services/hardware
    "Gaming":     0.55,
    "CleanTech":  0.38,  # Hardware + installation costs
    "E-commerce": 0.30,  # Low-margin fulfilment
    "AgriTech":   0.40,
    "SpaceTech":  0.45,
}

# ── Stage-based cost-per-head (annual USD) ─────────────────────────────────────
_COST_PER_HEAD: Dict[str, float] = {
    "idea":    85_000.0,
    "mvp":    105_000.0,
    "growth": 135_000.0,
}

# ── Stage-based year-1 revenue as fraction of funding goal ────────────────────
_REV_FRACTION: Dict[str, float] = {
    "idea":   0.06,
    "mvp":    0.18,
    "growth": 0.40,
}

# ── Stage-based revenue CAGR ──────────────────────────────────────────────────
_CAGR: Dict[str, float] = {
    "idea":   1.95,  # ~95% YoY from near-zero base
    "mvp":    1.65,  # ~65% YoY
    "growth": 1.40,  # ~40% YoY
}

# ── Year notes ────────────────────────────────────────────────────────────────
_LOSS_NOTE = (
    "You'll likely lose money this year — that's completely normal. "
    "Startups typically spend more than they earn in the early years to build the product and find customers. "
    "Focus on learning and reaching your first 10 paying customers."
)
_BREAKEVEN_NOTE = (
    "This is your break-even point. Revenue covers costs for the first time. "
    "It's a huge milestone — but don't celebrate too early, margins can still be thin. "
    "Keep a close eye on cash flow."
)
_PROFIT_NOTE = (
    "You should be profitable by now. This means the business can sustain itself without raising more money. "
    "Time to reinvest profits into growth and start thinking about scaling."
)
_STRONG_PROFIT_NOTE = (
    "Strong profitability. If you've reached this point, investors and acquirers will be very interested. "
    "Focus on expanding into new markets or deepening your product moat."
)


def _make_rng(idea: IdeaInput) -> random.Random:
    seed_str = f"{idea.name}|{idea.description}|{idea.domain}|{idea.stage}|{idea.team_size}|{idea.funding_goal}"
    seed_int = int(hashlib.md5(seed_str.encode()).hexdigest(), 16) % (2 ** 31)
    return random.Random(seed_int)


def project_financials(idea: IdeaInput) -> List[FinancialProjection]:
    """Generate conservative 5-year financial projections with domain-specific
    margins and per-idea randomised variation.

    Uses domain-aware multipliers, gross margin benchmarks, and stage-keyed
    growth rates. No external calls. Completes in under 1 ms.

    Args:
        idea: The startup idea to model.

    Returns:
        A list of exactly five FinancialProjection objects (years 1–5).
        Never raises.
    """
    try:
        domain = idea.domain or "SaaS"
        stage  = idea.stage if idea.stage in _COST_PER_HEAD else "idea"
        team   = max(idea.team_size or 2, 1)
        goal   = idea.funding_goal or 300_000.0

        rng = _make_rng(idea)

        domain_mult  = _DOMAIN_MULTIPLIER.get(domain, 1.3)
        cost_head    = _COST_PER_HEAD[stage]
        margin       = _DOMAIN_MARGIN.get(domain, 0.55)

        # Per-idea variation: ±10% on base revenue and cost
        rev_noise  = rng.uniform(0.90, 1.10)
        cost_noise = rng.uniform(0.92, 1.08)

        base_expenses = round(team * cost_head * 1.3 * cost_noise, 2)  # 30% overhead
        base_revenue  = round(goal * _REV_FRACTION[stage] * domain_mult * rev_noise, 2)
        cagr          = _CAGR[stage] * rng.uniform(0.92, 1.08)  # ±8% on growth rate

        projections: List[FinancialProjection] = []
        prev_profitable = False
        for i in range(5):
            year     = _BASE_YEAR + i
            revenue  = round(base_revenue  * (cagr   ** i), 2)
            expenses = round(base_expenses * (1.22   ** i), 2)  # costs grow ~22% YoY

            # Adjust expenses by gross margin: cost of goods is (1 - margin) of revenue
            cogs     = round(revenue * (1.0 - margin), 2)
            opex     = expenses
            total_expenses = round(cogs + opex, 2)
            profit   = round(revenue - total_expenses, 2)

            if profit < 0 and expenses > 0:
                runway = round(goal / (expenses / 12.0), 1)
            else:
                runway = 0.0

            # Plain-English note
            if profit < 0:
                note = _LOSS_NOTE
            elif profit >= 0 and not prev_profitable:
                note = _BREAKEVEN_NOTE
                prev_profitable = True
            elif profit > base_expenses * 0.5:
                note = _STRONG_PROFIT_NOTE
            else:
                note = _PROFIT_NOTE

            projections.append(FinancialProjection(
                year=year,
                revenue=revenue,
                expenses=total_expenses,
                profit=profit,
                runway_months=runway,
                note=note,
            ))

        logger.info(
            "project_financials: %d projections for domain=%s stage=%s idea='%s'",
            len(projections), domain, stage, idea.name,
        )
        return projections

    except Exception as exc:  # noqa: BLE001
        logger.error("project_financials: unexpected error — %s", exc)
        return [
            FinancialProjection(
                year=_BASE_YEAR + i,
                revenue=float(50_000 * (i + 1)),
                expenses=float(120_000),
                profit=float(50_000 * (i + 1) - 120_000),
                runway_months=max(0.0, round(300_000 / 10_000.0 - i * 3, 1)),
                note=_LOSS_NOTE if i < 2 else _PROFIT_NOTE,
            )
            for i in range(5)
        ]
