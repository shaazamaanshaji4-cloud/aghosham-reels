# Playbook: the @rejectionlist.kerala content + lead system (how to do it again, for any niche)

Read this if you are a Claude asked to (a) run this system, (b) copy it as-is for another account, or (c) build the same thing for a
different niche (e.g. houseboat tourism). It explains the METHOD; the code and live rules are in this repo
(HANDOVER_*.md newest first, OPS_RULES.md, factory/, worker/, bank/).

## 1. The idea in one paragraph
Faceless Instagram reels in the audience's language (Malayalam here) that teach ONE useful, checked thing each, end with ONE
comment keyword ("comment GST and we'll send the guide"), then a bot turns that comment into a DM conversation that delivers the
guide, asks 3-4 qualifying questions and sends the owner a Discord alert only when there is a real phone number. Volume comes from
many topics, each run like its own mini-account, with a script bank refilled every day.

## 2. Content formula (what makes a script)
- Hook: max 3 short lines, a real situation or a costly mistake ("IEC കിട്ടി. ഇനി എല്ലാം റെഡി, അല്ലേ?").
- Body: two to four people talk (3D "duo" tea-shop reels) or a cartoon series episode (2D "toon": hero + elder mentor + friend,
  numbered episodes per topic, `next=` teases the next one). Mentor gives the fact; never lectures for long.
- Card (toon): title + 3 rows + total. Rules: 2 practical lines. Closing line: 2 short lines.
- CTA: one keyword per post (2 general keywords per topic + each post's own keyword), promise = a free guide or checklist.
- Captions in 3 forms (native script, English, Manglish), 5 hashtags (core, local, topic, segment, rotating).
- Segments: 5 audience types per topic; every script names one.
- Plain words: explain every abbreviation the first time (bank/GLOSSARY.md).
- Story source: real calls are turned into ANONYMISED situations (bank/STORY_THEMES.md); never names, towns, products, figures.

## 3. Facts and safety rules (non-negotiable)
- Facts only from topics.FACTS_<TOPIC>, each checked against an official source with a date. If not confirmable, leave it out.
- Never state the owner's prices / fees / instalments / timelines; never promise loans, subsidies, sales, results, clearance.
- factory/check_bank.py is the gate (price words, rupee amounts, words the voice can't say, names the voice doesn't know, id
  prefixes, line length). Fix the script, never loosen the gate (allowed: a verified statutory amount in RUPEE_OK, a name in voice.py,
  a deliberate topic-scoped exception like bank/price).
- Wrong reel posted? Post a correction; don't delete.
- Value first, no hard selling.

## 4. Adding a topic (checklist used 20+ times)
1. Research and write FACTS_<T> (factory/topics.py) with sources.
2. topics.py: NEW7, SHARE (scale others so the total stays 1.0), BASES (2 keywords not in build.KW_POOL or the live kwmap), CTAs, SEGMENTS.
3. captions.py: TOPIC lines per keyword (ml/en/mg), SEGMENT lines, PROMISE_EN, H_TOPIC, H_SEG, CORE, H_EXTRA_T.
4. check_bank.py PREFIX (unique id prefix; grep the bank first).
5. worker/src/index.js: NEWT entry (label, noun, shift, about, facts, qs, next buttons, kws guide texts), TOPIC_WORDS regex
   (order matters: first match wins), BTN, KW_UPPER_IN_LONG, KW_NOFUZZ, KW_ML phrases, TOPIC_MENU, TOPIC_LIST, REEL_SHARE (= SHARE).
6. Seeds: a toon series ep 1-4 + 2-3 3D reels; check_bank "bank OK"; node worker/test/keywords.mjs <manifest.json> OK.
7. Docs: OPS_RULES section, CURRICULUM coverage map, GLOSSARY terms, REFILL_PROGRESS items at the top, HANDOVER line,
   refill.md / monitor.md topic counts.
8. Commit, push, watch deploy-autopilot and check-bank go green.

## 5. Bot lessons (bugs we hit; don't repeat them)
- Dedupe by message id; a second identical button tap ("I've followed", "Yes, send it") is a real answer, not a duplicate.
- A general keyword written in full ("co-founder", "working capital") beats another post's own keyword (FOUNDER, CAPITAL).
- Instagram's conversations call can return OTHER people's chats: always filter by participants.
- Guides are never sent twice; a guide pasted by hand by the team is recognised and the chat continues on its topic.
- Discord lead alerts only with a real phone number (10+ digits).
- Check-ins ~2 h / 9 h / 22 h after the last message, never 22:00-08:00, stop at 24 h (Instagram's window).
- Stay inside Instagram's real publishing limit (content_publishing_limit; 50/day since 28 Nov 2026).
- Never auto-follow; never message people without the owner's yes.

## 6. Operating rhythm
- Refill 6x a day (~60 scripts each), resume from bank/REFILL_PROGRESS.md, LOW-stock topics first (factory/stock_days.py).
- Monitor daily, news watch nightly (official sources only), weekly growth review (numbers vs GROWTH_PLAN, adjust shares by data).
- Nightly follower report in Discord; judge growth by numbers, not feel.
- Every big change: update the newest HANDOVER_*.md so any Claude account can continue.

## 7. Copying the system
- SAME niche, another account: fork the repo, new Instagram account + tokens + Discord webhook as GitHub secrets, new worker name,
  keep topics/facts, change handle, bio and the owner's rules. Never share tokens or the ops key between accounts.
- NEW niche: copy the code, delete every topic, fact, keyword, guide and bank file; research the niche (official sources for facts,
  what people search, who buys); define 8-15 topics with the checklist in section 4; keep sections 2, 3, 5 and 6 unchanged.
  Example (houseboat tourism): choosing a boat, routes and places, safety and licences (official sources only), seasons, food,
  honeymoon / family / group trips, booking without getting cheated, responsible tourism; never prices or weather promises; only
  real photos of real boats.
