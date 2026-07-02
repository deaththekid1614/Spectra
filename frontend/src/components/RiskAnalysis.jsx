import { useState } from 'react';
import { ChevronDown, ChevronRight } from 'lucide-react';

function severityMeta(sev) {
  switch (sev) {
    case 1:  return { label: '1 — Minimal',  className: 'bg-green-900   text-green-300'   };
    case 2:  return { label: '2 — Low',      className: 'bg-teal-900    text-teal-300'    };
    case 3:  return { label: '3 — Medium',   className: 'bg-yellow-900  text-yellow-300'  };
    case 4:  return { label: '4 — High',     className: 'bg-orange-900  text-orange-300'  };
    case 5:  return { label: '5 — Critical', className: 'bg-red-900     text-red-300'     };
    default: return { label: `${sev}`,       className: 'bg-gray-700    text-gray-300'    };
  }
}

function severityBorder(sev) {
  if (sev >= 5) return 'border-red-700';
  if (sev >= 4) return 'border-orange-700';
  if (sev >= 3) return 'border-yellow-700';
  if (sev >= 2) return 'border-teal-700';
  return 'border-green-700';
}

export default function RiskAnalysis({ risks }) {
  // Keep a Set of expanded card indices
  const [expanded, setExpanded] = useState(() => new Set());

  function toggle(i) {
    setExpanded(prev => {
      const next = new Set(prev);
      next.has(i) ? next.delete(i) : next.add(i);
      return next;
    });
  }

  if (!risks || risks.length === 0) {
    return (
      <div className="bg-gray-800 rounded-lg p-6 text-center text-gray-400 text-sm">
        No risk analysis available.
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-2">
      {risks.map((r, i) => {
        const meta     = severityMeta(r.severity);
        const border   = severityBorder(r.severity);
        const isOpen   = expanded.has(i);

        return (
          <div
            key={i}
            className={`bg-gray-800 rounded-lg border ${border} overflow-hidden transition-colors`}
          >
            {/* Header — always visible, click to toggle */}
            <button
              onClick={() => toggle(i)}
              className="w-full flex items-center justify-between px-4 py-3 text-left hover:bg-gray-750 transition-colors"
            >
              <div className="flex items-center gap-3">
                {isOpen
                  ? <ChevronDown  size={15} className="text-gray-400 shrink-0" />
                  : <ChevronRight size={15} className="text-gray-400 shrink-0" />
                }
                <span className="font-semibold text-white text-sm">{r.category}</span>
              </div>
              <span className={`text-xs font-semibold px-2 py-0.5 rounded-full shrink-0 ${meta.className}`}>
                {meta.label}
              </span>
            </button>

            {/* Body — conditionally rendered */}
            {isOpen && (
              <div className="px-4 pb-4 pt-1 border-t border-gray-700 flex flex-col gap-3">
                {/* Description */}
                <p className="text-sm text-gray-300 leading-relaxed">{r.description}</p>

                {/* Mitigation */}
                {r.mitigation && (
                  <div className="bg-gray-900 rounded-md px-3 py-2.5">
                    <p className="text-xs font-semibold text-gray-400 mb-1 uppercase tracking-wide">
                      Mitigation
                    </p>
                    <p className="text-sm text-gray-300 leading-relaxed">{r.mitigation}</p>
                  </div>
                )}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
