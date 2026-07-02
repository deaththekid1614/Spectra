import { useState } from 'react';
import { Search } from 'lucide-react';

const DOMAINS = [
  'AI', 'HealthTech', 'FinTech', 'EdTech', 'CleanTech',
  'SaaS', 'E-commerce', 'Gaming', 'AgriTech', 'SpaceTech',
];

const STAGES = [
  { value: 'idea',   label: 'Idea — concept stage' },
  { value: 'mvp',    label: 'MVP — early product'   },
  { value: 'growth', label: 'Growth — scaling'      },
];

const baseInput =
  'w-full bg-gray-900 text-white border border-gray-600 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-indigo-500 transition-colors placeholder-gray-500';

const errorInput =
  'w-full bg-gray-900 text-white border border-red-500 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-red-400 transition-colors placeholder-gray-500';

export default function IdeaForm({ onSubmit }) {
  const [form, setForm] = useState({
    name: '',
    description: '',
    domain: 'AI',
    stage: 'idea',
    team_size: '',
    funding_goal: '',
  });

  // Track which required fields have been touched (blurred at least once)
  const [touched, setTouched] = useState({ name: false, description: false });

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

  function handleSubmit(e) {
    e.preventDefault();
    // Mark all required fields as touched on submit attempt
    setTouched({ name: true, description: true });
    if (!form.name.trim() || !form.description.trim()) return;

    onSubmit({
      name:         form.name.trim(),
      description:  form.description.trim(),
      domain:       form.domain,
      stage:        form.stage,
      team_size:    form.team_size    ? parseInt(form.team_size, 10)    : null,
      funding_goal: form.funding_goal ? parseFloat(form.funding_goal)   : null,
    });
  }

  const nameError = touched.name        && !form.name.trim();
  const descError = touched.description && !form.description.trim();
  const canSubmit = form.name.trim() && form.description.trim();

  return (
    <form
      onSubmit={handleSubmit}
      className="bg-gray-800 rounded-lg p-6 shadow-lg flex flex-col gap-5"
    >
      {/* Name */}
      <div>
        <label className="block text-sm font-medium text-gray-300 mb-1">
          Startup Name <span className="text-red-400">*</span>
        </label>
        <input
          name="name"
          value={form.name}
          onChange={handleChange}
          onBlur={handleBlur}
          placeholder="e.g., NeuroFlow"
          className={nameError ? errorInput : baseInput}
        />
        {nameError && (
          <p className="mt-1 text-xs text-red-400">Name is required.</p>
        )}
      </div>

      {/* Description */}
      <div>
        <label className="block text-sm font-medium text-gray-300 mb-1">
          Description <span className="text-red-400">*</span>
        </label>
        <textarea
          name="description"
          value={form.description}
          onChange={handleChange}
          onBlur={handleBlur}
          placeholder="Describe your idea in detail..."
          rows={4}
          className={`${descError ? errorInput : baseInput} resize-y`}
        />
        {descError && (
          <p className="mt-1 text-xs text-red-400">Description is required.</p>
        )}
      </div>

      {/* Domain + Stage */}
      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-1">
            Domain
          </label>
          <select
            name="domain"
            value={form.domain}
            onChange={handleChange}
            className={baseInput}
          >
            {DOMAINS.map(d => (
              <option key={d} value={d}>{d}</option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-300 mb-1">
            Stage
          </label>
          <select
            name="stage"
            value={form.stage}
            onChange={handleChange}
            className={baseInput}
          >
            {STAGES.map(s => (
              <option key={s.value} value={s.value}>{s.label}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Team size + Funding goal */}
      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-1">
            Team Size <span className="text-gray-500 font-normal">(optional)</span>
          </label>
          <input
            name="team_size"
            type="number"
            min={1}
            value={form.team_size}
            onChange={handleChange}
            placeholder="Team size"
            className={baseInput}
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-300 mb-1">
            Funding Goal (USD) <span className="text-gray-500 font-normal">(optional)</span>
          </label>
          <input
            name="funding_goal"
            type="number"
            min={0}
            step={10000}
            value={form.funding_goal}
            onChange={handleChange}
            placeholder="Funding goal in USD"
            className={baseInput}
          />
        </div>
      </div>

      {/* Submit */}
      <div className="flex justify-end pt-1">
        <button
          type="submit"
          disabled={!canSubmit}
          className={`flex items-center gap-2 px-6 py-2.5 rounded-lg font-semibold text-sm transition-colors
            ${canSubmit
              ? 'bg-indigo-600 hover:bg-indigo-500 text-white cursor-pointer'
              : 'bg-gray-700 text-gray-500 cursor-not-allowed'
            }`}
        >
          <Search size={15} />
          🔍 Analyze with AI
        </button>
      </div>
    </form>
  );
}
