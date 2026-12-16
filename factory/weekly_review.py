"""Weekly growth review without Claude (4 Dec). Run Sundays by .github/workflows/weekly-review.yml.
Computes the last 7 days vs the 7 before from /public/insights, ranks topics by leads, then reach, per reel, moves posting share
from the two weakest to the two strongest topics (0.5 point each, never below the floor), keeps REEL_SHARE (worker) and SHARE
(topics.py) identical and summing to 1.0, writes the review into bank/INSIGHTS.md and sends a Discord summary. A free AI writes the
summary text; the numbers and the changes are plain code.
"""
import os, re, sys, json, time, datetime, urllib.request, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import topics
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
B = "https://artpaisa-autopilot.artpaisa-kerala.workers.dev"
UA = {"User-Agent": "Mozilla/5.0 (rl-kerala-reels weekly)"}
FLOOR, STEP = 0.01, 0.005

CONVERSIONS_TARGET = 10   # Art Paisa (owner, 13 Dec): at least 10 conversions (projects marked Closed) a month, whole account
LEADS_TARGET = 120         # about 4 leads a day (120/month), stretch 8 a day (240/month)
LEADS_STRETCH = 240
TARGET = 8                 # leads a month per topic (120 / 15 topics)

def target_check(posts, now):
    """month-to-date leads per topic vs TARGET, on pace for today's date; behind topics go to bank/PRIORITY.json so the writer
    fills them first."""
    # rolling 30 days, so the check is fair on any date (not reset on the 1st)
    pace = TARGET; mon = "last 30 days"
    g = collections.Counter(); n = collections.Counter()
    for p in posts:
        try: a = now - datetime.datetime.fromisoformat(p["posted_at"].replace("Z", "+00:00")).timestamp()
        except Exception: continue
        if a < 30 * 86400: g[p.get("topic") or "co"] += p.get("leads") or 0; n[p.get("topic") or "co"] += 1
    act = [t for t in topics.SHARE if n[t] >= 5]
    behind = sorted([t for t in act if g[t] < pace], key=lambda t: g[t])
    met = [t for t in act if g[t] >= TARGET]
    json.dump({"month": mon, "pace": round(pace, 1), "behind": behind, "leads": {t: g[t] for t in act}}, open(f"{ROOT}/bank/PRIORITY.json", "w"), indent=1)
    return [f"Target {TARGET} leads/topic in 30 days. Met: {', '.join(met) or 'none yet'}. "
            f"Behind ({len(behind)}): " + ", ".join(f"{t} {g[t]}" for t in behind[:12])]

def learn(posts, age):
    """free AI compares the best and worst judged reels of the last 30 days (hook text, kind, segment, scene, watch, shares, leads)
    and writes bank/LESSONS.md: do / avoid rules the writer adds to every prompt. Plain-code fallback keeps the old file."""
    try:
        import build; hooks = {x["id"]: (x.get("hook") or "").replace("\n", " ") for x in build.load_bank()}
        L = [p for p in posts if age(p) < 30 * 86400 and (p.get("reach") or 0) > 0 and p["id"] in hooks]
        if len(L) < 40: return ["Lessons: not enough judged reels yet"]
        sc = lambda p: (p.get("leads") or 0) * 400 + (p.get("keyword_comments") or 0) * 60 + (p.get("shares") or 0) * 30 + (p.get("reach") or 0)
        L.sort(key=sc); row = lambda p: f"{p.get('topic')}|{p.get('kind')}|{p.get('segment')}|{p.get('scene')}|reach {p.get('reach')}|watch {p.get('avg_watch_s')}|shares {p.get('shares')}|leads {p.get('leads')}| {hooks[p['id']]}"
        data = "BEST:\n" + "\n".join(row(p) for p in L[::-1][:20]) + "\n\nWORST:\n" + "\n".join(row(p) for p in L[:20])
        import ai_router
        out, prov, _ = ai_router.chat([{"role": "user", "content": "These are Malayalam Instagram reels for a business-registration service (Kerala + Gulf Malayalis). Compare BEST with WORST. Return JSON {\"do\": [max 6 short concrete rules for writing hooks and scripts], \"avoid\": [max 5], \"why\": \"one line on what most separates best from worst\"}. Rules must be about writing (hook wording, angle, segment, scene, format), never about prices or promises.\n\n" + data}], json_mode=True, max_tokens=1500, temperature=0.3)
        o = out if isinstance(out, dict) else json.loads(out); do = [str(x) for x in o.get("do", [])][:6]; av = [str(x) for x in o.get("avoid", [])][:5]
        if not do: return ["Lessons: AI gave nothing usable, kept last week's"]
        open(f"{ROOT}/bank/LESSONS.md", "w").write(f"# Lessons {datetime.date.today()} (weekly_review, {prov})\nDO:\n" + "\n".join("- " + x for x in do) + "\nAVOID:\n" + "\n".join("- " + x for x in av) + "\n")
        return ["Why best beat worst: " + str(o.get("why", ""))[:300], "New writing rules: " + "; ".join(do[:3])]
    except Exception as e: return [f"Lessons: skipped ({str(e)[:100]})"]

def story_report(stories):
    """reply stories (5 Dec): replies / follows / reach per design this week"""
    if not stories: return ["Stories: none posted this week"]
    g = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
    for p in stories:
        x = g[(p.get("theme") or "story").replace("story_", "")]; x[0] += 1; x[1] += p.get("reach") or 0; x[2] += p.get("replies") or 0; x[3] += p.get("follows") or 0; x[4] += p.get("leads") or 0
    return ["Stories (design: posts, reach, replies, follows, leads): " + "; ".join(f"{k} {v[0]}, {v[1]}, {v[2]}, {v[3]}, {v[4]}" for k, v in sorted(g.items(), key=lambda kv: -(kv[1][2] + 2 * kv[1][3])))]

def dm_insights():
    """learn from real DM conversations (anonymised by the worker): questions, doubts, drop-off points, what gets numbers.
    Writes bank/DM_INSIGHTS.md; ai_writer puts its content ideas and real questions into every script prompt.
    Bot suggestions go to Discord / ops logs for the Thursday Claude check (the bot itself is never changed automatically)."""
    key = os.environ.get("OPS_KEY")
    if not key: return ["DM insights: skipped (no OPS_KEY)"]
    try:
        d = json.load(urllib.request.urlopen(urllib.request.Request(B + "/ops/dmdigest?days=8", headers={**UA, "x-ops-key": key}), timeout=90))
        items = d.get("items", [])
        if len(items) < 3: return [f"DM insights: only {len(items)} conversations this week, nothing to learn yet"]
        txt = "\n\n".join(f"#{k+1} via {','.join(c['via'])} topic {c['topic']} keywords {','.join(c['kw'])} {'GAVE NUMBER' if c['lead'] else 'no number'}\n" + "\n".join(f"{t['r']}: {t['c']}" for t in c["turns"]) for k, c in enumerate(items))[:60000]
        import ai_router
        out, prov, _ = ai_router.chat([{"role": "user", "content": "These are anonymised Instagram DM conversations between people (Kerala and Gulf Malayalis) and our bot for a business-registration service. Study them and return JSON: "
            '{"questions": [max 10 real questions people ask, in their words, most common first], "doubts": [max 6 worries or objections], "dropoff": "one line: where people stop replying and why", '
            '"number_givers": "one line: what the conversations that ended with a phone number have in common", "content_ideas": [max 8 reel ideas that answer the real questions, each one line], "stories": [max 6 short story seeds based on real situations in these chats, CHANGED so no one can be recognised: swap the city or country, the exact business and any numbers; one line each, e.g. "a bakery owner in Thrissur wants to start exporting but has never done import/export"], '
            '"bot_suggestions": [max 5 concrete improvements to the bot\'s replies]}. Never include names, numbers or anything identifying. Never suggest prices, fees or promises.\n\n' + txt}],
            json_mode=True, max_tokens=2500, temperature=0.3)
        o = out if isinstance(out, dict) else json.loads(out)
        L = lambda k: [str(x) for x in (o.get(k) or [])]
        md = (f"# DM insights {datetime.date.today()} ({len(items)} conversations, {prov})\n\nREAL QUESTIONS (answer these in reels, in these words):\n" + "\n".join("- " + x for x in L("questions")) +
              "\n\nDOUBTS:\n" + "\n".join("- " + x for x in L("doubts")) + f"\n\nWHERE PEOPLE GO QUIET: {o.get('dropoff', '')}\nWHAT NUMBER-GIVERS HAVE IN COMMON: {o.get('number_givers', '')}\n\nSTORY SEEDS (real situations, details changed):\n" + "\n".join("- " + x for x in L("stories")) + "\n\nCONTENT IDEAS:\n" + "\n".join("- " + x for x in L("content_ideas")) +
              "\n\nBOT SUGGESTIONS (for the Thursday Claude check; never applied automatically):\n" + "\n".join("- " + x for x in L("bot_suggestions")) + "\n")
        open(f"{ROOT}/bank/DM_INSIGHTS.md", "w").write(md)
        return [f"DM insights from {len(items)} conversations. Top questions: " + " | ".join(L("questions")[:3]), "Where people go quiet: " + str(o.get("dropoff", ""))[:200], "Bot suggestions: " + " | ".join(L("bot_suggestions")[:3])]
    except Exception as e: return [f"DM insights: skipped ({str(e)[:120]})"]

def main():
    posts = json.load(urllib.request.urlopen(urllib.request.Request(B + "/public/insights", headers=UA), timeout=60)).get("posts", [])
    now = time.time(); day = 86400
    def age(p):
        try: return now - datetime.datetime.fromisoformat(p["posted_at"].replace("Z", "+00:00")).timestamp()
        except Exception: return 1e12
    stories = [p for p in posts if p.get("kind") == "story" and age(p) < 8 * day]
    posts = [p for p in posts if p.get("kind") != "story"]   # stories are judged separately (story_report)
    wk = [p for p in posts if 2.5 * day < age(p) < 9.5 * day]; prev = [p for p in posts if 9.5 * day <= age(p) < 16.5 * day]
    def agg(L):
        g = collections.defaultdict(lambda: [0, 0, 0, 0])
        for p in L: x = g[p.get("topic") or "co"]; x[0] += 1; x[1] += p.get("reach") or 0; x[2] += p.get("leads") or 0; x[3] += p.get("keyword_comments") or 0
        return g
    A, P = agg(wk), agg(prev)
    tot = lambda g, i: sum(v[i] for v in g.values())
    lines = [f"Week reach {tot(A,1):,} vs {tot(P,1):,} before; reels {tot(A,0)} vs {tot(P,0)}; leads {tot(A,2)} vs {tot(P,2)}; keyword comments {tot(A,3)} vs {tot(P,3)}"]
    elig = {t: v for t, v in A.items() if v[0] >= 15 and t in topics.SHARE}
    score = {t: (v[2] / max(1, v[1]) * 1000 * 50 + v[1] / v[0]) for t, v in elig.items()}   # leads count far more than reach
    ranked = sorted(score, key=score.get)
    changes = []
    if len(ranked) >= 6:
        sh = dict(topics.SHARE)
        for weak, strong in zip(ranked[:2], ranked[::-1][:2]):
            if sh[weak] - STEP >= FLOOR: sh[weak] = round(sh[weak] - STEP, 4); sh[strong] = round(sh[strong] + STEP, 4); changes.append(f"{weak} → {strong}")
        d = round(1 - sum(sh.values()), 4); sh["co"] = round(sh["co"] + d, 4)
        if changes:
            tp = f"{ROOT}/factory/topics.py"; s = open(tp).read()
            s = re.sub(r"SHARE = \{[^}]*\}", "SHARE = {" + ", ".join(f'"{k}": {v}' for k, v in sh.items()) + "}", s, count=1); open(tp, "w").write(s)
            wp = f"{ROOT}/worker/src/index.js"; w = open(wp).read()
            w = re.sub(r"const REEL_SHARE = \{[^}]*\}", "const REEL_SHARE = { " + ", ".join(f"{k}: {v}" for k, v in sh.items()) + " }", w, count=1); open(wp, "w").write(w)
    best = sorted(wk, key=lambda p: -(p.get("reach") or 0))[:5]
    lines.append("Top topics: " + ", ".join(f"{t} ({A[t][1]//max(1,A[t][0])}/reel, {A[t][2]} leads)" for t in ranked[::-1][:5]))
    lines.append("Weakest: " + ", ".join(ranked[:3]))
    lines.append("Best reels: " + ", ".join(f"{p['id']} {p.get('reach')}" for p in best))
    lines.append("Share changes: " + (", ".join(changes) if changes else "none (not enough data)"))
    try:   # 5 Dec: the week day by day from the daily checks (ops/logs/daily.jsonl)
        rows = [json.loads(x) for x in open(f"{ROOT}/ops/logs/daily.jsonl")][-14:]
        if rows: lines.append("Day by day (date: leads / keyword comments / median reach / watch / followers): " + "  ".join(f"{r['date'][5:]}: {r['leads_1d']}/{r.get('keyword_comments_1d', 0)}/{r['median_reach']}/{r['watch_s']}/{r.get('followers')}" for r in rows[-7:]))
    except Exception: pass
    lines += target_check(posts, now)
    lines += learn(posts, age)
    lines += story_report(stories)
    lines += dm_insights()
    summary = "\n".join(lines)
    try:
        import ai_router
        out, _, _ = ai_router.chat([{"role": "user", "content": "Write a short, plain-English weekly summary (max 6 lines) for a busy business owner from these numbers. Be honest about drops. End with one suggested action for him that costs nothing (e.g. share a named best reel on WhatsApp, reply to a waiting lead, send a collab DM). Never suggest paid boosts, ads or anything that costs money. Numbers:\n" + summary}], json_mode=False, max_tokens=600, temperature=0.4)
        summary_ai = out.strip()
    except Exception: summary_ai = ""
    with open(f"{ROOT}/bank/INSIGHTS.md", "a") as f:
        f.write(f"\n## Weekly review {datetime.date.today()} (free-AI, factory/weekly_review.py)\n" + summary + "\n")
    msg = "**Weekly review**\n" + (summary_ai + "\n\n" if summary_ai else "") + summary
    print(msg)
    try:   # same text kept in git: ops/logs/YYYY-MM.md (read by the monthly Claude check)
        os.makedirs(os.path.join(ROOT, "ops/logs"), exist_ok=True); import datetime as _d
        with open(os.path.join(ROOT, "ops/logs", _d.date.today().strftime("%Y-%m") + ".md"), "a") as _f: _f.write(f"\n## {_d.datetime.utcnow():%Y-%m-%d %H:%M} UTC  weekly review\n" + msg + "\n")
    except Exception as e: print("log save failed", e)
    hook = os.environ.get("DISCORD_WEBHOOK")
    if hook:
        try: import discord_send; discord_send.send(msg, hook)
        except Exception as e: print("discord failed", e)

if __name__ == "__main__": main()
