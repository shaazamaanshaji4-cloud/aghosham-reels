"""Weekly, Claude-free: grow the FOUNDER TIPS list with tips that are proven, so the owner never has to check them.

1. A free AI proposes new practical tips for founders / small businesses, each with the URL of a study or law that backs it.
2. Only trusted sources are allowed (government, regulators, universities, well-known research bodies).
3. The page is actually fetched; a DIFFERENT AI provider reads the page text and must confirm the exact claim, quoting it.
4. Only confirmed tips (claim + source name + URL + quote) are added to bank/TIPS_VERIFIED.json. The script writer may use them;
   the reviewer still rejects anything not in the facts. Rejected ideas are logged, never used.
Run by .github/workflows/tips-research.yml. Never adds prices, fees, promises or legal advice beyond what the source says."""
import json, os, re, sys, urllib.request, urllib.parse, html, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_router, topics

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = f"{ROOT}/bank/TIPS_VERIFIED.json"
LOG = f"{ROOT}/bank/TIPS_RESEARCH_LOG.md"
TRUSTED = re.compile(r"(\.gov\.in|\.nic\.in|\.gov|\.gov\.uk|\.ac\.in|\.edu|rbi\.org\.in|sebi\.gov\.in|msme\.gov\.in|mca\.gov\.in|startupindia\.gov\.in|"
                     r"hbr\.org|cbinsights\.com|jpmorganchase\.com|bain\.com|mckinsey\.com|worldbank\.org|oecd\.org|imf\.org|nber\.org|"
                     r"sba\.gov|census\.gov|bls\.gov|ilo\.org|un\.org|wipo\.int|startupmission\.kerala\.gov\.in|kerala\.gov\.in)(/|$)", re.I)

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (tips-research; +github.com)"})
    raw = urllib.request.urlopen(req, timeout=40).read(3_000_000)
    if raw[:5] == b"%PDF-":
        return None   # PDFs are skipped (text extraction not reliable here)
    t = raw.decode("utf-8", "ignore")
    t = re.sub(r"(?is)<(script|style|nav|footer|header)[^>]*>.*?</\1>", " ", t)
    t = html.unescape(re.sub(r"(?s)<[^>]+>", " ", t))
    return re.sub(r"\s+", " ", t)

def search(q):
    """free web search (DuckDuckGo HTML, no key): trusted result URLs for a claim"""
    try:
        req = urllib.request.Request("https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(q), headers={"User-Agent": "Mozilla/5.0"})
        t = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
        urls = [urllib.parse.unquote(u) for u in re.findall(r'uddg=([^&"]+)', t)]
        return [u for u in dict.fromkeys(urls) if TRUSTED.search(u.split("?")[0])][:4]
    except Exception as e:
        print("search failed", e); return []

def openalex(q):
    """free scholarly search (OpenAlex, no key): well-cited (100+ citations) peer-reviewed papers with abstracts -> (url, text, source name)"""
    try:
        u = "https://api.openalex.org/works?per-page=5&filter=has_abstract:true,type:article,cited_by_count:>100&search=" + urllib.parse.quote(q[:180])
        d = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (mailto:actions@users.noreply.github.com)"}), timeout=30).read())
        out = []
        for w in d.get("results", []):
            inv = w.get("abstract_inverted_index") or {}
            pos = sorted((i, word) for word, idx in inv.items() for i in idx)
            abstract = " ".join(word for _, word in pos)
            if len(abstract) < 300: continue
            venue = ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or "journal"
            url = w.get("doi") or w.get("id")
            out.append((url, f"{w.get('title', '')}. {abstract}", f"{w.get('title', '')} ({venue}, {w.get('publication_year', '')})"))
        return out[:3]
    except Exception as e:
        print("openalex failed", e); return []

def main():
    have = json.load(open(OUT)) if os.path.exists(OUT) else []
    known = topics.FACTS_HACKS + "\n" + "\n".join(x["tip"] for x in have)
    ask = ("Suggest 6 NEW practical tips for small business owners and startup founders in Kerala / India / the Gulf that are backed by a specific study, "
           "official statistic or Indian law. Each must be different from these existing tips:\n" + known[-3500:] +
           "\n\nFor each give the exact page URL of the primary source (a government, regulator, university or well-known research body page, not a blog). "
           'Return JSON {"tips": [{"tip": "one-line advice", "claim": "the exact fact from the source that backs it, with its number", "source": "name of the study/law and year", "url": "https://..."}]}. '
           "No prices, fees, promises or investment advice.")
    out, prov, _ = ai_router.chat([{"role": "user", "content": ask}], json_mode=True, max_tokens=2500, temperature=0.4)
    cands = (out if isinstance(out, dict) else json.loads(out)).get("tips", [])[:6]
    added, log = [], []
    for c in cands:
        url, claim = str(c.get("url", "")), str(c.get("claim", ""))
        why, page = None, None
        # the AI's own link first; if it is untrusted or broken, search the web for a trusted page stating the claim
        for u in ([url] if TRUSTED.search(url.split("?")[0]) else []) + search(f"{c.get('source', '')} {claim}"[:200]):
            try: pg = fetch(u)
            except Exception: continue
            if pg and len(pg) >= 500: page, url = pg, u; break
        if not page:   # no web page: try peer-reviewed papers (abstract must state the claim)
            for u, txt, srcname in openalex(f"{c.get('tip', '')} {claim}"):
                page, url = txt, u; c["source"] = c.get("source") + " / paper: " + srcname if c.get("source") else srcname; break
        if not page: why = "no trusted page or paper was found for it"
        if not why:
            q = ("You verify facts. Below is the text of a web page and a claim. Answer only from the page text. "
                 'Return JSON {"supported": true|false, "quote": "<the sentence from the page that states it, max 40 words>"}. '
                 f"Supported means the page itself clearly states the claim, including its number.\n\nCLAIM: {claim}\n\nPAGE TEXT:\n{page[:30000]}")
            others = [p for p in ai_router.available() if p != prov]   # a different provider checks the claim
            try:
                v, vprov, _ = ai_router.chat([{"role": "user", "content": q}], json_mode=True, max_tokens=600, temperature=0, only=others or None)
                v = v if isinstance(v, dict) else json.loads(v)
                quote = str(v.get("quote", "")).strip()
                words = [w for w in re.findall(r"[A-Za-z0-9%]+", quote.lower()) if len(w) > 3][:12]
                in_page = quote and sum(w in page.lower() for w in words) >= max(3, int(len(words) * 0.7))
                if not v.get("supported") or not in_page: why = "the page does not clearly state it"
            except Exception as e: why = f"verifier failed ({str(e)[:60]})"
        if why: log.append(f"- REJECTED: {c.get('tip', '')[:120]} ({why}) {url}")
        else:
            item = {"tip": str(c.get("tip", "")).strip(), "claim": claim, "source": str(c.get("source", "")), "url": url, "quote": quote, "added": str(datetime.date.today())}
            have.append(item); added.append(item); log.append(f"- ADDED: {item['tip']} — {item['source']} {url}")
    json.dump(have, open(OUT, "w"), ensure_ascii=False, indent=1)
    with open(LOG, "a") as f: f.write(f"\n## {datetime.date.today()} ({prov})\n" + "\n".join(log) + "\n")
    print(f"{len(added)} added, {len(cands) - len(added)} rejected"); print("\n".join(log))
    hook = os.environ.get("DISCORD_WEBHOOK")
    if hook and cands:
        msg = f"🔎 Founder tips research: {len(added)} new proven tip(s) added, {len(cands) - len(added)} rejected (no solid proof)." + ("".join(f"\n✅ {a['tip']} ({a['source']})" for a in added))
        try: import discord_send; discord_send.send(msg, hook)
        except Exception: pass

if __name__ == "__main__":
    main()
