"""
main.py — FastAPI application entry point for the Spectra backend.

Exposes the analysis pipeline over HTTP so the Vite/React frontend
(running at http://localhost:5173) can request reports in real time.

Run with:
    cd backend && uvicorn main:app --reload --port 8000

Python 3.8 compatible.
"""

import logging
from typing import Any, Dict, List, Optional

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from models.schemas import AnalysisReport, IdeaInput
from services.report_generator import generate_full_report, report_to_dict

# ── Logging ────────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ── App & CORS ─────────────────────────────────────────────────────────────────

app = FastAPI(
    title="Spectra AI Engine",
    description="Startup intelligence platform — local LLM-powered analysis.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",   # Vite dev server
        "http://127.0.0.1:5173",   # same, numeric form
        "http://localhost:3000",   # Create-React-App fallback
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Supported domains ──────────────────────────────────────────────────────────

_SUPPORTED_DOMAINS: List[str] = [
    "AI",
    "HealthTech",
    "FinTech",
    "EdTech",
    "CleanTech",
    "SaaS",
    "E-commerce",
    "Gaming",
    "AgriTech",
    "SpaceTech",
]

# ── Startup event ──────────────────────────────────────────────────────────────

@app.on_event("startup")
async def on_startup() -> None:
    """Log a startup banner when the Uvicorn server is ready."""
    print("━" * 56)
    print("  Spectra AI Engine started on http://localhost:8000")
    print("━" * 56)


# ── Request / response models ──────────────────────────────────────────────────

class QuickScoreRequest(BaseModel):
    """Minimal request body for the /api/quick-score endpoint."""

    name: str
    description: str
    domain: str
    stage: Optional[str] = "idea"
    team_size: Optional[int] = None
    funding_goal: Optional[float] = None


class QuickScoreResponse(BaseModel):
    """Condensed response for the /api/quick-score endpoint."""

    overall_score: int
    verdict: str
    top_risk: str


class HealthResponse(BaseModel):
    """Response schema for the /api/health endpoint."""

    status: str
    version: str


# ── Endpoints ──────────────────────────────────────────────────────────────────

@app.post("/api/analyze", response_model=None)
async def analyze(idea: IdeaInput) -> Dict[str, Any]:
    """Run the full Spectra analysis pipeline for a startup idea.

    Accepts an IdeaInput JSON body, orchestrates all four analysis
    services (competitors, market, risks, financials), computes an
    overall score, and returns the complete AnalysisReport as JSON.

    Args:
        idea: The startup idea to analyse (parsed from request body).

    Returns:
        A JSON object matching the AnalysisReport schema.

    Raises:
        HTTPException 422: If the request body fails Pydantic validation.
        HTTPException 500: If report generation raises an unexpected error.
    """
    try:
        report: AnalysisReport = generate_full_report(idea)
        return report_to_dict(report)
    except ValueError as exc:
        logger.warning("/api/analyze: validation error — %s", exc)
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:  # noqa: BLE001
        logger.error("/api/analyze: unexpected error — %s", exc)
        raise HTTPException(
            status_code=500,
            detail=f"Analysis failed: {exc}",
        )


@app.post("/api/quick-score", response_model=QuickScoreResponse)
async def quick_score(body: QuickScoreRequest) -> QuickScoreResponse:
    """Return a fast viability score without the full report payload.

    Internally calls generate_full_report but only returns the score,
    verdict, and the single highest-severity risk — suitable for a
    lightweight preview card in the frontend.

    Args:
        body: Minimal startup description (name, description, domain).

    Returns:
        overall_score, verdict, and top_risk description.

    Raises:
        HTTPException 422: If required fields are missing or invalid.
        HTTPException 500: On unexpected internal errors.
    """
    try:
        idea = IdeaInput(
            name=body.name,
            description=body.description,
            domain=body.domain,
            stage=body.stage or "idea",
            team_size=body.team_size,
            funding_goal=body.funding_goal,
        )
        report: AnalysisReport = generate_full_report(idea)

        # Pick the highest-severity risk for the preview card.
        top_risk = "No significant risks identified."
        if report.risks:
            worst = max(report.risks, key=lambda r: r.severity)
            top_risk = f"[{worst.category}] {worst.description}"

        return QuickScoreResponse(
            overall_score=report.overall_score,
            verdict=report.verdict,
            top_risk=top_risk,
        )
    except ValueError as exc:
        logger.warning("/api/quick-score: validation error — %s", exc)
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:  # noqa: BLE001
        logger.error("/api/quick-score: unexpected error — %s", exc)
        raise HTTPException(
            status_code=500,
            detail=f"Quick score failed: {exc}",
        )


@app.get("/api/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Liveness probe for load balancers, Docker health checks, and CI.

    Returns:
        ``{"status": "ok", "version": "1.0.0"}``
    """
    return HealthResponse(status="ok", version="1.0.0")


@app.get("/api/domains", response_model=List[str])
async def list_domains() -> List[str]:
    """Return the list of industry domains the platform supports.

    The frontend uses this to populate the domain selector dropdown
    without hard-coding values in the UI layer.

    Returns:
        A JSON array of domain name strings.
    """
    return _SUPPORTED_DOMAINS


# ── Dev entry point ────────────────────────────────────────────────────────────

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,           # auto-reload on file saves during development
        log_level="info",
    )
