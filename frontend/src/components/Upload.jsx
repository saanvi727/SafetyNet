import { useState } from "react";
import { useProfile } from "../state.jsx";
import { parseDocument } from "../api.js";

const DOCS = [
  { type: "layoff", label: "Layoff / separation letter", help: "Names your employer, last day worked, and severance terms." },
  { type: "paystub", label: "Recent pay stub", help: "Lets us estimate your weekly UI benefit amount." },
  { type: "cobra", label: "COBRA election notice (if received)", help: "Your plan's premium and election deadline." },
];

// --- Sanitization ---
// Claude vision sometimes returns dates in non-ISO formats, numbers with $ or commas,
// or enum values with stray whitespace. Drop / coerce anything that won't pass
// Pydantic on the backend, otherwise /api/evaluate returns 422 and the user sees nothing.
const DATE_FIELDS = new Set([
  "job_loss_date", "last_day_worked", "applicant_dob",
  "cobra_notice_date", "cobra_election_deadline", "cobra_first_payment_due",
  "pay_period_start", "pay_period_end",
]);
const NUMERIC_FIELDS = new Set([
  "severance_amount", "severance_weeks", "cobra_monthly_premium",
  "gross_pay_period", "ytd_gross",
]);
const ENUM_FIELDS = {
  separation_type: ["laid_off", "fired", "quit_good_cause", "quit_no_cause", "reduced_hours"],
  severance_type: ["lump_sum", "weekly_continuation", "none"],
  pay_frequency: ["weekly", "biweekly", "semimonthly", "monthly"],
};

function toIsoDate(v) {
  if (!v) return null;
  // Already ISO?
  if (/^\d{4}-\d{2}-\d{2}$/.test(v)) return v;
  const d = new Date(v);
  if (Number.isNaN(d.getTime())) return null;
  return d.toISOString().slice(0, 10);
}

function toNumber(v) {
  if (typeof v === "number") return Number.isFinite(v) ? v : null;
  if (typeof v !== "string") return null;
  const cleaned = v.replace(/[$,\s]/g, "");
  const n = parseFloat(cleaned);
  return Number.isFinite(n) ? n : null;
}

function toEnum(v, allowed) {
  if (typeof v !== "string") return null;
  const norm = v.toLowerCase().trim().replace(/[\s-]+/g, "_");
  return allowed.includes(norm) ? norm : null;
}

function sanitizeParsed(fields) {
  const out = {};
  for (const [k, v] of Object.entries(fields ?? {})) {
    if (v === null || v === undefined || v === "") continue;
    let cleaned = v;
    if (DATE_FIELDS.has(k)) cleaned = toIsoDate(v);
    else if (NUMERIC_FIELDS.has(k)) cleaned = toNumber(v);
    else if (ENUM_FIELDS[k]) cleaned = toEnum(v, ENUM_FIELDS[k]);
    if (cleaned !== null && cleaned !== undefined && cleaned !== "") {
      out[k] = cleaned;
    }
  }
  return out;
}

export default function Upload() {
  const { update, setScreen } = useProfile();
  const [statuses, setStatuses] = useState({});

  async function handleFile(docType, file) {
    setStatuses((s) => ({ ...s, [docType]: "parsing" }));
    try {
      const parsed = await parseDocument(docType, file);
      const patch = sanitizeParsed(parsed.fields);
      // estimated_quarterly_wages is a special nested dict
      if (parsed.fields?.estimated_quarterly_wages && typeof parsed.fields.estimated_quarterly_wages === "object") {
        const cleanedQuarters = {};
        for (const [q, w] of Object.entries(parsed.fields.estimated_quarterly_wages)) {
          const n = toNumber(w);
          if (n !== null) cleanedQuarters[q] = n;
        }
        if (Object.keys(cleanedQuarters).length > 0) patch.quarterly_wages = cleanedQuarters;
      }
      update(patch);
      const fieldCount = Object.keys(patch).length;
      setStatuses((s) => ({
        ...s,
        [docType]: { kind: "done", message: `✓ Parsed ${fieldCount} field${fieldCount === 1 ? "" : "s"}` },
      }));
    } catch (e) {
      console.error(e);
      setStatuses((s) => ({ ...s, [docType]: { kind: "error", message: "Parse failed — try again" } }));
    }
  }

  function statusFor(type) {
    const s = statuses[type];
    if (!s) return null;
    if (s === "parsing") return <span className="text-accent-700">Reading...</span>;
    if (s.kind === "done") return <span className="text-green-700 font-semibold">{s.message}</span>;
    if (s.kind === "error") return <span className="text-red-700">{s.message}</span>;
    return null;
  }

  return (
    <div className="max-w-2xl mx-auto">
      <h2 className="text-3xl font-bold text-navy-900 mb-2">Upload your documents</h2>
      <p className="text-slate-600 mb-8">Claude reads them locally and never keeps them. Skip any you don't have.</p>

      <div className="space-y-4">
        {DOCS.map(({ type, label, help }) => (
          <div key={type} className="card p-5">
            <div className="flex items-start justify-between mb-2">
              <div>
                <div className="font-semibold text-navy-800">{label}</div>
                <p className="text-xs text-slate-500 mt-1">{help}</p>
              </div>
              <div className="text-xs">{statusFor(type)}</div>
            </div>
            <input
              type="file"
              accept="image/*,application/pdf"
              className="text-sm text-slate-700 file:mr-3 file:py-2 file:px-4 file:rounded-md file:border-0 file:bg-navy-50 file:text-navy-800 file:font-semibold hover:file:bg-navy-100 cursor-pointer"
              onChange={(e) => e.target.files?.[0] && handleFile(type, e.target.files[0])}
            />
          </div>
        ))}
      </div>

      <div className="flex justify-between mt-8">
        <button onClick={() => setScreen("triage")} className="text-slate-600 hover:underline text-sm">← Back</button>
        <button onClick={() => setScreen("profile_confirm")} className="btn-primary px-6 py-3">
          Next: confirm details →
        </button>
      </div>
    </div>
  );
}
