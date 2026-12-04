# Cross-Fine-Tune Adapter Transfer

### Testing cross-fine-tune transfer of a Qwen3.8-Flash-Next looped adapter to the Swift fine-tune, evaluated on GPQA Diamond

**Author:** Patryk Gumny  
**Date:** 2026-12-04  
**Status:** Preprint / independent technical report — not peer reviewed  
**Data:** this repository (results, charts and runner; no dataset redistribution)

---

## Abstract

Can a looped adapter trained for one fine-tune be transferred to a different fine-tune of the same model family without retraining, and does it retain its intended effect? This study tested that cross-fine-tune case using the 268 MiB Looped-Qwen3.8-Flash-Next adapter, trained for Qwen3.8-Flash-Next and applied unchanged to the **Swift** fine-tune. The primary comparison is Swift base versus Swift + adapter; Qwen base and Qwen + adapter are reference controls. All four arms answered the same 198 GPQA Diamond questions with thinking enabled, temperature 0, one epoch and a 16K output ceiling.

Swift + adapter reached **89.4%** (177/198), compared with **86.4%** (171/198) for Swift base. The adapter therefore improved the Swift fine-tune by **+3.0 percentage points** while reducing mean thinking tokens by **13.4%** (4,230 → 3,664). Against the Qwen base reference, Swift + adapter was **1.0 point lower** while using **33.8% fewer mean thinking tokens** and **63.1% fewer median thinking tokens**.

All 792 generations completed normally: no crashes, no empty answers, no gibberish flags, no parse failures. The result is a positive case of **cross-fine-tune adapter transfer**, not merely graceful degradation. It does not establish universal adapter portability.

---

## 1. Question

This study tests whether a **looped adapter** can be moved across fine-tunes — the cross-fine-tune case — rather than only whether it loads or works on the checkpoint it was trained for.

Adapters are usually coupled to the checkpoint they were trained on. The coupling is often implicit: a low-rank adapter is a set of matrices, and whether it works on another checkpoint depends on architecture, tensor geometry, layer placement, quantization and representational similarity.

The practical question is:

> If a looped adapter was trained for one fine-tune, can it be transferred to a different fine-tune without retraining, and does it still improve the model?

This report focuses on **Swift + adapter**, using the [Looped-Qwen3.8-Flash-Next](https://huggingface.co/alesha-pro/Looped-Qwen3.8-Flash-Next) adapter. The transfer under test is from the checkpoint the adapter was trained for (Qwen3.8-Flash-Next) to a different fine-tune (Swift). The Qwen arms are controls: Qwen base establishes the reference ceiling, and Qwen + adapter shows the adapter's effect on the checkpoint family it was trained for.

---

## 2. Models and adapter

### 2.1 Adapter

- Type: looped / recurrent-depth adapter
- Source: [alesha-pro/Looped-Qwen3.8-Flash-Next](https://huggingface.co/alesha-pro/Looped-Qwen3.8-Flash-Next)
- File: `ckpt_final.safetensors`
- Size: 280,990,961 bytes (~268 MiB)
- SHA-256: `021B46C882468BD623B81A887EBD3ED2DCBC4C3A00A53E1EBB3B7C1D21230602`
- Trained for: Qwen3.8-Flash-Next
- Applied unchanged to Swift; no Swift-specific training, fine-tuning or layer replacement

This is a looped, recurrent-depth adapter: it is applied over two recurrent passes. Base arms use one pass. The experiment tests its cross-fine-tune transfer when applied to Swift. The adapter does not change tokenizer, vocabulary, quantization format, router top-k, sampler or acceptance policy.

### 2.2 Checkpoints

- **Qwen base:** Qwen3.8-Flash-Next, IQ3_S pack.
- **Swift:** the Swift fine-tune, IQ3_S pack.

Swift is a different fine-tune in the same architecture family. It is not an unrelated model. That is the relevant scope: the adapter’s layer geometry is compatible; the question is whether its learned effect survives the fine-tune.

### 2.3 Execution

All four arms used the same runtime settings on the same machine. No model weights were changed during the experiment.

| | |
|---|---|
| Host | Windows 11 26100 x64 |
| CPU | Intel i9-14900K, 64 GB DDR4-3200 |
| GPU | AMD Radeon RX 7900 XTX, 24 GB, `gfx1100` |
| Driver | AMD Adrenalin 32.0.31041.1004 |
| ROCm | TheRock 10.2.0a20260930, clang 24.0.0git |
| Runtime | Strata AMD Loops (author's optimized AMD fork) |

**[Strata AMD Loops](https://github.com/Patryk-Gumny/strata_amd_loops) is the author's optimized fork of [Strata](https://github.com/Niko1221/Strata) that adds AMD support for adapters.** It was used for all four arms; the adapter, base model, tokenizer, sampler, acceptance policy and benchmark prompts were unchanged.

---

## 3. Benchmark and method

### 3.1 GPQA Diamond

- All **198 questions**, one epoch.
- Temperature 0.
- Thinking enabled.
- `max_tokens = 16384`.
- Fixed answer-choice shuffle seed 42.
- The model must finish with `ANSWER: X`; exact letter match is the score.
- Same prompt and choice order for every arm.
- Every arm starts a fresh server; the next arm starts after port 8080 is free.
- No question text is included in this report, charts or artifacts.

Every generation finished with `stop`. No answer hit the 16K cap; thinking p95 is 12,305 tokens.

### 3.2 Arms

| Arm | Model | Adapter | Passes |
|---|---|---|---|
| Qwen base | Qwen3.8-Flash-Next | none | 1 |
| Qwen + adapter | Qwen3.8-Flash-Next | `ckpt_final.safetensors` | 2 |
| Swift base | Swift fine-tune | none | 1 |
| **Swift + adapter** | **Swift fine-tune** | **`ckpt_final.safetensors`** | **2** |

### 3.3 Metrics

- Accuracy: exact match of the parsed `ANSWER: X`.
- Thinking tokens: `reasoning_content` tokens.
- Response tokens: final answer tokens.
- Decode and prefill: server-reported p50 per question.
- Wall time: HTTP request start to response end.
- Per-domain accuracy: Physics, Chemistry, Biology.
- Pairwise flips: questions where one arm is correct and another is not.

Means and medians are both reported because the thinking-token distribution is long-tailed.

---

## 4. Results

### 4.1 Accuracy

| Arm | Correct | Accuracy | Wilson 95% CI |
|---|---:|---:|---:|
| Qwen base | 179/198 | **90.4%** | 85.5–93.8% |
| Qwen + adapter | 176/198 | 88.9% | 83.8–92.5% |
| Swift base | 171/198 | 86.4% | 80.9–90.5% |
| **Swift + adapter** | **177/198** | **89.4%** | 84.3–93.0% |

The primary result:

- **Swift base → Swift + adapter: +3.0 points, +6 net questions.**
- Against Qwen base: **−1.0 point, −2 net questions**.
- Swift + adapter beats Qwen + adapter by 0.5 points and is 1 point behind Qwen base.

![Accuracy by arm](charts/01-accuracy.png)

### 4.2 Thinking tokens

| Arm | Thinking sum | Mean | Median | p95 |
|---|---:|---:|---:|---:|
| Qwen base | 1,096,525 | 5,538 | 3,976 | 12,305 |
| Qwen + adapter | 907,041 | 4,581 | 2,355 | 12,305 |
| Swift base | 837,441 | 4,230 | 2,250 | 12,305 |
| **Swift + adapter** | **725,397** | **3,664** | **1,467** | 12,305 |

Swift + adapter:

- **−13.4% mean thinking vs Swift base** (4,230 → 3,664).
- **−33.8% mean thinking vs Qwen base** (5,538 → 3,664).
- **−63.1% median thinking vs Qwen base** (3,976 → 1,467).

The mean and median differ because the thinking-token distribution is long-tailed: the mean reduction versus Qwen base is **33.8%**, the median reduction is **63.1%**, the paired per-question median is about **31%**, and the paired per-question mean is about **28%**.

![Thinking tokens](charts/02-thinking-tokens.png)

![Thinking distribution](charts/03-thinking-distribution.png)

### 4.3 What changed on Swift

Swift base versus Swift + adapter:

- Both correct: 165
- Only Swift base: 6
- Only Swift + adapter: 12
- Neither: 15

Net: **+6 questions for Swift + adapter**. The adapter fixes twice as many questions as it breaks.

Qwen base versus Swift + adapter:

- Both correct: 170
- Only Qwen base: 9
- Only Swift + adapter: 7
- Neither: 12

Net: **+2 questions for Qwen base**. Exact McNemar p ≈ 0.80; 95% CI for the accuracy difference ≈ −5.0 to +3.0 points. This is not a measurable intelligence gap on 198 questions.

![Accuracy vs thinking](charts/06-accuracy-vs-thinking.png)

### 4.4 Per-domain accuracy

| Arm | Physics | Chemistry | Biology |
|---|---:|---:|---:|
| Qwen base | 83/86 = 96.5% | **81/93 = 87.1%** | 15/19 = 78.9% |
| Qwen + adapter | 84/86 = 97.7% | 76/93 = 81.7% | 16/19 = 84.2% |
| Swift base | 81/86 = 94.2% | 74/93 = 79.6% | 16/19 = 84.2% |
| **Swift + adapter** | **84/86 = 97.7%** | 77/93 = 82.8% | **16/19 = 84.2%** |

The gap between Swift + adapter and Qwen base is almost entirely **Chemistry**:

- Swift + adapter improves Swift base in Physics (+3.5 points) and Chemistry (+3.2 points).
- Biology is unchanged at 84.2%.
- Qwen base still leads Chemistry by 4.3 points, which is the main reason it is 1 point ahead overall.

![Domain accuracy](charts/07-domains.png)

### 4.5 Response tokens, throughput and wall time

| Arm | Response mean | Decode p50 | Prefill p50 | Wall mean | Wall median |
|---|---:|---:|---:|---:|---:|
| Qwen base | 214 | 81.5 | 247.0 | 69.1 s | 55.5 s |
| Qwen + adapter | 223 | 59.8 | 179.8 | 79.5 s | 44.8 s |
| Swift base | 224 | 85.5 | 254.0 | 50.4 s | 30.7 s |
| **Swift + adapter** | 237 | 62.6 | 185.7 | 61.5 s | 29.6 s |

The two-pass adapter costs about **−27% decode and prefill** versus the same model’s one-pass base. But the thinking-token reduction changes the wall-time picture:

- Swift + adapter is **~11% faster per question than Qwen base** (61.5 vs 69.1 s mean), despite lower decode tok/s.
- Swift + adapter is **~22% slower than Swift base** (50.4 → 61.5 s mean) because of the two-pass overhead.
- The **median** Swift + adapter question is 29.6 s, slightly below Swift base at 30.7 s; the mean is pulled up by a long tail.

![Throughput](charts/05-throughput.png)

---

## 5. Analysis

### 5.1 The adapter transfers

The adapter was not retrained for Swift. It loaded, ran and produced coherent answers on all 198 questions. More importantly, it changed the accuracy/token trade-off in the intended direction:

- Swift base → Swift + adapter: **+3.0 points** and **−13.4% thinking**.
- Pairwise: **12 questions fixed, 6 broken**, net +6.
- No crashes, empty answers, gibberish or parse failures.

This is positive transfer, not just compatibility.

### 5.2 Why Swift improves while Qwen slightly degrades

The effect is asymmetric:

| Transition | Accuracy | Thinking |
|---|---:|---:|
| Swift base → Swift + adapter | **+3.0 pp** | **−13.4%** |
| Qwen base → Qwen + adapter | −1.5 pp | −17.3% |

A plausible interpretation is that the adapter shifts the reasoning process rather than acting as a pure quality booster. For Swift, that shift corrects weaknesses in Physics and Chemistry and produces a net gain. For Qwen, which is already stronger on Chemistry, the same shift costs a little accuracy while still saving tokens.

This is a hypothesis; the experiment does not isolate which adapter layers, routing changes or reasoning-length changes cause the gain.

### 5.3 The accuracy/token Pareto

The four arms form a useful Pareto picture:

- **Qwen base:** highest accuracy, highest thinking cost.
- **Swift + adapter:** 1 point lower accuracy, one-third fewer mean thinking tokens, lower wall time than Qwen base.
- **Qwen + adapter:** between them on accuracy, but slower and not better than Swift + adapter.
- **Swift base:** cheapest base, but 3 points behind its adapter.

Swift + adapter is the most interesting operating point: **near-Qwen-base accuracy at a substantially smaller reasoning budget**.

### 5.4 Thinking-token distribution

Thinking-token reduction is not uniform across questions:

- **Mean/total vs Qwen base:** −33.8%.
- **Median of the per-arm distribution:** −63.1%.
- **Paired per-question median:** about −31%.
- **Paired per-question mean:** about −28%.

The distribution is long-tailed: the mean reduction is about one-third, the median reduction is more than half, and a small number of long reasoning traces dominate the aggregate mean.

### 5.5 Statistical caution

On 198 questions, one accuracy point is two questions.

- Swift + adapter vs Swift base: +3.0 points, +6 net, exact McNemar p ≈ 0.24, 95% CI roughly −1.2 to +7.2 points.
- Swift + adapter vs Qwen base: −1.0 point, −2 net, p ≈ 0.80, 95% CI roughly −5.0 to +3.0 points.

These are **directional findings**, not proof of superiority or equivalence. The result justifies a larger study; it does not establish a universal property of adapters.

---

## 6. Deployment implications

If a base-model adapter is to be used on a fine-tune:

1. **Architecture compatibility is necessary but not sufficient.** Loading successfully does not prove quality.
2. **Run a model-specific quality gate.** At minimum: multiple-choice science, code, long-document and non-English tasks, plus a gibberish/repetition check.
3. **Measure thinking and answer tokens separately.** Swift + adapter slightly increased answer tokens while sharply reducing thinking tokens.
4. **Do not reuse cache profiles across checkpoints.** The adapter is model-specific in effect even when it loads.
5. **Keep the one-pass control.** The two-pass adapter costs ~27% decode/prefill; token reduction can offset it on long reasoning, not on short answers.
6. **Hash and log the adapter and model.** Filename-based selection is not provenance.
7. **Watch domain asymmetry.** Swift + adapter improved Physics and Chemistry but only held Biology; a single aggregate score can hide a regression.

---

## 7. Limitations

- **One benchmark.** GPQA Diamond does not establish coding, long-context, multilingual or general reasoning quality.
- **One epoch, one run per arm.** No repeated sampling; accuracy uncertainty is wide.
- **One fine-tune.** Swift is one checkpoint in the same family. The result may not transfer to a distant fine-tune or another model family.
- **Public benchmark contamination.** GPQA Diamond is public; contamination cannot be ruled out.
- **No weight-space analysis.** The distance between Swift and Qwen base was not quantified, and the adapter layers responsible for the gain were not isolated.
- **No exact-logit parity.** Only answers were measured, not logits.
- **One hardware/OS stack.** Windows 11, ROCm 10.2, `gfx1100`. Linux and `gfx1151` were not measured.
- **One case study.** This is one fine-tune and one benchmark; general portability is not established.

---

## 8. Reproducibility

### 8.1 Artifacts

- `WHITE-PAPER.md` — this paper
- `results/` — per-arm results, summaries and the Swift-focused supporting report
- `charts/` — charts
- `scripts/gpqa_strata.py` — local runner
- `scripts/analyze_gpqa.py` — aggregation
- `scripts/make_gpqa_charts.py` — chart generation
- [strata_amd_loops](https://github.com/Patryk-Gumny/strata_amd_loops) — companion repository with the AMD engine source

### 8.2 Privacy

The runner reads the local GPQA CSV inside the Python process. It does not print question text. The report, charts and artifacts contain only record IDs, letters, token counts, timings and domain labels. The dataset is not redistributed.

### 8.3 Environment

Windows 11 26100, i9-14900K, 64 GB, RX 7900 XTX 24 GB, ROCm 10.2.0a20260930, clang 24.0.0git, Strata AMD Loops (author's optimized AMD fork).

---

## 9. Conclusion

This study tested cross-fine-tune transfer of a looped adapter. The test passed: an adapter trained for Qwen3.8-Flash-Next ran on the Swift fine-tune without retraining and without breaking. On all 198 GPQA Diamond questions it:

- produced coherent answers;
- improved Swift base by **+3.0 accuracy points**;
- reduced Swift thinking tokens by **13.4% mean**;
- landed within **1.0 point** of Qwen base;
- used **33.8% fewer mean thinking tokens** and **63.1% fewer median thinking tokens** than Qwen base.

The result is a credible case of **positive cross-fine-tune adapter transfer**. It is not proof that adapters are checkpoint-agnostic. The right conclusion is narrower:

> Adapter portability is an empirical, model-specific property. Architecture compatibility gets the adapter running; quality gates decide whether it should be deployed.

Swift + adapter is now the most interesting operating point: near-Qwen-base accuracy at a substantially lower reasoning-token budget, with a measurable two-pass throughput cost. The next study should replicate this on a second fine-tune, a second benchmark family, and both `gfx1100` and `gfx1151`, with repeated runs and per-question analysis.

---

## Appendix A — Full four-arm table

| Arm | Correct | Accuracy | Think mean | Think p50 | Think p95 | Response mean | Decode p50 | Prefill p50 | Wall mean |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen base | 179/198 | 90.4% | 5,538 | 3,976 | 12,305 | 214 | 81.5 | 247.0 | 69.1 s |
| Qwen + adapter | 176/198 | 88.9% | 4,581 | 2,355 | 12,305 | 223 | 59.8 | 179.8 | 79.5 s |
| Swift base | 171/198 | 86.4% | 4,230 | 2,250 | 12,305 | 224 | 85.5 | 254.0 | 50.4 s |
| **Swift + adapter** | **177/198** | **89.4%** | **3,664** | **1,467** | 12,305 | 237 | 62.6 | 185.7 | 61.5 s |

## Appendix B — Charts

- `00-dashboard.png`
- `01-accuracy.png`
- `02-thinking-tokens.png`
- `03-thinking-distribution.png`
- `04-response-tokens.png`
- `05-throughput.png`
- `06-accuracy-vs-thinking.png`
- `07-domains.png`
- `08-adapter-deltas.png`
