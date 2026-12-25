"""Tests for zero-dependency OmniRoute spec helpers and Hermes client retry backoff."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.hermes_agent.client import HermesAgentClient
from custom_components.hermes_agent.omniroute_spec_helpers import (
    TTLLRUCache,
    compute_backoff_seconds,
    extract_balanced_json,
    parse_llm_json,
    parse_retry_after_seconds,
    strip_code_fences,
    strip_think_tags,
)


def test_think_and_fence_json_parsing() -> None:
    """Strip closed/unclosed think tags and extract JSON from markdown fences or prose."""
    assert strip_think_tags("<think>step 1</think>Final") == "Final"
    assert strip_think_tags("Hello <think>dangling reasoning") == "Hello"
    assert strip_code_fences('```json\n{"a": 1}\n```') == '{"a": 1}'
    assert extract_balanced_json('Result: {"nested": {"x": "}"}} tail') == (
        '{"nested": {"x": "}"}}'
    )
    assert parse_llm_json(
        '<think>check</think>```json\n{"action": "ok", "n": 2}\n```'
    ) == {"action": "ok", "n": 2}
    assert parse_llm_json("no json here", default={}) == {}


def test_retry_after_and_ttl_cache() -> None:
    """Honor numeric Retry-After headers capped at max backoff and expire TTL entries."""
    assert parse_retry_after_seconds("2.5") == 2.5
    assert parse_retry_after_seconds(MagicMock()) is None
    assert compute_backoff_seconds(0, retry_after_header="3.0") == 3.0
    assert compute_backoff_seconds(0, retry_after_header="99.0") == 8.0

    now = [100.0]
    cache = TTLLRUCache(max_entries=2, default_ttl_seconds=10.0, clock=lambda: now[0])
    cache.set("k1", "v1")
    cache.set("k2", "v2")
    assert cache.get("k1") == "v1"
    cache.set("k3", "v3")
    assert cache.get("k2") is None  # LRU evicted
    now[0] = 115.0
    assert cache.get("k1") is None  # TTL expired


@pytest.mark.asyncio
async def test_hermes_client_retries_429_with_retry_after() -> None:
    """Retry transient HTTP 429 responses using Retry-After header before succeeding."""
    session = MagicMock()
    resp_429 = MagicMock(status=429, headers={"Retry-After": "0.1"})
    resp_429.text = AsyncMock(return_value="rate limited")
    cm_429 = AsyncMock()
    cm_429.__aenter__.return_value = resp_429
    cm_429.__aexit__.return_value = None

    resp_200 = MagicMock(status=200, headers={})
    resp_200.json = AsyncMock(
        return_value={"choices": [{"message": {"content": "ok"}}]}
    )
    cm_200 = AsyncMock()
    cm_200.__aenter__.return_value = resp_200
    cm_200.__aexit__.return_value = None

    session.post.side_effect = [cm_429, cm_200]
    client = HermesAgentClient(session, "http://127.0.0.1:8642")

    with patch(
        "custom_components.hermes_agent.client_part2.asyncio.sleep",
        new_callable=AsyncMock,
    ) as mock_sleep:
        res = await client.async_chat_completion(
            messages=[{"role": "user", "content": "hi"}]
        )

    assert res["choices"][0]["message"]["content"] == "ok"
    mock_sleep.assert_awaited_once_with(0.1)
