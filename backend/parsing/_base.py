"""Shared helpers for document-vision parsers.

Each parser passes an image OR PDF to Claude and forces a single tool call,
which gives us structured JSON instead of prose. Sonnet-4-6 — cheap, fast.
"""
from __future__ import annotations

import base64

from claude_client import PARSING_MODEL, get_client
from models import DocType, ParsedDocument


def _is_pdf(content_type: str) -> bool:
    return bool(content_type) and "pdf" in content_type.lower()


def _image_media_type(content_type: str) -> str:
    if content_type and content_type.startswith("image/"):
        return content_type
    return "image/png"


def parse_with_tool(
    file_bytes: bytes,
    *,
    content_type: str,
    doc_type: DocType,
    system_prompt: str,
    tool_name: str,
    tool_description: str,
    tool_schema: dict,
) -> ParsedDocument:
    client = get_client()
    b64 = base64.b64encode(file_bytes).decode("ascii")

    if _is_pdf(content_type):
        # PDFs go in a 'document' block; Claude reads each page as vision under the hood.
        attachment = {
            "type": "document",
            "source": {"type": "base64", "media_type": "application/pdf", "data": b64},
        }
    else:
        attachment = {
            "type": "image",
            "source": {"type": "base64", "media_type": _image_media_type(content_type), "data": b64},
        }

    resp = client.messages.create(
        model=PARSING_MODEL,
        max_tokens=1024,
        system=system_prompt,
        tools=[{
            "name": tool_name,
            "description": tool_description,
            "input_schema": tool_schema,
        }],
        tool_choice={"type": "tool", "name": tool_name},
        messages=[{
            "role": "user",
            "content": [
                attachment,
                {"type": "text", "text": "Extract fields. If unsure of a value, return null and note it in confidence_notes."},
            ],
        }],
    )

    tool_uses = [b for b in resp.content if getattr(b, "type", None) == "tool_use"]
    if not tool_uses:
        return ParsedDocument(doc_type=doc_type, fields={}, confidence_notes="Model did not call the tool.")

    payload = tool_uses[0].input or {}
    notes = payload.pop("confidence_notes", "")
    return ParsedDocument(doc_type=doc_type, fields=payload, confidence_notes=notes)
