# Writer check: questions v0d (P2.4a, gate G2a)

**The M0 rerun.** This version was planned after `v0b` (`questions plan --after v0b`) with prompt set `v2`, the one prompt revision the rule allows. It is measured on its own 20 seeds only, on the same five bars.

Written by `lexroute questions report --version v0d --by writer` on 2026-11-13T13:22:36Z, from `data/questions_v0d.jsonl` alone. The rule (Design, *How the models are chosen*, MS2) was fixed before any seed was generated. Each writer is measured on its own seeds. This version has one writer, so the LLM checks that count are glm-5.2's own (`--checker own`): no other model checked its seeds.

## The five bars

| Bar | glm-5.2 |
| --- | --- |
| First-try pass (≥ 60%) | 75% (clears) |
| Tries per accepted seed (≤ 2.0) | 1.21 (clears) |
| Filipino in band within two tries (≥ 80%) | 100% (clears) |
| Rejected as unnatural, each language (≤ 15%) | EN 5%, FIL 5% (clears) |
| Pairs equivalent (≥ 85%) | 95% (clears) |
| Seeds / accepted / rated | 20 / 19 / 19 |

For comparison with `v0b` only (not a bar): glm-5.2 pairs equivalent, strict, 95%: a *yes* with a rater's `background only:` note counted as *no* (RG-03).

## Decision the rule gives

rerun of v0b with prompt set v2: glm-5.2 clears all five bars. The team decides (P2.4a step 3); the rule allows no second revision.

People confirm it in the run report; the code only applies the rule.

## Band hits by target band (cut-off check, P2.4a step 4)

Keep 0.10 and 0.30 if each writer hits every band within two tries and no band is nearly empty.

| Writer | Target band | Seeds checked | In band within two tries | Share |
| --- | --- | --- | --- | --- |
| glm-5.2 | low | 7 | 7 | 100% |
| glm-5.2 | mid | 7 | 7 | 100% |
| glm-5.2 | high | 6 | 6 | 100% |

## How lenient each writer is with its own seeds

Not measured: glm-5.2 is the only writer, so there is no other writer's vote to compare its own with.
