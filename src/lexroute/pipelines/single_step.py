"""Single-step strategy: one retrieval pass (optionally reranked), then generate."""

from lexroute.pipelines.base import Pipeline, PipelineResult


class SingleStepRAG(Pipeline):
    name = "single_step"

    def __init__(self, retriever, generator):
        self.retriever = retriever
        self.generator = generator

    def _run(self, query: str) -> PipelineResult:
        raise NotImplementedError
