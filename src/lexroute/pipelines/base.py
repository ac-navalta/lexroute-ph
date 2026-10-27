"""Shared interface every pipeline implements.

Conventional RAG, the fixed-strategy baselines and the adaptive router all
return a PipelineResult, so evaluation code can treat them identically.
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class RetrievedChunk:
    doc_id: str
    text: str
    score: float
    source: str | None = None  # e.g. "Civil Code Art. 1156" or a G.R. number


@dataclass
class PipelineResult:
    query: str
    answer: str
    strategy: str
    retrieved: list[RetrievedChunk] = field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    retrieval_ops: int = 0
    latency_s: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


class Pipeline(ABC):
    """Base class for all RAG pipelines."""

    name: str = "base"

    @abstractmethod
    def _run(self, query: str) -> PipelineResult:
        """Implement retrieval + generation here."""

    def answer(self, query: str) -> PipelineResult:
        start = time.perf_counter()
        result = self._run(query)
        result.latency_s = time.perf_counter() - start
        return result
