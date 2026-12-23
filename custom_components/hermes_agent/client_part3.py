# mypy: ignore-errors
"""Extracted methods (part 3) for HermesAgentClient."""

from __future__ import annotations


class _HermesAgentClientPart3Mixin:
    """Mixin part 3 for HermesAgentClient."""

    @property
    def v1_url(self) -> str:
        """Return the v1 API URL."""
        return self._v1_url

    @property
    def root_url(self) -> str:
        """Return the root gateway URL."""
        return self._root_url
