"""Survey every AWS Region for GPU machines that can hold one LexRoute-PH model on one GPU.

Read-only: it only describes and prices; it starts nothing and costs nothing.
Needs the AWS CLI signed in (profile lexroute-ph). From the repository folder:

    uv run python tools/gpu_survey.py --profile lexroute-ph

(Repo-tour, `tools/`; Evidence, *GPU provider for full scale*: its first run, 2026-11-30.)

Writes gpu_survey.csv beside where you run it, and prints the table sorted by on-demand price.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

MIN_GPU_MIB = 75_000  # a 60-62 GB model in BF16 plus room for its cache: 80 GB-class cards and up
COLUMNS = [
    "region",
    "instance_type",
    "gpus",
    "gpu",
    "gpu_mem_gib",
    "vcpus",
    "ram_gib",
    "zones",
    "on_demand_usd_h",
    "spot_min_usd_h",
    "spot_max_usd_h",
    "on_demand_per_gpu_usd_h",
]


def aws(*args: str, profile: str) -> object:
    exe = shutil.which("aws")
    if exe is None:
        sys.exit("The AWS CLI isn't on PATH: install it, or open a new PowerShell window.")
    cmd = [exe, *args, "--profile", profile, "--output", "json"]
    done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if done.returncode != 0:
        raise RuntimeError(done.stderr.strip() or f"aws exited {done.returncode}")
    return json.loads(done.stdout or "null")


def regions(profile: str) -> tuple[list[str], list[str]]:
    """(enabled Regions, Regions that exist but aren't enabled for this account)."""
    got = aws(
        "ec2",
        "describe-regions",
        "--all-regions",
        "--region",
        "us-east-1",
        "--query",
        "Regions[].[RegionName,OptInStatus]",
        profile=profile,
    )
    on = sorted(r for r, s in got if s in ("opt-in-not-required", "opted-in"))
    off = sorted(r for r, s in got if s == "not-opted-in")
    return on, off


def gpu_types(region: str, profile: str) -> list[dict]:
    got = (
        aws(
            "ec2",
            "describe-instance-types",
            "--region",
            region,
            "--query",
            "InstanceTypes[?GpuInfo].{t:InstanceType,g:GpuInfo,"
            "v:VCpuInfo.DefaultVCpus,m:MemoryInfo.SizeInMiB}",
            profile=profile,
        )
        or []
    )
    out = []
    for x in got:
        gpus = x["g"].get("Gpus") or []
        if not gpus:
            continue
        g = gpus[0]
        per = g.get("MemoryInfo", {}).get("SizeInMiB", 0)
        if per < MIN_GPU_MIB:
            continue
        out.append(
            {
                "region": region,
                "instance_type": x["t"],
                "gpus": sum(y.get("Count", 0) for y in gpus),
                "gpu": f"{g.get('Manufacturer', '')} {g.get('Name', '')}".strip(),
                "gpu_mem_gib": round(per / 1024),
                "vcpus": x["v"],
                "ram_gib": round(x["m"] / 1024),
            }
        )
    return out


def zones(region: str, types: list[str], profile: str) -> dict[str, list[str]]:
    got = (
        aws(
            "ec2",
            "describe-instance-type-offerings",
            "--region",
            region,
            "--location-type",
            "availability-zone",
            "--filters",
            f"Name=instance-type,Values={','.join(types)}",
            "--query",
            "InstanceTypeOfferings[].[InstanceType,Location]",
            profile=profile,
        )
        or []
    )
    out: dict[str, list[str]] = {t: [] for t in types}
    for t, z in got:
        out[t].append(z)
    return {t: sorted(z) for t, z in out.items()}


def spot(region: str, types: list[str], profile: str) -> dict[str, tuple[float, float]]:
    """(lowest, highest) of the latest price in each zone over the last day."""
    since = (dt.datetime.now(dt.UTC) - dt.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    got = (
        aws(
            "ec2",
            "describe-spot-price-history",
            "--region",
            region,
            "--instance-types",
            *types,
            "--product-descriptions",
            "Linux/UNIX",
            "--start-time",
            since,
            "--query",
            "SpotPriceHistory[].[InstanceType,AvailabilityZone,SpotPrice,Timestamp]",
            profile=profile,
        )
        or []
    )
    latest: dict[tuple[str, str], tuple[str, float]] = {}
    for t, z, p, ts in got:
        if (t, z) not in latest or ts > latest[(t, z)][0]:
            latest[(t, z)] = (ts, float(p))
    out: dict[str, list[float]] = {}
    for (t, _), (_, p) in latest.items():
        out.setdefault(t, []).append(p)
    return {t: (min(ps), max(ps)) for t, ps in out.items()}


def on_demand(region: str, itype: str, profile: str) -> float | None:
    filters = {
        "regionCode": region,
        "instanceType": itype,
        "operatingSystem": "Linux",
        "tenancy": "Shared",
        "preInstalledSw": "NA",
        "capacitystatus": "Used",
        "marketoption": "OnDemand",
    }
    args = [
        "pricing",
        "get-products",
        "--service-code",
        "AmazonEC2",
        "--region",
        "us-east-1",
        "--filters",
        *[f"Type=TERM_MATCH,Field={k},Value={v}" for k, v in filters.items()],
    ]
    got = aws(*args, profile=profile) or {}
    for raw in got.get("PriceList", []):
        item = json.loads(raw) if isinstance(raw, str) else raw
        for term in item.get("terms", {}).get("OnDemand", {}).values():
            for dim in term.get("priceDimensions", {}).values():
                usd = float(dim.get("pricePerUnit", {}).get("USD", 0) or 0)
                if usd > 0:
                    return usd
    return None


def survey_region(region: str, profile: str) -> tuple[list[dict], str | None]:
    try:
        rows = gpu_types(region, profile)
        if not rows:
            return [], None
        types = [r["instance_type"] for r in rows]
        where = zones(region, types, profile)
        sp = spot(region, types, profile)
        for r in rows:
            t = r["instance_type"]
            r["zones"] = " ".join(where.get(t, []))
            r["on_demand_usd_h"] = on_demand(region, t, profile)
            low, high = sp.get(t, (None, None))
            r["spot_min_usd_h"], r["spot_max_usd_h"] = low, high
            od = r["on_demand_usd_h"]
            r["on_demand_per_gpu_usd_h"] = round(od / r["gpus"], 3) if od and r["gpus"] else None
        return rows, None
    except RuntimeError as e:
        return [], f"{region}: {e.args[0].splitlines()[-1]}"


def money(x: float | None) -> str:
    return "-" if x is None else f"{x:,.2f}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--profile", default="lexroute-ph")
    ap.add_argument("--out", default="gpu_survey.csv")
    ns = ap.parse_args()
    on, off = regions(ns.profile)
    print(f"Checking {len(on)} enabled Regions (a few minutes)...", flush=True)
    rows: list[dict] = []
    problems: list[str] = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        for got, err in pool.map(lambda r: survey_region(r, ns.profile), on):
            rows += got
            if err:
                problems.append(err)
    rows.sort(
        key=lambda r: (
            r["on_demand_usd_h"] is None,
            r["on_demand_usd_h"] or 0,
            r["instance_type"],
            r["region"],
        )
    )
    with open(ns.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    head = (
        f"{'region':<16}{'machine':<16}{'GPUs':>5}  {'GPU':<34}{'GB':>5}{'on-demand':>11}"
        f"{'spot low':>10}{'spot high':>10}  zones"
    )
    print(head)
    print("-" * len(head))
    for r in rows:
        print(
            f"{r['region']:<16}{r['instance_type']:<16}{r['gpus']:>5}  {r['gpu'][:33]:<34}"
            f"{r['gpu_mem_gib']:>5}{money(r['on_demand_usd_h']):>11}"
            f"{money(r['spot_min_usd_h']):>10}{money(r['spot_max_usd_h']):>10}  "
            f"{r['zones'] or 'no zone offers it'}"
        )
    print(
        f"\n{len(rows)} machines in {len({r['region'] for r in rows})} Regions; written to {ns.out}"
    )
    print("Prices in US$ per hour for the whole machine; spot is the last day's, per zone.")
    if off:
        print(
            "Not enabled for this account (enabling is free, in Account settings): "
            + ", ".join(off)
        )
    if problems:
        print("Regions that refused a call (often the Region policy):")
        for p in problems:
            print(f"  {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
