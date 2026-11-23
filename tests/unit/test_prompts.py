"""Each prompt file is its block in Build specs, word for word (Build specs: Prompt templates)."""

import re
from pathlib import Path

import pytest

from lexroute.questions import fill, load_prompt

REPO = Path(__file__).resolve().parents[2]
SPEC = (REPO / "docs" / "Build-specs.md").read_text(encoding="utf-8")
HEADS = {
    "qgen_a_v1": "### Stage A: `qgen_a_v1.txt`",
    "qgen_oos_v1": "For out-of-scope seeds, `qgen_oos_v1.txt`",
    "qgen_b_en_v1": "### Stage B, English: `qgen_b_en_v1.txt`",
    "qgen_b_fil_v1": "### Stage B, Filipino: `qgen_b_fil_v1.txt`",
    "qgen_a_v2": "**Stage A: `qgen_a_v2.txt`**",
    "qgen_oos_v2": "**Out of scope: `qgen_oos_v2.txt`**",
    "qgen_b_en_v2": "**Stage B, English: `qgen_b_en_v2.txt`**",
    "qgen_b_fil_v2": "**Stage B, Filipino: `qgen_b_fil_v2.txt`**",
    "check_v1": "### Necessity and answerability check: `check_v1.txt`",
    "check_v2": "**From prompt set v3: `check_v2.txt`**",
    "rewrite_v1": "### R2 rewrite: `rewrite_v1.txt`",
    "hyde_v1": "### R2 HyDE: `hyde_v1.txt`",
    "decompose_v1": "### R3 decomposition: `decompose_v1.txt`",
    "answer_v1": "### Answer contract: `answer_v1.txt`",
    "answer_closed_v1": "**C0 uses `answer_closed_v1.txt`.**",
    "answer_v2": "### Answer contract v2: `answer_v2.txt`",
    "answer_closed_v2": "**C0 v2: `answer_closed_v2.txt`**",
    "judge_v1": "### Judge: `judge_v1.txt`",
}


def spec_block(head: str) -> str:
    i = SPEC.index(head)
    j = SPEC.index("```\n", i) + 4
    return SPEC[j : SPEC.index("\n```", j)] + "\n"


@pytest.mark.parametrize("name", sorted(HEADS))
def test_prompt_file_matches_the_spec(name):
    assert (REPO / "prompts" / f"{name}.txt").read_text(encoding="utf-8") == spec_block(HEADS[name])
    assert load_prompt(name) == spec_block(HEADS[name])


def test_fill_is_one_pass_and_strict():
    t = 'A {x} and {y}; JSON {"k": "v"}'
    assert fill(t, x="{y}", y="2") == 'A {y} and 2; JSON {"k": "v"}'
    with pytest.raises(KeyError, match="no {z}"):
        fill(t, z="1")
    with pytest.raises(FileNotFoundError):
        load_prompt("nothing_v9")


def test_the_package_ships_the_prompts():
    toml = (REPO / "pyproject.toml").read_text(encoding="utf-8")
    assert re.search(r'^"prompts" = "lexroute/prompts"$', toml, re.MULTILINE)


@pytest.mark.parametrize("name", ["answer_v2", "answer_closed_v2"])
def test_v2_disclaimers_are_the_agreed_lines(name):
    """Rule 6 of answer v2 gives both lines exactly as ETHICS.md has them (RS-11: SEA-LION and
    Qwen ended every Filipino answer with the English line under v1)."""
    ethics = (REPO / "ETHICS.md").read_text(encoding="utf-8")
    text = load_prompt(name)
    for lang in ("English", "Filipino"):
        line = re.search(rf'^- \*\*{lang}:\*\* "([^"]+)"', ethics, re.MULTILINE).group(1)
        assert f'   {lang}: "{line}"' in text
    assert "answer an English question in English" in text


@pytest.mark.parametrize("name", ["answer_v2", "answer_closed_v2"])
def test_v2_examples_are_not_ids_a_model_could_copy(name):
    """Rule 2's example is a form, not a real ID: the citation parser finds nothing in the
    prompt itself (RS-11: Qwen copied v1's [CC-1673] into two C0 answers)."""
    from lexroute.eval.citations import parse_citations

    assert parse_citations(load_prompt(name)) == []
    assert "[CC-<article number>]" in load_prompt(name)
    assert parse_citations(load_prompt(name.replace("v2", "v1"))) != []  # what v1 did
