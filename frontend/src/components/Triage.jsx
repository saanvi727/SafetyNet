import { useProfile } from "../state.jsx";

export default function Triage() {
  const { profile, update, setScreen } = useProfile();
  const ready = profile.job_loss_date && profile.separation_type;

  return (
    <div className="max-w-xl mx-auto">
      <h2 className="text-3xl font-bold text-navy-900 mb-2">Three quick questions</h2>
      <p className="text-slate-600 mb-8">So we know what to look up and what to skip.</p>

      <div className="card p-6 space-y-6">
        <div>
          <label htmlFor="job_loss_date" className="field-label">When did you lose your job?</label>
          <input id="job_loss_date" type="date" className="field-input"
            value={profile.job_loss_date ?? ""} onChange={(e) => update({ job_loss_date: e.target.value })} />
        </div>

        <div>
          <label htmlFor="state" className="field-label">Do you live in New York State?</label>
          <select id="state" className="field-input" value={profile.state} onChange={(e) => update({ state: e.target.value })}>
            <option value="NY">Yes — New York</option>
          </select>
          <p className="text-xs text-slate-500 mt-1">Currently NY only. Architecture supports adding states.</p>
        </div>

        <div>
          <label htmlFor="separation_type" className="field-label">What kind of separation was it?</label>
          <select id="separation_type" className="field-input"
            value={profile.separation_type ?? ""}
            onChange={(e) => update({ separation_type: e.target.value })}>
            <option value="">— Select —</option>
            <option value="laid_off">Laid off / lack of work</option>
            <option value="reduced_hours">Hours reduced</option>
            <option value="fired">Discharged</option>
            <option value="quit_good_cause">Quit with good cause</option>
            <option value="quit_no_cause">Quit without good cause</option>
          </select>
        </div>
      </div>

      <div className="flex justify-between mt-6">
        <button onClick={() => setScreen("landing")} className="text-slate-600 hover:underline text-sm">← Back</button>
        <button disabled={!ready} onClick={() => setScreen("upload")}
          className="btn-primary disabled:bg-slate-300 disabled:hover:bg-slate-300 px-6 py-3">
          Next: upload documents →
        </button>
      </div>
    </div>
  );
}
