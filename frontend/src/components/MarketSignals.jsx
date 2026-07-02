import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer,
} from 'recharts';

function trendMeta(trend) {
  switch (trend) {
    case 'up':     return { icon: '📈', label: 'Up',     bar: '#22c55e', badge: 'bg-green-900  text-green-300'  };
    case 'down':   return { icon: '📉', label: 'Down',   bar: '#ef4444', badge: 'bg-red-900    text-red-300'    };
    default:       return { icon: '➡️',  label: 'Stable', bar: '#eab308', badge: 'bg-yellow-900 text-yellow-300' };
  }
}

export default function MarketSignals({ signals }) {
  if (!signals || signals.length === 0) {
    return (
      <div className="bg-gray-800 rounded-lg p-6 text-center text-gray-400 text-sm">
        No market data available.
      </div>
    );
  }

  // Truncate long names for the chart axis
  const chartData = signals.map(s => ({
    name:  s.metric_name.length > 16 ? s.metric_name.slice(0, 14) + '…' : s.metric_name,
    value: +Number(s.value).toFixed(1),
    trend: s.trend,
  }));

  return (
    <div className="flex flex-col gap-4">
      {/* Summary bar chart */}
      <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
        <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
          Signal Overview
        </p>
        <ResponsiveContainer width="100%" height={160}>
          <BarChart data={chartData} margin={{ top: 0, right: 8, left: -20, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
            <XAxis dataKey="name" tick={{ fill: '#9ca3af', fontSize: 10 }} />
            <YAxis domain={[0, 100]} tick={{ fill: '#9ca3af', fontSize: 10 }} />
            <Tooltip
              contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151', borderRadius: 6, fontSize: 12 }}
              labelStyle={{ color: '#e5e7eb' }}
              itemStyle={{ color: '#818cf8' }}
            />
            <Bar dataKey="value" fill="#6366f1" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Signal rows */}
      {signals.map((s, i) => {
        const meta = trendMeta(s.trend);
        const pct  = Math.min(100, Math.max(0, Number(s.value)));

        return (
          <div
            key={i}
            className="bg-gray-800 rounded-lg p-4 border border-gray-700 flex flex-col gap-2"
          >
            {/* Name + trend badge */}
            <div className="flex items-center justify-between">
              <span className="text-sm font-semibold text-white">{s.metric_name}</span>
              <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${meta.badge}`}>
                {meta.icon} {meta.label}
              </span>
            </div>

            {/* Progress bar */}
            <div className="flex items-center gap-2">
              <div className="flex-1 h-2 bg-gray-700 rounded-full overflow-hidden">
                <div
                  className="h-full rounded-full"
                  style={{ width: `${pct}%`, backgroundColor: meta.bar }}
                />
              </div>
              <span className="text-xs text-gray-300 w-10 text-right font-mono">
                {pct.toFixed(0)}/100
              </span>
            </div>

            {/* Source */}
            {s.source && (
              <p className="text-xs text-gray-500">Source: {s.source}</p>
            )}
          </div>
        );
      })}
    </div>
  );
}
