"""Free-AI script writer (4 Dec): replaces the Claude refill runs. Run by .github/workflows/ai-writer.yml.
Picks the topics with the fewest days of scripts left, asks a free AI (factory/ai_router.py, automatic failover)
for short 3D reels and tips that follow the same rules as ops/scheduled_tasks/refill.md, writes them as
bank/<topic>/batch_aiNN.py, runs check_bank, and keeps only scripts that pass. Usage:
  python3 factory/ai_writer.py [--target 60] [--per-call 6] [--topics raise,deck] [--dry]
"""
# 11 Dec (owner): on council day (first Wednesday of the month, IST) the free AIs rest from script writing so their daily quota goes to the debate
import datetime as _dt
_t = _dt.datetime.utcnow() + _dt.timedelta(hours=5, minutes=30)
if _t.isoweekday() == 3 and _t.day <= 7 and __name__ == "__main__":
    print("council day: script writing paused today"); raise SystemExit(0)

import os, re, sys, json, glob, argparse, subprocess, random, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import topics, ai_router, desk, voice
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CB = ROOT + "/factory/check_bank.py"
PREFIX = dict(re.findall(r'"(\w+)": "(\w+)"', open(CB).read().split("PREFIX = {", 1)[1].split("}", 1)[0]))

# 3D scenes: who speaks first (A) addresses the second by name, and back (same map the Claude writers used)
SC = {"office": ("രാഹുലേ", "നേഹേ"), "home": ("അരുണേ", "സ്നേഹേ"), "shop": ("സുരേഷേ", "ബിനൂ"), "cafe": ("റോഷാ", "ആൽവിനേ"), "classroom": ("ആദർശേ", "നിമ്മീ"),
      "hotellobby": ("ജെയ്സൺ", "നീതൂ"), "gulfoffice": ("ആസിഫേ", "ഷഹാനേ"), "teashop": ("വിഷ്ണൂ", "അനൂ"), "canteen": ("അമലേ", "ആതിരേ")}   # Art Paisa: business places (A says the first name to V, V the second to A)
HDR = '''import importlib.util, os
_s = importlib.util.spec_from_file_location("h", os.path.join(os.path.dirname(__file__), "..", "_topic_helpers.py")); _h = importlib.util.module_from_spec(_s); _s.loader.exec_module(_h)
duo, toon, chat, lst, car, tip, quiz, contact, S, C, T, topics = _h.duo, _h.toon, _h.chat, _h.lst, _h.car, _h.tip, _h.quiz, _h.contact, _h.S, _h.C, _h.T, _h.topics
desk = _h.desk
'''

RULES = """You write short Instagram reel scripts in natural, casual spoken Malayalam (as people in Kerala really talk) for @artpaisa.kerala,
a faceless page with simple money and opportunity tips for artists (government schemes for artists, fellowships, scholarships, help for senior artists, PM Vishwakarma for craftspeople, the Kerala welfare fund, Lalithakala Akademi support, copyright, pricing and selling art, commissions and getting programmes) for Malayali business owners in Kerala and abroad. Each script is a 2-person conversation in a 3D scene.
The content is useful awareness for Kerala artists, never an advert.
HARD RULES (a script that breaks any of them is thrown away):
- Facts ONLY from the FACTS block. If unsure, leave it out. Never invent numbers, dates, distances, durations, routes or names of places.
- 13 Dec (owner): the HOOK is spoken first, so it must be a complete question a stranger understands alone (who/what/situation), e.g. "ഇൻസ്റ്റഗ്രാം പേജ് ഉണ്ടെങ്കിൽ വെബ്സൈറ്റ് വേണോ?". The FIRST dialogue line must also make sense on its own: never start mid-conversation or with words like 'that', 'this', 'it' referring to something not yet said.
- Never state a price, rate, package, discount, offer, deal or anything "free". Never promise results (sales, orders, leads, followers, Google ranking) or a fixed timeline.
- Cost, timelines and features VARY by project: never state them as fixed; teach what DECIDES them and what to ask.
- Never name, blame or compare any company, agency, freelancer or tool vendor (Instagram, Google, Play Store as platforms are fine). Never tell client stories. NEVER mention or feature staff.
- Topics we do NOT cover: WhatsApp automation, AI chatbots, lead-capture systems, Google Sheets automation, AI voice bots, Google Business Profile, local SEO, social media management, ads.
- Each script stands alone: never tease a next episode.
- Value first, no selling: never say book now, our team will build, hire us, offer, package, discount, limited time.
- Plain words: the first time an abbreviation or scheme name appears, explain it in a few plain words (GLOSSARY block).
- Malayalam script for the dialogue and hook. English words must be written in Malayalam letters (ബിസിനസ്, ഗിറ്റ്ഹബ്), with no exceptions (write എസി for AC).
- Never talk about the price, fee, offer or package of OUR page's services (we sell nothing). 16 Dec (owner): talking about how an ARTIST prices, charges or gets paid for their OWN work is the topic itself on this page and is fine,
- Never promise or guarantee: no "ഉറപ്പ്", "ഉറപ്പാക്കാം", "guaranteed", "sure success", "ലാഭം ഉറപ്പ്".
- Inside the Malayalam dialogue, hook and end, use NO English words at all except the allowed capital abbreviations; write every other English word in Malayalam letters (യൂണിക്ക് ഐഡി, ഫോം, പോർട്ടൽ). and avoid words containing "രൂപ" (write "തുടങ്ങി" for "formed"). Rupee amounts only when they come from FACTS (scheme amounts); never invent amounts.
- SHORT: hook at most 7 words, max 3 short lines (use \\n between lines), naming the viewer's pain or a common myth, with a number if it comes from FACTS.
  6 to 8 dialogue lines as [speaker, text], each under 90 characters. A is the ASKER (has a real, concrete situation; asks, reacts, decides), V is the ANSWERER (knows and explains). The first line must name what the reel is about in plain words (the place or the service), so a new viewer understands at once. One answer line must be worth forwarding to a friend in the same situation. Vary the opening (plain question / worry then question / a near-mistake).
  Shape (from our best-performing reel): 1) A states his concrete situation in one line and asks the real question; 2) V gives the clear answer; 3) A asks ONE short follow-up or reacts;
  4-5) V explains why it matters / what goes wrong if ignored, with one concrete detail from FACTS; last line) A says what he will do now. A NEVER explains or gives facts; V never asks the main question.
  Do NOT put any names or greetings in the lines (names are added automatically). No "comment" line (the call to action is added automatically).
- "end": a 2-line quotable takeaway (max 6 words, use \\n). Never repeat a hook or situation from the AVOID list.
- WATCH TIME (6 Dec growth sprint; people now leave after ~6 seconds): the hook opens a loop that only line 3 or 4 closes: a surprising fact from FACTS, a costly mistake, or a "most people get this wrong" claim. Never give the answer in the hook. No greetings, no setup: line 1 is already the problem. Line 4 lands the payoff.
- Captions: cap_ml (Malayalam), cap_en (English), cap_mg (Manglish: Malayalam in English letters). Each 2-3 specific sentences, the last one a short question to the viewer. No hashtags, no emojis, no prices.
- theme: "crm" (a real-life situation), "faq" (a common question or myth) or "new" (something people don't know yet). For a tip script use theme "tip" and a hook that starts with a number list like "3 കാര്യം:".
Return JSON only: {"scripts": [{"segment": <one of SEGMENTS>, "scene": <one of SCENES>, "theme": "...", "hook": "...", "lines": [["A","..."],["V","..."],["A","..."],["V","..."],["V","..."],["A","..."]], "end": "...", "cta": 0 or 1, "cap_ml": "...", "cap_en": "...", "cap_mg": "..."}]}"""
try:   # 11 Dec: style notes from the monthly AI council (data/decisions/latest.json), learned from 30 days of real numbers
    _notes = json.load(open(os.path.join(os.path.dirname(__file__), "..", "data", "decisions", "latest.json"))).get("style_notes") or []
    if _notes: RULES += "\nLearned from last month's numbers (follow these):\n- " + "\n- ".join(_notes)
except Exception: pass

def facts(t):
    f = getattr(topics, "FACTS_" + t.upper(), "")
    try:   # 9 Dec: official rule changes found by rules_watch.py (confirmed by two AIs) override the facts above
        u = [l for l in open(f"{ROOT}/bank/FACT_UPDATES.md").read().splitlines() if f"[{t}]" in l]
        if u: f += "\nLATEST OFFICIAL CHANGES (these OVERRIDE any fact above that they contradict):\n" + "\n".join(u[-12:])
    except Exception: pass
    if t == "hacks":   # 6 Dec: plus tips proven each week by tips_research.py (source fetched and checked)
        try: f += "\nMORE PROVEN TIPS (same rules):\n" + "\n".join(f"- {x['tip']}: {x['claim']} ({x['source']})" for x in json.load(open(f"{ROOT}/bank/TIPS_VERIFIED.json")))
        except Exception: pass
    return f

def curriculum(t):
    try: s = open(ROOT + "/bank/CURRICULUM.md").read()
    except Exception: return ""
    m = re.search(r"\n## " + re.escape(t) + r":.*?(?=\n## |\Z)", s, re.S)
    return m.group(0)[:2500] if m else ""

def glossary():
    try: return "\n".join(l for l in open(ROOT + "/bank/GLOSSARY.md").read().splitlines() if l.startswith("| ") and not l.startswith("| Term"))[:3500]
    except Exception: return ""

def existing(t):
    d = ROOT + "/" + topics.DIRS[t]
    txt = "".join(open(f).read() for f in glob.glob(d + "/*.py"))
    p = PREFIX.get(t, t[:2])
    nums = [int(n) for n in re.findall(r"['\"]" + re.escape(p) + r"[dt](\d+)['\"]", txt)]
    hooks = re.findall(r"duo\('[^']+', '[^']*', '[AB]', '[a-z]+', '([^']+)'", txt) + re.findall(r'duo\("[^"]+", "[^"]*", "[AB]", "[a-z]+", "([^"]+)"', txt)
    hooks += re.findall(r"desk\('[^']+', '[^']*', '[AB]', '([^']+)'", txt)
    files = [int(x) for x in re.findall(r"batch_ai(\d+)\.py", " ".join(glob.glob(d + "/batch_ai*.py")))]
    return (max(nums) if nums else 0), [h.replace("\\n", " ") for h in hooks][-60:], (max(files) if files else 0)

def runway():
    try:
        m = json.load(urllib.request.urlopen("https://shaazamaanshaji10-a11y.github.io/artpaisa-reels/manifest.json", timeout=60))
        left = {t: (v.get("reel_scripts", 0) if isinstance(v, dict) else v) for t, v in m.get("bank_left_by_topic", {}).items()}
    except Exception: left = {}
    per_day = 95    # 15 Dec (owner): post as many as possible, at least 95 a day
    return sorted(((left.get(t, 0) / max(0.5, topics.SHARE.get(t, 0.02) * per_day), t) for t in topics.DIRS if t in PREFIX))

def lessons():
    """bank/LESSONS.md, written every Sunday by weekly_review.py from the best vs worst reels"""
    out = ""
    try: out += "\n\nLESSONS FROM OUR OWN RESULTS (follow them, rules above still win):\n" + open(f"{ROOT}/bank/LESSONS.md").read()[:1500]
    except Exception: pass
    try:   # weekly DM insights: real questions people ask in our DMs (anonymised); bot suggestions are left out
        dm = open(f"{ROOT}/bank/DM_INSIGHTS.md").read().split("BOT SUGGESTIONS")[0]
        out += "\n\nCOMMUNITY STORIES: in about 1 script in 4, build the story around one STORY SEED below (a real situation from our DMs, details already changed). Never add a real name, username, phone, exact city+business combination or anything that could point to one person. Tell it as an ordinary story, never as 'a follower told us'."
        out += "\n\nWHAT REAL PEOPLE ASK US IN DMs (use these questions and words for hooks when they fit this topic; rules above still win):\n" + dm[:2800]
    except Exception: pass
    try:   # 8 Dec: topics followers asked for in DMs (bank/FOLLOWER_REQUESTS.md, kept by the owner / weekly check)
        out += "\n\nTOPICS FOLLOWERS ASKED FOR (if one matches this topic, make at least one script on that angle; rules above still win):\n" + open(f"{ROOT}/bank/FOLLOWER_REQUESTS.md").read()[:1500]
    except Exception: pass
    try:   # 9 Dec: questions asked in comments and DMs (no names), newest first
        import urllib.request as _u
        cr = json.load(_u.urlopen("https://artpaisa-autopilot.artpaisa-kerala.workers.dev/public/content_requests", timeout=20))[-15:][::-1]
        if cr: out += "\n\nREAL QUESTIONS FROM FOLLOWERS (answer one of these in a script when it fits this topic; use only facts you are sure of):\n" + "\n".join("- " + str(x.get("text", ""))[:200] for x in cr)
    except Exception: pass
    return out

def ask(t, n, start):
    _, avoid, _ = existing(t)
    segs = topics.SEGMENTS.get(t, ["general"])
    ctas = topics.CTAS.get(t, [])
    user = (f"TOPIC: {t}\nWrite {n} scripts: {n - 1} reels (theme crm/faq/new, mixed) and 1 tip (theme tip).\n"
            + ("FOUNDER TIPS CATEGORY: every script is ONE practical tip, said like a mentor's advice to a friend starting out "
               "(for example: 'selling your paintings? one habit working artists swear by: reply to every enquiry within the hour...'). "
               "Use ONLY a tip from FACTS, name its source (the study or the law) in a line or the caption, and give one clearly hypothetical Kerala or Gulf example ('say a home baker in Kochi...'), never a real-sounding success story. Use the theme 'new' or 'faq', not 'crm'. No selling, no prices.\n" if t == "hacks" else "") +
            "SHARE REEL: make one of the reels a 'send this to someone' reel: its end line names the person who needs it (a friend starting a shop, a brother in the Gulf, ...) "
            "and all three captions end with a short line asking to send it to that person (instead of the question).\n"
            f"SEGMENTS: {segs}\nSCENES: {list(SC)}\nCTA 0 = {ctas[0][0] if ctas else ''} ; CTA 1 = {ctas[1][0] if len(ctas) > 1 else ''}\n"
            f"REAL QUESTIONS PEOPLE ASK (build EACH script around a different one of these, say it naturally in Malayalam):\n" + "\n".join("- " + q for q in getattr(topics, "QUESTIONS", {}).get(t, [])) + "\n" + getattr(topics, "HOOK_RULES", "") + "\n"
            f"FACTS:\n{facts(t)}\n\nCOVERAGE MAP (pick angles not yet covered, beginner basics first):\n{curriculum(t)}\n\n"
            f"GLOSSARY:\n{glossary()}\n\nAVOID (hooks already used):\n" + "\n".join(avoid[-40:]) + lessons())
    def ok(o):
        s = o.get("scripts")
        if not isinstance(s, list) or not s: raise ValueError("no scripts")
        for x in s:
            for k in ("segment", "scene", "theme", "hook", "lines", "end", "cap_ml", "cap_en", "cap_mg"):
                if k not in x: raise ValueError("missing " + k)
    out, prov, model = ai_router.chat([{"role": "system", "content": RULES}, {"role": "user", "content": user}], validate=ok)
    return out["scripts"], prov, model

REVIEW = """You are a fact and rules checker for short Malayalam reels for artists. For each script, compare every claim with the FACTS block.
The two speakers are FICTIONAL characters with names by design (a story-style dialogue): their names and their situation are fine and are NOT "invented success stories".
Reject a script ONLY if it: states a fact, number, date, amount, eligibility rule or scheme detail that contradicts FACTS or is clearly not in FACTS; claims a real, named person or case actually happened;
promises a result (grant, fellowship, pension, loan, selection, sales) as certain or uses "ഉറപ്പ്"-style guarantees; mentions a price, fee, offer or package for OUR page's services or tries to sell them;
or has a hook longer than 8 words. Allowed: general sensible steps that follow from FACTS (apply, keep proof, ask the office), an artist talking about pricing or charging for their OWN work,
official form/scheme names and capital abbreviations in English letters. When a script is basically correct, keep it.
Return JSON only: {"reject": [{"i": <index starting at 0>, "why": "<short reason>"}]}"""

def review(t, scripts, writer):
    """a second model (not the writer) checks facts and rules; returns the scripts that pass"""
    order = [p for p in ai_router.available() if p != writer] + [writer]
    body = json.dumps([{k: s.get(k) for k in ("hook", "lines", "end", "cap_ml", "cap_en", "cap_mg")} for s in scripts], ensure_ascii=False)
    try:
        out, prov, _ = ai_router.chat([{"role": "system", "content": REVIEW},
                                       {"role": "user", "content": f"FACTS:\n{facts(t)}\n\nSCRIPTS (index order):\n{body}"}],
                                      only=order, max_tokens=2000, temperature=0.1)
    except Exception as e:
        print(f"[writer] {t}: review failed ({str(e)[:100]}); keeping none to be safe"); return []
    bad = {}
    for r in out.get("reject", []) or []:
        try: bad[int(r.get("i"))] = r.get("why", "")
        except Exception: pass
    for i, why in sorted(bad.items()): print(f"[writer] {t}: reviewer ({prov}) rejected #{i}: {str(why)[:160]}")
    return [s for i, s in enumerate(scripts) if i not in bad]

def render(t, sc, i):
    p = PREFIX.get(t, t[:2]); theme = sc["theme"] if sc["theme"] in ("crm", "faq", "new", "tip") else "faq"
    sid = f"{p}{'t' if theme == 'tip' else 'd'}{i:03d}"
    scene = sc["scene"] if sc["scene"] in SC else random.choice(list(SC))
    segs = topics.SEGMENTS.get(t, ["general"]); seg = sc["segment"] if sc["segment"] in segs else segs[0]
    L = [(str(x[0]).strip().upper(), str(x[1]).strip()) for x in sc["lines"] if isinstance(x, (list, tuple)) and len(x) == 2]
    if not (6 <= len(L) <= 8) or L[0][0] != "A" or L[-1][0] != "A" or any(wh not in ("A", "V") for wh, _ in L) or sum(wh == "V" for wh, _ in L) < 2:
        raise ValueError("need 6-8 lines: A asks first and decides last, V answers")
    a, v = SC[scene]; lines = []; said = set()
    for k, (wh, x) in enumerate(L):
        if wh not in said: x = (a if wh == "A" else v) + ", " + x; said.add(wh)
        lines.append((wh, "wide" if k in (0, len(L) - 1) or k % 3 == 0 else wh, x))
    cta = f"topics.CTAS[{t!r}][{1 if sc.get('cta') == 1 and len(topics.CTAS.get(t, [])) > 1 else 0}]"
    return sid, (f"duo({sid!r}, {seg!r}, {random.choice('AB')!r}, {scene!r}, {sc['hook'].strip()!r}, {lines!r},\n {sc['end'].strip()!r}, {cta}, theme={theme!r},\n"
                 f" cap_ml={sc['cap_ml'].strip()!r},\n cap_en={sc['cap_en'].strip()!r},\n cap_mg={sc['cap_mg'].strip()!r})\n\n")

TOON_RULES = """You continue a numbered 2D cartoon story series for the Instagram account @artpaisa.kerala (Malayalam, simple money and opportunity tips for artists).
Same characters every episode: a hero (A), a wise elder mentor (B) who gives the lesson, sometimes a friend (C). Each episode teaches ONE point from the FACTS block,
continues naturally from the previous episode's "next" teaser, and stands on its own (no teaser for a next episode).
""" + RULES.split("HARD RULES", 1)[1].split("- SHORT:", 1)[0] + """- hook: at most 7 words, max 3 short lines (use \\n), a quote or the painful moment.
- lines: 3 or 4 dialogue lines as [speaker, text], speakers only from CAST keys; each under 110 characters; the mentor B gives the key fact; a speaker may address another by the cast name in Malayalam vocative (e.g. "അനഘേ", "അമ്മൂമ്മേ").
- card: {"title": short, "rows": [[label, value], [label, value], [label, value]], "total": [label, value]} summarising the lesson in words (NO numbers of money, no amounts).
- rules: exactly 2 short lessons the mentor states. end: 2-line takeaway (\\n). next: "" (no teasers).
- cap_ml / cap_en / cap_mg start with "<series name>, എപ്പിസോഡ് <n>:" / "<series in English>, episode <n>:" / Manglish, then 2-3 specific sentences, then a short question.
- theme: crm, faq or new.
Return JSON only: {"episodes": [{"segment": <one of SEGMENTS>, "theme": "...", "hook": "...", "lines": [["A","..."],["B","..."],["A","..."],["B","..."]], "card": {...}, "rules": ["...","..."], "end": "...", "next": "...", "cta": 0 or 1, "cap_ml": "...", "cap_en": "...", "cap_mg": "..."}]}"""

_toons = None
def toon_series(t):
    """latest episode of the topic's cartoon series (cast, series name, ep, mentor, scene, id stem) or None"""
    global _toons
    if _toons is None:
        import build
        _toons = [x for x in build.load_bank() if x.get("kind") == "toon"]
    L = sorted([x for x in _toons if x.get("topic") == t and x.get("series")], key=lambda x: (x.get("ep") or 0))
    return L[-1] if L else None

def ask_toon(t, n):
    last = toon_series(t)
    if not last: return [], None, None, None
    _, avoid, _ = existing(t)
    user = (f"TOPIC: {t}\nSERIES: {last['series']}\nCAST: {json.dumps(last['cast'], ensure_ascii=False)}\nMENTOR: B\n"
            f"PREVIOUS EPISODE {last.get('ep')}: hook {last['hook']!r}; lesson {last.get('rules')}; teaser for next: {last.get('next')!r}\n"
            f"Write episodes {last.get('ep', 0) + 1} to {last.get('ep', 0) + n} ({n} episodes).\nSEGMENTS: {topics.SEGMENTS.get(t)}\n"
            f"CTA 0 = {topics.CTAS[t][0][0]} ; CTA 1 = {topics.CTAS[t][1][0] if len(topics.CTAS[t]) > 1 else ''}\n"
            + "REAL QUESTIONS PEOPLE ASK (one per episode/script):\n" + "\n".join("- " + q for q in getattr(topics, "QUESTIONS", {}).get(t, [])) + "\n" + getattr(topics, "HOOK_RULES", "") + "\n"
            f"FACTS:\n{facts(t)}\n\nCOVERAGE MAP:\n{curriculum(t)}\n\nGLOSSARY:\n{glossary()}\n\nAVOID (hooks already used):\n" + "\n".join(avoid[-30:]))
    def ok(o):
        e = o.get("episodes")
        if not isinstance(e, list) or not e: raise ValueError("no episodes")
        for x in e:
            for k in ("hook", "lines", "card", "rules", "end", "next", "cap_ml", "cap_en", "cap_mg"):
                if k not in x: raise ValueError("missing " + k)
    out, prov, model = ai_router.chat([{"role": "system", "content": TOON_RULES}, {"role": "user", "content": user}], validate=ok)
    return out["episodes"], prov, model, last

def render_toon(t, ep, last, num, sid):
    keys = set(last["cast"])
    lines = [(str(a).strip(), str(b).strip()) for a, b in ep["lines"]][:4]
    if len(lines) < 3 or any(a not in keys for a, _ in lines): raise ValueError("bad speakers")
    c = ep["card"]; rows = [tuple(map(str, r))[:2] for r in c.get("rows", [])][:3]
    if len(rows) < 3: raise ValueError("card needs 3 rows")
    card = dict(title=str(c.get("title", ""))[:40], rows=rows, total=tuple(map(str, c.get("total", ["", ""])))[:2])
    rules = [str(r) for r in ep["rules"]][:2]
    theme = ep.get("theme") if ep.get("theme") in ("crm", "faq", "new") else "faq"
    segs = topics.SEGMENTS.get(t, ["general"]); seg = ep.get("segment") if ep.get("segment") in segs else segs[0]
    cta = f"topics.CTAS[{t!r}][{1 if ep.get('cta') == 1 and len(topics.CTAS.get(t, [])) > 1 else 0}]"
    return (f"toon({sid!r}, {seg!r}, 'B', {last['cast']!r}, {ep['hook'].strip()!r}, {lines!r},\n {card!r},\n {rules!r},\n {ep['end'].strip()!r}, {cta},"
            f" mentor='B', series={last['series']!r}, ep={num}, next={str(ep['next']).strip()!r}, scene={last.get('scene') or 'home'!r}, theme={theme!r},\n"
            f" cap_ml={ep['cap_ml'].strip()!r},\n cap_en={ep['cap_en'].strip()!r},\n cap_mg={ep['cap_mg'].strip()!r})\n\n")

def toon_id(t, last):
    stem = re.match(r"([a-z]+?)(\d+)$", last["id"]).group(1)
    nums = [int(m) for m in re.findall(r"['\"]" + stem + r"(\d+)['\"]", "".join(open(f).read() for f in glob.glob(ROOT + "/" + topics.DIRS[t] + "/*.py")))]
    return stem, (max(nums) if nums else 0)

def toon_due(t):
    """write cartoon episodes when the topic has fewer than 6 unposted ones (about a quarter of posts are cartoons)"""
    try:
        posted = set(json.load(urllib.request.urlopen(urllib.request.Request("https://artpaisa-autopilot.artpaisa-kerala.workers.dev/public/posted", headers={"User-Agent": "Mozilla/5.0"}), timeout=30)))
    except Exception: posted = set()
    toon_series(t)
    left = [x for x in _toons if x.get("topic") == t and x["id"] not in posted]
    return len(left) < 6

# ---------------- desk reels (10 Dec): 2D, two humans at a desk (factory/desk.py), about 1 in 5 reel scripts
DESK_RULES = """You write one kind of Instagram reel for @artpaisa.kerala (Malayali artists: government schemes for artists, fellowships, scholarships, help for senior artists, PM Vishwakarma for craftspeople, the Kerala welfare fund, Lalithakala Akademi support, copyright, pricing and selling art, commissions and getting programmes):
a 30-50 second flat 2D cartoon where TWO ORDINARY PEOPLE sit side by side at a desk. W is worried. K is a calm friend who knows the subject
(a senior artist friend, a teacher at the fine arts college, a cousin who sells art online).
Both are HUMANS: never a robot, an AI, a mascot or an animal, and never mention AI. The factory picks the two people and draws their names, so
NEVER write W's or K's name, and NEVER use address words like ചേട്ടാ, ചേച്ചീ, ഇക്കാ, ഇത്താ, മോനേ, മോളേ, സാറേ, മാഡം, ഡാ, അളിയാ (their gender is not known). Use നീ / നിനക്ക്.
STORY PATTERN (follow it):
 1. W opens with a direct, scary, relatable question to K, e.g. "സത്യം പറ, ... ബിസിനസ് പോകുമോ?" (shot "wide").
 2. K answers with a short twist ("ഇല്ല. പക്ഷേ ... നീ തന്നെ ..."), shot "react:shock" or "react:mouth" (W's face reacting).
 3. W pushes back in one short line (shot "close").
 4-5. K tells what the EXAMPLE PERSON (name given below, third person; use the right pronoun അവൻ / അവൾ) did right, in 1-2 lines with "panel:<pic>" shots.
 6. W imagines something in one short line: shot "think:<pic>".
 7-8. The lesson in 2-3 short lines by K, each with a "panel:<pic>" shot, facts ONLY from FACTS.
 9. W's funny reaction: shot "gag:papers" (paper storm) or "gag:shake".
 10. K's warm, calm ending (shot "react:laugh" or "wide"), optionally 11. W's short happy reply ("close").
NEVER: "our team", "ask us", "contact us", any offer or service; no ഉറപ്പ് / guarantee words. K's answers must agree exactly with FACTS.
Every factual line (dates, limits, sections, consequences) must be stated in FACTS; do not add consequences that FACTS doesn't give.
Shots: "wide", "close", "react:<shock|hands|mouth|eyeroll|laugh|think|smile>", "panel:<pic>", "think:<pic>", "gag:papers", "gag:shake".
Pictures <pic> (choose ones that illustrate the line): """ + ", ".join(desk.PICS) + """.
"opener": one <pic> shown on the phone in the first 2 seconds.
LENGTH: 9 to 11 lines, each 45-90 characters (never under 30); all lines together 450-650 characters (count them). hook at most 7 words, max 2 lines (\\n), the scary question as a headline.
""" + RULES.split("HARD RULES", 1)[1].split("- SHORT:", 1)[0] + """- "end": a 2-line quotable takeaway (\\n), max 6 words.
- Captions cap_ml / cap_en / cap_mg: 2-3 specific sentences with the key facts, last one a short question. No hashtags, emojis or prices.
- theme: crm, faq or new.
Return JSON only: {"scripts": [{"segment": <one of SEGMENTS>, "theme": "...", "hook": "...", "opener": "<pic>", "example": "<the name given>",
 "lines": [["W","wide","..."],["K","react:shock","..."], ...], "end": "...", "cta": 0 or 1, "cap_ml": "...", "cap_en": "...", "cap_mg": "..."}]}"""

def next_examples(n):
    """least-used example names across every desk script in the bank, so the 'Rahul who did it right' keeps changing"""
    use = {e: 0 for e in desk.EXAMPLES}; last = {e: -1 for e in desk.EXAMPLES}; k = 0
    for f in sorted(glob.glob(ROOT + "/bank/**/batch*.py", recursive=True), key=os.path.getmtime):
        for e in re.findall(r"example='([^']+)'", open(f, encoding="utf-8").read()):
            if e in use: use[e] += 1; last[e] = k; k += 1
    return sorted(desk.EXAMPLES, key=lambda e: (use[e], last[e], random.random()))[:n]

def ask_desk(t, n):
    _, avoid, _ = existing(t)
    ex = next_examples(n)
    who = "; ".join(f"script {i + 1}: example person {e} ({'woman, അവൾ' if voice.is_female(e) else 'man, അവൻ'})" for i, e in enumerate(ex))
    user = (f"TOPIC: {t}\nWrite {n} desk scripts, each on a different angle. {who}.\nSEGMENTS: {topics.SEGMENTS.get(t)}\n"
            f"CTA 0 = {topics.CTAS[t][0][0]} ; CTA 1 = {topics.CTAS[t][1][0] if len(topics.CTAS[t]) > 1 else ''}\n"
            + "REAL QUESTIONS PEOPLE ASK (one per episode/script):\n" + "\n".join("- " + q for q in getattr(topics, "QUESTIONS", {}).get(t, [])) + "\n" + getattr(topics, "HOOK_RULES", "") + "\n"
            + ("FOUNDER TIPS: use ONLY a tip from FACTS and name its source (study or law) in a line.\n" if t == "hacks" else "")
            + f"FACTS:\n{facts(t)}\n\nCOVERAGE MAP:\n{curriculum(t)}\n\nGLOSSARY:\n{glossary()}\n\nAVOID (hooks already used):\n" + "\n".join(avoid[-30:]) + lessons())
    def ok(o):
        x = o.get("scripts")
        if not isinstance(x, list) or not x: raise ValueError("no scripts")
        for y in x:
            for k in ("hook", "lines", "end", "cap_ml", "cap_en", "cap_mg"):
                if k not in y: raise ValueError("missing " + k)
    out, prov, model = ai_router.chat([{"role": "system", "content": DESK_RULES}, {"role": "user", "content": user}], validate=ok)
    for sc, e in zip(out["scripts"], ex): sc["example"] = e
    return out["scripts"][:n], prov, model

ADDR = ("ചേച്ചി", "ചേച്ചീ", "മോളേ", "ഇത്താ", "ടീച്ചറേ", "മാഡം", "ചേട്ടാ", "ഏട്ടാ", "ഇക്കാ", "മോനേ", "അളിയാ", "സാറേ", "ചേട്ടായി", "മച്ചാനേ", "അണ്ണാ", "ഡാ")
def desk_problems(sc):
    """the check_bank desk rules, checked before the gate so the model can fix them in one more call"""
    pr = []; L = [x for x in sc.get("lines") or [] if isinstance(x, (list, tuple)) and len(x) == 3]
    if len(L) != len(sc.get("lines") or []): pr.append("every line must be [who, shot, text]")
    tot = sum(len(str(x[2])) for x in L)
    if not 8 <= len(L) <= 12: pr.append(f"it has {len(L)} lines; write 9 to 11")
    if tot < 390: pr.append(f"the lines together have only {tot} characters; they need 450-650 (add detail to each line, 45-80 characters each)")
    if tot > 690: pr.append(f"the lines together have {tot} characters; cut to 450-650")
    if any(len(str(x[2])) > 108 for x in L): pr.append("a line is over 105 characters")
    if L and str(L[0][0]).upper() != "W": pr.append("line 1 must be W's scary question")
    k = [str(x[1]).split(":")[0] for x in L]
    if k.count("panel") + k.count("think") < 2: pr.append("use at least 3 panel:<pic> or think:<pic> shots")
    if not {"react", "gag"} & set(k): pr.append("add a react:<expr> shot and a gag shot")
    ex = sc.get("example") or ""; stem = ex[:-1] if ex and ex[-1] in "ൽൻർൾൺ്ംാിീുൂെേൈൊോ" else ex
    txt = " ".join(str(x[2]) for x in L)
    if stem and stem not in txt: pr.append(f"K must name the example person {ex} in line 4 or 5")
    for nm in desk.named_cast(txt, allow=(ex,)): pr.append(f"do not use the name {nm}")
    for w in ADDR:
        if re.search(r"(^|[\s,.!?])" + re.escape(w) + r"($|[\s,.!?])", txt): pr.append(f"remove the address word {w}")
    if any(len(w) > 15 for w in str(sc.get("hook", "")).split()): pr.append("the hook has a word over 15 characters; use shorter words")
    if any(len(l) > 36 for l in str(sc.get("hook", "")).split("\n")) or any(len(l) > 30 for l in str(sc.get("end", "")).split("\n")): pr.append("hook lines max 36 characters, end lines max 30 characters")
    m = re.search(r"ടീമിനോട്|ഞങ്ങളുടെ|ഞങ്ങളോട്|നമ്മുടെ ടീം|ഉറപ്പ്|ഉറപ്പാക്ക|ഗ്യാരന്റി|ബന്ധപ്പെടൂ|ഡിഎം ചെയ്യൂ", txt + str(sc.get("hook")) + str(sc.get("end")))
    if m: pr.append(f"remove '{m.group(0)}': no selling (never 'our team' / 'ask us') and no guarantee words")
    return pr

def fix_desk(t, scs, prov):
    """one repair round: scripts with problems go back to the model with the list; still failing ones are dropped"""
    out = []
    for sc in scs:
        pr = desk_problems(sc)
        for _ in range(2):
            if not pr: break
            try:
                o, _, _ = ai_router.chat([{"role": "system", "content": DESK_RULES}, {"role": "user", "content": f"TOPIC: {t}\nFACTS:\n{facts(t)}\n\nFix this script. Problems: " + "; ".join(pr) + ". Keep the same story, facts and example person. Return JSON {\"scripts\": [<the fixed script>]}.\n" + json.dumps(sc, ensure_ascii=False)}],
                                     validate=lambda o: o["scripts"][0]["lines"])
                f = dict(o["scripts"][0], example=sc.get("example")); pr = desk_problems(f); sc = f
            except Exception as e: pr = [f"repair failed {str(e)[:60]}"]; break
        if pr: print(f"[writer] {t}: desk script dropped before the gate: {'; '.join(pr)[:200]}")
        else: out.append(sc)
    return out

def render_desk(t, sc, sid):
    L = []
    for x in sc["lines"]:
        if not isinstance(x, (list, tuple)) or len(x) != 3: raise ValueError("desk line is not [who, shot, text]")
        who, shot, txt = str(x[0]).strip().upper(), str(x[1]).strip(), str(x[2]).strip()
        if who not in ("W", "K"): raise ValueError("bad speaker " + who)
        if not desk.shot_ok(shot): shot = "close" if L and L[-1][1] == "wide" else "wide"
        L.append((who, shot, txt))
    if not 8 <= len(L) <= 12: raise ValueError(f"desk needs 8-12 lines, got {len(L)}")
    ex = sc.get("example")
    if ex not in desk.EXAMPLES: raise ValueError("example name missing")
    theme = sc.get("theme") if sc.get("theme") in ("crm", "faq", "new") else "faq"
    segs = topics.SEGMENTS.get(t, ["general"]); seg = sc.get("segment") if sc.get("segment") in segs else segs[0]
    op = sc.get("opener") if sc.get("opener") in desk.PICS else "notice"
    cta = f"topics.CTAS[{t!r}][{1 if sc.get('cta') == 1 and len(topics.CTAS.get(t, [])) > 1 else 0}]"
    return (f"desk({sid!r}, {seg!r}, 'A', {sc['hook'].strip()!r}, {L!r},\n {sc['end'].strip()!r}, {cta}, example={ex!r}, theme={theme!r}, opener={op!r},\n"
            f" cap_ml={sc['cap_ml'].strip()!r},\n cap_en={sc['cap_en'].strip()!r},\n cap_mg={sc['cap_mg'].strip()!r})\n\n")

def desk_num(t):
    p = PREFIX.get(t, t[:2])
    nums = [int(m) for m in re.findall(r"['\"]" + re.escape(p) + r"k(\d+)['\"]", "".join(open(f).read() for f in glob.glob(ROOT + "/" + topics.DIRS[t] + "/*.py")))]
    return p, (max(nums) if nums else 0)

def check():
    r = subprocess.run([sys.executable, CB], capture_output=True, text=True, cwd=ROOT)
    return r.returncode == 0, r.stdout + r.stderr

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--target", type=int, default=60); ap.add_argument("--per-call", type=int, default=3)
    ap.add_argument("--topics", default=""); ap.add_argument("--desk", type=int, default=0); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
    if not ai_router.available(): print("No AI keys found: add at least one provider key as a GitHub secret."); sys.exit(2)
    order = [t for t in a.topics.split(",") if t] or [t for d, t in runway() if d < 45]   # topics with 45+ days of scripts are skipped (saves the free quota)
    if not a.topics:   # topics behind the monthly lead target (bank/PRIORITY.json, weekly) are written first
        try: pr = [t for t in json.load(open(f"{ROOT}/bank/PRIORITY.json")).get("behind", []) if t in order]; order = pr + [t for t in order if t not in pr]
        except Exception: pass
    written, files, log = 0, [], []
    for t in order:
        if written >= a.target: break
        last, _, fno = existing(t)
        try: scripts, prov, model = ask(t, a.per_call, last + 1)
        except Exception as e: print(f"[writer] {t}: {e}"); log.append(f"{t}: failed ({str(e)[:120]})"); continue
        scripts = review(t, scripts, prov)
        body, ids, i = [], [], last + 1
        for sc in scripts:
            try: sid, code = render(t, sc, i); body.append(code); ids.append(sid); i += 1
            except Exception as e: print(f"[writer] {t}: dropped one ({e})")
        if not body: continue
        if toon_due(t):
            try:
                eps, tprov, tmodel, last = ask_toon(t, 2)
                stem, mx = toon_id(t, last)
                for k, ep in enumerate(eps[:2]):
                    try:
                        sid = f"{stem}{mx + 1 + k:02d}"
                        rv = review(t, [{"hook": ep["hook"], "lines": [b for _, b in ep["lines"]], "end": ep["end"], "cap_ml": ep["cap_ml"], "cap_en": ep["cap_en"], "cap_mg": ep["cap_mg"]}], tprov)
                        if not rv: continue
                        body.append(render_toon(t, ep, last, (last.get("ep") or 0) + 1 + k, sid)); ids.append(sid)
                    except Exception as e: print(f"[writer] {t}: toon episode dropped ({e})")
            except Exception as e: print(f"[writer] {t}: toon failed ({str(e)[:120]})")
        if a.desk:   # 10 Dec: desk reels, about 1 in 5 reel scripts (owner, 7 Dec)
            try:
                dsc, dprov, dmodel = ask_desk(t, a.desk)
                dsc = fix_desk(t, dsc, dprov)
                # 10 Dec: desk scripts are long, so two different AIs must back every claim with a real FACTS quote (factory/desk_check.py)
                import desk_check
                res = desk_check.check(facts(t), [{"hook": d["hook"], "lines": [x[2] for x in d["lines"] if isinstance(x, (list, tuple)) and len(x) == 3], "end": d["end"], "cap_ml": d["cap_ml"], "cap_en": d["cap_en"], "cap_mg": d["cap_mg"]} for d in dsc], avoid=dprov)
                for d, (ok_, why, by) in zip(dsc, res):
                    if not ok_: print(f"[writer] {t}: desk script rejected by the strict check: {why[:250]}")
                dp, dn = desk_num(t)
                for d in [d for d, r in zip(dsc, res) if r[0]]:
                    try: sid = f"{dp}k{dn + 1:03d}"; body.append(render_desk(t, d, sid)); ids.append(sid); dn += 1
                    except Exception as e: print(f"[writer] {t}: desk script dropped ({e})")
            except Exception as e: print(f"[writer] {t}: desk failed ({str(e)[:120]})")
        path = f"{ROOT}/{topics.DIRS[t]}/batch_ai{fno + 1:02d}.py"
        head = f"# {t}: written by a free AI ({prov} / {model}) via factory/ai_writer.py. Same rules as ops/scheduled_tasks/refill.md.\n" + HDR + "\n"
        open(path, "w").write(head + "".join(body)); files.append((path, ids, prov))
        written += len(ids); print(f"[writer] {t}: {len(ids)} scripts from {prov} -> {os.path.relpath(path, ROOT)}")
    # gate: drop every script check_bank complains about (errors name an id, or a file:line inside a script), then re-check
    def blocks(path):
        """(id, first line, last line) of each duo() block in a file"""
        out, cur = [], None
        for n, l in enumerate(open(path).read().split("\n"), 1):
            m = re.match(r"(?:duo|toon|desk)\('([a-z]+\d{2,3})'", l)
            if m:
                if cur: out.append((cur[0], cur[1], n - 1))
                cur = (m.group(1), n)
        if cur: out.append((cur[0], cur[1], 10 ** 9))
        return out
    mine = {i for _, ids, _ in files for i in ids}
    for _ in range(4):
        okk, out = check()
        if okk: break
        bad = set()
        for l in out.splitlines():
            if not l.startswith(" - "): continue
            hit = {i for i in mine if i in l}
            for path, ids, _ in files:
                if not os.path.exists(path): continue
                m = re.search(re.escape(os.path.basename(path)) + r":(\d+)", l)
                if m:
                    n = int(m.group(1)); hit |= {i for i, b0, b1 in blocks(path) if b0 <= n <= b1}
            if hit: print("[writer] rejected:", l[3:220]); bad |= hit
        if not bad: print(out[-3000:]); break
        for path, ids, prov in files:
            if not os.path.exists(path): continue
            L = open(path).read().split("\n"); drop = set()
            for i, b0, b1 in blocks(path):
                if i in bad: drop |= set(range(b0, min(b1, len(L)) + 1))
            keep = [l for n, l in enumerate(L, 1) if n not in drop]
            if not any(re.match(r"(?:duo|toon|desk)\(", l) for l in keep): os.remove(path)
            else: open(path, "w").write("\n".join(keep))
        mine -= bad; print(f"[writer] dropped {len(bad)} scripts that failed check_bank")
    okk, out = check()
    if not okk:
        for path, _, _ in files:
            if os.path.exists(path): os.remove(path)
        print("[writer] check_bank still failing; removed this run's files.\n" + out[-2000:]); sys.exit(1)
    kept = sum(len(re.findall(r"^(?:duo|toon|desk)\(", open(p).read(), re.M)) for p, _, _ in files if os.path.exists(p))
    print(f"[writer] done: {kept} scripts kept in {sum(os.path.exists(p) for p, _, _ in files)} files; " + "; ".join(log))
    if a.dry:
        for p, _, _ in files:
            if os.path.exists(p): os.remove(p)

if __name__ == "__main__": main()
