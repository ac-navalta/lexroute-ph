# Model selection evidence (read 2026-11-06; SEA-HELM Filipino leaderboard dated 2026-09-18)

Source: https://leaderboard.sea-lion.ai/detailed/TL with every combination of size (<10B, <200B, All) and the three include-filters (closed-weights, non-reasoning variants, quantized SEA-LION); all models selected in each view. Raw rows: seahelm_tl_24views.json. Scripts: tally.py, pareto.py, cost_model.py.

## Tally of the 24 views
```
view                                     n  leader (TL)  |  statistically tied with leader
<10B  closed=n nonR=n quant=n           24  Gemma 4 (E4B) 8B (67.1)  |  Qwen 3.5 9B 66.59
<10B  closed=n nonR=n quant=Y           24  Gemma 4 (E4B) 8B (67.1)  |  Qwen 3.5 9B 66.59
<10B  closed=n nonR=Y quant=n           29  Gemma 4 (E4B) 8B (67.1)  |  Qwen 3.5 9B 66.59; Gemma 4 (E4B) 8B [non-R] 64.59
<10B  closed=n nonR=Y quant=Y           29  Gemma 4 (E4B) 8B (67.1)  |  Qwen 3.5 9B 66.59; Gemma 4 (E4B) 8B [non-R] 64.59
<10B  closed=Y nonR=n quant=n           40  GPT 6 Astra (closed) (79.97)  |  Gemini 3.1 Pro Preview (closed) 79.24; Gemini 3.8 Flash (closed) 79.09; GPT 5.6 Sol (closed) 78.84; GPT 5.5 (closed) 78.35; Gemini 3.6 Flash (closed) 78.29; Gemini 3.5 Flash (closed) 77.97; Opus 4.8 (closed) 77.67; GPT 5.6 Terra (closed) 77.53; GPT 5.4 (closed) 77.51
<10B  closed=Y nonR=n quant=Y           40  GPT 6 Astra (closed) (79.97)  |  Gemini 3.1 Pro Preview (closed) 79.24; Gemini 3.8 Flash (closed) 79.09; GPT 5.6 Sol (closed) 78.84; GPT 5.5 (closed) 78.35; Gemini 3.6 Flash (closed) 78.29; Gemini 3.5 Flash (closed) 77.97; Opus 4.8 (closed) 77.67; GPT 5.6 Terra (closed) 77.53; GPT 5.4 (closed) 77.51
<10B  closed=Y nonR=Y quant=n           45  GPT 6 Astra (closed) (79.97)  |  Gemini 3.1 Pro Preview (closed) 79.24; Gemini 3.8 Flash (closed) 79.09; GPT 5.6 Sol (closed) 78.84; GPT 5.5 (closed) 78.35; Gemini 3.6 Flash (closed) 78.29; Gemini 3.5 Flash (closed) 77.97; Opus 4.8 (closed) 77.67; GPT 5.6 Terra (closed) 77.53; GPT 5.4 (closed) 77.51
<10B  closed=Y nonR=Y quant=Y           45  GPT 6 Astra (closed) (79.97)  |  Gemini 3.1 Pro Preview (closed) 79.24; Gemini 3.8 Flash (closed) 79.09; GPT 5.6 Sol (closed) 78.84; GPT 5.5 (closed) 78.35; Gemini 3.6 Flash (closed) 78.29; Gemini 3.5 Flash (closed) 77.97; Opus 4.8 (closed) 77.67; GPT 5.6 Terra (closed) 77.53; GPT 5.4 (closed) 77.51
<200B closed=n nonR=n quant=n           58  Gemma 4 31B (78.44)  |  Gemma 4 26B 76.01
<200B closed=n nonR=n quant=Y           62  Gemma 4 31B (78.44)  |  Gemma 4 26B 76.01
<200B closed=n nonR=Y quant=n           76  Gemma 4 31B (78.44)  |  Gemma 4 31B [non-R] 77.12; Gemma 4 26B 76.01
<200B closed=n nonR=Y quant=Y           80  Gemma 4 31B (78.44)  |  Gemma 4 31B [non-R] 77.12; Gemma 4 26B 76.01
<200B closed=Y nonR=n quant=n           74  GPT 6 Astra (closed) (79.97)  |  Gemini 3.1 Pro Preview (closed) 79.24; Gemini 3.8 Flash (closed) 79.09; GPT 5.6 Sol (closed) 78.84; Gemma 4 31B 78.44; GPT 5.5 (closed) 78.35; Gemini 3.6 Flash (closed) 78.29; Gemini 3.5 Flash (closed) 77.97; Opus 4.8 (closed) 77.67; GPT 5.6 Terra (closed) 77.53; GPT 5.4 (closed) 77.51
<200B closed=Y nonR=n quant=Y           78  GPT 6 Astra (closed) (79.97)  |  Gemini 3.1 Pro Preview (closed) 79.24; Gemini 3.8 Flash (closed) 79.09; GPT 5.6 Sol (closed) 78.84; Gemma 4 31B 78.44; GPT 5.5 (closed) 78.35; Gemini 3.6 Flash (closed) 78.29; Gemini 3.5 Flash (closed) 77.97; Opus 4.8 (closed) 77.67; GPT 5.6 Terra (closed) 77.53; GPT 5.4 (closed) 77.51
<200B closed=Y nonR=Y quant=n           92  GPT 6 Astra (closed) (79.97)  |  Gemini 3.1 Pro Preview (closed) 79.24; Gemini 3.8 Flash (closed) 79.09; GPT 5.6 Sol (closed) 78.84; Gemma 4 31B 78.44; GPT 5.5 (closed) 78.35; Gemini 3.6 Flash (closed) 78.29; Gemini 3.5 Flash (closed) 77.97; Opus 4.8 (closed) 77.67; GPT 5.6 Terra (closed) 77.53; GPT 5.4 (closed) 77.51
<200B closed=Y nonR=Y quant=Y           96  GPT 6 Astra (closed) (79.97)  |  Gemini 3.1 Pro Preview (closed) 79.24; Gemini 3.8 Flash (closed) 79.09; GPT 5.6 Sol (closed) 78.84; Gemma 4 31B 78.44; GPT 5.5 (closed) 78.35; Gemini 3.6 Flash (closed) 78.29; Gemini 3.5 Flash (closed) 77.97; Opus 4.8 (closed) 77.67; GPT 5.6 Terra (closed) 77.53; GPT 5.4 (closed) 77.51
All   closed=n nonR=n quant=n           71  Gemma 4 31B (78.44)  |  Qwen 3.5 397B MOE 77.26; DeepSeek V4 Pro 1600B MOE 76.44; Gemma 4 26B 76.01; GLM 5.2 754B MOE FP8 75.93
All   closed=n nonR=n quant=Y           75  Gemma 4 31B (78.44)  |  Qwen 3.5 397B MOE 77.26; DeepSeek V4 Pro 1600B MOE 76.44; Gemma 4 26B 76.01; GLM 5.2 754B MOE FP8 75.93
All   closed=n nonR=Y quant=n           93  Gemma 4 31B (78.44)  |  Qwen 3.5 397B MOE 77.26; Gemma 4 31B [non-R] 77.12; DeepSeek V4 Pro 1600B MOE 76.44; Gemma 4 26B 76.01; GLM 5.2 754B MOE FP8 75.93
All   closed=n nonR=Y quant=Y           97  Gemma 4 31B (78.44)  |  Qwen 3.5 397B MOE 77.26; Gemma 4 31B [non-R] 77.12; DeepSeek V4 Pro 1600B MOE 76.44; Gemma 4 26B 76.01; GLM 5.2 754B MOE FP8 75.93
All   closed=Y nonR=n quant=n           87  GPT 6 Astra (closed) (79.97)  |  Gemini 3.1 Pro Preview (closed) 79.24; Gemini 3.8 Flash (closed) 79.09; GPT 5.6 Sol (closed) 78.84; Gemma 4 31B 78.44; GPT 5.5 (closed) 78.35; Gemini 3.6 Flash (closed) 78.29; Gemini 3.5 Flash (closed) 77.97; Opus 4.8 (closed) 77.67; GPT 5.6 Terra (closed) 77.53; GPT 5.4 (closed) 77.51
All   closed=Y nonR=n quant=Y           91  GPT 6 Astra (closed) (79.97)  |  Gemini 3.1 Pro Preview (closed) 79.24; Gemini 3.8 Flash (closed) 79.09; GPT 5.6 Sol (closed) 78.84; Gemma 4 31B 78.44; GPT 5.5 (closed) 78.35; Gemini 3.6 Flash (closed) 78.29; Gemini 3.5 Flash (closed) 77.97; Opus 4.8 (closed) 77.67; GPT 5.6 Terra (closed) 77.53; GPT 5.4 (closed) 77.51
All   closed=Y nonR=Y quant=n          109  GPT 6 Astra (closed) (79.97)  |  Gemini 3.1 Pro Preview (closed) 79.24; Gemini 3.8 Flash (closed) 79.09; GPT 5.6 Sol (closed) 78.84; Gemma 4 31B 78.44; GPT 5.5 (closed) 78.35; Gemini 3.6 Flash (closed) 78.29; Gemini 3.5 Flash (closed) 77.97; Opus 4.8 (closed) 77.67; GPT 5.6 Terra (closed) 77.53; GPT 5.4 (closed) 77.51
All   closed=Y nonR=Y quant=Y          113  GPT 6 Astra (closed) (79.97)  |  Gemini 3.1 Pro Preview (closed) 79.24; Gemini 3.8 Flash (closed) 79.09; GPT 5.6 Sol (closed) 78.84; Gemma 4 31B 78.44; GPT 5.5 (closed) 78.35; Gemini 3.6 Flash (closed) 78.29; Gemini 3.5 Flash (closed) 77.97; Opus 4.8 (closed) 77.67; GPT 5.6 Terra (closed) 77.53; GPT 5.4 (closed) 77.51

Times #1 across 24 views: {'Gemma 4 (E4B) 8B': 4, 'GPT 6 Astra (closed)': 12, 'Gemma 4 31B': 8}
Times statistically tied with #1: {'Gemini 3.1 Pro Preview (closed)': 12, 'Gemini 3.8 Flash (closed)': 12, 'GPT 5.6 Sol (closed)': 12, 'GPT 5.5 (closed)': 12, 'Gemini 3.6 Flash (closed)': 12, 'Gemini 3.5 Flash (closed)': 12, 'Opus 4.8 (closed)': 12, 'GPT 5.6 Terra (closed)': 12, 'GPT 5.4 (closed)': 12, 'Gemma 4 26B': 8, 'Gemma 4 31B': 8, 'Qwen 3.5 9B': 4, 'Gemma 4 31B [non-R]': 4, 'Qwen 3.5 397B MOE': 4, 'DeepSeek V4 Pro 1600B MOE': 4, 'GLM 5.2 754B MOE FP8': 4, 'Gemma 4 (E4B) 8B [non-R]': 2}
Times in top 5: {'Gemma 4 31B': 16, 'GPT 6 Astra (closed)': 12, 'Gemini 3.1 Pro Preview (closed)': 12, 'Gemini 3.8 Flash (closed)': 12, 'GPT 5.6 Sol (closed)': 12, 'Gemma 4 26B': 8, 'Gemma 4 (E4B) 8B': 4, 'Qwen 3.5 9B': 4, 'SEA-LION v3 (Gemma 2) 9B [non-R]': 4, 'SEA-LION v3.5 R (Llama) 8B': 4, 'GPT 5.5 (closed)': 4, 'Qwen 3.8 Flash Next 180B MOE': 4, 'Qwen 3.5 122B MOE': 4, 'Gemma 4 31B [non-R]': 4, 'Qwen 3.5 397B MOE': 4}
```

## Quality vs price
```
model                          TL  family             acc     $/1k ans  G4
GPT 6 Astra                 79.97  OpenAI             closed     95.00  
Gemini 3.1 Pro Preview      79.24  Google             closed     21.80  
Gemini 3.8 Flash            79.09  Google             closed     14.25  
GPT 5.6 Sol                 78.84  OpenAI             closed     38.00  
Gemma 4 31B                 78.44  Google             open        0.94  yes
GPT 5.5                     78.35  OpenAI             closed     54.50  
Gemini 3.6 Flash            78.29  Google             closed     14.25  
Opus 4.8                    77.67  Anthropic          closed     47.50  
GPT 5.6 Terra               77.53  OpenAI             closed     21.80  
GPT 5.4                     77.51  OpenAI             closed     27.25  
Qwen 3.5 397B               77.26  Alibaba            open        4.25  
Gemma 4 31B [non-R]         77.12  Google             open        0.54  yes
Sonnet 5                    77.01  Anthropic          closed     19.00  
Gemini 3.1 Flash Lite       76.71  Google             closed      2.73  
DeepSeek V4 Pro             76.44  DeepSeek           open        7.51  
Gemma 4 26B                 76.01  Google             open       local  yes
GPT 5.6 Luna                75.97  OpenAI             closed      2.18  
GLM 5.2                     75.93  Z.ai               open        9.66  
Qwen 3.5 122B               75.37  Alibaba            open        3.56  
Inkling                     75.32  Thinking Machines  open        8.17  
Qwen 3.6 27B                75.23  Alibaba            open        4.91  yes
SEA-LION v4.5 (Qwen) 27B    75.16  AISG (Qwen base)   open       local  yes
Muse Glimmer 30B            74.28  Meta               open       local  yes
MiniMax M3                  73.76  MiniMax            open        2.43  
Haiku 4.5                   70.17  Anthropic          closed      9.50  

Pareto frontier (no other model is both better and cheaper):
  Gemma 4 31B [non-R]      TL 77.12  $0.54 per 1,000 answers
  Gemma 4 31B              TL 78.44  $0.94 per 1,000 answers
  Gemini 3.8 Flash         TL 79.09  $14.25 per 1,000 answers
  Gemini 3.1 Pro Preview   TL 79.24  $21.80 per 1,000 answers
  GPT 6 Astra              TL 79.97  $95.00 per 1,000 answers
```
