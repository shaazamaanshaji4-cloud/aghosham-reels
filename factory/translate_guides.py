"""Translate the DM bot's keyword guides (KEYWORD_REPLY in worker/src/index.js) into spoken-style Malayalam with the free AIs.
Writes worker/src/guides_ml.json (only missing guides; delete a key to redo it). Run by .github/workflows/translate-guides.yml."""
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_router
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = f"{ROOT}/worker/src/guides_ml.json"
src = json.loads(subprocess.run(["node", "--input-type=module", "-e",   # BlueShell: guides live in worker/src/niche.js (GUIDE_OVERRIDE wins)
    'const m = await import(process.argv[1]); const r = {}; for (const c of [m.CO, ...Object.values(m.NEWT)]) for (const [k, v] of Object.entries(c.kws)) r[k] = m.GUIDE_OVERRIDE[k] || v[1]; process.stdout.write(JSON.stringify(r));',
    "file://" + f"{ROOT}/worker/src/niche.js"], capture_output=True, text=True, check=True).stdout)
have = json.load(open(OUT)) if os.path.exists(OUT) else {}
todo = [k for k in src if k not in have]
print(f"{len(src)} guides, {len(have)} done, {len(todo)} to translate")
RULE = ("Translate this Instagram DM message from a business-registration help page into natural, spoken-style Malayalam (Malayalam script), "
        "the way a friendly Kerala person writes on chat, not formal or literary. Keep every emoji, line break and bullet exactly where they are. "
        "Keep official names, form names, abbreviations and numbers in English (ROC, MCA, GST, LLP, OPC, PAS-3, DPIIT, KSUM, Udyam, PAN, DIN, etc.). "
        "Start with 'ഇതാ!' where the English starts with 'Here you go!'. Do not add or remove any information, prices, fees or promises. "
        'Return JSON {"ml": "..."}.\n\nMESSAGE:\n')
bad = re.compile(r"ഫീസ്|ചാർജ്|രൂപ|₹|ഉറപ്പ്")
done = 0
for k in todo:
    en = src[k]
    for attempt in range(3):
        try:
            out, prov, _ = ai_router.chat([{"role": "user", "content": RULE + en}], json_mode=True, max_tokens=3000, temperature=0.2)
            o = out if isinstance(out, dict) else json.loads(out); ml = str(o.get("ml", "")).strip()
            mlc = len(re.findall(r"[ഀ-ൿ]", ml))
            if mlc < 20 or ml.count("\n") < en.count("\n") * 0.6 or (bad.search(ml) and not re.search(r"fee|₹|\brs\b|charge|cost|price|guarantee|free|paid|pay", en, re.I)): raise ValueError("check failed")
            have[k] = ml; done += 1; print("ok", k, prov); break
        except Exception as e: print("retry", k, str(e)[:80])
    json.dump(have, open(OUT, "w"), ensure_ascii=False, indent=0, sort_keys=True)
print(f"translated {done}; now {len(have)}/{len(src)}")
