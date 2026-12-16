"""Free-AI router (4 Dec): one chat() call that tries free AI providers in order and moves to the next on any
error, rate limit, quota, timeout or unusable answer. Every provider is optional: it is used only when its key
(a GitHub secret, passed in as an environment variable) is present.

Order: AI_ORDER env (comma list of provider names) or DEFAULT_ORDER. Model per provider: <NAME>_MODEL env
overrides the default below (free model names change; update them here or via env without touching the code).
Usage today is counted in ai_usage.json (in the working dir) so a provider that hit its daily cap is skipped.
"""
import os, json, time, urllib.request, urllib.error, datetime

# name: (env key, OpenAI-compatible base URL, default model, extra headers)
PROVIDERS = {
    "gemini":     ("GEMINI_API_KEY", "https://generativelanguage.googleapis.com/v1beta/openai", "auto", {}),
    "groq":       ("GROQ_API_KEY", "https://api.groq.com/openai/v1", "auto", {}),
    "openrouter": ("OPENROUTER_API_KEY", "https://openrouter.ai/api/v1", "auto:free", {"HTTP-Referer": "https://github.com/shaazamaanshaji10-a11y/artpaisa-reels", "X-Title": "rl-kerala-reels"}),
    "mistral":    ("MISTRAL_API_KEY", "https://api.mistral.ai/v1", "auto", {}),
    "nvidia":     ("NVIDIA_API_KEY", "https://integrate.api.nvidia.com/v1", "auto", {}),
    "cloudflare": ("CF_AI_TOKEN", "https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}/ai/v1", "@cf/meta/llama-3.3-70b-instruct-fp8-fast", {}),
    "xai":        ("XAI_API_KEY", "https://api.x.ai/v1", "grok-3-mini", {}),
    "zai":        ("ZAI_API_KEY", "https://api.z.ai/api/paas/v4", "glm-4.7-flash,glm-4.5-flash", {}),
    "cohere":     ("COHERE_API_KEY", "https://api.cohere.ai/compatibility/v1", "command-a-03-2025", {}),
    "github":     ("GH_MODELS_TOKEN", "https://models.github.ai/inference", "openai/gpt-4.1", {}),   # 15 Dec: free GitHub Models via the workflow token (no signup)
    "sarvam":     ("SARVAM_API_KEY", "https://api.sarvam.ai/v1", "sarvam-105b", {}),   # 15 Dec: Indian, Malayalam-native, free per token
    "sambanova":  ("SAMBANOVA_API_KEY", "https://api.sambanova.ai/v1", "Meta-Llama-3.3-70B-Instruct", {}),
}
DEFAULT_ORDER = ["sarvam", "groq", "openrouter", "zai", "gemini", "mistral", "nvidia", "cohere", "xai", "cloudflare"]
USAGE = os.environ.get("AI_USAGE_FILE", "ai_usage.json")
DAILY_CAP = int(os.environ.get("AI_DAILY_CAP", "400"))   # calls per provider per day, a safety net under free limits

def available():
    order = [x.strip() for x in (os.environ.get("AI_ORDER") or ",".join(DEFAULT_ORDER)).split(",") if x.strip()]
    return [p for p in order if p in PROVIDERS and os.environ.get(PROVIDERS[p][0])]

def _usage():
    today = datetime.date.today().isoformat()
    try: u = json.load(open(USAGE))
    except Exception: u = {}
    if u.get("day") != today: u = {"day": today, "calls": {}, "fails": {}}
    return u

def _save(u):
    try: json.dump(u, open(USAGE, "w"))
    except Exception: pass

UA = {"User-Agent": "Mozilla/5.0 (rl-kerala-reels ai-writer)", "Accept": "application/json"}   # Groq's Cloudflare blocks the default Python agent (error 1010)
# "auto": list the provider's models and take the first that matches these preferences (free model names change often)
PREF = {"gemini": ["gemini-3.5-flash", "gemini-3-flash", "gemini-flash-latest", "gemini-2.5-flash", "flash"],
        "groq": ["gpt-oss-120b", "kimi-k2", "qwen3-32b", "llama-3.3-70b", "llama-4-maverick", "llama-4-scout", "gpt-oss-20b"],   # 16 Dec: each Groq model has its own daily token limit; walk through them
        "mistral": ["mistral-medium-latest", "mistral-small-latest", "mistral-large-latest"],
        "nvidia": ["deepseek-v3", "qwen3", "llama-4-maverick", "gpt-oss-120b", "llama-3.3-nemotron", "mistral-large"]}
_auto = {}
def _auto_models(name, base, key, hdr):
    if name in _auto: return _auto[name]
    req = urllib.request.Request(base + "/models", headers={"Authorization": f"Bearer {key}", **UA, **hdr})
    ids = [m.get("id", "") for m in json.load(urllib.request.urlopen(req, timeout=30)).get("data", [])]
    ids = [i[len("models/"):] if i.startswith("models/") else i for i in ids]
    bad = ("embed", "vision", "tts", "whisper", "guard", "image", "audio", "rerank", "ocr", "moderation", "live", "preview-tts", "lite-preview")
    out = []
    for p in PREF.get(name, []):
        out += [i for i in ids if p in i and i not in out and not any(b in i for b in bad)]
    _auto[name] = out[:7 if name == "groq" else 3] or ids[:2]
    return _auto[name]

_or_free = None
def _openrouter_free(key):
    """pick a currently free OpenRouter model, largest context first"""
    global _or_free
    if _or_free: return _or_free
    req = urllib.request.Request("https://openrouter.ai/api/v1/models", headers={"Authorization": f"Bearer {key}", **UA})
    data = json.load(urllib.request.urlopen(req, timeout=30)).get("data", [])
    free = [m for m in data if m.get("id", "").endswith(":free")]
    pref = ["deepseek", "qwen", "llama-3.3", "gemma", "mistral"]
    free.sort(key=lambda m: (next((i for i, p in enumerate(pref) if p in m["id"]), 99), -(m.get("context_length") or 0)))
    _or_free = [m["id"] for m in free[:3]]
    return _or_free

def _call(name, messages, json_mode, max_tokens, temperature, timeout):
    env, base, model, hdr = PROVIDERS[name]
    key = os.environ[env]
    model = os.environ.get(name.upper() + "_MODEL", model)
    base = base.replace("{CF_ACCOUNT_ID}", os.environ.get("CF_ACCOUNT_ID", ""))
    models = _openrouter_free(key) if model == "auto:free" else _auto_models(name, base, key, hdr) if model == "auto" else [m.strip() for m in model.split(",")]
    last = None
    for m in models:
        body = {"model": m, "messages": messages, "max_tokens": max_tokens, "temperature": temperature}
        if name == "gemini": body["reasoning_effort"] = "low"; body["max_tokens"] = max(max_tokens, 4000)   # thinking tokens count against max_tokens
        if name == "nvidia": timeout = min(timeout, 90)
        if name == "sarvam": body["reasoning_effort"] = "low"; body["max_tokens"] = max(max_tokens, 9000); body["frequency_penalty"] = 0.3   # 15 Dec: long Malayalam JSON was cut off
        if json_mode and name not in ("cohere", "sarvam"): body["response_format"] = {"type": "json_object"}   # 15 Dec: Sarvam json mode runs away into blank lines
        req = urllib.request.Request(base + "/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", **({"api-subscription-key": key} if name == "sarvam" else {}), **UA, **hdr})
        try:
            r = json.load(urllib.request.urlopen(req, timeout=timeout))
            txt = r["choices"][0]["message"]["content"] or ""
            if txt.strip(): return txt, m
            last = RuntimeError("empty answer")
        except urllib.error.HTTPError as e:
            last = RuntimeError(f"HTTP {e.code}: {e.read()[:300]!r}")
            if e.code == 400 and json_mode and "response_format" in body:   # some models refuse json mode: retry once without it
                body.pop("response_format")
                try:
                    r = json.load(urllib.request.urlopen(urllib.request.Request(req.full_url, data=json.dumps(body).encode(), headers=dict(req.header_items())), timeout=timeout))
                    txt = r["choices"][0]["message"]["content"] or ""
                    if txt.strip(): return txt, m
                except Exception as e2: last = e2
        except Exception as e: last = e
    raise last or RuntimeError("no model")

def parse_json(txt):
    t = txt.strip()
    if t.startswith("```"): t = t.split("\n", 1)[1].rsplit("```", 1)[0]
    a, b = t.find("{"), t.rfind("}")
    try: return json.loads(t[a:b + 1])
    except Exception: return json.loads(t[a:b + 1], strict=False)   # 15 Dec: Sarvam puts raw newlines inside strings

def chat(messages, json_mode=True, max_tokens=6000, temperature=0.8, timeout=180, validate=None, only=None):
    """Returns (answer, provider, model). answer is a dict when json_mode. Raises RuntimeError if every provider failed."""
    u = _usage(); errors = []
    for name in (only or available()):
        if u["calls"].get(name, 0) >= DAILY_CAP: errors.append(f"{name}: daily cap"); continue
        t0 = time.time()
        try:
            txt, model = _call(name, messages, json_mode, max_tokens, temperature, timeout)
            u["calls"][name] = u["calls"].get(name, 0) + 1; _save(u)
            try: out = parse_json(txt) if json_mode else txt
            except Exception: raise ValueError(f"{model} gave non-JSON ({len(txt)} chars, ends {txt[-160:]!r}): {txt[:120]!r}")
            if validate: validate(out)
            print(f"[ai] {name} ({model}) answered in {time.time() - t0:.0f}s", flush=True)
            return out, name, model
        except Exception as e:
            u["fails"][name] = u["fails"].get(name, 0) + 1; _save(u)
            errors.append(f"{name}: {str(e)[:200]}"); print(f"[ai] {name} failed: {str(e)[:200]}", flush=True)
    raise RuntimeError("all AI providers failed: " + " | ".join(errors))

if __name__ == "__main__":   # quick probe: python3 factory/ai_router.py
    print("providers with keys:", available())
    for p in available():
        try:
            out, name, model = chat([{"role": "user", "content": 'Reply as JSON {"ml": "<one short friendly Malayalam sentence telling a small business owner to register on Udyam>"}'}], only=[p], max_tokens=300)
            print(f"OK {name} {model}: {out}")
        except Exception as e: print(f"FAIL {p}: {e}")
