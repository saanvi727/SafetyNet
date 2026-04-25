import { useState } from "react";
import { useProfile } from "../state.jsx";
import { downloadPacket } from "../api.js";
import BrowserFrame from "./BrowserFrame.jsx";

const PROGRAM_TO_FLOW = {
  ny_ui: "ny_ui",
  ny_snap: "snap",
  aca_marketplace: "aca",
};

const PROGRAM_LABELS = {
  ny_ui: "NY Unemployment Insurance",
  ny_snap: "NY SNAP",
  cobra: "COBRA",
  aca_marketplace: "ACA Marketplace",
  ny_medicaid: "NY Medicaid",
};

export default function ProgramDetail() {
  const { profile, results, setScreen } = useProfile();
  const program = profile._selected_program ?? results[0]?.program;
  const result = results.find((r) => r.program === program);
  const [agentRunning, setAgentRunning] = useState(false);

  async function getPacket() {
    const blob = await downloadPacket(program === "aca_marketplace" ? "ny_ui" : program, profile);
    const url = URL.createObjectURL(blob);
    window.open(url, "_blank");
  }

  if (!result) return <div>Pick a program from the dashboard.</div>;

  const flow = PROGRAM_TO_FLOW[program];

  return (
    <div>
      <button onClick={() => setScreen("dashboard")} className="text-slate-600 hover:underline mb-4">← Dashboard</button>
      <h2 className="text-3xl font-bold text-navy-800 mb-2">{PROGRAM_LABELS[program]}</h2>
      <p className="text-slate-600 mb-6">{result.citation_text}</p>

      <div className="flex gap-3 mb-6">
        <button onClick={getPacket} className="bg-slate-700 hover:bg-slate-800 text-white px-4 py-2 rounded">
          Download application packet (PDF)
        </button>
        {flow && (
          <button onClick={() => setAgentRunning(true)} className="bg-navy-800 hover:bg-navy-700 text-white px-4 py-2 rounded">
            Watch agent prepare it ▶
          </button>
        )}
      </div>

      {agentRunning && flow && (
        <BrowserFrame flow={flow} profile={profile} onClose={() => setAgentRunning(false)} />
      )}
    </div>
  );
}
