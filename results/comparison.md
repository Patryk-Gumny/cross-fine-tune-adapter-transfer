# GPQA Diamond - four-arm run

| Arm | Acc | Correct | Think mean | Think p50 | Think p95 | Resp mean | Decode p50 | Prefill p50 | Errors |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| qwen-base | 0.904 | 179/198 | 5538 | 3976 | 12305 | 214 | 81.5 | 247.0 | 0 |
| qwen-adapter | 0.889 | 176/198 | 4581 | 2355 | 12305 | 223 | 59.8 | 179.8 | 0 |
| swift-base | 0.864 | 171/198 | 4230 | 2250 | 12305 | 224 | 85.5 | 254.0 | 0 |
| swift-adapter | 0.894 | 177/198 | 3664 | 1467 | 12305 | 237 | 62.6 | 185.7 | 0 |

## Per-domain

- **qwen-base**: Physics 83/86 (0.97), Chemistry 81/93 (0.87), Biology 15/19 (0.79)
- **qwen-adapter**: Physics 84/86 (0.98), Chemistry 76/93 (0.82), Biology 16/19 (0.84)
- **swift-base**: Physics 81/86 (0.94), Chemistry 74/93 (0.80), Biology 16/19 (0.84)
- **swift-adapter**: Physics 84/86 (0.98), Chemistry 77/93 (0.83), Biology 16/19 (0.84)

## Finish reasons

- **qwen-base**: {'stop': 198}
- **qwen-adapter**: {'stop': 198}
- **swift-base**: {'stop': 198}
- **swift-adapter**: {'stop': 198}
