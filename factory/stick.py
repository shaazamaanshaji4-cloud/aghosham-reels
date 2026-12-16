"""16 Dec (owner): Art Paisa's own artist cast in the new 2D look (mixed with the 3D reels on this page) - 2D round-head characters (92-person cast) on drawn Kerala backgrounds.
Same story format as duo3d (one ASKS, one ANSWERS, Malayalam voices + captions), only the people and places change.
Characters mix freely; pair, place and time of day vary per reel; comic effects on key words."""
import math, os, re, random, glob, json
import numpy as np, cv2, cairocffi as cairo
from PIL import Image, ImageDraw
from common import *
from voice import say, VOICES
import stick_chars as SC, stick_cast, stick_voices, duo3d

BG = f"{ROOT}/assets/stick/bg"
CAST = stick_cast.CAST
for k, v in stick_voices.PROFILES.items(): VOICES["S_" + k] = v

# Which drawn places fit each old scene name (scripts still carry duo3d scene names)
ART = ["studio_paint", "gallery", "gallery2", "mural_wall", "kathakali_stage", "theyyam_kavu", "music_room", "pottery", "weaving", "photo_studio",
       "akademi_office", "exhibition_hall", "craft_village", "auditorium", "writing_desk", "tattoo_studio", "film_set", "craft_shop"]
PLACES = {}   # Art Paisa scripts all use the generic scenes; the artist's own world is chosen from the cast member below
BUSINESS = ART + ["home", "home2", "home3", "office", "bank", "govt", "akshaya", "college", "classroom", "meeting", "street", "market", "cafe", "temple_fest", "church_fest", "printing", "coworking"]
WORLD = {"brush": ["studio_paint", "gallery", "gallery2", "mural_wall", "exhibition_hall"], "camera": ["photo_studio", "film_set", "gallery"], "mic": ["music_room", "auditorium", "kathakali_stage"],
         "pot": ["pottery", "craft_village", "craft_shop"], "canvas": ["studio_paint", "college", "classroom", "exhibition_hall"]}
ASK = {"young artist", "veteran artist", "performer", "freelancer", "craftsman", "student", "writer", "teen"}
ANS = {"official", "expert", "gallery", "mentor", "buyer"}

def _hex(h): h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.uint8)
def _lab(rgb): return cv2.cvtColor(np.uint8([[rgb]]), cv2.COLOR_RGB2LAB)[0, 0].astype(float)
_BGC = {}
def _bgcol(p):
    if p not in _BGC: _BGC[p] = np.median(cv2.imread(p)[700:1500:8, ::8, ::-1].reshape(-1, 3), axis=0)
    return _BGC[p]

def cast_for(s, rng, recent=()):
    """Asker + answerer with the same genders as the script's names (the dialogue's he/she words stay right)."""
    from voice import is_female
    nm = s.get("names") or duo3d.SCENES.get(s.get("scene", "teashop"), duo3d.SCENES["teashop"])["names"]
    want = ["F" if is_female(n) else "M" for n in nm]
    adult = [c for c in CAST if c[4] >= 18 and c[0] not in recent]
    a = [c for c in adult if c[3] == want[0] and c[11] in ASK] or [c for c in adult if c[3] == want[0]]
    b = [c for c in adult if c[3] == want[1] and c[11] in ANS] or [c for c in adult if c[3] == want[1]]
    done = {tuple(x) for x in s.get("recent_pairs", ())}
    for _ in range(60):
        A = rng.choice(a); B = rng.choice([c for c in b if c[0] != A[0]])
        if tuple(sorted((A[0], B[0]))) not in done: break
    return nm, A, B

PROP = {"painter, sells online": "brush", "mural artist": "brush", "photographer": "camera", "singer": "mic", "sculptor": "pot", "potter": "pot", "fine arts student": "canvas",
        "Mappilappattu singer": "mic", "art teacher": "canvas", "filmmaker": "camera", "senior painter, mentor": "brush", "old stage painter": "brush", "digital artist": "laptop", "illustrator": "laptop"}
def place_for(s, A, B, rng, recent=()):
    names = WORLD.get(PROP.get(A[5]), None) if rng.random() < 0.6 else None
    names = names or BUSINESS
    allp = sorted(glob.glob(f"{BG}/*.jpg"))
    base = lambda p: os.path.basename(p)[:-4].split("_")[0].rstrip("0123456789")
    cands = [p for p in allp if base(p) in names] or [p for p in allp if base(p) in BUSINESS]
    cands = [p for p in cands if os.path.basename(p)[:-4] not in recent] or cands
    mode = rng.choices(["day", "evening", "night"], [70, 20, 10])[0]
    md = lambda p: "evening" if p.endswith("_evening.jpg") else "night" if p.endswith("_night.jpg") else "day"
    cands = [p for p in cands if md(p) == mode] or [p for p in cands if md(p) == "day"] or cands
    sc = lambda p: min(np.linalg.norm(_lab(_bgcol(p)) - _lab(_hex(A[9]))), np.linalg.norm(_lab(_bgcol(p)) - _lab(_hex(B[9]))))
    cands = sorted(cands, key=lambda p: -sc(p))
    return rng.choice(cands[:max(1, (len(cands) + 1) // 2)])

def rename(txt, old, new):
    """The dialogue calls people by the script's names (with Malayalam endings: രാഹുലേ, റോഷാ); swap in the drawn person's name."""
    for o, n in zip(old, new):
        stem = o
        while len(stem) > 2 and (0x0D3E <= ord(stem[-1]) <= 0x0D4D or 0x0D7A <= ord(stem[-1]) <= 0x0D7F or ord(stem[-1]) == 0x0D57): stem = stem[:-1]
        txt = re.sub(r"(?<![\u0D00-\u0D7F])" + re.escape(stem) + r"[\u0D00-\u0D7F]{0,3}(?![\u0D00-\u0D7F])", n, txt)
    return txt

# key words -> effect + expression (Malayalam stems)
FX_WORDS = [(r"പിഴ|ഫൈൻ|നഷ്ട|കേസ്|നോട്ടീസ്|ബ്ലോക്ക്|റദ്ദ", "cross", "shock"), (r"ലാഭ|വരുമാന|സെയിൽ|ഓർഡർ|കസ്റ്റമർ", "graph_up", "excited"),
            (r"ലോൺ|പണം|രൂപ|കോടി|ലക്ഷ|സബ്സിഡി|ഗ്രാന്റ്", "money", "excited"), (r"ശരി|ചെയ്യാം|ചെയ്യും|ഇന്ന് തന്നെ|നാളെ തന്നെ", "tick", "proud"),
            (r"ഐഡിയ|വഴി|ടിപ്പ്|ട്രിക്ക്", "bulb", "thinking"), (r"ടെൻഷൻ|പേടി|ബുദ്ധിമുട്ട്|പ്രശ്ന", "rain_cloud", "nervous"), (r"ദേഷ്യ|ചതി|തട്ടിപ്പ്", "fire", "angry")]
def line_style(who, txt, k, n, rng):
    fx, mood = None, None
    for pat, f, m in FX_WORDS:
        if re.search(pat, txt): fx, mood = f, m; break
    if who == "A":
        if mood is None: mood = "worried" if k == 0 else ("happy" if k == n - 1 else rng.choice(["confused", "thinking", "nervous", "talk"]))
        if k == n - 1: mood, fx = (mood if mood in ("proud", "excited") else "happy"), (fx or "tick")
        pose = rng.choice(["chin", "head", "phone", None, None]) if k == 0 else rng.choice([None, None, "shrug", "chin"])
        if PROP_NOW and rng.random() < 0.5: pose = PROP_NOW
        if k == n - 1: pose = rng.choice(["up", "wave", None])
    else:
        if mood is None or mood in ("shock", "nervous"): mood = rng.choice(["talk", "serious", "talk"]) if mood is None else "serious"
        pose = rng.choice(["point", "file", "laptop", None, "point", "chin"])
    if "?" in txt and who == "A" and fx is None and rng.random() < 0.5: fx = "question"
    return mood, pose, fx

PROP_NOW = None
LISTEN = {"A": ["thinking", "worried", "confused", "nervous"], "V": ["serious", "talk", "thinking"]}

def build(s, out, seed=0):
    rng = random.Random(seed)
    nm, A, B = cast_for(s, rng, s.get("recent_people", ()))
    _ctag = ""
    try:
        import topics as _tp; _ctag = getattr(_tp, "CONTEXT_TAG", "")
    except Exception: pass
    global PROP_NOW; PROP_NOW = PROP.get(A[5])
    hk, body = duo3d.prepare(s, nm, _ctag)
    LINES = ([("A", "wide", hk)] if hk else []) + list(body)
    newn = (A[1], B[1]); LINES = [(w, c, rename(x, nm, newn).replace("\u2011", "-").replace("\u2010", "-")) for w, c, x in LINES]
    hook = rename(str(s.get("hook", "")), nm, newn)
    bgp = place_for(s, A, B, rng, s.get("recent_bgs", ()))
    VOICE = {"A": "S_" + stick_voices.profile(A), "V": "S_" + stick_voices.profile(B)}
    if VOICE["A"] == VOICE["V"]:   # same profile: shift the answerer one age group so the two never sound identical
        g = VOICE["V"].split("_"); VOICE["V"] = "S_" + ("mid" if g[1] != "mid" else "old") + "_" + g[2]

    t = 0.35; segs = []; wavs = []
    n = len(LINES)
    for k, (who, cam, txt) in enumerate(LINES):
        w = say(txt, VOICE[who]); vd = wav_len(w); wavs.append((t, w))
        mood, pose, fx = line_style(who, txt, k, n, rng)
        segs.append(dict(kind="line", who=who, cam=cam, txt=txt, t0=t, t1=t + vd + 0.14, vd=vd, mood=mood, pose=pose, fx=fx,
                         lmood=rng.choice(LISTEN["V" if who == "A" else "A"])))
        t += vd + 0.14
    t_end = t; DUR = t_end + 3.6

    bg = cv2.cvtColor(cv2.imread(bgp), cv2.COLOR_BGR2RGB)
    S0, FEET = 1.72, 1575                 # character size and floor line (captions above, keyword pill below)
    XA, XV = 290, 800
    NAMES = {"A": (A[1], (255, 196, 40)), "V": (B[1], (120, 190, 255))}
    caps = {}
    def caption(seg):
        if seg["txt"] not in caps:
            b = fit_block(seg["txt"], 58, (255, 255, 255), 860, 330)
            name, col = NAMES[seg["who"]]; nw = int(tlen(name, 40)) + 44
            chip = rrect(nw, 62, 31, col + (255,)); tdraw(ImageDraw.Draw(chip), 22, 45, name, 40, (20, 24, 34))
            card = rrect(940, b.height + 24, 40, (16, 22, 34, 205)); card.alpha_composite(b, (20, 12)); caps[seg["txt"]] = (card, chip)
        return caps[seg["txt"]]
    hook_im = fit_block(hook, 70, (255, 214, 60), 940, 330, stroke=6, sfill=(30, 20, 10))
    HOOK_T = next((x["t1"] for x in segs if x["t1"] >= 4.0), segs[-1]["t1"])
    END, PILL, (PX, PY) = end_card(s)
    KWB = kw_badge(s)
    blinks = {w: sorted(rng.uniform(0.5, DUR) for _ in range(int(DUR / 3) + 1)) for w in "AV"}

    def people(tt, seg):
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); ctx = cairo.Context(surf)
        lt = tt - seg["t0"]
        for who, C, X0, side in (("A", A, XA, -1), ("V", B, XV, 1)):
            arrive = min(1.0, max(0.0, (tt - (0.0 if who == "A" else 0.15)) / 0.7)); e = 1 - (1 - arrive) ** 3
            x = X0 + side * (1 - e) * 620; walk = None if arrive >= 1 else tt * 2.4
            bob = 0 if walk is None else -abs(math.sin(walk * math.pi)) * 12
            speaking = seg["who"] == who
            if speaking:
                talk = 0.05 < lt < seg["vd"] - 0.05 and (math.sin(lt * 21) + 0.6 * math.sin(lt * 33 + 1.3)) > -0.15
                mood, pose = seg["mood"], seg["pose"]
            else:
                talk = False; mood, pose = seg["lmood"], None
            if speaking: SC.FLAGS["open"] = talk
            SC.FLAGS["blink"] = any(0 <= tt - b < 0.12 for b in blinks[who])
            sc = S0 * (1 + (0.015 * math.sin(lt * 9) if speaking else 0))
            ctx.save(); SC.char(x, FEET - 232 * S0 + bob, sc, C, mood, pose, None, walk)(ctx); ctx.restore()
            SC.FLAGS.clear()
            if speaking and seg["fx"] and 0.1 < lt < 2.2:
                fx_x = x + (150 if who == "A" else -150); SC.fx(ctx, seg["fx"], fx_x, FEET - 232 * S0 - 330, 0.85, lt)
        surf.flush(); buf = np.frombuffer(surf.get_data(), np.uint8).reshape(H, W, 4).copy()
        return buf

    def frame(tt):
        if tt >= t_end + 0.35:
            im = END.copy(); paste(im, PILL, PX, PY, scale=1 + 0.03 * math.sin((tt - t_end) * 5)); return im, None
        seg = next((x for x in segs if x["t0"] <= tt < x["t1"]), segs[0]) if tt < t_end else segs[-1]
        lt = max(0.0, tt - seg["t0"]); dur = seg["t1"] - seg["t0"]
        buf = people(tt, seg); a = buf[..., 3:4].astype(np.uint16)
        rgb = buf[..., [2, 1, 0]].astype(np.uint16)   # cairo ARGB32 = BGRA in memory, premultiplied
        comp = (bg.astype(np.uint16) * (255 - a) // 255 + rgb).clip(0, 255).astype(np.uint8)
        # gentle push-in toward whoever speaks (the old A/V close-ups); wide shots stay wide
        z = 1.0 + (0.10 if seg["cam"] in ("A", "V") else 0.0) * min(1.0, lt / 0.5) + 0.03 * min(1.0, lt / max(dur, 0.1))
        fx_ = (XA if seg["who"] == "A" else XV) if seg["cam"] in ("A", "V") else W / 2
        cx = W / 2 + (fx_ - W / 2) * (1 - 1 / z) * 1.6; cy = H * 0.62
        M = np.float32([[z, 0, W / 2 - z * cx], [0, z, cy - z * cy]])
        comp = cv2.warpAffine(comp, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        im = Image.fromarray(comp).convert("RGBA")
        y0 = 300
        if tt < HOOK_T:
            paste(im, hook_im, (W - hook_im.width) // 2, 120); y0 = max(270, 120 + hook_im.height + 60)
        card, chip = caption(seg); p = ease(lt / 0.2) if seg is not segs[0] else 1.0
        paste(im, card, (W - card.width) // 2, y0 + (1 - p) * 24, alpha=p, scale=0.94 + 0.06 * p)
        paste(im, chip, (W - card.width) // 2 + 30, y0 - 40 + (1 - p) * 24, alpha=p)
        if KWB is not None: paste(im, KWB, (W - KWB.width) // 2, H - 470)
        if tt >= t_end: paste(im, END, 0, 0, alpha=ease((tt - t_end) / 0.35))
        return im, None

    mx = Mixer(DUR, seed)
    mode = s.get("sound") or rng.choice(["clean", "light", "light"])
    if mode == "light": mx.room(0.018, 0.0)
    for t0, w in wavs: mx.add(t0, load_wav(w))
    wav = out + ".wav"; mx.save(wav)
    encode(frame, DUR, wav, out)
    os.remove(wav)
    first = next(x for x in segs if x["who"] == "A")
    cov = Image.fromarray(bg.copy()).convert("RGBA")
    pb = people(1.5, dict(first, t0=-5)); a = pb[..., 3:4].astype(np.uint16)
    cov = Image.fromarray((np.asarray(cov)[..., :3].astype(np.uint16) * (255 - a) // 255 + pb[..., [2, 1, 0]]).clip(0, 255).astype(np.uint8)).convert("RGBA")
    return dict(duration=round(DUR, 1), cover_frame=cov, cast=[A[0], B[0]], bg=os.path.basename(bgp)[:-4])
