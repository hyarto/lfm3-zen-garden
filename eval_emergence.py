#!/usr/bin/env python
"""Headless emergence metrics on a throwaway DB.  python eval_emergence.py --ticks 100 --backend mock"""
import argparse
import collections
import json
import math
import os
import re
import tempfile

from garden_db import GardenDB
from garden_engine import GardenEngine
from runner_backends import create_runner


def entropy(counter) -> float:
    """Normalised 0..1 Shannon entropy."""
    total = sum(counter.values())
    if len(counter) < 2 or not total:
        return 0.0
    return -sum(c / total * math.log(c / total) for c in counter.values()) / math.log(len(counter))


def compute_metrics(events: list[dict], memories: list[dict]) -> dict:
    turns = [e for e in events if e["action_type"] not in ("reply", "whisper", "look_around")]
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
        "action_validity_rate": round(sum(e["action_type"] != "observe" for e in turns) / n, 3),
        "memories": len(memories),
        "gossip_memories": heard,
    }


def run(ticks: int, backend: str, lang: str = "en", model_path: str = "") -> dict:
    with tempfile.TemporaryDirectory() as d:
        db = GardenDB(os.path.join(d, "eval.sqlite3"))
        engine = GardenEngine(db, create_runner(model_path, backend))
        engine.set_lang(lang)
        for _ in range(ticks):
            engine.step_once()
        out = compute_metrics(db.query("SELECT * FROM events ORDER BY id"), db.query("SELECT * FROM memories"))
        db.conn.close()
        return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ticks", type=int, default=100)
    ap.add_argument("--backend", default=os.environ.get("ZEN_BACKEND", "mlx"))
    ap.add_argument("--lang", choices=["en", "zh"], default="en")
    ap.add_argument("--model", default=os.environ.get("ZEN_MODEL_PATH", "./models/LFM3-VL-2B-MLX-6bit"))
    a = ap.parse_args()
    print(json.dumps(run(a.ticks, a.backend, a.lang, a.model), indent=2))
