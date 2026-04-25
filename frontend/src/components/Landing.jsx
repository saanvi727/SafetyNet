import { useProfile } from "../state.jsx";

const PROGRAMS = [
  { name: "Unemployment", est: "up to $869/wk" },
  { name: "COBRA", est: "60-day window" },
  { name: "SNAP", est: "up to $973/mo" },
  { name: "Health Coverage", est: "Medicaid or ACA" },
];

export default function Landing() {
  const { setScreen } = useProfile();
  return (
    <div className="text-center mt-10 mb-20">
      <p className="text-sm uppercase tracking-widest text-accent-700 font-semibold mb-4">For laid-off New Yorkers</p>
      <h1 className="text-6xl font-bold text-navy-900 mb-6 leading-tight">Safety Net</h1>
      <p className="text-xl text-slate-700 max-w-2xl mx-auto mb-3">
        We figure out every benefit you're entitled to and prepare your applications.
      </p>
      <p className="text-base text-slate-600 max-w-xl mx-auto mb-10">
        15 minutes. Four programs. One agent that does the paperwork — but never clicks submit on your behalf.
      </p>

      <button
        onClick={() => setScreen("triage")}
        className="btn-primary px-8 py-4 text-lg shadow-cardHover"
      >
        Get started — 15 minutes →
      </button>

      <div className="mt-16 grid grid-cols-2 md:grid-cols-4 gap-3 max-w-3xl mx-auto">
        {PROGRAMS.map((p) => (
          <div key={p.name} className="card p-4 text-left">
            <div className="text-sm font-semibold text-navy-800">{p.name}</div>
            <div className="text-xs text-slate-500 mt-1">{p.est}</div>
          </div>
        ))}
      </div>

      <p className="text-xs text-slate-500 mt-12 max-w-readable mx-auto">
        We never log in for you, never submit on your behalf, never store your documents.
        Every eligibility decision cites the rule it's based on.
      </p>
    </div>
  );
}
