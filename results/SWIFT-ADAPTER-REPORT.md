# Swift + adapter — GPQA Diamond supporting report

This is the supporting table set for the white paper. It focuses on Swift + adapter.

## Setting

- GPQA Diamond, all 198 questions, one epoch.
- Temperature 0, thinking on, `max_tokens=16384`.
- Fixed choice shuffle seed 42.
- Same prompt and choices for every arm.
- Every generation finished with `stop`; no cap hit, no empty answers, no parse failures.

## Primary comparison

| Arm | Correct | Accuracy | Thinking mean | Thinking p50 | Response mean | Decode p50 | Prefill p50 | Wall mean |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Swift base | 171/198 | 86.4% | 4,230 | 2,250 | 224 | 85.5 | 254.0 | 50.4 s |
| **Swift + adapter** | **177/198** | **89.4%** | **3,664** | **1,467** | 237 | 62.6 | 185.7 | 61.5 s |

- Accuracy: **+3.0 points**, +6 net questions.
- Thinking mean: **−13.4%**.
- Thinking median: **−34.8%**.
- Wall mean: +22.2% (two-pass overhead); wall median 29.6 s vs 30.7 s.

## Qwen reference

| Arm | Correct | Accuracy | Thinking mean | Decode p50 | Prefill p50 |
|---|---:|---:|---:|---:|---:|
| Qwen base | 179/198 | 90.4% | 5,538 | 81.5 | 247.0 |
| Swift + adapter | 177/198 | 89.4% | 3,664 | 62.6 | 185.7 |

- Swift + adapter is **1.0 point below** Qwen base.
- Thinking mean **−33.8%**; median **−63.1%**.
- Pairwise: both 170, only Qwen 9, only Swift adapter 7, neither 12.
- Exact McNemar p ≈ 0.80; 95% CI ≈ −5.0 to +3.0 points.

## Pairwise: Swift base vs Swift + adapter

- Both correct: 165
- Only Swift base: 6
- Only Swift + adapter: 12
- Neither: 15

Net: **+6 questions for Swift + adapter**.

## Domains

| Arm | Physics | Chemistry | Biology |
|---|---:|---:|---:|
| Swift base | 81/86 = 94.2% | 74/93 = 79.6% | 16/19 = 84.2% |
| Swift + adapter | **84/86 = 97.7%** | **77/93 = 82.8%** | 16/19 = 84.2% |
| Qwen base | 83/86 = 96.5% | 81/93 = 87.1% | 15/19 = 78.9% |

Swift + adapter improves Physics and Chemistry; Biology is unchanged. Qwen base still leads Chemistry by 4.3 points.

## Thinking-token caveat

- Mean thinking: **−33.8%** vs Qwen base.
- Median thinking: **−63.1%** vs Qwen base.
- Paired per-question median: about **−31%**.
- Paired per-question mean: about **−28%**.

Mean thinking reduction is 33.8%; median thinking reduction is 63.1%; the paired per-question median reduction is about 31%.

## Files

- `WHITE-PAPER.md`
- `results/charts/`
- `results/*.summary.json`
- `results/comparison.json`
