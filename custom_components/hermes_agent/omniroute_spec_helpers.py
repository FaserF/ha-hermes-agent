"""Zero-dependency OmniRoute transport and parsing helpers matching omniroute-spec.json."""

from __future__ import annotations

import json
import random
import re
import time
from collections import OrderedDict
from collections.abc import Callable
from email.utils import parsedate_to_datetime
from typing import Any

RETRY_STATUS_CODES: frozenset[int] = frozenset({429, 502, 503, 504})
DEFAULT_MAX_RETRIES_PER_MODEL = 2
DEFAULT_BASE_BACKOFF_MS = 400
DEFAULT_MAX_BACKOFF_MS = 8_000
DEFAULT_JITTER_RATIO = 0.25

_THINK_TAG_RE = re.compile(r"<think\b[^>]*>.*?</think>", re.IGNORECASE | re.DOTALL)
_UNCLOSED_THINK_RE = re.compile(r"<think\b[^>]*>.*$", re.IGNORECASE | re.DOTALL)
_CODE_FENCE_RE = re.compile(
    r"^\s*```(?:[a-zA-Z0-9_+-]+)?\s*\r?\n?(.*?)\r?\n?```\s*$", re.DOTALL
)
_EMBEDDED_FENCE_RE = re.compile(
    r"```(?:json|[a-zA-Z0-9_+-]+)?\s*\r?\n?(.*?)\r?\n?```",
    re.IGNORECASE | re.DOTALL,
)


def strip_think_tags(text: str) -> str:
    """Remove ``<think>...</think>`` reasoning blocks (including unclosed trailing tags)."""
    if not text:
        return ""
    cleaned = _THINK_TAG_RE.sub("", text)
    cleaned = _UNCLOSED_THINK_RE.sub("", cleaned)
    return cleaned.strip()


def strip_code_fences(text: str) -> str:
    """Unwrap surrounding or embedded markdown code fences if present."""
    if not text:
        return ""
    stripped = text.strip()
    match = _CODE_FENCE_RE.match(stripped)
    if match:
        return match.group(1).strip()
    embedded = _EMBEDDED_FENCE_RE.search(stripped)
    if embedded:
        return embedded.group(1).strip()
    return stripped


def extract_balanced_json(text: str) -> str | None:
    """Extract the first balanced JSON object (``{...}``) or array (``[...]``) from text."""
    if not text:
        return None
    cleaned = strip_code_fences(strip_think_tags(text))
    start_idx = -1
    open_ch = ""
    close_ch = ""
    for i, ch in enumerate(cleaned):
        if ch == "{":
            start_idx, open_ch, close_ch = i, "{", "}"
            break
        if ch == "[":
            start_idx, open_ch, close_ch = i, "[", "]"
            break
    if start_idx == -1:
        return None

    depth = 0
    in_string = False
    escaped = False
    for i in range(start_idx, len(cleaned)):
        ch = cleaned[i]
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return cleaned[start_idx : i + 1]
    return None


def parse_llm_json(text: str, *, default: Any = None) -> Any:
    """Strip think tags and markdown fences, then parse JSON with balanced scan fallback."""
    if not text:
        return default
    cleaned = strip_code_fences(strip_think_tags(text))
    if not cleaned:
        return default
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        extracted = extract_balanced_json(cleaned)
        if extracted is None:
            return default
        try:
            return json.loads(extracted)
        except json.JSONDecodeError:
            return default


def parse_retry_after_seconds(value: Any) -> float | None:
    """Parse numeric or HTTP-date ``Retry-After`` header into non-negative seconds."""
    if not isinstance(value, str) or not value.strip():
        return None
    stripped = value.strip()
    try:
        return max(0.0, float(stripped))
    except ValueError:
        try:
            dt = parsedate_to_datetime(stripped)
            return max(0.0, dt.timestamp() - time.time())
        except (TypeError, ValueError):
            return None


def compute_backoff_seconds(
    attempt: int,
    *,
    base_backoff_ms: int = DEFAULT_BASE_BACKOFF_MS,
    max_backoff_ms: int = DEFAULT_MAX_BACKOFF_MS,
    jitter_ratio: float = DEFAULT_JITTER_RATIO,
    retry_after_header: Any = None,
    rng: Callable[[], float] = random.random,
) -> float:
    """Compute Retry-After-aware exponential backoff with symmetric jitter."""
    parsed = parse_retry_after_seconds(retry_after_header)
    if parsed is not None:
        return min(parsed, max_backoff_ms / 1000.0)
    raw_ms = min(max_backoff_ms, base_backoff_ms * (2**attempt))
    jitter_factor = 1.0 + ((rng() * 2.0) - 1.0) * jitter_ratio
    return max(0.0, (raw_ms * jitter_factor) / 1000.0)


class TTLLRUCache:
    """Lightweight in-memory TTL/LRU cache for idempotent prompt triage responses."""

    def __init__(
        self,
        *,
        max_entries: int = 128,
        default_ttl_seconds: float = 60.0,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self._max_entries = max(1, max_entries)
        self._default_ttl = float(default_ttl_seconds)
        self._clock = clock or time.monotonic
        self._entries: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self.hits = 0
        self.misses = 0

    def get(self, key: str) -> Any | None:
        """Return cached value if present and unexpired, else ``None``."""
        entry = self._entries.get(key)
        if entry is None:
            self.misses += 1
            return None
        expires_at, value = entry
        if expires_at <= self._clock():
            self._entries.pop(key, None)
            self.misses += 1
            return None
        self._entries.move_to_end(key)
        self.hits += 1
        return value

    def set(self, key: str, value: Any, *, ttl_seconds: float | None = None) -> None:
        """Store a value with optional TTL override."""
        ttl = self._default_ttl if ttl_seconds is None else float(ttl_seconds)
        if ttl <= 0:
            self._entries.pop(key, None)
            return
        self._entries[key] = (self._clock() + ttl, value)
        self._entries.move_to_end(key)
        while len(self._entries) > self._max_entries:
            self._entries.popitem(last=False)

    def clear(self) -> None:
        """Remove all cached entries."""
        self._entries.clear()
