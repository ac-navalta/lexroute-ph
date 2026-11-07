# RS-09: Does MiniMax M3 think on DeepInfra? (one call)

| | |
| --- | --- |
| **Steps** | P2.2, before choosing DeepInfra as the route to MiniMax M3 (the decision waits on this result) |
| **Produces** | Two small files in `data\` (not committed): the request `rs09_body_1.json` and the reply `rs09_reply_1.json` (and `_2` if step 5 is needed). No thesis data |
| **Who** | Cedric, on his laptop |
| **Time** | 15 minutes, most of it the DeepInfra account. The call itself takes a few seconds to a minute |
| **Cost** | At most 4,096 output tokens × US$1.10 per million = under US$0.005 (about ₱0.30) per call. Two calls at most |
| **Written for** | Any commit: this sheet uses only PowerShell and `curl.exe` (built into Windows 10 and 11), no `lexroute` code |
| **You need** | A DeepInfra account with a little credit (step 1) |

> **On hold (2026-11-07):** Cedric is retrying OpenRouter first. Run this sheet only if OpenRouter fails again and DeepInfra becomes the route.

## What this run does

DeepInfra serves MiniMax M3 from its open weights. Its documentation does not list M3 among its reasoning models, but MiniMax says M3 thinks unless thinking is switched off. This sheet sends **one** short puzzle to M3 on DeepInfra and shows whether the reply carries a thinking trace, and where it puts it. It decides whether DeepInfra can be MiniMax's route: the writers must think (decided 2026-11-06).

The puzzle is plain arithmetic, nothing legal, so nothing from the corpus is sent. Its answer: Ana 1,200, Ben 600, Carl 450.

## Steps

Open PowerShell in your folder:

```powershell
cd "C:\Users\My PC\Thesis\lexroute-ph"
```

### 1. DeepInfra account and key (once)

1. Sign in at deepinfra.com and add the smallest credit it allows (the checkout that reached your bank).
2. **API keys → New key.** Name it `lexroute-ph`.
3. Open `.env` (`notepad .env`) and add one line at the end, with no quotes, then save:

   ```
   DEEPINFRA_API_KEY=your-key-here
   ```

4. Check that git still ignores `.env`:

```powershell
git status --short
```

**Expect:** `.env` does **not** appear.

### 2. Load the key into this PowerShell window

```powershell
$key = [string](((Get-Content .env) -match '^DEEPINFRA_API_KEY=') -replace '^DEEPINFRA_API_KEY=', '').Trim()
```

```powershell
"key length: $($key.Length)"
```

**Expect:** `key length:` and a number above 20. If it says `0`, the line in `.env` is missing or misspelled.

### 3. Write the request

> **Predict first (Q1):** the reply has a field `content` (the answer you see) and may have `reasoning_content` (the thinking). If M3 thinks, which of the two should hold the JSON, and which the working-out?

```powershell
@'
{"model": "MiniMaxAI/MiniMax-M3", "max_tokens": 4096, "reasoning_effort": "max",
 "messages": [{"role": "user", "content": "Three friends split a restaurant bill of 2,250 pesos. Ana pays twice what Ben pays, and Ben pays 150 pesos more than Carl. How much does each pay? Work it out, then reply with only this JSON and nothing else: {\"ana\": <number>, \"ben\": <number>, \"carl\": <number>}"}]}
'@ | Set-Content -Encoding ascii data\rs09_body_1.json
```

**Expect:** nothing printed. `reasoning_effort: max` is DeepInfra's documented thinking switch, set to match GLM 5.2 (decided 2026-11-07).

### 4. The call

```powershell
curl.exe -sS -o data\rs09_reply_1.json -w "HTTP %{http_code} in %{time_total} s\n" -H "Authorization: Bearer $key" -H "Content-Type: application/json" --data-binary "@data\rs09_body_1.json" https://api.deepinfra.com/v1/openai/chat/completions
```

**Expect:** `HTTP 200 in 12.345678 s` (any time). Type `curl.exe`, not `curl`: in Windows PowerShell, plain `curl` is a different command.

- `HTTP 401` or `403`: the key is wrong. Redo step 2.
- `HTTP 402`: no credit.
- Any other code: open `data\rs09_reply_1.json` in Notepad and paste what it says in the Run report.

Now read the reply:

```powershell
$r = Get-Content -Raw -Encoding UTF8 data\rs09_reply_1.json | ConvertFrom-Json
$m = $r.choices[0].message
$think = [string]$m.reasoning_content
"served model: $($r.model)"
"reasoning_content characters: $($think.Length)"
"reasoning starts: $($think.Substring(0, [Math]::Min(300, $think.Length)))"
"think tags in content: $(([string]$m.content) -match '</?(mm:)?think>')"
"content: $($m.content)"
"usage: $($r.usage | ConvertTo-Json -Compress)"
```

**Expect** (if M3 thinks and DeepInfra separates the thinking; your numbers and text will differ):

```
served model: MiniMaxAI/MiniMax-M3
reasoning_content characters: 1834
reasoning starts: Let Carl pay c. Then Ben pays c + 150 and Ana pays 2(c + 150) ...
think tags in content: False
content: {"ana": 1200, "ben": 600, "carl": 450}
usage: {"prompt_tokens":71,"total_tokens":883,"completion_tokens":812,"estimated_cost":0.000913}
```

**Which case you got:**

| You see | It means | Next |
| --- | --- | --- |
| `reasoning_content characters` above 0, `think tags in content: False`, content is only the JSON | **A.** M3 thinks, and DeepInfra returns the thinking separately | Done; skip step 5 |
| `reasoning_content characters: 0`, `think tags in content: True` | **B.** M3 thinks, but the thinking is inside `content` between `<mm:think>` tags | Done; skip step 5. The code will need to strip those tags (Claude adds it) |
| Both 0 / `False`, but `completion_tokens` above about 150 | **C.** It probably thought, but the trace is hidden (the JSON alone is about 15 tokens) | Do step 5 |
| Both 0 / `False`, and `completion_tokens` under about 60 | **D.** It did not think | Do step 5 |

The `usage` line will most likely have no `reasoning_tokens` count: DeepInfra's reply format doesn't list one. That's expected, and the code already handles it (thinking is then counted inside `completion_tokens`).

### 5. Only for case C or D: ask for thinking through the model's own switch

MiniMax's chat template (on its Hugging Face card) has its own switch, `thinking_mode`. This call sets it to `enabled` instead of using `reasoning_effort`:

```powershell
@'
{"model": "MiniMaxAI/MiniMax-M3", "max_tokens": 4096, "chat_template_kwargs": {"thinking_mode": "enabled"},
 "messages": [{"role": "user", "content": "Three friends split a restaurant bill of 2,250 pesos. Ana pays twice what Ben pays, and Ben pays 150 pesos more than Carl. How much does each pay? Work it out, then reply with only this JSON and nothing else: {\"ana\": <number>, \"ben\": <number>, \"carl\": <number>}"}]}
'@ | Set-Content -Encoding ascii data\rs09_body_2.json
```

```powershell
curl.exe -sS -o data\rs09_reply_2.json -w "HTTP %{http_code} in %{time_total} s\n" -H "Authorization: Bearer $key" -H "Content-Type: application/json" --data-binary "@data\rs09_body_2.json" https://api.deepinfra.com/v1/openai/chat/completions
```

Then run the seven reading lines from step 4 again, with `rs09_reply_1.json` changed to `rs09_reply_2.json` in the first line. Use the same table.

### 6. Clear the key from this window

```powershell
Remove-Variable key
```

## Checks

1. **The answer** is Ana 1,200, Ben 600, Carl 450. A wrong answer with no thinking is a sign it did not think.
2. **The served model** reads `MiniMaxAI/MiniMax-M3`, not another model.
3. **The content** is the JSON alone (case A), or the JSON after a `</mm:think>` tag (case B).

## If something doesn't match

Stop and file a Run report if the call fails twice, the served model is something else, or the reply shape matches none of the four cases.

## Report

**Issues → New issue → Run report.** Paste:

- the screen output of step 4 (and step 5, if you ran it), every line;
- which case you got (A, B, C or D);
- how much credit DeepInfra made you add, and whether the payment went through.

Don't paste the key. The reply files can stay in `data\`; nothing else reads them.

## Answers

<details><summary>Q1</summary>

The JSON belongs in `content`, and the working-out in `reasoning_content`. If both end up in `content`, our code would try to read the working-out as JSON and fail, unless it first removes the thinking between its tags. That's the difference between cases A and B.
</details>
