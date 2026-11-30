"""tools/gpu_survey.py offline: the AWS CLI replaced by FAKE replies (no network, no account).
Hand-checked: which machines are kept, the latest spot price per zone, the on-demand price read
from the pricing reply, the sort, and the Regions that refused or aren't enabled."""

import csv
import importlib.util
import json
from pathlib import Path

import pytest

TOOL = Path(__file__).resolve().parents[2] / "tools" / "gpu_survey.py"


@pytest.fixture
def survey(monkeypatch):
    spec = importlib.util.spec_from_file_location("gpu_survey", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    def gpu(name, mib, count=1):
        return {"Gpus": [{"Name": name, "Manufacturer": "NVIDIA", "Count": count,
                          "MemoryInfo": {"SizeInMiB": mib}}]}  # fmt: skip

    def fake(*args, profile):
        assert profile == "p"
        a = list(args)
        region = a[a.index("--region") + 1]
        if a[:2] == ["ec2", "describe-regions"]:
            on = "opt-in-not-required"
            return [["us-east-1", on], ["eu-west-1", on], ["ap-southeast-2", on],
                    ["ap-east-1", "not-opted-in"]]  # fmt: skip
        if a[:2] == ["ec2", "describe-instance-types"]:
            if region == "eu-west-1":
                raise RuntimeError("An error occurred\nexplicit deny in a service control policy")
            types = [
                {"t": "g6e.xlarge", "g": gpu("L40S", 46068), "v": 4, "m": 32768},
                {"t": "p5.4xlarge", "g": gpu("H100", 81920), "v": 16, "m": 262144},
            ]
            if region == "us-east-1":
                types += [{"t": "g7e.4xlarge", "g": gpu("RTX PRO 6000", 97887), "v": 16,
                           "m": 131072},
                          {"t": "p5.48xlarge", "g": gpu("H100", 81920, 8), "v": 192,
                           "m": 2097152}]  # fmt: skip
            return types
        if a[:2] == ["ec2", "describe-instance-type-offerings"]:
            vals = a[a.index("--filters") + 1].split("Values=")[1].split(",")
            extra = [["g7e.4xlarge", f"{region}c"]] if "g7e.4xlarge" in vals else []
            return [[v, f"{region}a"] for v in vals] + extra
        if a[:2] == ["ec2", "describe-spot-price-history"]:
            # The latest price in each zone counts, not an older higher one.
            return [["g7e.4xlarge", "us-east-1a", "1.60", "2026-11-30T01:00:00Z"],
                    ["g7e.4xlarge", "us-east-1a", "9.99", "2026-11-29T05:00:00Z"],
                    ["g7e.4xlarge", "us-east-1c", "1.70", "2026-11-30T02:00:00Z"]]  # fmt: skip
        if a[:2] == ["pricing", "get-products"]:
            f = dict(x.split(",", 2)[1:] for x in a if x.startswith("Type="))
            itype = f["Field=instanceType"].split("=", 1)[1]
            where = f["Field=regionCode"].split("=", 1)[1]
            usd = {("g7e.4xlarge", "us-east-1"): "3.9981600000",
                   ("p5.4xlarge", "us-east-1"): "6.8800000000",
                   ("p5.4xlarge", "ap-southeast-2"): "8.9440000000",
                   ("p5.48xlarge", "us-east-1"): "55.0400000000"}[(itype, where)]  # fmt: skip
            item = {"terms": {"OnDemand": {"X": {"priceDimensions": {"Y": {
                "pricePerUnit": {"USD": usd}}}}}}}  # fmt: skip
            return {"PriceList": [json.dumps(item)]}
        raise AssertionError(f"unexpected call {a}")

    monkeypatch.setattr(mod, "aws", fake)
    return mod


def test_the_survey_by_hand(survey, tmp_path, monkeypatch, capsys):
    out = tmp_path / "gpu_survey.csv"
    monkeypatch.setattr("sys.argv", ["gpu_survey.py", "--profile", "p", "--out", str(out)])
    assert survey.main() == 0
    rows = list(csv.DictReader(out.open(encoding="utf-8")))
    # The L40S (45 GiB) is left out; sorted by on-demand price.
    assert [(r["region"], r["instance_type"]) for r in rows] == [
        ("us-east-1", "g7e.4xlarge"), ("us-east-1", "p5.4xlarge"),
        ("ap-southeast-2", "p5.4xlarge"), ("us-east-1", "p5.48xlarge"),
    ]  # fmt: skip
    g7e = rows[0]
    assert (g7e["gpu"], g7e["gpu_mem_gib"], g7e["vcpus"], g7e["ram_gib"]) == (
        "NVIDIA RTX PRO 6000", "96", "16", "128",
    )  # fmt: skip
    assert g7e["zones"] == "us-east-1a us-east-1c"
    assert (g7e["on_demand_usd_h"], g7e["spot_min_usd_h"], g7e["spot_max_usd_h"]) == (
        "3.99816", "1.6", "1.7",
    )  # fmt: skip
    assert rows[3]["gpus"] == "8" and rows[3]["on_demand_per_gpu_usd_h"] == "6.88"
    assert rows[1]["spot_min_usd_h"] == ""  # no spot price in the reply: left blank
    screen = capsys.readouterr().out
    assert "4 machines in 2 Regions" in screen
    assert (
        "Not enabled for this account (enabling is free, in Account settings): ap-east-1" in screen
    )
    assert "  eu-west-1: explicit deny in a service control policy" in screen


def test_no_aws_cli(survey, monkeypatch):
    spec = importlib.util.spec_from_file_location("gpu_survey_bare", TOOL)
    bare = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bare)
    monkeypatch.setattr(bare.shutil, "which", lambda name: None)
    with pytest.raises(SystemExit, match="The AWS CLI isn't on PATH"):
        bare.aws("ec2", "describe-regions", profile="p")
