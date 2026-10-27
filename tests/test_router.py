from lexroute.evaluation.retrieval_eval import mrr, recall_at_k
from lexroute.router.policy import (
    ComplexityOnlyPolicy,
    FixedPolicy,
    LanguageAwarePolicy,
    QueryFeatures,
    extract_features,
)


def test_language_detection():
    assert extract_features("What are the requisites of a valid contract?").language == "en"
    assert extract_features("Ano ang mga kailangan para sa isang kontrata?").language == "fil"


def test_fixed_policy_ignores_features():
    policy = FixedPolicy("translate")
    assert policy.choose(QueryFeatures("en", "complex")) == "translate"


def test_language_aware_routes_filipino_to_translate():
    policy = LanguageAwarePolicy()
    assert policy.choose(QueryFeatures("fil", "simple")) == "translate"
    assert policy.choose(QueryFeatures("en", "simple")) == "single_step"
    assert policy.choose(QueryFeatures("en", "complex")) == "multi_step"


def test_complexity_only_ignores_language():
    policy = ComplexityOnlyPolicy()
    assert policy.choose(QueryFeatures("fil", "simple")) == "single_step"


def test_retrieval_metrics():
    assert recall_at_k(["a", "b", "c"], ["b", "d"], k=2) == 0.5
    assert mrr(["x", "b"], ["b"]) == 0.5
