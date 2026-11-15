from pathlib import Path

import pytest

from lexroute.config import (
    ConfigError,
    deep_merge,
    load_config,
    read_yaml,
    require_runnable,
)

CONFIGS = Path(__file__).resolve().parents[2] / "configs"


def _write(tmp_path, name, text):
    (tmp_path / name).write_text(text, encoding="utf-8")
    return tmp_path / name


@pytest.fixture
def cfg_dir(tmp_path):
    (tmp_path / "base.yaml").write_text(
        (CONFIGS / "base.yaml").read_text(encoding="utf-8"), encoding="utf-8"
    )
    return tmp_path


def test_deep_merge():
    base = {"a": 1, "b": {"x": 1, "y": 2}, "c": [1, 2]}
    out = deep_merge(base, {"b": {"y": 3}, "c": [9]})
    assert out == {"a": 1, "b": {"x": 1, "y": 3}, "c": [9]}
    assert base["b"]["y"] == 2  # base untouched


def test_base_defaults_match_spec():
    cfg = load_config(CONFIGS / "base.yaml").config
    assert cfg.condition is None
    assert cfg.seed == 2026
    assert cfg.retrieval.mode == "hybrid"
    assert cfg.retrieval.per_list_k == 20 and cfg.retrieval.rrf_k == 60
    assert cfg.retrieval.reranker == "off"
    assert (cfg.budget.articles, cfg.budget.passages) == (5, 3)
    assert cfg.r2.hyde is False
    assert (cfg.r3.max_subqueries, cfg.r3.link_hops, cfg.r3.max_iterations) == (3, 1, 1)
    assert cfg.r3.decisions_per_article == 2
    assert cfg.abstain.threshold is None
    assert cfg.router.type == "none" and cfg.router.features == ["complexity", "language"]
    g = cfg.generator
    assert g.model == "gemma-4-31b" and g.max_output_tokens == 700
    assert g.thinking is False and g.aux_thinking is False and g.decoding == "greedy"


EXPECTED = {
    "c0": ("C0", "off", "none", None),
    "c1": ("C1", "dense_only", "none", None),
    "c2": ("C2", "hybrid", "fixed", "R1"),
    "c3": ("C3", "hybrid", "fixed", "R2"),
    "c4": ("C4", "hybrid", "fixed", "R3"),
    "c5": ("C5", "hybrid", "rules", None),
    "c6": ("C6", "hybrid", "learned", None),
    "c7": ("C7", "hybrid", "learned", None),
    "c8": ("C8", "hybrid", "none", None),
}


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_every_condition_file_loads(name):
    loaded = load_config(CONFIGS / f"{name}.yaml")
    cfg = loaded.config
    assert (cfg.condition, cfg.retrieval.mode, cfg.router.type, cfg.router.fixed_route) == (
        EXPECTED[name]
    )
    assert len(loaded.sha256) == 64


def test_condition_specific_overrides():
    c0 = load_config(CONFIGS / "c0.yaml").config
    assert c0.prompts.answer == "prompts/answer_closed_v2.txt"
    assert c0.prompts.rewrite == "prompts/rewrite_v1.txt"  # untouched by the merge
    assert load_config(CONFIGS / "c6.yaml").config.router.features == ["complexity"]
    assert load_config(CONFIGS / "c7.yaml").config.router.features == ["complexity", "language"]


def test_condition_hashes_differ_and_are_stable():
    hashes = {n: load_config(CONFIGS / f"{n}.yaml").sha256 for n in EXPECTED}
    assert len(set(hashes.values())) == len(hashes)
    assert load_config(CONFIGS / "c3.yaml").sha256 == hashes["c3"]


def test_unknown_key_rejected_with_dotted_path(cfg_dir):
    p = _write(cfg_dir, "c9.yaml", "condition: C2\nretrieval:\n  per_list: 10\n")
    with pytest.raises(ConfigError) as exc:
        load_config(p)
    msg = str(exc.value)
    assert "c9.yaml" in msg
    assert "unknown key 'retrieval.per_list'" in msg


def test_unknown_top_level_key_rejected(cfg_dir):
    p = _write(cfg_dir, "c9.yaml", "condition: C2\nreranker: on\n")
    with pytest.raises(ConfigError, match="unknown key 'reranker'"):
        load_config(p)


@pytest.mark.parametrize(
    "text, fragment",
    [
        ("retrieval:\n  mode: sparse\n", "'retrieval.mode'"),
        ("condition: C9\n", "'condition'"),
        ("r3:\n  max_subqueries: 4\n", "'r3.max_subqueries'"),
        ("router:\n  type: fixed\n", "needs router.fixed_route"),
        ("router:\n  fixed_route: R1\n", "only allowed when router.type is 'fixed'"),
    ],
)
def test_bad_values_rejected(cfg_dir, text, fragment):
    with pytest.raises(ConfigError, match=fragment):
        load_config(_write(cfg_dir, "bad.yaml", text))


def test_missing_key_in_base_reported(tmp_path):
    _write(tmp_path, "base.yaml", "seed: 1\n")
    with pytest.raises(ConfigError, match="missing key 'corpus_version'"):
        load_config(tmp_path / "base.yaml")


def test_file_errors(tmp_path):
    with pytest.raises(ConfigError, match="not found"):
        read_yaml(tmp_path / "nope.yaml")
    with pytest.raises(ConfigError, match="invalid YAML"):
        read_yaml(_write(tmp_path, "a.yaml", "a: [1\n"))
    with pytest.raises(ConfigError, match="must be a mapping"):
        read_yaml(_write(tmp_path, "b.yaml", "- 1\n"))
    assert read_yaml(_write(tmp_path, "c.yaml", "")) == {}


def test_explicit_base_path(cfg_dir, tmp_path_factory):
    other = tmp_path_factory.mktemp("elsewhere")
    p = _write(other, "c2.yaml", "condition: C2\nrouter:\n  type: fixed\n  fixed_route: R1\n")
    assert load_config(p, base_path=cfg_dir / "base.yaml").config.condition == "C2"


def test_require_runnable():
    assert require_runnable(load_config(CONFIGS / "c2.yaml").config) == "C2"
    with pytest.raises(ConfigError, match="no condition"):
        require_runnable(load_config(CONFIGS / "base.yaml").config)
    with pytest.raises(ConfigError, match="oracle"):
        require_runnable(load_config(CONFIGS / "c8.yaml").config)
    with pytest.raises(ConfigError, match="model_path"):
        require_runnable(load_config(CONFIGS / "c7.yaml").config)


def test_an_abstention_threshold_is_refused_until_p4_5(tmp_path):
    """The evidence score's ceiling depends on the route (1.00 R1, 0.67 R2, 0.29 R3 with
    three sub-queries), so no threshold is accepted until P4.5 fixes the score."""
    from lexroute.config import check_abstain, load_config, require_runnable

    cfg = load_config(CONFIGS / "c2.yaml").config
    assert require_runnable(cfg) == "C2"  # threshold null: runs
    cfg = cfg.model_copy(update={"abstain": cfg.abstain.model_copy(update={"threshold": 0.5})})
    with pytest.raises(ConfigError, match="only null .* until P4.5"):
        check_abstain(cfg.abstain)
    with pytest.raises(ConfigError, match="abstain.threshold is 0.5"):
        require_runnable(cfg)
