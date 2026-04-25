import { useState } from "react";
import { useProfile } from "../state.jsx";
import { evaluate, detectConflicts } from "../api.js";

const REQUIRED_NUMERIC = [
  ["household_size", "household size", { min: 1 }],
  ["monthly_rent", "monthly rent", { min: 0 }],
  ["monthly_utilities", "monthly utilities", { min: 0 }],
  ["other_household_income", "other monthly household income", { min: 0 }],
];

function isMissing(v, opts) {
  if (v === undefined || v === null || v === "") return true;
  const n = Number(v);
  if (Number.isNaN(n)) return true;
  if (opts.min !== undefined && n < opts.min) return true;
  return false;
}

export default function GapFilling() {
  const { profile, update, setScreen, setResults, setConflicts } = useProfile();
  const [busy, setBusy] = useState(false);
  const [evalError, setEvalError] = useState(null);

  const missing = REQUIRED_NUMERIC.filter(([k, , opts]) => isMissing(profile[k], opts)).map(([, label]) => label);
  const ready = missing.length === 0 && !busy;

  async function next() {
    setBusy(true);
    setEvalError(null);
    try {
      const finalized = {
        ...profile,
        household_size: parseInt(profile.household_size, 10),
        monthly_rent: parseFloat(profile.monthly_rent),
        monthly_utilities: parseFloat(profile.monthly_utilities),
        other_household_income: parseFloat(profile.other_household_income),
      };
      // Strip any internal-only frontend keys that won't validate server-side.
      delete finalized._selected_program;
      update(finalized);

      const results = await evaluate(finalized);
      setResults(results);
      try {
        const c = await detectConflicts(finalized, results);
        setConflicts(c);
      } catch {
        setConflicts([]);
      }
      setScreen("dashboard");
    } catch (e) {
      console.error("evaluate failed", e);
      setEvalError(
        "Evaluation failed. This usually means one of the values from your uploaded documents " +
        "didn't parse cleanly. Go back and re-check the fields on the previous screen, or skip " +
        "the documents and enter values manually."
      );
    } finally {
      setBusy(false);
    }
  }

  function FieldLabel({ children }) {
    return (
      <span className="field-label">
        {children}
        <span className="text-red-600 ml-1">*</span>
      </span>
    );
  }

  return (
    <div className="max-w-xl mx-auto">
      <h2 className="text-3xl font-bold text-navy-900 mb-2">A few last questions</h2>
      <p className="text-slate-600 mb-8">
        These power SNAP and Medicaid eligibility. All numeric fields are required —
        enter <code>0</code> if it doesn't apply.
      </p>

      <div className="card p-6 space-y-4">
        <label>
          <FieldLabel>Household size</FieldLabel>
          <input
            type="number" min="1"
            className={`field-input ${isMissing(profile.household_size, { min: 1 }) ? "border-red-300" : ""}`}
            value={profile.household_size ?? ""}
            onChange={(e) => update({ household_size: e.target.value })}
          />
        </label>
        <label>
          <FieldLabel>Monthly rent ($)</FieldLabel>
          <input
            type="number" min="0"
            className={`field-input ${isMissing(profile.monthly_rent, { min: 0 }) ? "border-red-300" : ""}`}
            value={profile.monthly_rent ?? ""}
            onChange={(e) => update({ monthly_rent: e.target.value })}
          />
        </label>
        <label>
          <FieldLabel>Monthly utilities ($)</FieldLabel>
          <input
            type="number" min="0"
            className={`field-input ${isMissing(profile.monthly_utilities, { min: 0 }) ? "border-red-300" : ""}`}
            value={profile.monthly_utilities ?? ""}
            onChange={(e) => update({ monthly_utilities: e.target.value })}
          />
        </label>
        <label>
          <FieldLabel>Other monthly household income ($)</FieldLabel>
          <input
            type="number" min="0"
            className={`field-input ${isMissing(profile.other_household_income, { min: 0 }) ? "border-red-300" : ""}`}
            value={profile.other_household_income ?? ""}
            onChange={(e) => update({ other_household_income: e.target.value })}
          />
        </label>

        <div className="pt-2 space-y-2">
          <label className="flex items-center text-sm">
            <input type="checkbox" className="mr-2" checked={profile.has_chronic_condition}
              onChange={(e) => update({ has_chronic_condition: e.target.checked })} />
            Someone in the household has a chronic medical condition
          </label>
          <label className="flex items-center text-sm">
            <input type="checkbox" className="mr-2" checked={profile.has_pregnancy}
              onChange={(e) => update({ has_pregnancy: e.target.checked })} />
            Someone in the household is pregnant
          </label>
        </div>
      </div>

      {missing.length > 0 && (
        <p className="text-sm text-red-600 mt-4">Still need: {missing.join(", ")}.</p>
      )}

      {evalError && (
        <div className="bg-red-50 border border-red-200 rounded p-4 mt-4">
          <p className="text-sm text-red-800">{evalError}</p>
        </div>
      )}

      <div className="flex justify-between mt-8">
        <button onClick={() => setScreen("profile_confirm")} className="text-slate-600 hover:underline text-sm">← Back</button>
        <button disabled={!ready} onClick={next}
          className="btn-primary disabled:bg-slate-300 disabled:hover:bg-slate-300 px-6 py-3">
          {busy ? "Evaluating..." : "See my benefits →"}
        </button>
      </div>
    </div>
  );
}
