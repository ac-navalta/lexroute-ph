"""Multi-step strategy: decompose or iterate retrieval for complex questions."""

from lexroute.pipelines.base import Pipeline, PipelineResult


class MultiStepRAG(Pipeline):
    name = "multi_step"

    def __init__(self, retriever, generator, max_hops: int = 3):
        self.retriever = retriever
        self.generator = generator
        self.max_hops = max_hops

    def _run(self, query: str) -> PipelineResult:
        raise NotImplementedError
