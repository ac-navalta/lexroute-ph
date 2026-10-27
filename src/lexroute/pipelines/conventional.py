"""Conventional RAG baseline: embed the raw query, retrieve top-k, generate."""

from lexroute.pipelines.base import Pipeline, PipelineResult


class ConventionalRAG(Pipeline):
    name = "conventional"

    def __init__(self, retriever, generator):
        self.retriever = retriever
        self.generator = generator

    def _run(self, query: str) -> PipelineResult:
        raise NotImplementedError("Build this first: retrieve top-k, then generate.")
