import { useState } from "react";
import { useProfile } from "../state.jsx";
import BrowserFrame from "./BrowserFrame.jsx";

function money(n) {
  if (n == null) return "—";
  return `$${Math.round(n).toLocaleString()}`;
}

export default function CobraVsAca() {
  const { profile, results, conflicts, setScreen } = useProfile();
  const cobra = results.find((r) => r.program === "cobra");
  const aca = results.find((r) => r.program === "aca_marketplace");
  const medicaid = results.find((r) => r.program === "ny_medicaid");
  const [browse, setBrowse] = useState(false);

  // Simple recommendation: Medicaid > ACA-with-subsidy > COBRA, unless conflicts say otherwise.
  let recommendation;
  if (medicaid?.status === "likely_eligible") {
    recommendation = { headline: "We recommend NY Medicaid", detail: "Free or near-free coverage at your projected income level. ACA Marketplace is a fallback if Medicaid is denied." };
  } else if (aca?.status === "likely_eligible" && cobra?.status === "eligible") {
    const cobraCost = (profile.cobra_monthly_premium ?? 0) * 18;
    recommendation = { headline: "We recommend ACA Marketplace", detail: `COBRA would cost roughly ${money(cobraCost)} over 18 months at full price. ACA premium tax credits should be cheaper unless you're already mid-treatment with current providers and need plan continuity.` };
  } else if (cobra?.status === "eligible") {
    recommendation = { headline: "COBRA is the safer continuity choice", detail: "ACA subsidy isn't likely to help at your projected income, and COBRA preserves your current plan and providers." };
  } else {
    recommendation = { headline: "ACA Marketplace is your option", detail: "COBRA isn't available at your separation type." };
  }

  const conflict = conflicts.find((c) => c.affected_programs.includes("cobra") && c.affected_programs.includes("aca_marketplace"));

  return (
    <div className="max-w-4xl mx-auto">
      <button onClick={() => setScreen("dashboard")} className="text-slate-600 hover:underline text-sm">← Dashboard</button>
      <h2 className="text-3xl font-bold text-navy-800 mt-2 mb-2">COBRA vs. ACA Marketplace</h2>
      <p className="text-slate-600 mb-6">Both have a 60-day window from job loss. Pick one — they're not stackable.</p>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
        <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-sm">
          <h3 className="font-bold text-navy-800 text-lg mb-2">COBRA continuation</h3>
          {cobra?.monthly_amount != null
            ? <p className="text-2xl font-bold text-slate-900 mb-1">{money(cobra.monthly_amount)}/mo</p>
            : <p className="text-sm text-slate-600 italic mb-1">Premium not yet parsed from your COBRA notice.</p>}
          <ul className="text-sm text-slate-700 mt-3 space-y-1">
            <li>• Same plan, same providers, no re-credentialing</li>
            <li>• Up to 102% of group rate; 18-month max</li>
            <li>• Mailed election letter (no portal)</li>
          </ul>
          <p className="text-xs text-slate-500 mt-4">{cobra?.citation_text}</p>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-sm">
          <h3 className="font-bold text-navy-800 text-lg mb-2">ACA Marketplace</h3>
          {aca?.status === "likely_eligible"
            ? <p className="text-lg font-semibold text-green-700 mb-1">Subsidies available</p>
            : <p className="text-sm text-slate-600 italic mb-1">{aca?.not_eligible_reason ?? "Subsidy eligibility depends on projected annual income."}</p>}
          <ul className="text-sm text-slate-700 mt-3 space-y-1">
            <li>• 60-day Special Enrollment Period from job loss</li>
            <li>• Premium tax credits at 100–400% FPL</li>
            <li>• Choose new plan and provider network</li>
          </ul>
          <button
            onClick={() => setBrowse(true)}
            className="mt-3 text-sm bg-slate-700 hover:bg-slate-800 text-white px-3 py-2 rounded"
          >
            Browse plans on NY State of Health ▶
          </button>
          <p className="text-xs text-slate-500 mt-3">{aca?.citation_text}</p>
        </div>
      </div>

      <div className="bg-amber-50 border border-amber-200 rounded-lg p-5">
        <p className="font-bold text-amber-900 mb-1">→ {recommendation.headline}</p>
        <p className="text-sm text-amber-900">{recommendation.detail}</p>
        {conflict && (
          <p className="text-sm text-amber-900 mt-2 italic">Heads up — {conflict.detail}</p>
        )}
      </div>

      {browse && (
        <div className="mt-8">
          <BrowserFrame flow="aca" profile={profile} onClose={() => setBrowse(false)} />
        </div>
      )}
    </div>
  );
}
