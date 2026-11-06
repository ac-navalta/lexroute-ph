"""The role-family rule stops a job before any call (Build specs: configs/models.yaml)."""

from pathlib import Path

import pytest

from lexroute.llm.families import FamilyError, check_job, family_clashes, load_models
from lexroute.llm.stub import StubBackend

REPO = Path(__file__).resolve().parents[2]
MODELS = REPO / "configs" / "models.yaml"


def test_the_committed_file_has_no_clash():
    models = load_models(MODELS)
    assert family_clashes(models) == []
    writers = check_job("writing", ["glm-5.2", "minimax-m3"], models)
    assert {m.family for m in writers.values()} == {"Z.ai", "MiniMax"}
    assert all(m.thinking and m.hosted and m.key_env for m in writers.values())


def test_roles_cover_the_design_table():
    models = load_models(MODELS)
    by_role = {
        r: {k for k, m in models.items() if r in m.roles}
        for r in ("answering", "writing", "judging")
    }
    assert by_role["answering"] == {"gemma-4-31b", "sea-lion-v4.5-27b", "qwen-3.6-27b"}
    assert by_role["writing"] == {"glm-5.2", "minimax-m3"}
    assert by_role["judging"] == {"muse-glimmer-30b", "gpt-oss-120b", "deepseek-v4-pro"}


def _with_extra(tmp_path, extra: str) -> Path:
    p = tmp_path / "models.yaml"
    p.write_text(MODELS.read_text(encoding="utf-8") + "\n" + extra, encoding="utf-8")
    return p


def test_a_clashing_family_stops_a_job_before_any_call(tmp_path):
    # A Google judge would share a family with the Gemma generator.
    gemini = "gemini-judge:\n  api: google\n  family: Google\n  roles: [judging]\n"
    p = _with_extra(tmp_path, gemini)
    stub = StubBackend(model="glm-5.2")

    def job():
        check_job("writing", ["glm-5.2"], load_models(p))
        stub.complete("qgen_a_v1", "FAKE")  # never reached

    with pytest.raises(FamilyError, match="family Google is used for more than one role"):
        job()
    assert stub.calls == []


def test_family_names_compare_without_case(tmp_path):
    p = _with_extra(tmp_path, "x:\n  hf_id: fake/x\n  family: z.AI\n  roles: [judging]\n")
    with pytest.raises(FamilyError, match="Z.ai|z.AI"):
        check_job("writing", ["glm-5.2"], load_models(p))


def test_model_used_outside_its_role_is_refused():
    with pytest.raises(FamilyError, match="may play writing, not judging"):
        check_job("judging", ["glm-5.2"], load_models(MODELS))
    with pytest.raises(FamilyError, match="not in configs/models.yaml"):
        check_job("writing", ["gpt-9"], load_models(MODELS))


@pytest.mark.parametrize(
    "body, msg",
    [
        ("y:\n  family: F\n  roles: [cooking]\n", "roles"),
        ("y:\n  family: F\n  roles: [writing]\n  colour: red\n", "colour"),
        ("y: 3\n", "expected a mapping"),
    ],
)
def test_bad_entries_are_rejected(tmp_path, body, msg):
    with pytest.raises(FamilyError, match=msg):
        load_models(_with_extra(tmp_path, body))


def test_missing_or_broken_file(tmp_path):
    with pytest.raises(FamilyError, match="not found"):
        load_models(tmp_path / "none.yaml")
    bad = tmp_path / "bad.yaml"
    bad.write_text("a: [", encoding="utf-8")
    with pytest.raises(FamilyError, match="invalid YAML"):
        load_models(bad)
    lst = tmp_path / "list.yaml"
    lst.write_text("- a\n", encoding="utf-8")
    with pytest.raises(FamilyError, match="mapping"):
        load_models(lst)


def test_thinking_reads_on_and_off(tmp_path):
    p = _with_extra(
        tmp_path, "z:\n  hf_id: fake/z\n  family: Zeta\n  roles: [judging]\n  thinking: 'off'\n"
    )
    assert load_models(p)["z"].thinking is False


def test_sharing_a_family_inside_one_role_is_allowed():
    models = load_models(MODELS)
    assert models["sea-lion-v4.5-27b"].family == models["qwen-3.6-27b"].family == "Alibaba"
    assert set(check_job("answering", ["sea-lion-v4.5-27b", "qwen-3.6-27b"], models)) == {
        "sea-lion-v4.5-27b",
        "qwen-3.6-27b",
    }
