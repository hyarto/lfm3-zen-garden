#!/usr/bin/env python
"""
How does a real model behave on shift?  Only on-shift prompts go to the chosen backend; everyone
else is played by the mock, so a small request quota is spent on exactly the thing under test.

    ZEN_REMOTE_RPM=4 python eval_work.py --calls 40 --backend openai --log work.jsonl
"""
import argparse
import json
import os
import sys
import tempfile

from eval_emergence import work_metrics
from garden_db import GardenDB
from garden_engine import GardenEngine, parse_resident_reply, sim_clock
from runner_backends import MockRunner, create_runner
from work import JOBS, work_intent

SHIFT_MARKS = ("WORK SHIFT now", "现在是上工时间")


class ShiftOnlyRunner(MockRunner):
    def __init__(self, real, limit: int, log):
        super().__init__(seed=1)
        self.real, self.left, self.log, self.tick = real, limit, log, 0

    def generate_batch_text(self, prompts, max_tokens=120, temp=0.85, top_p=0.92, enable_thinking=False):
        texts, stats = super().generate_batch_text(prompts)
        for i, p in enumerate(prompts):
            if self.left <= 0 or not any(m in p for m in SHIFT_MARKS):
                continue
            self.left -= 1
            texts[i] = self.real.generate_batch_text([p], max_tokens, temp, top_p)[0][0]
            self._record(p, texts[i])
        return texts, stats

    def _record(self, prompt: str, raw: str):
        res_id = next((r for r, j in JOBS.items() if f"({j['zone']})" in prompt or f"（{j['zone']}）" in prompt), "")
        if not res_id:
            return
        job = JOBS[res_id]
        parsed = parse_resident_reply(raw, {j["zone"] for j in JOBS.values()}, "")
        row = {"tick": self.tick, "resident": res_id, "at_post": f"[{job['zone']}]" in prompt or f"（{job['zone']}），状态" in prompt,
               "action": parsed["action"], "intent": work_intent(parsed["action"], job),
               "format_ok": "ACTION" in raw.upper() or "动作" in raw, "say": parsed["say"], "raw": raw}
        self.log.write(json.dumps(row, ensure_ascii=False) + "\n")
        self.log.flush()
        print(f"t{self.tick} {res_id:8} post={int(row['at_post'])} intent={row['intent'] or '-':5} "
              f"action={row['action'][:60]!r}", file=sys.stderr, flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--calls", type=int, default=30, help="real-model requests to spend")
    ap.add_argument("--backend", default=os.environ.get("ZEN_BACKEND", "mlx"))
    ap.add_argument("--model", default=os.environ.get("ZEN_MODEL_PATH", "./models/LFM3-VL-2B-MLX-6bit"))
    ap.add_argument("--lang", choices=["en", "zh"], default="en")
    ap.add_argument("--ticks", type=int, default=216, help="upper bound (72 ticks = one day)")
    ap.add_argument("--log", default="work-eval.jsonl")
    ap.add_argument("--db", default="")
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as d, open(a.log, "w", encoding="utf-8") as log:
        db = GardenDB(a.db or os.path.join(d, "eval.sqlite3"))
        runner = ShiftOnlyRunner(create_runner(a.model, a.backend), a.calls, log)
        engine = GardenEngine(db, runner)
        engine.rng.seed(7)
        engine.set_lang(a.lang)
        for i in range(a.ticks):
            runner.tick = i + 1
            engine.step_once()
            # stop only between shifts, so every started shift that was measured gets settled
            if runner.left <= 0 and not any(engine.duty(r, *sim_clock(i + 2)[:2]) == "on" for r in JOBS):
                break
        out = work_metrics(db.query("SELECT * FROM events ORDER BY id"), db.query("SELECT * FROM work_log ORDER BY id"))
        out["log"] = db.query("SELECT * FROM work_log ORDER BY id")
        print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
