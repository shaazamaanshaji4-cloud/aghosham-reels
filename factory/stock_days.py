"""Days of reel stock per topic (29 Nov night, owner: "make sure the stock and the backup are always filled").
Stock = built, not-yet-posted reels in the live manifest + unbuilt scripts in the bank (tips, news etc. excluded).
Days = stock / reels the topic posts a day (today's limit x SHARE). Run: python3 factory/stock_days.py   (needs git access to the
'library' branch; falls back to manifest.json in the current folder). Topics under 5 days go FIRST in the refill plan."""
import json, os, subprocess, sys, collections
sys.path.insert(0, os.path.dirname(__file__)); sys.argv = sys.argv[:1]
import build, topics
REELS_A_DAY = int(os.environ.get("REELS_A_DAY", "10"))   # monitor 4 Dec: the live plan posts ~81 story reels a day (its plan reads quota_total 100 and Instagram still accepts ~93 posts / 24 h); set 38 if it drops to the 50-post plan
SPECIAL = {"tip", "news", "opportunity", "correction", "thanks"}
try:
    subprocess.run(["git", "fetch", "-q", "origin", "library", "--depth", "1"], check=True, cwd=os.path.dirname(__file__))
    man = json.loads(subprocess.run(["git", "show", "FETCH_HEAD:manifest.json"], capture_output=True, text=True, check=True, cwd=os.path.dirname(__file__)).stdout)
except Exception:
    man = json.load(open("manifest.json"))
ids = {i["id"] for i in man.get("items", [])}
top = lambda s: s.get("topic") or "co"
built = collections.Counter(top(i) for i in man.get("items", []) if not i.get("posted") and i.get("theme") not in SPECIAL)
unbuilt = collections.Counter(top(s) for s in build.load_bank() if s["id"] not in ids and s.get("theme") not in SPECIAL)
rows = sorted(((built[t] + unbuilt[t]) / max(REELS_A_DAY * sh, 0.5), t, REELS_A_DAY * sh, built[t], unbuilt[t]) for t, sh in topics.SHARE.items())
print(f"Reel stock per topic (at ~{REELS_A_DAY} story reels a day). Note: the manifest's 'posted' flag can lag a day, so built counts may be slightly high.")
for days, t, d, b, u in rows:
    print(f"{'LOW ' if days < 5 else '    '}{t:9} {d:4.1f}/day  built {b:3}  unbuilt {u:4}  -> {days:5.1f} days")
print("LOW (under 5 days):", ", ".join(t for days, t, *_ in rows if days < 5) or "none")
