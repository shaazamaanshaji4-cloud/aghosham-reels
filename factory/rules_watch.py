"""Rules watch (9 Dec 2026, after @joppnh_2255 caught CBIC Circular 257/03/2026-GST that changed our owner-NOC fact).
Daily: searches for new circulars / notifications from the bodies behind our topics, compares each one with our FACTS,
and when two different free AIs agree that a rule changed:
  1. writes the new rule to bank/FACT_UPDATES.md (the script writer treats it as overriding the old fact),
  2. retires unposted scripts that state the old rule (bank/OUTDATED.json; a second AI confirms each one),
  3. tells the owner on Discord (and the Thursday Claude check reviews it).
Run by .github/workflows/ai-news.yml. Logs to bank/RULES_WATCH_LOG.md."""
import os, re, sys, json, html, datetime, urllib.request, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import topics, ai_router, ai_writer
ROOT = ai_writer.ROOT
SEEN = f"{ROOT}/bank/RULES_SEEN.json"; UPD = f"{ROOT}/bank/FACT_UPDATES.md"; OUT = f"{ROOT}/bank/OUTDATED.json"; LOG = f"{ROOT}/bank/RULES_WATCH_LOG.md"
GOOD = re.compile(r"(\.gov\.in|\.nic\.in|taxguru\.in|caclubindia\.com|taxscan\.in|cleartax\.in|taxmann\.com|a2ztaxcorp\.net|gstsafar\.com|corplawupdates\.in|thetaxtalk\.com|nexdigm\.com)")
# topic -> searches (month and year are added); the bodies whose rules our reels quote
WATCH = {
  "gst":   ["CBIC GST circular", "GST notification central tax", "GSTN advisory registration"],
  "co":    ["MCA notification companies amendment rules", "MCA general circular"],
  "roc":   ["MCA ROC filing due date extension"],
  "iec":   ["DGFT notification IEC", "DGFT trade notice"],
  "fssai": ["FSSAI order registration licence"],
  "ud":    ["Udyam registration notification MSME"],
  "pay":   ["EPFO circular", "ESIC notification contribution"],
  "staff": ["labour codes rules notification"],
  "tm":    ["trade marks registry public notice"],
}
UA = {"User-Agent": "Mozilla/5.0 (rl-kerala-reels rules watch)"}
# RSS feeds that publish every circular / notification within a day (search engines block GitHub's servers)
FEEDS = [("gst", "https://taxguru.in/goods-and-service-tax/feed/"), ("co", "https://taxguru.in/company-law/feed/"),
         ("pay", "https://taxguru.in/corporate-law/feed/"), ("iec", "https://taxguru.in/custom-duty/feed/"),
         ("gst", "https://www.taxscan.in/feed"), ("gst", "https://www.caclubindia.com/rss/news.xml"),
         ("co", "https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3")]
RULEY = re.compile(r"circular|notification|notifies|amend|clarif|new rule|guidelines|order no|trade notice|public notice|due date|extend|exemption", re.I)
TOPIC_OF = [("iec", r"DGFT|IEC|import|export|foreign trade"), ("fssai", r"FSSAI|food safety"), ("ud", r"Udyam|MSME"),
            ("pay", r"EPF|EPFO|ESIC|provident|payroll|gratuity"), ("staff", r"labour code|wage|employee|POSH"),
            ("tm", r"trade ?mark"), ("roc", r"ROC|AOC|MGT|annual return|due date"), ("co", r"MCA|compan|LLP|incorporat"), ("gst", r"GST|CGST|IGST|CBIC")]

def feed_items():
    out = []
    for t0, url in FEEDS:
        try: x = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40).read().decode("utf-8", "ignore")
        except Exception as e: print("feed failed", url, e); continue
        for it in re.findall(r"<item>(.*?)</item>", x, re.S)[:40]:
            ti = re.search(r"<title>(.*?)</title>", it, re.S); li = re.search(r"<link>(.*?)</link>", it, re.S)
            if not (ti and li): continue
            title = html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", ti.group(1))).strip()
            if not RULEY.search(title): continue
            t = next((k for k, rx in TOPIC_OF if re.search(rx, title, re.I)), t0)
            out.append((t, html.unescape(li.group(1).strip()), title))
    return out

def search(q):
    try:
        t = urllib.request.urlopen(urllib.request.Request("https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(q), headers=UA), timeout=30).read().decode("utf-8", "ignore")
        urls = [urllib.parse.unquote(u) for u in re.findall(r'uddg=([^&"]+)', t)]
        return [u for u in dict.fromkeys(urls) if GOOD.search(u.split("/")[2] if "//" in u else u)][:5]
    except Exception as e: print("search failed", e); return []

def page(url):
    raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40).read(3_000_000)
    if raw[:5] == b"%PDF-": return None
    t = raw.decode("utf-8", "ignore"); t = re.sub(r"(?is)<(script|style|nav|footer|header)[^>]*>.*?</\1>", " ", t)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", t)))[:12000]

def load(p, d):
    try: return json.load(open(p))
    except Exception: return d

def scripts(topic):
    import build
    return [s for s in build._load("batch", "S") if s.get("topic") == topic]

def main():
    now = datetime.date.today(); months = [now.strftime("%B %Y"), (now.replace(day=1) - datetime.timedelta(days=1)).strftime("%B %Y")]
    seen = set(load(SEEN, [])); log = []; changes = []
    cands = []
    for t, u, title in feed_items():
        if u not in seen: cands.append((t, u)); seen.add(u)
    if not cands:   # fallback: web search (may be blocked on GitHub's servers)
        for t, qs in WATCH.items():
            for q in qs:
                for u in search(f"{q} {months[0]}"):
                    if u not in seen: cands.append((t, u)); seen.add(u)
    print(f"[rules] {len(cands)} new pages to read")
    for t, u in cands[:20]:
        try: txt = page(u)
        except Exception as e: log.append(f"- {u}: fetch failed"); continue
        if not txt or len(txt) < 400: continue
        f = ai_writer.facts(t)
        ask = ("Our reels about Indian business rules use these FACTS:\n" + f[:6000] + "\n\nPAGE (" + u + "):\n" + txt +
               '\n\nDoes this page announce an official rule change (circular, notification, order, amendment) that makes any FACT above wrong or out of date, '
               'or adds an important new rule for small businesses on this topic? Only count what the page clearly states, with its date. IGNORE court or tribunal rulings (they are not rule changes). '
               'A one-time deadline extension for one year is TEMPORARY: set "temporary": true and old_fact to "" (the normal rule still stands). '
               'Return JSON {"changes": [{"old_fact": "the exact FACT wording that is now wrong, or \\"\\" if it is only new", "new_rule": "the new rule in one plain sentence", '
               '"official_ref": "circular/notification number and date", "keywords": ["2-4 words or acronyms a wrong script would contain"], "temporary": false}]} (empty list if nothing).')
        try: o, prov, _ = ai_router.chat([{"role": "user", "content": ask}], max_tokens=2000, temperature=0.1)
        except Exception as e: log.append(f"- {u}: AI failed"); continue
        for c in (o.get("changes") or [])[:3]:
            if not c.get("new_rule") or not c.get("official_ref"): continue
            if c.get("temporary"): c["old_fact"] = ""; c["new_rule"] = "TEMPORARY: " + c["new_rule"]
            if re.search(r"tribunal|GSTAT|high court|supreme court|\bvs\.? ", c.get("official_ref", ""), re.I): continue
            others = [p for p in ai_router.available() if p != prov] or None
            v = ("PAGE (" + u + "):\n" + txt + "\n\nCLAIM: " + json.dumps(c, ensure_ascii=False) +
                 '\n\nIs the CLAIM exactly what the page states (same rule, same reference and date)? Return JSON {"confirmed": true|false, "reason": "..."}')
            try: vo, vprov, _ = ai_router.chat([{"role": "user", "content": v}], max_tokens=600, temperature=0, only=others)
            except Exception: continue
            if vo.get("confirmed") is True: changes.append(dict(c, topic=t, url=u, by=f"{prov}+{vprov}"))
            else: log.append(f"- not confirmed ({t}): {c.get('new_rule','')[:120]}")
    retired = []
    if changes:
        out = load(OUT, {"_why": "", "ids": []})
        with open(UPD, "a") as fh:
            for c in changes:
                fh.write(f"\n- {now} [{c['topic']}] {c['new_rule']} ({c['official_ref']}; {c['url']})" + (f" REPLACES: {c['old_fact']}" if c.get("old_fact") else ""))
        for c in [c for c in changes if c.get("old_fact")]:
            kw = [k for k in c.get("keywords", []) if len(k) >= 3][:4]
            if not kw or c["new_rule"].startswith("TEMPORARY"): continue
            sus = [s for s in scripts(c["topic"]) if s["id"] not in out["ids"] and any(k.lower() in json.dumps(s, ensure_ascii=False).lower() for k in kw)][:25]
            for s in sus:
                q = ("NEW RULE: " + c["new_rule"] + " (" + c["official_ref"] + ")\nOLD RULE: " + c["old_fact"] + "\n\nSCRIPT:\n" + json.dumps({k: s.get(k) for k in ("hook", "lines", "card", "rules", "cap_en")}, ensure_ascii=False)[:5000] +
                     '\n\nDoes the SCRIPT state the OLD rule (so it is now wrong)? Return JSON {"wrong": true|false}')
                try: a, _, _ = ai_router.chat([{"role": "user", "content": q}], max_tokens=200, temperature=0)
                except Exception: continue
                if a.get("wrong") is True: out["ids"].append(s["id"]); retired.append(s["id"])
                if len(retired) >= 12: break   # safety: a big sweep waits for the Thursday check instead
        out["_why"] = (out.get("_why", "") + f" | {now}: rules watch retired {len(retired)}").strip(" |")
        json.dump(out, open(OUT, "w"), ensure_ascii=False, indent=1)
        if retired:
            try: import prune_outdated; prune_outdated.prune()   # owner: scripts that will never be posted are deleted
            except Exception as e: print("prune failed", e)
    json.dump(sorted(seen)[-3000:], open(SEEN, "w"))
    with open(LOG, "a") as fh:
        fh.write(f"\n## {now}\n- read {min(len(cands), 20)} new pages; confirmed changes: {len(changes)}; scripts retired: {len(retired)}\n" + "\n".join(log[:20]) + "\n"
                 + "".join(f"- CHANGE [{c['topic']}] {c['new_rule']} ({c['official_ref']}) {c['url']}\n" for c in changes))
    if changes:
        from discord_send import send
        send("📜 Rules watch: " + str(len(changes)) + " official rule change(s) found and confirmed by two AIs:\n" +
             "\n".join(f"• [{c['topic']}] {c['new_rule']} ({c['official_ref']})" for c in changes) +
             (f"\nDeleted {len(retired)} unposted reel script(s) that said the old rule: {', '.join(retired[:15])}." if retired else "") +
             "\nNew scripts now use the new rule. A correction reel may be worth it: the Thursday check will look.")
    print(f"[rules] changes {len(changes)}, retired {len(retired)}")

if __name__ == "__main__": main()
