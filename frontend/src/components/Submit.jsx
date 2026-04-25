import { useMemo, useState } from "react";
import { useProfile } from "../state.jsx";
import { downloadPacket } from "../api.js";

const PROGRAM_TO_PACKET = {
  ny_ui: { id: "ny_ui", label: "NY UI application packet" },
  cobra: { id: "cobra", label: "COBRA election letter" },
  ny_snap: { id: "ny_snap", label: "NY SNAP application packet" },
};

const PROGRAM_LABELS = {
  ny_ui: "NY Unemployment Insurance",
  cobra: "COBRA",
  ny_snap: "NY SNAP",
  ny_medicaid: "NY Medicaid",
  aca_marketplace: "ACA Marketplace",
};

function daysFromToday(d) {
  return Math.round((new Date(d).getTime() - Date.now()) / 86400000);
}

export default function Submit() {
  const { profile, results, setScreen } = useProfile();
  const [downloading, setDownloading] = useState(null); // program id while downloading
  const [downloaded, setDownloaded] = useState({});

  const eligible = results.filter((r) => r.status === "eligible" || r.status === "likely_eligible");
  const allDeadlines = useMemo(() => {
    return results.flatMap((r) => r.deadlines.map((d) => ({ ...d, program: r.program }))).sort(
      (a, b) => new Date(a.deadline_date) - new Date(b.deadline_date),
    );
  }, [results]);

  const thisWeek = allDeadlines.filter((d) => daysFromToday(d.deadline_date) <= 7);
  const later = allDeadlines.filter((d) => daysFromToday(d.deadline_date) > 7);

  async function download(packetId) {
    setDownloading(packetId);
    try {
      const blob = await downloadPacket(packetId, profile);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${packetId}_packet.pdf`;
      a.click();
      URL.revokeObjectURL(url);
      setDownloaded((d) => ({ ...d, [packetId]: true }));
    } finally {
      setDownloading(null);
    }
  }

  async function downloadAll() {
    for (const r of eligible) {
      const packet = PROGRAM_TO_PACKET[r.program];
      if (!packet) continue;
      await download(packet.id);
    }
  }

  return (
    <div className="max-w-3xl mx-auto">
      <button onClick={() => setScreen("deadline_setup")} className="text-slate-600 hover:underline text-sm">← Deadlines</button>
      <h2 className="text-3xl font-bold text-navy-800 mt-2 mb-2">You're set</h2>
      <p className="text-slate-600 mb-8">Download your packets, then handle this week's deadlines first.</p>

      <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-sm mb-6">
        <h3 className="font-semibold text-navy-800 mb-3">Application packets</h3>
        <div className="space-y-2">
          {eligible.map((r) => {
            const packet = PROGRAM_TO_PACKET[r.program];
            if (!packet) return null;
            return (
              <div key={r.program} className="flex items-center justify-between border border-slate-100 rounded p-3">
                <div>
                  <div className="font-medium text-slate-900">{packet.label}</div>
                  <div className="text-xs text-slate-500">{PROGRAM_LABELS[r.program]}</div>
                </div>
                <button
                  onClick={() => download(packet.id)}
                  disabled={downloading === packet.id}
                  className="bg-slate-700 hover:bg-slate-800 disabled:bg-slate-400 text-white text-sm px-4 py-2 rounded"
                >
                  {downloading === packet.id ? "..." : downloaded[packet.id] ? "✓ Downloaded" : "Download PDF"}
                </button>
              </div>
            );
          })}
        </div>
        <button onClick={downloadAll} className="mt-4 text-sm underline text-navy-800">Download all eligible packets</button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="bg-red-50 border border-red-200 rounded-lg p-5">
          <h3 className="font-semibold text-red-900 mb-3">⏰ This week (≤ 7 days)</h3>
          {thisWeek.length === 0
            ? <p className="text-sm text-red-800">Nothing critical this week.</p>
            : <ul className="space-y-2 text-sm">
                {thisWeek.map((d, i) => (
                  <li key={i}>
                    <div className="font-medium text-red-900">{d.label}</div>
                    <div className="text-xs text-red-700">by {new Date(d.deadline_date).toLocaleDateString()}</div>
                  </li>
                ))}
              </ul>}
        </div>
        <div className="bg-slate-50 border border-slate-200 rounded-lg p-5">
          <h3 className="font-semibold text-slate-900 mb-3">🗓 Coming up</h3>
          {later.length === 0
            ? <p className="text-sm text-slate-700">Nothing scheduled later.</p>
            : <ul className="space-y-2 text-sm">
                {later.map((d, i) => (
                  <li key={i}>
                    <div className="font-medium text-slate-800">{d.label}</div>
                    <div className="text-xs text-slate-500">by {new Date(d.deadline_date).toLocaleDateString()}</div>
                  </li>
                ))}
              </ul>}
        </div>
      </div>

      <p className="text-xs text-slate-500 mt-8 text-center">
        Safety Net never files anything on your behalf. Every form ends with you.
      </p>
    </div>
  );
}
