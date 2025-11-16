"""Compatibility helpers for Python 3.13 and Pydantic/FastAPI."""
from __future__ import annotations

import inspect
from typing import ForwardRef


def patch_forward_ref() -> None:
    """Backport the <=3.12 ForwardRef signature expected by Pydantic 1.x."""

    original = getattr(ForwardRef, "_evaluate", None)
    if not original:
        return

    signature = inspect.signature(original)
    if "recursive_guard" not in signature.parameters:
        return

    type_params_default = signature.parameters.get("type_params").default  # type: ignore[assignment]

    def _evaluate(self, globalns, localns, type_params=type_params_default, *, recursive_guard=None):  # type: ignore[override]
        if recursive_guard is None:
            recursive_guard = set()
        return original(self, globalns, localns, type_params, recursive_guard=recursive_guard)

    ForwardRef._evaluate = _evaluate  # type: ignore[assignment]


patch_forward_ref()
