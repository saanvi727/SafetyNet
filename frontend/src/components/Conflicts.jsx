// Placeholder — conflicts also render inline on the dashboard. Teammate task in TEAMMATES.md.
import { useProfile } from "../state.jsx";

export default function Conflicts() {
  const { setScreen } = useProfile();
  return (
    <div>
      <h2 className="text-3xl font-bold text-navy-800 mb-4">Cross-program tradeoffs</h2>
      <p className="text-slate-600">See dashboard for now.</p>
      <button onClick={() => setScreen("dashboard")} className="mt-4 underline">← Dashboard</button>
    </div>
  );
}
