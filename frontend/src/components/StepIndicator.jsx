const STEPS = [
  { key: "triage", label: "Triage" },
  { key: "upload", label: "Documents" },
  { key: "profile_confirm", label: "Confirm" },
  { key: "gap_filling", label: "Details" },
  { key: "dashboard", label: "Benefits" },
  { key: "deadline_setup", label: "Deadlines" },
  { key: "submit", label: "Done" },
];

export default function StepIndicator({ current }) {
  const idx = STEPS.findIndex((s) => s.key === current);
  if (idx < 0) return null;
  return (
    <ol className="flex items-center gap-1 text-xs font-medium mb-8 max-w-3xl mx-auto">
      {STEPS.map((s, i) => {
        const done = i < idx;
        const active = i === idx;
        return (
          <li key={s.key} className="flex items-center gap-1 flex-1">
            <span className={
              `w-6 h-6 rounded-full flex items-center justify-center text-[10px] ` +
              (done ? "bg-navy-800 text-white" :
               active ? "bg-accent-400 text-white ring-4 ring-accent-100" :
                        "bg-slate-200 text-slate-500")
            }>
              {done ? "✓" : i + 1}
            </span>
            <span className={active ? "text-navy-800 font-semibold" : "text-slate-500"}>{s.label}</span>
            {i < STEPS.length - 1 && <span className={`flex-1 h-px ${done ? "bg-navy-800" : "bg-slate-200"}`} />}
          </li>
        );
      })}
    </ol>
  );
}
