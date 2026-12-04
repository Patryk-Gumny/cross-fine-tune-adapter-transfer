#!/usr/bin/env python3
"""Run GPQA Diamond locally against one Strata arm.

The CSV is read only inside this process. The runner never prints question or
answer text; it stores letters, scores, token counts and timings.

Usage:
  python gpqa_strata.py --arm qwen-base --config ... --engine ... --out ...
  python gpqa_strata.py --arm qwen-adapter --limit 2 ...
Resume by re-running the same --out and --arm.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import random
import re
import socket
import statistics
import subprocess
import sys
import time
import urllib.request

PY_DEFAULT = os.environ.get("STRATA_PYTHON", sys.executable)
SERVER_DEFAULT = os.environ.get("STRATA_SERVER", "terminal/serve/server.py")
LETTERS = "ABCD"


def load_rows(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    required = {"Record ID", "Question", "Correct Answer", "Incorrect Answer 1",
                "Incorrect Answer 2", "Incorrect Answer 3", "High-level domain", "Subdomain"}
    if not rows or not required.issubset(rows[0].keys()):
        raise SystemExit(f"unexpected GPQA columns: {list(rows[0].keys()) if rows else 'empty'}")
    return rows


def shuffled_choices(row: dict, seed: int) -> tuple[list[str], str]:
    choices = [str(row["Correct Answer"]), str(row["Incorrect Answer 1"]),
               str(row["Incorrect Answer 2"]), str(row["Incorrect Answer 3"])]
    rng = random.Random(seed + int(hashlib.sha256(str(row["Record ID"]).encode()).hexdigest()[:12], 16))
    rng.shuffle(choices)
    return choices, LETTERS[choices.index(str(row["Correct Answer"]))]


def prompt_for(row: dict, choices: list[str]) -> str:
    opts = "\n".join(f"{LETTERS[i]}) {c}" for i, c in enumerate(choices))
    return (
        "You are answering a graduate-level multiple-choice science question. "
        "Reason through it, then finish with a final line exactly of the form:\n"
        "ANSWER: X\n"
        "where X is A, B, C, or D. Do not put anything after that line.\n\n"
        f"Question: {row['Question']}\n\n{opts}\n"
    )


def extract_letter(text: str) -> str | None:
    if not text:
        return None
    matches = re.findall(r"(?im)^\s*ANSWER\s*:\s*([ABCD])\b", text)
    if matches:
        return matches[-1].upper()
    matches = re.findall(r"(?i)\b(?:final\s+answer|answer)\s*(?:is|:)?\s*([ABCD])\b", text)
    if matches:
        return matches[-1].upper()
    # Last standalone choice near the end, only if it is explicitly boxed/lettered.
    tail = text[-300:]
    matches = re.findall(r"(?i)\b([ABCD])\b", tail)
    return matches[-1].upper() if matches else None


def wait_port_free(port: int, timeout=120) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return True
        time.sleep(1)
    return False


def wait_ready(base: str, proc: subprocess.Popen, timeout=1800) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(base + "/v1/models", timeout=5) as r:
                data = json.loads(r.read())
            if any((m.get("status") or {}).get("value") == "loaded" for m in data.get("data", [])):
                return True
        except Exception:
            pass
        time.sleep(3)
    return False


def post(base: str, model: str, prompt: str, max_tokens: int) -> tuple[dict, float]:
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0,
        "stream": False,
        "chat_template_kwargs": {"enable_thinking": True},
    }
    req = urllib.request.Request(base + "/v1/chat/completions",
                                 data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=3600) as r:
        data = json.loads(r.read())
    return data, time.time() - t0


def summarize(records: list[dict]) -> dict:
    done = [r for r in records if "error" not in r]
    correct = sum(1 for r in done if r.get("correct"))
    think = [r.get("thinking_tokens", 0) for r in done]
    resp = [r.get("response_tokens", 0) for r in done]
    dec = [r["decode_tok_s"] for r in done if r.get("decode_tok_s")]
    pre = [r["prefill_tok_s"] for r in done if r.get("prefill_tok_s")]
    def q(vals, p):
        if not vals: return None
        vals = sorted(vals); return vals[min(len(vals)-1, max(0, int(round(p*(len(vals)-1)))))]
    domains = {}
    for r in done:
        d = r.get("domain", "?")
        domains.setdefault(d, [0, 0])
        domains[d][1] += 1
        domains[d][0] += 1 if r.get("correct") else 0
    return {
        "total": len(records),
        "completed": len(done),
        "errors": len(records) - len(done),
        "correct": correct,
        "accuracy": correct / len(done) if done else None,
        "parse_failures": sum(1 for r in done if not r.get("predicted")),
        "empty_answers": sum(1 for r in done if not r.get("response_tokens")),
        "thinking_tokens_sum": sum(think),
        "thinking_tokens_mean": statistics.mean(think) if think else None,
        "thinking_tokens_p50": q(think, .50),
        "thinking_tokens_p95": q(think, .95),
        "response_tokens_sum": sum(resp),
        "response_tokens_mean": statistics.mean(resp) if resp else None,
        "response_tokens_p50": q(resp, .50),
        "response_tokens_p95": q(resp, .95),
        "decode_tok_s_p50": q(dec, .50),
        "decode_tok_s_p95": q(dec, .95),
        "prefill_tok_s_p50": q(pre, .50),
        "prefill_tok_s_p95": q(pre, .95),
        "finish_reasons": {k: sum(1 for r in done if r.get("finish_reason") == k)
                           for k in sorted({r.get("finish_reason") for r in done})},
        "domains": {k: {"correct": v[0], "total": v[1], "accuracy": v[0]/v[1] if v[1] else None}
                    for k, v in domains.items()},
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--arm", required=True,
                    choices=["qwen-base", "qwen-adapter", "swift-base", "swift-adapter"])
    ap.add_argument("--csv", type=Path,
                    default=Path(__file__).resolve().parents[1] / "data" / "gpqa_diamond.csv")
    ap.add_argument("--config", type=Path, required=True)
    ap.add_argument("--engine", type=Path, required=True)
    ap.add_argument("--lib-dir", type=Path, action="append", default=None)
    ap.add_argument("--tuning", type=Path, default=None)
    ap.add_argument("--python", type=Path, default=Path(PY_DEFAULT))
    ap.add_argument("--server", type=Path, default=Path(SERVER_DEFAULT))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--max-tokens", type=int, default=16384)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()

    rows = load_rows(a.csv)
    if a.limit:
        rows = rows[:a.limit]
    model = json.loads(a.config.read_text(encoding="utf-8-sig")).get("model_name", "strata")
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    result_path = out / f"{a.arm}.json"
    records = []
    if a.resume and result_path.exists():
        records = json.loads(result_path.read_text(encoding="utf-8")).get("records", [])
    completed = {str(r["id"]) for r in records}

    cfg = json.loads(a.config.read_text(encoding="utf-8-sig"))
    cfg["exe"] = str(a.engine.resolve())
    cfg["lib_dirs"] = [str(x.resolve()) for x in (a.lib_dir or [a.engine.parent / "rocm" / "bin"])]
    cfg["log"] = str(out / f"{a.arm}.engine.log")
    cfg["port"] = a.port
    env = cfg.setdefault("env", {})
    if a.tuning:
        env["STRATA_HIPBLASLT_TUNING"] = str(a.tuning.resolve())
    env["STRATA_PIN_BY_NEED"] = "0"
    cfg_path = out / f"{a.arm}.config.json"
    cfg_path.write_text(json.dumps(cfg, indent=1), encoding="utf-8")

    if not wait_port_free(a.port):
        raise SystemExit(f"port {a.port} did not become free")
    base = f"http://127.0.0.1:{a.port}"
    log = open(out / f"{a.arm}.server.log", "w", encoding="utf-8", errors="replace")
    proc = subprocess.Popen([str(a.python), str(a.server), "--engine", "strata",
                             "--config", str(cfg_path), "--port", str(a.port)],
                            stdout=log, stderr=subprocess.STDOUT)
    try:
        if not wait_ready(base, proc):
            print("server not ready", flush=True)
            return 1
        print(f"{a.arm}: {len(rows)} questions, max_tokens={a.max_tokens}", flush=True)
        for i, row in enumerate(rows, 1):
            rid = str(row["Record ID"])
            if rid in completed:
                continue
            choices, correct = shuffled_choices(row, 42)
            prompt = prompt_for(row, choices)
            rec = {"id": rid, "domain": row["High-level domain"], "subdomain": row["Subdomain"],
                   "correct_letter": correct, "question_sha256": hashlib.sha256(prompt.encode()).hexdigest()}
            try:
                data, wall = post(base, model, prompt, a.max_tokens)
                msg = data.get("choices", [{}])[0].get("message", {})
                content = (msg.get("content") or "").strip()
                reasoning = (msg.get("reasoning_content") or "").strip()
                predicted = extract_letter(content) or extract_letter(reasoning)
                usage = data.get("usage", {}) or {}
                details = usage.get("completion_tokens_details", {}) or {}
                think = details.get("reasoning_tokens")
                if think is None:
                    think = max(1, round(len(reasoning) / 4)) if reasoning else 0
                total = usage.get("completion_tokens") or (think + max(1, round(len(content) / 4)))
                timings = data.get("timings", {}) or {}
                rec.update({
                    "predicted": predicted or "",
                    "correct": bool(predicted and predicted == correct),
                    "finish_reason": data.get("choices", [{}])[0].get("finish_reason"),
                    "prompt_tokens": usage.get("prompt_tokens", 0),
                    "thinking_tokens": int(think),
                    "response_tokens": max(0, int(total) - int(think)),
                    "completion_tokens": int(total),
                    "decode_tok_s": timings.get("predicted_per_second"),
                    "prefill_tok_s": timings.get("prompt_per_second"),
                    "wall_s": round(wall, 3),
                    "content_sha256": hashlib.sha256(content.encode()).hexdigest(),
                    "reasoning_sha256": hashlib.sha256(reasoning.encode()).hexdigest(),
                })
            except Exception as exc:
                rec["error"] = f"{type(exc).__name__}: {exc}"
            records.append(rec)
            completed.add(rid)
            (out / f"{a.arm}.json").write_text(json.dumps({"arm": a.arm, "records": records}, indent=1), encoding="utf-8")
            print(f"{i}/{len(rows)} {rid} correct={rec.get('correct')} think={rec.get('thinking_tokens')} "
                  f"finish={rec.get('finish_reason')} err={rec.get('error','')}", flush=True)
    finally:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try: proc.wait(timeout=30)
        except Exception: pass
        log.close()
        wait_port_free(a.port, timeout=120)

    (out / f"{a.arm}.summary.json").write_text(json.dumps(summarize(records), indent=2), encoding="utf-8")
    print(json.dumps(summarize(records), indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
