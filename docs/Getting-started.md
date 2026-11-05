# Getting started

One-time setup for a team member, on Windows. No coding needed. Once it's done you can follow any
run sheet in [`runsheets/`](runsheets/) and any review guide in
[`review-guides/`](review-guides/).

New to the project? Read [`Repo-tour.md`](Repo-tour.md) first. It explains every file in plain
words and how GitHub, Google Drive and Colab fit together.

## 1. Install three tools

| Tool | What it's for | Get it |
| --- | --- | --- |
| **Git** | Downloads the project from GitHub and keeps it up to date | <https://git-scm.com/download/win> (accept the defaults) |
| **VS Code** | Opens the files and gives you a terminal to type commands in | <https://code.visualstudio.com/> |
| **uv** | Installs Python and every library the project needs, at the exact versions we use | Run the command below in PowerShell |

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Close and reopen PowerShell after installing, then check all three:

```powershell
git --version
uv --version
code --version
```

**Expect:** a version number from each. You don't need to install Python yourself; uv fetches
the right version.

## 2. Get the project

You need to be a collaborator on `ac-navalta/lexroute-ph` on GitHub. Ask Cedric if you aren't.

Put the project in a plain folder such as `C:\dev`, never in a folder that OneDrive or Google
Drive for desktop syncs (on many laptops that includes *Documents* and *Desktop*). A synced
project uploads thousands of library files and the data, and can damage git's own files
mid-sync.

```powershell
mkdir C:\dev
cd C:\dev
git clone https://github.com/ac-navalta/lexroute-ph.git
cd lexroute-ph
code .
```

**Expect:** Git may open a browser to sign in to GitHub. Then VS Code opens the project. From now
on, type commands in VS Code's own terminal (**Terminal → New Terminal**), which opens in the
project folder.

## 3. Install the project and run the tests

```powershell
uv sync
uv run lexroute --help
uv run pytest
```

**Expect:**
- `uv sync` downloads Python and the libraries the first time (a minute or two).
- `lexroute --help` lists the project's commands, grouped by runbook step.
- `pytest` runs every automatic test and ends with a line like `622 passed, 1 skipped`. The
  number grows as we build. The one skipped test needs a GPU and runs on Colab instead.
  Anything marked *failed* means something is wrong: report it.

## 4. Before every session

```powershell
git checkout main
git pull
uv sync
```

This gets the latest code and makes sure your libraries match it.

## 5. The data lives on Google Drive, not GitHub

The law cards and the search indexes are too big for GitHub, so they live in the team Drive
folder, *lexroute-ph*, which Cedric shares with you. Its `archives/` folder holds the library
archives. If you can't see it, ask Cedric for the link.

- A run sheet tells you which archive to download and how to unpack it into a `data` folder in
  the project.
- `data/` and `index/` are listed in `.gitignore`, so git never uploads them. Keep it that way:
  never force-add them.
- Never edit a file inside `data/` by hand. A fix becomes a new version, made by a command.

## 6. Reading the data files in VS Code

Most data files end in `.jsonl`: one record per line, each line a set of `"field": value` pairs.

- Press **Alt+Z** to turn on word wrap, so long lines fit on screen.
- Press **Ctrl+F** to search, for example for a card's ID such as `CC-1673` or `GR-260233:ruling:3`.
- What each field means is in [`Repo-tour.md`](Repo-tour.md) and, in full detail, in
  `Build-specs.md` under *Corpus schemas*.

## 7. Using Colab (for GPU jobs)

Some steps need a big GPU, so they run on Google Colab with a notebook from `notebooks/`. Each
notebook installs one fixed version of the code (a *tag*) and runs one command.

1. **Make the project folder reachable.** The notebooks expect the project folder at
   *My Drive › lexroute-ph*. If the team folder was shared with you, right-click it in Drive →
   **Organize → Add shortcut → My Drive**, and make sure the shortcut is named `lexroute-ph`.
2. **Open the notebook:** in Colab, **File → Open notebook → GitHub**, paste
   `ac-navalta/lexroute-ph`, tick *Include private repos* if asked, and pick the notebook the
   run sheet names.
3. **Add your GitHub token.** The repository is private, so Colab needs a token to install
   the code. On GitHub: **Settings → Developer settings → Personal access tokens**.
   - **Fine-grained tokens** (preferred): *Repository access → Only select repositories →*
     `lexroute-ph`, and *Permissions → Contents: Read-only*. This works for the repository's
     owner.
   - If `lexroute-ph` isn't offered in that list (the usual case for a collaborator on a
     repository owned by someone else's account), use **Tokens (classic)** with the `repo`
     scope and a short expiry (30 days). It can read all your private repositories, so keep it
     only in Colab's Secrets.

   In Colab, open the key icon (**Secrets**) in the left sidebar, add the token as `GH_TOKEN`,
   and switch on notebook access. Never paste the token into a cell.
4. **Pick a GPU:** **Runtime → Change runtime type → GPU**.
5. **Run the cells from top to bottom.** Change only the settings cell, and only as the run sheet
   says.
6. **Check the printed tag.** One cell prints the tag and commit it installed. It must match the
   `TAG` in the settings cell. If it doesn't, stop: Colab is running old code.

## 8. Reporting back

Every run and every review ends with a short report on GitHub, so the whole team (and the thesis)
has a record:

- **Issues → New issue → Run report**: after following a run sheet.
- **Issues → New issue → Review report**: after following a review guide.

## Rules everyone follows

- Only run what a run sheet tells you to. Ask before running anything else, especially scrapes:
  each one sends real requests to LawPhil.
- Never commit `data/`, `index/`, `.env` or any password or key.
- Never edit data files by hand.
- Later, once the question set is split, never open files whose names start with `test_`. The
  test questions stay sealed until the final test run.
- If the screen doesn't match the sheet, stop and report. A mismatch is a finding, not your fault.
