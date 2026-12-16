"""Daily automatic re-check of desk scripts (10 Dec; replaces the by-hand weekly read). Every AI-written desk script that is in the
bank, not yet posted and not yet audited in its current wording is checked by desk_check (two different free AIs, every claim
backed by a real FACTS quote). A script that fails goes into bank/OUTDATED.json, so the factory never builds it and drops an
unposted built copy; prune_outdated.py later deletes it from the bank. Verdicts are kept in bank/DESK_AUDIT.json.
Usage: python3 factory/desk_audit.py [--max 40] [--all] [--dry]   (--all also checks hand-written desk scripts)"""
import os, sys, json, hashlib, argparse, urllib.request, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, ai_router, desk_check
from ai_writer import facts
ROOT = build.ROOT; LOG = f"{ROOT}/bank/DESK_AUDIT.json"; OUT = f"{ROOT}/bank/OUTDATED.json"

def text_hash(s): return hashlib.sha1(json.dumps([s["hook"], s["lines"], s["end"], s.get("cap_ml"), s.get("cap_en"), s.get("cap_mg")], ensure_ascii=False).encode()).hexdigest()[:12]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--max", type=int, default=40); ap.add_argument("--all", action="store_true"); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
    if len(ai_router.available()) < 2: print("need at least 2 AI providers; nothing checked"); sys.exit(2)
    try: posted = set(json.load(urllib.request.urlopen(urllib.request.Request("https://artpaisa-autopilot.artpaisa-kerala.workers.dev/public/posted", headers={"User-Agent": "Mozilla/5.0"}), timeout=30)))
    except Exception as e: print("posted list unavailable:", e); posted = set()
    log = json.load(open(LOG)) if os.path.exists(LOG) else {}
    files = {}
    import glob, re
    for f in glob.glob(f"{ROOT}/bank/**/batch*.py", recursive=True):
        for i in re.findall(r"^desk\('([a-z]+\d+)'", open(f, encoding="utf-8").read(), re.M): files[i] = os.path.basename(f)
    todo = [s for s in build.load_bank() if s["kind"] == "desk" and s["id"] not in posted and (a.all or files.get(s["id"], "").startswith("batch_ai"))
            and log.get(s["id"], {}).get("h") != text_hash(s)][:a.max]
    print(f"desk scripts to check: {len(todo)}")
    bytopic = {}
    for s in todo: bytopic.setdefault(s["topic"], []).append(s)
    failed = []
    for t, ss in bytopic.items():
        for k in range(0, len(ss), 3):   # small groups keep each answer short
            grp = ss[k:k + 3]
            res = desk_check.check(facts(t), [dict(s, lines=[l[2] for l in s["lines"]]) for s in grp])
            for s, (ok, why, by) in zip(grp, res):
                if not by or "need 2" in why: print(f"{s['id']}: not checked ({why})"); continue
                log[s["id"]] = dict(h=text_hash(s), ok=ok, why=why[:400], by=by, day=time.strftime("%Y-%m-%d"))
                print(f"{s['id']}: {'OK' if ok else 'FAIL'} {why[:300]}")
                if not ok: failed.append(s["id"])
    if a.dry: print("dry run: nothing written"); return
    json.dump(log, open(LOG, "w"), ensure_ascii=False, indent=1)
    if failed:
        o = json.load(open(OUT)); o["ids"] = sorted(set(o["ids"]) | set(failed))
        json.dump(o, open(OUT, "w"), ensure_ascii=False, indent=1)
    print(f"done: {len(failed)} blocked: {', '.join(failed)}")
    with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a") as g: g.write(f"failed={len(failed)}\nids={' '.join(failed)}\n")

if __name__ == "__main__": main()
