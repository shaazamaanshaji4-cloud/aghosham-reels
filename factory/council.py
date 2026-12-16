"""Monthly AI council (11 Dec, owner): once a month, on a weekday, the free AIs read the last 30 days of data
(data/daily/*.json), each proposes changes, they argue (each critiques the others), and a final judge writes ONE decision.
Only that final decision is applied: data/decisions/latest.json (read by the script writer) + KV "council" (read by the poster).
Hard limits: it can only shift weights (posting hours, topics, reel styles, scenes, audiences) by bounded amounts and add
style notes for scripts. It can never change the rules (no prices/offers/free, no licence talk, reels only until 1,000 followers)."""
import glob, json, os, sys, datetime, statistics, collections
sys.path.insert(0, os.path.dirname(__file__))
import ai_router

IST = datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)
MONTH = IST.strftime("%Y-%m")
MAX_SHIFT = 0.30            # no weight moves more than 30% in one month
MIN_POSTS = 60              # below this there is too little data: decision says "keep", only notes

def load():
    files = sorted(glob.glob("data/daily/*.json"))[-31:]
    posts = {}
    leads = None
    for f in files:
        d = json.load(open(f)); ins = d.get("insights", {})
        for p in ins.get("posts", []): posts[p["id"]] = p          # latest numbers win
        leads = ins.get("leads_by_topic") or leads
    return list(posts.values()), leads, len(files)

def table(posts, key):
    g = collections.defaultdict(list)
    for p in posts:
        k = key(p)
        if k is not None: g[str(k)].append(p)
    out = {}
    for k, ps in g.items():
        num = lambda f: [float(p[f]) for p in ps if p.get(f) not in (None, "None")]
        avg = lambda f: round(statistics.mean(num(f)), 2) if num(f) else None
        out[k] = {"posts": len(ps), "reach": avg("reach"), "avg_watch_s": avg("avg_watch_s"), "shares": avg("shares"),
                  "saved": avg("saved"), "keyword_comments": avg("keyword_comments"), "dms": avg("dms"),
                  "leads": sum(int(p.get("leads") or 0) for p in ps)}
    return out

def hour(p):
    t = p.get("posted_at") or ""
    return f"{int(t[11:13]) // 3 * 3:02d}-{int(t[11:13]) // 3 * 3 + 3:02d}h" if len(t) >= 13 else None

SCHEMA = """{
 "hour_weights": {"00-03h": 1.0, "03-06h": 1.0, "06-09h": 1.0, "09-12h": 1.0, "12-15h": 1.0, "15-18h": 1.0, "18-21h": 1.0, "21-24h": 1.0},
 "topic_weights": {"<topic id>": 1.0},
 "kind_weights": {"<reel kind>": 1.0},
 "scene_weights": {"<scene>": 1.0},
 "segment_weights": {"<audience segment>": 1.0},
 "trial_hours": ["00-03h"],
 "style_notes": ["short instruction for the script writer, based on what worked"],
 "reasons": ["one line per change: which numbers made you decide it"]
}
Weights: 1.0 = no change, between 0.7 and 1.3. Leave out keys you have no evidence for."""

RULES = ("You help run @artpaisa.kerala, a Malayalam Instagram page for Kerala artists (government schemes for artists, fellowships, scholarships, help for senior artists, PM Vishwakarma for craftspeople, the Kerala welfare fund, Lalithakala Akademi support, copyright, pricing and selling art, commissions and getting programmes). Goal: 10 projects a month, "
         "about 4 leads a day. Leads and projects matter most, then keyword comments and DMs, then shares and watch time, then reach. "
         "You may NOT change these rules: no prices/offers/'free'/discounts, no promised results, no services we don't offer, no staff, reels only until 1,000 followers. "
         "Only propose changes the numbers support; small samples (under 5 posts) are not evidence.")

def ask(name, msgs):
    out, prov, model = ai_router.chat(msgs, only=[name], temperature=0.4, max_tokens=3000)
    return out, f"{prov}/{model}"

def main():
    posts, leads, days = load()
    data = {"days_of_data": days, "posts": len(posts), "leads_by_topic": leads,
            "by_hour_ist": table(posts, hour), "by_topic": table(posts, lambda p: p.get("topic")),
            "by_kind": table(posts, lambda p: p.get("kind")), "by_scene": table(posts, lambda p: p.get("scene")),
            "by_segment": table(posts, lambda p: p.get("segment")), "by_trial": table(posts, lambda p: p.get("trial"))}
    os.makedirs("data/decisions", exist_ok=True)
    log = {"month": MONTH, "data": data, "rounds": []}
    names = [n for n in ai_router.available() if n not in ("mistral",)][:4]
    if len(posts) < MIN_POSTS or len(names) < 2:
        final = {"keep": True, "reasons": [f"only {len(posts)} posts / {len(names)} AIs: too little to change anything"], "style_notes": []}
    else:
        base = [{"role": "system", "content": RULES}, {"role": "user", "content": "Last 30 days:\n" + json.dumps(data, ensure_ascii=False) + "\n\nPropose changes as JSON:\n" + SCHEMA}]
        props = {}
        for n in names:                                      # round 1: each AI proposes on its own
            try: props[n], who = ask(n, base); log["rounds"].append({"round": 1, "ai": who, "proposal": props[n]})
            except Exception as e: log["rounds"].append({"round": 1, "ai": n, "error": str(e)[:200]})
        crit = {}
        for n in props:                                      # round 2: each AI attacks the others' proposals with the numbers
            others = {k: v for k, v in props.items() if k != n}
            msgs = [{"role": "system", "content": RULES}, {"role": "user", "content": "Data:\n" + json.dumps(data, ensure_ascii=False) +
                    "\n\nYour proposal:\n" + json.dumps(props[n], ensure_ascii=False) + "\n\nOther AIs proposed:\n" + json.dumps(others, ensure_ascii=False) +
                    "\n\nArgue: where are they wrong or right by the numbers? Then give your REVISED proposal in the same JSON schema, plus a key \"critique\": [lines]."}]
            try: crit[n], who = ask(n, msgs); log["rounds"].append({"round": 2, "ai": who, "revised": crit[n]})
            except Exception as e: log["rounds"].append({"round": 2, "ai": n, "error": str(e)[:200]})
        judge = names[0]                                     # round 3: a judge merges into one final decision
        msgs = [{"role": "system", "content": RULES + " You are the judge. Keep only changes that at least two AIs support or that the numbers clearly show."},
                {"role": "user", "content": "Data:\n" + json.dumps(data, ensure_ascii=False) + "\n\nRevised proposals after debate:\n" + json.dumps(crit or props, ensure_ascii=False) + "\n\nFinal decision JSON:\n" + SCHEMA}]
        final, who = ask(judge, msgs); log["rounds"].append({"round": 3, "judge": who, "final": final})
    final = clamp(final); final["month"] = MONTH; final["decided"] = IST.strftime("%Y-%m-%d %H:%M IST")
    log["final"] = final
    json.dump(log, open(f"data/decisions/{MONTH}-debate.json", "w"), ensure_ascii=False, indent=1)
    json.dump(final, open("data/decisions/latest.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(final, ensure_ascii=False)[:1500])

def clamp(f):
    out = {"style_notes": [str(x)[:200] for x in (f.get("style_notes") or [])][:6], "reasons": [str(x)[:200] for x in (f.get("reasons") or [])][:12]}
    for k in ("hour_weights", "topic_weights", "kind_weights", "scene_weights", "segment_weights"):
        v = f.get(k) or {}
        out[k] = {str(a): round(min(1 + MAX_SHIFT, max(1 - MAX_SHIFT, float(b))), 2) for a, b in v.items() if isinstance(b, (int, float))}
    out["trial_hours"] = [h for h in (f.get("trial_hours") or []) if isinstance(h, str)][:4]
    bad = ("price", "offer", "free", "discount", "licen", "registration", "staff", "carousel", "story", "poster")
    out["style_notes"] = [n for n in out["style_notes"] if not any(b in n.lower() for b in bad)]
    if f.get("keep"): out["keep"] = True
    return out

if __name__ == "__main__":
    main()
