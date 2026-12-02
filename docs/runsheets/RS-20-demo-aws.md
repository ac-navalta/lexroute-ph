# RS-20: The live demo on the AWS GPU machine (rehearse today, show tomorrow)

| | |
| --- | --- |
| **Step** | Demo (no runbook step): the proof-of-concept demo of 2026-12-03, 1:00 pm, for 1–2 hours |
| **Produces** | Nothing kept: the demo writes no run log, no registry row and no data file (Build specs: demo). A rehearsal report |
| **Who** | The pipeline lead, at the laptop |
| **Time** | Today, after RS-17: about 45 minutes (copying, Gemma's download, a rehearsal). Tomorrow: start at 12:00, the page ready by about 12:20, the demo at 1:00 |
| **Cost** | From the AWS credit. The machine runs at about US$2.25/h on spot: today about 1 hour, tomorrow about 3 hours. Stopped overnight, only its 200 GiB disk is billed, about US$0.55 a day |
| **Written for** | The machine RS-17 launched (`lexroute-judge`, `g7e.4xlarge` spot, `us-east-2`), with `lexroute` installed at `m0-m0.2b` in `~/judge-env` (RS-17 step 3). Its demo page is RS-14's, plus the built-in samples of RS-19 (not used here). The disk was grown to 300 GiB (2026-12-02), so Muse and Gemma both fit |
| **You need** | RS-17 finished up to step 8 (results copied back), **but not step 9**: don't cancel the spot request or terminate. A Hugging Face read token with access to `google/gemma-4-31B-it` (the one from RS-11). On the laptop: Drive for desktop with `lexroute-ph` (`data/`, `index/`), and the repository on `main` |

## What this run does

The demo page (RS-14) normally runs on Colab. This sheet runs the same command, `lexroute demo
--web`, on the AWS machine RS-17 already set up, with **C1 and C5 side by side and Gemma 4 31B**
(user, 2026-12-02). The page listens only on the machine itself; your laptop reaches it through
an SSH tunnel, so there is no public address and only you can open it.

Today you copy the corpus, both indexes and the configs onto the machine, download Gemma once,
rehearse, and then **stop** the machine instead of terminating it: its disk keeps the code, the
data and both models overnight. Tomorrow you start it, start the page, and open it on the laptop.

**The two risks of spot, and the backups:**

- **AWS may not have capacity to start the machine tomorrow** (*InsufficientInstanceCapacity*).
  Backup: buy Colab pay-as-you-go units and run RS-14 (`colab_demo`, `CONDITIONS = ["c1", "c5"]`).
  That's why the start is at 12:00, an hour early.
- **AWS may reclaim it during the demo** (unlikely in an hour or two, not impossible). The page
  stops answering. Have the screenshots from today's rehearsal ready (step 6).

## Today: steps (after RS-17 step 8)

### 1. Copy in what the demo reads (from the laptop)

On the machine (logged in as in RS-17 step 2):

```bash
mkdir -p "$HOME/work/data" "$HOME/work/index" "$HOME/work/configs"
```

On the laptop, in PowerShell, in the repository folder. Set your Drive folder once (use your
own Drive letter if it isn't `G:`):

```powershell
$D = "G:\My Drive\lexroute-ph"
```

```powershell
scp -i "$HOME\.ssh\lexroute-judge.pem" (Get-ChildItem configs\*.yaml).FullName ubuntu@<public address>:~/work/configs/
```

```powershell
scp -i "$HOME\.ssh\lexroute-judge.pem" "$D\data\statutes_v0c.jsonl" "$D\data\decisions_v0c.jsonl" "$D\data\graph_v0c.json" ubuntu@<public address>:~/work/data/
```

```powershell
scp -r -i "$HOME\.ssh\lexroute-judge.pem" "$D\index\bm25_v0c" "$D\index\dense_v0c" ubuntu@<public address>:~/work/index/
```

(`Get-ChildItem` lists the files for `scp`, which doesn't expand `*` itself; as in RS-17 step 4.)

Back on the machine:

```bash
cd "$HOME/work" && ls configs/c1.yaml configs/c5.yaml configs/m0.yaml configs/models.yaml data/*_v0c.* index/bm25_v0c/meta.json index/dense_v0c/meta.json
```

**Expect** every path printed back, with no *No such file*.

### 2. The page with the stub (no model, 2 minutes)

```bash
tmux new -s demo
```

Inside tmux:

```bash
cd "$HOME/work" && source "$HOME/judge-env/bin/activate"
```

```bash
lexroute demo --config configs/c1.yaml --config configs/c5.yaml --overlay configs/m0.yaml --model gemma-4-31b --backend stub --web --port 8000
```

**Expect** after a minute (it loads the corpus, both indexes and the bge-m3 encoder):

```
Ready: C1, C5 with gemma-4-31b on corpus v0c. The page is at http://127.0.0.1:8000/
```

Leave it running. On the laptop, in a **new** PowerShell window, open the tunnel (it prints
nothing and keeps running; leave the window open):

```powershell
ssh -i "$HOME\.ssh\lexroute-judge.pem" -N -L 8000:127.0.0.1:8000 ubuntu@<public address>
```

Open **http://127.0.0.1:8000** in the laptop's browser. **Expect** the empty page with the three
routes and the six example questions, and the top bar reading *Running C1 and C5 with
gemma-4-31b on corpus v0c*. Click one example: two columns (C1, C5), each with placeholder
answers (the stub).

Stop the page: back in tmux, **Ctrl+C**.

### 3. The page with Gemma (the real rehearsal)

Still in tmux, give the machine your Hugging Face token (typed, not shown or saved):

```bash
read -rs HF_TOKEN && export HF_TOKEN
```

```bash
lexroute demo --config configs/c1.yaml --config configs/c5.yaml --overlay configs/m0.yaml --model gemma-4-31b --backend vllm --web --port 8000
```

The first time, Gemma downloads (about 60 GB, 5–15 minutes) and loads. **Expect** vLLM's load
lines, then the same `Ready: C1, C5 with gemma-4-31b …` line. If the tunnel window closed, open
it again (step 2), then reload the page.

Ask the six example questions. Each should answer in C1 and C5 within about a minute, with
real text, citations marked *given to the model*, and the sources beside it.

If vLLM stops at load, copy the last 30 lines and stop here (step 5, then report).

### 4. Check the disk

In a second shell on the machine (or after **Ctrl+C**):

```bash
df -h / | tail -1
```

**Expect** at least 40 GB free (Muse and Gemma are both cached, about 120 GB).

### 5. Stop the machine for the night (not terminate)

1. In tmux, **Ctrl+C** the page; type `exit`. Close the tunnel window.
2. **EC2 → Instances → `lexroute-judge` → Instance state → Stop instance.** Wait for *Stopped*.
3. **EC2 → Spot Requests:** the request reads *disabled* (it is waiting for you). **Don't cancel
   it:** a stopped spot machine can only be started again while its request exists.

**Expect** in CloudShell (Ohio), `stopped` and `disabled`:

```bash
aws ec2 describe-instances --region us-east-2 --filters Name=tag:Name,Values=lexroute-judge --query "Reservations[].Instances[].[InstanceId,State.Name,SpotInstanceRequestId]" --output text
```

```bash
aws ec2 describe-spot-instance-requests --region us-east-2 --query "SpotInstanceRequests[].[SpotInstanceRequestId,State,Status.Code]" --output text
```

### 6. Screenshots (the backup)

From today's rehearsal, save screenshots of two or three answered questions (one per route if
you can) and the empty page. If the machine can't start or is reclaimed tomorrow, these show
what the page does.

## Tomorrow (12:00)

1. **Start it:** **EC2 → Instances → `lexroute-judge` → Instance state → Start instance.** If AWS
   refuses (*insufficient capacity*), try again once after 5 minutes; if it refuses again, go to
   the Colab backup now (buy units, RS-14 with `CONDITIONS = ["c1", "c5"]`).
2. **Its address has changed** (a stopped machine gets a new public address): copy the new
   **Public IPv4 address**. If you're on another network than today, set `lexroute-ssh` to
   **My IP** again (Ohio).
3. Log in, `tmux new -s demo`, then:

```bash
cd "$HOME/work" && source "$HOME/judge-env/bin/activate" && read -rs HF_TOKEN && export HF_TOKEN
```

```bash
lexroute demo --config configs/c1.yaml --config configs/c5.yaml --overlay configs/m0.yaml --model gemma-4-31b --backend vllm --web --port 8000
```

   Gemma loads from the disk (no download): about 10 minutes. Wait for `Ready: …`.

4. Open the tunnel on the laptop (step 2's command, **with the new address**) and the page at
   http://127.0.0.1:8000. Ask one example question as a warm-up.
5. **After the demo, shut everything down the same day:**
   1. **EC2 → Spot Requests → select the request → Cancel request.**
   2. **EC2 → Instances → `lexroute-judge` → Terminate.**
   3. **EC2 → Volumes:** nothing left from it.
   4. In CloudShell (Ohio), both commands of step 5 print nothing (or `terminated`).

## Checks

1. Step 1: every file and folder listed.
2. Step 2: the stub page opened through the tunnel, with C1 and C5 columns.
3. Step 3: Gemma answered the six examples in both columns.
4. Step 5: the machine `stopped`, the spot request `disabled`, not cancelled.
5. Tomorrow: the page answered during the demo, and afterwards no instance, volume or spot
   request is left.

## If something doesn't match

Stop and report it, pasting what the screen showed:

- a file is missing in step 1, or the page doesn't start with the stub (step 2);
- vLLM stops at load (step 3), or an answer takes much longer than a minute;
- the machine won't stop, or the spot request shows *cancelled* after step 5.

## Report

Open a *Run report* after the demo with: the rehearsal's `Ready` line; how long Gemma took to
load (today and tomorrow); whether the start tomorrow needed a retry or the Colab backup; any
error on the page; and the shutdown checks.
