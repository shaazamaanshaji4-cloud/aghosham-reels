"""Strict fact check for desk reels (10 Dec; owner: "can this be done without Claude?"). Desk scripts have ~10 lines, so the
one-model review misses more than on 4-line reels. Here TWO different free AIs must each pass a script, and the code (not
the model) decides: every factual claim must be backed by a quote that really appears in the topic's FACTS, the answer to the
worried person's question must agree with FACTS, and nothing may sell or promise. Used by ai_writer.py before a desk script
is saved, and by desk_audit.py every day on desk scripts already in the bank but not yet posted."""
import re, json, difflib
import ai_router

STRICT = """You are a strict fact checker for short Malayalam business reels (a worried person W and a friend K who knows).
For EACH script:
1. List every factual claim in hook, lines, end and captions: numbers, limits, dates, deadlines, forms, sections, schemes, eligibility,
   rules, penalties, consequences ("will be cancelled", "is late"), named studies and their figures. Opinions and feelings are not claims.
   What the example person did in the story ("Rahul filed first") is not a claim, but any rule, number or consequence inside it is.
2. For each claim copy, word for word, the sentence or phrase from FACTS that supports it (in English, as written in FACTS). If FACTS does
   not clearly say it, write "NONE". Do not paraphrase the quote.
3. wrong_answer: true if K's answer to W's question disagrees with FACTS (e.g. says "no, it is not late" when FACTS says it is).
4. selling: true if it mentions our team / our service / asking us / contacting us, an offer, a price or fee, or promises / guarantees a result.
Return JSON only: {"results": [{"i": <index from 0>, "claims": [{"claim": "...", "quote": "..."}], "wrong_answer": false, "selling": false, "note": "..."}]}"""

def _norm(t): return re.sub(r"[^a-z0-9 ]+", " ", t.lower()).split()

def quote_ok(quote, facts):
    """the quote must really be in FACTS: its words in order, allowing small differences (case, punctuation, a word or two)"""
    q = _norm(quote)
    if len(q) < 3 or quote.strip().upper() == "NONE": return False
    f = _norm(facts); fs = " ".join(f); qs = " ".join(q)
    if qs in fs: return True
    m = difflib.SequenceMatcher(None, f, q, autojunk=False)
    return sum(b.size for b in m.get_matching_blocks()) >= 0.8 * len(q)

def _one(provider, facts, body):
    out, prov, _ = ai_router.chat([{"role": "system", "content": STRICT}, {"role": "user", "content": f"FACTS:\n{facts}\n\nSCRIPTS (index order):\n{body}"}],
                                  only=[provider], max_tokens=6000, temperature=0.1, validate=lambda o: o["results"])
    return out["results"], prov

def check(facts, scripts, avoid=None):
    """scripts: dicts with hook, lines (texts), end, cap_ml, cap_en, cap_mg. Returns [(ok, why, reviewers)] per script.
    Needs two different providers (not 'avoid', the writer, when possible); with fewer, every script fails (kept out, not guessed)."""
    provs = [p for p in ai_router.available() if p != avoid] + ([avoid] if avoid in ai_router.available() else [])
    body = json.dumps([{k: s.get(k) for k in ("hook", "lines", "end", "cap_ml", "cap_en", "cap_mg")} for s in scripts], ensure_ascii=False)
    res = [[True, [], []] for _ in scripts]; done = 0
    for p in provs:
        if done == 2: break
        try: rs, prov = _one(p, facts, body)
        except Exception as e: print(f"[desk_check] {p} failed: {str(e)[:100]}"); continue
        done += 1; seen = set()
        for r in rs:
            try: i = int(r.get("i"))
            except Exception: continue
            if not 0 <= i < len(scripts): continue
            seen.add(i); res[i][2].append(prov)
            bad = [c.get("claim", "")[:60] for c in r.get("claims") or [] if not quote_ok(str(c.get("quote", "")), facts)]
            if bad: res[i][0] = False; res[i][1].append(f"{prov}: unsupported: " + "; ".join(bad[:3]))
            if r.get("wrong_answer"): res[i][0] = False; res[i][1].append(f"{prov}: answer disagrees with FACTS {str(r.get('note', ''))[:80]}")
            if r.get("selling"): res[i][0] = False; res[i][1].append(f"{prov}: selling or promise")
        for i in range(len(scripts)):
            if i not in seen: res[i][0] = False; res[i][1].append(f"{prov}: no verdict")
    if done < 2:
        return [(False, f"only {done} reviewer(s) answered; need 2", r[2]) for r in res]
    return [(ok, " | ".join(why), by) for ok, why, by in res]
