"""Free-AI news watch (4 Dec): replaces the Claude news task. Run daily by .github/workflows/ai-news.yml.
Reads official feeds (PIB = Press Information Bureau, RBI), keeps items from the last 48 hours, asks a free AI which ones matter
to our audience, then writes at most 2 news reels per run grounded ONLY in the official text (Tier A rule), checked by a second
AI and by check_bank. Logs every run in bank/NEWS_LOG.md. Corrections and conflicts are left to the owner / Claude (Discord alert).
"""
import os, re, sys, json, html, datetime, urllib.request, email.utils
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import topics, ai_router, ai_writer
ROOT = ai_writer.ROOT
FEEDS = [("PIB", "https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3"),
         ("RBI", "https://www.rbi.org.in/pressreleases_rss.xml"),
         ("RBI notifications", "https://www.rbi.org.in/notifications_rss.xml")]
UA = {"User-Agent": "Mozilla/5.0 (rl-kerala-reels news watch)"}

def get(url, timeout=40):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read().decode("utf-8", "replace")

def items():
    out, now = [], datetime.datetime.now(datetime.timezone.utc)
    for src, url in FEEDS:
        try: x = get(url)
        except Exception as e: print(f"[news] {src} feed failed: {e}"); continue
        for it in re.findall(r"<item>(.*?)</item>", x, re.S):
            t = re.search(r"<title>(.*?)</title>", it, re.S); l = re.search(r"<link>(.*?)</link>", it, re.S); d = re.search(r"<pubDate>(.*?)</pubDate>", it, re.S)
            if not (t and l): continue
            try: when = email.utils.parsedate_to_datetime(d.group(1).strip()) if d else now
            except Exception: when = now
            if when.tzinfo is None: when = when.replace(tzinfo=datetime.timezone.utc)
            if (now - when).total_seconds() > 48 * 3600: continue
            out.append(dict(src=src, title=html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", t.group(1))).strip(), url=html.unescape(l.group(1).strip()), date=when.date().isoformat()))
    return out

def page_text(url):
    x = get(url); x = re.sub(r"(?s)<(script|style).*?</\1>", " ", x); x = re.sub(r"<[^>]+>", " ", x)
    return re.sub(r"\s+", " ", html.unescape(x))[:9000]

def main():
    log = []; written = 0
    news = items(); print(f"[news] {len(news)} official items in the last 48 h")
    if news:
        tlist = {t: (topics.SEGMENTS.get(t, [""])[0], getattr(topics, "FACTS_" + t.upper(), "")[:160]) for t in topics.DIRS if t != "co"}
        q = ("Our Instagram audience: Kerala and Gulf Malayali founders and small business owners. Topics: " + json.dumps({t: v[1] for t, v in tlist.items()})[:6000] +
             "\nFrom these official items, pick at most 2 that directly change something for small businesses or startups in our topics (a new rule, deadline, scheme, limit or form). Ignore general politics, events, speeches, awards.\n" +
             json.dumps(news[:60], ensure_ascii=False) + '\nReturn JSON {"pick": [{"url": "...", "topic": "<one topic key>", "why": "..."}]} (empty list if none).')
        try:
            out, prov, _ = ai_router.chat([{"role": "user", "content": q}], max_tokens=1500, temperature=0.2)
            picks = [p for p in out.get("pick", []) if p.get("topic") in topics.DIRS][:2]
        except Exception as e: picks = []; log.append(f"pick failed: {str(e)[:120]}")
        for p in picks:
            it = next((n for n in news if n["url"] == p["url"]), None)
            if not it: continue
            try: txt = page_text(it["url"])
            except Exception as e: log.append(f"{it['url']}: page failed"); continue
            t = p["topic"]; facts = f"OFFICIAL SOURCE ({it['src']}, {it['date']}): {it['title']}\n{txt}"
            last, _, _ = ai_writer.existing(t)
            rules = ai_writer.RULES + ('\nThis is a NEWS reel: theme must be "faq", the hook must start with "പുതിയ അപ്ഡേറ്റ്:" and the facts come ONLY from the OFFICIAL SOURCE block. '
                                       'cap_ml, cap_en and cap_mg must name the source body and the date. Write exactly 1 script.')
            user = f"TOPIC: {t}\nSEGMENTS: {topics.SEGMENTS.get(t)}\nSCENES: {list(ai_writer.SC)}\nFACTS:\n{facts}"
            try:
                o, wprov, _ = ai_router.chat([{"role": "system", "content": rules}, {"role": "user", "content": user}], max_tokens=4000)
                sc = (o.get("scripts") or [])[:1]
                orig = ai_writer.facts; ai_writer.facts = lambda _t: facts
                try: sc = ai_writer.review(t, sc, wprov)
                finally: ai_writer.facts = orig
                if not sc: log.append(f"{t}: draft rejected by reviewer ({it['url']})"); continue
                sc[0]["theme"] = "faq"
                sid, code = ai_writer.render(t, sc[0], last + 1)
                exp = (datetime.date.fromisoformat(it["date"]) + datetime.timedelta(days=30)).isoformat()
                code = code.replace(" theme='faq',", f" theme='news', source={it['url']!r}, as_of={it['date']!r}, expires={exp!r},", 1)
                d = f"{ROOT}/{topics.DIRS[t]}"; n = 1
                while os.path.exists(f"{d}/batch_news{n:02d}.py"): n += 1
                path = f"{d}/batch_news{n:02d}.py"
                open(path, "w").write(f"# {t}: news from {it['src']} {it['date']} written by a free AI (factory/ai_news.py).\n" + ai_writer.HDR + "\n" + code)
                ok, out2 = ai_writer.check()
                if not ok: os.remove(path); log.append(f"{t}: news draft failed check_bank"); print(out2[-1500:]); continue
                written += 1; log.append(f"{t}: wrote {sid} from {it['src']} {it['date']} ({it['url']})")
            except Exception as e: log.append(f"{t}: failed ({str(e)[:120]})")
    today = datetime.date.today().isoformat()
    with open(f"{ROOT}/bank/NEWS_LOG.md", "a") as f:
        f.write(f"\n- {today} (free-AI news watch): {len(news)} official items checked; " + ("; ".join(log) if log else "nothing relevant") + "\n")
    print(f"[news] done: {written} news reels; " + "; ".join(log))
    if written and os.environ.get("DISCORD_WEBHOOK"):
        try:
            import discord_send; discord_send.send("📰 News watch: " + "; ".join(l for l in log if "wrote" in l))
        except Exception: pass

if __name__ == "__main__": main()
