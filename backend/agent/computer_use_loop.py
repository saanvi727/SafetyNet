"""DOM-based browser agent.

Why not Claude's computer-use tool? `claude-opus-4-7` doesn't expose `computer_20250124`
as a tool type (verified at runtime — server returns invalid_request_error). So instead
of pixel coordinates, we give Claude:

  1. A screenshot (vision)
  2. A serialized list of interactive DOM elements with stable CSS selectors
  3. A custom `browser_action` tool that returns {action, selector, value, reasoning}

Playwright executes the chosen action. Loop until handoff or completion.

Same agentic feel for the demo (live screenshots + reasoning trace stream over SSE),
more reliable than coordinate-clicking.
"""
from __future__ import annotations

import base64
from collections.abc import AsyncIterator
from typing import Any

from playwright.async_api import Page, TimeoutError as PWTimeout

from claude_client import PARSING_MODEL, get_client
from models import AgentEvent

# Sonnet for the agent loop: 5x cheaper, much higher rate limits, and "click this button"
# is well within sonnet's reasoning. We reserve opus for the conflict detector.
AGENT_MODEL = PARSING_MODEL

VIEWPORT_W = 1280
VIEWPORT_H = 800
MAX_ELEMENTS = 40
ACTION_TIMEOUT_MS = 5000


BROWSER_TOOL = {
    "name": "browser_action",
    "description": (
        "Take a single action on the current page. Use the selectors listed in the "
        "INTERACTIVE ELEMENTS section verbatim. If the goal is reached or you've "
        "hit a handoff point (final submit, identity wall), use stop_for_handoff."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "enum": ["click", "fill", "select", "press_key", "scroll", "stop_for_handoff", "stop_done", "stop_blocked"],
            },
            "selector": {"type": "string", "description": "CSS selector copied from INTERACTIVE ELEMENTS. Required for click/fill/select."},
            "value": {"type": "string", "description": "Text for fill, option value for select, key for press_key (e.g. 'Enter')."},
            "reasoning": {"type": "string", "description": "One sentence on why this action — surfaced to the user."},
        },
        "required": ["action", "reasoning"],
    },
}

SYSTEM_PROMPT = (
    "You are Safety Net's browser agent. You drive a real browser one action at a "
    "time using the browser_action tool. You see a screenshot and a list of interactive "
    "elements with their CSS selectors.\n\n"
    "HARD RULES:\n"
    "1. NEVER click a final 'Submit', 'File Claim', 'Send', or 'Confirm' button — "
    "use stop_for_handoff when you reach one.\n"
    "2. NEVER invent values. Only fill from the FACTS section. If a required field "
    "has no fact, use stop_blocked and explain.\n"
    "3. NEVER bypass identity verification (ID.me, NY.gov login). If you hit one, "
    "use stop_for_handoff.\n"
    "4. Use selectors EXACTLY as shown in INTERACTIVE ELEMENTS — don't invent your own.\n"
    "5. Take ONE action per turn.\n"
)


async def _screenshot_png_b64(page: Page) -> str:
    """High-quality PNG for the frontend stream (judges see this)."""
    png = await page.screenshot(type="png", full_page=False)
    return base64.b64encode(png).decode("ascii")


async def _screenshot_jpeg_b64(page: Page) -> str:
    """Low-token JPEG for Claude. PNG screenshots are ~13k tokens; JPEG is ~3-4k."""
    jpeg = await page.screenshot(type="jpeg", quality=55, full_page=False)
    return base64.b64encode(jpeg).decode("ascii")


async def _interactive_elements(page: Page) -> list[dict]:
    """Snapshot visible interactive elements with stable CSS selectors."""
    return await page.evaluate(f"""() => {{
        const MAX = {MAX_ELEMENTS};
        const out = [];
        const tags = ['button', 'a', 'input', 'select', 'textarea'];
        const all = document.querySelectorAll(tags.join(','));
        for (const el of all) {{
            if (out.length >= MAX) break;
            const rect = el.getBoundingClientRect();
            if (rect.width === 0 || rect.height === 0) continue;
            if (rect.bottom < 0 || rect.top > window.innerHeight + 200) continue;
            const tag = el.tagName.toLowerCase();
            const text = (el.innerText || el.value || el.placeholder || el.getAttribute('aria-label') || '').trim().slice(0, 80);
            const id = el.id;
            const name = el.getAttribute('name');
            const type = el.getAttribute('type');
            // Build a stable selector preferring id > name > tag+text
            let selector;
            if (id) selector = '#' + CSS.escape(id);
            else if (name) selector = `${{tag}}[name="${{name}}"]`;
            else if (tag === 'button' || tag === 'a') selector = `${{tag}}:has-text(${{JSON.stringify(text.slice(0, 40))}})`;
            else selector = tag;
            out.push({{
                tag, type: type || '', text, selector,
                placeholder: el.getAttribute('placeholder') || '',
                label: el.getAttribute('aria-label') || '',
            }});
        }}
        return out;
    }}""")


def _format_elements(elements: list[dict]) -> str:
    lines = []
    for i, e in enumerate(elements):
        bits = [f"#{i}", f"<{e['tag']}>"]
        if e['type']:
            bits.append(f"type={e['type']}")
        if e['text']:
            bits.append(f"text={e['text']!r}")
        if e['placeholder']:
            bits.append(f"placeholder={e['placeholder']!r}")
        if e['label']:
            bits.append(f"label={e['label']!r}")
        bits.append(f"selector={e['selector']}")
        lines.append("  " + " | ".join(bits))
    return "\n".join(lines) if lines else "  (none visible)"


async def _execute(page: Page, params: dict) -> tuple[str, bool]:
    """Run one action. Returns (human_message, should_stop)."""
    action = params.get("action", "")
    selector = params.get("selector", "")
    value = params.get("value", "")

    if action in ("stop_for_handoff", "stop_done", "stop_blocked"):
        return params.get("reasoning", action), True

    try:
        if action == "click":
            await page.locator(selector).first.click(timeout=ACTION_TIMEOUT_MS)
            await page.wait_for_load_state("domcontentloaded", timeout=ACTION_TIMEOUT_MS)
            return f"clicked {selector}", False
        if action == "fill":
            await page.locator(selector).first.fill(value or "", timeout=ACTION_TIMEOUT_MS)
            return f"filled {selector} with {value!r}", False
        if action == "select":
            await page.locator(selector).first.select_option(value, timeout=ACTION_TIMEOUT_MS)
            return f"selected {value!r} in {selector}", False
        if action == "press_key":
            await page.keyboard.press(value or "Enter")
            return f"pressed {value or 'Enter'}", False
        if action == "scroll":
            await page.evaluate("window.scrollBy(0, 400)")
            return "scrolled down", False
    except PWTimeout:
        return f"timeout on {action} {selector}", False
    except Exception as e:
        return f"error on {action} {selector}: {e}", False
    return f"unknown action: {action}", False


async def run_agent(
    page: Page,
    objective: str,
    context_facts: str,
    *,
    max_steps: int = 20,
    system_prefix: str = "",
) -> AsyncIterator[AgentEvent]:
    """Stateless prompting: each step we send only the current screenshot + element list +
    a short text log of past actions. No conversation history accumulation. This keeps
    per-step input tokens flat (~5k) so we don't blow the rate limit mid-demo.
    """
    client = get_client()

    initial_shot_png = await _screenshot_png_b64(page)
    yield AgentEvent(kind="screenshot", message=f"starting at {page.url}",
                     url=page.url, screenshot_b64=initial_shot_png)

    action_log: list[str] = []  # short bullet list, replayed each turn for memory

    for step in range(max_steps):
        elements = await _interactive_elements(page)
        elements_str = _format_elements(elements)
        shot_jpeg = await _screenshot_jpeg_b64(page)

        log_str = "\n".join(f"  {i+1}. {a}" for i, a in enumerate(action_log[-10:])) or "  (none yet)"
        system = (
            (system_prefix + "\n\n" if system_prefix else "")
            + SYSTEM_PROMPT
            + f"\n\nOBJECTIVE: {objective}\n\nFACTS:\n{context_facts}\n"
            + f"\nACTIONS YOU'VE TAKEN SO FAR (last 10):\n{log_str}\n"
        )
        user_text = (
            f"Step {step + 1} / {max_steps}\n"
            f"URL: {page.url}\n\n"
            f"INTERACTIVE ELEMENTS:\n{elements_str}\n\n"
            f"Choose ONE next action. If the form is fully filled and you've reached "
            f"the Submit button area, use stop_for_handoff."
        )

        resp = client.messages.create(
            model=AGENT_MODEL,
            max_tokens=400,
            tools=[BROWSER_TOOL],
            tool_choice={"type": "tool", "name": "browser_action"},
            system=system,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": shot_jpeg}},
                    {"type": "text", "text": user_text},
                ],
            }],
        )

        text_blocks = [b for b in resp.content if getattr(b, "type", None) == "text"]
        for tb in text_blocks:
            t = (tb.text or "").strip()
            if t:
                yield AgentEvent(kind="thinking", message=t)

        tool_uses = [b for b in resp.content if getattr(b, "type", None) == "tool_use"]
        if not tool_uses:
            yield AgentEvent(kind="done", message="agent ended without an action")
            return

        params = tool_uses[0].input or {}
        action = params.get("action", "")
        reasoning = params.get("reasoning", "")
        if reasoning:
            yield AgentEvent(kind="thinking", message=reasoning)
        yield AgentEvent(kind="action", message=f"step {step + 1}: {action}",
                         url=page.url, action_detail=params)

        msg, should_stop = await _execute(page, params)
        new_shot_png = await _screenshot_png_b64(page)
        yield AgentEvent(kind="screenshot", message=msg, url=page.url, screenshot_b64=new_shot_png)

        # Record what happened for next turn's memory
        action_log.append(f"{action} {params.get('selector', '')} → {msg[:60]}")

        if should_stop:
            kind = "handoff" if action == "stop_for_handoff" else (
                "done" if action == "stop_done" else "error"
            )
            yield AgentEvent(kind=kind, message=msg, url=page.url, screenshot_b64=new_shot_png)
            return

    yield AgentEvent(kind="error", message=f"hit max_steps={max_steps} without completing")
