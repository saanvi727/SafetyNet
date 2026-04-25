import { useEffect, useRef, useState } from "react";
import { streamAgent } from "../api.js";

/**
 * Live view of the Playwright agent. Streams AgentEvents over SSE; renders the latest
 * screenshot plus a running event log. Hand-off events get a green "click to submit" CTA.
 */
export default function BrowserFrame({ flow, profile, onClose }) {
  const [events, setEvents] = useState([]);
  const [latestShot, setLatestShot] = useState(null);
  const [handoffMsg, setHandoffMsg] = useState(null);
  const [done, setDone] = useState(false);
  const cancelRef = useRef(null);

  useEffect(() => {
    cancelRef.current = streamAgent(flow, profile, (ev) => {
      setEvents((es) => [...es, ev]);
      if (ev.screenshot_b64) setLatestShot(`data:image/png;base64,${ev.screenshot_b64}`);
      if (ev.kind === "handoff") setHandoffMsg(ev.message);
      if (ev.kind === "done" || ev.kind === "error") setDone(true);
    });
    return () => cancelRef.current?.();
  }, [flow]);

  return (
    <div className="bg-slate-900 text-slate-100 rounded-lg overflow-hidden">
      <div className="flex items-center justify-between bg-slate-800 px-4 py-2">
        <div className="text-sm">Agent is working — flow: <code>{flow}</code></div>
        <button onClick={onClose} className="text-xs underline">Close</button>
      </div>

      <div className="grid grid-cols-3">
        <div className="col-span-2 bg-black flex items-center justify-center min-h-[500px]">
          {latestShot
            ? <img src={latestShot} alt="agent screenshot" className="max-w-full max-h-[600px]" />
            : <div className="text-slate-500">Waiting for first screenshot...</div>}
        </div>
        <div className="col-span-1 bg-slate-800 p-3 max-h-[600px] overflow-y-auto text-xs space-y-2">
          {events.map((ev, i) => (
            <div key={i} className={
              ev.kind === "thinking" ? "text-blue-300" :
              ev.kind === "action" ? "text-green-300" :
              ev.kind === "handoff" ? "text-amber-300 font-bold" :
              ev.kind === "error" ? "text-red-300" :
              "text-slate-300"
            }>
              <span className="opacity-60">[{ev.kind}]</span> {ev.message}
            </div>
          ))}
        </div>
      </div>

      {handoffMsg && (
        <div className="bg-amber-100 text-amber-900 p-4 border-t-2 border-amber-400">
          <p className="font-bold mb-2">🛑 Agent stopped — your turn.</p>
          <p className="text-sm">{handoffMsg}</p>
        </div>
      )}
      {done && !handoffMsg && (
        <div className="bg-slate-700 p-3 text-slate-300 text-sm">Flow complete.</div>
      )}
    </div>
  );
}
