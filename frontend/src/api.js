// All backend calls live here. Vite proxies /api → http://localhost:8000.

export async function evaluate(profile) {
  const r = await fetch("/api/evaluate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(profile),
  });
  if (!r.ok) throw new Error(`evaluate failed: ${r.status}`);
  return r.json();
}

export async function detectConflicts(profile, results) {
  const r = await fetch("/api/conflicts", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ profile, results }),
  });
  if (!r.ok) throw new Error(`conflicts failed: ${r.status}`);
  return r.json();
}

export async function parseDocument(docType, file) {
  const fd = new FormData();
  fd.append("doc_type", docType);
  fd.append("file", file);
  const r = await fetch("/api/parse-document", { method: "POST", body: fd });
  if (!r.ok) throw new Error(`parse failed: ${r.status}`);
  return r.json();
}

export async function downloadPacket(program, profile) {
  const r = await fetch(`/api/packet/${program}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(profile),
  });
  if (!r.ok) throw new Error(`packet failed: ${r.status}`);
  return r.blob();
}

export async function scheduleSms(phone, deadlines) {
  const r = await fetch("/api/sms/schedule", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ phone, deadlines }),
  });
  return r.json();
}

/**
 * Stream Server-Sent Events from a Playwright agent flow.
 * onEvent receives each AgentEvent. Returns a cancel function.
 */
export function streamAgent(flowName, profile, onEvent) {
  const ctrl = new AbortController();
  (async () => {
    try {
      const resp = await fetch(`/api/agent/run/${flowName}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(profile),
        signal: ctrl.signal,
      });
      if (!resp.body) return;
      const reader = resp.body.getReader();
      const decoder = new TextDecoder();
      let buf = "";
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        // SSE frames are separated by blank lines. Each frame's payload starts with "data: ".
        let idx;
        while ((idx = buf.indexOf("\n\n")) !== -1) {
          const frame = buf.slice(0, idx);
          buf = buf.slice(idx + 2);
          const line = frame.split("\n").find((l) => l.startsWith("data: "));
          if (!line) continue;
          try {
            onEvent(JSON.parse(line.slice(6)));
          } catch {
            /* ignore malformed frame */
          }
        }
      }
    } catch (e) {
      if (e.name !== "AbortError") onEvent({ kind: "error", message: String(e) });
    }
  })();
  return () => ctrl.abort();
}
