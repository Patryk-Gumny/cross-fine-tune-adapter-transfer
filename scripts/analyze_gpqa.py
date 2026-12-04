#!/usr/bin/env python3
"""Aggregate GPQA per-arm JSON into comparison stats (no question text)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import statistics

ARMS = ["qwen-base", "qwen-adapter", "swift-base", "swift-adapter"]


def q(vals, p):
    if not vals:
        return None
    vals = sorted(vals)
    return vals[min(len(vals) - 1, max(0, int(round(p * (len(vals) - 1)))))]


def load_arm(root: Path, arm: str):
    p = root / f"{arm}.json"
    if not p.exists():
        return None
    data = json.loads(p.read_text(encoding="utf-8"))
    recs = data.get("records", [])
    done = [r for r in recs if "error" not in r]
    think = [int(r.get("thinking_tokens", 0)) for r in done]
    resp = [int(r.get("response_tokens", 0)) for r in done]
    dec = [r["decode_tok_s"] for r in done if r.get("decode_tok_s")]
    pre = [r["prefill_tok_s"] for r in done if r.get("prefill_tok_s")]
    domains = {}
    for r in done:
        d = r.get("domain", "?")
        domains.setdefault(d, [0, 0])
        domains[d][1] += 1
        domains[d][0] += 1 if r.get("correct") else 0
    return {
        "arm": arm,
        "total": len(recs),
        "completed": len(done),
        "errors": len(recs) - len(done),
        "correct": sum(1 for r in done if r.get("correct")),
        "accuracy": (sum(1 for r in done if r.get("correct")) / len(done)) if done else None,
        "parse_failures": sum(1 for r in done if not r.get("predicted")),
        "empty_answers": sum(1 for r in done if not r.get("response_tokens")),
        "thinking_sum": sum(think),
        "thinking_mean": statistics.mean(think) if think else None,
        "thinking_p50": q(think, .50),
        "thinking_p95": q(think, .95),
        "response_sum": sum(resp),
        "response_mean": statistics.mean(resp) if resp else None,
        "response_p50": q(resp, .50),
        "response_p95": q(resp, .95),
        "decode_p50": q(dec, .50),
        "decode_p95": q(dec, .95),
        "prefill_p50": q(pre, .50),
        "prefill_p95": q(pre, .95),
        "finish_reasons": {k: sum(1 for r in done if r.get("finish_reason") == k)
                           for k in sorted({r.get("finish_reason") for r in done})},
        "domains": {k: {"correct": v[0], "total": v[1], "accuracy": v[0] / v[1] if v[1] else None}
                    for k, v in domains.items()},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path,
                    default=Path(__file__).resolve().parents[1] / "results")
    a = ap.parse_args()
    out = {arm: load_arm(a.root, arm) for arm in ARMS}
    out = {k: v for k, v in out.items() if v is not None}
    (a.root / "comparison.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    lines = ["# GPQA Diamond - four-arm run", "",
             "| Arm | Acc | Correct | Think mean | Think p50 | Think p95 | Resp mean | Decode p50 | Prefill p50 | Errors |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for arm, s in out.items():
        lines.append(f"| {arm} | {s['accuracy']:.3f} | {s['correct']}/{s['completed']} | "
                     f"{s['thinking_mean']:.0f} | {s['thinking_p50']} | {s['thinking_p95']} | "
                     f"{s['response_mean']:.0f} | {s['decode_p50']} | {s['prefill_p50']} | {s['errors']} |")
    lines += ["", "## Per-domain", ""]
    for arm, s in out.items():
        lines.append(f"- **{arm}**: " + ", ".join(
            f"{d} {v['correct']}/{v['total']} ({v['accuracy']:.2f})" for d, v in s["domains"].items()))
    lines += ["", "## Finish reasons", ""]
    for arm, s in out.items():
        lines.append(f"- **{arm}**: {s['finish_reasons']}")
    (a.root / "comparison.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
