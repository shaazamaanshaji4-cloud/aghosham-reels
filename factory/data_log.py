"""Daily data log (11 Dec, owner): every post's numbers, every lead count, the slot report and the posting plan are saved
to data/daily/<date>.json in git, so the monthly AI council (factory/council.py) can decide from real history, without Claude."""
import json, os, urllib.request, datetime
W = "https://artpaisa-autopilot.artpaisa-kerala.workers.dev"
def get(path):
    with urllib.request.urlopen(urllib.request.Request(W + path, headers={"User-Agent": "artpaisa-data-log"}), timeout=60) as r: return json.load(r)
day = (datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d")
d = {"day": day, "insights": get("/public/insights")}
k = os.environ.get("DASH_KEY", "")
if k:
    try: d["private"] = get(f"/dash/log?k={k}")   # plan + recent system log (no phone numbers)
    except Exception as e: d["private_error"] = str(e)[:120]
os.makedirs("data/daily", exist_ok=True)
json.dump(d, open(f"data/daily/{day}.json", "w"), ensure_ascii=False, indent=1)
print("saved", day, len(d["insights"].get("posts", [])), "posts")
