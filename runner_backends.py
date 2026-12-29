"""
Pluggable model backends for Zen Garden.

ZEN_BACKEND=mlx    (default) LFM3-VL-2B on Apple Silicon via model_runner.LFMRunner
ZEN_BACKEND=mock   deterministic-ish offline generator (Linux / CI / UI work, no weights)
ZEN_BACKEND=openai any OpenAI-compatible /v1/chat/completions server
                   (OPENAI_BASE_URL, OPENAI_API_KEY, ZEN_REMOTE_MODEL)
                   ZEN_REMOTE_EXTRA_BODY: JSON merged into every request, e.g. to stop a
                   reasoning model spending the token budget on thinking:
                   {"chat_template_kwargs": {"enable_thinking": false}}
                   ZEN_REMOTE_RPM: stay under a requests-per-minute quota (0 = no pacing).
                   A 429 with Retry-After is always waited out.

All backends expose: loaded, stats, model_name, load_model(),
generate_batch_text(prompts, ...) and generate_vision(prompt, image_path, ...).
"""
import base64
import json
import mimetypes
import os
import random
import re
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor


def _new_stats() -> dict:
    return {"batches": 0, "prompts": 0, "vision_calls": 0, "last_batch_s": 0.0,
            "last_tps": 0.0, "peak_mem_mb": 0.0}


class MockRunner:
    """Offline stand-in that follows the engine's reply formats. Not a language model."""

    model_name = "mock"
    _THOUGHTS = [
        "The kettle lid is rattling again.", "I counted the pebbles twice and got two answers.",
        "Someone moved my cushion.", "That cloud looks like a badly folded letter.",
        "The moss on the third boulder has spread.", "I should ask about the missing ladle.",
    ]
    _SAYS = [
        "Did anyone else hear the bridge creak?", "I am not saying it was the cat.",
        "This tea tastes of last Tuesday.", "Mind the gravel, please.",
        "I found a pebble shaped like an ear.", "Nine. I checked.",
    ]
    _ACTS = [
        "rake the sand", "brew a fresh pot", "sip tea", "feed the koi", "repair the chime",
        "pet Mochi", "study the noticeboard", "pin_note: Lost: one wooden ladle.", "sit and watch",
    ]

    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.loaded = False
        self.stats = _new_stats()

    def load_model(self):
        self.loaded = True

    def _reply(self, prompt: str) -> str:
        r = self.rng
        if "HEADLINE:" in prompt:
            return ("HEADLINE: Ladle Still At Large\nSUMMARY: Tea was brewed and doubted. "
                    "The koi declined to be counted.\nPOEM: wet gravel / one paw print / nobody confesses")
        if "ONE short spoken line" in prompt or "回一句" in prompt or "一句简短的话回答" in prompt:
            return r.choice(self._SAYS)
        choice = None
        if "slack_off" in prompt:
            choice = r.choices(["work", "slack_off", "nap"], [6, 3, 1])[0]
        elif "go_to_work" in prompt:
            choice = r.choices(["go_to_work", "skip_work", "play_hooky"], [8, 1, 1])[0]
        if choice:
            return f"THOUGHT: {r.choice(self._THOUGHTS)}\nMOVE: stay\nACTION: {choice}\nSAY: SILENT"
        if "MOVE:" not in prompt:
            return r.choice(self._THOUGHTS)
        m = re.search(r"(?:Zones|可去区域)\s*[:：]\s*(.+)", prompt)
        zones = re.findall(r"[a-z]+_[a-z]+", m.group(1)) if m else []
        move = r.choice(zones) if zones and r.random() < 0.3 else "stay"
        say = r.choice(self._SAYS) if r.random() < 0.55 else "SILENT"
        return (f"THOUGHT: {r.choice(self._THOUGHTS)}\nMOVE: {move}\n"
                f"ACTION: {r.choice(self._ACTS)}\nSAY: {say}")

    def generate_batch_text(self, prompts, max_tokens=120, temp=0.85, top_p=0.92, enable_thinking=False):
        if not prompts:
            return [], {"wall_s": 0.0, "tps": 0.0}
        self.loaded = True
        self.stats["batches"] += 1
        self.stats["prompts"] += len(prompts)
        return [self._reply(p) for p in prompts], {"wall_s": 0.0, "tps": 0.0}

    def generate_vision(self, prompt, image_path, max_tokens=130, temp=0.75, enable_thinking=False):
        self.stats["vision_calls"] += 1
        return self._reply(prompt), {"wall_s": 0.0, "tps": 0.0}


class OpenAIRunner:
    """OpenAI-compatible remote backend (A/B arena, or non-Mac hosts)."""

    def __init__(self, base_url: str, model: str, api_key: str = "", timeout: float = 0,
                 extra_body: dict | None = None, think_extra_body: dict | None = None,
                 retries: int = 3, backoff: float = 2.0, rpm: int = 0, max_workers: int = 6):
        self.base_url = base_url.rstrip("/")
        self.model_name = model
        self.api_key = api_key
        self.timeout = timeout or float(os.environ.get("ZEN_REMOTE_TIMEOUT", "90"))
        self.extra_body = extra_body or {}
        self.think_extra_body = think_extra_body or {}
        self.retries, self.backoff = retries, backoff
        self.rpm = rpm
        self.max_workers = max(1, int(max_workers))
        self._sent: list[float] = []
        self._pace_lock = threading.Lock()
        self.loaded = False
        self.stats = _new_stats()

    def load_model(self):
        self.loaded = True

    def _pace(self):
        """Sliding one-minute window shared by all threads."""
        if self.rpm <= 0:
            return
        with self._pace_lock:
            while True:
                now = time.monotonic()
                self._sent = [t for t in self._sent if now - t < 60]
                if len(self._sent) < self.rpm:
                    self._sent.append(now)
                    return
                time.sleep(60.5 - (now - self._sent[0]))

    def _post(self, req) -> dict:
        """One request; rate limits, gateway errors and dropped connections are retried."""
        for attempt in range(self.retries + 1):
            wait = self.backoff * (attempt + 1)
            self._pace()
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    return json.loads(r.read().decode())
            except urllib.error.HTTPError as e:
                if attempt == self.retries or (e.code != 429 and e.code < 500):
                    raise
                try:  # the server knows when the quota window reopens
                    wait = max(wait, min(65.0, float(e.headers.get("Retry-After"))) + 1) if wait else 0
                except (TypeError, ValueError):
                    pass
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                if attempt == self.retries:
                    raise
            time.sleep(wait)

    def _chat_with_usage(self, content, max_tokens, temp, top_p, enable_thinking=False) -> tuple[str, int]:
        extra = dict(self.extra_body)
        mt = max_tokens
        if enable_thinking and self.think_extra_body:
            extra.update(self.think_extra_body)
            mt = max(mt, 380)
        body = {"model": self.model_name, "messages": [{"role": "user", "content": content}],
                "max_tokens": mt, "temperature": temp, "top_p": top_p, **extra}
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        req = urllib.request.Request(f"{self.base_url}/chat/completions",
                                     data=json.dumps(body).encode(), headers=headers, method="POST")
        out = self._post(req)
        text = out["choices"][0]["message"].get("content") or ""
        comp_toks = int((out.get("usage") or {}).get("completion_tokens") or 0)
        if "<think>" in text and "</think>" not in text:  # ran out of tokens while reasoning
            return "", comp_toks
        return text.split("</think>", 1)[-1].strip(), comp_toks

    def _chat(self, content, max_tokens, temp, top_p, enable_thinking=False) -> str:
        text, _ = self._chat_with_usage(content, max_tokens, temp, top_p, enable_thinking=enable_thinking)
        return text

    def _poll_local_mem_mb(self) -> float:
        """Read phys_footprint_gb from a local fermion serve /health endpoint if available."""
        try:
            health_url = re.sub(r"/v1/?$", "", self.base_url) + "/health"
            with urllib.request.urlopen(health_url, timeout=1.5) as r:
                h = json.loads(r.read().decode())
            gb = h.get("phys_footprint_gb") or h.get("resident_gb")
            if isinstance(gb, (int, float)) and gb > 0:
                return round(float(gb) * 1024.0, 1)
        except Exception:
            pass
        return 0.0

    def generate_batch_text(self, prompts, max_tokens=120, temp=0.85, top_p=0.92, enable_thinking=False):
        if not prompts:
            return [], {"wall_s": 0.0, "tps": 0.0}
        t0 = time.time()
        errors: list[Exception] = []

        def one(prompt):
            try:
                return self._chat_with_usage(prompt, max_tokens, temp, top_p, enable_thinking=enable_thinking)
            except Exception as e:  # one lost reply must not throw away the others
                errors.append(e)
                return "", 0

        with ThreadPoolExecutor(max_workers=min(self.max_workers, len(prompts))) as ex:
            results = list(ex.map(one, prompts))
        texts = [r[0] for r in results]
        tot_toks = sum(r[1] for r in results)
        if len(errors) == len(prompts):
            raise errors[0]
        if errors:
            print(f"[zen-garden] {len(errors)}/{len(prompts)} requests failed: {errors[0]}", flush=True)
        dt = round(time.time() - t0, 2)
        tps = round(tot_toks / dt, 1) if dt > 0 and tot_toks > 0 else 0.0
        self.loaded = True
        self.stats["batches"] += 1
        self.stats["prompts"] += len(prompts)
        self.stats["last_batch_s"] = dt
        self.stats["last_tps"] = tps
        mem = self._poll_local_mem_mb()
        if mem > 0:
            self.stats["peak_mem_mb"] = mem
        return texts, {"wall_s": dt, "tps": tps}

    def generate_vision(self, prompt, image_path, max_tokens=130, temp=0.75, enable_thinking=False):
        mime = mimetypes.guess_type(image_path)[0] or "image/png"
        with open(image_path, "rb") as f:
            url = f"data:{mime};base64,{base64.b64encode(f.read()).decode()}"
        t0 = time.time()
        text, toks = self._chat_with_usage(
            [{"type": "text", "text": prompt}, {"type": "image_url", "image_url": {"url": url}}],
            max_tokens, temp, 0.92, enable_thinking=enable_thinking,
        )
        dt = round(time.time() - t0, 2)
        tps = round(toks / dt, 1) if dt > 0 and toks > 0 else 0.0
        self.stats["vision_calls"] += 1
        return text, {"wall_s": dt, "tps": tps}


class HybridRunner:
    """Dual-brain runner: fast text brain (e.g. Neutrino-2 26.4B via fermion serve) + lazy MLX Vision eyes (LFM3-VL-2B)."""

    def __init__(self, text_runner: OpenAIRunner, vision_factory):
        self.text_runner = text_runner
        self._vision_factory = vision_factory
        self._vision_runner = None
        self._vision_lock = threading.Lock()
        self.model_name = f"{text_runner.model_name} + LFM3-VL"
        self.loaded = False
        self.stats = _new_stats()

    def load_model(self):
        self.text_runner.load_model()
        mem = self.text_runner._poll_local_mem_mb()
        if mem > 0:
            self.text_runner.stats["peak_mem_mb"] = mem
            self.stats["peak_mem_mb"] = mem
        self.loaded = True

    def _get_vision(self):
        with self._vision_lock:
            if self._vision_runner is None:
                vr = self._vision_factory()
                vr.load_model()
                self._vision_runner = vr
            return self._vision_runner

    def _sync_stats(self):
        ts = self.text_runner.stats
        self.stats["batches"] = ts["batches"]
        self.stats["prompts"] = ts["prompts"]
        self.stats["last_batch_s"] = ts["last_batch_s"]
        self.stats["last_tps"] = ts["last_tps"]
        v_mem = self._vision_runner.stats.get("peak_mem_mb", 0.0) if self._vision_runner else 0.0
        self.stats["peak_mem_mb"] = round(ts.get("peak_mem_mb", 0.0) + v_mem, 1)

    def generate_batch_text(self, prompts, max_tokens=120, temp=0.85, top_p=0.92, enable_thinking=False):
        texts, info = self.text_runner.generate_batch_text(
            prompts, max_tokens=max_tokens, temp=temp, top_p=top_p, enable_thinking=enable_thinking
        )
        self.loaded = True
        self._sync_stats()
        return texts, info

    def generate_vision(self, prompt, image_path, max_tokens=130, temp=0.75, enable_thinking=False):
        vr = self._get_vision()
        text, info = vr.generate_vision(
            prompt, image_path, max_tokens=max_tokens, temp=temp, enable_thinking=enable_thinking
        )
        self.stats["vision_calls"] += 1
        self._sync_stats()
        return text, info


def create_runner(model_path: str, backend: str = ""):
    backend = (backend or os.environ.get("ZEN_BACKEND", "mlx")).lower()
    if backend == "mock":
        return MockRunner()
    if backend == "openai":
        return OpenAIRunner(
            os.environ.get("OPENAI_BASE_URL", "http://127.0.0.1:8000/v1"),
            os.environ.get("ZEN_REMOTE_MODEL", "local-model"),
            os.environ.get("OPENAI_API_KEY", ""),
            extra_body=json.loads(os.environ.get("ZEN_REMOTE_EXTRA_BODY") or "{}"),
            think_extra_body=json.loads(os.environ.get("ZEN_REMOTE_THINK_BODY") or "{}"),
            rpm=int(os.environ.get("ZEN_REMOTE_RPM") or 0),
            max_workers=int(os.environ.get("ZEN_REMOTE_WORKERS") or 6),
        )
    if backend == "hybrid":
        text_runner = OpenAIRunner(
            os.environ.get("OPENAI_BASE_URL", "http://127.0.0.1:18301/v1"),
            os.environ.get("ZEN_REMOTE_MODEL", "neutrino-2"),
            os.environ.get("OPENAI_API_KEY", ""),
            timeout=float(os.environ.get("ZEN_REMOTE_TIMEOUT", "120")),
            extra_body=json.loads(os.environ.get("ZEN_REMOTE_EXTRA_BODY") or '{"reasoning_effort": "none"}'),
            think_extra_body=json.loads(os.environ.get("ZEN_REMOTE_THINK_BODY") or '{"reasoning_effort": "low"}'),
            rpm=int(os.environ.get("ZEN_REMOTE_RPM") or 0),
            max_workers=int(os.environ.get("ZEN_REMOTE_WORKERS") or 2),
        )
        def _make_vision():
            from model_runner import LFMRunner
            return LFMRunner(model_path)
        return HybridRunner(text_runner, _make_vision)
    if backend == "mlx":
        from model_runner import LFMRunner  # imports MLX; Apple Silicon only
        return LFMRunner(model_path)
    raise ValueError(f"Unknown ZEN_BACKEND: {backend}")
