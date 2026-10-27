"""Translate/rewrite strategy: turn a Filipino query into English legal phrasing,
then retrieve against the English corpus and answer in the user's language."""

from lexroute.pipelines.base import Pipeline, PipelineResult


class TranslateRAG(Pipeline):
    name = "translate"

    def __init__(self, retriever, generator):
        self.retriever = retriever
        self.generator = generator

    def _run(self, query: str) -> PipelineResult:
        raise NotImplementedError
