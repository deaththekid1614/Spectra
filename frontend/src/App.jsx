import { useState, useEffect } from 'react';
import { Activity, BarChart2, FileText, Zap, AlertCircle, CheckCircle, Loader2 } from 'lucide-react';
import { analyzeIdea, getHealth } from './services/api.js';
import Dashboard from './components/Dashboard.jsx';
import ReportViewer from './components/ReportViewer.jsx';
import CompetitorMap from './components/CompetitorMap.jsx';
import MarketSignals from './components/MarketSignals.jsx';
import FinancialModel from './components/FinancialModel.jsx';
import RiskAnalysis from './components/RiskAnalysis.jsx';

// ── Constants ──────────────────────────────────────────────────────────────────

const STORAGE_KEY = 'spectra_reports';

const DOMAINS = [
  'AI', 'HealthTech', 'FinTech', 'EdTech', 'CleanTech',
  'SaaS', 'E-commerce', 'Gaming', 'AgriTech', 'SpaceTech',
];

const STAGES = [
  { value: 'idea',   label: 'Idea — concept stage' },
  { value: 'mvp',    label: 'MVP — early product'   },
  { value: 'growth', label: 'Growth — scaling'      },
];

// ── Shared input class ─────────────────────────────────────────────────────────

const inputCls =
  'w-full bg-gray-700 border border-gray-600 rounded-lg px-4 py-3 text-white ' +
  'placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500 ' +
  'transition-colors';

// ── Score colour ───────────────────────────────────────────────────────────────

function scoreColor(score) {
  if (score >= 80) return 'text-green-400';
  if (score >= 60) return 'text-yellow-400';
  if (score >= 40) return 'text-orange-400';
  return 'text-red-400';
}

function scoreHex(score) {
  if (score >= 80) return '#22c55e';
  if (score >= 60) return '#eab308';
  if (score >= 40) return '#f97316';
  return '#ef4444';
}

// ── Component ──────────────────────────────────────────────────────────────────

export default function App() {
  const [activeTab, setActiveTab] = useState('analyze');
  const [report,    setReport]    = useState(null);
  const [loading,   setLoading]   = useState(false);
  const [error,     setError]     = useState(null);
  const [backendOk, setBackendOk] = useState(null);

  const [pastReports, setPastReports] = useState(() => {
    try { return JSON.parse(localStorage.getItem(STORAGE_KEY)) || []; }
    catch { return []; }
  });

  // Form state — managed here so the form is fully inline (no IdeaForm import needed)
  const [form, setForm] = useState({
    name: '', description: '', domain: 'AI',
    stage: 'idea', team_size: '', funding_goal: '',
  });
  const [touched, setTouched] = useState({ name: false, description: false });

  // ── Backend health check ───────────────────────────────────────────────────
  useEffect(() => {
    getHealth().then(({ data, error: err }) => {
      setBackendOk(!err && data?.status === 'ok');
    });
  }, []);

  // ── Persist reports ────────────────────────────────────────────────────────
  function saveReport(newReport) {
    const entry = {
      id:        Date.now(),
      name:      newReport.idea?.name || 'Unnamed',
      score:     newReport.overall_score,
      timestamp: new Date().toLocaleString(),
      report:    newReport,
    };
    const updated = [entry, ...pastReports].slice(0, 20);
    setPastReports(updated);
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(updated)); } catch { /* quota */ }
  }

  // ── Form handlers ──────────────────────────────────────────────────────────
  function handleChange(e) {
    const { name, value } = e.target;
    setForm(prev => ({ ...prev, [name]: value }));
  }

  function handleBlur(e) {
    const { name } = e.target;
    if (name === 'name' || name === 'description') {
      setTouched(prev => ({ ...prev, [name]: true }));
    }
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setTouched({ name: true, description: true });
    if (!form.name.trim() || !form.description.trim()) return;

    setLoading(true);
    setError(null);

    const { data, error: err } = await analyzeIdea({
      name:         form.name.trim(),
      description:  form.description.trim(),
      domain:       form.domain,
      stage:        form.stage,
      team_size:    form.team_size    ? parseInt(form.team_size, 10)  : null,
      funding_goal: form.funding_goal ? parseFloat(form.funding_goal) : null,
    });

    setLoading(false);
    if (err) { setError(err); return; }

    setReport(data);
    saveReport(data);
    setActiveTab('dashboard');
  }

  const nameError = touched.name        && !form.name.trim();
  const descError = touched.description && !form.description.trim();
  const canSubmit = form.name.trim() && form.description.trim();

  // ── Render ─────────────────────────────────────────────────────────────────
  return (
    <div className="min-h-screen bg-gray-900 text-gray-100">

      {/* Spinner keyframes */}
      <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>

      {/* ── Header ──────────────────────────────────────────────────────────── */}
      <header className="bg-gray-800 border-b border-gray-700 px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Activity size={26} className="text-blue-400" />
          <span className="text-2xl font-bold text-blue-400">Spectra</span>
          <span className="text-sm text-gray-400 ml-2">Startup Intelligence Platform</span>
        </div>

        {/* Backend badge */}
        <div className={`flex items-center gap-1.5 text-sm font-medium px-3 py-1.5 rounded-full border ${
          backendOk === null
            ? 'text-gray-400 border-gray-600 bg-gray-700'
            : backendOk
            ? 'text-green-400 border-green-800 bg-green-900/30'
            : 'text-red-400 border-red-800 bg-red-900/30'
        }`}>
          {backendOk === null ? (
            <><span className="w-2 h-2 rounded-full bg-gray-500" />Connecting…</>
          ) : backendOk ? (
            <><span className="w-2 h-2 rounded-full bg-green-400" />Backend online</>
          ) : (
            <><span className="w-2 h-2 rounded-full bg-red-400" />Backend offline</>
          )}
        </div>
      </header>

      {/* ── Navigation ──────────────────────────────────────────────────────── */}
      <nav className="bg-gray-800 border-b border-gray-700 px-4 flex gap-1 pt-2">
        {[
          { id: 'analyze',   label: 'Analyze',   icon: Zap      },
          { id: 'dashboard', label: 'Dashboard', icon: BarChart2 },
          { id: 'reports',   label: 'Reports',   icon: FileText  },
        ].map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => setActiveTab(id)}
            className={`flex items-center gap-2 px-4 py-2 rounded-t-lg text-sm font-medium transition-colors outline-none ${
              activeTab === id
                ? 'bg-gray-700 text-white border border-b-0 border-gray-600'
                : 'text-gray-400 hover:text-white'
            }`}
          >
            <Icon size={14} />
            {label}
          </button>
        ))}
      </nav>

      {/* ── Content ─────────────────────────────────────────────────────────── */}
      <main className="max-w-6xl mx-auto p-6">

        {/* ══ ANALYZE TAB ══ */}
        {activeTab === 'analyze' && (
          <div>
            <h2 className="text-3xl font-bold mb-2">Analyze Your Idea</h2>
            <p className="text-gray-400 mb-6">
              Describe your startup and let the AI engine evaluate market conditions,
              competition, financials, and risks.
            </p>

            {/* Offline warning */}
            {backendOk === false && (
              <div className="bg-red-900/40 border border-red-700 rounded-lg px-4 py-3 mb-5 flex items-center gap-3 text-sm text-red-300">
                <AlertCircle size={16} className="shrink-0 text-red-400" />
                <span>
                  Backend is offline.{' '}
                  <code className="bg-red-900/60 px-1.5 py-0.5 rounded text-red-200 text-xs">
                    cd backend &amp;&amp; uvicorn main:app --reload
                  </code>
                </span>
              </div>
            )}

            {/* Error banner */}
            {error && (
              <div className="bg-red-900/50 border border-red-700 rounded-lg px-4 py-3 mb-5 flex items-start gap-3 text-sm text-red-200">
                <AlertCircle size={16} className="shrink-0 text-red-400 mt-0.5" />
                <div>
                  <strong className="text-red-300">Analysis failed: </strong>
                  {error}
                </div>
              </div>
            )}

            {/* Loading state */}
            {loading ? (
              <div className="bg-gray-800 rounded-xl shadow-lg border border-gray-700 p-12 text-center">
                <Loader2
                  size={48}
                  className="mx-auto mb-6 text-blue-500"
                  style={{ animation: 'spin 1s linear infinite' }}
                />
                <p className="text-xl font-semibold mb-2">Analyzing your idea…</p>
                <p className="text-gray-400 text-sm max-w-md mx-auto">
                  The AI engine is researching competitors, market trends, and generating
                  financial projections. This may take 60–120 seconds.
                </p>
              </div>
            ) : (
              /* ── Inline form ── */
              <form onSubmit={handleSubmit} className="bg-gray-800 rounded-xl shadow-lg p-6 flex flex-col gap-4">

                {/* Startup Name */}
                <div>
                  <label className="block text-gray-300 font-medium mb-1">
                    Startup Name <span className="text-red-400">*</span>
                  </label>
                  <input
                    name="name"
                    value={form.name}
                    onChange={handleChange}
                    onBlur={handleBlur}
                    placeholder="e.g., NeuroFlow"
                    className={`${inputCls} ${nameError ? 'border-red-500 focus:ring-red-500' : ''}`}
                  />
                  {nameError && <p className="mt-1 text-xs text-red-400">Name is required.</p>}
                </div>

                {/* Description */}
                <div>
                  <label className="block text-gray-300 font-medium mb-1">
                    Description <span className="text-red-400">*</span>
                  </label>
                  <textarea
                    name="description"
                    value={form.description}
                    onChange={handleChange}
                    onBlur={handleBlur}
                    placeholder="Describe your idea in detail..."
                    rows={4}
                    className={`${inputCls} resize-y ${descError ? 'border-red-500 focus:ring-red-500' : ''}`}
                  />
                  {descError && <p className="mt-1 text-xs text-red-400">Description is required.</p>}
                </div>

                {/* Domain + Stage */}
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-gray-300 font-medium mb-1">Domain</label>
                    <select name="domain" value={form.domain} onChange={handleChange} className={inputCls}>
                      {DOMAINS.map(d => <option key={d} value={d}>{d}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="block text-gray-300 font-medium mb-1">Stage</label>
                    <select name="stage" value={form.stage} onChange={handleChange} className={inputCls}>
                      {STAGES.map(s => <option key={s.value} value={s.value}>{s.label}</option>)}
                    </select>
                  </div>
                </div>

                {/* Team Size + Funding Goal */}
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-gray-300 font-medium mb-1">
                      Team Size <span className="text-gray-500 font-normal text-xs">(optional)</span>
                    </label>
                    <input
                      name="team_size"
                      type="number"
                      min={1}
                      value={form.team_size}
                      onChange={handleChange}
                      placeholder="Team size"
                      className={inputCls}
                    />
                  </div>
                  <div>
                    <label className="block text-gray-300 font-medium mb-1">
                      Funding Goal (USD) <span className="text-gray-500 font-normal text-xs">(optional)</span>
                    </label>
                    <input
                      name="funding_goal"
                      type="number"
                      min={0}
                      step={10000}
                      value={form.funding_goal}
                      onChange={handleChange}
                      placeholder="Funding goal in USD"
                      className={inputCls}
                    />
                  </div>
                </div>

                {/* Submit */}
                <button
                  type="submit"
                  disabled={!canSubmit}
                  className="bg-blue-600 hover:bg-blue-500 text-white font-bold py-3 px-6 rounded-lg w-full mt-4 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                >
                  🔍 Analyze with AI
                </button>
              </form>
            )}
          </div>
        )}

        {/* ══ DASHBOARD TAB ══ */}
        {activeTab === 'dashboard' && (
          <div>
            <h2 className="text-3xl font-bold mb-2">Analysis Dashboard</h2>
            <p className="text-gray-400 mb-6">
              {report
                ? `Results for: ${report.idea?.name}`
                : 'Submit an idea on the Analyze tab to see your analysis dashboard.'}
            </p>

            {report ? (
              <Dashboard report={report} />
            ) : (
              <div className="bg-gray-800 rounded-xl shadow-lg border border-gray-700 p-16 text-center text-gray-500">
                <BarChart2 size={48} className="mx-auto mb-4 opacity-30" />
                <p className="text-lg font-medium mb-1">No analysis yet</p>
                <p className="text-sm">Submit an idea to see your analysis dashboard.</p>
              </div>
            )}
          </div>
        )}

        {/* ══ REPORTS TAB ══ */}
        {activeTab === 'reports' && (
          <div>
            <h2 className="text-3xl font-bold mb-2">Past Reports</h2>
            <p className="text-gray-400 mb-6">Your last 20 analyses are stored locally in this browser.</p>

            {pastReports.length === 0 ? (
              <div className="bg-gray-800 rounded-xl shadow-lg border border-gray-700 p-16 text-center text-gray-500">
                <FileText size={48} className="mx-auto mb-4 opacity-30" />
                <p className="text-lg font-medium mb-1">No reports yet</p>
                <p className="text-sm">Run an analysis first to see history here.</p>
              </div>
            ) : (
              <div className="flex flex-col gap-3">
                {pastReports.map(entry => (
                  <div
                    key={entry.id}
                    onClick={() => { setReport(entry.report); setActiveTab('dashboard'); }}
                    className="bg-gray-800 border border-gray-700 hover:border-blue-500 rounded-xl px-5 py-4 flex items-center justify-between cursor-pointer transition-colors"
                  >
                    <div>
                      <p className="font-semibold text-white mb-0.5">{entry.name}</p>
                      <p className="text-xs text-gray-500">{entry.timestamp}</p>
                    </div>
                    <div className="text-right">
                      <p className={`text-3xl font-bold ${scoreColor(entry.score)}`}>
                        {entry.score}
                      </p>
                      <p className="text-xs text-gray-500">/ 100</p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
