"""Checks every bank file before it reaches the factory. Exit code 1 lists every problem found.
Run: python3 factory/check_bank.py   (also runs in GitHub on every push that touches bank/ or factory/)"""
import os, re, sys, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, duo3d, voice, topics

ROOT = build.ROOT
errs = []
def err(m): errs.append(m)

# 1. loaders run and ids are unique across each bank
banks = {}
for name, fn in (("reels", build.load_bank), ("carousels", build.load_carousels), ("posters", build.load_posters), ("stories", build.load_stories)):
    try: banks[name] = fn()
    except Exception as e: err(f"{name}: loader failed: {e!r}"); banks[name] = []
    seen = {}
    for x in banks[name]:
        if x["id"] in seen: err(f"{name}: duplicate id {x['id']}")
        seen[x["id"]] = 1

FEM_ADDR = ("ചേച്ചി", "ചേച്ചീ", "മോളേ", "ഇത്താ", "ടീച്ചറേ", "സിസ്റ്റർ", "മാഡം")
MAL_ADDR = ("ചേട്ടാ", "ഏട്ടാ", "ഇക്കാ", "മോനേ", "അളിയാ", "സാറേ", "ചേട്ടായി", "മച്ചാനേ", "അണ്ണാ", "ഡാ")
def has_word(t, w): return re.search(r"(^|[\s\"'(,!?.]|[ഀ-ൿ])" + re.escape(w) + r"($|[\s\"'),!?.])", t) is not None

DESK_SELL = re.compile(r"ടീമിനോട്|ഞങ്ങളുടെ|ഞങ്ങളോട്|നമ്മുടെ ടീം|ഉറപ്പ്|ഉറപ്പാക്ക|ഗ്യാരന്റി|ബന്ധപ്പെടൂ|ഡിഎം ചെയ്യൂ")   # 10 Dec: no selling, no guarantees in desk dialogue

# 2. locations exist, have stills, and their drawn people match the names
def stills(scene):
    d = f"{ROOT}/assets/stills" + ("/" + duo3d.SCENES[scene]["dir"] if duo3d.SCENES[scene]["dir"] else "")
    return os.path.isdir(d) and any(f.endswith((".png", ".jpg")) for f in os.listdir(d))
for k, v in duo3d.SCENES.items():
    for n in v["names"]:
        if not voice.gender_known(n): err(f"location {k}: name {n} is in neither FEMALE nor MALE in voice.py")
    if not stills(k): err(f"location {k}: no stills in assets/stills")
for s in banks["reels"]:
    sid = s["id"]
    if s["kind"] == "duo3d":
        sc = s.get("scene") or "teashop"
        if sc not in duo3d.SCENES: err(f"{sid}: scene '{sc}' is not a key of duo3d.SCENES"); continue
        nm = s.get("names") or duo3d.SCENES[sc]["names"]
        for n in nm:
            if not voice.gender_known(n): err(f"{sid}: name {n} is in neither FEMALE nor MALE in voice.py (its voice would be guessed)")
        if sc in duo3d.GROUPS:   # will be moved: at least one place must fit
            if not [x for x in duo3d.GROUPS[sc] if stills(x) and duo3d.fits(x, nm)]: err(f"{sid}: no {sc}-group location fits names {nm}")
        elif not duo3d.fits(sc, nm): err(f"{sid}: names {nm} do not match the people drawn in {sc} {duo3d.SCENES[sc]['names']}")
        for who, cam, txt in s["lines"]:
            if who not in ("A", "V") or cam not in ("A", "V", "wide"): err(f"{sid}: bad speaker/camera {who}/{cam}")
            elif cam not in (who, "wide"): err(f"{sid}: camera {cam} on a line spoken by {who}: close-ups exist only of the speaker (stills {cam}_{who.lower()} missing); use cam '{who}' or 'wide'")
    elif s["kind"] == "toon":
        import toon as _toon
        for k, v in s["cast"].items():
            n, ty = (v if isinstance(v, (tuple, list)) else (v, None))
            if not voice.gender_known(n): err(f"{sid}: toon name {n} is in neither FEMALE nor MALE in voice.py")
            if ty and ty not in _toon.TYPES: err(f"{sid}: toon type {ty} unknown (toon.TYPES)")
        for who, txt in s["lines"]:
            if who not in s["cast"]: err(f"{sid}: toon speaker {who} not in cast")
            if len(txt) > 130: err(f"{sid}: toon line over 130 chars")
        if len(s["lines"]) > 6: err(f"{sid}: toon story over 6 lines")
        if s.get("mentor", "B") not in s["cast"]: err(f"{sid}: mentor not in cast")
        if not (1 <= len(s["rules"]) <= 3): err(f"{sid}: toon needs 1-3 rules")
        if len(s["card"]["rows"]) > 4: err(f"{sid}: toon card over 4 rows")
    elif s["kind"] == "desk":   # 10 Dec: 2D desk reels (factory/desk.py)
        import desk as _desk
        L = s["lines"]
        if not (7 <= len(L) <= 12): err(f"{sid}: desk needs 7-12 lines (30-50 s), has {len(L)}")
        tot = 0
        for ln in L:
            if not (isinstance(ln, (list, tuple)) and len(ln) == 3): err(f"{sid}: desk line must be (who, shot, text)"); continue
            who, shot, txt = ln; tot += len(txt)
            if who not in ("W", "K"): err(f"{sid}: desk speaker {who} must be W (worried) or K (knows)")
            if not _desk.shot_ok(shot): err(f"{sid}: desk shot '{shot}' unknown (wide, close, react:<{'/'.join(_desk.EXPRS)}>, panel:<pic>, think:<pic>, gag:papers/shake; pics in desk.PICS)")
            if len(txt) > 110: err(f"{sid}: desk line over 110 chars")
        if not (380 <= tot <= 700): err(f"{sid}: desk dialogue is {tot} characters (380-700 keeps the reel at about 30-50 s; the voice says ~16 a second)")
        for wd in re.split(r"\s+", s["hook"]):
            if len(wd) > 15: err(f"{sid}: hook word '{wd}' is too long for the cover (max 15 characters a word)")
        if L and L[0][0] != "W": err(f"{sid}: a desk reel opens with the worried person's question (first line W)")
        kinds = [str(x[1]).split(":")[0] for x in L if len(x) == 3]
        if kinds.count("panel") + kinds.count("think") < 2: err(f"{sid}: desk needs at least 2 panel/think shots (a new picture every few seconds)")
        if not ({"react", "gag"} & set(kinds)): err(f"{sid}: desk needs a reaction or a gag shot")
        ex = s.get("example")
        if ex not in _desk.EXAMPLES: err(f"{sid}: desk example name '{ex}' must be one of desk.EXAMPLES")
        elif not voice.gender_known(ex): err(f"{sid}: example {ex} is in neither FEMALE nor MALE in voice.py")
        else:
            stem = ex[:-1] if ex[-1] in "ൽൻർൾൺ്ംാിീുൂെേൈൊോ" else ex
            if not any(stem in x[2] for x in L if len(x) == 3): err(f"{sid}: the example person {ex} is never named in the dialogue")
        alltxt = " ".join(str(x[2]) for x in L if len(x) == 3)
        for nm in _desk.named_cast(alltxt):   # the pair is chosen at build time, so the dialogue must not name it
            err(f"{sid}: desk dialogue names cast member {nm} (cast names are added by the factory)")
        if s.get("pair"):
            pr = s["pair"]
            if len(pr) != 2 or any(k not in _desk.CAST for k in pr) or pr[0] == pr[1]: err(f"{sid}: pair {pr} must be two different desk.CAST keys")
            elif pr[1] not in _desk.knowers(s.get("topic") or "co"): err(f"{sid}: {pr[1]} cannot be the knower for topic {s.get('topic')} (desk.knowers)")
        if s.get("room") and s["room"] not in _desk.ROOMS: err(f"{sid}: room {s['room']} is not in desk.ROOMS")
        m_ = DESK_SELL.search(alltxt + " " + s["hook"] + " " + s["end"])
        if m_: err(f"{sid}: desk text has '{m_.group(0)}' (no selling, no guarantees)")
        if s.get("opener") and s["opener"] not in _desk.PICS: err(f"{sid}: opener {s['opener']} is not in desk.PICS")
        if not s.get("pair"):   # the people are chosen at build time: no gendered address words
            for w in FEM_ADDR + MAL_ADDR:
                if has_word(alltxt, w): err(f"{sid}: desk dialogue uses '{w}' but the pair (and their genders) is chosen at build time")
    elif s["kind"] == "chat":
        for n in s["names"]:
            if not voice.gender_known(n): err(f"{sid}: chat name {n} is in neither FEMALE nor MALE in voice.py")
        for who, txt in s["lines"]:
            if who not in (0, 1): err(f"{sid}: bad chat speaker {who}")
    if s["hook"].count("\n") > 2: err(f"{sid}: hook has more than 3 lines")

# 3. every reel, carousel and poster ends with one of the keyword CTAs
import importlib.util
_b1 = importlib.util.spec_from_file_location("b1", f"{ROOT}/bank/batch01.py"); _m = importlib.util.module_from_spec(_b1); _b1.loader.exec_module(_m)
ctas = {"co": {_m.CTA_START, _m.CTA_NAME, _m.CTA_AFTER, _m.CTA_DOCS}, **{t: set(v) for t, v in topics.CTAS.items()}}
PREFIX = {"co": "co", "fel": "fl", "sya": "sy", "vet": "vt", "pmv": "pv", "kwf": "kw", "kla": "la", "cr": "cp", "price": "pr", "sell": "sl", "comm": "cm", "gig": "gg"}
for name in ("reels", "carousels", "posters", "stories"):
    for x in banks[name]:
        t = x.get("topic") or "co"
        if name != "stories" and tuple(x.get("cta") or ()) not in ctas[t]: err(f"{x['id']}: cta is not one of the {t} topic's CTAs (topics.py / batch01.py)")
        if x.get("segment") and x["segment"] not in topics.SEGMENTS[t]: err(f"{x['id']}: segment {x['segment']} is not a {t} segment (topics.SEGMENTS)")
        if t in PREFIX and not x["id"].startswith(PREFIX[t]): err(f"{x['id']}: {t} ids must start with '{PREFIX[t]}' (unique across topics)")
# 3a. every topic segment has a "who it is for" line in captions.SEGMENT (otherwise its captions miss the segment line)
import captions
for t, segs in topics.SEGMENTS.items():
    for g in segs:
        if g not in captions.SEGMENT: err(f"topic {t}: segment {g} has no line in captions.SEGMENT (add ml/en/mg in factory/captions.py)")
        elif any(not captions.SEGMENT[g].get(l) for l in ("ml", "en", "mg")): err(f"captions.SEGMENT[{g}] needs ml, en and mg")
for t in banks["stories"]:
    if t["kind"] == "contact" and t["kw"] not in topics.BASES[t.get("topic") or "co"]: err(f"{t['id']}: keyword {t['kw']} is not one of its topic's keywords")
for p in banks["posters"]:
    if p["layout"] not in ("fact", "myth", "deadline", "check"): err(f"{p['id']}: unknown layout {p['layout']}")

# 3c. every English word the voice reads must have a Malayalam spelling in factory/speak_ml.py SAY (acronyms are spelled out)
import speak_ml
for x in banks["reels"]:
    for t in build.spoken_texts(x):
        for w in speak_ml.unknown_latin(t): err(f"{x['id']}: the voice cannot say '{w}': add it to SAY in factory/speak_ml.py (Malayalam spelling) or write it in Malayalam")

# 4. no rupee sign and no service-price words in any bank text (statutory late fee "ലേറ്റ് ഫീ" is allowed)
PRICE = re.compile(r"(^|[\s\"'(.,!?])(വില|വിലയ്ക്ക്|ചാർജ്|ചാർജ്ജ്|ഡിസ്കൗണ്ട്|ഓഫർ|ഓഫറ്|പാക്കേജ്|ഫ്രീ|സൗജന്യ\w*|റേറ്റ്|റേറ്റുകൾ|price|prices|discount|cheap|affordable|offer|offers|package|packages|free|rate|rates|tariff)($|[\s\"'),.!?])", re.I)
# Art Paisa (owner, 13 Dec): never promise results (orders, sales, ranking, leads)
NOPE = re.compile(r"ഗ്യാരന്റി|ഗ്യാരണ്ടി|ഉറപ്പായും\s*(ഓർഡർ|സെയിൽ|ലീഡ്)|100\s*%|guarantee[ds]?|guaranteed|rank\s*1|#1\s*on\s*google|overnight\s*success", re.I)   # Art Paisa (owner, 13 Dec): never promise results
for f in sorted(glob.glob(f"{ROOT}/bank/*.py") + glob.glob(f"{ROOT}/bank/*/*.py")):
    for k, line in enumerate(open(f, encoding="utf-8"), 1):
        if line.lstrip().startswith("#"): continue
        line = re.sub(r"(?i)late[ -]fees?", "", line)   # statutory GST / ROC late fees are facts, not prices
        if "₹" in line: err(f"{os.path.basename(f)}:{k}: ₹ symbol")
        m = None if "/bank/price/" in f.replace(os.sep, "/") else PRICE.search(line)   # owner, 30 Nov: the pricing topic teaches pricing; ₹ and rupee amounts (4b) still apply there
        if m: err(f"{os.path.basename(f)}:{k}: price word '{m.group(2)}' (only statutory penalties may appear)")
        n = NOPE.search(line)
        if n: err(f"{os.path.basename(f)}:{k}: '{n.group(0)}' (owner: never promise results)")

# 4b. every rupee amount must be a statutory penalty (or penalty arithmetic / a quiz's wrong option already reviewed).
#     A new amount fails here: if it really is penalty maths from the checked facts, add it to RUPEE_OK.
RUPEE_OK = set()   # BlueShell: no rupee amounts at all
RUPEE = re.compile(r"(\S+(?: ലക്ഷം)?) രൂപ")
def texts(x):   # every string inside an item
    if isinstance(x, str): yield x
    elif isinstance(x, (list, tuple)):
        for y in x: yield from texts(y)
    elif isinstance(x, dict):
        for k, y in x.items():
            if k != "cta": yield from texts(y)
for name, xs in banks.items():
    for x in xs:
        for t in texts(x):
            for m in RUPEE.finditer(t.replace("\n", " ")):
                amt = m.group(1).strip("\"'(:")
                if amt not in RUPEE_OK: err(f"{x['id']}: amount '{amt} രൂപ' is not a known statutory penalty (no service prices)")

# 4c. no emoji in on-screen text (chat bubbles are exempt: the chat renderer drops emoji)
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿⭐✅]")
for name, xs in banks.items():
    for x in xs:
        for k, v in x.items():
            if name == "reels" and x["kind"] == "chat" and k == "lines": continue
            if k == "cta": continue
            for t in texts(v):
                if EMOJI.search(t): err(f"{x['id']}: emoji in on-screen text ({k})")

# 4d. dialogue fits the people: address words match the listener's gender; nobody calls themselves by name
for s in banks["reels"]:
    if s["kind"] != "duo3d": continue
    sc = s.get("scene") or "teashop"
    if sc not in duo3d.SCENES: continue
    nm = s.get("names") or duo3d.SCENES[sc]["names"]; N = {"A": nm[0], "V": nm[1]}
    for who, cam, txt in s["lines"]:
        if who not in N: continue
        lis = N["V" if who == "A" else "A"]; lf = voice.is_female(lis)
        for w in (MAL_ADDR if lf else FEM_ADDR):
            if has_word(txt, w): err(f"{s['id']}: {N[who]} calls {lis} '{w}' (wrong gender for the listener)")
        own = N[who]; first = re.split(r"[\s,!?.]", txt.strip(), maxsplit=1)[0]
        if len(own) > 2 and first != own and first.startswith(own[:-1]) and len(first) <= len(own) + 4:
            err(f"{s['id']}: {own} seems to address themselves ('{first}')")
        if txt.strip().startswith(own + ","): err(f"{s['id']}: {own} addresses themselves by name")

# 4e. length limits: the longest texts that are known to render without overflow (raise only after a test render)
LIMITS = dict(hook_line=38, end_line=32, duo_line=130, chat_line=122, lines=11, list_title=54, list_text=94, list_items=3,
              slide_title=42, slide_text=103, slides=5, car_hook_lines=4, p_tag=28, p_big=17, p_text=112, p_myth=67, p_truth=94,
              p_title=35, p_item=52, p_items=5, s_title=41, s_body=125, s_q=124, s_a=29, s_why=91, s_line=63)
def over(i, key, n):
    if n > LIMITS[key]: err(f"{i}: {key} is {n} characters/items (limit {LIMITS[key]}); shorten it so it fits on screen")
for s in banks["reels"]:
    for l in s["hook"].split("\n"): over(s["id"], "hook_line", len(l))
    for l in s["end"].split("\n"): over(s["id"], "end_line", len(l))
    if s["kind"] == "duo3d": [over(s["id"], "duo_line", len(l[2])) for l in s["lines"]]; over(s["id"], "lines", len(s["lines"]))
    if s["kind"] == "chat": [over(s["id"], "chat_line", len(l[1])) for l in s["lines"]]; over(s["id"], "lines", len(s["lines"]))
    if s["kind"] == "list":
        over(s["id"], "list_items", len(s["items"]))
        for a, b in s["items"]: over(s["id"], "list_title", len(a)); over(s["id"], "list_text", len(b))
for c in banks["carousels"]:
    for l in c["hook"].split("\n"): over(c["id"], "hook_line", len(l))
    for l in c["end"].split("\n"): over(c["id"], "end_line", len(l))
    over(c["id"], "car_hook_lines", c["hook"].count("\n") + 1); over(c["id"], "slides", len(c["slides"]))
    for a, b in c["slides"]: over(c["id"], "slide_title", len(a)); over(c["id"], "slide_text", len(b))
for p in banks["posters"]:
    for k in ("tag", "big", "text", "myth", "truth", "title"):
        if k in p: over(p["id"], "p_" + k, len(p[k]))
    if "items" in p: over(p["id"], "p_items", len(p["items"])); [over(p["id"], "p_item", len(i)) for i in p["items"]]
for t in banks["stories"]:
    for k in ("title", "body", "q", "a", "why", "line"):
        if k in t: over(t["id"], "s_" + k, len(t[k]))

# 5. repeated or near-duplicate hooks (reels and carousels) and poster angles
import difflib
def norm(t): return re.sub(r"[\s\"'.,!?:…]+", "", t)
for name in ("reels", "carousels"):
    hs = [(x["id"], norm(x["hook"])) for x in banks[name]]
    for a in range(len(hs)):
        for b in range(a + 1, len(hs)):
            if hs[a][1] == hs[b][1] or difflib.SequenceMatcher(None, hs[a][1], hs[b][1]).ratio() > 0.85:
                err(f"{hs[b][0]}: hook repeats / nearly repeats {hs[a][0]}")
pa = [(p["id"], norm(p.get("big", "") + p.get("text", "") + p.get("myth", "") + p.get("title", "") + "".join(p.get("items", [])))) for p in banks["posters"]]
for a in range(len(pa)):
    for b in range(a + 1, len(pa)):
        if difflib.SequenceMatcher(None, pa[a][1], pa[b][1]).ratio() > 0.8: err(f"{pa[b][0]}: poster nearly repeats {pa[a][0]}")

# tips + news (owner, 19 Nov night): news / opportunity / correction must cite an official source and an "as of" date
import re as _re
OFFICIAL = ("mca.gov.in", "gst.gov.in", "cbic.gov.in", "dgft.gov.in", "dpiit.gov.in", "startupindia.gov.in", "startupmission.in",
            "fssai.gov.in", "ipindia.gov.in", "udyamregistration.gov.in", "msme.gov.in", "rbi.org.in", "incometax.gov.in",
            "egazette.gov.in", "pib.gov.in", "icai.org", "icsi.edu",
            "norkaroots.org", "epfindia.gov.in", "esic.gov.in", "labour.gov.in", "kerala.gov.in", "ksmart.lsgkerala.gov.in", "lsgkerala.gov.in",
            "mudra.org.in", "kviconline.gov.in", "npci.org.in", "sebi.gov.in")   # 20-topic sources (27 Nov)
for x in banks["reels"]:
    th = x.get("theme")
    if th not in (None, "crm", "faq", "new", "tip", "news", "opportunity", "correction", "thanks"): err(f"{x['id']}: unknown theme {th}")
    if th in ("news", "opportunity", "correction"):
        src = str(x.get("source") or "")
        if not any(d in src for d in OFFICIAL): err(f"{x['id']}: {th} needs source= an official URL ({', '.join(OFFICIAL[:4])} ...)")
        if not _re.fullmatch(r"20\d\d-\d\d-\d\d", str(x.get("as_of") or "")): err(f"{x['id']}: {th} needs as_of='YYYY-MM-DD' (date of the circular)")
        if x.get("expires") and not _re.fullmatch(r"20\d\d-\d\d-\d\d", str(x["expires"])): err(f"{x['id']}: expires must be YYYY-MM-DD")
        if th == "correction" and not x.get("corrects"): err(f"{x['id']}: correction needs corrects='<id of the wrong reel>'")

# 6. FSSAI old limits (24 Nov correction; 27 Nov a stale captions.py line put them back into posted captions): no script text
#    and no generated caption may pair FSSAI with the old Rs 12 lakh / Rs 20 crore limits. Only theme "correction" may quote
#    them ("it was Rs 12 lakh"). The captions are built the way build.recaption builds them.
FSSAI_RE = re.compile(r"fssai|എഫ്\.?\s*എസ്\.?\s*എസ്\.?\s*എ\.?\s*ഐ|foscos", re.I)
OLD_FSSAI = re.compile(r"(?<![\d.,])(?:12\s*(?:lakhs?|lacs?|lakks?|laksham|lks?\b|l\b|ലക്ഷ|ലക്ഷം)|20\s*(?:crores?|cr\b|kodi|കോടി))"
                       r"|12,00,000|പന്ത്രണ്ട്\s*ലക്ഷ|ഇരുപത്\s*കോടി|(?<![a-z])(?:twelve\s+lakh|twenty\s+crore|panthrandu\s+lakh|irupathu\s+(?:crore|kodi))", re.I)
def old_fssai(txt): return bool(FSSAI_RE.search(txt) and OLD_FSSAI.search(txt))
for k, v in captions.TOPIC.items():
    for l, txt in v.items():
        if (k in ("FSSAI", "FOOD") or FSSAI_RE.search(txt)) and OLD_FSSAI.search(txt): err(f"captions.TOPIC[{k}][{l}] quotes the old FSSAI limits (Rs 12 lakh / Rs 20 crore); since 1 Apr 2026 they are Rs 1.5 crore / Rs 50 crore")
for name, xs in banks.items():
    for x in xs:
        if x.get("theme") == "correction": continue
        t = "\n".join(texts(x))
        if x.get("topic") == "fssai" and OLD_FSSAI.search(t) or old_fssai(t):
            err(f"{x['id']}: quotes the old FSSAI limits (Rs 12 lakh / Rs 20 crore); since 1 Apr 2026: Rs 1.5 crore / Rs 50 crore"); continue
        if name == "stories" or not x.get("cta"): continue   # stories get no caption from captions.caption
        try:
            sc = dict(x, kw="CHECK", base=x["cta"][0].split()[0])
            cap = captions.caption(sc, sc["caption"].split("\n")[0] if name == "posters" else sc["hook"].replace("\n", " "))
        except Exception as e: err(f"{x['id']}: caption failed: {e!r}"); continue
        if old_fssai(cap) or x.get("topic") == "fssai" and OLD_FSSAI.search(cap):
            err(f"{x['id']}: its caption quotes the old FSSAI limits (Rs 12 lakh / Rs 20 crore); fix captions.py TOPIC / SEGMENT or the cap_* text")

print(f"reels {len(banks['reels'])}, carousels {len(banks['carousels'])}, posters {len(banks['posters'])}, stories {len(banks['stories'])}")
if errs:
    print(f"{len(errs)} problem(s):"); [print(" -", e) for e in errs]; sys.exit(1)
print("bank OK")
