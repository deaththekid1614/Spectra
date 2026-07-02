import {
  LineChart, Line, BarChart, Bar,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  ResponsiveContainer,
} from 'recharts';
import { TrendingUp, TrendingDown, Minus, Users, DollarSign, AlertTriangle, BarChart2 } from 'lucide-react';

// ── Helpers ────────────────────────────────────────────────────────────────────

function scoreColor(score) {
  if (score >= 80) return '#22c55e';
  if (score >= 60) return '#eab308';
  if (score >= 40) return '#f97316';
  return '#ef4444';
}

function scoreLabel(score) {
  if (score >= 80) return 'Strong';
  if (score >= 60) return 'Moderate';
  if (score >= 40) return 'Challenging';
  return 'High Risk';
}

function severityColor(sev) {
  if (sev >= 5) return '#ef4444';
  if (sev >= 4) return '#f97316';
  if (sev >= 3) return '#eab308';
  if (sev >= 2) return '#6366f1';
  return '#22c55e';
}

function trendIcon(trend) {
  if (trend === 'up')   return <TrendingUp  size={14} color="#22c55e" />;
  if (trend === 'down') return <TrendingDown size={14} color="#ef4444" />;
  return <Minus size={14} color="#9ca3af" />;
}

function fmt(n) {
  if (n == null) return '—';
  if (Math.abs(n) >= 1_000_000) return `$${(n / 1_000_000).toFixed(1)}M`;
  if (Math.abs(n) >= 1_000)     return `$${(n / 1_000).toFixed(0)}K`;
  return `$${n.toFixed(0)}`;
}

const card = {
  backgroundColor: '#1f2937',
  border: '1px solid #374151',
  borderRadius: 12,
  padding: 24,
};

const sectionTitle = {
  fontSize: 16,
  fontWeight: 600,
  marginBottom: 16,
  color: '#e5e7eb',
};

// ── Component ─────────────────────────────────────────────────────────────────

export default function Dashboard({ report }) {
  if (!report) {
    return (
      <div style={{ ...card, textAlign: 'center', padding: 48, color: '#6b7280' }}>
        <BarChart2 size={40} style={{ margin: '0 auto 12px' }} />
        <p style={{ fontSize: 16 }}>No analysis yet.</p>
        <p style={{ fontSize: 14, marginTop: 6 }}>Submit an idea on the Analyze tab to see results here.</p>
      </div>
    );
  }

  const { idea, competitors = [], market_signals = [], financials = [], risks = [], overall_score, verdict } = report;

  // ── Financial chart data ─────────────────────────────────────────────────
  const finData = financials.map(f => ({
    year: String(f.year),
    Revenue:  +(f.revenue  / 1000).toFixed(1),
    Expenses: +(f.expenses / 1000).toFixed(1),
    Profit:   +(f.profit   / 1000).toFixed(1),
  }));

  // ── Market signals chart data ────────────────────────────────────────────
  const mktData = market_signals.map(s => ({
    name: s.metric_name.length > 18 ? s.metric_name.slice(0, 16) + '…' : s.metric_name,
    value: +s.value.toFixed(1),
    trend: s.trend,
  }));

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>

      {/* ── Score + Verdict row ────────────────────────────────────────────── */}
      <div style={{ display: 'grid', gridTemplateColumns: '200px 1fr', gap: 20 }}>

        {/* Score card */}
        <div style={{ ...card, textAlign: 'center', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
          <p style={{ fontSize: 13, color: '#9ca3af', marginBottom: 8 }}>Viability Score</p>
          <p style={{ fontSize: 64, fontWeight: 800, lineHeight: 1, color: scoreColor(overall_score) }}>
            {overall_score}
          </p>
          <p style={{ fontSize: 13, color: '#9ca3af', marginTop: 4 }}>/ 100</p>
          <span style={{
            marginTop: 12, padding: '3px 12px', borderRadius: 20, fontSize: 12, fontWeight: 600,
            backgroundColor: scoreColor(overall_score) + '22',
            color: scoreColor(overall_score),
          }}>
            {scoreLabel(overall_score)}
          </span>
        </div>

        {/* Verdict + idea summary */}
        <div style={card}>
          <p style={sectionTitle}>Verdict</p>
          <p style={{ fontSize: 16, color: '#e5e7eb', lineHeight: 1.6, marginBottom: 16 }}>{verdict}</p>
          <div style={{ display: 'flex', gap: 24, flexWrap: 'wrap' }}>
            {idea?.domain && <Chip label="Domain" value={idea.domain} />}
            {idea?.stage  && <Chip label="Stage"  value={idea.stage}  />}
            {idea?.team_size    && <Chip label="Team"    value={`${idea.team_size} people`} />}
            {idea?.funding_goal && <Chip label="Goal"    value={fmt(idea.funding_goal)} />}
          </div>
        </div>
      </div>

      {/* ── Competitors ───────────────────────────────────────────────────── */}
      {competitors.length > 0 && (
        <div style={card}>
          <p style={sectionTitle}><Users size={15} style={{ display: 'inline', marginRight: 6 }} />Competitors ({competitors.length})</p>
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 14 }}>
              <thead>
                <tr style={{ borderBottom: '1px solid #374151' }}>
                  {['Company', 'Description', 'Funding Stage', 'Similarity'].map(h => (
                    <th key={h} style={{ textAlign: 'left', padding: '8px 12px', color: '#9ca3af', fontWeight: 500, whiteSpace: 'nowrap' }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {competitors.map((c, i) => (
                  <tr key={i} style={{ borderBottom: '1px solid #1f2937' }}>
                    <td style={{ padding: '10px 12px', fontWeight: 600 }}>
                      {c.website
                        ? <a href={c.website} target="_blank" rel="noreferrer" style={{ color: '#818cf8', textDecoration: 'none' }}>{c.name}</a>
                        : c.name}
                    </td>
                    <td style={{ padding: '10px 12px', color: '#9ca3af', maxWidth: 320 }}>{c.description || '—'}</td>
                    <td style={{ padding: '10px 12px' }}>
                      <span style={{ backgroundColor: '#1e1b4b', color: '#818cf8', padding: '2px 8px', borderRadius: 20, fontSize: 12 }}>{c.funding_stage || 'Unknown'}</span>
                    </td>
                    <td style={{ padding: '10px 12px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                        <div style={{ flex: 1, height: 6, backgroundColor: '#374151', borderRadius: 3, overflow: 'hidden', minWidth: 60 }}>
                          <div style={{ height: '100%', width: `${(c.similarity_score || 0) * 100}%`, backgroundColor: '#6366f1', borderRadius: 3 }} />
                        </div>
                        <span style={{ fontSize: 12, color: '#9ca3af', minWidth: 32 }}>{((c.similarity_score || 0) * 100).toFixed(0)}%</span>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* ── Market Signals ────────────────────────────────────────────────── */}
      {market_signals.length > 0 && (
        <div style={card}>
          <p style={sectionTitle}><TrendingUp size={15} style={{ display: 'inline', marginRight: 6 }} />Market Signals</p>

          {/* Signal pills */}
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, marginBottom: 20 }}>
            {market_signals.map((s, i) => (
              <div key={i} style={{ backgroundColor: '#111827', border: '1px solid #374151', borderRadius: 8, padding: '8px 14px', display: 'flex', alignItems: 'center', gap: 8 }}>
                {trendIcon(s.trend)}
                <div>
                  <p style={{ fontSize: 12, color: '#9ca3af' }}>{s.metric_name}</p>
                  <p style={{ fontSize: 16, fontWeight: 700 }}>{s.value.toFixed(0)}<span style={{ fontSize: 11, color: '#6b7280', marginLeft: 2 }}>/100</span></p>
                </div>
              </div>
            ))}
          </div>

          {/* Bar chart */}
          <ResponsiveContainer width="100%" height={180}>
            <BarChart data={mktData} margin={{ top: 4, right: 8, left: -16, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="name" tick={{ fill: '#9ca3af', fontSize: 11 }} />
              <YAxis domain={[0, 100]} tick={{ fill: '#9ca3af', fontSize: 11 }} />
              <Tooltip
                contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151', borderRadius: 6, fontSize: 13 }}
                labelStyle={{ color: '#e5e7eb' }} itemStyle={{ color: '#818cf8' }}
              />
              <Bar dataKey="value" fill="#6366f1" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* ── Financial Projections ─────────────────────────────────────────── */}
      {financials.length > 0 && (
        <div style={card}>
          <p style={sectionTitle}><DollarSign size={15} style={{ display: 'inline', marginRight: 6 }} />Financial Projections (USD thousands)</p>
          <ResponsiveContainer width="100%" height={240}>
            <LineChart data={finData} margin={{ top: 4, right: 20, left: -16, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="year" tick={{ fill: '#9ca3af', fontSize: 12 }} />
              <YAxis tick={{ fill: '#9ca3af', fontSize: 12 }} />
              <Tooltip
                contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151', borderRadius: 6, fontSize: 13 }}
                labelStyle={{ color: '#e5e7eb' }}
                formatter={(val, name) => [`$${val}K`, name]}
              />
              <Legend wrapperStyle={{ color: '#9ca3af', fontSize: 13 }} />
              <Line type="monotone" dataKey="Revenue"  stroke="#22c55e" strokeWidth={2} dot={{ r: 3 }} />
              <Line type="monotone" dataKey="Expenses" stroke="#f97316" strokeWidth={2} dot={{ r: 3 }} />
              <Line type="monotone" dataKey="Profit"   stroke="#6366f1" strokeWidth={2} dot={{ r: 3 }} strokeDasharray="5 3" />
            </LineChart>
          </ResponsiveContainer>

          {/* Summary table */}
          <div style={{ overflowX: 'auto', marginTop: 16 }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
              <thead>
                <tr style={{ borderBottom: '1px solid #374151' }}>
                  {['Year', 'Revenue', 'Expenses', 'Profit', 'Runway (mo)'].map(h => (
                    <th key={h} style={{ textAlign: 'right', padding: '6px 12px', color: '#9ca3af', fontWeight: 500, ':first-child': { textAlign: 'left' } }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {financials.map((f, i) => (
                  <tr key={i} style={{ borderBottom: '1px solid #111827' }}>
                    <td style={{ padding: '8px 12px', textAlign: 'right', fontWeight: 600 }}>{f.year}</td>
                    <td style={{ padding: '8px 12px', textAlign: 'right', color: '#22c55e' }}>{fmt(f.revenue)}</td>
                    <td style={{ padding: '8px 12px', textAlign: 'right', color: '#f97316' }}>{fmt(f.expenses)}</td>
                    <td style={{ padding: '8px 12px', textAlign: 'right', color: f.profit >= 0 ? '#22c55e' : '#ef4444', fontWeight: 600 }}>{fmt(f.profit)}</td>
                    <td style={{ padding: '8px 12px', textAlign: 'right', color: '#9ca3af' }}>{f.runway_months > 0 ? `${f.runway_months.toFixed(1)}` : '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* ── Risk Analysis ─────────────────────────────────────────────────── */}
      {risks.length > 0 && (
        <div style={card}>
          <p style={sectionTitle}><AlertTriangle size={15} style={{ display: 'inline', marginRight: 6 }} />Risk Analysis ({risks.length} risks)</p>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {risks.map((r, i) => (
              <div key={i} style={{ backgroundColor: '#111827', border: '1px solid #374151', borderRadius: 8, padding: '14px 16px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 6 }}>
                  <span style={{
                    backgroundColor: severityColor(r.severity) + '22',
                    color: severityColor(r.severity),
                    padding: '2px 10px', borderRadius: 20, fontSize: 12, fontWeight: 700, flexShrink: 0,
                  }}>
                    {r.severity}/5
                  </span>
                  <span style={{ fontWeight: 600, fontSize: 14 }}>{r.category}</span>
                </div>
                <p style={{ fontSize: 13, color: '#d1d5db', lineHeight: 1.5, marginBottom: r.mitigation ? 8 : 0 }}>{r.description}</p>
                {r.mitigation && (
                  <p style={{ fontSize: 12, color: '#6b7280', borderTop: '1px solid #1f2937', paddingTop: 8, marginTop: 4 }}>
                    <span style={{ color: '#9ca3af', fontWeight: 600 }}>Mitigation: </span>{r.mitigation}
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

// ── Small helper chip ─────────────────────────────────────────────────────────
function Chip({ label, value }) {
  return (
    <div>
      <p style={{ fontSize: 11, color: '#6b7280', marginBottom: 2 }}>{label}</p>
      <p style={{ fontSize: 13, fontWeight: 600, color: '#e5e7eb' }}>{value}</p>
    </div>
  );
}
