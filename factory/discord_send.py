"""Send any length of text to Discord (6 Dec, owner): long messages are split at line breaks into parts of < 1900 characters,
numbered (1/3), (2/3)..., and sent in order, never cut off."""
import json, os, time, urllib.request

def parts(text, size=1900):
    out, cur = [], ""
    for line in str(text).split("\n"):
        while len(line) > size:   # a single very long line: split at a space
            cut = line.rfind(" ", 0, size) if line.rfind(" ", 0, size) > size // 2 else size
            if cur: out.append(cur); cur = ""
            out.append(line[:cut]); line = line[cut:].lstrip()
        if len(cur) + len(line) + 1 > size: out.append(cur); cur = line
        else: cur = (cur + "\n" + line) if cur else line
    if cur: out.append(cur)
    return [f"({i + 1}/{len(out)}) " + p if len(out) > 1 else p for i, p in enumerate(out)]

def send(text, hook=None):
    hook = hook or os.environ.get("DISCORD_WEBHOOK")
    if not hook: return 0
    n = 0
    for p in parts(text):
        try:
            urllib.request.urlopen(urllib.request.Request(hook, data=json.dumps({"content": p}).encode(), headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}), timeout=20); n += 1
        except Exception as e: print("discord send failed:", e)
        time.sleep(1)   # keep the order and stay under Discord's rate limit
    return n
