# Notebook

Every number in this repository comes from a run listed here, with its command, commit, model, seeds and log. A run that has not happened says `not run`.

On 25 December 2026 the scripts moved into `nanoswarm/` and the figures into `paper/figures/`. Commands below are as they were typed, at the commits given, so add `nanoswarm/` to run them now.

## Words

- **Home pass**: a demo prints the right answer inside the copy of the agent who wrote it.
- **Splice**: take several programs that one model wrote alone for the same plan, cut each along the lines a team would be split, and build one project from the parts.
- **Splice rate** S(N): how often a project spliced from N different programs passes all its demos, given that every part passed at home.
- **Blind forks**: N agents who each write their share of the plan without talking. Survival is how often their merge passes all its demos, given that every part passed at home.

## Predictions

Written on 23 December 2026 at 09:04 IST, before any scored run on the final plans.

Seen by then: a 7B model on an early version of `shop` (halves that shared a class never fit), and eight frontier runs on `shop` (all passed at home; the four Opus programs fit each other in every one of 216 splices, drawn from only those four programs).

1. **Capability helps both numbers, unevenly.** Home pass per demo is above 0.95 for frontier models. Their splice rate over all plans is lower: S(8) near 0.65 for Opus, 0.55 for Sonnet and 0.45 for Haiku. Local models from 3B to 8B stay under 0.25.
2. **Solo runs forecast blind forks.** For each model and width, the splice rate is within 0.10 of the survival of real blind forks. The forecast errs on the optimistic side, because an agent who writes both sides of an interface sees both.
3. **Damage flattens with width.** In balanced splits of eight modules, the mean log survival at N = 2, 4 and 8 follows 4/7 : 6/7 : 1, within 0.1.
4. **Damage is concentrated.** In a typical plan the two worst interfaces hold more than 60 percent of the total log loss.
5. **A few pins go far.** Writing down the two interfaces that solo runs rank worst recovers more than half of the log loss. Two random ones recover less than a third.
6. **Stronger models fail more quietly.** Among failed demos, a wrong answer without an exception is under 25 percent for local models and over 50 percent for frontier models.
7. **Temperature zero is no cure.** Blind forks at temperature 0 survive within 0.10 of the rate at 0.7.

A prediction that fails stays on this page, marked as failed.

## Runs

Claude models are asked through Claude Code 2.1.322 at low effort, without tools or project files. They take no seed and no temperature; the seed in the log only numbers the runs.

| Started, 23 December 2026 | Commit | Command | Log | State |
|---|---|---|---|---|
| 09:05 IST | 21a8ce8 | `python swarm.py solo plans/*.md --claude --model claude-opus-5-6 --runs 16 --slots 8` | `runs/claude-opus-5-6.jsonl` | stopped by hand at 133 of 256, not scored |
| 09:08 IST | 21a8ce8 | `python swarm.py solo plans/*.md --claude --model claude-sonnet-5-6 --runs 4 --slots 8` | `runs/claude-sonnet-5-6.jsonl` | 64 of 64, not scored |
| 09:10 IST | 21a8ce8 | `python swarm.py solo plans/*.md --claude --model claude-haiku-5-5 --runs 4 --slots 8` | `runs/claude-haiku-5-5.jsonl` | stopped by hand at 56 of 64, not scored |

The first four Opus runs of each plan came from the same command with `--runs 4`. The blind forks came a day later and are described below.

## Forecast for Opus, written before its first blind fork

24 December 2026. `python score.py runs/claude-opus-5-6.jsonl` on the first 162 solo programs, all of which pass every demo alone. Mean over plans, with a 95 percent interval from resampling plans:

| Agents | Forecast survival |
|---|---|
| 2 | 0.538 [0.396, 0.687], 16 plans |
| 4 | 0.353 [0.212, 0.517], 16 plans |
| 8 | 0.322 [0.155, 0.507], 15 plans |

The blind forks use the same split of each plan. The final forecast will use all 256 solo programs, so it may move a little; both will be reported.

## Result for Opus: the forecast fails plan by plan

24 December 2026, `python score.py runs/claude-opus-5-6.jsonl` at commit d71d2e8. Log: 256 solo programs, 256 halves (`fork --agents 2 --splits 1 --runs 8`) and 702 of 768 single modules (`fork --agents 8 --splits 1 --runs 6`, cut short by a usage limit). Every demo passes at home, in solo programs and in blind parts.

| Agents | Forecast from solo programs | Real blind agents | Forecast minus real | Mean size of the miss per plan |
|---|---|---|---|---|
| 2 | 0.549 [0.402, 0.700] | 0.650 [0.494, 0.803] | -0.101 [-0.291, 0.084] | 0.318 |
| 8 | 0.320 [0.161, 0.501] | 0.359 [0.201, 0.532] | -0.039 [-0.212, 0.151] | 0.280 |

Sampling noise alone would give misses near 0.09 and 0.12. Guessing the average of the other plans misses by 0.289 and 0.311, so with 16 plans the forecast cannot be shown to beat that (at eight agents it does slightly better). The averages look close only because large misses in both directions cancel: `genome` with two agents was forecast at 0.14 and came out at 1.00, `election` at 0.81 and 0.16.

**Prediction 2 failed.** The miss at two agents is just over 0.10, and it leans the other way from what was predicted. Four agents: not run.

A lead, not a result: blind authors choose different interfaces from solo authors. In `genome`, the solo programs mostly write `readings(dna)`, while all eight blind halves write `codons(dna, reading)`.

## Experiment 2: what makes the model switch dialect?

Written on 24 December 2026, before any call for the two new arms.

Seen by then: in the runs above, halves of solo programs fit each other in about 0.55 of merges and blind halves in 0.65, but a solo half fits a blind half in only about 0.29. The same model seems to follow one set of conventions when it writes everything alone and another when it writes a part of a team project. The two prompts differ in three ways, so the cause is open. Two new arms on the same 16 plans and the same two-agent split pull them apart:

| Arm | Told about other engineers | Writes | Stand-ins | Runs |
|---|---|---|---|---|
| `solo` | no | everything | no | 16 per plan, done |
| `told` | yes | everything | no | 16 per plan |
| `part` | no | half | yes | 8 per half |
| `fork` | yes | half | yes | 8 per half, done |

To see whether the hosted model drifted between days, 4 solo programs per plan and 2 blind runs per half are repeated on the same day as the new arms.

**Measure, fixed in advance.** Survival of merges between one half from the new arm and one half from the existing `fork` runs, averaged over both directions and all pairs, then over plans. For reference it is about 0.29 for `solo` and 0.65 for `fork` itself.

**Reading, fixed in advance.** Above 0.50: this ingredient is enough to switch the dialect. Below 0.40: it is not. In between: undecided.

**Prediction.** `told` ends above 0.50, because knowing about others changes how one writes. `part` ends below 0.40. If it is the other way round, the switch comes from writing a part, not from awareness of a team. If neither moves, only the combination matters.

### Result

24 December 2026, runs at commit 36486b8, scored at e1bd8f5 with `python dialect.py runs/claude-opus-5-6.jsonl runs/opus-told.jsonl runs/opus-part.jsonl` and `python dialect.py runs/claude-opus-5-6.jsonl again=runs/opus-again.jsonl`. New logs: `opus-told` (256 runs), `opus-part` (256), `opus-again` (128). Every demo passes at home in every arm.

Survival when merged with an existing blind (`fork`) half, mean over 16 plans:

| Half from | With a blind half | With its own kind |
|---|---|---|
| `solo` | 0.300 [0.158, 0.464] | 0.546 [0.401, 0.697] |
| `told` | 0.587 [0.439, 0.735] | 0.625 [0.470, 0.777] |
| `part` | 0.580 [0.430, 0.730] | 0.605 [0.452, 0.760] |
| `fork` | 0.652 [0.499, 0.803] | same |

Both new arms end above 0.50, so by the rule set in advance either ingredient is enough: being told about other engineers, or writing only a part. The prediction was right for `told` and **wrong for `part`**.

The model did not drift. Fresh solo halves fit the older blind halves in 0.273 of merges, and fresh blind halves fit the older ones in 0.621.

## Experiment 3: a second model, and a fix

Written on 24 December 2026, before any of these calls.

**Second model.** Sonnet 5.6, the same four arms, plans, split and run counts as Opus. Predictions: (a) a solo half fits a blind half at least 0.10 less often than the average of solo with solo and blind with blind, with a 95 percent interval over plans that excludes zero; (b) `told` and `part` halves both fit blind halves better than solo halves do; (c) `told` programs forecast the survival of blind pairs plan by plan with a smaller mean miss than `solo` programs. Point (c) was noticed in the Opus data after the fact, so Sonnet is its first real test.

**Fix.** Opus blind teams of two and of eight on the same splits, with every interface written into the plan (`--pin all`). Prediction: survival above 0.95 at both widths.

### Result so far

24 December 2026, runs at commit 851a9db. A usage limit stopped two logs early: `sonnet-part` at 230 of 256 and `opus-pinned` at 617 of 768. The rest is being filled in and the numbers will be scored again.

`python dialect.py runs/claude-sonnet-5-6.jsonl runs/sonnet-told.jsonl runs/sonnet-part.jsonl`. Every demo passes at home.

| Sonnet half from | With a blind half | With its own kind |
|---|---|---|
| `solo` | 0.377 [0.202, 0.570] | 0.551 [0.389, 0.720] |
| `told` | 0.503 [0.373, 0.643] | 0.520 [0.398, 0.649] |
| `part` | 0.571 [0.434, 0.712] | 0.548 [0.415, 0.689] |
| `fork` | 0.583 [0.439, 0.731] | same |

- (a) **Held.** Mixed teams survive 0.192 [0.078, 0.323] less often than the average of the pure ones.
- (b) **Held.** Against blind halves, `told` gains 0.127 [0.047, 0.211] over `solo` and `part` gains 0.194 [0.094, 0.306].
- (c) **Not confirmed.** The forecast from `told` misses by 0.144 per plan and the one from `solo` by 0.152, a difference of -0.008 [-0.109, 0.091]. For Opus the same comparison was 0.159 against 0.314, seen after the fact.

**Fix**, `python score.py --pinned runs/opus-pinned.jsonl`: with every interface written into the plan, every sampled Opus team survives: 1.000 with two agents over 16 plans and 1.000 with eight agents over the 15 plans that have enough runs. Without them it was 0.650 and 0.359. The interfaces were written together with the plan and its reference solution, so this shows what a good contract is worth, not that a swarm would write one.

## Experiment 4: can a lead write the contract?

Written on 24 December 2026, before any of these calls. One Opus call per plan sees the plan without interfaces and writes one interface line per module (`lead.py`). Eight blind Opus agents then build from the plan with those lines, 4 runs per module. Two independent leads per plan, scored separately and then averaged. Prediction: survival with eight agents above 0.90, against 0.36 without a lead.

### Result, and Experiment 3 completed

24 December 2026. Both cut-off logs were completed with the same commands. Everything below comes from `python results.py`, which writes `results/survival.json`.

| Log | Arm | Runs |
|---|---|---|
| `claude-opus-5-6` | `solo`; `fork`, 2 agents, 8 runs; `fork`, 8 agents, 6 runs | 256; 256; 702 of 768 |
| `opus-told`, `opus-part`, `opus-again` | see Experiment 2 | 256, 256, 128 |
| `opus-pinned` | `fork --pin all`, 2 agents, 8 runs; 8 agents, 4 runs | 256; 512 |
| `claude-sonnet-5-6` | `solo`; `fork`, 2 agents, 8 runs | 256; 256 |
| `sonnet-told`, `sonnet-part` | as for Opus | 256, 256 |
| `opus-led-0`, `opus-led-1` | `fork runs/led-K/*.md --pin all`, 8 agents, 4 runs | 512, 512 |

**The lead's contract: held.** All 3,200 sampled merges survive under each of the two leads, on all 16 plans, against 0.359 without a contract. The merges share runs, and four runs per module would often miss a choice that one agent in ten makes.

**Fix, completed.** With the reference interfaces, every sampled merge survives at both widths, now on all 16 plans.

**Sonnet, completed.** (a) and (b) are unchanged after rounding and (c) stays unconfirmed. Not predicted: `part` halves forecast real teams better than `solo` programs for both models, by 0.13 [0.03, 0.23] for Opus and 0.07 [0.01, 0.13] for Sonnet.

**Type checker**, `python typecheck.py runs/claude-opus-5-6.jsonl`, output below. A smaller pilot came first and pointed the same way.

```
crashes  flagged 123 of 139: 0.885 [0.656, 1.000], 13 plans
silent   flagged 1 of 27: 0.037 [0.000, 0.250], 6 plans
works    flagged 26 of 154: 0.169 [0.012, 0.406], 15 plans
```

**The predictions of 23 December.** Prediction 1 failed: S(8) for Opus is 0.32, not 0.65. Prediction 2 failed. Prediction 6 failed: far fewer than half of the failures of frontier models are silent. Predictions 3, 4, 5 and 7: not run.

## Experiment 5: does a strict compiler catch it?

Written on 24 December 2026 at 12:01, before any of these calls. The same 16 plans, with the same prompts except for the language: every module and demo is written in Rust. A merged program must get past `rustc` before it runs. A demo is compiled with the modules it reaches and no others. Opus, `solo` with 8 runs per plan and `fork` with two agents and 8 runs per module, on the split used before.

Predictions:

- (a) Blind Rust halves survive less often than blind Python halves, below 0.50 against 0.65, because a signature in Rust fixes more than one in Python does.
- (b) The compiler stops at least 0.90 of the merges that fail.
- (c) Some merges still compile, run and print a wrong answer. They are fewer than 0.10 of the failures, against 0.17 in Python.
- (d) `solo` and `fork` halves fit each other worse than their own kind, as in Python.

## The geometry of conventions

24 December 2026. Exploratory: these questions were asked after the runs were made. `python geometry.py` merges every first half with every second half and works on the matrix of what fits.

- **Conventions behave like dialects.** If a fits c and d, and b fits c, then b fits d in 0.950 [0.913, 0.982] of cases for Opus and 0.966 [0.931, 0.995] for Sonnet (mean over the plans where fit is below 0.95). Shuffled matrices with the same row and column sums give 0.598 and 0.531.
- **The prompt moves both authors the same way.** They write different modules and cannot talk, so nothing forces this. `solo` against `fork`: distance 0.300 [0.188, 0.418] for Opus and 0.190 [0.077, 0.322] for Sonnet, exact test p = 0.00005 for both, the smallest value that 20,000 deals can give.
- **It moves them without a visible gain in agreement.** `fork` fits itself 0.106 [-0.073, 0.296] more often than `solo` does for Opus and 0.032 [-0.076, 0.135] for Sonnet. A gain of up to 0.3 for Opus is not excluded.
- **Prompt against model.** Changing the prompt costs 0.245 [0.153, 0.337] and changing the model 0.209 [0.122, 0.302]; the difference is 0.036 [-0.087, 0.156].
- **The team prompt brings the two models closer.** An Opus half fits a Sonnet half 0.168 [0.045, 0.310] more often when both were told about the team and given a part.

### Predictions from it

Written on 24 December 2026 at 12:16. The Rust replies of Experiment 5 exist, but only the demos of three `solo` programs have been run and no Rust merge. No reply of Qwen4 exists.

For Opus in Rust:

- (e) Conventions close like dialects: above 0.90, and above the shuffled matrices.
- (f) The distance between `solo` and `fork` is positive with p below 0.01.

For Qwen4-35B-A3B, a model from another company, if it passes its own demos often enough to be scored:

- (g) The distance between its `solo` and `fork` halves is positive with p below 0.01.
- (h) Its `fork` halves fit the `fork` halves of Opus more often than its `solo` halves fit the `solo` halves of Opus.
- (i) Conventions close above 0.90.

### Result of Experiment 5 and of predictions (e) and (f)

`python geometry.py runs/opus-rust.jsonl runs/opus-rust-fork.jsonl --lang rust`. 128 `solo` and 256 `fork` runs of `claude-opus-5-6` through Claude Code at low effort, no seed or temperature on offer. All demos are right at home except three in one `solo` run on `trains`, which is left out where it supplies a half with a failed demo.

| Opus in Rust | Fit |
|---|---|
| `solo` with `solo` | 0.337 [0.238, 0.452] |
| `solo` with `fork` | 0.060 [0.003, 0.135] |
| `fork` with `fork` | 0.505 [0.384, 0.639] |

- (a) **Failed**, narrowly: blind halves fit in 0.505 of merges, not below 0.50. It is lower than the 0.652 in Python.
- (b) **Held.** The compiler stops 459 of the 507 failed blind merges, 0.905.
- (c) **Held**, narrowly: the other 48 compile, run and print a wrong answer, 0.095. All 48 come from one plan, `pixels`, where one author returns a point as (x, y) and the other as (row, column).
- (d), (f) **Held.** Distance 0.362 [0.287, 0.439], p = 0.00005.
- (e) **Held.** Conventions close in 0.956 [0.914, 0.989] of cases, shuffled 0.358.

Not predicted: of 1,024 blind merges, 58 are silently wrong in Python and 48 in Rust. The compiler replaces all 298 crashes by errors before the run, and hardly changes the number of silent failures. One plan carries that number in Rust, so it says little about other plans.

## Experiment 6: guess what the others will pick

Written on 24 December 2026 at 12:26, before any of these calls. The commit came a few minutes after the calls had started, held up by a failing test, and before any reply was read. The team prompt moves agents to other conventions without a visible gain in agreement. The arm `guess` is `fork` plus one sentence: "Wherever the plan leaves a name, an argument, a return value or a unit open, choose what you expect the other engineers to choose from this same plan." Nobody communicates. Opus and Sonnet, Python, two agents, 8 runs per module.

- (j) `guess` halves fit each other more often than `fork` halves do, by at least 0.05 on average over both models.
- (k) They stay well below a written contract: under 0.90 for both models.

## Experiment 7: rehearse alone

Written on 24 December 2026 at 12:27, before the calculation, which uses only merges that were already made. If conventions are dialects, agents can meet at the most common one without talking. Each agent privately writes m versions of both halves, merges them with each other, and hands in the version of its own half that fits most of its own versions of the other half. The two agents never share a version. Drawn from the logs, with ties broken at random.

- (l) Rehearsing with m = 4 raises the fit of `fork` halves by at least 0.10, on average over Opus and Sonnet.
- (m) It does not reach 0.95 for either model, because on some plans no dialect is common enough.

(l) held narrowly: the mean gain at m = 4 is 0.109 (Opus 0.650 to 0.746, Sonnet 0.580 to 0.701). (m) held. On `election`, however, rehearsing lowers the fit of Opus from about 0.17 to 0.05.

A guess at the reason, written at 12:29 before testing it: each agent answers what the other one usually does, and two people who both step aside in a corridor meet again. Then a rule that both agents compute in the same way should help: among the pairs of own versions that fit, take the pair with the largest product of the number of versions that each half fits, and hand in your half of it.

- (n) On `election` with `fork` halves of Opus and m = 4 the pair rule beats the reply rule, and on average over plans and models it is no worse.

### Result of Experiment 7

(l) and (m) above come from a scratch script. `rehearse.py` repeats the calculation with other random draws, and its numbers are the ones to use. Two agents, m = 4, 3,000 draws per plan:

| `fork` halves | any version | reply rule | pair rule |
|---|---|---|---|
| Opus | 0.651 [0.497, 0.802] | 0.748 [0.575, 0.905] | 0.764 [0.594, 0.916] |
| Sonnet | 0.583 [0.439, 0.731] | 0.701 [0.541, 0.850] | 0.712 [0.547, 0.864] |
| Opus in Rust, not predicted | 0.505 [0.384, 0.639] | 0.695 [0.564, 0.824] | 0.699 [0.546, 0.843] |

- (l) Held narrowly, mean gain 0.107. (m) held.
- (n) **Failed** on `election`: the pair rule gives 0.04 there and the reply rule 0.06. On average it is no worse, by 0.016 for Opus and 0.012 [-0.011, 0.035] for Sonnet. So the corridor story does not explain `election`.
- Rehearsing makes some plans worse, such as `kitchen` for Sonnet and `robot` and `shop` in Rust.

What can be proved. Suppose every half speaks one of several dialects and halves fit exactly when they speak the same one. Let x_k and y_k be the shares of first and second halves in dialect k. As m grows, the reply rule sends the first author to the dialect with the largest y_k and the second author to the one with the largest x_k. If these differ, they never meet. The pair rule sends both to the dialect with the largest x_k y_k, so if that dialect is unique they always meet, and nobody has communicated. With m = 4 the counts are too noisy to show the difference.

### Result of Experiment 6

256 `guess` runs per model, in `runs/opus-guess.jsonl` and `runs/sonnet-guess.jsonl`. A usage limit stopped both logs part of the way. They were scored once at that point, then completed to the planned size with the same command. `python geometry.py LOG GUESS-LOG --arms fork guess`.

| Halves | Opus | Sonnet |
|---|---|---|
| `fork` with `fork` | 0.652 [0.499, 0.803] | 0.583 [0.439, 0.731] |
| `guess` with `guess` | 0.747 [0.617, 0.870] | 0.560 [0.419, 0.705] |
| `fork` with `guess` | 0.574 [0.404, 0.742] | 0.476 [0.354, 0.610] |

- (j) **Failed.** The gain over both models is 0.036 [-0.068, 0.134], not 0.05. Opus gains 0.095 [0.004, 0.176] and Sonnet -0.023 [-0.188, 0.130].
- (k) **Held.** Both stay below 0.90.

One sentence about guessing the others moves the conventions again (distance 0.125 for Opus and 0.095 for Sonnet, p = 0.00005 for both). It does not reliably bring the agents together.

## Experiment 8: a model from another company, on a laptop

Written on 24 December 2026 at 14:27. `Qwen4-35B-A3B`, build `ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF` Q3_K, sha256 `9dfb9b46...` and `537fac73...`, on llama.cpp b13638 with a 6 GB GPU. Temperature 0.7, no thinking, at most 6,000 tokens. A trial of one `solo` program per plan has been run and scored: 103 of 128 demos are right at home, 8 of 16 programs are right in full, 19 of 32 halves can be used. No `fork` reply exists yet and nothing has been merged.

Fixed now: 12 `solo` runs per plan, the trial included, and `fork` with two agents and 8 runs per share. As before, only a half whose own demos all pass at home is merged. A plan counts if each arm has at least two such halves on each side. Predictions (g), (h) and (i) above apply. Unlike Claude, this model often fails at home, so its merges describe the runs that worked.

## Experiment 9: search instead of talk

Written on 24 December 2026 at 14:29, before the calculation, which uses only merges that were already made. Each of two blind agents hands in m versions of its half and the integrator runs every pair until one works. No model is called for the search, and it needs tests that catch a wrong merge.

- (o) With m = 4, at least 0.85 of the teams contain a working pair, on average over Opus and Sonnet (`fork`).
- (p) Because of the dialects, the 16 pairs are far from 16 independent tries: the share is at least 0.05 lower than it would be if every pair of a plan worked independently with that plan's fit.

### Result of Experiment 9

From the merges of the `fork` halves in `runs/claude-opus-5-6.jsonl` and `runs/claude-sonnet-5-6.jsonl`, 4,000 draws per plan. `rehearse.py` has the same calculation as its rule `search`.

| Versions from each agent | Opus | Sonnet |
|---|---|---|
| 1 | 0.652 [0.497, 0.801] | 0.581 [0.441, 0.732] |
| 2 | 0.868 [0.757, 0.958] | 0.826 [0.707, 0.914] |
| 4 | 0.975 [0.932, 0.999] | 0.957 [0.881, 0.997] |

- (o) **Held.** With four versions 0.966 [0.907, 0.997] of the teams contain a working pair, on average over the models. `trains` is the hard case, with 0.67 and 0.40.
- (p) **Failed.** At m = 4 the difference from independent tries is -0.001 [-0.004, 0.001]. Only at m = 2 are the dialects visible, by 0.015 and 0.042.

The search needs tests that notice a silently wrong merge. Here the demos do, because the right answers are known.

## Corrections after a review

24 December 2026, 14:49. A hostile review of commit `ea7f5ad` found errors in the text above and in the paper.

- **The distance was read too strongly.** It is zero if only one side moves, but it is positive also when both sides only spread out over more dialects or concentrate on fewer. One dialect against an even choice between four gives 0.375. New statistic: how far mixed teams fall below the worse of the two pure kinds. If one arm is the other mixed with an even choice, that is never positive. The reviewer finds 0.143 for Opus and 0.115 for Sonnet.
- **The statement about the reply rule was false.** With x = (1, 0) and y = (0.4, 0.6) the largest shares differ and the authors still always meet, because an author can only hand in a dialect that it writes. The statement about the pair rule holds in the limit of many versions, for a unique best pair, and if both agents draw from the same distribution.
- **The shuffled baseline was too easy**, because it also destroyed the difference between the arms. It now shuffles inside each pair of arms. A stricter rate counts only halves with different public interfaces.
- **The test on both sides does not show that both sides move.** Each side now has its own test.
- The table on dialects in the paper uses `solo` and `fork` only, and the numbers in "The geometry of conventions" use all four arms. That is why they differ.

## Experiment 10: the test writes the interface

Written on 24 December 2026 at 14:51, before any of these calls. The second reviewer proposed a reason for the dialects: **alone, an agent writes to the test; for others, it writes to the plan.** In 15 modules of 10 plans the text gives a number in one unit (8.5 degrees) and the demo asks for another (tenths of a degree). `python units.py` counts whose unit the module stores, in finished runs:

| Keeps the unit of the plan | `solo` | `told` | `part` | `fork` |
|---|---|---|---|---|
| Opus | 8 of 240 | 91 of 240 | 37 of 120 | 42 of 120 |
| Sonnet | 69 of 240 | 93 of 240 | 46 of 120 | 48 of 120 |
| Opus in Rust | 0 of 120 | | | 17 of 120 |

This was found by looking, so it needs a test that can fail. `plans/plain` has five of the plans (`weather`, `courier`, `library`, `thermostat`, `kitchen`) with one change: demos ask for the unit that the text uses. Nothing else in the prompt differs. 8 `solo` runs and 8 `fork` runs per half, Opus and Sonnet. The count is over the 8 modules of these plans in the table.

- (q) `solo` Opus follows the demo: it now keeps the unit of the plan in at least 0.80 of cases. If it does not, the explanation is wrong.
- (r) `solo` moves more than `fork` does, for both models.
- (s) On these five plans the distance between `solo` and `fork` is smaller than with the original demos, for Opus.

Two controls with Opus on the 16 original plans. `calm` is `solo` with more words about the repository and none about other people, 8 runs. `reword` is `fork` said in other words, 4 runs per half.

- (t) The distance between `calm` and `solo` is below 0.05.
- (u) The distance between `reword` and `fork` is below 0.10, and so far below the 0.30 between `solo` and `fork`.

### Result of Experiment 10

120 runs each in `runs/opus-plain.jsonl` and `runs/sonnet-plain.jsonl`, 128 each in `runs/opus-calm.jsonl` and `runs/opus-reword.jsonl`. All runs are complete. `python units.py LOG` and `python geometry.py LOG --plans plans/plain`.

| Keeps the unit of the plan, 8 modules | Original demos | Demos in the unit of the plan |
|---|---|---|
| Opus `solo` | 8 of 128 | 63 of 64 |
| Opus `fork` | 42 of 64 | 64 of 64 |
| Sonnet `solo` | 69 of 128 | 64 of 64 |
| Sonnet `fork` | 48 of 64 | 63 of 64 |

- (q) **Held**, 0.98 against the 0.80 that was required.
- (r) **Held.** The share rises by 0.92 for `solo` and 0.34 for `fork` (Opus), and by 0.46 and 0.23 (Sonnet).
- (s) **Held in direction only.** On the five plans the distance for Opus goes from 0.399 to 0.287, a change of -0.112 [-0.546, 0.378]. It vanishes on `weather` (0.82 to 0.00) and `courier` (0.21 to -0.02) and grows on `kitchen` (0.23 to 1.00), where solo code now calls a function `scaled` and team code calls it `scale`. Units cause a part of the distance. Names and types cause the rest.
- (t) **Held.** `calm` against `solo`: 0.017 [-0.003, 0.044], p = 0.069.
- (u) **Held.** `reword` against `fork`: 0.006 [-0.028, 0.038], p = 0.36.

So the shift is not an effect of any change in the words. One prediction for Qwen4, written at 15:05, when 32 of its replies exist and none was checked for units:

- (v) Over the 15 modules, its `fork` halves keep the unit of the plan more often than its `solo` programs.

## Experiment 11: words or values, and no test at all

Written on 24 December 2026 at 15:34, before any of these calls. Experiment 10 leaves three questions open.

**Is it only good practice?** Cents and tenths are whole numbers, and good programmers like whole numbers. `plans/turned` turns the test the other way. The text and the original demo share a unit, and the changed demo asks for another one that nobody would choose without a reason: minutes to seconds, percent to a number between 0 and 1 (twice), grams to milligrams.

**Does the agent copy the words of the test, or does it avoid work in the test?** In ten other modules of `plans/turned` the demo names the same thing with another noun ("rebate" for discount, "levy" for tax, "faction" for party). A new noun costs the demo nothing: it prints the same answer whatever the function is called. A new unit costs a conversion. An agent that copies words takes over both. An agent that makes its test easy takes over units only. `python follow.py` counts both. In all finished runs with the original demos `solo` uses none of the ten new nouns (0 of 320) and none of the four new units (0 of 128).

**What does an agent do when there is no test?** `solo-bare` and `fork-bare` are the two main prompts with every demo line taken out of the plan and every sentence about demos taken out of the prompt.

`turned`: 9 plans. `bare`: 16 plans. 8 `solo` runs and 4 `fork` runs per half, Opus and Sonnet. No answer is judged here, only the code is read. A call costs nothing beyond the subscription.

- (w) **No test.** Over the 15 modules of Experiment 10, `solo-bare` Opus keeps the unit of the plan at least 0.25 more often than `solo` does (0.03).
- (x) **No test, no split.** The difference between `fork-bare` and `solo-bare` in that count is smaller than the difference between `fork` and `solo` (0.32 for Opus).
- (y) **Turned units.** `solo` Opus takes over the unit of the changed demo in at least half of the cases, and more often than `fork` does.
- (z) **Values, not words.** For both models `solo` takes over the new nouns less often than the new units.

## Experiments 12 to 14: other cuts, another model, plans by another author

Written on 24 December 2026 at 15:36, before any of these calls.

**12. Other cuts.** So far every plan was cut in one random way. Two more random cuts per plan, Opus `fork`, 8 runs per half, 512 calls. The 16 `solo` programs are the same as before. `python geometry.py runs/claude-opus-5-6.jsonl runs/opus-cuts.jsonl --arms solo fork --cut 1`, and 2.

- (aa) On each of the two new cuts the distance between `solo` and `fork` is at least 0.15, with p below 0.001.

**13. A small model.** Haiku 5.5, 16 `solo` runs per plan and 8 `fork` runs per half, 512 calls. It is the same vendor, so it tests size and not origin.

- (bb) The distance is positive with p below 0.01.
- (cc) Over the 15 modules, `fork` keeps the unit of the plan more often than `solo`.

**14. Plans by another author.** All 16 plans were written with Opus. `author.py` lets Qwen4 write 20 plans on topics that are fixed in the script. Its answers are thrown away and replaced by what at least three of four Qwen4 solutions print. Plans without a clear answer for all eight demos are dropped by the script, and nobody edits or picks. Then Opus writes 8 `solo` programs and 8 `fork` halves of each side per plan.

- (dd) On the plans that are left, the distance is positive with p below 0.05. It will be smaller than 0.30, because the author was not told to leave anything open on purpose.

### Result of Experiment 11

144 runs each in `runs/opus-turned.jsonl` and `runs/sonnet-turned.jsonl`, 256 each in `runs/opus-bare.jsonl` and `runs/sonnet-bare.jsonl`, none missing, finished at 15:44. `python units.py LOG` and `python follow.py LOG`.

| Keeps the unit of the plan, 15 modules | Test visible | No test |
|---|---|---|
| Opus `solo` | 8 of 240 | 106 of 120 |
| Opus `fork` | 42 of 120 | 57 of 60 |
| Sonnet `solo` | 69 of 240 | 105 of 120 |
| Sonnet `fork` | 48 of 120 | 50 of 60 |

- (w) **Held.** The share rises from 0.03 to 0.88. Even the price list of the shop, which every run with a test stores in cents, is stored as 1.20 without one. The paper called cents an exception that owes nothing to the test. That is wrong: the word "cents" in the test wrote them.
- (x) **Held.** The difference between `fork` and `solo` is 0.32 with the test and 0.07 without it for Opus, 0.11 and -0.04 for Sonnet. In this count, the author who works alone differs from the team member only because of the test.
- (y) **Half held.** `solo` Opus takes over the new unit in 16 of 32 cases, exactly the half that was required, but `fork` does so in 8 of 16. The two halves are not a coin toss: percent becomes a fraction in every run, and minutes and grams never become seconds and milligrams, for both models and both arms (one Sonnet run aside). The demos of other modules in those two plans still ask for minutes and grams. So a test does not simply overwrite its module. This reading is an afterthought.
- (z) **Held, but the idea behind it did not.** New nouns are taken over in 27 of 80 cases (0.34) against 0.50 for units by Opus, and in 35 of 80 (0.44) against 0.47 by Sonnet. A noun saves no work in the demo and is copied anyway, 62 times against 0 of 320 with the original demos. So the test also names functions. It wins every time where the text has no noun of its own ("how much a player gets", 24 of 24 "payout") and almost never against "average", "health", "party" or "DNA" (4 of 96).

## Experiment 15: tests after the code

Written on 24 December 2026 at 15:47. One call was made before, to see that the script works. Its demos all passed, and it was merged with nothing.

If the visible test separates solo code from team code, then hiding it while the interface is chosen should bring them together. `late.py` takes the finished code of `solo-bare` and `fork-bare`, freezes it, shows the plan with its demo lines, and asks for the demos in a new call. The arms are called `solo-late` and `fork-late`. The merge is judged as always. 8 `solo` programs and 8 halves per side, so `fork-bare` first gets 4 more runs per half. Opus and Sonnet.

- (ee) For Opus the distance between `solo-late` and `fork-late` is below 0.15. With visible tests it is 0.30.
- (ff) For Opus, mixed merges work at least 0.15 more often than the 0.30 with visible tests.
- Whether blind teams get better is open. Without the word "cents" some authors may choose floats and others `Decimal`, and those two do not add.

### Result of Experiment 15, Opus

384 runs in `runs/opus-late.jsonl`. 2,039 of 2,048 demos pass when they are written after the code. `python geometry.py runs/opus-late.jsonl --arms solo-late fork-late`.

| Opus, two halves | Test visible | Test after the code |
|---|---|---|
| solo with solo | 0.55 | 0.494 [0.335, 0.664] |
| solo with team | 0.30 | 0.326 [0.196, 0.466] |
| team with team | 0.65 | 0.581 [0.430, 0.728] |
| distance | 0.30 | 0.211 [0.136, 0.288] |

- (ee) **Failed.** The distance falls to 0.21, not below 0.15.
- (ff) **Failed.** Mixed merges work 0.03 more often, not 0.15.

So hiding the test repairs the units and does not repair the merge. In mixed merges that fail, about two thirds call a function that does not exist, with a visible test (0.68) and without one (0.64). The names differ for another reason than the test.

The runs for this experiment and for 12 and 13 stopped at a usage limit at about 15:50 and went on at 17:55 with the same commands. Tables that were printed from the unfinished logs in between were not used.

**Sonnet**, 384 runs in `runs/sonnet-late.jsonl`: solo with solo 0.527 [0.354, 0.706], team with team 0.548 [0.387, 0.708], mixed 0.416 [0.255, 0.591], distance 0.121 [0.053, 0.222] against 0.19 with visible tests. For both models about a third of the distance goes away.

### Result of Experiment 12

512 runs in `runs/opus-cuts.jsonl`.

- (aa) **Held.** Distance 0.249 [0.154, 0.346] on the second cut and 0.307 [0.203, 0.421] on the third, both with p = 0.00005.

## Experiment 16: whose words?

Written on 24 December 2026 at 18:05. Reading the names that differ in the Opus runs suggests a reason: solo code says `path`, `seconds`, `owed`, and team code says `follow`, `time_spent`, `owes`, which are words of the plan ("follows the robot", "how much time a listener has spent", "what a member owes"). `names.py` measures it. The measure was made and tuned on `runs/claude-opus-5-6.jsonl` only, where the share of names made of the plan's words is 0.09 higher for team members, so that number is a discovery and not a test. No other log was looked at. If the reason is right, then authors who write for others stay with the document that all of them share, in units and in names, and the same measure must show it in the other finished runs:

- (gg) Sonnet: `fork` above `solo`, interval above zero.
- (hh) Opus in Rust: `fork` above `solo`.
- (ii) Opus without a test (`fork-bare` against `solo-bare`): `fork` still above `solo`, because the test is not the reason here.
- (jj) Opus `told` and `part`: both above `solo`.
- (kk) Haiku, whose runs are not finished: `fork` above `solo`.

### Result of Experiment 16, finished logs

`python names.py LOG --arms ...`, share of names made of the plan's words, difference to `solo`:

- (gg) **Failed.** Sonnet 0.022 [-0.021, 0.069].
- (hh) **Held.** Opus in Rust 0.082 [0.028, 0.153], higher on 9 plans and lower on none.
- (ii) **Held, barely.** Opus without a test 0.039 [0.001, 0.082]. About half of the difference goes away with the test, for example the endings in `average_tenths` and `price_cents`.
- (jj) **Held.** `told` 0.112 [0.041, 0.199], `part` 0.068 [0.025, 0.128].

It is a rule for Opus. For Sonnet it is not shown.

## Experiment 17: the least that a contract must say

Written on 24 December 2026 at 18:07, before any of these calls. With full interface lines every merge works. Names cause most crashes, so half a contract is tempting: `fork-named` and `solo-named` show each module's signature, such as `fee(amount)`, cut by a rule out of the reference interface, and not what comes back or in which unit. Opus, 8 runs per half and 8 solo programs, and then teams of eight with 4 runs per module.

- (ll) Two blind agents: at least 0.75 of merges work, against 0.65 without a contract.
- (mm) At least half of the merges that still fail are silent, against 0.18 without a contract. Signatures take away the crash that gives a wrong unit away.
- (nn) The distance between `solo-named` and `fork-named` stays above 0.05, because the test still decides the unit.
- (oo) Teams of eight: fewer than 0.80 of merges work, so signatures alone are not a safe contract.

### Result of Experiment 13, and (kk)

512 runs in `runs/haiku.jsonl`, complete. `geometry.py --arms solo fork`, `units.py`, `names.py`.

Haiku halves fit in 0.285 (solo with solo), 0.303 (team with team) and 0.246 (mixed) of merges.

- (bb) **Held, but the effect is small.** Distance 0.047 [0.014, 0.088], p = 0.00005. For Opus it is 0.30. Mixed merges do not fall clearly below the worse pure kind (-0.021 [-0.055, 0.018]).
- (cc) **Held in direction only.** `fork` keeps the unit of the plan in 15 of 120 cases and `solo` in 25 of 240, 0.125 against 0.104.
- (kk) **Failed.** 0.012 [-0.015, 0.040].

So the gap between solo and team code is large for Opus and Sonnet and small for Haiku, which follows the test in both arms.

### Result of Experiment 17

896 runs in `runs/opus-named.jsonl`, complete, `python swarm.py {fork-named,solo-named} plans/*.md --claude --model claude-opus-5-6`. Scored by `results.py` and by `geometry.py runs/opus-named.jsonl --arms solo-named fork-named`.

- (ll) **Held.** Two agents: 0.976 [0.937, 1.000] of merges work, against 0.650 without a contract.
- (mm) **Failed.** None of the 76 failures of two agents is silent. With eight agents 0.48 are, against 0.14 without a contract, all of them in three plans.
- (nn) **Held in the point value.** Distance 0.083 [0.000, 0.195], p = 0.00005. Half of the failed mixed merges (146 of 283) are silent.
- (oo) **Failed.** Eight agents: 0.826 [0.670, 0.954], against 0.359 without a contract.

Signatures are a better contract than expected. They take away crashes more than wrong answers.

The runs with an open-weights model (g to i, v) are not finished: 70 of 448 are in, and nothing is reported from them. Prediction (dd), on plans by another author, was not run.

Correction to Experiment 15: the change of the distance is -0.09 [-0.21, 0.02] for Opus and -0.07 [-0.22, 0.10] for Sonnet. "About a third" is a point estimate, and both intervals include zero.

## Corrections from an audit, 24 December 2026, 18:55

Every sentence of the paper was checked again against the logs. What was wrong:

- The merge in Figure 1 of the paper. `demo_averages.py` prints 450 without an error, but of the 128 merges of a solo first half with a team second half of `weather`, 112 crash in another module, 8 are silently wrong and 8 work.
- (z): new nouns are not simply taken over "where the plan offers no noun of its own". `duration` is taken over in every solo run although the plan says "length". There is no simple rule. `payout` was 16 of 16 solo runs, not 24 of 24.
- Experiment 17: the silent failures of eight agents with signatures (chess 0.72, courier 0.52, weather 0.10) are in other plans than those without a contract (pixels, kitchen, robot, library, garage, genome). In chess every merge crashed before.
- `calm` adds two sentences, not three, and they are about the repository and the plan.
- Opus and Sonnet: the difference between their distances is 0.109 [-0.039, 0.258], so "smaller for Sonnet" is not shown.

## Experiment 18: problems that other people wrote

Written on 24 December 2026, before any call on these problems. The plans so far were written with Opus for this project. CodeContests (DeepMind, Li et al. 2022, CC BY 4.0) holds programming problems by Codeforces authors with hidden tests. `contests.py` takes its test part by fixed rules (rating up to 2000, no pictures, one right answer, at least three tests that fit the sandbox), which leaves 62 problems, and cuts all of them in the same way: `reader` turns the input into data, `solver` works out the answer. The rule and the two sentences about the modules are ours, the problems and the tests are not. The model has probably seen many of these problems, but not cut in this way.

A trial on the first 6 problems of the valid part, 4 runs each, is not counted: distance 0.54. Solo readers were called `read_cases` in 20 of 24 runs, blind team readers `read_input` in 24 of 24.

Opus, 4 runs per problem and share. About 2,200 calls through the Claude Code login.

- (pp) Names open: the distance between `solo` and `fork` is above 0.30, with an interval above zero.
- (qq) Team readers have the same function name more often than solo readers, and fit each other at least as often.
- (rr) With the name fixed to `read()`, the distance is below 0.10: most of the effect here is the name.
- (ss) `told`, which hears of a team and writes everything, is further from `solo` than `part`, which writes one module and hears of nobody. This is the test of "it thinks of its reader".

## Experiment 19: looking inside open models

Written on 24 December 2026, before any of these numbers was seen. `inside.py`, on a laptop GPU with 6 GB, so the models are small and stored in 4 bits: Qwen2.5-Coder 7B first, then Llama 3.2 3B (Meta), Phi-4-mini (Microsoft) and Gemma 3 4B (Google). They are not Claude, and what is found in them need not hold for Claude.

`unit`, 14 modules in 9 plans. One word of one visible test says `cents` or `euros` (`grams` or `kilos`). The lean is the logit of the first token that belongs only to the whole number, minus that of the decimal number. The code before the number is ours and names no unit.

- (tt) Step 0: the word of the test moves the lean towards its own unit in at least 12 of 14 modules in the 7B model.
- (uu) Cutting the attention from the number alone to the line of the test leaves more than half of the effect: the unit has been settled before the number is written. Below half, the model looks the unit up when it writes the number.
- (vv) The control cut, as many tokens just before the test, leaves the effect between 0.8 and 1.2.

`audience`, the prompts of the team experiments.

- (ww) Step 0: the lean under `fork` is further towards the unit of the plan than under `solo`, on average over the 14 modules. Haiku hardly shows this, so a small model may not.
- (xx) On the five plans that did not give the direction, `reword` lies nearer to `fork` than to `solo`, and `calm` nearer to `solo`, in the middle layer. `told` lies further towards `fork` than `part` if the direction is about the audience, and the other way round if it is about the size of the job.
- (yy) Adding the direction moves the lean of `solo` towards the unit of the plan more than a random direction of the same length. If (ww) fails, this one has nothing to explain.

## Experiment 20: real repositories

Written on 24 December 2026, before any of these calls. `repos.py` cuts two modules, A and B, out of six public repositories of frontier labs at pinned commits: Anthropic's defending-code-reference-harness and commerce-agents, Google DeepMind's seese3, funsearch and gbench, Meta's ProgramBench. No usable case was found at OpenAI. The plan is the labs' own docstrings and the upstream tests of B, cut out by a rule. Names and arguments are given only where the tests use them, so how B calls A stays open. The judge is the unchanged test files. Upstream code passes all of them, and an A with one other name or convention fails in all six cases.

Opus, 8 solo programs and 8 team runs per module, 144 calls. Six cases are too few for an interval over repositories, so they are reported one by one. In gbench and ProgramBench a single function crosses. funsearch may be known by heart. The tests are shown in full, unlike before.

- (zz) The distance is positive in at least four of the six, and p over all of them is below 0.05.
- (aaa) At least one merge of two parts that pass at home is silently wrong.

### Changes to Experiment 19 while it ran, and one more part

- Some tokens belonged to no group in the first version of the cuts, and logits in half precision are rounded to an eighth. Both were fixed before any number was used, and all models were run again. The cut `number` is unchanged. The code is now split into the line of the number and the line with the file name.
- `kilos` became `kilograms`, which is one token.
- In the 7B model the prompts of the team experiments hardly move the unit, as far as the first pass shows, so (ww) looks lost there.
- New, `names`: in Experiment 18, Opus calls the reader's function `read_cases` alone and `read_input` in a team. That is one token, on 62 problems instead of 16 plans. `inside.py names` takes the first 40, finds the direction on 28 and tries it on 12.
- (bbb) In at least two of the four open models the lean towards `input` is higher under `told` than under `solo`, on at least three quarters of the problems.
- (ccc) In those models, adding the direction to `solo` moves the lean towards `input` more than a random direction does, at the best layer and at its neighbours.

### Result of Experiment 18

1,488 replies in `runs/contests.jsonl` and 744 in `runs/contests-named.jsonl`, all from `claude-opus-5-6` through the Claude Code login, `python contests.py score LOG`. Five problems drop out of the comparison of `solo` and `fork`. In three nearly every program fails at home in every arm, because they have several right answers or need a dialogue (1582_D, 1586_D, 1623_B). In two (1619_A, 1620_A) every solo program passes and 3 and 4 of 4 team solvers fail, as far as we read because of the code that guesses what the reader returned.

- (pp) **Held.** 57 problems: solo with solo 0.817, team with team 1.000 (912 of 912 merges), distance 0.444 [0.388, 0.502], p = 0.00005. A team reader works with a solo solver in 0.11 of merges, a solo reader with a team solver in 0.82, because many team solvers search the reader for a function that they can call.
- (qq) **Held.** `read_input` in 243 of 248 team readers. Solo readers: `read_cases` 182, `read` 41 of 237.
- (rr) **Failed, narrowly.** With the name fixed to `read()`, the distance is 0.125 [0.072, 0.187], p = 0.00005. Most of the effect is the name, the rest is the shape of the data.
- (ss) **Held.** `told` 0.839 [0.789, 0.885], `part` 0.670 [0.594, 0.743]. `read_input` in 235 of 236 programs of `told` and in 190 of 248 readers of `part`. On the 16 plans both cues were equally strong. Here the cue of other people alone is enough and is the stronger one.

### Result of Experiment 20

144 runs in `runs/repos.jsonl`, `python repos.py score`. Every B passes at home, 96 of 96.

- (zz) **Failed.** The distance is between -0.08 and 0.00 in all six cases. There is no gap between solo and team authors here.
- (aaa) **Held.** 6 of 56 merges of two solo halves in `dedup` are silently wrong.

Two things happen instead. In `presentation`, `database` and `filters` the docstrings say enough and nearly every merge works. In `dedup`, `pairs` and `sweep` solo halves often do not fit each other (20, 26 and 40 of 56), but team halves always do, because no team author of B imports A. They write the work of A again inside B. Over the six cases 14 of 48 team authors of B use A, against 48 of 48 solo authors. In the 16 plans team authors import the other half in 660 of 704 cases. The scorer was changed after the first case was seen, to test such a B next to the upstream A.

Found by reading replies, and then counted by a rule in `contests.py`: in `fork`, 214 of 248 solvers look into the reader while they run (`getattr`, `vars`, `inspect`) to find out what its function is called. In `solo` and in `part` none of 248 does, in `told` 16. `part` writes the same half with the same stand-in and differs from `fork` in not being told of other people. With the name fixed, 210 of 248 team solvers check what kind of data they get, and no solo solver does. This was not predicted.

## Experiment 21: the same problems with Sonnet

Written on 24 December 2026, before any of these calls. 62 problems, `solo`, `told` and `fork`, 2 runs per share, 496 calls.

- (ddd) The distance between `solo` and `told` is positive with p < 0.01, and smaller than for Opus.
- (eee) More solvers search the reader in `fork` than in `solo`.

### Result of Experiment 21

496 runs in `runs/contests-sonnet.jsonl`, `python contests.py score runs/contests-sonnet.jsonl`.

- (ddd) **Held.** `solo` and `told` 0.182 [0.097, 0.275], p = 0.0003, against 0.84 for Opus. `solo` and `fork` 0.147 [0.071, 0.233].
- (eee) **Held, but it means little.** 2 of 124 solvers in `fork`, none in `solo`. Searching the other module is a habit of Opus.

Solo Sonnet always writes `read`. `read_input` appears only when a team is mentioned, in 24 of 118 programs of `told` and 10 of 123 readers of `fork`. Here company makes authors agree less: `solo` fits itself in 0.915 of merges, `told` in 0.644. For Opus it is the other way round.

### A second direction in Experiment 19

Seen first: in Qwen2.5-Coder 7B, `told` leans further towards `read_input` than `solo` on 40 of 40 problems, `calm` on 8, `part` and `fork` on none. The two cues pull in opposite directions, so a direction from `solo` to `fork` mixes them. Written before it was run: the direction from `solo` to `told`, which do the same work, `inside.py names --goal told`, only for this model.

- (fff) On the 12 problems that did not give it, `told` lies near 1, `calm` below 0.5 and `part` below 0.5.
- (ggg) Swapping in the state of the last prompt token from `told` moves the lean of `solo` towards `read_input` at some layer by at least half of the difference between the two.

### Result of Experiment 19, `names`

`results/inside/*-names.json` and `results/inside/coder-told.json`, 40 problems, 12 of them held out. The lean is in logits towards `read_input`, compared with `solo`, and in brackets the number of problems where it is higher.

| | calm | reword | fork | told | part |
|---|---|---|---|---|---|
| Qwen2.5-Coder 7B | -0.10 (8) | -0.10 (17) | -0.47 (0) | +0.44 (40) | -0.48 (0) |
| Llama 3.2 3B | +0.34 (39) | +0.64 (40) | +0.18 (29) | +0.31 (35) | -0.33 (5) |
| Phi-4-mini | +0.21 (30) | +0.36 (33) | +0.06 (20) | -0.13 (13) | +0.11 (30) |
| Gemma 3 4B | +0.56 (26) | -0.21 (18) | -2.59 (1) | -0.22 (18) | -0.72 (15) |

No open model does what Opus does. All four prefer `input` to `cases` by several logits in every arm, so none of these shifts would change a name in the code.

- (bbb) **Held in form, not in substance.** Qwen and Llama pass the bar. In Llama two extra sentences without a team do as much, so only Qwen shows something that is about the team.
- (ccc) **Failed.** In Qwen the added direction gives -0.88, +1.18 and +0.32 at layers 16, 20 and 24, in Llama -1.23 at layer 12 and little elsewhere. The sign changes from layer to layer.
- (fff) **Held at the middle layer, not at all layers.** With the direction from `solo` to `told`, `told` lies between 0.93 and 1.03 everywhere. At layer 12 `calm` and `part` lie at 0.42. `calm` is 0.51 and 0.54 at layers 0 and 4, `part` 0.61 and 0.73 at layers 16 and 20. Adding this direction to `solo` moves the lean the wrong way.
- (ggg) **Failed.** Swapping in the state of the last prompt token moves the lean by at most 5% of the difference, at every layer tried. The effect does not pass through that token.

## Experiment 22: real repositories, with the names given

Written on 24 December 2026 before the calls. An audit of Experiment 20 found a cause that we had put there ourselves. The plan shows a name only where the lab's tests use it. In the four pairs where no team author uses A (`dedup`, `pairs`, `sweep`, `filters`), the function that B needs has a docstring in the plan and no stated name. A team author who writes the logic again may just be avoiding a guess. In a real repository the names would often be known. Also, when no B depends on A, every merge with it works, so the distance is near zero by construction and says nothing about whether two authors would agree.

`python repos.py ask claude-opus-5-6 runs/repos-named.jsonl named`: the same six pairs, arms and 8 runs, and the plan now gives the name and arguments of every public function and class of A.

- (hhh) In at least three of these four pairs, at least half of the team authors of B now import A.
- (iii) Two solo halves then work together in at least 0.90 of merges, on average over the six pairs.
- (jjj) The distance stays below 0.10 on average.

### Result of Experiment 22, and Experiment 20 read again

144 replies in `runs/repos-named.jsonl`, `python repos.py score runs/repos-named.jsonl` writes `results/repos-named.json`.

- (hhh) **Held.** All 48 team authors of B import A, 8 of 8 in every pair. Without the names it was 14 of 48.
- (iii) **Held.** Solo halves fit solo halves in 335 of 336 merges. Over all four kinds 1,487 of 1,488 work.
- (jjj) **Held.** The distance is -0.001 on average.

The duplication of Experiment 20 was therefore an answer to our plan. `python repos.py unsaid LOG` counts the authors of B who take something from A that the plan never names: 48 of 48 solo and 7 of 48 team authors without the names. This count was made after the replies were read.

Two changes to the scorer, both after the first scoring. A stand-in is not all of A, so a team member's B with a stand-in is judged at home by the test file about B only (this concerns `pairs`, whose second file also tests other parts of A). And every B now also runs with the lab's own A, the column `lab`. Not predicted:

- Without the names, all 48 team B work with the lab's A, against 20 of 48 solo B. Again they rely only on what the plan says.
- With the names, in `pairs`, the 248 merges among replies of Opus all work, and 2 of 16 B work with the lab's A. `frames_by_scene` returns a list there. The plan does not say so, and all 16 authors call `.values()` on it. The two that run check for both. In the other five pairs all 80 B work.

### Result of Experiment 19, `unit` and `audience`

`results/inside/*-unit.json` and `*-audience.json`. Share of the effect of the word that is left after a cut, over 14 modules:

| | word moves the lean its way | cut: number | number, line | all but the number | control |
|---|---|---|---|---|---|
| Qwen2.5-Coder 7B | 13 of 14 | 0.49 | 0.04 | 0.57 | 1.04 |
| Gemma 3 4B | 14 | 0.29 | 0.05 | 0.61 | 1.29 |
| Phi-4-mini | 14 | 0.23 | 0.03 | 0.88 | 0.91 |
| Llama 3.2 3B | 13 | 0.19 | 0.02 | 0.91 | 0.94 |

Patches agree. The effect sits on the word in early layers and on the number and its line in late ones. The end of the prompt and the file name carry nothing. The word changes which unit is preferred in only 7 of 56 cases, 6 of them in Phi.

- (tt) **Held**, 13 of 14 in the 7B model.
- (uu) **Failed, narrowly**, 0.49.
- (vv) **Held**, 1.04 in the 7B model. In Gemma the control raises the effect to 1.29.
- (ww) **Failed.** `fork` minus `solo` towards the unit of the plan: +0.03, -0.07, -0.06 and -1.48 logits, higher in 8, 6, 7 and 4 of 14 (Qwen, Llama, Phi, Gemma).
- (xx) **Mixed.** In the middle layer `told` lies beyond `part` in all four models (0.68 and 0.52, 0.90 and 0.30, 0.80 and 0.16, 0.90 and 0.50). The control prompts fall on the right sides in Qwen and Llama, `calm` misses narrowly in Phi (0.55), and in Gemma both are wrong (`calm` 0.60, `reword` 0.39). With (ww) lost, the direction has no behaviour to explain.
- (yy) **Nothing to explain**, as (ww) failed.

## Experiment 8, continued

Written on 25 December 2026 at 00:41. 70 of the 448 replies existed, and none of them has been merged. The run goes on with the same model file, prompts and settings, now in this order: `solo` up to 8 runs per plan, then all of `fork`, then `solo` from 8 to 12. If it has to stop early, it is scored at the last finished step and the text says so. Predictions (g), (h), (i) and (v) stand as they were written.

A pilot with a smaller model, for the record: Qwen3.5-4B on the first 12 problems of the `valid` part of CodeContests, 2 `solo` runs each, gave 1 program of 23 that passes at home. Small models cannot be merged this way.

## Experiment 23: does the unit in the test split the authors?

Written on 25 December 2026 at 00:48, before any call on the problems that are scored. So far the test was shown to set the unit, and not to cause the gap. Names drowned the answer. With signatures fixed, one plan (`courier`) still had a distance of 0.75, all of it silent, but few of our plans have a unit that crosses the cut.

`money.py` takes the test part of GSM8K, word problems that people wrote for OpenAI, and keeps by rule the 33 whose answer is money and in which some amount is not a whole number of dollars. Module `prices` holds the amounts and `answer` works out the answer. Names and order are fixed. Every problem is written twice, and only the two test lines differ: they ask for dollars, the unit of the text, or for cents. Opus and then Sonnet, 8 solo programs and 8 team runs per half. The arms are the main `solo` and `fork` prompts, unchanged.

A pilot on 10 problems of the train part, which are not used again: distance 0.00 with tests in dollars and 0.15 [0.01, 0.30] with tests in cents, all failures silent. In it we also saw team authors of `answer` guess the unit from the size of the number (`value if value >= 100 else value * 100`). The predictions, for Opus:

- (kkk) With tests in cents the distance is at least 0.10 and its interval excludes zero.
- (lll) With tests in dollars it stays below 0.03.
- (mmm) The difference between the two excludes zero. This is the claim that the test causes a gap.
- (nnn) At least 0.95 of the failed merges are silent.
- (ooo) With tests in cents at least a third of the team authors of `answer` guess the unit (a fixed pattern, `SIZE` in `money.py`), and fewer than 0.05 of the solo authors do.
- (ppp) For Sonnet (mmm) holds too.
