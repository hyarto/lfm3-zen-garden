"""
LFM3-VL-2B MLX High-Concurrency Runner for Zen Garden (M4 MacBook Air).
- Supports fast non-thinking B=6 batched text generation (~240+ tok/s, ~1.5s for 6 residents).
- Supports single multimodal vision-language generation when residents inspect a dropped image.
- Serializes Metal GPU calls with an internal lock so HTTP requests and simulation ticks never collide.
"""
import gc
import os
import sys
import threading
import time
from typing import Optional

import mlx.core as mx
from mlx_vlm import batch_generate, generate, load
from mlx_vlm.prompt_utils import apply_chat_template
from mlx_vlm.sample_utils import make_sampler

# Hook mlx_vlm.generate.ar.apply_chat_template so batch_generate honors enable_thinking
_ar = sys.modules.get("mlx_vlm.generate.ar")
_THINK_CTX = {"enabled": False}
if _ar is not None and not getattr(_ar, "_zen_patched", False):
    _orig_act = _ar.apply_chat_template

    def _wrapped_act(processor, config, prompt, *args, **kwargs):
        kwargs.setdefault("enable_thinking", _THINK_CTX["enabled"])
        return _orig_act(processor, config, prompt, *args, **kwargs)

    _ar.apply_chat_template = _wrapped_act
    _ar._zen_patched = True


def _strip_think_tags(text: str) -> str:
    if "</think>" in text:
        text = text.split("</think>", 1)[1]
    return text.replace("<think>", "").strip()


class LFMRunner:
    model_name = "LFM3-VL-2B-MLX-6bit"

    def __init__(self, model_path: str):
        self.model_path = model_path
        self._lock = threading.RLock()  # re-entrant: generate_* may call load_model()
        self.model = None
        self.processor = None
        self.config = None
        self.loaded = False
        self.load_s = 0.0
        self.stats = {
            "batches": 0,
            "prompts": 0,
            "vision_calls": 0,
            "last_batch_s": 0.0,
            "last_tps": 0.0,
            "peak_mem_mb": 0.0,
        }

    def load_model(self):
        with self._lock:
            if self.loaded:
                return
            t0 = time.time()
            self.model, self.processor = load(self.model_path, trust_remote_code=True)
            self.config = self.model.config
            # Tiny warmup
            _THINK_CTX["enabled"] = False
            sampler = make_sampler(temp=0.7, top_p=0.9)
            _ = batch_generate(
                self.model,
                self.processor,
                prompts=["Say ok.", "Say hi."],
                max_tokens=8,
                sampler=sampler,
                verbose=False,
            )
            self.load_s = round(time.time() - t0, 2)
            self.loaded = True
            self.stats["peak_mem_mb"] = round(mx.get_peak_memory() / 1048576.0, 1)

    def generate_batch_text(
        self,
        prompts: list[str],
        max_tokens: int = 120,
        temp: float = 0.85,
        top_p: float = 0.92,
        enable_thinking: bool = False,
    ) -> tuple[list[str], dict]:
        if not prompts:
            return [], {"wall_s": 0.0, "tps": 0.0}
        with self._lock:
            if not self.loaded:
                self.load_model()
            _THINK_CTX["enabled"] = bool(enable_thinking)
            sampler = make_sampler(temp=temp, top_p=top_p)
            t0 = time.time()
            bout = batch_generate(
                self.model,
                self.processor,
                prompts=prompts,
                max_tokens=max_tokens,
                sampler=sampler,
                verbose=False,
            )
            dt = time.time() - t0
            # a truncated thought (no closing tag) is unusable: return "" so callers fall back
            texts = ["" if enable_thinking and "</think>" not in t else _strip_think_tags(t) for t in bout.texts]
            tps = float(getattr(bout.stats, "generation_tps", 0.0) or 0.0)
            mem_mb = round(mx.get_peak_memory() / 1048576.0, 1)
            self.stats["batches"] += 1
            self.stats["prompts"] += len(prompts)
            self.stats["last_batch_s"] = round(dt, 2)
            self.stats["last_tps"] = round(tps, 1)
            self.stats["peak_mem_mb"] = mem_mb
            mx.clear_cache()
            return texts, {"wall_s": round(dt, 2), "tps": round(tps, 1), "mem_mb": mem_mb}

    def generate_vision(
        self,
        prompt: str,
        image_path: str,
        max_tokens: int = 130,
        temp: float = 0.75,
        enable_thinking: bool = False,
    ) -> tuple[str, dict]:
        with self._lock:
            if not self.loaded:
                self.load_model()
            formatted = apply_chat_template(
                self.processor,
                self.config,
                prompt,
                num_images=1,
                enable_thinking=enable_thinking,
            )
            t0 = time.time()
            out = generate(
                self.model,
                self.processor,
                formatted,
                image=[image_path],
                max_tokens=max_tokens,
                temperature=temp,
                verbose=False,
            )
            dt = time.time() - t0
            txt = "" if enable_thinking and "</think>" not in out.text else _strip_think_tags(out.text)
            tps = float(getattr(out, "generation_tps", 0.0) or 0.0)
            self.stats["vision_calls"] += 1
            self.stats["peak_mem_mb"] = round(mx.get_peak_memory() / 1048576.0, 1)
            mx.clear_cache()
            return txt, {"wall_s": round(dt, 2), "tps": round(tps, 1)}

