# RS-17: The judge on a cloud GPU: time it, then grade every M0 answer (M0.2, AWS)

| | |
| --- | --- |
| **Step** | M0.2 steps 2–3 (the judge's half of the dry run, and grades for every M0 answer) |
| **Produces** | `scores/judge_calls_m0-timing.jsonl` and `scores/answers_m0-timing.csv` (the timing sample); then `scores/judge_calls_m0.jsonl` and `scores/answers_m0.csv` (every M0 answer). Copied back to the laptop and Drive; never in git |
| **Who** | The pipeline lead, with the AWS account |
| **Time** | About 30 minutes to set up and time; then, if the stop rule says go, the full run (the timing sample tells you how long: at most 4 hours by the rule); 15 minutes to copy back and shut down |
| **Cost** | GPU rent only, paid by the AWS credit. `g7e.4xlarge` (1× RTX PRO 6000 96 GB) in `us-east-1`: US$4.00/h on demand; spot US$1.57–1.66/h the day it was surveyed (2026-11-30; it moves). The stop rule keeps the full run at or under 4 GPU hours: about US$7–16 on spot, about US$16 on demand. The account has no spend limit since 2026-11-30: the budget alert is the only guard |
| **Written for** | Tag `m0-m0.2b` (2026-12-02: `m0-m0.2a` read the wrong JSON in Muse's replies; see *If something doesn't match*). Its timing sample is `m0-timing2` |
| **You need** | RS-18 done (the AWS account set up): the AWS GPU quota approved in `us-east-1` or `us-east-2` (16 vCPUs, G and VT instances); a budget alert on the account; the AWS terms checked in ETHICS.md (*Cloud GPU providers*); the key pair `lexroute-judge.pem` on the laptop and the security group `lexroute-ssh`; RS-15 done on the laptop (the M0.1 logs in `runs\`) |

## What this run does

Muse Glimmer 30B, the judge, reads every answer of the M0 run with its seed's key points and
says, for each point, covered, partial or missing, and whether anything is legally wrong. It runs
on one rented GPU (an RTX PRO 6000, 96 GB) on AWS in `us-east-1`, the study's card on AWS, Google
Cloud and Colab (Evidence, *GPU provider for full scale*). You first grade **64 answers** to measure the speed, check the replies by eye, and apply a
stop rule written here in advance. Only if the rule says go do you grade all **2,436**. The call
log saves every prompt and reply after each batch of 64, so a dropped session resumes where it
stopped.

Only what the judge needs goes onto the machine: the run logs, the two question files and
`configs/models.yaml`. **No grading file goes onto it** (ETHICS.md: no reviewer's data on a
rented machine); the judge-against-people comparison is made on the laptop afterwards.

**Not tested from here:** the AWS console steps (1, 2, 9) and anything that needs the GPU. Every
`lexroute` command and script below was run on fake data with `--backend stub`. If the console
looks different from this sheet, follow the console and say where in your report.

## Before you start

### On the laptop: the tag and a rehearsal

After the M0.2 PRs are merged, check what the tag will hold (CLAUDE.md, *Tags*):

```powershell
git fetch origin
```

```powershell
git log --oneline -3 origin/main
```

```powershell
git tag m0-m0.2a origin/main
```

```powershell
git push origin m0-m0.2a
```

Then rehearse the judge with the stub on your laptop, in the repository on `main`:

```powershell
uv run lexroute score answers --version m0-rehearsal --backend stub --limit 64
```

**Expect** (your counts; the stub's tokens are words):

```
[64/64] judged; 0 left out
wrote scores/answers_m0-rehearsal.csv: 64 answers graded, 0 left out; sha256 …
64 judge calls; per call: tokens in …, out 15, thinking 0
this session: 64 answers in 0 s, 0.00 s per answer
```

The stub marks every point covered when an answer cites a source, so this proves the command
reads your real logs and seeds. Its files stay on the laptop; don't copy them to Drive.

### The stop rule (decided before any data, user, 2026-11-23)

The timing sample prints `… s per answer`. The full run is 2,436 answers, so:

- **At or under 5.9 s per answer** (2,436 × 5.9 s ≈ 4.0 hours): go on to step 7.
- **Over 5.9 s per answer, at reasoning strength high:** switch to **medium** once (step 6b) and
  time again. If medium is at or under 5.9 s, go on; if not, stop (step 8, 9) and report.
- **More than 3 of the 64 left out, or the replies in step 5 aren't what they should be:** stop
  (step 8, 9) and report. Don't change anything else on the machine.

## Steps

### 1. Launch the machine (AWS console)

1. Inside the AWS project **`lexroute-ph`** (RS-18 step 0; check the account name at the top right), in the region where the quota was approved (RS-18 step 3): **EC2 → Launch instance**.
2. Name `lexroute-judge`. Image: the **AWS Deep Learning Base AMI** RS-18 step 8 noted
   (*Deep Learning Base OSS Nvidia Driver GPU AMI (Ubuntu 24.04)*, e.g. `ami-0ba1ac2e319bff082`;
   if a newer one is listed now, take the newest). Search the AMI ID under **Browse more AMIs**.
3. Instance type **`g7e.4xlarge`** (not `g7e.2xlarge`: its 64 GiB RAM is too little beside the model). Key pair **`lexroute-judge`**. Network settings: **Select
   existing security group** → **`lexroute-ssh`** (RS-18 step 7; if your address changed, set
   its source to *My IP* again first).
4. Storage: the root volume at **200 GB** gp3 (the model is about 60 GB, plus vLLM's caches).
5. **Spot (decided: spot if the quota covers it):** Advanced details → Purchasing option → Spot
   instances; request type **persistent**, interruption behaviour **stop**; if the launch page lets you
   pick a subnet, take the zone with the lowest spot price in **EC2 → Spot Requests → Pricing history** for `g7e.4xlarge` (so an interruption
   keeps the disk and the call log; then you start the machine again and resume). If spot isn't
   offered or won't start, use on-demand.
6. Launch. Note its public address.

### 2. Log in and check the GPU

From the laptop (PowerShell has `ssh` built in):

```powershell
ssh -i "$HOME\.ssh\lexroute-judge.pem" ubuntu@<public address>
```

On the machine:

```bash
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
```

**Expect** one line with **RTX PRO 6000** in the name and about 96 GB of memory (e.g. `NVIDIA RTX PRO 6000 Blackwell Server Edition, 97887 MiB`). Anything else:
stop (step 9) and report the line.

```bash
df -h / | tail -1
```

**Expect** about 190 GB free or more.

### 3. Install the code at the tag

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

```bash
source "$HOME/.local/bin/env"
```

```bash
uv venv --python 3.11 "$HOME/judge-env" && source "$HOME/judge-env/bin/activate"
```

The repository is public (since 2026-12-02), so the install needs no GitHub token:

```bash
uv pip install --reinstall-package lexroute "lexroute[gpu] @ git+https://github.com/ac-navalta/lexroute-ph@m0-m0.2b"
```

```bash
python -c "import importlib.metadata as m, json; v = json.loads(m.distribution('lexroute').read_text('direct_url.json'))['vcs_info']; print('lexroute', m.version('lexroute'), 'at', v.get('requested_revision'), v['commit_id'])"
```

**Expect** `lexroute 0.1.0 at m0-m0.2b <commit>`, the commit `git log` showed for the tag.

```bash
mkdir -p "$HOME/work/data" "$HOME/work/runs" "$HOME/work/configs" "$HOME/work/scores"
```

### 4. Copy in what the judge reads (from the laptop)

In a second PowerShell window, in the repository on the laptop:

```powershell
scp -i "$HOME\.ssh\lexroute-judge.pem" configs\models.yaml ubuntu@<public address>:~/work/configs/
```

```powershell
scp -i "$HOME\.ssh\lexroute-judge.pem" data\questions_v0b.jsonl data\questions_v0d.jsonl ubuntu@<public address>:~/work/data/
```

```powershell
scp -i "$HOME\.ssh\lexroute-judge.pem" runs\registry.csv (Get-ChildItem runs\*_m0_20261122_eea62b5*.jsonl).FullName ubuntu@<public address>:~/work/runs/
```

(PowerShell doesn't expand `*` for `scp`; `Get-ChildItem` lists the files for it.)

Back on the machine:

```bash
cd "$HOME/work" && ls runs/*.jsonl | wc -l && grep -c "Reasoning strength: high" configs/models.yaml
```

**Expect** `43` (the 42 M0 runs and the load check, which `--step M0.1` leaves out) and `1`.

### 5. The timing sample (64 answers)

Start a session that survives a dropped connection:

```bash
tmux new -s judge
```

(Inside tmux: `cd "$HOME/work" && source "$HOME/judge-env/bin/activate"` first. If the
connection drops, log in again and type `tmux attach -t judge`.)

> **Predict first (Q1):** the model downloads once (about 60 GB) and loads. How many seconds per
> answer would let all 2,436 answers fit in 4 hours?

```bash
lexroute score answers --version m0-timing2 --limit 64
```

**Expect** vLLM's load lines (the first time, a download of about 60 GB, 5–15 minutes), then:

```
[64/64] judged; … left out
wrote scores/answers_m0-timing2.csv: … answers graded, … left out; sha256 …
64 judge calls; per call: tokens in …, out …, thinking …
this session: 64 answers in … s, … s per answer
```

If vLLM stops at load (for example, it doesn't know Muse Glimmer's architecture: we pin vLLM
0.32.0 and the card names no minimum version), stop: copy the last 30 lines, go to step 9 and
report. Don't change the vLLM version on the machine.

Now read the replies:

```bash
python - scores/judge_calls_m0-timing2.jsonl 5 <<'EOF'
import json, sys

calls = [json.loads(x) for x in open(sys.argv[1], encoding="utf-8") if x.strip()]
final = [x for x in calls if x["final"]]
left = [x for x in final if x["verdict"] is None]
cut = sum(x["finish_reason"] == "length" for x in calls)
print(f"{len(final)} answers, {len(calls)} calls, {len(left)} left out, {cut} cut at the cap")
for x in final[: int(sys.argv[2]) if len(sys.argv) > 2 else 5]:
    print(f"-- {x['run_id']}:{x['question_id']} try {x['try']}, out {x['tokens_out']}, "
          f"thinking {x['tokens_thinking']}, {x['finish_reason']}: verdict {x['verdict']}")
    print("   " + x["reply"].replace("\n", " ")[:400])
EOF
```

**Expect** a first line `64 answers, … calls, … left out, … cut at the cap`, then five answers,
each with its verdict and the start of the reply. **What should be true:**

- each reply is (or ends with) the JSON the prompt asks for, with one verdict per point;
- if the reasoning shows up in the reply as text, the verdict printed beside it still matches
  the JSON at its end (the reader takes the first complete JSON object: if the reasoning holds
  one, the verdict could be read from the wrong place; say so in the report);
- `thinking` above 0 means the reasoning came in `<think>` tags and was counted apart;
- the C0 answers (which cite nothing) are mostly `missing`.

### 6. Apply the stop rule

Read `… s per answer` from step 5 and apply *The stop rule* above. Write down the number.

**6b. Only if the rule says switch to medium:**

```bash
sed -i 's/Reasoning strength: high/Reasoning strength: medium/' configs/models.yaml && grep -c "Reasoning strength: medium" configs/models.yaml
```

**Expect** `1`. Then time again under a new version (the old log can't be resumed at another
level, by design):

```bash
lexroute score answers --version m0-timing-medium --limit 64
```

Read the replies again with the script in step 5 (on `scores/judge_calls_m0-timing-medium.jsonl`)
and apply the rule. Say in the report that medium was used.

### 7. The full run (only if the rule says go)

```bash
lexroute score answers --version m0
```

**Expect** one line per batch, `[64/2436] judged; 0 left out` … `[2436/2436] judged; …`, then the
same three closing lines as step 5 with `2436` in them (graded plus left out = 2,436).

If the connection drops, `tmux attach -t judge`. If the machine itself stopped (a spot
interruption), start it again in the console, log in, `tmux new -s judge`, activate the
environment, `cd "$HOME/work"`, and run the same command: it prints
`resuming scores/judge_calls_m0.jsonl: N answers already judged, … to go`.

### 8. Copy the results back (from the laptop)

```powershell
scp -i "$HOME\.ssh\lexroute-judge.pem" "ubuntu@<public address>:~/work/scores/*" scores\
```

Check on the laptop that `scores\answers_m0.csv` and `scores\judge_calls_m0.jsonl` (and the timing
files) are there, then copy them to Drive's `lexroute-ph/scores/`.

### 9. Shut everything down (the same day, always)

1. **If you used spot: EC2 → Spot Requests → select the request → Cancel request** (a persistent
   request otherwise starts a new machine).
2. **EC2 → Instances → `lexroute-judge` → Instance state → Terminate.**
3. **EC2 → Volumes:** no volume left from this machine (delete any that is).
4. The next day, **Billing → Bills** (or Cost Explorer): the charge for the hours used, and
   nothing still running.

## Checks

1. The GPU line names an RTX PRO 6000 with about 96 GB (step 2), and the install line names `m0-m0.2b` (step 3).
2. The timing sample: the five replies are the JSON the prompt asks for, and the verdicts match
   them; few left out (3 of 64 or fewer).
3. The stop rule was applied as written, and the number it read is in the report.
4. The full run: graded + left out = 2,436; `left out` small. Any answer left out is listed by ID.
5. Everything is shut down: no instance, no volume, no spot request.

## If something doesn't match

**Seen on 2026-12-02 (first try, tag `m0-m0.2a`, `m0-timing`):** 33 of 64 left out and 6.80 s
per answer. Every reply had finished normally; Muse writes its reasoning as plain text, with a
JSON template in it, then `assistant to=user` and its verdict, and the reader took the template.
Fixed in `m0-m0.2b` (Build specs, *Judge scoring at M0*, item 3). On a machine that already has
`m0-m0.2a`, step 3's install command replaces it; then run the timing sample as `m0-timing2`
(a new name, so the old call log isn't resumed). Keep the old `m0-timing` files: they are the
evidence for the fix.

Stop and report it, pasting what the screen showed:

- the GPU line names another card;
- vLLM stops at load, or the timing sample leaves more than 3 of 64 out;
- the replies hold reasoning text whose JSON doesn't match the printed verdict;
- the full run's counts don't add up to 2,436;
- the bill shows a machine or volume still running.

## Report

Open a *Run report* with: the tag and commit (step 3); the GPU line (step 2); the timing sample's
four lines and the script's output (step 5); the stop rule's number and decision (and step 6b's if
it ran); the full run's closing lines (step 7); the times: download and load, timing sample, full
run; the hours and dollars billed; and the five checks.

## Answers

<details>
<summary>Q1</summary>

- **Q1: 5.9 seconds per answer.** 4 hours is 14,400 seconds; 14,400 ÷ 2,436 ≈ 5.9. That is the
  stop rule's line. The timing sample includes vLLM's warm-up on its first batch, so the full run
  is usually a little faster per answer than the sample says.

</details>
