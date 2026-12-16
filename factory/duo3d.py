import time
import re
"""3D two-person dialogue reel in one of ~50 Kerala / Gulf locations; background sound varies per reel."""
import json, math
import numpy as np
from PIL import Image, ImageDraw
from common import *
from voice import say

# Settings: each has its own stills folder, default people and ambience. Scripts may override names.
# name pair (A, V) and sound kind per location; scripts may override names.
_S = dict(
    teashop=("അനു", "വിഷ്ണു", "street"), office=("നേഹ", "രാഹുൽ", "indoor"), home=("സ്നേഹ", "അരുൺ", "indoor"), gulf=("ഷിജു", "ഫൈസൽ", "indoor"),
    busstop=("ജിബിൻ", "അഖിൽ", "street"), hospital=("ലക്ഷ്മി", "ജോസഫ്", "busy"), bank=("ശ്രുതി", "മനോജ്", "busy"), canteen=("ആതിര", "അമൽ", "busy"),
    shop=("ബിനു", "സുരേഷ്", "street"), beach=("ദിവ്യ", "നിഖിൽ", "water"), cafe=("ആൽവിൻ", "റോഷൻ", "indoor"), airport=("ഷമീർ", "റഫീഖ്", "busy"),
    farm=("വാസു", "ഗോപി", "nature"), thattukada=("സിജോ", "ബിജു", "night"), autostand=("സജി", "ഷാജി", "street"), ferry=("മീര", "ടോണി", "water"),
    metro=("അഞ്ജലി", "കിരൺ", "busy"), rubber=("ജോയി", "തോമസ്", "nature"), fishmarket=("സുമ", "ആന്റണി", "busy"), textile=("രമ്യ", "പ്രകാശ്", "indoor"),
    weddinghall=("കാവ്യ", "ശരത്", "busy"), classroom=("നിമ്മി", "ആദർശ്", "indoor"), library=("ഗ്രീഷ്മ", "അനൂപ്", "indoor"), gym=("റിയ", "ജസ്റ്റിൻ", "indoor"),
    salon=("സോണിയ", "വിനീത്", "indoor"), mobileshop=("ഹന്ന", "ഫഹദ്", "street"), bakery=("ജിഷ", "സാബു", "street"), hotellobby=("നീതു", "ജെയ്സൺ", "indoor"),
    rooftop=("ആര്യ", "ശ്യാം", "night"), balcony=("അമ്മു", "വിവേക്", "nature"), kitchen=("ബിന്ദു", "രാജേഷ്", "indoor"), veranda=("ശശി", "ബാലൻ", "nature"),
    railway=("ഷീബ", "ദിനേശ്", "busy"), hostel=("അലീന", "സഞ്ജു", "indoor"), garage=("ഐശ്വര്യ", "ജിതിൻ", "indoor"), pharmacy=("സിനി", "പ്രവീൺ", "street"),
    tailor=("ഉഷ", "മോഹനൻ", "indoor"), homestay=("ടീന", "ജോമോൻ", "nature"), munnar=("സെലിൻ", "ബേസിൽ", "nature"), handloom=("ലീല", "കുമാർ", "indoor"),
    park=("ഗായത്രി", "അനന്തു", "nature"), juiceshop=("റസിയ", "നൗഷാദ്", "street"), foodcourt=("മരിയ", "ഡെന്നിസ്", "busy"), akshaya=("സുധ", "രമേശ്", "busy"),
    photocopy=("അശ്വതി", "ഉണ്ണി", "street"), petrolpump=("സന്തോഷ്", "ഷിബു", "street"), courier=("ജയ", "അരവിന്ദ്", "street"), gulfoffice=("ഷഹാന", "ആസിഫ്", "indoor"),
    gulfroom=("നസീർ", "ഷംസു", "indoor"), mall=("സുമയ്യ", "ജാഫർ", "busy"),
    houseboat=("ശ്രീജിത്ത്", "ബൈജു", "nature"), jetty=("റിയാസ്", "അജ്മൽ", "nature"), canal=("അനീഷ്", "സുനിൽ", "nature"), sunset=("മനു", "ലിജോ", "nature"))   # BlueShell scenes
SCENES = {k: dict(dir="" if k == "teashop" else k, names=(a, b), amb=m) for k, (a, b, m) in _S.items()}
# a script written for one of the 4 original settings can play in any of these compatible places
GROUPS = {
    "teashop": ["office", "shop", "mobileshop", "cafe", "bakery", "salon", "textile", "pharmacy", "hospital", "classroom", "gulfoffice", "gulfroom", "home", "hotellobby", "homestay", "foodcourt", "courier", "tailor", "akshaya", "teashop", "juiceshop"],   # Art Paisa: business-owner places
    "office": ["office", "cafe", "garage", "library", "hostel", "akshaya", "photocopy", "courier", "metro", "canteen", "classroom", "bank", "hotellobby", "foodcourt", "mobileshop", "pharmacy", "tailor", "textile", "salon", "gym", "handloom"],
    "home": ["home", "kitchen", "veranda", "balcony", "rooftop", "hospital", "weddinghall"],
    "gulf": ["gulf", "gulfroom", "gulfoffice", "mall", "airport"],
}
def fits(scene, names):
    """True when the two names have the same genders as the two people drawn in this location
    (each location's default names describe its 3D characters: left A, right V)."""
    from voice import is_female
    return tuple(is_female(n) for n in names) == tuple(is_female(n) for n in SCENES[scene]["names"])

def available(scene):
    import os
    d = f"{ROOT}/assets/stills" + ("/" + SCENES[scene]["dir"] if SCENES[scene]["dir"] else "")
    return (os.path.exists(f"{d}/wide_rest.png") or os.path.exists(f"{d}/wide_rest.jpg")) and os.path.exists(f"{d}/V_v.png")
_CACHE = {}
def looks(scene):
    """Cast looks rendered for this location: 0 = the original pair, 1-3 = extra looks (same genders, new faces/clothes)."""
    import os
    return [0] + [n for n in (1, 2, 3) if os.path.exists(f"{ROOT}/assets/stills/looks/{scene}/{n}/V_v.png")]
def assets(scene="teashop", look=0):
    import os
    if (scene, look) not in _CACHE:
        ST = f"{ROOT}/assets/stills" + ("/" + SCENES[scene]["dir"] if SCENES[scene]["dir"] else "")
        if look: ST = f"{ROOT}/assets/stills/looks/{scene}/{look}"
        ov = json.load(open(f"{ST}/ov.json")) if os.path.exists(f"{ST}/ov.json") else None
        def load(cam, tag):
            rp = f"{ST}/{cam}_rest.jpg" if os.path.exists(f"{ST}/{cam}_rest.jpg") else f"{ST}/{cam}_rest.png"
            rest = Image.open(rp).convert("RGBA")
            if tag == "rest": return rest
            v = Image.open(f"{ST}/{cam}_{tag}.png").convert("RGBA"); out = rest.copy()
            out.alpha_composite(v, tuple(ov[f"{cam}_{tag}"]) if ov else (0, 0)); return out
        img = {("wide", "rest"): load("wide", "rest"), ("wide", "A"): load("wide", "a"), ("wide", "V"): load("wide", "v"),
               ("A", "rest"): load("A", "rest"), ("A", "A"): load("A", "a"), ("V", "rest"): load("V", "rest"), ("V", "V"): load("V", "v")}
        import os
        if os.path.exists(f"{ST}/movers.json"):
            mov = json.load(open(f"{ST}/movers.json"))
            fg = {c: Image.open(f"{ST}/{c}_fgmask.png").convert("RGBA").getchannel("A") for c in ("wide", "A", "V")}
            spr = {(c, n): Image.open(f"{ST}/{c}_{n}.png").convert("RGBA") for c in ("wide", "A", "V") for n in ("auto", "cyc")}
        else: mov, fg, spr = None, None, None
        _CACHE[(scene, look)] = (img, mov, fg, spr)
    return _CACHE[(scene, look)]

class Deferred(Exception):
    """15 Dec (owner): only full story-style reels are made. A short script whose rewrite could not be done now
    (free AIs at their daily limit) is skipped and tried again in a later run - never built in the weak old style."""

AI_DOWN = {"v": False, "t": 0}

def _facts(t):
    try:
        import topics
        return str(getattr(topics, "FACTS_" + str(t or "").upper(), ""))[:2500]
    except Exception: return ""

def prepare(s, nm, _ctag=""):
    """Script -> (spoken opening, dialogue lines). Shared by duo3d and stick."""
    hk = ""; body = list(s["lines"])
    if len(body) <= 4 and AI_DOWN["v"] and time.time() - AI_DOWN["t"] < 1200: raise Deferred("free AIs at their limit (retry in 20 min)")
    if len(body) <= 4:
        try:
            import speak_ml, ai_router
            src = " / ".join(f"{w}: {x}" for w, _, x in body)
            sysm = (f"Rewrite a short Malayalam Instagram reel dialogue between {nm[0]} (the ASKER: has a real situation, asks, reacts, decides) and {nm[1]} (the ANSWERER: knows and explains). "
                    "Shape (6 to 8 lines): 1) ASKER, calling the other by name, states his concrete situation in one line and asks the real question; 2) ANSWERER gives the clear answer; "
                    "3) ASKER asks ONE short follow-up or reacts; 4-5) ANSWERER explains why it matters / what goes wrong if ignored, with one concrete detail; last line) ASKER says what he will do now. "
                    "The ASKER never explains or gives facts; the ANSWERER never asks the main question. Each line one idea, under 90 characters, natural spoken Malayalam. "
                    "Use ONLY facts from the given dialogue, hook and FACTS list - prefer one concrete detail from FACTS in the answer; add nothing else: no prices, offers, guarantees, company names or staff. "
                    "One answer line must be worth forwarding to a friend in the same situation (a mistake to avoid or a check to make). "
                    "Vary the opening: a plain question, or a worry then the question, or a mistake someone almost made. " +
                    (f"The ASKER's first line must clearly say the setting ({_ctag}) so a stranger understands at once. " if _ctag else "") +
                    "Malayalam script only, no English letters, no digits, no 'comment' line. "
                    'Reply JSON {"lines": [["A","..."],["V","..."], ...]} where A is the ASKER and V the ANSWERER.')
            ans, _, _ = ai_router.chat([{"role": "system", "content": sysm}, {"role": "user", "content": f"Hook: {s.get('hook','')}\nDialogue: {src}\nFACTS: {_facts(s.get('topic'))}"}], json_mode=True, max_tokens=3000, temperature=0.4, timeout=90)
            raw = ans if isinstance(ans, list) else (ans or {}).get("lines") or next((v for v in (ans or {}).values() if isinstance(v, list)), [])
            L = []
            if raw and all(isinstance(it, str) and ":" not in it[:20] for it in raw):   # plain strings, no labels: they alternate A, V, A...
                raw = [["A" if k % 2 == 0 else "V", it] for k, it in enumerate(raw)]
            for it in raw:   # free AIs return ["A","text"], {"speaker":"A","text":..} or "A: text" - accept all
                if isinstance(it, dict): w, x = it.get("speaker") or it.get("who") or it.get("role") or "", it.get("text") or it.get("line") or ""
                elif isinstance(it, (list, tuple)) and len(it) >= 2:
                    w, x = it[0], it[1]
                    if len(str(w)) > len(str(x)): w, x = x, w   # some AIs give [text, speaker]
                elif isinstance(it, str) and ":" in it: w, x = it.split(":", 1)
                else: continue
                w = "A" if str(w).strip().upper().startswith("A") or str(w).strip() == nm[0] else "V"
                x = re.sub(r"[A-Za-z0-9]+", "", str(x)).strip(" ,.-")   # stray English/digits dropped, not the whole script
                if len(x) >= 4: L.append((w, x))
            if L and L[0][0] != "A": L = [("A" if w == "V" else "V", x) for w, x in L]   # AI swapped the labels
            bad = re.compile(r"(?<![\u0D00-\u0D7F])(വില|വിലയ്ക്ക്|ഫീസ്|ചാർജ്|ഓഫർ|പാക്കേജ്|ഫ്രീ|കമന്റ്)(?![\u0D00-\u0D7F])")
            why = ("lines %d" % len(L) if not 5 <= len(L) <= 9 else "V answers <2" if sum(w == "V" for w, _ in L) < 2
                   else "banned word" if any(bad.search(x) for _, x in L) else "line too long" if any(len(x) > 140 for _, x in L) else "")
            ok = not why
            if ok:
                newbody = []   # NOT "out": that name is the video path (reusing it made every rewritten reel fail, 14 Dec)
                for k, (w, x) in enumerate(L):
                    cam = "wide" if k in (0, len(L) - 1) or k % 3 == 0 else w
                    newbody.append((w, cam, x))
                body = newbody; print("dialogue rewritten into asker/answerer shape:", len(body), "lines", flush=True)
            else: print("dialogue rewrite rejected (%s), keeping the original:" % why, str(raw)[:200], flush=True)
        except Exception as e:
            print("dialogue rewrite failed:", str(e)[:160], flush=True)
            if "all AI providers failed" in str(e): AI_DOWN["v"] = True; AI_DOWN["t"] = time.time()
    if len(body) <= 4: raise Deferred("rewrite not possible now; retry in a later run")
    if len(body) <= 4:   # fall back to the v14 spoken opening question when the rewrite did not happen
        # 13 Dec (owner, 2nd fix): a short hook alone still felt like joining mid-conversation. A free AI writes ONE complete opening
        # line for A (addressed to V by name) that states the situation and asks the real question, so a stranger understands at once.
        hk = re.sub(r"[^\w\s?.,!\u0D00-\u0D7F-]", "", " ".join(str(s.get("hook", "")).split("\n"))).strip()
        if hk and not hk.endswith(("?", ".", "!")): hk += "?"
        try:
            import speak_ml, ai_router
            first = " / ".join(f"{w}: {x}" for w, _, x in list(s["lines"])[:3])
            ans, _, _ = ai_router.chat([{"role": "system", "content": f"You write the OPENING spoken line of a short Malayalam Instagram reel. {nm[0]} speaks first, to {nm[1]} (call them by name; never say your own name, {nm[0]}). In ONE or TWO short sentences, say the situation in plain words AND ask the real question, so a stranger who just started watching understands the topic at once. Malayalam script only, no English letters (write words like website/app/online in Malayalam script). No greetings, no prices. Reply as JSON {{\"line\": \"...\"}}."}, {"role": "user", "content": f"Hook: {hk}\nThe dialogue that follows: {first}"}], json_mode=True, max_tokens=250, temperature=0.4, timeout=40)
            op = str((ans or {}).get("line", "")).strip()
            own = str(nm[0]).strip()[:3]   # the speaker must not say their own name (seen 14 Dec: "...നിമ്മി, ഇത് എങ്ങനെ...")
            if op and own and own in op.split(",")[-1] + " ".join(op.split()[1:]): op = ""
            if op and not speak_ml.unknown_latin(op) and 8 <= len(op) <= 220: hk = op
            elif speak_ml.unknown_latin(hk): hk = ""
        except Exception as e:
            print("opening line AI failed, using the hook:", e, flush=True)
            try:
                import speak_ml
                if speak_ml.unknown_latin(hk): hk = ""
            except Exception: pass
        if not hk: print("no spoken opening for this reel", flush=True)
    # 15 Dec (owner): the spoken opening line and A's first line often said the same question twice. If they overlap,
    # keep only one: drop A's first line when the opener already asks it.
    def _stems(t): return {w[:4] for w in re.findall(r"[\u0D00-\u0D7F]+", t) if len(w) > 2}
    if hk and body and body[0][0] == "A":
        a, b = _stems(hk), _stems(body[0][2])
        if a and b and len(a & b) / max(1, min(len(a), len(b))) >= 0.34:
            body = body[1:]; print("dropped A's first line (repeated the opening question)", flush=True)
    return hk, body

def build(s, out, seed=0):
    from voice import voice_for
    scene = s.get("scene", "teashop"); IMG, MOV, FG, SPR = assets(scene, s.get("look", 0))
    nm = s.get("names") or SCENES[scene]["names"]
    if not fits(scene, nm): raise ValueError(f"names {nm} do not match the people drawn in {scene} {SCENES[scene]['names']}")
    NAMES = {"A": (nm[0], (255, 196, 40)), "V": (nm[1], (120, 190, 255))}
    VOICE = {"A": voice_for(nm[0], 0), "V": voice_for(nm[1], 1)}
    if VOICE["A"] == VOICE["V"]: VOICE["V"] = VOICE["V"][0] + "2"
    rng = np.random.default_rng(seed)
    t = 0.15; segs = []   # no silent intro: the first line is heard at once, the hook stays on screen above it
    wavs = []
    # 13 Dec (owner): reels felt like they started in the middle. A speaks the hook question first, so the viewer knows the topic at once.
    # 14 Dec (owner): one person ASKS (has the situation, asks, reacts, decides), the other ANSWERS (explains) - never both.
    # Old 4-line scripts (where A sometimes answered his own question) are rewritten by a free AI into that shape,
    # using ONLY the facts already in the script. Modelled on Rejectionlist's best reel: situation -> question -> clear answer -> why it matters -> decision.
    # 15 Dec (owner): older scripts still call the person by the scene's OLD (female) name, e.g. "ലക്ഷ്മീ" for the man on the houseboat.
    # Swap any old-name call for the scene's current A name.
    _OLD = dict(houseboat="ലക്ഷ്മ", jetty="ഫാത്തിമ", canal="പ്രിയ", sunset="രശ്മ", veranda="ശാന്ത")
    _st = _OLD.get(s.get("scene", ""))
    if _st:
        _pat = re.compile(r"(?<![\u0D00-\u0D7F])" + re.escape(_st) + r"[\u0D3E-\u0D4D\u0D57]*(?![\u0D00-\u0D7F])")
        s = dict(s, lines=[(w, c, _pat.sub(nm[0], str(x))) for w, c, x in s["lines"]], hook=_pat.sub(nm[0], str(s.get("hook", ""))))
    # 15 Dec (owner): a new viewer must know what the reel is about. If the page sets CONTEXT_RE/CONTEXT_TAG in topics.py
    # (BlueShell: houseboat) and neither the headline nor the first line mentions it, the headline gets the context on top.
    try:
        import topics as _tp
        _cre, _ctag = getattr(_tp, "CONTEXT_RE", ""), getattr(_tp, "CONTEXT_TAG", "")
    except Exception: _cre, _ctag = "", ""
    if _cre and not re.search(_cre, str(s.get("hook", "")) + " " + str(s["lines"][0][2])):
        s = dict(s, hook=f"{_ctag}:\n{s.get('hook', '')}".strip())
    hk, body = prepare(s, nm, _ctag)
    LINES = ([("A", "wide", hk)] if hk else []) + body
    for i, (who, cam, txt) in enumerate(LINES):
        w = say(txt, VOICE[who]); vd = wav_len(w); wavs.append((t, w))
        segs.append(dict(kind="line", who=who, cam=cam, txt=txt, t0=t, t1=t + vd + 0.12, vd=vd)); t += vd + 0.12
    # 15 Dec (owner): no spoken call to action - like Rejectionlist, the keyword is only on screen (pill all through + end card)
    t_end = t; DUR = t_end + 3.6   # 11 Dec (owner): closing screen held longer so people can read the keyword
    # traffic plan varies per reel
    TR = []; tt0 = rng.uniform(1.5, 4) if MOV else 1e9
    while tt0 < DUR:
        name = "auto" if rng.random() < 0.55 else "cyc"; v = (5.2 if name == "auto" else 1.7) * (1 if rng.random() < 0.5 else -1)
        TR.append((name, tt0, v, -12 if v > 0 else 12)); tt0 += rng.uniform(6, 10)
    BIRDS = [(b, rng.uniform(0.8, 1.2)) for b in np.arange(rng.uniform(0, 3), DUR, rng.uniform(6, 9))] if MOV else []

    def compose(cam, base, tt):
        if not MOV: return base
        out = base.copy(); W0 = base.width
        for name, t0, v, x0 in TR:
            x = x0 + v * (tt - t0)
            if tt < t0 or abs(x) > 13: continue
            m = MOV[f"{cam}_{name}"]; sp = SPR[(cam, name)]; dx = int((x - m["x0"]) * m["px_per_m"])
            if abs(dx) > W0: continue
            if v < 0:
                bb = sp.getchannel("A").getbbox()
                if bb: c = sp.crop(bb).transpose(Image.FLIP_LEFT_RIGHT); sp = Image.new("RGBA", sp.size, (0, 0, 0, 0)); sp.paste(c, (bb[0], bb[1]))
            out.paste(sp, (dx, int(2 * math.sin(tt * 30)) if name == "auto" else 0), sp)
        d = ImageDraw.Draw(out)
        for b0, sc in BIRDS:
            u = (tt - b0) / 7.0
            if 0 <= u <= 1:
                bx = -60 + u * (W0 + 120); by = base.height * (0.30 + 0.05 * math.sin(u * 6)); w = 16 * sc; fl = 7 * sc * math.sin(tt * 14 + b0)
                d.line([(bx - w, by - fl), (bx, by), (bx + w, by - fl)], fill=(40, 40, 45), width=max(2, int(3 * sc)))
        out.paste(base, (0, 0), FG[cam]); return out

    caps = {}
    def caption(seg):
        if seg["txt"] not in caps:
            b = fit_block(seg["txt"], 58, (255, 255, 255), 860, 330)
            name, col = NAMES[seg["who"]]; nw = int(tlen(name, 40)) + 44
            chip = rrect(nw, 62, 31, col + (255,)); tdraw(ImageDraw.Draw(chip), 22, 45, name, 40, (20, 24, 34))
            card = rrect(940, b.height + 24, 40, (16, 22, 34, 205)); card.alpha_composite(b, (20, 12)); caps[seg["txt"]] = (card, chip)
        return caps[seg["txt"]]
    hook_im = fit_block(s["hook"], 70, (255, 214, 60), 940, 330, stroke=6, sfill=(30, 20, 10))
    HOOK_T = next((x["t1"] for x in segs if x["t1"] >= 4.0), segs[-1]["t1"])   # end of the line that crosses 4 s
    END, PILL, (PX, PY) = end_card(s)
    KWB = kw_badge(s)   # 3 Dec: keyword visible from the first second (comments were 0.08 per 1,000 reach)

    def frame(tt):
        if tt >= t_end + 0.35:
            im = END.copy(); paste(im, PILL, PX, PY, scale=1 + 0.03 * math.sin((tt - t_end) * 5)); return im, None
        seg = next((x for x in segs if x["t0"] <= tt < x["t1"]), segs[0]) if tt < t_end else segs[-1]
        lt = max(0.0, tt - seg["t0"]); dur = seg["t1"] - seg["t0"]
        talk = seg["kind"] == "line" and 0.05 < lt < seg["vd"] - 0.05
        flap = talk and (math.sin(lt * 21) + 0.6 * math.sin(lt * 33 + 1.3)) > -0.15
        src = compose(seg["cam"], IMG[(seg["cam"], seg["who"] if flap else "rest")], tt)
        z = 1.0 + 0.045 * min(1.0, lt / max(dur, 0.1)) + (0.004 * abs(math.sin(lt * 10)) if talk else 0)
        cw, ch = W / z, H / z; cx, cy = W / 2, H * 0.47
        im = src.crop((int(cx - cw / 2), int(cy - ch * 0.47), int(cx + cw / 2), int(cy + ch * 0.53))).resize((W, H), Image.BILINEAR)
        # hook is visible from the very first frame and stays over the first lines (about 4 s), then cuts away
        cy = 300
        if tt < HOOK_T:   # clean cut when the next line starts
            paste(im, hook_im, (W - hook_im.width) // 2, 170); cy = max(300, 170 + hook_im.height + 70)
        card, chip = caption(seg); p = ease(lt / 0.2) if seg is not segs[0] else 1.0
        paste(im, card, (W - card.width) // 2, cy + (1 - p) * 24, alpha=p, scale=0.94 + 0.06 * p)
        paste(im, chip, (W - card.width) // 2 + 30, cy - 40 + (1 - p) * 24, alpha=p)
        if KWB is not None: paste(im, KWB, (W - KWB.width) // 2, H - 470)   # above the Instagram caption overlay
        if tt >= t_end: paste(im, END, 0, 0, alpha=ease((tt - t_end) / 0.35))
        return im, None

    amb = SCENES[scene]["amb"]; mx = Mixer(DUR, seed)
    # not every reel gets a background bed: about a third are voice-only, a third very light, a third the place's own sounds
    mode = s.get("sound") or ["clean", "light", "place"][int(rng.integers(0, 3))]
    if mode == "light": mx.room(0.018, 0.0)
    elif mode == "place":
        if amb == "street": mx.room(0.03, 0.012); mx.birds(DUR, every=5.0, vol=0.02)
        elif amb == "busy": mx.room(0.03, 0.02)
        elif amb == "nature": mx.birds(DUR, every=3.5, vol=0.03); mx.room(0.012, 0.0)
        elif amb == "water":
            mx.room(0.01, 0.0); tt_ = np.arange(mx.n) / SR; kk = np.exp(-np.arange(900) / 300.0); kk /= kk.sum()
            mx.x += (np.convolve(rng.standard_normal(mx.n), kk, "same") * 0.25 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.12 * tt_)) ** 2).astype(np.float32)
        elif amb == "night":
            mx.room(0.012, 0.0)
            for t0k in np.arange(0.5, DUR, 0.9):   # crickets
                u = np.arange(int(SR * 0.12)) / SR; mx.add(t0k + rng.uniform(0, 0.3), (np.sin(2 * np.pi * 4300 * u) * (np.sin(2 * np.pi * 45 * u) > 0) * np.hanning(len(u)) * 0.012).astype(np.float32))
        else: mx.room(0.02, 0.0)
    for t0, w in wavs: mx.add(t0, load_wav(w))
    if mode == "place" and amb in ("street", "nature"):
        for t0c in rng.uniform(1, DUR - 1, 2):   # a couple of glass clinks
            u = np.arange(int(SR * 0.25)) / SR; mx.add(t0c, ((np.sin(2 * np.pi * 2900 * u) + 0.5 * np.sin(2 * np.pi * 4350 * u)) * np.exp(-u * 30) * 0.04).astype(np.float32))
    if mode != "place": TR = []
    k = np.exp(-np.arange(120) / 60.0); k /= k.sum()
    for name, t0, v, x0 in TR:
        T = abs(24 / v); u = np.arange(int(SR * T)) / SR; amp = 1 / (1 + ((x0 + v * u) / 4) ** 2)
        if name == "auto":
            eng = np.convolve(np.sign(np.sin(2 * np.pi * 28 * u)) * (0.5 + 0.5 * np.sin(2 * np.pi * 7 * u)), k, "same"); mx.add(t0, (eng * amp * 0.09).astype(np.float32))
        else:
            bu = np.arange(int(SR * 0.6)) / SR
            for r in (0, 0.18): mx.add(t0 + T / 2 - 0.5 + r, ((np.sin(2 * np.pi * 2350 * bu) + 0.6 * np.sin(2 * np.pi * 3700 * bu)) * np.exp(-bu * 7) * 0.05).astype(np.float32))
    wav = out + ".wav"; mx.save(wav)
    encode(frame, DUR, wav, out)
    import os; os.remove(wav)
    return dict(duration=round(DUR, 1), cover_frame=compose("wide", IMG[("wide", "rest")], 0.0))

