import { useProfile } from "../state.jsx";

// `required` fields gate the Next button. The rest are conditional / optional.
const FIELDS = [
  ["employer_name", "Employer", "text", true],
  ["last_day_worked", "Last day worked", "date", true],
  ["severance_type", "Severance type", "text", false],
  ["severance_amount", "Severance amount ($)", "number", false],
  ["pay_frequency", "Pay frequency", "text", false],
  ["health_plan_name", "Health plan", "text", false],
  ["cobra_monthly_premium", "COBRA premium ($/mo)", "number", false],
  ["cobra_election_deadline", "COBRA election deadline", "date", false],
];

function isMissing(v) {
  return v === undefined || v === null || v === "";
}

export default function ProfileConfirm() {
  const { profile, update, setScreen } = useProfile();

  const requiredFields = FIELDS.filter(([, , , req]) => req);
  const missing = requiredFields.filter(([k]) => isMissing(profile[k])).map(([, label]) => label);
  const ready = missing.length === 0;

  return (
    <div className="max-w-2xl mx-auto">
      <h2 className="text-3xl font-bold text-navy-900 mb-2">Confirm what we extracted</h2>
      <p className="text-slate-600 mb-8">
        Edit any field that looks wrong. Fields marked <span className="text-red-600 font-semibold">*</span> are required;
        the rest are optional or only apply if you have the document.
      </p>

      <div className="card p-6 grid grid-cols-1 md:grid-cols-2 gap-4">
        {FIELDS.map(([k, label, type, req]) => (
          <label key={k}>
            <span className="field-label">
              {label}
              {req && <span className="text-red-600 ml-1">*</span>}
            </span>
            <input
              type={type}
              className={`field-input ${req && isMissing(profile[k]) ? "border-red-300" : ""}`}
              value={profile[k] ?? ""}
              onChange={(e) => update({ [k]: e.target.value })}
            />
          </label>
        ))}
      </div>

      {!ready && (
        <p className="text-sm text-red-600 mt-4">Still need: {missing.join(", ")}.</p>
      )}

      <div className="flex justify-between mt-8">
        <button onClick={() => setScreen("upload")} className="text-slate-600 hover:underline text-sm">← Back</button>
        <button
          onClick={() => setScreen("gap_filling")}
          disabled={!ready}
          className="btn-primary disabled:bg-slate-300 disabled:hover:bg-slate-300 px-6 py-3"
        >
          Next →
        </button>
      </div>
    </div>
  );
}
