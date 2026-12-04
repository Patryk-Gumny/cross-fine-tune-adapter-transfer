# Cross-Fine-Tune Adapter Transfer

**Author:** Patryk Gumny  
**Paper:** [Cross-Fine-Tune Adapter Transfer](WHITE-PAPER.md)  
**PDF:** [cross-fine-tune-adapter-transfer.pdf](cross-fine-tune-adapter-transfer.pdf)  
**Status:** Preprint / independent technical report, not peer reviewed

This repository contains the GPQA Diamond study of **cross-fine-tune transfer for a looped adapter**: a 268 MiB [alesha-pro/Looped-Qwen3.8-Flash-Next](https://huggingface.co/alesha-pro/Looped-Qwen3.8-Flash-Next) adapter trained for Qwen3.8-Flash-Next was applied unchanged to the Swift fine-tune of the same model family. Qwen base and Qwen + adapter are reference controls; the primary comparison is Swift base against Swift + adapter.

## Headline result

| Arm | GPQA Diamond | Thinking mean | Thinking median |
|---|---:|---:|---:|
| Qwen base | 90.4% (179/198) | 5,538 | 3,976 |
| Qwen + adapter | 88.9% (176/198) | 4,581 | 2,355 |
| Swift base | 86.4% (171/198) | 4,230 | 2,250 |
| **Swift + adapter** | **89.4% (177/198)** | **3,664** | **1,467** |

Swift + adapter improved its own base by **+3.0 percentage points** and reduced mean thinking tokens by **13.4%**. It landed **1.0 point** below Qwen base while using **33.8% fewer mean** and **63.1% fewer median** thinking tokens.

All 792 generations finished normally: no crashes, empty answers, gibberish flags or parse failures.

## Layout

```text
WHITE-PAPER.md              paper source
cross-fine-tune-adapter-transfer.pdf  rendered paper
results/                    per-arm results, summaries and supporting report
charts/                     generated charts
scripts/gpqa_strata.py      local GPQA runner
scripts/analyze_gpqa.py     aggregation
scripts/make_gpqa_charts.py chart generation
scripts/build_pdf.py        PDF build
data/                       place the local GPQA CSV here (not redistributed)
```

## Reproduce the charts and summaries

The per-arm result files are already included, so the charts can be rebuilt without a model or GPU:

```bash
python -m pip install -r requirements.txt
python scripts/analyze_gpqa.py
python scripts/make_gpqa_charts.py
python scripts/build_pdf.py
```

## Rerun the benchmark

The runner needs the Strata engine, a model configuration, the adapter and a local copy of `gpqa_diamond.csv` at `data/gpqa_diamond.csv`.

```bash
python scripts/gpqa_strata.py \
  --arm swift-adapter \
  --config /path/to/swift-adapter-config.json \
  --engine /path/to/strata.exe \
  --server /path/to/terminal/serve/server.py \
  --python /path/to/python.exe \
  --out results/run
```

Use `--arm swift-base`, `qwen-base` or `qwen-adapter` for the other arms. The runner reads the CSV only inside its own process and stores IDs, letters, scores, token counts and timings; it does not print question or answer text.

## Dataset

GPQA Diamond is not redistributed here. Obtain it from the original authors and follow its license and terms. `data/README.md` explains the expected columns.

## Engine

The engine used for all four arms is the author's AMD fork of Strata:

- Repository: [Patryk-Gumny/strata_amd_loops](https://github.com/Patryk-Gumny/strata_amd_loops)
- Upstream engine: [Niko1221/Strata](https://github.com/Niko1221/Strata)
- Base engine: Strata 0.1.70
- Target: AMD RDNA3 / RDNA3.5, `gfx1100` and `gfx1151`
- Validated on Windows 11, RX 7900 XTX 24 GB, ROCm 10.2.0a20260930

The fork adds the AMD loop-adapter execution path. Adapter weights, base model weights, tokenizer, sampler, acceptance policy and benchmark prompts were unchanged.

## Scope and limits

- One benchmark: GPQA Diamond.
- One epoch and one run per arm.
- One fine-tune: Swift, in the same architecture family as Qwen3.8-Flash-Next.
- One hardware/OS stack: Windows 11, ROCm 10.2, `gfx1100`.
- Public benchmark contamination cannot be ruled out.
- The result does not establish universal adapter portability.

See the paper for the full method, statistics, pairwise comparisons, domain breakdown and limitations.

## License

Code and scripts are MIT licensed; see [LICENSE](LICENSE). The paper text and charts are released under CC BY 4.0.

## Citation

```text
Gumny, Patryk. Cross-Fine-Tune Adapter Transfer:
Reusing a Qwen3.8-Flash-Next Adapter on the Swift Fine-Tune. 2026.
```
