"""Thin wrapper around the Anthropic SDK with retries.

Two model tiers:
- REASONING_MODEL — claude-opus-4-7. Used for the conflict detector and the
  computer-use brain. The reasoning matters here.
- PARSING_MODEL — claude-sonnet-4-6. Used for document vision parsing where
  speed/cost beat extra reasoning headroom.
"""
from __future__ import annotations

import os
import time
from functools import lru_cache
from typing import Any

from anthropic import Anthropic, APIStatusError, RateLimitError

REASONING_MODEL = "claude-opus-4-7"
PARSING_MODEL = "claude-sonnet-4-6"


@lru_cache(maxsize=1)
def get_client() -> Anthropic:
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY is not set. Add it to backend/.env (see .env.example)."
        )
    return Anthropic(api_key=key)


def call_with_retry(create_fn, *, max_attempts: int = 3, base_delay: float = 1.5, **kwargs) -> Any:
    """Call an Anthropic SDK create() with bounded exponential backoff on rate-limit/5xx."""
    last_err: Exception | None = None
    for attempt in range(max_attempts):
        try:
            return create_fn(**kwargs)
        except RateLimitError as e:
            last_err = e
            time.sleep(base_delay * (2 ** attempt))
        except APIStatusError as e:
            if e.status_code >= 500:
                last_err = e
                time.sleep(base_delay * (2 ** attempt))
            else:
                raise
    assert last_err is not None
    raise last_err
