import pytest

from lexroute import io
from lexroute.schemas import SourceRow

ABC_SHA256 = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_sha256_of_known_string(tmp_path):
    assert io.sha256_bytes(b"abc") == ABC_SHA256
    p = tmp_path / "abc.txt"
    p.write_bytes(b"abc")
    assert io.sha256_file(p) == ABC_SHA256


def test_jsonl_round_trip_keeps_unicode(tmp_path):
    rows = [{"a": 1, "t": "Pwede ba akong i-evict? ñ"}, {"a": 2, "t": None}]
    p = io.write_jsonl(tmp_path / "x_v0.jsonl", rows)
    assert "ñ" in p.read_text(encoding="utf-8")
    assert io.read_jsonl(p) == rows


def test_blank_lines_skipped_and_bad_json_reported(tmp_path):
    p = tmp_path / "x.jsonl"
    p.write_text('{"a": 1}\n\n{bad\n', encoding="utf-8")
    with pytest.raises(ValueError, match=r"x.jsonl:3: invalid JSON"):
        io.read_jsonl(p)


def test_writers_refuse_to_overwrite_a_version(tmp_path):
    p = io.write_jsonl(tmp_path / "statutes_v0.jsonl", [{"a": 1}])
    with pytest.raises(FileExistsError, match="never overwritten"):
        io.write_jsonl(p, [{"a": 2}])
    with pytest.raises(FileExistsError):
        io.write_json(p, {"a": 2})
    with pytest.raises(FileExistsError):
        io.write_csv(p, [], SourceRow)
    assert io.read_jsonl(p) == [{"a": 1}]


def test_append_adds_lines(tmp_path):
    p = tmp_path / "runs" / "r.jsonl"
    io.append_jsonl(p, {"q": 1})
    io.append_jsonl(p, {"q": 2})
    assert [r["q"] for r in io.read_jsonl(p)] == [1, 2]


@pytest.mark.parametrize("name", ["test_v1.jsonl", "test_v1.csv", "test_v1.json"])
def test_sealed_test_files_refused(tmp_path, name):
    p = tmp_path / name
    p.write_text("{}\n" if not name.endswith("csv") else "source_id\n", encoding="utf-8")
    reader = {"jsonl": io.read_jsonl, "json": io.read_json}.get(name.rsplit(".", 1)[1])
    with pytest.raises(io.SealedTestError, match="sealed test"):
        if reader:
            reader(p)
        else:
            io.read_csv(p, SourceRow)


def test_sealed_test_readable_only_with_explicit_flag(tmp_path):
    p = io.write_jsonl(tmp_path / "test_v1.jsonl", [{"a": 1}])
    assert io.read_jsonl(p, sealed_test_ok=True) == [{"a": 1}]
    # Names that merely contain "test" are not sealed.
    assert not io.is_sealed_test(tmp_path / "latest_v1.jsonl")
    assert not io.is_sealed_test(tmp_path / "dev_v1.jsonl")


def test_csv_header_mismatch_rejected(tmp_path):
    p = tmp_path / "sources.csv"
    p.write_text("source_id,law\nx,CC\n", encoding="utf-8")
    with pytest.raises(ValueError, match="do not match"):
        io.read_csv(p, SourceRow)


def test_json_round_trip(tmp_path):
    p = io.write_json(tmp_path / "g.json", {"k": ["v"]})
    assert io.read_json(p) == {"k": ["v"]}


def test_file_card(tmp_path):
    p = tmp_path / "abc.jsonl"
    p.write_bytes(b"abc\nabc\n")
    card = io.file_card(p)
    assert card["file"] == "abc.jsonl"
    assert card["lines"] == 2
    assert card["sha256"] == io.sha256_bytes(b"abc\nabc\n")


def test_read_unsealed_seeds_withholds_the_test_rows(tmp_path):
    """`questions_vN.jsonl` holds the test seeds too (the split is a field), so readers outside
    question generation get them only with the explicit flag (CLAUDE.md hard rule 4)."""
    from lexroute.schemas import Seed

    def seed(sid, split):
        return Seed.model_validate({
            "seed_id": sid, "split": split,
            "spec": {"writer": "glm-5.2", "level": "L1", "persona": "tenant",
                     "question_type": "definition", "fil_band_target": "mid"},
        })  # fmt: skip

    p = tmp_path / "questions_v9.jsonl"
    io.write_jsonl(p, [seed("S0001", "train"), seed("S0002", "test"), seed("S0003", "dev"),
                       seed("S0004", None)])  # fmt: skip
    assert [s.seed_id for s in io.read_unsealed_seeds(p)] == ["S0001", "S0003", "S0004"]
    every = io.read_unsealed_seeds(p, sealed_test_ok=True)
    assert [s.seed_id for s in every] == ["S0001", "S0002", "S0003", "S0004"]


def test_only_question_generation_reads_a_seed_file_directly():
    """A guard on the code itself: outside `questions/` and the question commands in `cli.py`,
    no module may load seeds with `read_jsonl(..., Seed)` or `load_seeds`; they must use
    `io.read_unsealed_seeds`, which withholds the test split."""
    import re
    from pathlib import Path

    src = Path(io.__file__).resolve().parent
    direct = re.compile(r"read_jsonl\([^)]*\bSeed\b|iter_jsonl\([^)]*\bSeed\b|\bload_seeds\(")
    offenders = []
    for path in sorted(src.rglob("*.py")):
        rel = path.relative_to(src).as_posix()
        if rel.startswith("questions/") or rel in ("cli.py", "io.py"):
            continue
        if direct.search(path.read_text(encoding="utf-8")):
            offenders.append(rel)
    assert offenders == []
