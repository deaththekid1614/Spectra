import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer,
} from 'recharts';

function fmtUSD(n) {
  if (n == null) return '—';
  const abs = Math.abs(n);
  const sign = n < 0 ? '-' : '';
  if (abs >= 1_000_000) return `${sign}$${(abs / 1_000_000).toFixed(2)}M`;
  if (abs >= 1_000)     return `${sign}$${(abs / 1_000).toFixed(1)}K`;
  return `${sign}$${abs.toFixed(0)}`;
}

export default function FinancialModel({ financials }) {
  if (!financials || financials.length === 0) {
    return (
      <div className="bg-gray-800 rounded-lg p-6 text-center text-gray-400 text-sm">
        No financial projections available.
      </div>
    );
  }

  // Recharts data — values in thousands for readability
  const chartData = financials.map(f => ({
    year:     String(f.year),
    Revenue:  +((f.revenue  ?? 0) / 1000).toFixed(1),
    Expenses: +((f.expenses ?? 0) / 1000).toFixed(1),
    Profit:   +((f.profit   ?? 0) / 1000).toFixed(1),
  }));

  return (
    <div className="flex flex-col gap-4">
      {/* Line chart */}
      <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
        <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
          5-Year Projections (USD thousands)
        </p>
        <ResponsiveContainer width="100%" height={240}>
          <LineChart data={chartData} margin={{ top: 4, right: 20, left: -12, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
            <XAxis dataKey="year" tick={{ fill: '#9ca3af', fontSize: 12 }} />
            <YAxis tick={{ fill: '#9ca3af', fontSize: 12 }} />
            <Tooltip
              contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151', borderRadius: 6, fontSize: 12 }}
              labelStyle={{ color: '#e5e7eb' }}
              formatter={(val, name) => [`$${val}K`, name]}
            />
            <Legend wrapperStyle={{ color: '#9ca3af', fontSize: 12 }} />
            <Line type="monotone" dataKey="Revenue"  stroke="#22c55e" strokeWidth={2} dot={{ r: 3 }} />
            <Line type="monotone" dataKey="Expenses" stroke="#ef4444" strokeWidth={2} dot={{ r: 3 }} />
            <Line type="monotone" dataKey="Profit"   stroke="#6366f1" strokeWidth={2} dot={{ r: 3 }} strokeDasharray="5 3" />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Data table */}
      <div className="bg-gray-800 rounded-lg border border-gray-700 overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-gray-700">
              {['Year', 'Revenue', 'Expenses', 'Profit', 'Runway (mo)'].map(h => (
                <th
                  key={h}
                  className="text-right first:text-left px-4 py-3 text-xs font-semibold text-gray-400 uppercase tracking-wider"
                >
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {financials.map((f, i) => (
              <tr
                key={i}
                className="border-b border-gray-700 last:border-0 hover:bg-gray-750 transition-colors"
              >
                <td className="px-4 py-3 font-semibold text-white">{f.year}</td>
                <td className="px-4 py-3 text-right text-green-400 font-mono">{fmtUSD(f.revenue)}</td>
                <td className="px-4 py-3 text-right text-red-400   font-mono">{fmtUSD(f.expenses)}</td>
                <td className={`px-4 py-3 text-right font-mono font-semibold ${(f.profit ?? 0) >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                  {fmtUSD(f.profit)}
                </td>
                <td className="px-4 py-3 text-right text-gray-400 font-mono">
                  {f.runway_months > 0 ? f.runway_months.toFixed(1) : '—'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
