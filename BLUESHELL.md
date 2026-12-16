# BlueShell Cruise: owner's brief (read first; overrides anything copied from the reference repo)

Account: Instagram @blueshell_cruise (Business, linked Facebook Page). Meta app: "BlueShell Cruise Autopilot" (App ID 1426714212922139).
Business: BlueShell Cruise, Alappuzha (Alleppey), Kerala. Boats board at Finishing Point. Owner can also arrange other boats.
Engine: copied from the owner's own system VentureNavigatorroom/rl-kerala-reels (read its HANDOVER_2026-11-29.md, OPS_RULES.md,
docs/PLAYBOOK.md for how everything works). Everything here runs on free tools: GitHub Actions + Pages, Cloudflare Worker + KV +
Workers AI, free AI APIs with failover. NO Claude scheduled tasks. Claude is used only when the owner asks for a change.
The old Val Town bot ("blueshell-autopilot" val) is NOT used and is paused at go-live (Val Town is shutting down). Never run both.

## Goal
Informative houseboat-awareness reels (not BlueShell-branded) for people planning a houseboat trip in Alappuzha, so they ask us
about houseboats and turn into booking enquiries (to the owner's phone / WhatsApp +91 9447867927 via the lead dashboard).

## Content rules (non-negotiable)
- Reels ONLY until 1,000 followers. No carousels, posters or Stories. At 1,000 followers start a test window of carousels / posters /
  Stories, tag every lead by format, report leads per format on the dashboard; the owner decides keep or drop.
- Volume: ramp to Instagram's real API limit (content_publishing_limit, 50 / 24 h at the time of writing) with the reference repo's
  staged ramp and auto-brake (reel_cap on reach drop > 40% or spam / action-block errors). Ramp from ~10/day in week 1.
- Malayalam voice (natural female voice where a single narrator is used), captions in Malayalam + English + Manglish.
- NEVER: prices, rates, packages, offers, discounts, "free" anything, promises. NEVER show or feature staff.
- NEVER promote checking a boat's licence, registration, survey, insurance or Kerala Tourism classification (owner, 11 Dec: other
  boat owners would object). Safety content is limited to life jackets, kids supervised near edges, non-swimmers, elders boarding.
- Things that vary by boat / day / season are never stated as fixed facts: routes, AC hours, check-in / check-out, cruising hours,
  menus. Teach WHAT TO ASK instead.
- Each episode stands alone: no "next episode" teasers.
- Music: royalty-free / original, boating feel. Never reuse the same music or clips across videos without re-editing.
- Quality bar: must look professional, never cheap. Short reels (hook <= 7 words, keyword pill from the first second, end 2.4 s after
  the last line, last line worth sending to a friend), the reference repo's 3 Dec lessons.
- Facts only from official sources with a date (Kerala Tourism, DTPC Alappuzha, IMD for weather, Kerala Govt). If not confirmable,
  leave it out.
- Value first, no selling. Never post about this project on the owner's own social media until he says it's finished and working.

## Topics (14, owner-approved 11 Dec) and comment keywords
| id | Topic | Keyword |
|---|---|---|
| trip | Day cruise vs overnight vs night stay | BOAT |
| honey | Honeymoon houseboats | HONEYMOON |
| family | Family trips with kids and elders (incl. life-jacket safety) | FAMILY |
| group | Friends and group trips | GROUP |
| corp | Corporate and team outings | CORPORATE |
| party | Birthday, anniversary, proposal on a boat | CELEBRATE |
| season | Best season, monsoon, festivals (boat race, Onam) | SEASON |
| food | Food on the houseboat (what to ask; menus vary) | FOOD |
| route | Routes: what to ask before booking (no fixed routes) | ROUTE |
| check | Booking checklist (actual boat video, inclusions in writing, guests, advance + receipt, cancellation, boarding point, life jackets) | CHECKLIST |
| shikara | Shikara and small-boat rides (NO food mentions) | SHIKARA |
| school | School and college trips | TRIP |
| shoot | Photo, video and pre-wedding shoots | SHOOT |
| plan | Full trip planning (airport / station, stays, transport) | PLAN |

DM bot for every topic: answer first, then ask dates, number of guests (adults / kids / elders), day or overnight, any occasion,
phone number by the 2nd-3rd question with a reason, call language and best time. Lead goes to the private dashboard.

## Alerts and reports: private PWA dashboard (NOT Discord)
Owner decision 11 Dec: no Discord. The worker serves a private dashboard at /dash?k=<secret> (installable PWA, Web Push
notifications): leads with tap-to-call / WhatsApp and outcome buttons, today's numbers, daily monitor report, weekly review,
health (stock, quota, failed jobs, AI providers), missed DMs and follow-up list. Key rotation button. Every place the reference
code calls discord() must send to the dashboard feed + push instead.

## Accounts (all on the BlueShell Gmail shaazamaanshaji01@gmail.com)
GitHub shaazamaanshaji01-code (this repo, public). Cloudflare account 4d4ea95a2b29a8f31486920d26a79caf (subdomain set at first deploy).
Secrets present (11 Dec): GEMINI_API_KEY, GROQ_API_KEY, OPENROUTER_API_KEY, MISTRAL_API_KEY, NVIDIA_API_KEY, HF_TOKEN, CF_ACCOUNT_ID,
CLOUDFLARE_API_TOKEN (also used for Workers AI; CF_AI_TOKEN falls back to it). Still needed: IG_TOKEN (after the worker is live),
OPS_KEY. Workflows are parked in .github/workflows_off until the re-niche is finished and tested.

## Build status
- [x] Engine copied, Rejectionlist ids / URLs replaced, workflows parked (11 Dec)
- [x] factory/topics.py: 14 topics, FACTS_*, BASES, CTAs, SEGMENTS, SHARE (= worker REEL_SHARE, sum 1.0)
- [x] worker: niche.js (topics, DM flows, guides, keywords, menu), bot rules, privacy / terms pages
- [x] dashboard + push instead of Discord (worker /dash, /dash/ingest for the Python jobs, /setup/links once with ADMIN_KEY)
- [x] reels-only + ramp from go-live (KV start_day) + 1,000-follower format-test alert
- [~] seed scripts: 29 duo3d reels (2+ per topic) on existing travel / home scenes, check_bank "bank OK" (11 Dec). New houseboat scenes (deck, jetty, canal, dining) still to render
- [x] worker deployed (digitalkada-autopilot.digitalkada.workers.dev), dashboard claimed, Meta: policy links, Instagram-login permissions, webhook verified + subscription on, IG_TOKEN set and checked (blueshell_cruise), app Published (11 Dec)
- [ ] pause the Val Town bot (owner to confirm), enable GitHub Pages + factory + writer + monitor workflows, set DISCORD_WEBHOOK = dashboard ingest URL, first reels, test from a second account
