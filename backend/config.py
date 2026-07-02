"""
config.py — Application-wide settings for Spectra.

Loaded once at import time via a module-level singleton (`settings`).
All values can be overridden with environment variables of the same name
(case-insensitive), or via a `.env` file in the project root.

Example .env:
    OLLAMA_MODEL=mistral:7b
    DATA_DIR=/mnt/fast-ssd/spectra-data
"""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration for the Spectra backend.

    Designed to stay lightweight on an 8 GB / i5 machine:
    defaults target the 8-billion-parameter Llama 3.1 quantised model
    which comfortably fits in RAM alongside the FastAPI process.
    """

    # ── Application ────────────────────────────────────────────────────────
    APP_NAME: str = "Spectra"
    DEBUG: bool = False

    # ── Local LLM via Ollama ───────────────────────────────────────────────
    OLLAMA_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1:8b"

    # Request timeout in seconds for Ollama HTTP calls.
    # Keep generous — an 8b model on CPU can take 30–90 s per completion.
    OLLAMA_TIMEOUT: int = 120

    # ── Storage ────────────────────────────────────────────────────────────
    DATA_DIR: str = "./data"

    # ── Optional third-party keys (leave blank to use mock/fallback) ───────
    # NewsAPI key — https://newsapi.org/  (free tier: 100 req/day)
    NEWS_API_KEY: str = ""

    # GNews API key — https://gnews.io/  (free tier: 100 req/day)
    GNEWS_API_KEY: str = ""

    # ── Pydantic-settings config ───────────────────────────────────────────
    model_config = SettingsConfigDict(
        env_file=".env",          # reads .env from cwd
        env_file_encoding="utf-8",
        case_sensitive=False,     # OLLAMA_URL == ollama_url
        extra="ignore",           # silently ignore unknown env vars
    )

    @property
    def data_path(self) -> Path:
        """Resolved ``DATA_DIR`` as a :class:`pathlib.Path`."""
        return Path(self.DATA_DIR).resolve()


# Module-level singleton — import this everywhere instead of instantiating
# Settings() multiple times.
settings = Settings()
