"""Daily monitor without Claude (4 Dec): plain checks, a short Discord report, and an alert only when something needs action.
Run by .github/workflows/ops-monitor.yml. Uses OPS_KEY (secret) for the worker's /ops/status when present, the public endpoints,
the GitHub API (GITHUB_TOKEN) for workflow failures, and the manifest for stock runway.
"""
import os, json, time, datetime, urllib.request, collections
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
B = "https://artpaisa-autopilot.artpaisa-kerala.workers.dev"
MAN = "https://shaazamaanshaji10-a11y.github.io/artpaisa-reels/manifest.json"
UA = {"User-Agent": "Mozilla/5.0 (rl-kerala-reels monitor)"}
def get(url, hdr=None, data=None):
    req = urllib.request.Request(url, headers={**UA, **(hdr or {})}, data=data)
    return json.load(urllib.request.urlopen(req, timeout=60))

def past_values(label, n=8):
    """numbers from earlier daily checks in ops/logs (e.g. 'Followers: 720'), newest last"""
    import glob, re
    vals = []
    for f in sorted(glob.glob(os.path.join(ROOT, "ops/logs", "*.md")))[-2:]:
        for m in re.finditer(r"## (\S+) .*daily check[\s\S]*?" + re.escape(label) + r":? (\d+)", open(f).read()): vals.append((m.group(1), int(m.group(2))))
    return vals[-n:]

def performance(posts, ts, now, notes, issues):
    """5 Dec, owner: daily goal tracking and safe automatic optimisation, free AIs only (no Claude).
    Goal (Art Paisa, owner 13 Dec): at least 10 conversions (projects marked Closed on the lead page) a month; about 4 leads a day (150 a month), stretch 10 a day. Daily actions (all reversible): behind-target topics written first (bank/PRIORITY.json),
    writing lessons refreshed when reach or watch time drops, and a free-AI diagnosis with today's focus."""
    import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import weekly_review as W
    day = 86400; out = []
    L = lambda a, b: [p for p in posts if a * day <= now - ts(p) < b * day and p.get("kind") != "story"]
    l1, l7, l30 = (sum(p.get("leads") or 0 for p in L(0, d)) for d in (1, 7, 30))
    act = len({p.get("topic") for p in L(0, 30)}); goal = W.TARGET * max(1, act)
    proj = round(l7 * 30 / 7)
    goal = W.LEADS_TARGET
    out.append(f"Leads: {l1} today, {l7} in 7 days, {l30} in 30 days. Lead goal {goal}/30 days (4 a day; stretch {W.LEADS_STRETCH}) (for {W.CONVERSIONS_TARGET} bookings). On the 7-day pace: ~{proj}/30 days = {proj * 100 // max(1, goal)}% of the lead goal.")
    try:
        oc = (get(B + "/public/insights") or {}).get("outcomes_by_topic") or {}
        closed = sum((v or {}).get("closed", 0) for v in oc.values()); allL = sum(sum((v or {}).values()) for v in oc.values())
        rate = f", close rate {closed * 100 // max(1, allL)}%" if allL else ""
        out.insert(0, f"🎯 CONVERSIONS: {closed} of {W.CONVERSIONS_TARGET} this month{rate} (a project counts when you tap Closed on the lead page)")
    except Exception as e: out.append(f"(conversion count failed: {str(e)[:80]})")
    def med(L_):
        r = sorted(p.get("reach") or 0 for p in L_ if p.get("reach") is not None); w = [p["avg_watch_s"] for p in L_ if p.get("avg_watch_s")]
        return (r[len(r) // 2] if r else 0, sum(w) / len(w) if w else 0)
    (r_now, w_now), (r_prev, w_prev) = med(L(2.5, 5.5)), med(L(9.5, 12.5))
    out.append(f"Median reach {r_now} (a week earlier {r_prev}), watch {w_now:.1f}s (was {w_prev:.1f}s)")
    fol = past_values("Followers"); fnow = next((int(n.split(": ")[1]) for n in notes if n.startswith("Followers: ") and n.split(": ")[1].isdigit()), None)
    if fnow and fol: out.append(f"Followers {fnow}: {fnow - fol[-1][1]:+d} since the last check, {fnow - fol[0][1]:+d} over {len(fol)} checks")
    # 5 Dec: one row per day in ops/logs/daily.jsonl, compared with yesterday and the last 7 days (also read by the weekly review and Claude's Thursday check)
    try:
        num = lambda pre: next((n for n in notes if n.startswith(pre)), "")
        import re as _re
        st = _re.search(r"(\d+) built \+ (\d+) scripts", num("Stock")); kc = sum(p.get("keyword_comments") or 0 for p in L(0, 1))
        row = {"date": (datetime.datetime.utcnow() + datetime.timedelta(hours=5.5)).strftime("%Y-%m-%d"), "posts": len([p for p in posts if now - ts(p) < day]),
               "leads_1d": l1, "leads_7d": l7, "leads_30d": l30, "keyword_comments_1d": kc, "median_reach": r_now, "watch_s": round(w_now, 2),
               "followers": fnow, "built": int(st.group(1)) if st else None, "scripts": int(st.group(2)) if st else None, "goal_pct": proj * 100 // max(1, goal)}
        fp = os.path.join(ROOT, "ops/logs/daily.jsonl"); os.makedirs(os.path.dirname(fp), exist_ok=True)
        rows = [json.loads(x) for x in open(fp)] if os.path.exists(fp) else []
        rows = [r for r in rows if r["date"] != row["date"]] + [row]; open(fp, "w").write("".join(json.dumps(r) + "\n" for r in rows[-400:]))
        prev = rows[-2] if len(rows) > 1 else None
        def dlt(k, fmt="{:+d}"):
            if not prev or prev.get(k) is None or row.get(k) is None: return ""
            v = row[k] - prev[k]; return f" ({fmt.format(round(v, 1) if isinstance(v, float) else v)} vs {prev['date'][5:]})"
        out.insert(0, f"Today vs yesterday: posts {row['posts']}{dlt('posts')}, leads {l1}{dlt('leads_1d')}, keyword comments {kc}{dlt('keyword_comments_1d')}, median reach {r_now}{dlt('median_reach')}, watch {row['watch_s']}s{dlt('watch_s', '{:+.1f}')}, followers {fnow}{dlt('followers')}")
        wk = rows[-7:]
        if len(wk) >= 2: out.insert(1, "Last days (date: leads / reach / watch / followers): " + "  ".join(f"{r['date'][5:]}: {r['leads_1d']}/{r['median_reach'] or '–'}/{r['watch_s'] or '–'}/{r.get('followers') or '–'}" for r in wk) + "  (– = not measured yet)")
    except Exception as e: out.append(f"(daily history failed: {str(e)[:100]})")
    try:   # 6 Dec: trial reels (non-followers first) vs normal reels, same age window
        J = L(2.5, 5.5); tr = sorted(p.get("reach") or 0 for p in J if p.get("trial")); nr = sorted(p.get("reach") or 0 for p in J if not p.get("trial"))
        if tr: out.append(f"Trial reels: {len(tr)} judged, median reach {tr[len(tr)//2]} vs normal {nr[len(nr)//2] if nr else 0}")
    except Exception: pass
    acts = []
    try: out += W.target_check(posts, now); acts.append("behind-target topics set to be written first (bank/PRIORITY.json)")
    except Exception as e: out.append(f"(target check failed: {e})")
    drop = (r_prev and r_now < r_prev * 0.85) or (w_prev and w_now < w_prev * 0.85)
    if drop:
        def age(p): return now - ts(p)
        out += W.learn(posts, age); acts.append("reach/watch dropped 15%+ vs last week: writing lessons refreshed from best vs worst reels")
    # free-AI diagnosis with a small, safe action: up to 3 focus topics moved to the front of the writing queue
    try:
        import ai_router
        try: hist = "".join(open(os.path.join(ROOT, "ops/logs/daily.jsonl")).readlines()[-14:])
        except Exception: hist = ""
        pr = json.load(open(os.path.join(ROOT, "bank/PRIORITY.json")))
        try: les = open(os.path.join(ROOT, "bank/LESSONS.md")).read()[:800]
        except Exception: les = ""
        q = ("Daily check of a faceless Instagram lead engine (Malayalam money-and-opportunity reels for Kerala artists: government schemes for artists, fellowships, scholarships, help for senior artists, PM Vishwakarma for craftspeople, the Kerala welfare fund, Lalithakala Akademi support, copyright, pricing and selling art, commissions and getting programmes). Goal: at least 10 projects (conversions) a month, fed by about 120 leads a month. "
             "Numbers today:\n" + "\n".join(notes + out) + f"\n\nDaily history (one JSON row per day, oldest first; compare today with yesterday and the trend):\n{hist}\n\nTopic leads (30 d): {json.dumps(pr.get('leads', {}))}\n\nCurrent writing lessons:\n{les}\n\n"
             'Return JSON {"verdict": "on track" | "behind" | "off track", "why": one line that compares today with yesterday and the last days, "focus_topics": [up to 3 topic codes from the topic list that deserve extra scripts today], "today": one short line on what the system should focus on, "owner": one short line only if the owner must do something, else ""}. No prices, fees or promises.')
        o, prov, _ = ai_router.chat([{"role": "user", "content": q}], json_mode=True, max_tokens=800, temperature=0.2); o = o if isinstance(o, dict) else json.loads(o)
        ft = [t for t in o.get("focus_topics", []) if t in pr.get("leads", {})][:3]
        if ft:
            pr["behind"] = ft + [t for t in pr.get("behind", []) if t not in ft]; pr["focus_today"] = ft
            json.dump(pr, open(os.path.join(ROOT, "bank/PRIORITY.json"), "w"), indent=1); acts.append("focus topics written first today: " + ", ".join(ft))
        out.append(f"AI verdict ({prov}): {o.get('verdict', '?')}: {o.get('why', '')}")
        if o.get("today"): out.append("Today's focus: " + str(o["today"])[:200])
        if o.get("owner"): issues.append("owner: " + str(o["owner"])[:200])
    except Exception as e: out.append(f"(AI diagnosis skipped: {str(e)[:100]})")
    out.append("Done automatically: " + ("; ".join(acts) if acts else "nothing needed"))
    return out

def main():
    issues, notes = [], []
    now = time.time(); day = 86400
    ins = get(B + "/public/insights"); posts = ins.get("posts", [])
    def ts(p):
        try: return datetime.datetime.fromisoformat(p["posted_at"].replace("Z", "+00:00")).timestamp()
        except Exception: return 0
    last = [p for p in posts if now - ts(p) < day]
    kinds = collections.Counter(p.get("kind") for p in last)
    notes.append(f"Posts in the last 24 h: {len(last)} ({', '.join(f'{k} {v}' for k, v in kinds.most_common())})")
    _age = (datetime.datetime.utcnow() - datetime.datetime(2026, 12, 14)).days   # Art Paisa ramp: 10 / 20 / 30 / up to 44 a day
    PER_DAY = 25 if _age < 3 else 44   # 13 Dec: faster ramp 25/50/limit (Instagram allows ~50 posts a day now)
    if _age >= 1 and len(last) < PER_DAY * 0.6: issues.append(f"only {len(last)} posts in the last 24 h (plan: {PER_DAY} a day)")
    judged = [p for p in posts if 2.5 * day < now - ts(p) < 5.5 * day and p.get("reach") is not None]
    if judged:
        r = sorted(p["reach"] or 0 for p in judged); w = [p["avg_watch_s"] for p in judged if p.get("avg_watch_s")]
        notes.append(f"Reels judged (posted 2.5-5.5 days ago): {len(judged)}, median reach {r[len(r)//2]}, best {r[-1]}, avg watch {sum(w)/len(w):.1f}s" if w else f"judged {len(judged)}")
    leads = [p for p in posts if now - ts(p) < day and (p.get("leads") or 0) > 0]
    notes.append(f"Leads credited to posts of the last 24 h: {sum(p.get('leads') or 0 for p in leads)}")
    # stock runway
    try:
        m = get(MAN); stock = sum(1 for i in m.get("items", []) if not i.get("posted"))
        left = 0
        for v in m.get("bank_left_by_topic", {}).values(): left += v.get("reel_scripts", 0) if isinstance(v, dict) else v
        days = (stock + left) / PER_DAY   # BlueShell: today's planned reels a day
        notes.append(f"Stock: {stock} built + {left} scripts to build ≈ {days:.0f} days")
        if days < 4: issues.append(f"stock runway only {days:.1f} days: check ai-writer and the factory")
    except Exception as e: issues.append(f"manifest unreadable: {e}")
    # workflow failures in the last 24 h
    tok, repo = os.environ.get("GITHUB_TOKEN"), os.environ.get("GITHUB_REPOSITORY")
    if tok and repo:
        try:
            runs = get(f"https://api.github.com/repos/{repo}/actions/runs?per_page=100", {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"})["workflow_runs"]
            recent = [r for r in runs if now - datetime.datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")).timestamp() < day]
            # a failure only counts if that workflow has not succeeded since (runs are newest first)
            fails = collections.Counter()
            for name in {r["name"] for r in recent}:
                rs = [r for r in recent if r["name"] == name]
                for r in rs:
                    if r.get("conclusion") == "success": break
                    if r.get("conclusion") == "failure": fails[name] += 1
            writer = [r for r in recent if r["name"] == "ai-writer" and r.get("conclusion") == "success"]
            notes.append(f"ai-writer successful runs in 24 h: {len(writer)}")
            if fails: issues.append("failed workflows in 24 h: " + ", ".join(f"{k} ×{v}" for k, v in fails.items()))
            if not writer: issues.append("ai-writer did not succeed in the last 24 h")
        except Exception as e: notes.append(f"(GitHub API: {e})")
        # 6 Dec: GitHub sometimes skips scheduled runs (the first Sunday review never fired). Re-start anything overdue.
        DUE = {"weekly-review.yml": 7.3, "translate-guides.yml": 7.5, "factory.yml": 0.5, "ai-writer.yml": 0.25}
        H = {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}; kicked = []
        for wf, lim in DUE.items():
            try:
                rs = get(f"https://api.github.com/repos/{repo}/actions/workflows/{wf}/runs?per_page=1", H)["workflow_runs"]
                last = datetime.datetime.fromisoformat(rs[0]["created_at"].replace("Z", "+00:00")).timestamp() if rs else 0
                if now - last > lim * day:
                    req = urllib.request.Request(f"https://api.github.com/repos/{repo}/actions/workflows/{wf}/dispatches", data=b'{"ref":"main"}', method="POST", headers={**H, "Content-Type": "application/json"})
                    urllib.request.urlopen(req, timeout=30); kicked.append(wf.replace(".yml", ""))
            except Exception as e: notes.append(f"(schedule check {wf}: {str(e)[:60]})")
        if kicked: notes.append("Missed schedules re-started automatically: " + ", ".join(kicked))
    # worker log and followers (needs the ops key)
    key = os.environ.get("OPS_KEY")
    if key:
        try:
            st = get(B + "/ops/status", {"x-ops-key": key}); lg = [str(x) for x in st.get("log", [])]
            tr = st.get("trial") or {}   # 6 Dec: trial reels (shown only to non-followers) are retried daily
            if tr.get("off_since"): notes.append("Trial reels: not available to this account yet" + (f" (Instagram said: {tr['last_error']['e'][:90]})" if tr.get("last_error") else "") + "; retried daily")
            else: notes.append("Trial reels: available, in use")
            # 5 Dec: only real error lines in the last 24 h. Message excerpts ("inbox poll sees ...: So you have an LLP (Limited Li...") are not errors.
            cut = (datetime.datetime.utcnow() + datetime.timedelta(hours=5.5) - datetime.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
            import re as _re
            bad = [l for l in lg if l[:16] >= cut and not _re.search(r"inbox poll sees|inbox poll: \d+ new", l) and _re.search(r"\bERROR\b|\bfailed\b|\bcrash|rate limit|action blocked|\bspam\b", l)]
            if len(bad) >= 5: issues.append(f"{len(bad)} error lines in the worker log, e.g. {bad[0][:160]}")
            f = get(B + "/ops/graph", {"x-ops-key": key, "Content-Type": "application/json"}, json.dumps({"ig": True, "path": "me", "params": {"fields": "followers_count"}}).encode())
            notes.append(f"Followers: {f.get('followers_count')}")
            # 10 Dec: ₹1 lakh/month tracker + lead funnel by reel (owner marks outcomes on the lead page from the Discord alert)
            try:
                LD = get(B + "/ops/leads", {"x-ops-key": key}); mon = datetime.datetime.utcnow().strftime("%Y-%m")
                won = [l for l in LD.values() if l.get("status") == "closed" and l.get("closed_month") == mon]; rev = sum(l.get("amount") or 0 for l in won)
                day = int(datetime.datetime.utcnow().strftime("%d")); pace = rev / max(day, 1) * 30
                notes.append(f"🛥 Bookings this month: {len(won)} of 20; at this pace about {int(len(won) / max(day, 1) * 30)} by month end")
                fun = {}
                for l in LD.values():
                    src = (l.get("source_keyword") or l.get("topic") or "?"); f = fun.setdefault(src, [0, 0, 0, 0, 0])
                    f[0] += 1; f[1] += 1 if l.get("has_phone") else 0; f[2] += 1 if l.get("status") not in ("new", None) else 0; f[3] += 1 if l.get("status") == "closed" else 0; f[4] += l.get("amount") or 0
                top = sorted(fun.items(), key=lambda kv: (-kv[1][4], -kv[1][1]))[:6]
                if top: notes.append("Lead funnel by keyword (chats → numbers → updated → clients → ₹): " + "; ".join(f"{k} {v[0]}→{v[1]}→{v[2]}→{v[3]}→₹{v[4]:,}" for k, v in top))
                stale = sum(1 for l in LD.values() if l.get("has_phone") and l.get("status") in ("new", None))
                if stale: issues.append(f"{stale} lead(s) with a number still not updated: tap 'Update lead' in their Discord alert after the call, so the ₹ tracker stays right")
            except Exception as e: notes.append(f"₹ tracker skipped ({str(e)[:60]})")
            # 7 Dec: daily DM quality check, so the RR Fitness problems can't quietly repeat for anyone
            dd = get(B + "/ops/dmdigest?days=1", {"x-ops-key": key}); probs = []
            BOOKISH = r"അയച്ചുകയറ്റ|ആഗ്രഹിക്കുന്നു|ശരിയായിരിക്കുന്നു|ഇഷ്ടമുള്ളതെത്രയും|താങ്കൾ|അതിനാൽ"
            for c in dd.get("items", []):
                kw = "/".join(c.get("kw") or []) or "chat"
                for t in c.get("turns", []):
                    x = t.get("c", "")
                    if t.get("r") == "bot" and _re.search(BOOKISH, x): probs.append(f"{kw}: stiff Malayalam '{x[:70]}'")
                    if t.get("r") == "bot" and _re.search(r"(number|നമ്പർ)[^?]{0,40}(\[number\]|\d{5})", x): probs.append(f"{kw}: bot read out a phone number")
                    if t.get("r") == "user" and _re.search(r"thanks? for (messaging|contacting) us|we'll get back to you", x, _re.I): probs.append(f"{kw}: a business auto-reply was saved as a message")
            if probs: issues.append(f"DM quality ({len(probs)}): " + "; ".join(sorted(set(probs))[:4]) + " (fix at the Thursday check)")
            else: notes.append("DM quality: no stiff Malayalam, read-out numbers or auto-replies in the last day")
        except Exception as e: issues.append(f"worker status unreadable: {e}")
    else: notes.append("(add the OPS_KEY secret for worker log and follower checks)")
    try: perf = performance(posts, ts, now, notes, issues)
    except Exception as e: perf = [f"(performance check failed: {str(e)[:120]})"]
    msg = ("🔴 Needs attention:\n- " + "\n- ".join(issues) + "\n\n" if issues else "🟢 All good.\n") + "\n".join(notes) + "\n\n📈 Goal & optimisation (daily)\n" + "\n".join(perf)
    print(msg)
    try:   # same text kept in git: ops/logs/YYYY-MM.md (read by the monthly Claude check)
        os.makedirs(os.path.join(ROOT, "ops/logs"), exist_ok=True); import datetime as _d
        with open(os.path.join(ROOT, "ops/logs", _d.date.today().strftime("%Y-%m") + ".md"), "a") as _f: _f.write(f"\n## {_d.datetime.utcnow():%Y-%m-%d %H:%M} UTC  daily check\n" + msg + "\n")
    except Exception as e: print("log save failed", e)
    hook = os.environ.get("DISCORD_WEBHOOK")
    if hook:
        try: import discord_send; discord_send.send("**Daily check**\n" + msg, hook)
        except Exception as e: print("discord failed", e)

if __name__ == "__main__": main()
