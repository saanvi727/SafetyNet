import { useMemo, useState } from "react";
import { useProfile } from "../state.jsx";
import { scheduleSms } from "../api.js";

const SEVERITY_STYLE = {
  critical: { dot: "bg-red-500", row: "border-red-200 bg-red-50", label: "Critical" },
  important: { dot: "bg-amber-500", row: "border-amber-200 bg-amber-50", label: "Important" },
  reminder: { dot: "bg-slate-400", row: "border-slate-200 bg-white", label: "Reminder" },
};

function fmt(d) {
  return new Date(d).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
}

function daysFromToday(d) {
  const ms = new Date(d).getTime() - Date.now();
  return Math.round(ms / 86400000);
}

export default function DeadlineSetup() {
  const { results, setScreen } = useProfile();
  const [phone, setPhone] = useState("");
  const [smsState, setSmsState] = useState("idle"); // idle | sending | sent | error

  const deadlines = useMemo(() => {
    const all = results.flatMap((r) => r.deadlines.map((d) => ({ ...d, programLabel: r.program })));
    return all.sort((a, b) => new Date(a.deadline_date) - new Date(b.deadline_date));
  }, [results]);

  async function send() {
    if (!phone) return;
    setSmsState("sending");
    try {
      await scheduleSms(phone, deadlines);
      setSmsState("sent");
    } catch {
      setSmsState("error");
    }
  }

  return (
    <div className="max-w-3xl mx-auto">
      <button onClick={() => setScreen("dashboard")} className="text-slate-600 hover:underline text-sm">← Dashboard</button>
      <h2 className="text-3xl font-bold text-navy-800 mt-2 mb-2">Your deadline timeline</h2>
      <p className="text-slate-600 mb-8">Miss a critical deadline and you can lose the benefit. We'll text you reminders.</p>

      <ol className="relative border-l-2 border-slate-200 ml-3 mb-10">
        {deadlines.length === 0 && (
          <li className="text-slate-500 italic ml-6 mb-4">No active deadlines from your eligibility results.</li>
        )}
        {deadlines.map((d, i) => {
          const style = SEVERITY_STYLE[d.severity] ?? SEVERITY_STYLE.reminder;
          const days = daysFromToday(d.deadline_date);
          return (
            <li key={i} className="ml-6 mb-6">
              <span className={`absolute -left-[7px] w-3 h-3 rounded-full ${style.dot} ring-4 ring-white`} />
              <div className={`p-3 border rounded ${style.row}`}>
                <div className="flex items-center justify-between mb-1">
                  <span className="text-xs uppercase tracking-wide font-semibold text-slate-700">{style.label} · {d.programLabel}</span>
                  <span className="text-xs text-slate-600">{fmt(d.deadline_date)} ({days >= 0 ? `in ${days}d` : `${-days}d ago`})</span>
                </div>
                <div className="text-sm text-slate-900">{d.label}</div>
              </div>
            </li>
          );
        })}
      </ol>

      <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-sm">
        <h3 className="font-semibold text-navy-800 mb-2">SMS reminders</h3>
        <p className="text-sm text-slate-600 mb-3">We'll send a confirmation now and reminders 7/3/1 days before each critical deadline.</p>
        <div className="flex gap-2">
          <input
            type="tel"
            placeholder="+1 555 555 5555"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            className="flex-1 border rounded p-2"
          />
          <button
            onClick={send}
            disabled={!phone || smsState === "sending"}
            className="bg-navy-800 hover:bg-navy-700 disabled:bg-slate-400 text-white px-5 py-2 rounded font-semibold"
          >
            {smsState === "sending" ? "Sending..." : smsState === "sent" ? "✓ Sent" : "Set up reminders"}
          </button>
        </div>
        {smsState === "error" && <p className="text-sm text-red-700 mt-2">Couldn't send. Check the number format.</p>}
      </div>

      <div className="flex justify-end mt-8">
        <button onClick={() => setScreen("submit")} className="bg-navy-800 hover:bg-navy-700 text-white px-6 py-3 rounded font-semibold">
          Next: download packets →
        </button>
      </div>
    </div>
  );
}
