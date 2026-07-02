import { Download } from 'lucide-react';

const section = { marginBottom: 24 };
const heading = { fontSize: 14, fontWeight: 600, color: '#9ca3af', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 10, borderBottom: '1px solid #374151', paddingBottom: 6 };
const mono    = { fontFamily: 'ui-monospace, monospace', fontSize: 12, color: '#d1d5db', lineHeight: 1.7 };

function fmt(n) {
  if (n == null) return '—';
  if (Math.abs(n) >= 1_000_000) return `$${(n / 1_000_000).toFixed(2)}M`;
  if (Math.abs(n) >= 1_000)     return `$${(n / 1_000).toFixed(1)}K`;
  return `$${n.toFixed(2)}`;
}

export default function ReportViewer({ report }) {
  if (!report) {
    return (
      <div style={{ backgroundColor: '#1f2937', borderRadius: 12, border: '1px solid #374151', padding: 40, textAlign: 'center', color: '#6b7280' }}>
        <p>No report to display.</p>
      </div>
    );
  }

  const { idea, competitors = [], market_signals = [], financials = [], risks = [], overall_score, verdict } = report;

  function handleDownload() {
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' });
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement('a');
    a.href     = url;
    a.download = `spectra-report-${idea?.name?.replace(/\s+/g, '-') || 'report'}.json`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div style={{ backgroundColor: '#1f2937', borderRadius: 12, border: '1px solid #374151', padding: 28 }}>

      {/* Title bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 24 }}>
        <div>
          <h3 style={{ fontSize: 20, fontWeight: 700, marginBottom: 4 }}>{idea?.name || 'Analysis Report'}</h3>
          <p style={{ fontSize: 13, color: '#9ca3af' }}>{idea?.domain} · {idea?.stage} stage</p>
        </div>
        <button
          onClick={handleDownload}
          style={{ display: 'flex', alignItems: 'center', gap: 6, backgroundColor: '#374151', border: 'none', borderRadius: 6, padding: '7px 14px', color: '#d1d5db', fontSize: 13, cursor: 'pointer' }}
        >
          <Download size={14} /> Export JSON
        </button>
      </div>

      {/* Overall */}
      <div style={section}>
        <p style={heading}>Overall Assessment</p>
        <p style={{ fontSize: 28, fontWeight: 800, color: overall_score >= 80 ? '#22c55e' : overall_score >= 60 ? '#eab308' : overall_score >= 40 ? '#f97316' : '#ef4444', marginBottom: 8 }}>
          {overall_score} / 100
        </p>
        <p style={{ color: '#d1d5db', lineHeight: 1.6 }}>{verdict}</p>
      </div>

      {/* Idea */}
      <div style={section}>
        <p style={heading}>Idea Summary</p>
        <p style={mono}><b>Name:</b>        {idea?.name}</p>
        <p style={mono}><b>Description:</b> {idea?.description}</p>
        <p style={mono}><b>Domain:</b>      {idea?.domain}</p>
        <p style={mono}><b>Stage:</b>       {idea?.stage}</p>
        {idea?.team_size    && <p style={mono}><b>Team size:</b>    {idea.team_size} people</p>}
        {idea?.funding_goal && <p style={mono}><b>Funding goal:</b> {fmt(idea.funding_goal)}</p>}
      </div>

      {/* Competitors */}
      {competitors.length > 0 && (
        <div style={section}>
          <p style={heading}>Competitors ({competitors.length})</p>
          {competitors.map((c, i) => (
            <div key={i} style={{ marginBottom: 10, paddingLeft: 12, borderLeft: '2px solid #4f46e5' }}>
              <p style={{ fontWeight: 600, marginBottom: 2 }}>{c.name} <span style={{ color: '#9ca3af', fontWeight: 400 }}>— {c.funding_stage || 'unknown stage'}</span></p>
              {c.description && <p style={{ ...mono, color: '#9ca3af' }}>{c.description}</p>}
              <p style={mono}>Similarity: {((c.similarity_score || 0) * 100).toFixed(0)}%
                {c.website && <> · <a href={c.website} target="_blank" rel="noreferrer" style={{ color: '#818cf8' }}>{c.website}</a></>}
              </p>
            </div>
          ))}
        </div>
      )}

      {/* Market Signals */}
      {market_signals.length > 0 && (
        <div style={section}>
          <p style={heading}>Market Signals</p>
          {market_signals.map((s, i) => (
            <p key={i} style={mono}>
              [{s.trend.toUpperCase()}] {s.metric_name}: <b>{s.value.toFixed(1)}/100</b> <span style={{ color: '#6b7280' }}>— {s.source}</span>
            </p>
          ))}
        </div>
      )}

      {/* Financials */}
      {financials.length > 0 && (
        <div style={section}>
          <p style={heading}>Financial Projections</p>
          <div style={{ overflowX: 'auto' }}>
            <table style={{ borderCollapse: 'collapse', fontSize: 13, minWidth: 400 }}>
              <thead>
                <tr style={{ borderBottom: '1px solid #374151' }}>
                  {['Year', 'Revenue', 'Expenses', 'Profit', 'Runway (mo)'].map(h => (
                    <th key={h} style={{ padding: '6px 16px 6px 0', textAlign: 'right', color: '#6b7280', fontWeight: 500 }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {financials.map((f, i) => (
                  <tr key={i}>
                    <td style={{ padding: '6px 16px 6px 0', textAlign: 'right', fontWeight: 600 }}>{f.year}</td>
                    <td style={{ padding: '6px 16px 6px 0', textAlign: 'right', color: '#22c55e' }}>{fmt(f.revenue)}</td>
                    <td style={{ padding: '6px 16px 6px 0', textAlign: 'right', color: '#f97316' }}>{fmt(f.expenses)}</td>
                    <td style={{ padding: '6px 16px 6px 0', textAlign: 'right', color: f.profit >= 0 ? '#22c55e' : '#ef4444' }}>{fmt(f.profit)}</td>
                    <td style={{ padding: '6px 16px 6px 0', textAlign: 'right', color: '#9ca3af' }}>{f.runway_months > 0 ? f.runway_months.toFixed(1) : '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Risks */}
      {risks.length > 0 && (
        <div style={section}>
          <p style={heading}>Risk Register</p>
          {risks.map((r, i) => (
            <div key={i} style={{ marginBottom: 12, paddingLeft: 12, borderLeft: `2px solid ${r.severity >= 4 ? '#ef4444' : r.severity >= 3 ? '#f97316' : '#6366f1'}` }}>
              <p style={{ fontWeight: 600, marginBottom: 2 }}>[Severity {r.severity}/5] {r.category}</p>
              <p style={mono}>{r.description}</p>
              {r.mitigation && <p style={{ ...mono, color: '#6b7280', marginTop: 4 }}>↳ {r.mitigation}</p>}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
