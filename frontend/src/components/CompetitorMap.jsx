import { ExternalLink } from 'lucide-react';

function similarityColor(score) {
  if (score >= 0.7) return { bar: '#22c55e', badge: 'bg-green-900 text-green-300' };
  if (score >= 0.5) return { bar: '#eab308', badge: 'bg-yellow-900 text-yellow-300' };
  return             { bar: '#ef4444', badge: 'bg-red-900 text-red-300'   };
}

export default function CompetitorMap({ competitors }) {
  if (!competitors || competitors.length === 0) {
    return (
      <div className="bg-gray-800 rounded-lg p-6 text-center text-gray-400 text-sm">
        No competitor data available.
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-3">
      {competitors.map((c, i) => {
        const pct    = Math.round((c.similarity_score ?? 0) * 100);
        const colors = similarityColor(c.similarity_score ?? 0);

        return (
          <div
            key={i}
            className="bg-gray-800 rounded-lg p-4 border border-gray-700 hover:border-gray-500 transition-colors"
          >
            {/* Header row */}
            <div className="flex items-start justify-between gap-3 mb-2">
              <div>
                <span className="font-semibold text-white text-sm">{c.name}</span>
                {c.website && (
                  <a
                    href={c.website}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 ml-2 text-xs text-indigo-400 hover:text-indigo-300"
                  >
                    <ExternalLink size={11} />
                    {c.website.replace(/^https?:\/\//, '')}
                  </a>
                )}
              </div>
              {c.funding_stage && (
                <span className="shrink-0 text-xs bg-indigo-900 text-indigo-300 px-2 py-0.5 rounded-full">
                  {c.funding_stage}
                </span>
              )}
            </div>

            {/* Similarity bar */}
            <div className="flex items-center gap-2 mb-2">
              <span className="text-xs text-gray-400 w-20 shrink-0">Similarity</span>
              <div className="flex-1 h-2 bg-gray-700 rounded-full overflow-hidden">
                <div
                  className="h-full rounded-full transition-all"
                  style={{ width: `${pct}%`, backgroundColor: colors.bar }}
                />
              </div>
              <span className={`text-xs font-semibold px-1.5 py-0.5 rounded ${colors.badge}`}>
                {pct}%
              </span>
            </div>

            {/* Description */}
            {c.description && (
              <p className="text-xs text-gray-400 leading-relaxed">{c.description}</p>
            )}
          </div>
        );
      })}
    </div>
  );
}
