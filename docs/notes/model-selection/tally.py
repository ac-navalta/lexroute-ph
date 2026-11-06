import collections
import json
import re

d = json.load(open("seahelm_tl_24views.json"))


def num(s):
    m = re.match(r"([\d.]+)\s*\[-([\d.]+), \+([\d.]+)\]", s)
    return float(m[1]), float(m[1]) - float(m[2]), float(m[1]) + float(m[3])


def label(r):
    b = " ".join(dict.fromkeys(r["badges"]))
    tag = "" if "Reasoning model" in r["flags"] else " [non-R]"
    cl = " (closed)" if "No open weights" in r["flags"] else ""
    return f"{r['name']} {b}".strip() + tag + cl


top1 = collections.Counter()
tied = collections.Counter()
top5 = collections.Counter()
print(f"{'view':38s} {'n':>3s}  leader (TL)  |  statistically tied with leader")
for v in d:
    rows = sorted(v["rows"], key=lambda r: -num(r["vals"][0])[0])
    L = rows[0]
    Ls, Llo, _ = num(L["vals"][0])
    tie = [r for r in rows[1:] if num(r["vals"][0])[2] >= Llo]
    yn = {True: "Y", False: "n"}
    name = (
        f"{v['size']:5s} closed={yn[v['closed']]} "
        f"nonR={yn[v['nonreasoning']]} quant={yn[v['quantized']]}"
    )
    top1[label(L)] += 1
    for r in tie:
        tied[label(r)] += 1
    for r in rows[:5]:
        top5[label(r)] += 1
    print(
        f"{name:38s} {len(rows):3d}  {label(L)} ({Ls})  |  "
        + "; ".join(f"{label(r)} {num(r['vals'][0])[0]}" for r in tie)
    )
print("\nTimes #1 across 24 views:", dict(top1))
print("Times statistically tied with #1:", dict(tied.most_common()))
print("Times in top 5:", dict(top5.most_common(15)))
