"""The rule router (C5) at its edges, and the route each condition takes (Build specs: Rule
router; P3.8). Features are built by hand so each threshold is tested exactly."""

from pathlib import Path

import pytest

from lexroute.config import load_config
from lexroute.features import QueryFeatures
from lexroute.router import choose, rule_route

CONFIGS = Path(__file__).resolve().parents[2] / "configs"


def f(lang="en", cs=1.0, tokens=10, conn=0):
    return QueryFeatures(lang, cs, tokens, 1, conn, 0, False, "other")


@pytest.mark.parametrize(
    ("feats", "route"),
    [
        (f(conn=2), "R3"),  # two connectives: complex
        (f(conn=1), "R1"),
        (f(tokens=30), "R3"),  # 30 words: complex
        (f(tokens=29), "R1"),
        (f("fil", cs=0.30, conn=2), "R3"),  # complexity is checked first
        (f("fil", cs=0.30), "R2"),  # the mid band's top edge is still mostly Tagalog
        (f("fil", cs=0.0), "R2"),
        (f("fil", cs=0.3001), "R1"),  # heavy code-switching
        (f("en", cs=0.2), "R1"),  # an English question never takes the bridge
    ],
)
def test_rule_router_edges(feats, route):
    assert rule_route(feats).code == route


def test_rule_router_says_why():
    assert rule_route(f(conn=3, tokens=12)).rule == "complex: 3 connectives, 12 words"
    assert rule_route(f("fil", cs=0.17)).rule == "mostly Tagalog: ratio 0.17"
    assert rule_route(f("fil", cs=0.43)).rule == "heavy code-switching: ratio 0.43"
    assert rule_route(f()).rule == "English" and rule_route(f()).confidence is None


@pytest.mark.parametrize(
    ("cond", "code", "logged"),
    [("c0", "none", "none"), ("c1", "R1", "none"), ("c2", "R1", "R1"), ("c3", "R2", "R2"),
     ("c4", "R3", "R3")],
)  # fmt: skip
def test_each_condition_route(cond, code, logged):
    c = choose(load_config(CONFIGS / f"{cond}.yaml").config, None)
    assert (c.code, c.logged) == (code, logged)


def test_c5_needs_features_and_learned_routers_wait_for_p5():
    c5 = load_config(CONFIGS / "c5.yaml").config
    assert choose(c5, f("fil", cs=0.1)).code == "R2"
    with pytest.raises(ValueError, match="needs the query features"):
        choose(c5, None)
    c6 = load_config(CONFIGS / "c6.yaml").config
    with pytest.raises(ValueError, match="not built yet"):
        choose(c6, f())
