/**
 * api.js — Axios-based API client for the Spectra backend.
 *
 * Every exported function returns a { data, error } envelope so callers
 * never need a try/catch of their own — just check `error !== null`.
 *
 * The backend now returns mock data instantly (<100 ms), so the 5-minute
 * timeout is a safety net rather than an expected wait time.
 */

import axios from 'axios';

// ── Axios instance ─────────────────────────────────────────────────────────────

const client = axios.create({
  baseURL: 'http://localhost:8000',
  timeout: 300_000,  // 5 minutes — generous safety net
  headers: {
    'Content-Type': 'application/json',
    Accept: 'application/json',
  },
});

// ── Request interceptor — log every outbound call ──────────────────────────────

client.interceptors.request.use(
  (config) => {
    const ts = new Date().toISOString().slice(11, 23); // HH:MM:SS.mmm
    console.debug(`[Spectra API →] ${config.method?.toUpperCase()} ${config.url}  ${ts}`);
    config._startTime = Date.now();
    return config;
  },
  (error) => {
    console.error('[Spectra API] Request setup error:', error);
    return Promise.reject(error);
  }
);

// ── Response interceptor — log timing and surface friendly errors ──────────────

client.interceptors.response.use(
  (response) => {
    const elapsed = Date.now() - (response.config._startTime || Date.now());
    console.debug(
      `[Spectra API ←] ${response.status} ${response.config.url}  ${elapsed} ms`
    );
    return response;
  },
  (error) => {
    const elapsed = Date.now() - (error.config?._startTime || Date.now());
    const status  = error.response?.status ?? 'network';

    // Axios timeout produces error.code === 'ECONNABORTED'
    if (error.code === 'ECONNABORTED' || error.message?.includes('timeout')) {
      console.error(`[Spectra API ✗] TIMEOUT after ${elapsed} ms — ${error.config?.url}`);
      // Attach a user-friendly message that safeRequest will surface
      error.userMessage =
        'The analysis is taking longer than expected. Please check that the backend ' +
        'server is running and try again.';
    } else {
      console.error(`[Spectra API ✗] ${status} ${error.config?.url}  ${elapsed} ms`, error);
    }

    return Promise.reject(error);
  }
);

// ── Response envelope helper ───────────────────────────────────────────────────

/**
 * Wrap an Axios promise in a { data, error } envelope.
 *
 * Error priority:
 *   1. Timeout user message (set by the response interceptor)
 *   2. Backend detail field (FastAPI HTTPException)
 *   3. Axios error message
 *   4. Fallback generic string
 *
 * @param {Promise} promise - Axios request promise.
 * @returns {Promise<{ data: any, error: string|null }>}
 */
async function safeRequest(promise) {
  try {
    const response = await promise;
    return { data: response.data, error: null };
  } catch (err) {
    const message =
      err.userMessage ||
      err?.response?.data?.detail ||
      err?.message ||
      'Unknown error — check that the backend is running on localhost:8000.';
    return { data: null, error: message };
  }
}

// ── Public API functions ───────────────────────────────────────────────────────

/**
 * Run the full analysis pipeline for a startup idea.
 *
 * @param {Object} ideaData - Fields: name, description, domain, stage,
 *   team_size (optional), funding_goal (optional).
 * @returns {Promise<{ data: AnalysisReport|null, error: string|null }>}
 */
export async function analyzeIdea(ideaData) {
  return safeRequest(client.post('/api/analyze', ideaData));
}

/**
 * Get a quick viability score without the full report payload.
 *
 * @param {Object} ideaData - Fields: name, description, domain,
 *   and optionally stage, team_size, funding_goal.
 * @returns {Promise<{ data: { overall_score, verdict, top_risk }|null, error: string|null }>}
 */
export async function quickScore(ideaData) {
  return safeRequest(client.post('/api/quick-score', ideaData));
}

/**
 * Check whether the backend is alive.
 *
 * @returns {Promise<{ data: { status: string, version: string }|null, error: string|null }>}
 */
export async function getHealth() {
  return safeRequest(client.get('/api/health'));
}

/**
 * Fetch the list of supported industry domains.
 *
 * @returns {Promise<{ data: string[]|null, error: string|null }>}
 */
export async function getDomains() {
  return safeRequest(client.get('/api/domains'));
}

export default client;
