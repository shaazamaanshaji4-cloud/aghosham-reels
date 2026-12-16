# New page playbook (from the BlueShell build, Dec 2026)

Use this for every new autopilot page (@digital.kada, @samrambham.kerala, the artist page, and later ones).
Start by copying THIS repo (blueshell-reels), not rl-kerala-reels: every fix below is already in it.

## 1. Accounts (owner does the clicks, Claude opens each page)
1. New Gmail for the page (QR device limit → use another unused Gmail).
2. GitHub account → new **public** repo `<page>-reels` (public = unlimited free Actions).
3. Cloudflare account → pick a workers.dev subdomain → API token with: Workers Scripts/Routes Edit, Workers KV Edit, **Workers AI Edit**, account settings read.
4. Free AI keys: Gemini, Groq, OpenRouter, NVIDIA (may return empty), Hugging Face (accept the gated `ai4bharat/indic-parler-tts` licence on huggingface.co while logged in, or the voice build fails), Cloudflare Workers AI (same CF token). Skip Mistral.
5. Instagram: professional account → Meta app "API setup with Instagram login" → permissions (business_basic, content_publish, manage_comments, manage_messages, manage_insights) → webhook `https://<worker>/webhook` with a verify token → add tester, generate token (owner clicks) → secret `IG_TOKEN` → webhook subscription On → app Published.
6. GitHub repo secrets: CLOUDFLARE_API_TOKEN, IG_TOKEN, GEMINI/GROQ/OPENROUTER/NVIDIA/HF keys. Enable Pages (Source: GitHub Actions).

## 2. Niche files to rewrite per page
- `factory/topics.py`: topics, SHARE, keywords, CTA pills, SEGMENTS, FACTS_*, **QUESTIONS** (real questions per topic, from research), HOOK_RULES.
- `worker/src/niche.js`: BRAND, CO + NEWT topics (label/about/facts/qs/next/kws), **GUIDE_OVERRIDE** (rich keyword guides, each < 950 chars), TOPIC_MENU (**max 13 buttons**), OWN_USERNAME.
- `worker/src/index.js` niche lines: RULES_COMMON, LEAD_SCHEMA fields for the niche (keep field names; must include "intent"), ML_STYLE examples, owner direct number (OWNER_NO + number lines), FACT_RULES (plans-change rule), complaint route → owner.
- `factory/captions.py` (hashtags, default hashtag), `factory/build.py` KW_POOL (niche words), `factory/check_bank.py` (PREFIX, forbidden-words regex), `factory/ai_writer.py` RULES + scene vocatives.
- `factory/scenes/rooms.py`: niche 3D scenes, registered in `duo3d.py` SCENES and the writer's SC.
- `factory/ops_monitor.py` + `weekly_review.py`: goals (conversions/month, leads/day), ramp start date, PER_DAY.
- `wrangler.toml`: worker name, IG_USER_ID, VERIFY_TOKEN, KV name `<page>-state`.

## 3. Leftovers from Rejectionlist that broke things on BlueShell (check every page)
- Removed bots left callers behind: `directReply` (comment keyword → DM) had to be restored; `/talk` routes removed. After edits, scan index.js for called-but-undefined functions.
- Test story / reply stories (company-type guide) → off unless KV `format_test` (reels only until 1,000 followers).
- `#entrepreneur` default hashtag, business KW_POOL (STUDIO…), lawyer offers, GST/company lead fields, ₹1 lakh revenue line, tips-research / ai-news schedule checks, 125 posts/day runway, "expected 40+ posts".
- `translate_guides.py` must read the guides from niche.js (it silently produced nothing before).

## 4. Built-in behaviour (already in the code)
- Reels only until 1,000 followers; 24/7 slots; ramp 10/20/30 then Instagram limit; first reel of the day is a trial (cap 3, grows to 8).
- Empty day plan is never frozen; missed slots are "owed" and post as soon as reels exist (20 min apart).
- Build version gate: bump `VERSION` in build.py + `MIN_V` in the worker to remake every unposted reel after a format change.
- Reel ending: keyword pill "X എന്ന് കമന്റ് ചെയ്യൂ" whole reel + spoken CTA line + 3.6 s closing screen.
- GitHub cron doesn't start on new accounts: factory and ai-writer re-dispatch themselves (chain job); the factory chain also starts the daily report, Monday weekly review, daily data log and the first-Wednesday AI council.
- DM bot: 13-button menu, simple English, check-ins 2/9/22 h (max 6), owner number with every number request, "did our team call you?" check, complaints → owner, soft follow gate, owner test account exempt from the once-per-post keyword limit.
- Dashboard (PWA): goal stats, filters, push; `/dash/log` (plan + log), `/dash/postnow` (one normal reel now).
- Data: `data/daily/*.json` every day; `factory/council.py` monthly debate (bounded ±30%, never touches the rules) → `data/decisions/latest.json` + KV `council`.

## 5. First-day checks
Send "Hi" from a second account (menu buttons appear), comment a keyword on a NORMAL reel (DM arrives), check `/dash/log`, check one built reel's frames + audio, confirm the first post.
