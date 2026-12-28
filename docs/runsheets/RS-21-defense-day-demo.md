# RS-21: The pre-defense demo: rehearse it, run it live, and switch to a backup in time

| | |
| --- | --- |
| **Step** | Demo (no runbook step): the live proof-of-concept demo at the pre-defense, 2027-01-04 |
| **Produces** | `data/demo_samples_m0.jsonl` (once, RS-19 step 1), a screen recording and screenshots. The demo itself writes nothing |
| **Who** | The pipeline lead runs AWS and the page. A second member keeps the backups open on another laptop |
| **Time** | Part 1: about 1.5 hours. Part 2, the day before: about 1.5 hours. The day itself: from 3 hours before you present |
| **Cost** | The AWS machine is about US$4.00/h on demand (`us-east-1`, surveyed 2026-11-30), from the credit. Left running from 4 pm the day before to noon: 20 hours, about US$80. Colab units for part 1 |
| **Written for** | Tag `m0-demo6` (RS-14, *Before you start*) |
| **You need** | RS-18 done (key `lexroute-judge.pem` on the laptop, security group `lexroute-ssh`); a Hugging Face read token with access to `google/gemma-4-31B-it`; Drive for desktop with `lexroute-ph`; Colab compute units; the repository on `main` |

## What this run does

On 2026-12-03 the demo used screenshots, because a **stopped spot machine** could not be started
again. This sheet removes that risk in two ways: the machine is **on demand**, and it is started
the day before and **left running**, so nothing has to start on the day. (An AWS capacity
reservation costs the same per hour as the running machine, so it adds nothing here.)

There are four levels. Use the first that works, and switch at the cut-off times below:

| Level | What the panel sees | Needs |
| --- | --- | --- |
| 1. AWS | The live page, C1 and C5 side by side; the panel can type questions | The machine and internet |
| 2. Colab | The same page | A free Colab GPU and internet |
| 3. Laptop | Stored real answers with every score. **Typed questions get a fake answer: don't take any** | Nothing: no GPU, no internet |
| 4. Recording | A video of the rehearsal, and screenshots | Nothing |

**Not tested from here:** the AWS commands (checked only against a stand-in for `aws`), anything
that needs a GPU, and level 3 on this laptop. That is what the rehearsals are for.

## Part 1: before January 3

### 1. Draw the stored samples (laptop)

Follow [RS-19](RS-19-demo-samples.md), steps 1 and 2. **Expect** `data/demo_samples_m0.jsonl`, up to
12 samples, copied to Drive.

### 2. Rehearse on Colab, and record it

Follow [RS-14](RS-14-live-demo-page.md), with this in cell 2:

```python
CONDITIONS = ["c1", "c5"]
SAMPLES = "data/demo_samples_m0.jsonl"
```

Record the screen while you ask the six example questions and open two samples. Save the
video and one screenshot per question on both laptops and a USB stick.

**Look closely at the two loan-interest cards; they are new and no model has answered them yet.**
The articles that answer them are:

- **CC-1956:** no interest is due unless it was expressly agreed in writing;
- **CC-1960:** interest paid without such an agreement falls under the rules on undue payment
  (*solutio indebiti*) or natural obligations.

*Right if* C5 finds CC-1956 and says that interest can't be charged. If it doesn't, write down what
it found and tell the team before the slides are final. It is a finding, so don't hide it, but you
may want to present another card first.

### 3. Set up level 3 on the laptop (about 3 GB to download, once)

Copy the meaning index from Drive (use your own Drive letter if it isn't `G:`):

```powershell
Copy-Item -Recurse "G:\My Drive\lexroute-ph\index\dense_v0c" index\
```

Start the page. The first time, it installs the search libraries and downloads the bge-m3 model:

```powershell
uv run --extra dense lexroute demo --config configs/c1.yaml --config configs/c5.yaml --overlay configs/m0.yaml --model gemma-4-31b --backend stub --web --port 8001 --samples data/demo_samples_m0.jsonl
```

**Expect**, after the download:

```
Ready: C1, C5 with gemma-4-31b on corpus v0c. The page is at http://127.0.0.1:8001/
```

Open http://127.0.0.1:8001 and open a sample: a stored answer with its **Scores** box, at once.
Press **Ctrl+C** to stop it. Then **turn the Wi-Fi off** and start it again, this time with:

```powershell
$env:HF_HUB_OFFLINE = "1"
```

and the same `uv run` command. *Right if* it opens with no internet. If it doesn't, level 3 is out:
go from level 2 straight to the recording.

The top bar names Gemma, but `--backend stub` loads no model. Any typed question, and *Run again
live*, gives an answer starting `FAKE STUB answer`. Never show those as real.

## Part 2: the day before (January 3, about 4 pm)

### 4. Let your laptop in

On the laptop, find your address:

```powershell
curl.exe -s https://checkip.amazonaws.com
```

In the AWS console, project `lexroute-ph`, open **CloudShell**. Put your address in place of
`<my address>` and keep the `/32`:

```bash
for R in us-east-1 us-east-2; do aws ec2 authorize-security-group-ingress --region $R --group-name lexroute-ssh --protocol tcp --port 22 --cidr <my address>/32; done
```

**Expect** `"Return": true` for each, or `InvalidPermission.Duplicate` if it was already there.

### 5. Launch the machine (CloudShell)

First check that nothing is running already (**expect** nothing printed):

```bash
for R in us-east-1 us-east-2; do aws ec2 describe-instances --region $R --filters Name=instance-state-name,Values=pending,running,stopping,stopped --query "Reservations[].Instances[].[InstanceId,State.Name]" --output text; done
```

Then paste this whole block. It tries each zone in Ohio and stops at the first that has a machine:

```bash
R=us-east-2
AMI=$(aws ssm get-parameter --region $R --name /aws/service/deeplearning/ami/x86_64/base-oss-nvidia-driver-gpu-ubuntu-24.04/latest/ami-id --query Parameter.Value --output text)
ROOT=$(aws ec2 describe-images --region $R --image-ids $AMI --query 'Images[0].RootDeviceName' --output text)
SG=$(aws ec2 describe-security-groups --region $R --filters Name=group-name,Values=lexroute-ssh --query 'SecurityGroups[0].GroupId' --output text)
echo "$R $AMI $ROOT $SG"
for S in $(aws ec2 describe-subnets --region $R --filters Name=default-for-az,Values=true --query 'Subnets[].SubnetId' --output text); do
  ID=$(aws ec2 run-instances --region $R --image-id $AMI --instance-type g7e.4xlarge --key-name lexroute-judge --security-group-ids $SG --subnet-id $S --block-device-mappings "DeviceName=$ROOT,Ebs={VolumeSize=200,VolumeType=gp3,DeleteOnTermination=true}" --metadata-options HttpTokens=required --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=lexroute-demo}]' --query 'Instances[0].InstanceId' --output text) && echo "LAUNCHED $ID in $S" && break
done
```

**Expect** one line with the Region, an `ami-…`, a device such as `/dev/sda1` and an `sg-…`. Then
`LAUNCHED i-… in subnet-…`. An `InsufficientInstanceCapacity` or `Unsupported` line before it only
means that zone had none.

If no `LAUNCHED` line appears, paste the block again with its first line changed to
`R=us-east-1`. If both Regions refuse, wait 30 minutes and try both again, until 8 pm. After that,
Colab becomes level 1. **Don't paste the block again after a `LAUNCHED` line:** it would start and
bill a second machine.

Get its address (use the Region that worked):

```bash
aws ec2 describe-instances --region us-east-2 --filters Name=tag:Name,Values=lexroute-demo Name=instance-state-name,Values=running --query "Reservations[].Instances[].PublicIpAddress" --output text
```

### 6. Install the code and copy the data

On the laptop, in the repository folder. Put the machine's address in the first line:

```powershell
$A = "ubuntu@<public address>"
```

```powershell
$K = "$HOME\.ssh\lexroute-judge.pem"
```

```powershell
$D = "G:\My Drive\lexroute-ph"
```

```powershell
ssh -i $K $A "mkdir -p work/data work/index work/configs && nvidia-smi --query-gpu=name,memory.total --format=csv,noheader"
```

**Expect** (after typing `yes` the first time) a line with **RTX PRO 6000** and about 96 GB.

```powershell
scp -i $K (Get-ChildItem configs\*.yaml).FullName "${A}:work/configs/"
```

```powershell
scp -i $K "$D\data\statutes_v0c.jsonl" "$D\data\decisions_v0c.jsonl" "$D\data\graph_v0c.json" "$D\data\demo_samples_m0.jsonl" "${A}:work/data/"
```

```powershell
scp -r -i $K "$D\index\bm25_v0c" "$D\index\dense_v0c" "${A}:work/index/"
```

Never copy a grading file to the machine. Now log in:

```powershell
ssh -i $K $A
```

On the machine:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh && source "$HOME/.local/bin/env"
```

```bash
uv venv --python 3.11 "$HOME/demo-env" && source "$HOME/demo-env/bin/activate"
```

```bash
uv pip install "lexroute[gpu] @ git+https://github.com/ac-navalta/lexroute-ph@m0-demo6"
```

### 7. Start the page with Gemma

```bash
tmux new -s demo
```

```bash
cd "$HOME/work" && source "$HOME/demo-env/bin/activate" && read -rs HF_TOKEN && export HF_TOKEN
```

(Paste the token and press Enter; nothing shows.)

```bash
lexroute demo --config configs/c1.yaml --config configs/c5.yaml --overlay configs/m0.yaml --model gemma-4-31b --backend vllm --web --port 8000 --samples data/demo_samples_m0.jsonl
```

**Expect** a download of about 60 GB the first time, vLLM's load lines, then
`Ready: C1, C5 with gemma-4-31b on corpus v0c. …`. Leave tmux running: press **Ctrl+B**, then **D**.

On the laptop, in a new PowerShell window (set `$A` and `$K` again), open the tunnel. It prints
nothing; leave it open:

```powershell
ssh -i $K -N -o ServerAliveInterval=30 -L 8000:127.0.0.1:8000 $A
```

Open http://127.0.0.1:8000, ask all six cards, and open two samples.

### 8. Leave it running overnight

Don't stop the machine: a stopped machine may not start again. Close the laptop if you like; the
page keeps running in tmux. The budget alert may send an email. That is expected.

If you would rather not pay for the night (about US$60), terminate it now (step 11) and repeat steps 4
to 7 on the day, **4 hours** early. That brings back the risk of no capacity.

## Part 3: the day (January 4)

`T` is the time you present.

| When | Do | If it fails |
| --- | --- | --- |
| **T − 3 h** | Open the tunnel (step 7) and ask one card | Log in and run `tmux attach -t demo`. If the page stopped, run step 7's `lexroute demo` line again |
| **T − 2 h** | **Cut-off for AWS.** Start Colab now if AWS isn't answering (step 2) | |
| **T − 1 h** | At the venue: test on the venue's network (step 9). Start level 3 on the second laptop | **Cut-off for Colab.** If neither page answers, present level 3 |
| **T − 10 min** | Ask one card as a warm-up. Have the recording open in another window | |
| **During** | If an answer takes over 90 seconds, or the page says *Not connected*, switch at once. Don't repair it in front of the panel | Level 3, then the recording |

### 9. At the venue

Your address changes with the network, so AWS will refuse the laptop until you run step 4 again
there. Campus Wi-Fi may also block SSH. **Test a phone hotspot first and use it if it works:** it is
the network you control.

### 10. What to say if you switch

*"The live system runs on a rented GPU, and we have lost the connection. These are real answers
that the same system gave in our pilot run, stored with their scores."*

The samples were drawn by a fixed rule, so some of them are wrong answers. Say so if asked.

### 11. Shut it down the same day (CloudShell)

Use the Region that worked:

```bash
R=us-east-2; aws ec2 terminate-instances --region $R --instance-ids $(aws ec2 describe-instances --region $R --filters Name=tag:Name,Values=lexroute-demo Name=instance-state-name,Values=pending,running,stopping,stopped --query "Reservations[].Instances[].InstanceId" --output text) --query "TerminatingInstances[].[InstanceId,CurrentState.Name]" --output text
```

**Expect** `i-…  shutting-down`. After 5 minutes, check both Regions for anything left:

```bash
for R in us-east-1 us-east-2; do aws ec2 describe-instances --region $R --filters Name=instance-state-name,Values=pending,running,stopping,stopped --query "Reservations[].Instances[].InstanceId" --output text; aws ec2 describe-volumes --region $R --query "Volumes[].VolumeId" --output text; done
```

**Expect** nothing but blank lines. Then remove the addresses you added: **EC2 → Security Groups →
`lexroute-ssh` → Edit inbound rules**.

## Checks

1. The samples file exists on the laptop and on Drive.
2. The recording plays on both laptops, with no internet.
3. Level 3 opened with the Wi-Fi off.
4. Both loan-interest cards took R3, and what C5 found for them is written down.
5. On January 3, Gemma answered all six cards through the tunnel.
6. The page opened through the phone hotspot.
7. After the demo, no instance or volume is left in either Region.

## If something doesn't match

Stop and report it, pasting what the screen showed:

- a launch error other than `InsufficientInstanceCapacity` or `Unsupported`;
- `nvidia-smi` names another GPU, or vLLM stops while loading;
- step 11 leaves an instance or a volume behind.

## Report

Open a *Run report* with: the seven checks; the Region and zone that worked, and how many tries it
took; how long Gemma took to be ready; which level you presented with, and why; the two loan-interest answers; and the shutdown
output.

## Answers

There are no predict questions in this sheet.
