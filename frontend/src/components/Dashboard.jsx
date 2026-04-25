import { useProfile } from "../state.jsx";

const PROGRAM_LABELS = {
  ny_ui: "NY Unemployment Insurance",
  cobra: "COBRA Continuation Coverage",
  ny_snap: "NY SNAP (Food Assistance)",
  ny_medicaid: "NY Medicaid",
  aca_marketplace: "ACA Marketplace",
};

const STATUS_STYLE = {
  eligible: "bg-green-100 text-green-800",
  likely_eligible: "bg-green-50 text-green-700",
  needs_review: "bg-amber-100 text-amber-800",
  not_eligible: "bg-slate-100 text-slate-600",
  insufficient_data: "bg-slate-100 text-slate-600",
};

function money(n) {
  if (n == null) return null;
  return `$${Math.round(n).toLocaleString()}`;
}

function ProgramCard({ result, onOpen }) {
  return (
    <div className="bg-white rounded-lg shadow p-5 border border-slate-200">
      <div className="flex items-start justify-between mb-2">
        <h3 className="text-lg font-bold text-navy-800">{PROGRAM_LABELS[result.program]}</h3>
        <span className={`text-xs px-2 py-1 rounded ${STATUS_STYLE[result.status]}`}>
          {result.status.replace("_", " ")}
        </span>
      </div>
      {result.weekly_amount != null && (
        <p className="text-2xl font-bold text-slate-900 mb-1">{money(result.weekly_amount)}/wk</p>
      )}
      {result.monthly_amount != null && result.weekly_amount == null && (
        <p className="text-2xl font-bold text-slate-900 mb-1">{money(result.monthly_amount)}/mo</p>
      )}
      {result.total_potential != null && (
        <p className="text-sm text-slate-600 mb-2">up to {money(result.total_potential)} total</p>
      )}
      {result.not_eligible_reason && (
        <p className="text-sm text-slate-600 italic mb-2">{result.not_eligible_reason}</p>
      )}
      <details className="mt-2">
        <summary className="text-xs text-slate-500 cursor-pointer">Why this result</summary>
        <ul className="text-xs text-slate-700 mt-2 space-y-1">
          {result.reasoning_trace.map((line, i) => <li key={i}>• {line}</li>)}
        </ul>
        <p className="text-xs text-slate-500 mt-2">
          <a href={result.citation_url} target="_blank" rel="noreferrer" className="underline">{result.citation_text}</a>
        </p>
      </details>
      {(result.status === "eligible" || result.status === "likely_eligible") && (
        <button onClick={onOpen} className="mt-3 w-full bg-navy-800 hover:bg-navy-700 text-white py-2 rounded text-sm font-semibold">
          Prepare application →
        </button>
      )}
    </div>
  );
}

export default function Dashboard() {
  const { results, conflicts, setScreen, update } = useProfile();
  const hasCobraOrAca = results.some((r) => r.program === "cobra") && results.some((r) => r.program === "aca_marketplace");

  return (
    <div>
      <h2 className="text-3xl font-bold text-navy-800 mb-2">Your benefits</h2>
      <p className="text-slate-600 mb-6">Every result cites the rule it's based on.</p>

      {conflicts.length > 0 && (
        <div className="bg-amber-50 border border-amber-200 rounded-lg p-4 mb-6">
          <h3 className="font-bold text-amber-900 mb-2">⚠ Watch out for these</h3>
          <ul className="space-y-2">
            {conflicts.map((c, i) => (
              <li key={i}>
                <p className="font-semibold text-amber-900">{c.headline}</p>
                <p className="text-sm text-amber-800">{c.detail}</p>
                {c.user_action && <p className="text-sm text-amber-900 italic">→ {c.user_action}</p>}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-8">
        {results.map((r) => (
          <ProgramCard key={r.program} result={r} onOpen={() => { update({ _selected_program: r.program }); setScreen("program_detail"); }} />
        ))}
      </div>

      <div className="flex flex-wrap gap-3">
        {hasCobraOrAca && (
          <button onClick={() => setScreen("cobra_vs_aca")} className="bg-white border border-slate-300 hover:bg-slate-50 text-navy-800 px-4 py-2 rounded font-semibold">
            Compare COBRA vs ACA →
          </button>
        )}
        <button onClick={() => setScreen("deadline_setup")} className="bg-navy-800 hover:bg-navy-700 text-white px-5 py-2 rounded font-semibold ml-auto">
          Next: deadlines & SMS →
        </button>
      </div>
    </div>
  );
}
