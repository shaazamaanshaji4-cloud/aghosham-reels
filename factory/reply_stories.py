"""Reply-bait story images (5 Dec). Each asks people to reply one keyword; the DM bot answers it.
Run: python factory/reply_stories.py  -> ops/stories/<id>.jpg (served from raw.githubusercontent.com by the worker).
No prices, fees or promises. Bottom ~250 px stays clear for Instagram's reply bar."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import common as C
W, H = 1080, 1920
D = [   # id, keyword, bg top, bg bottom, hook (2 lines), sub (2 lines), what they get (2 lines)
 ("start", "START", (15, 61, 46), (35, 51, 76), ["ബിസിനസ് തുടങ്ങാൻ", "പ്ലാനുണ്ടോ?"], ["OPC ആണോ, Pvt Ltd ആണോ, LLP ആണോ", "നിങ്ങൾക്ക് ചേരുക? കൺഫ്യൂഷനാണോ?"], ["നിങ്ങൾക്ക് ചേരുന്ന കമ്പനി ടൈപ്പ്", "ഉടനെ DM ആയി അയച്ചു തരാം"]),
 ("name", "NAME", (70, 22, 30), (35, 30, 60), ["കമ്പനി പേര്", "റിജക്റ്റ് ആയോ?"], ["പലരുടെയും അപേക്ഷ ആദ്യം തന്നെ", "തിരിച്ചു വരുന്നത് ഈ കാരണത്താലാണ്"], ["പേര് റിജക്റ്റ് ആകാതിരിക്കാനുള്ള", "ടിപ്സ് DM ആയി അയച്ചു തരാം"]),
 ("gst", "GST", (20, 40, 90), (30, 30, 50), ["GST രജിസ്ട്രേഷൻ", "നിങ്ങൾക്ക് വേണോ?"], ["ടേൺഓവർ കുറവാണെങ്കിലും", "ചില ബിസിനസുകൾക്ക് നിർബന്ധമാണ്"], ["എപ്പോൾ വേണം എന്നതിന്റെ", "ചെക്ക്‌ലിസ്റ്റ് DM ആയി അയച്ചു തരാം"]),
 ("checklist", "CHECKLIST", (40, 55, 20), (30, 40, 45), ["കമ്പനി രജിസ്ട്രേഷന്", "എന്തൊക്കെ വേണം?"], ["ഡോക്യുമെന്റ് കുറവായാൽ", "ആപ്ലിക്കേഷൻ വൈകും"], ["വേണ്ട ഡോക്യുമെന്റുകളുടെ", "ലിസ്റ്റ് DM ആയി അയച്ചു തരാം"]),
 ("udyam", "UDYAM", (90, 50, 10), (40, 30, 40), ["MSME ആനുകൂല്യങ്ങൾ", "മിസ്സ് ചെയ്യുന്നുണ്ടോ?"], ["Udyam രജിസ്ട്രേഷൻ ഉണ്ടെങ്കിൽ", "കിട്ടുന്ന സംരക്ഷണങ്ങൾ അറിയാമോ?"], ["Udyam ഗൈഡ്", "DM ആയി അയച്ചു തരാം"]),
 ("dpiit", "DPIIT", (60, 20, 80), (25, 30, 60), ["നിങ്ങളുടെ സ്റ്റാർട്ടപ്പിന്", "DPIIT അംഗീകാരം കിട്ടുമോ?"], ["Startup India അംഗീകാരത്തിന്", "ആർക്കൊക്കെ അപേക്ഷിക്കാം?"], ["യോഗ്യതയുടെ ക്വിക്ക് ചെക്ക്", "DM ആയി അയച്ചു തരാം"]),
 ("ksum", "KSUM", (10, 70, 80), (25, 35, 60), ["Kerala Startup Mission", "സപ്പോർട്ട് വേണോ?"], ["ഗ്രാന്റ്, ഇൻകുബേഷൻ എല്ലാം", "തുടങ്ങുന്നത് Unique ID-യിൽ നിന്ന്"], ["KSUM Unique ID ഗൈഡ്", "DM ആയി അയച്ചു തരാം"]),
]
def make(i, kw, top, bot, hook, sub, get, out):
    img = Image.new("RGB", (W, H)); d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H; d.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bot)))
    def line(y, text, size, col="#ffffff", wt=800):
        while True:
            rs = C.runs(text); ws = [C.font(k, size, wt).getlength(s) for k, s in rs]
            if sum(ws) <= W - 90 or size < 30: break
            size -= 2
        x = (W - sum(ws)) / 2
        for (k, s), w in zip(rs, ws): d.text((x, y), s, font=C.font(k, size, wt), fill=col); x += w
    pill = tuple(min(255, c + 25) for c in top)
    d.rounded_rectangle((330, 120, 750, 190), radius=35, fill=pill, outline="#c9e6d8", width=2); line(133, "@artpaisa.kerala", 34, "#f2f2f2", 600)
    line(330, hook[0], 88); line(450, hook[1], 88, "#ffd34d")
    line(640, sub[0], 46, "#eef3f0", 600); line(712, sub[1], 46, "#eef3f0", 600)
    d.rounded_rectangle((90, 900, 990, 1330), radius=48, fill="#ffffff")
    line(960, "ഈ സ്റ്റോറിക്ക്", 58, "#1d1a14"); line(1050, kw, 120, "#d8342b"); line(1200, "എന്ന് റിപ്ലൈ ചെയ്യൂ", 58, "#1d1a14")
    line(1420, get[0], 48, "#ffffff", 600); line(1485, get[1], 48, "#ffffff", 600)
    line(1580, "കേരളത്തിലും ഗൾഫിലും ഉള്ളവർക്ക്", 40, "#ffd34d", 600)
    d.polygon([(540, 1745), (500, 1690), (580, 1690)], fill="#ffd34d")
    img.save(out, quality=92)
if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.makedirs(f"{root}/ops/stories", exist_ok=True)
    for x in D: make(*x, f"{root}/ops/stories/rs_{x[0]}.jpg"); print("made", x[0])
