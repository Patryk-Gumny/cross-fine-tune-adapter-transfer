#!/usr/bin/env python3
"""Create GPQA charts and summary tables from local per-arm JSON."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE / "results"
OUT = BASE
CHARTS = BASE / "charts"
CHARTS.mkdir(parents=True, exist_ok=True)

ARMS = ["qwen-base", "qwen-adapter", "swift-base", "swift-adapter"]
LABELS = {
    "qwen-base": "Qwen base",
    "qwen-adapter": "Qwen + adapter",
    "swift-base": "Swift base",
    "swift-adapter": "Swift + adapter",
}
COLORS = {
    "qwen-base": "#64748b",
    "qwen-adapter": "#0f766e",
    "swift-base": "#7c3aed",
    "swift-adapter": "#d97706",
}

summary = json.loads((ROOT / "comparison.json").read_text(encoding="utf-8"))
records = {a: json.loads((ROOT / f"{a}.json").read_text(encoding="utf-8"))["records"] for a in ARMS}
recs = {a: [r for r in records[a] if "error" not in r] for a in ARMS}

plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 180, "font.size": 10,
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.labelsize": 10,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.alpha": 0.25,
    "legend.frameon": False,
})


def save(fig, name):
    fig.savefig(CHARTS / name, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", CHARTS / name)


def bar(ax, vals, title, ylabel, fmt="{:.1f}", ylim=None):
    x = np.arange(len(ARMS))
    bars = ax.bar(x, vals, 0.62, color=[COLORS[a] for a in ARMS], edgecolor="white", linewidth=0.4)
    for b, v in zip(bars, vals):
        ax.annotate(fmt.format(v), (b.get_x() + b.get_width()/2, b.get_height()),
                    ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels([LABELS[a] for a in ARMS], rotation=10, ha="right")
    ax.set_title(title, pad=8)
    ax.set_ylabel(ylabel)
    if ylim:
        ax.set_ylim(*ylim)
    ax.grid(axis="y", alpha=0.25)


# 1 accuracy
fig, ax = plt.subplots(figsize=(7.6, 4.4))
acc = [100*summary[a]["accuracy"] for a in ARMS]
bar(ax, acc, "GPQA Diamond accuracy — 198 questions", "accuracy (%)", "{:.1f}", (80, 93))
for i, a in enumerate(ARMS):
    ax.annotate(f"{summary[a]['correct']}/198", (i, acc[i]+0.25), ha="center", va="bottom", fontsize=8)
save(fig, "01-accuracy.png")

# 2 thinking mean + p50
fig, ax = plt.subplots(figsize=(8.2, 4.6))
x = np.arange(len(ARMS)); w = 0.36
means = [summary[a]["thinking_mean"] for a in ARMS]
p50 = [summary[a]["thinking_p50"] for a in ARMS]
b1 = ax.bar(x-w/2, means, w, label="mean", color=[COLORS[a] for a in ARMS], edgecolor="white", linewidth=0.4)
b2 = ax.bar(x+w/2, p50, w, label="median", color=[COLORS[a] for a in ARMS], alpha=0.45, edgecolor="white", linewidth=0.4)
for bars, vals in ((b1, means), (b2, p50)):
    for b, v in zip(bars, vals):
        ax.annotate(f"{v:.0f}", (b.get_x()+b.get_width()/2, b.get_height()),
                    ha="center", va="bottom", fontsize=7.5)
ax.set_xticks(x); ax.set_xticklabels([LABELS[a] for a in ARMS], rotation=10, ha="right")
ax.set_ylabel("thinking tokens"); ax.set_title("Thinking tokens per question")
ax.legend(loc="upper right", fontsize=8)
save(fig, "02-thinking-tokens.png")

# 3 thinking distribution boxplot
fig, ax = plt.subplots(figsize=(7.8, 4.8))
data = [[int(r.get("thinking_tokens", 0)) for r in recs[a]] for a in ARMS]
bp = ax.boxplot(data, tick_labels=[LABELS[a] for a in ARMS], patch_artist=True, showfliers=False,
                medianprops=dict(color="#111827", linewidth=1.2))
for patch, a in zip(bp["boxes"], ARMS):
    patch.set_facecolor(COLORS[a]); patch.set_alpha(0.55); patch.set_edgecolor("#111827")
for i, a in enumerate(ARMS, 1):
    vals = data[i-1]
    ax.scatter([i], [np.mean(vals)], marker="D", s=18, color="#111827", zorder=5)
ax.set_ylabel("thinking tokens"); ax.set_title("Thinking-token distribution (outliers hidden)")
ax.tick_params(axis="x", rotation=10)
save(fig, "03-thinking-distribution.png")

# 4 response mean
fig, ax = plt.subplots(figsize=(7.6, 4.4))
bar(ax, [summary[a]["response_mean"] for a in ARMS], "Answer tokens per question", "response tokens", "{:.0f}")
save(fig, "04-response-tokens.png")

# 5 throughput
fig, ax1 = plt.subplots(figsize=(8.0, 4.6))
x = np.arange(len(ARMS)); w = 0.36
d = [summary[a]["decode_p50"] for a in ARMS]
p = [summary[a]["prefill_p50"] for a in ARMS]
b1 = ax1.bar(x-w/2, d, w, label="decode p50", color="#0f766e", edgecolor="white", linewidth=0.4)
b2 = ax1.bar(x+w/2, p, w, label="prefill p50", color="#d97706", edgecolor="white", linewidth=0.4)
for bars, vals in ((b1, d), (b2, p)):
    for b, v in zip(bars, vals):
        ax1.annotate(f"{v:.0f}", (b.get_x()+b.get_width()/2, b.get_height()), ha="center", va="bottom", fontsize=7.5)
ax1.set_xticks(x); ax1.set_xticklabels([LABELS[a] for a in ARMS], rotation=10, ha="right")
ax1.set_ylabel("tok/s"); ax1.set_title("Decode and prefill throughput")
ax1.legend(loc="upper right", fontsize=8)
save(fig, "05-throughput.png")

# 6 accuracy vs thinking
fig, ax = plt.subplots(figsize=(6.8, 4.8))
for a in ARMS:
    ax.scatter(summary[a]["thinking_mean"], 100*summary[a]["accuracy"], s=90, color=COLORS[a],
               edgecolor="white", linewidth=0.6, label=LABELS[a])
    ax.annotate(LABELS[a], (summary[a]["thinking_mean"], 100*summary[a]["accuracy"]),
                xytext=(5, 5), textcoords="offset points", fontsize=8)
ax.set_xlabel("mean thinking tokens"); ax.set_ylabel("accuracy (%)")
ax.set_title("Accuracy vs thinking budget")
ax.grid(alpha=0.25)
save(fig, "06-accuracy-vs-thinking.png")

# 7 domains
fig, ax = plt.subplots(figsize=(8.4, 4.8))
domains = ["Physics", "Chemistry", "Biology"]
x = np.arange(len(domains)); w = 0.19
for i, a in enumerate(ARMS):
    vals = [100*summary[a]["domains"][d]["accuracy"] for d in domains]
    bars = ax.bar(x + (i-1.5)*w, vals, w, label=LABELS[a], color=COLORS[a], edgecolor="white", linewidth=0.3)
    for b, v in zip(bars, vals):
        ax.annotate(f"{v:.0f}", (b.get_x()+b.get_width()/2, b.get_height()), ha="center", va="bottom", fontsize=6.5)
ax.set_xticks(x); ax.set_xticklabels(domains)
ax.set_ylim(70, 101); ax.set_ylabel("accuracy (%)")
ax.set_title("GPQA accuracy by domain")
ax.legend(loc="lower right", fontsize=7.5, ncol=2)
save(fig, "07-domains.png")

# 8 adapter deltas
fig, axes = plt.subplots(1, 2, figsize=(9.0, 4.2))
for ax, base, ad, title in [
    (axes[0], "qwen-base", "qwen-adapter", "Qwen: base → adapter"),
    (axes[1], "swift-base", "swift-adapter", "Swift: base → adapter"),
]:
    acc_delta = 100*(summary[ad]["accuracy"] - summary[base]["accuracy"])
    think_delta = 100*(summary[ad]["thinking_mean"] / summary[base]["thinking_mean"] - 1)
    vals = [acc_delta, think_delta]
    labels = ["accuracy\n(pp)", "thinking\n(%)"]
    colors = ["#15803d" if acc_delta >= 0 else "#b91c1c", "#15803d" if think_delta <= 0 else "#b91c1c"]
    bars = ax.bar(labels, vals, color=colors, edgecolor="white", linewidth=0.5)
    ax.axhline(0, color="#111827", linewidth=0.8)
    for b, v in zip(bars, vals):
        ax.annotate(f"{v:+.1f}", (b.get_x()+b.get_width()/2, b.get_height()),
                    ha="center", va="bottom" if v >= 0 else "top", fontsize=8)
    ax.set_title(title); ax.set_ylabel("change")
    ax.grid(axis="y", alpha=0.25)
fig.tight_layout()
save(fig, "08-adapter-deltas.png")

# 9 dashboard
fig, axes = plt.subplots(2, 2, figsize=(11.5, 8.4))
bar(axes[0, 0], acc, "Accuracy", "accuracy (%)", "{:.1f}", (80, 93))
bar(axes[0, 1], means, "Thinking tokens", "mean per question", "{:.0f}")
bar(axes[1, 0], d, "Decode", "tok/s", "{:.0f}")
bar(axes[1, 1], [100*summary[a]["domains"]["Chemistry"]["accuracy"] for a in ARMS],
    "Chemistry accuracy", "accuracy (%)", "{:.1f}", (70, 90))
fig.suptitle("GPQA Diamond - four-arm results", fontsize=14, fontweight="bold")
fig.tight_layout(rect=(0, 0, 1, 0.95))
save(fig, "00-dashboard.png")

# CSV
with (OUT / "gpqa-summary.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["arm", "correct", "total", "accuracy", "thinking_mean", "thinking_p50", "thinking_p95",
                "response_mean", "decode_p50", "prefill_p50", "errors", "parse_failures"])
    for a in ARMS:
        s = summary[a]
        w.writerow([a, s["correct"], s["completed"], s["accuracy"], s["thinking_mean"], s["thinking_p50"],
                    s["thinking_p95"], s["response_mean"], s["decode_p50"], s["prefill_p50"],
                    s["errors"], s["parse_failures"]])
print("done")
