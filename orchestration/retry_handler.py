"""Bounded retry handler with exponential backoff."""
from __future__ import annotations

import time
from typing import Callable, TypeVar

T = TypeVar("T")


def run_with_retry(
    func: Callable[[], T],
    max_retries: int = 3,
    backoff_seconds: float = 0.2,
    stage_name: str = "stage",
) -> T:
    last_exc: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            return func()
        except Exception as exc:
            last_exc = exc
            if attempt < max_retries:
                time.sleep(backoff_seconds * attempt)
    raise RuntimeError(f"Stage '{stage_name}' failed after {max_retries} attempts: {last_exc}") from last_exc
