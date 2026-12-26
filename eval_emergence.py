#!/usr/bin/env python
"""Headless emergence metrics on a throwaway DB.  python eval_emergence.py --ticks 100 --backend mock"""
import argparse
import collections
import json
import math
import os
import random
import re
import sys
import tempfile
import time

import maps
from garden_db import GardenDB
from garden_engine import GardenEngine
from loop_score import score_events
from runner_backends import create_runner


def entropy(counter) -> float:
    """Normalised 0..1 Shannon entropy."""
    total = sum(counter.values())
    if len(counter) < 2 or not total:
        return 0.0
    return -sum(c / total * math.log(c / total) for c in counter.values()) / math.log(len(counter))


def compute_metrics(events: list[dict], memories: list[dict]) -> dict:
    turns = [e for e in events if e["action_type"] not in ("reply", "whisper", "look_around", "find_clue", "solve_mystery", "shift_report")]
    says = [e["say"] for e in events if e["say"]]
    words = [w for s in says for w in re.findall(r"[a-z']+|[\u4e00-\u9fff]", s.lower())]
    heard = sum(m["kind"] == "gossip" for m in memories)
    n = max(1, len(turns))
    return {
        "turns": len(turns),
        "vocabulary_diversity": round(len(set(words)) / max(1, len(words)), 3),
        "unique_line_ratio": round(len(set(says)) / max(1, len(says)), 3),
        "silence_ratio": round(sum(not e["say"] for e in turns) / n, 3),
        "zone_mobility_entropy": round(entropy(collections.Counter(e["zone_id"] for e in turns)), 3),
        "move_rate": round(sum(bool(e["moved_to"]) for e in turns) / n, 3),
        "social_interaction_density": round(sum(e["action_type"] == "reply" for e in events) / n, 3),
        "action_validity_rate": round(sum(e["action_type"] != "observe" and not e["action_type"].startswith("futile_")
                                          for e in turns) / n, 3),
        "futile_ratio": round(sum(e["action_type"].startswith("futile_") for e in turns) / n, 3),
        "memories": len(memories),
        "gossip_memories": heard,
        "loop": score_events(sorted(events, key=lambda e: e.get("id", 0))),
    }


WORK_ACTIONS = ("work", "slack_off", "nap_on_job", "commute", "skip_work", "play_hooky")


def work_metrics(events: list[dict], log: list[dict]) -> dict:
    """What residents chose about their jobs, and how the finished shifts were judged."""
    choices = collections.Counter(e["action_type"] for e in events if e["action_type"] in WORK_ACTIONS)
    return {
        "choices": {k: choices[k] for k in WORK_ACTIONS},
        "shifts": len(log),
        "verdicts": dict(collections.Counter(r["verdict"] for r in log)),
        "coins_paid": sum(r["pay"] for r in log),
        "maps_visited": sorted({maps.map_of(e["zone_id"]) for e in events if e["zone_id"]}),
    }


def read_metrics(db: GardenDB) -> dict:
    events = db.query("SELECT * FROM events ORDER BY id")
    out = compute_metrics(events, db.query("SELECT * FROM memories"))
    out["work"] = work_metrics(events, db.query("SELECT * FROM work_log ORDER BY id"))
    return out


def run(ticks: int, backend: str, lang: str = "en", model_path: str = "",
        seed: int | None = None, keep_db: str = "", progress: bool = False) -> dict:
    with tempfile.TemporaryDirectory() as d:
        db = GardenDB(keep_db or os.path.join(d, "eval.sqlite3"))
        runner = create_runner(model_path, backend)
        engine = GardenEngine(db, runner)
        if seed is not None:  # world randomness only; a real model still samples freely
            random.seed(seed)
            engine.rng.seed(seed)
            if hasattr(runner, "rng"):
                runner.rng.seed(seed)
        engine.set_lang(lang)
        for i in range(ticks):
            t0 = time.time()
            engine.step_once()
            if progress:
                print(f"tick {i + 1}/{ticks} {time.time() - t0:.0f}s", file=sys.stderr, flush=True)
        out = read_metrics(db)
        db.conn.close()
        return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ticks", type=int, default=100)
    ap.add_argument("--backend", default=os.environ.get("ZEN_BACKEND", "mlx"))
    ap.add_argument("--lang", choices=["en", "zh"], default="en")
    ap.add_argument("--model", default=os.environ.get("ZEN_MODEL_PATH", "./models/LFM3-VL-2B-MLX-6bit"))
    ap.add_argument("--seed", type=int)
    ap.add_argument("--db", default="", help="keep the run's database at this path")
    ap.add_argument("--score", default="", help="only score an existing database, run nothing")
    a = ap.parse_args()
    if a.score:
        out = read_metrics(GardenDB(a.score))
    else:
        out = run(a.ticks, a.backend, a.lang, a.model, seed=a.seed, keep_db=a.db, progress=True)
    print(json.dumps(out, indent=2))
