"""
schemas.py — Pydantic data models for the Spectra analysis pipeline.

All models use strict type annotations so that FastAPI can auto-generate
OpenAPI docs and validate both inbound requests and outbound responses
without extra glue code.

Python 3.8 compatible: uses typing.List / typing.Optional instead of
the built-in generics (list[...] / dict[...]) that require Python 3.9+.
"""

from typing import Dict, List, Optional
from pydantic import BaseModel, Field


# ── Input ──────────────────────────────────────────────────────────────────────

class IdeaInput(BaseModel):
    """Startup idea submitted by the user for analysis."""

    name: str = Field(..., description="Name of the startup idea or project")
    description: str = Field(..., description="Detailed description of the idea")
    domain: str = Field(..., description="Industry domain (e.g., AI, HealthTech, FinTech)")
    stage: str = Field(..., description="Current stage: idea, mvp, or growth")
    team_size: Optional[int] = Field(None, description="Number of team members")
    funding_goal: Optional[float] = Field(None, description="Funding goal in USD")


# ── Competitor Intelligence ────────────────────────────────────────────────────

class CompetitorInfo(BaseModel):
    """A single competitor identified during market research."""

    name: str
    website: Optional[str] = None
    similarity_score: float = Field(..., ge=0, le=1, description="Similarity score 0-1")
    funding_stage: Optional[str] = None
    description: Optional[str] = None


# ── Market Signals ─────────────────────────────────────────────────────────────

class MarketSignal(BaseModel):
    """A single quantitative or qualitative market data point."""

    metric_name: str
    value: float
    trend: str = Field(..., pattern="^(up|down|stable)$")
    source: str
    explanation: Optional[str] = Field(None, description="Plain-English explanation of what this number means")


# ── Financial Projections ──────────────────────────────────────────────────────

class FinancialProjection(BaseModel):
    """Projected P&L and runway for a single calendar year."""

    year: int
    revenue: float
    expenses: float
    profit: float
    runway_months: float
    note: Optional[str] = Field(None, description="Plain-English context for this year's numbers")


# ── Risk Assessment ────────────────────────────────────────────────────────────

class RiskItem(BaseModel):
    """A single identified risk factor with a mitigation suggestion."""

    category: str
    severity: int = Field(..., ge=1, le=5)
    description: str
    mitigation: Optional[str] = None


# ── Full Analysis Report ───────────────────────────────────────────────────────

class AnalysisReport(BaseModel):
    """Complete Spectra intelligence report for a startup idea."""

    idea: IdeaInput
    competitors: List[CompetitorInfo]
    market_signals: List[MarketSignal]
    financials: List[FinancialProjection]
    risks: List[RiskItem]
    overall_score: int = Field(..., ge=0, le=100)
    verdict: str
    go_to_market_steps: List[str] = Field(
        default_factory=list,
        description="Ordered list of 5 practical steps to launch this idea",
    )
    accept_reasons: List[str] = Field(
        default_factory=list,
        description="Reasons an investor might say YES to this idea",
    )
    reject_reasons: List[str] = Field(
        default_factory=list,
        description="Reasons an investor might say NO to this idea",
    )
