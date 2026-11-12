# Writer check: questions v0b (P2.4a, gate G2a)

Written by `lexroute questions report --version v0b --by writer` on 2026-11-11T16:07:15Z, from `data/questions_v0b.jsonl` alone. The rule (Design, *How the models are chosen*, MS2) was fixed before any seed was generated. Each writer is measured on its own seeds. This version has one writer, so the LLM checks that count are glm-5.2's own (`--checker own`): no other model checked its seeds.

## The five bars

| Bar | glm-5.2 |
| --- | --- |
| First-try pass (≥ 60%) | 53% (**misses**) |
| Tries per accepted seed (≤ 2.0) | 1.28 (clears) |
| Filipino in band within two tries (≥ 80%) | 87% (clears) |
| Rejected as unnatural, each language (≤ 15%) | EN 3%, FIL 5% (clears) |
| Pairs equivalent (≥ 85%) | 64% (**misses**) |
| Seeds / accepted / rated | 55 / 39 / 39 |

## Decision the rule gives

glm-5.2 misses a bar: revise the Stage A and B prompts once (new _v2 files), rerun on 20 new seeds, and the team decides.

People confirm it in the run report; the code only applies the rule.

## Band hits by target band (cut-off check, P2.4a step 4)

Keep 0.10 and 0.30 if each writer hits every band within two tries and no band is nearly empty.

| Writer | Target band | Seeds checked | In band within two tries | Share |
| --- | --- | --- | --- | --- |
| glm-5.2 | low | 19 | 18 | 95% |
| glm-5.2 | mid | 19 | 15 | 79% |
| glm-5.2 | high | 17 | 15 | 88% |

## How lenient each writer is with its own seeds

Not measured: glm-5.2 is the only writer, so there is no other writer's vote to compare its own with.
