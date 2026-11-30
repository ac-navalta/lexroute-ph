# RS-18: Set up the AWS account for the judge (one time, before RS-17)

| | |
| --- | --- |
| **Step** | M0.2 (preparation for RS-17); M0.3 and full scale reuse it |
| **Produces** | An AWS project `lexroute-ph` (its own AWS account) ready for RS-17: a secured sign-in, a region chosen, a budget alert, the GPU quota requested, a key pair on the laptop, a security group that lets only your laptop log in, and a GitHub read-only token. No thesis data |
| **Who** | The pipeline lead (the person who owns the AWS account), with one other member for the terms check (step 9) |
| **Time** | About 1 hour of clicking. Then a wait for the quota (step 5): hours to a few days, AWS decides |
| **Cost** | Nothing, except the optional test machine in step 10 (a few cents, paid by the credit) |
| **Written for** | The AWS console as of November 2026. **Not tested from here:** Claude Code can't open the console. Where a button or label differs, follow the console and write the difference in your report |
| **You need** | The AWS sign-in (Paid plan, with the US$200 credit, expiring October 2027); your phone for multi-factor sign-in; the laptop with Windows PowerShell; your GitHub account |

## What this run does

AWS's **Settings → Projects** page groups work into *projects*; each project holds its own AWS
account and the settings for sharing it with collaborators. The thesis gets its own project,
`lexroute-ph` (user, 2026-11-28), separate from the existing *Escape Velocity*, so its bill, its
GPU quota and its collaborators stay apart. This sheet creates that project and prepares it
once, so that RS-17 can start a GPU machine, log in to it from your laptop, and shut it down
again, without surprises on the bill. Nothing here
touches thesis data, and nothing here costs money unless you do the optional test in step 10.

The one slow part is the GPU quota: a new account may not start any GPU machine until AWS
approves a request. Do steps 1 to 5 first, so the wait runs while you do the rest.

## Steps

### 0. Create the project `lexroute-ph`

1. Sign in to AWS. Open **Settings → Projects** (the page that lists *Escape Velocity*).
2. **Create project.** Name `lexroute-ph`; a description such as `Thesis: judge and answering
   runs on a cloud GPU`. Follow the screens.
3. Wait until its *Status* reads **Active**.
4. **Check the credit reaches it.** On the same page, *Available credits* should still show
   US$200; then open the new project and look for its credits (or **Billing → Credits** from
   inside it). If the credit applies only to *Escape Velocity*, **stop here and report it**: the
   choice between the projects was made on the assumption that the credit covers the new one.
5. Open it: in its row, **View project resources → AWS Console**.

**Every later step, and RS-17, happens inside `lexroute-ph`'s console**, not *Escape Velocity*'s.
Before each step, check the account name at the top right; if it isn't `lexroute-ph`'s, go back
to **Settings → Projects** and open the right one.

Adding the other two members as collaborators (**Team**) can wait: only the person who runs
RS-17 needs access.

### 1. Secure the sign-in

1. Sign in at **console.aws.amazon.com** with the account's email (the *root user*).
2. Top right, your account name → **Security credentials** → *Multi-factor authentication
   (MFA)* → **Assign MFA device** → an authenticator app on your phone. Follow the screens.

**Expect** the MFA device listed. From now on the sign-in asks for a code from your phone.

Why: the root user can spend the whole credit. A stolen password without MFA is the most
common way new AWS accounts run up bills.

### 2. Check the credit

**Billing and Cost Management → Credits.**

**Expect** the credit (US$200, expiring October 2027) with *Applicable products*, seen from inside `lexroute-ph`. EC2 (the
machines) must be among them. Note the expiry date in your report: the full-scale budget
depends on it.

### 3. The region: US East (N. Virginia) (`us-east-1`)

A *region* is where the machine physically runs. The study's GPU is the **RTX PRO 6000 96 GB**
(`g7e.4xlarge`), offered in `us-east-1`, `us-east-2` and `us-west-2` at the same on-demand price
(Evidence, *GPU provider for full scale*, 2026-11-30). We use **`us-east-1`**, with **`us-east-2`**
as the backup if its quota or spot capacity fails.

This account first could use only Sydney. Since 2026-11-30 its advanced features are active, and
its Region policy (in the management account: **AWS Organizations → Policies → Service control
policies**) allows EC2 in Sydney, `us-east-1`, `us-east-2` and `us-west-2`. If a command or a
console page in `us-east-1` says *explicit deny in a service control policy*, that policy is the
cause: report it, don't edit it alone.

1. Top right, next to your name: set the region menu to **US East (N. Virginia)**.
2. **EC2 → Instance types** (left menu) → search `g7e.4xlarge`.

**Expect** one row, `g7e.4xlarge`, 16 vCPUs, 1 GPU. **Every later step, and RS-17, uses
`us-east-1`** (and step 5 also asks in `us-east-2`). If the console ever shows an empty list of
your things, check the region menu first.

### 4. The budget alert

ETHICS.md (*Cloud GPU providers*) asks for one before any machine starts.

1. **Billing and Cost Management → Budgets → Create budget.**
2. **Use a template → Monthly cost budget.**
3. Name `lexroute-monthly`, amount **20** (US$), your email as the recipient → **Create budget**.

**Expect** the budget listed, with alerts at 85% and 100% (the template's own thresholds).

The credit pays the bill, so the cost *after* credits can stay at zero while you use it up.
Open the budget → **Edit** → look for the option on credits (in *Budget scope* / *Advanced
options*) and set it so **credits are not subtracted**: the alert should warn on what you use,
not on what you pay. If you can't find the option, leave it and say so in the report.

### 5. Request the GPU quota (then wait)

Quotas are counted in **vCPUs**. One `g7e.4xlarge` has 16, so the study needs 16. The
RTX PRO 6000 is a **G** machine (*G and VT* quota, not *P*). Request it in **`us-east-1` and then
again in `us-east-2`** (the backup), so one approval is enough to go. A P-quota request already
made in Sydney (for the H100 plan of 2026-11-29) can stay; it costs nothing.

1. **Service Quotas** (search it in the top bar) → **AWS services → Amazon Elastic Compute
   Cloud (Amazon EC2)**. Check the region menu reads **US East (N. Virginia)**.
2. Search `G and VT`. There are two rows:
   - **Running On-Demand G and VT instances**
   - **All G and VT Spot Instance Requests**
3. For **each**: click it → **Request increase at account level** → new value **16** →
   **Request**. If a form asks why, write:

   > University thesis (Philippine civil-law question answering). One g7e.4xlarge (1x RTX PRO 6000) for a
   > few hours at a time, to run open-source language models for evaluation. A budget alert is set.

Then switch the region menu to **US East (Ohio)** (`us-east-2`) and make the same two requests.

**Expect** all four requests under **Quota request history** (one Region at a time) as *Pending*, later *Approved* (AWS
sends an email). A new account can be approved for less, or only one of the two: write what you
got. RS-17 uses spot if the spot row is approved, on-demand otherwise.

Carry on with the next steps while you wait.

### 6. The key pair (how you log in to the machine)

Key pairs and security groups (step 7) belong to one Region: make them with the region menu on
**US East (N. Virginia)**. **If you already made `lexroute-judge` in Sydney,** don't make a new
one: in `us-east-1`, **EC2 → Key pairs → Actions → Import key pair**, name `lexroute-judge`, and
paste the public key this prints (it reads your existing `.pem`, so you keep one key file):

```powershell
ssh-keygen -y -f "$HOME\.ssh\lexroute-judge.pem"
```

Then skip to step 7. Otherwise:

1. **EC2 → Key pairs** (under *Network & Security*) → **Create key pair**.
2. Name `lexroute-judge`, type **RSA**, format **.pem** → **Create key pair**. The browser
   downloads `lexroute-judge.pem`. **This is the only copy**; AWS keeps none.
3. Move it out of Downloads, in PowerShell:

```powershell
New-Item -ItemType Directory -Force "$HOME\.ssh"
```

```powershell
Move-Item "$HOME\Downloads\lexroute-judge.pem" "$HOME\.ssh\"
```

4. Windows' `ssh` refuses a key that other users of the laptop could read. Restrict it to you:

```powershell
icacls "$HOME\.ssh\lexroute-judge.pem" /inheritance:r
```

```powershell
icacls "$HOME\.ssh\lexroute-judge.pem" /grant:r "$($env:USERNAME):(R)"
```

**Expect** `Successfully processed 1 files; Failed processing 0 files` twice.

Never put the `.pem` in Drive, the repository or a chat. If it's lost, make a new key pair.

### 7. The security group (who may log in)

A *security group* is the machine's firewall. The launch wizard's default lets anyone on the
internet try to log in; this one lets in only your laptop's connection.

1. With the region menu on **US East (N. Virginia)** (a group made in Sydney doesn't exist
   there; make it again): **EC2 → Security Groups → Create security group.**
2. Name `lexroute-ssh`, description `SSH from the pipeline lead only`, VPC: the default one.
3. **Inbound rules → Add rule:** type **SSH**, source **My IP** (the console fills in your
   address). Leave *Outbound rules* as they are (all traffic: the machine downloads the model
   and the code).
4. **Create security group.**

**Expect** `lexroute-ssh` listed with one inbound rule, port 22, your address ending in `/32`.

Your home address can change (after a router restart, or on another Wi-Fi). If `ssh` later
just hangs with a timeout, open this group → **Edit inbound rules** → source **My IP** again →
**Save**.

### 8. Find the machine image

RS-17 starts the machine from an AWS *Deep Learning AMI* (an Ubuntu image with the NVIDIA
driver already installed). Find its exact name now, so the launch is quick.

Use the **Base** image, *Deep Learning Base OSS Nvidia Driver GPU AMI (Ubuntu 24.04)*: the
NVIDIA driver and CUDA without a bundled PyTorch (RS-17 installs its own with `uv`), and the one
AWS's notes mention alongside G7e. Find the newest in `us-east-1` (an AMI ID belongs to one
Region; this command only reads):

```powershell
aws ec2 describe-images --owners amazon --region us-east-1 --profile lexroute-ph --filters "Name=name,Values=Deep Learning Base OSS Nvidia Driver GPU AMI (Ubuntu 24.04)*" --query "sort_by(Images,&CreationDate)[-1].[Name,ImageId,CreationDate]" --output text
```

**Expect** one line: the name, the ID (`ami-…`) and the date, e.g. (2026-11-30):

```
Deep Learning Base OSS Nvidia Driver GPU AMI (Ubuntu 24.04) 20261120    ami-0ba1ac2e319bff082   2026-11-20T22:11:55.000Z
```

Write the name and ID in your report. As a fallback, note the newest *Deep Learning OSS Nvidia
Driver AMI GPU PyTorch … (Ubuntu 24.04)* too (on 2026-11-30: `ami-099ae918357a6f964`, PyTorch 2.12).

The GPU is new (NVIDIA Blackwell), so it needs a recent driver. AWS's lists of supported
machines don't name G7e yet (2026-11-30), but these images ship driver 595.112.07, newer than the
first drivers for the RTX PRO 6000 Blackwell. RS-17 step 2 is the test: `nvidia-smi` must show
the card. If it doesn't, terminate the machine and try the fallback image.

### 9. The terms check (a person, not Claude)

ETHICS.md, *Cloud GPU providers*, says a person confirms the provider's terms before the first
run. The pipeline lead and one other member:

1. Read the [AWS Customer Agreement](https://aws.amazon.com/agreement/) and the
   [AWS data privacy page](https://aws.amazon.com/compliance/data-privacy/), looking for
   whether AWS uses or reads what we put on the machine (our logs, public law text, synthetic
   questions).
2. Agree whether it's acceptable, in a sentence.

Put the sentence, both names and the date in your report. Claude adds it to the AWS row of
ETHICS.md in a PR. **Done on 2026-11-30** by all three members (the AWS row of ETHICS.md holds the
sentence and the names); a later check, say after AWS changes its terms, adds a new date there.

### 10. Optional, recommended: a test login on a tiny machine

This tests steps 6 and 7 for a few cents, so RS-17 doesn't spend GPU time on a login problem.
It needs no GPU quota.

1. In `us-east-1`: **EC2 → Launch instance.** Name `lexroute-test`, image **Ubuntu** (Quickstart), instance
   type **t3.micro**, key pair **`lexroute-judge`**, network: **Select existing security group**
   → `lexroute-ssh`. **Launch instance.**
2. When it shows *Running*, copy its **Public IPv4 address**, then on the laptop:

```powershell
ssh -i "$HOME\.ssh\lexroute-judge.pem" ubuntu@<public address>
```

Type `yes` to the first question.

**Expect** a prompt like `ubuntu@ip-172-31-…:~$`. Type `exit`.

3. **Terminate it now:** select `lexroute-test` → **Instance state → Terminate (delete)
   instance**. Wait until it shows *Terminated*. Then **EC2 → Volumes**: no volume left from it.

### 11. The GitHub token (made on the day of RS-17)

The repository is private, so the GPU machine needs a token to install the code. Make it on
the day, so it expires soon after:

1. GitHub → your picture → **Settings → Developer settings → Personal access tokens →
   Fine-grained tokens → Generate new token**.
2. Name `lexroute-judge-install`, expiration **7 days**, *Repository access*: **Only select
   repositories** → `ac-navalta/lexroute-ph`, *Permissions*: **Contents: Read-only**.
3. **Generate**, and copy it into RS-17 step 3 when asked (it's typed there and not shown).

Never paste it into Drive, a file in the repository, or a chat.

## Checks

0. The project `lexroute-ph` is *Active*, the credit covers it, and every later step was done inside it.
1. MFA is on for the root sign-in.
2. The credit is listed, EC2 is covered, and you noted its expiry.
3. `g7e.4xlarge` is listed in `us-east-1`.
4. The budget `lexroute-monthly` exists, with your email.
5. The quota requests are in the history, in both Regions (and their status).
6. `lexroute-judge.pem` is in `$HOME\.ssh\`, readable only by you.
7. `lexroute-ssh` allows SSH from your address only.
8. The AMI name and ID are noted.
9. The terms check is agreed by two people.
10. (If done) the test login worked, and the test machine and its volume are gone.

## If something doesn't match

- `g7e.4xlarge` isn't listed in `us-east-1`: report it; don't pick another GPU yourself (Evidence,
  *GPU provider for full scale*).
- The quota is refused, or approved below 16: report what AWS wrote. Don't open more requests.
- `ssh` says `UNPROTECTED PRIVATE KEY FILE`: run the two `icacls` commands in step 6 again.
- `ssh` hangs and times out: step 7's address is out of date (*My IP* again).
- Anything appears on the bill before RS-17: report it the same day.

## Report

Open a *Run report* with: whether `lexroute-ph` was created and whether the credit covers it (step 0); the region; the credit's amount, expiry and whether EC2 is covered;
the budget (and whether you could set it to ignore credits); both quota requests and their
status; the AMI name and ID; the terms-check sentence, names and date; whether the test login
worked (and that the test machine is terminated); and any console label that differed from
this sheet. Don't put the key or the token in it.
