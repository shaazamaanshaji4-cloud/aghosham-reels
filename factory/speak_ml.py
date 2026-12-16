"""Turn on-screen Malayalam text into what the voice should SAY.
The voice model reads digits and Latin-script words badly, so before speaking:
  - numbers become Malayalam number words (180 -> നൂറ്റിയെൺപത്, 50,000 -> അമ്പതിനായിരം, 15% -> പതിനഞ്ച് ശതമാനം,
    7-15 -> ഏഴ് മുതൽ പതിനഞ്ച്, 2-3 -> രണ്ടോ മൂന്നോ, 30-ൽ -> മുപ്പതിൽ)
  - English words written in Latin letters become Malayalam spellings (SAY below; check_bank.py refuses unknown ones)
  - acronyms are spelled letter by letter (NRI -> എൻ ആർ ഐ), except the ones people say as words (PAN, START ...)
On-screen text is not changed."""
import re

U = ["പൂജ്യം", "ഒന്ന്", "രണ്ട്", "മൂന്ന്", "നാല്", "അഞ്ച്", "ആറ്", "ഏഴ്", "എട്ട്", "ഒമ്പത്",
     "പത്ത്", "പതിനൊന്ന്", "പന്ത്രണ്ട്", "പതിമൂന്ന്", "പതിനാല്", "പതിനഞ്ച്", "പതിനാറ്", "പതിനേഴ്", "പതിനെട്ട്", "പത്തൊമ്പത്"]
T = {2: "ഇരുപത്", 3: "മുപ്പത്", 4: "നാൽപ്പത്", 5: "അമ്പത്", 6: "അറുപത്", 7: "എഴുപത്", 8: "എൺപത്", 9: "തൊണ്ണൂറ്"}
TC = {2: "ഇരുപത്തി", 3: "മുപ്പത്തി", 4: "നാൽപ്പത്തി", 5: "അമ്പത്തി", 6: "അറുപത്തി", 7: "എഴുപത്തി", 8: "എൺപത്തി", 9: "തൊണ്ണൂറ്റി"}
H = {1: "നൂറ്", 2: "ഇരുന്നൂറ്", 3: "മുന്നൂറ്", 4: "നാനൂറ്", 5: "അഞ്ഞൂറ്", 6: "അറുന്നൂറ്", 7: "എഴുന്നൂറ്", 8: "എണ്ണൂറ്", 9: "തൊള്ളായിരം"}
HC = {1: "നൂറ്റി", 2: "ഇരുന്നൂറ്റി", 3: "മുന്നൂറ്റി", 4: "നാനൂറ്റി", 5: "അഞ്ഞൂറ്റി", 6: "അറുന്നൂറ്റി", 7: "എഴുന്നൂറ്റി", 8: "എണ്ണൂറ്റി", 9: "തൊള്ളായിരത്തി"}
TH = {1: "ആയിരം", 2: "രണ്ടായിരം", 3: "മൂവായിരം", 4: "നാലായിരം", 5: "അയ്യായിരം", 6: "ആറായിരം", 7: "ഏഴായിരം", 8: "എണ്ണായിരം", 9: "ഒമ്പതിനായിരം", 10: "പതിനായിരം"}
VJ = {"അ": "യ", "ആ": "യാ", "ഇ": "യി", "ഉ": "യു", "എ": "യെ", "ഏ": "യേ", "ഒ": "യൊ", "ഓ": "യോ", "ഐ": "യൈ"}

def _join(prefix, rest):   # ഇരുപത്തി + അഞ്ച് -> ഇരുപത്തിയഞ്ച്
    return prefix + (VJ[rest[0]] + rest[1:] if rest[:1] in VJ else rest)

def words(n):
    n = int(n)
    if n < 20: return U[n]
    if n < 100: t, u = divmod(n, 10); return T[t] if not u else _join(TC[t], U[u])
    if n < 1000: h, r = divmod(n, 100); return H[h] if not r else _join(HC[h], words(r))
    if n < 100000:
        t, r = divmod(n, 1000)
        head = TH[t] if t in TH else words(t)[:-1] + "ിനായിരം"          # ഇരുപത് -> ഇരുപതിനായിരം
        return head if not r else _join(head[:-1] + "ത്തി", words(r))     # ആയിരം -> ആയിരത്തി...
    if n < 10000000:
        l, r = divmod(n, 100000)
        head = ("ഒരു" if l == 1 else words(l)) + " ലക്ഷം"
        return head if not r else head[:-1] + "ത്തി " + words(r)
    c, r = divmod(n, 10000000)
    head = ("ഒരു" if c == 1 else words(c)) + " കോടി"
    return head if not r else head + " " + words(r)

def _o(w): return (w[:-1] + "ോ") if w.endswith("്") else w + "ോ"          # രണ്ട് -> രണ്ടോ

def _suffix(w, suf):   # 30 + ൽ -> മുപ്പതിൽ ; 20A-യും stays
    if not suf: return w
    if w.endswith("്") and not suf.startswith(("യ", "ാ", "ി", "ു", "െ", "േ", "ൊ", "ോ")): return w[:-1] + "ി" + suf
    if w.endswith("ം") and suf[:1] in ("ത", "ൽ", "ന"): return w[:-1] + "ത്തി" + suf.lstrip("ത")
    return w + suf

NUM = r"\d{1,3}(?:,\d{2,3})+|\d+"
ML = r"[ഀ-ൿ‌‍]+"

def numbers(text):
    text = re.sub(rf"({NUM})\s*%", lambda m: words(m.group(1).replace(",", "")) + " ശതമാനം", text)
    def rng(m):
        a, b = int(m.group(1).replace(",", "")), int(m.group(2).replace(",", ""))
        return f"{_o(words(a))} {_o(words(b))}" if b - a == 1 else f"{words(a)} മുതൽ {words(b)}"
    text = re.sub(rf"(?<![\d,])({NUM})\s*[–—-]\s*({NUM})(?![\d,])", rng, text)
    text = re.sub(rf"({NUM})-?({ML})?", lambda m: _suffix(words(m.group(1).replace(",", "")), (m.group(2) or "")), text)
    return text

# English words people write in Latin letters, as a Malayali says them. Keys are matched case-insensitively.
SAY = {'fellowship': 'ഫെല്ലോഷിപ്പ്', 'scholarship': 'സ്കോളർഷിപ്പ്', 'pension': 'പെൻഷൻ', 'exhibition': 'എക്സിബിഷൻ', 'akademi': 'അക്കാദമി', 'academy': 'അക്കാദമി', 'copyright': 'കോപ്പിറൈറ്റ്', 'commission': 'കമ്മീഷൻ', 'workshop': 'വർക്ക്ഷോപ്പ്', 'portfolio': 'പോർട്ട്ഫോളിയോ', 'gallery': 'ഗാലറി', 'print': 'പ്രിന്റ്', 'prints': 'പ്രിന്റുകൾ', 'toolkit': 'ടൂൾകിറ്റ്', 'vishwakarma': 'വിശ്വകർമ്മ', 'painting': 'പെയിന്റിംഗ്', 'portrait': 'പോർട്രെയ്റ്റ്', 'artist': 'ആർട്ടിസ്റ്റ്', 'art': 'ആർട്ട്', 'grant': 'ഗ്രാന്റ്', 'scheme': 'സ്കീം', 'proposal': 'പ്രൊപ്പോസൽ', 'research': 'റിസർച്ച്', 'project': 'പ്രോജക്ട്', 'advance': 'അഡ്വാൻസ്', 'revision': 'റിവിഷൻ', 'showreel': 'ഷോറീൽ', 'programme': 'പ്രോഗ്രാം', 'program': 'പ്രോഗ്രാം', 'stage': 'സ്റ്റേജ്', 'studio': 'സ്റ്റുഡിയോ', 'canvas': 'ക്യാൻവാസ്', 'sketch': 'സ്കെച്ച്', 'design': 'ഡിസൈൻ', 'logo': 'ലോഗോ', 'order': 'ഓർഡർ', 'shipping': 'ഷിപ്പിംഗ്', 'review': 'റിവ്യൂ', 'form': 'ഫോം', 'certificate': 'സർട്ടിഫിക്കറ്റ്', 'interview': 'ഇന്റർവ്യൂ', 'stipend': 'സ്റ്റൈപ്പന്റ്', 'welfare': 'വെൽഫെയർ', 'board': 'ബോർഡ്', 'member': 'മെമ്പർ', 'membership': 'മെമ്പർഷിപ്പ്', 'senior': 'സീനിയർ', 'junior': 'ജൂനിയർ', 'guru': 'ഗുരു', 'folk': 'ഫോക്ക്', 'classical': 'ക്ലാസിക്കൽ', 'instagram': 'ഇൻസ്റ്റഗ്രാം', 'upi': 'യുപിഐ', 'invoice': 'ഇൻവോയ്സ്', 'rate': 'റേറ്റ്', 'event': 'ഇവന്റ്', 'wedding': 'വെഡ്ഡിംഗ്', 'planner': 'പ്ലാനർ', 'class': 'ക്ലാസ്', 'video': 'വീഡിയോ', 'returns': 'റിട്ടേൺസ്', 'unbarring': 'അൺബാറിങ്', 'for': 'ഫോർ', 'option': 'ഓപ്ഷൻ', 'pending': 'പെൻഡിങ്', 'portal': 'പോർട്ടൽ', 'ceiling': 'സീലിംഗ്', 'cloud': 'ക്ലൗഡ്', 'gulf': 'ഗൾഫ്', 'home': 'ഹോം', 'india': 'ഇന്ത്യ', 'label': 'ലേബൽ', 'non': 'നോൺ', 'notice': 'നോട്ടീസ്', 'stamp': 'സ്റ്റാമ്പ്', 'vendor': 'വെണ്ടർ', 'whatsapp': 'വാട്സ്ആപ്പ്', 'allergen': 'അലർജൻ', 'baker': 'ബേക്കർ', 'bond': 'ബോണ്ട്', 'business': 'ബിസിനസ്', 'cash': 'ക്യാഷ്', 'chat': 'ചാറ്റ്', 'clause': 'ക്ലോസ്', 'compete': 'കോംപീറ്റ്', 'consultant': 'കൺസൾട്ടന്റ്', 'contract': 'കോൺട്രാക്റ്റ്', 'date': 'ഡേറ്റ്', 'digit': 'ഡിജിറ്റ്', 'employment': 'എംപ്ലോയ്മെന്റ്', 'expiry': 'എക്സ്പയറി', 'flow': 'ഫ്ലോ', 'holder': 'ഹോൾഡർ', 'kitchen': 'കിച്ചൻ', 'licence': 'ലൈസൻസ്', 'license': 'ലൈസൻസ്', 'loan': 'ലോൺ', 'nil': 'നിൽ', 'period': 'പീരിയഡ്', 'petty': 'പെറ്റി', 'post': 'പോസ്റ്റ്', 'presumptive': 'പ്രിസംപ്റ്റീവ്', 'registration': 'രജിസ്ട്രേഷൻ', 'return': 'റിട്ടേൺ', 'solicitation': 'സോളിസിറ്റേഷൻ', 'staff': 'സ്റ്റാഫ്', 'training': 'ട്രെയിനിംഗ്', 'turnover': 'ടേൺഓവർ', 'valid': 'വാലിഡ്', 'veg': 'വെജ്', "list": "ലിസ്റ്റ്", "officer": "ഓഫീസർ", "register": "രജിസ്റ്റർ", "circular": "സർക്കുലർ", "address": "അഡ്രസ്", "experience": "എക്സ്പീരിയൻസ്", "owner": "ഓണർ", "rent": "റെന്റ്", "tip": "ടിപ്പ്", "accept": "അക്സെപ്റ്റ്", "agreement": "എഗ്രിമെന്റ്", "application": "ആപ്ലിക്കേഷൻ", "bill": "ബിൽ", "consent": "കൺസെന്റ്", "dates": "ഡേറ്റ്സ്", "electricity": "ഇലക്ട്രിസിറ്റി", "follower": "ഫോളോവർ", "officers": "ഓഫീസർമാർ", "phone": "ഫോൺ", "policy": "പോളിസി", "proof": "പ്രൂഫ്", "property": "പ്രോപ്പർട്ടി", "receipt": "റെസീറ്റ്", "role": "റോൾ", "safe": "സേഫ്", "tax": "ടാക്സ്", "water": "വാട്ടർ", "systematic": "സിസ്റ്റമാറ്റിക്", "appointment": "അപ്പോയിന്റ്മെന്റ്", "letter": "ലെറ്റർ", "file": "ഫയൽ", "leave": "ലീവ്", "attendance": "അറ്റൻഡൻസ്", "calendar": "കലണ്ടർ", "fixed": "ഫിക്സഡ്", "series": "സീരീസ്", "foscos": "ഫോസ്കോസ്", "mou": "എം ഓ യു", 
    "pvt": "പ്രൈവറ്റ്", "ltd": "ലിമിറ്റഡ്", "private": "പ്രൈവറ്റ്", "limited": "ലിമിറ്റഡ്", "bank": "ബാങ്ക്", "insurance": "ഇൻഷുറൻസ്",
    "pan": "പാൻ", "start": "സ്റ്റാർട്ട്", "name": "നെയിം", "after": "ആഫ്റ്റർ", "checklist": "ചെക്ക്‌ലിസ്റ്റ്", "done": "ഡൺ", "stop": "സ്റ്റോപ്പ്",
    "company": "കമ്പനി", "director": "ഡയറക്ടർ", "startup": "സ്റ്റാർട്ടപ്പ്", "client": "ക്ലയന്റ്", "freelancer": "ഫ്രീലാൻസർ",
    "3d": "ത്രീ ഡി", "ok": "ഓക്കെ", "okay": "ഓക്കെ", "dm": "ഡി എം", "app": "ആപ്പ്", "online": "ഓൺലൈൻ", "office": "ഓഫീസ്",
}
# Malayalam-script words the voice says wrongly, respelled the way it says them right. Filled from the voice-audit
# reports (misheard in 2+ lines). On-screen text keeps the normal spelling.
RESPELL = {
    "ഇൻവോയ്സ്": "ഇൻവോയിസ്",   # invoice: heard as ഇൻഡ്വവൈസ്; audit 13 Nov
    "സ്റ്റോൾ": "സ്റ്റാൾ",      # stall
    "ഫെയർ": "ഫേയർ",   # fair (fair value): heard as ഫേർ / വേർ in 2 of 3 lines; audit 20 Nov
    "ഒ": "ഓ",   # letter O in OPC / NOC / ROC: short ഒ ran into the next word (OPC heard as ഓഫീസി, NOC as എന്നോസി); audit 13 Nov
}
# Words already checked and found fine (the recogniser just spells them differently). Never flagged again.
# audit 13 Nov: recogniser joins words (കമ്പനി ആകണം -> കമ്പനിയാകണം), runs spelled letters together (എൽ എൽ പി -> എൽഎൽപി)
# or spells loanwords its own way (ഫയലിംഗ് -> ഫൈലിങ്, മുമ്പ് -> മുൻപ്); the voice said these right.
REVIEWED_OK = {
    # audit 3 Dec (80 lines, jobsafe): recogniser joins words (എച്ച് ആർനോട് -> എച്ചാറിനോട്, i.e. "HR-nod" said right; ശരിക്കും അടയ്ക്കുന്നുണ്ടോ ->
    # ശരിക്കുമടയ്ക്കുന്നുണ്ടോ; ബോണ്ട് തുക -> ബോണ്ഡ്തുക; എഴുതി ചോദിക്ക് -> എഴുതിചോദിക്കുകയും), spells കമ്പനിയിൽ as കമ്പനിൽ, runs
    # spelled letters together (പി എഫ് -> പീഫ്, ഇ പി എഫ് ഒ -> ഇപിഎഫ്ഒ) and drops lines it cut short: the voice said these right.
    "ആർനോട്", "ശരിക്കും", "കമ്പനിയിൽ", "എച്ച്", "എഴുതി", "തുക", "അത്", "എന്ന്", "ചോദിക്ക്", "ബോണ്ട്", "ജോലി", "എഫ്",
    # audit 28 Nov (80 lines): അല്ല is heard joined to the word before it (ആപ്പ് അല്ല -> ആപ്പല്ല); ഓർഡർ is heard as
    # ഓര്ഡർ / ഓഡർ (same sound, other spelling) or inside lines the recogniser cut short. Both are recogniser quirks.
    "അല്ല", "ഓർഡർ",
    # audit 27 Nov night (80 lines): recogniser joins words (ഡാറ്റ റൂം -> ഡാറ്റററും, റെഡി ആണോ -> റെഡ്ഡിയാണോ), drops vowel length on
    # vocatives (അനൂപേ -> അനൂപെ, നിഖിലേ -> നിക്കിലെ) and spells ഫയലിംഗുകൾ its own way; common words heard inside joined phrases
    "ആണോ", "എന്ത്", "എങ്ങനെ", "അനൂപേ", "ഫയലിംഗുകൾ", "നിഖിലേ", "റെഡി", "റൂം", "രേഖ", "ഡാറ്റ", "ആദ്യം",
    "ആകണം", "ഫയലിംഗും", "മാസം", "പിക്ക്", "ഇട്ടോ", "ഐക്കും", "ആയ", "എൽ", "ആക്കാം", "ആർ", "എൻ", "ഫീ", "നാട്ടിൽ", "പിഴ", "അല്ലേ", "ഒക്കെ", "മുമ്പ്", "ഷെയർഹോൾഡർ", "ഇല്ല", "രജിസ്റ്റേർഡ്", "സി", "എ", "ഐ", "ഫയലിംഗ്", "പിക്കും", "വരുമാനം", "അതിന്", "ഒറ്റയ്ക്ക്", "റിജക്ട്", "ആകാം", "പിയോടോ", "ഇരുപത്", "പിയോ", "ഈ", "പി", "എടുക്കാൻ", "നൂറ്", "ഫയൽ", "ഓഫീസ്", "കമ്പനി", "പേര്", "പറ്റില്ല", "രൂപ", "ഷെയർ", "ഒരു", "പക്ഷേ",
    # audit 14-18 Nov: recogniser joins sandhi (പൂജ്യം ആണെങ്കിലും -> പൂജ്യമാണെങ്കിലും, ഒരു വർഷം ആയില്ലേ -> ഒരുവർഷമായില്ലേ, എനിക്ക് തന്നെ -> എനിക്കുതന്നെ),
    # writes മൂന്ന് as മൂന്നു and ഡ as ട (ഓഡിറ്ററെ -> ഓടിറ്റരെ; ഓഡിറ്റർ heard right in 4 lines); letter ഓ (already respelled from ഒ) heard right
    # in 5 of 7 OPC/NOC lines, the other 2 only written as short ഒ: the voice said all of these right.
    "വർഷം", "ആണെങ്കിലും", "മൂന്ന്", "പൂജ്യം", "തന്നെ", "ഓഡിറ്ററെ", "ഓ",
    # audit 19 Nov: recogniser joins ക്യാഷ് ഫ്ലോ into കാഷ്ഫ്ലോ, writes ആര് as chillu ആർ, and spells വാല്യുവേഷൻ as വാലുവേഷൻ
    # (heard right in 9 of 12 lines): the voice said these right.
    "ക്യാഷ്", "ആര്", "വാല്യുവേഷൻ",
    # audit 20 Nov: recogniser joins sandhi (പ്രൊജക്ഷനും ആണ് -> പ്രൊജക്ഷനുമാണ്, ആസ്തി രണ്ട് -> ആസ്ഥിരണ്ട്, സമാന ഇടപാടുകൾ -> സമാനടപാടുകൾ,
    # കണക്ക് ഇറങ്ങണം -> കണക്കിറങ്ങണം, അംഗീകൃത രീതി -> അംഗീകൃതരീതി); heard right in the other lines: the voice said these right.
    "ആണ്", "ആസ്തി", "സമാന", "അംഗീകൃത", "കണക്ക്",
    # audit 25 Nov: recogniser runs spelled letters together (ആർ ബി ഐ -> ആർബിഐ, ഇ എസ് ഓ പി -> ഇഎസ് ഓപി) and spells the
    # loanword റിപാട്രിയേഷൻ its own way (റിപ്പാർഡിരിയേഷൻ, heard right in 1 of 3): the voice said these right.
    "ബി", "എസ്", "ഇ", "റിപാട്രിയേഷൻ",
    # audit 26 Nov (new topics pg/web/acc/kl/nri/pay): recogniser joins sandhi (മാസ ശമ്പളം -> മാസശമ്പളം, സ്റ്റാഫിനെ എടുത്തു ->
    # സ്റ്റാഫിനെടുത്തു, സ്റ്റാഫ് ആയി -> സ്റ്റാഫായി, സഹായം ഉണ്ടോ -> സഹായമുണ്ടോ, രണ്ട് വർഷം -> രണ്ടുവർഷം) and drops the last
    # sentence after a pause (energy check: the audio is there; രേഖകൾ / വേണ്ടല്ലോ / രജിസ്ട്രേഷൻ / ടി "missed" only that way);
    # the name ഫഹദേ is said fast as "ഫാദേ" and written ഭാദേ, as names often are: the voice said these right.
    "മാസ", "എടുത്തു", "ആയി", "രണ്ട്", "ഉണ്ടോ", "ഉണ്ട്", "രേഖകൾ", "വേണ്ടല്ലോ", "രജിസ്ട്രേഷൻ", "ടി", "ഫഹദേ",
}
def decided(word):
    """True when a word has already been fixed (RESPELL / SAY) or judged fine: the audit skips it."""
    return word in RESPELL or word in RESPELL.values() or word in REVIEWED_OK or word in SAY.values()
LETTER = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "എ ബി സി ഡി ഇ എഫ് ജി എച്ച് ഐ ജെ കെ എൽ എം എൻ ഒ പി ക്യു ആർ എസ് ടി യു വി ഡബ്ല്യു എക്സ് വൈ സെഡ്".split()))

def latin(text):
    def one(m):
        w, suf = m.group(1), m.group(2) or ""
        key = w.lower()
        if key in SAY: out = SAY[key]
        elif w.isupper() and len(w) <= 6: out = " ".join(LETTER[c] for c in w)        # NRI -> എൻ ആർ ഐ
        else: return m.group(0)                                                       # unknown: left as is (check_bank flags it)
        return out + suf
    text = re.sub(r"(?<![A-Za-z])(\d?[A-Za-z]+)-?(" + ML + ")?", one, text)
    return text

def before_respell(text):
    """spoken() up to the RESPELL step: tells which texts a RESPELL entry changes."""
    text = re.sub(r"(?<![A-Za-z\d])3D(?![A-Za-z])", "ത്രീ ഡി", text)
    text = re.sub(r"(?<=[A-Za-z])-(?=\d)", " ", text)                                                 # INC-20A -> INC 20A
    text = re.sub(r"(\d)([A-Z])(?![A-Za-z])-?(" + ML + ")?", lambda m: m.group(1) + " " + LETTER[m.group(2)] + (m.group(3) or ""), text)   # 20A-യും -> 20 എയും
    text = re.sub(r"(?<![\d,])1\s+(ലക്ഷം|കോടി)", r"ഒരു \1", text)
    # 15 Dec: decimals were read digit by digit (1.5 കോടി -> "ഒന്ന് അഞ്ച് കോടി"). Halves say -അര, other decimals "point".
    text = re.sub(r"(?<![\d.])(\d+)\.5(?!\d)", lambda m: ("ഒന്നര" if int(m.group(1)) == 1 else (lambda w: w[:-1] + "ര" if w.endswith("്") else w + "ര")(words(int(m.group(1))))), text)
    text = re.sub(r"(?<![\d.])(\d+)\.(\d)(?!\d)", lambda m: words(int(m.group(1))) + " പോയിന്റ് " + words(int(m.group(2))), text)
    # list numbering at the start of a line ("1. ...") is not said as a number
    text = re.sub(r"^\s*\d\.\s+", "", text)                                    # 1 ലക്ഷം -> ഒരു ലക്ഷം
    return latin(text)

EN_NUM = {1: "വൺ", 2: "ടു", 3: "ത്രീ", 4: "ഫോർ", 5: "ഫൈവ്", 6: "സിക്സ്", 7: "സെവൻ", 8: "എയ്റ്റ്", 9: "നൈൻ", 10: "ടെൻ",
          11: "ഇലവൻ", 12: "ട്വെൽവ്", 13: "തേർട്ടീൻ", 14: "ഫോർട്ടീൻ", 15: "ഫിഫ്റ്റീൻ", 16: "സിക്സ്റ്റീൻ", 17: "സെവന്റീൻ",
          18: "എയ്റ്റീൻ", 19: "നൈന്റീൻ", 20: "ട്വന്റി", 30: "തേർട്ടി"}
def _code(m):   # form names are said the English way: INC-20A -> ഐ എൻ സി ട്വന്റി എ (ഇരുപത് എ ran together: audit 13 Nov)
    n = int(m.group(2))
    return m.group(1) + " " + EN_NUM.get(n, str(n)) + (" " + LETTER[m.group(3)] if m.group(3) else "") + (m.group(4) or "")

def spoken(text):
    text = re.sub(r"(?<![A-Za-z])([A-Z]{2,5})-(\d{1,2})([A-Z])?(?![A-Za-z\d])-?(" + ML + ")?", _code, text)
    text = before_respell(text)
    if RESPELL: text = re.sub(ML, lambda m: RESPELL.get(m.group(0), m.group(0)), text)
    text = numbers(text)
    text = re.sub(r"(?<=[\u0d00-\u0d7f])-(?=[\u0d00-\u0d7f])", " ", text)   # പെയ്ഡ്-അപ്പ് -> two words, not one
    text = re.sub(r"-(?=[\u0d00-\u0d7f])", "", text)
    text = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]", "", text)   # emoji are not spoken
    text = re.sub(r"\s*/\s*", " ഒരു ", text)                     # 1,000 രൂപ / ദിവസം -> ... ഒരു ദിവസം
    text = re.sub(r"\s*\+\s*", ", പിന്നെ ", text)               # ബിൽ + NOC -> ബിൽ, പിന്നെ ...
    text = re.sub(r"\s*[()]\s*", ", ", text)                     # brackets become a short pause
    text = re.sub(r"\s*:\s*", ", ", text).replace("…", ", ").replace("...", ", ")
    text = re.sub(r"(,\s*)+", ", ", text).strip(" ,")
    return re.sub(r"[ \t]+", " ", text.replace("-", " ")).strip()

def unknown_latin(text):
    """Latin-letter words the voice has no Malayalam spelling for (check_bank.py reports them)."""
    t = re.sub(r"(?<![A-Za-z])3D(?![A-Za-z])", "", text)
    return [w for w in re.findall(r"(?<![A-Za-z\d])[A-Za-z]+", t) if w.lower() not in SAY and not (w.isupper() and len(w) <= 6)]

if __name__ == "__main__":
    for t in ["180 ദിവസത്തിനുള്ളിൽ INC-20A", "50,000 രൂപ പിഴ", "1,000 രൂപ / ദിവസം", "7-15 ദിവസം", "2-3 പേരുകൾ", "30-ൽ", "20-ന്",
              "15% വളർച്ച", "1 ലക്ഷം", "2,50,000", "NRI-ക്കും Pvt Ltd", "3D ആനിമേഷൻ", "Bank, Insurance", "24 മണിക്കൂർ", "6,000", "120", "101", "999"]:
        print(t, "->", spoken(t))
