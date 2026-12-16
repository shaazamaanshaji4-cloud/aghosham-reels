// Owner's private dashboard (owner, 11 Dec: no Discord). Installable PWA at /dash?k=<key>, Web Push notifications.
// Every alert the engine used to send to Discord goes to the dashboard feed (KV "dash_feed") and, when marked urgent
// (ping), a push notification. Python jobs keep posting Discord-style JSON {"content": "..."}: their DISCORD_WEBHOOK
// secret is set to <worker>/dash/ingest?k=<ingest key>, so no job code changes.
// Keys: HMAC of ADMIN_KEY with "dash:<version>" / "ingest"; version in KV "dash_ver" (the Rotate button bumps it).

const enc = new TextEncoder();
const b64u = buf => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const fromB64u = s => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4)), c => c.charCodeAt(0));
async function hmac(env, msg) {
  const k = await crypto.subtle.importKey("raw", enc.encode(String(env.ADMIN_KEY || env.VERIFY_TOKEN || "bs")), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return [...new Uint8Array(await crypto.subtle.sign("HMAC", k, enc.encode(msg)))].slice(0, 16).map(b => b.toString(16).padStart(2, "0")).join("");
}
const getJ = async (env, k, d) => { const v = await env.STATE.get(k); return v ? JSON.parse(v) : d; };
export async function dashKey(env) { return hmac(env, "dash:" + ((await env.STATE.get("dash_ver")) || "1")); }
export async function ingestKey(env) { return hmac(env, "ingest"); }

// ---- feed + push ----
export async function dashAlert(env, content, ping = false) {
  const feed = await getJ(env, "dash_feed", []);
  feed.unshift({ t: Date.now(), ping: !!ping, text: String(content).slice(0, 6000) });
  await env.STATE.put("dash_feed", JSON.stringify(feed.slice(0, 300)));
  if (ping || /lead|phone|missed|❌|⚠️|failed|error/i.test(String(content).slice(0, 120))) await pushAll(env);
}
async function vapid(env) {
  let v = await getJ(env, "vapid", null);
  if (v) return v;
  const kp = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]);
  v = { priv: await crypto.subtle.exportKey("jwk", kp.privateKey), pub: b64u(await crypto.subtle.exportKey("raw", kp.publicKey)) };
  await env.STATE.put("vapid", JSON.stringify(v)); return v;
}
async function vapidJwt(env, aud) {
  const v = await vapid(env);
  const key = await crypto.subtle.importKey("jwk", v.priv, { name: "ECDSA", namedCurve: "P-256" }, false, ["sign"]);
  const h = b64u(enc.encode(JSON.stringify({ typ: "JWT", alg: "ES256" })));
  const p = b64u(enc.encode(JSON.stringify({ aud, exp: Math.floor(Date.now() / 1000) + 12 * 3600, sub: "mailto:shaazamaanshaji10@gmail.com" })));
  const sig = await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, key, enc.encode(h + "." + p));
  return { jwt: `${h}.${p}.${b64u(sig)}`, pub: v.pub };
}
async function pushAll(env) {   // payload-less push: the service worker fetches the newest feed item and shows it
  const subs = await getJ(env, "push_subs", []); if (!subs.length) return;
  const keep = [];
  for (const s of subs) {
    try {
      const { jwt, pub } = await vapidJwt(env, new URL(s.endpoint).origin);
      const r = await fetch(s.endpoint, { method: "POST", headers: { TTL: "86400", Urgency: "high", Authorization: `vapid t=${jwt}, k=${pub}` } });
      if (r.status !== 404 && r.status !== 410) keep.push(s);
    } catch { keep.push(s); }
  }
  if (keep.length !== subs.length) await env.STATE.put("push_subs", JSON.stringify(keep));
}

// ---- pages ----
const CSS = `:root{--bg:#f4f7f9;--card:#fff;--ink:#14212b;--mute:#5b6b77;--line:#e3e9ee;--brand:#0b6e8f;--brand2:#e6f4f8;--warn:#b45309;--warnbg:#fff7ed;--ok:#047857;--okbg:#ecfdf5;--bad:#b91c1c;--badbg:#fef2f2}
@media(prefers-color-scheme:dark){:root{--bg:#0b1620;--card:#13222e;--ink:#e8f1f6;--mute:#93a9b8;--line:#203442;--brand:#4cc3e8;--brand2:#12323f;--warnbg:#2b2112;--okbg:#0f2a22;--badbg:#2d1414;--warn:#f5b46b;--ok:#5fd3a8;--bad:#f28b8b}}
*{box-sizing:border-box}body{font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;margin:0;background:var(--bg);color:var(--ink);padding-bottom:calc(76px + env(safe-area-inset-bottom))}
header{position:sticky;top:0;z-index:5;background:var(--card);border-bottom:1px solid var(--line);padding:calc(10px + env(safe-area-inset-top)) 16px 10px;display:flex;align-items:center;gap:10px}
header img{width:34px;height:34px;border-radius:9px}header h1{font-size:18px;margin:0;flex:1}header small{display:block;color:var(--mute);font-size:12px;font-weight:400}
.ib{background:none;border:1px solid var(--line);color:var(--ink);border-radius:10px;width:40px;height:40px;font-size:18px}
main{padding:12px 14px;max-width:720px;margin:auto}
.stats{display:grid;grid-template-columns:repeat(2,1fr);gap:10px;margin:4px 0 14px}@media(min-width:560px){.stats{grid-template-columns:repeat(4,1fr)}}
.st{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px}.st b{display:block;font-size:24px;line-height:1.1}.st span{color:var(--mute);font-size:13px}
.bar{height:6px;background:var(--line);border-radius:4px;margin-top:8px;overflow:hidden}.bar i{display:block;height:100%;background:var(--brand)}
.chips{display:flex;gap:8px;overflow-x:auto;padding:2px 0 10px;scrollbar-width:none}.chips::-webkit-scrollbar{display:none}
.chip{flex:none;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:999px;padding:8px 14px;font-size:14px}.chip.on{background:var(--brand);border-color:var(--brand);color:#fff}
.card{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--line);border-radius:14px;padding:12px 14px;margin:0 0 10px}
.card.lead{border-left-color:var(--ok);background:var(--okbg)}.card.prob{border-left-color:var(--bad);background:var(--badbg)}.card.warn{border-left-color:var(--warn);background:var(--warnbg)}.card.rep{border-left-color:var(--brand)}
.hd{display:flex;justify-content:space-between;gap:8px;align-items:center;margin-bottom:4px}.tag{font-size:12px;font-weight:600;color:var(--mute);text-transform:uppercase;letter-spacing:.03em}.t{color:var(--mute);font-size:12px;white-space:nowrap}
.tx{white-space:pre-wrap;word-break:break-word;overflow-wrap:anywhere}.tx.cl{max-height:7.5em;overflow:hidden;-webkit-mask-image:linear-gradient(#000 70%,transparent)}
.more{background:none;border:0;color:var(--brand);padding:6px 0 0;font-size:14px;font-weight:600}
a{color:var(--brand)}.empty{text-align:center;color:var(--mute);padding:40px 10px}
.btm{position:fixed;left:0;right:0;bottom:0;background:var(--card);border-top:1px solid var(--line);display:flex;padding:8px 8px calc(8px + env(safe-area-inset-bottom));gap:8px;z-index:5}
.btm a,.btm button{flex:1;text-align:center;text-decoration:none;border-radius:12px;padding:12px 6px;font-size:15px;font-weight:600;border:1px solid var(--line);background:var(--card);color:var(--ink)}.btm .pr{background:var(--brand);border-color:var(--brand);color:#fff}
dialog{border:0;border-radius:16px;padding:18px;max-width:92vw;width:380px;background:var(--card);color:var(--ink)}dialog button{width:100%;margin:6px 0;padding:12px;border-radius:12px;border:1px solid var(--line);background:var(--card);color:var(--ink);font-size:15px}
.upd{color:var(--mute);font-size:12px;text-align:center;margin:8px 0}`;
function page(title, body, k) {
  return new Response(`<!doctype html><html><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name=apple-mobile-web-app-capable content=yes><link rel=apple-touch-icon href="/dash/icon.svg"><title>${title}</title><link rel=manifest href="/dash/manifest.json?k=${k}"><meta name=theme-color content="#0b6e8f"><style>${CSS}</style></head><body>${body}</body></html>`, { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store" } });
}
const esc = v => String(v || "").replace(/[<>&"]/g, c => ({ "<": "&lt;", ">": "&gt;", "&": "&amp;", '"': "&quot;" }[c]));
const linkify = t => esc(t).replace(/https?:\/\/[^\s<]+/g, m => `<a href="${m}">${m.length > 60 ? m.slice(0, 57) + "…" : m}</a>`);

export async function dashRoute(req, env, u, extra = {}) {
  const k = u.searchParams.get("k") || "";
  if (u.pathname === "/dash/ingest") {   // Discord-compatible: {"content": "..."}
    if (k !== await ingestKey(env)) return new Response("no", { status: 403 });
    let c = ""; try { const b = await req.json(); c = b.content || b.text || ""; } catch {}
    if (c) await dashAlert(env, c, /@everyone/.test(c)); return new Response(null, { status: 204 });
  }
  if (u.pathname === "/dash/claim") {   // one-time: the first open (the owner, right after the first deploy) gets the private link
    if (await env.STATE.get("dash_claimed")) return new Response("Already claimed. Use your saved dashboard link, or the New private link button inside it.", { status: 403 });
    await env.STATE.put("dash_claimed", String(Date.now()));
    return Response.redirect(`${u.origin}/dash?k=${await dashKey(env)}`, 302);
  }
  if (u.pathname === "/dash/sw.js") return new Response(SW, { headers: { "content-type": "text/javascript", "cache-control": "no-store" } });
  const ok = k && k === await dashKey(env);
  if (u.pathname === "/dash/manifest.json") return new Response(JSON.stringify({ name: "Art Paisa Dashboard", short_name: "Art Paisa", start_url: `/dash?k=${k}`, display: "standalone", background_color: "#0b1a33", theme_color: "#0f2a3c", icons: [{ src: "/dash/icon.svg", sizes: "any", type: "image/svg+xml" }] }), { headers: { "content-type": "application/manifest+json" } });
  if (u.pathname === "/dash/icon.svg") return new Response(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96"><rect width="96" height="96" rx="20" fill="#0b1a33"/><g fill="#22d3ee"><rect x="20" y="22" width="7" height="10"/><rect x="34" y="22" width="7" height="10"/><rect x="48" y="22" width="7" height="10"/><rect x="62" y="22" width="7" height="10"/><circle cx="23.5" cy="32" r="3.5"/><circle cx="37.5" cy="32" r="3.5"/><circle cx="51.5" cy="32" r="3.5"/><circle cx="65.5" cy="32" r="3.5"/></g><g fill="#fff"><rect x="27" y="22" width="7" height="10"/><rect x="41" y="22" width="7" height="10"/><rect x="55" y="22" width="7" height="10"/><rect x="69" y="22" width="7" height="10"/><circle cx="30.5" cy="32" r="3.5"/><circle cx="44.5" cy="32" r="3.5"/><circle cx="58.5" cy="32" r="3.5"/><circle cx="72.5" cy="32" r="3.5"/></g><rect x="22" y="40" width="52" height="34" rx="5" fill="none" stroke="#22d3ee" stroke-width="4"/><text x="48" y="64" font-family="Arial,sans-serif" font-weight="700" font-size="20" fill="#fff" text-anchor="middle">&lt;/&gt;</text></svg>`, { headers: { "content-type": "image/svg+xml" } });
  if (!ok) return new Response("Link not valid.", { status: 403 });
  if (u.pathname === "/dash/feed") return new Response(JSON.stringify((await getJ(env, "dash_feed", [])).slice(0, 50)), { headers: { "content-type": "application/json", "cache-control": "no-store" } });
  if (u.pathname === "/dash/postnow") { await env.STATE.put("force_normal", "1"); await env.STATE.put("owed", String(+(await env.STATE.get("owed") || 0) + 1)); return new Response("ok: one normal reel will post within 5 minutes"); }
  if (u.pathname === "/dash/log") return new Response(JSON.stringify({ log: (await getJ(env, "log", [])).slice(0, 120), plan: await getJ(env, `plan2:${new Date(Date.now() + 5.5 * 3600e3).toISOString().slice(0, 10)}`, null) }, null, 1), { headers: { "content-type": "application/json", "cache-control": "no-store" } });
  if (u.pathname === "/dash/vapid") return new Response((await vapid(env)).pub);
  if (u.pathname === "/dash/sub" && req.method === "POST") {
    const s = await req.json(); const subs = (await getJ(env, "push_subs", [])).filter(x => x.endpoint !== s.endpoint);
    subs.push({ endpoint: s.endpoint, t: Date.now() }); await env.STATE.put("push_subs", JSON.stringify(subs.slice(-10)));
    await dashAlert(env, "🔔 Notifications switched on for this device.", true); return new Response("ok");
  }
  if (u.pathname === "/dash/rotate" && req.method === "POST") {
    const v = String(+((await env.STATE.get("dash_ver")) || "1") + 1); await env.STATE.put("dash_ver", v); await env.STATE.put("push_subs", "[]");
    const nk = await dashKey(env); return Response.redirect(`${u.origin}/dash?k=${nk}`, 303);
  }
  // main page (11 Dec: redesigned for phone use — numbers on top, filters, short cards, bottom buttons)
  const feed = await getJ(env, "dash_feed", []);
  const boardLink = extra.boardLink ? await extra.boardLink() : "";
  let S = {}; try { S = extra.stats ? await extra.stats() : {}; } catch (e) {}
  const kind = t => /lead|phone|📞|💰|new client|booking/i.test(t.slice(0, 160)) && !/fail|error/i.test(t.slice(0, 80)) ? ["lead", "Lead"]
    : /❌|failed|error|empty|refused|stopped/i.test(t.slice(0, 160)) ? ["prob", "Problem"]
    : /⚠️|low|not called|went quiet|reminder|follow up|meeting/i.test(t.slice(0, 160)) ? ["warn", "Action"]
    : ["rep", "Report"];
  const ist = t => { const d = new Date(t + 5.5 * 3600e3), n = new Date(Date.now() + 5.5 * 3600e3); const hm = d.toISOString().slice(11, 16); return d.toISOString().slice(0, 10) === n.toISOString().slice(0, 10) ? "Today " + hm : d.toISOString().slice(8, 10) + "/" + d.toISOString().slice(5, 7) + " " + hm; };
  const items = feed.slice(0, 100).map(f => { const [c, lb] = kind(f.text); const long = f.text.length > 260 || f.text.split("\n").length > 5;
    return `<div class="card ${c}" data-k="${c}"><div class=hd><span class=tag>${lb}</span><span class=t>${ist(f.t)}</span></div><div class="tx${long ? " cl" : ""}">${linkify(f.text)}</div>${long ? `<button class=more onclick="const x=this.previousElementSibling;x.classList.toggle('cl');this.textContent=x.classList.contains('cl')?'Show more':'Show less'">Show more</button>` : ""}</div>`; }).join("");
  const pct = (a, b) => Math.max(0, Math.min(100, Math.round(100 * (a || 0) / (b || 1))));
  const st = (v, l, goal) => `<div class=st><b>${v ?? "–"}</b><span>${l}</span>${goal ? `<div class=bar><i style="width:${pct(v, goal)}%"></i></div>` : ""}</div>`;
  return page("Art Paisa Dashboard", `<header><img src="/dash/icon.svg" alt=""><h1>Art Paisa<small>Instagram autopilot</small></h1><button class=ib onclick="location.reload()" aria-label="Refresh">⟳</button><button class=ib onclick="document.getElementById('m').showModal()" aria-label="Menu">⋯</button></header><main>
<div class=stats>${st(S.leadsToday, "Leads today (goal 5)", 5)}${st(S.leads30, "Leads, 30 days (goal 150)", 150)}${st(S.booked, "Bookings this month (goal 20)", 20)}${st(S.postedToday != null ? S.postedToday + (S.planToday ? " / " + S.planToday : "") : null, "Reels posted today")}</div>
<div class=chips><button class="chip on" data-f=all>All</button><button class=chip data-f=lead>📞 Leads</button><button class=chip data-f=warn>⏰ Action</button><button class=chip data-f=prob>❗ Problems</button><button class=chip data-f=rep>📊 Reports</button></div>
<div id=list>${items}</div><div class=empty id=em ${items ? "hidden" : ""}>Nothing here yet.<br>Leads, daily reports and alerts will show here.</div>
<p class=upd>Updates every minute</p></main>
<nav class=btm>${boardLink ? `<a class=pr href="${boardLink}">📋 Open leads</a>` : ""}<a href="https://www.instagram.com/direct/inbox/">💬 Instagram DMs</a></nav>
<dialog id=m><b>Settings</b><button id=nb>🔔 Turn on notifications</button><form method=post action="/dash/rotate?k=${k}" onsubmit="return confirm('Make a new private link? The old link stops working.')"><button>🔑 New private link</button></form><p style="color:var(--mute);font-size:13px">Install: browser menu → "Add to Home screen". Don't share this link.</p><button onclick="this.closest('dialog').close()">Close</button></dialog>
<script>
const K=${JSON.stringify(k)};
let F=localStorage.getItem('bsf')||'all';
function apply(){document.querySelectorAll('.chip').forEach(c=>c.classList.toggle('on',c.dataset.f===F));let n=0;document.querySelectorAll('#list .card').forEach(c=>{const s=F==='all'||c.dataset.k===F;c.hidden=!s;if(s)n++});document.getElementById('em').hidden=n>0}
document.querySelectorAll('.chip').forEach(c=>c.onclick=()=>{F=c.dataset.f;try{localStorage.setItem('bsf',F)}catch(e){}apply()});apply();
setInterval(()=>{if(!document.hidden&&!document.querySelector('dialog[open]')&&!document.querySelector('.tx:not(.cl)~.more'))location.reload()},60000);
if('serviceWorker' in navigator) navigator.serviceWorker.register('/dash/sw.js');
document.getElementById('nb').onclick=async()=>{try{
 const p=await Notification.requestPermission(); if(p!=='granted'){alert('Notifications were not allowed.');return;}
 const reg=await navigator.serviceWorker.ready; const pub=await (await fetch('/dash/vapid?k='+K)).text();
 const raw=Uint8Array.from(atob(pub.replace(/-/g,'+').replace(/_/g,'/')+'==='.slice((pub.length+3)%4)),c=>c.charCodeAt(0));
 const s=await reg.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:raw});
 await fetch('/dash/sub?k='+K,{method:'POST',body:JSON.stringify(s)}); localStorage.setItem('bsk',K); alert('Notifications on ✅');
}catch(e){alert('Could not turn on notifications: '+e.message)}};
try{localStorage.setItem('bsk',K)}catch(e){}
if('serviceWorker' in navigator) navigator.serviceWorker.ready.then(r=>r.active&&r.active.postMessage({k:K}));
</script>`, k);
}

const SW = `self.addEventListener('install',e=>self.skipWaiting());self.addEventListener('activate',e=>e.waitUntil(clients.claim()));
async function key(){const c=await clients.matchAll({includeUncontrolled:true});for(const w of c){const m=new URL(w.url).searchParams.get('k');if(m)return m}return (await caches.open('bs').then(c=>c.match('k')).then(r=>r&&r.text()))||''}
self.addEventListener('message',e=>{if(e.data&&e.data.k)caches.open('bs').then(c=>c.put('k',new Response(e.data.k)))});
self.addEventListener('push',e=>e.waitUntil((async()=>{let body='New update on your dashboard';try{const k=await key();const f=await (await fetch('/dash/feed?k='+k)).json();if(f[0])body=f[0].text.slice(0,180)}catch(x){}
await self.registration.showNotification('Art Paisa',{body,icon:'/dash/icon.svg',badge:'/dash/icon.svg',tag:'bs',renotify:true,data:{}})})()));
self.addEventListener('notificationclick',e=>{e.notification.close();e.waitUntil((async()=>{const k=await key();const c=await clients.matchAll({type:'window'});if(c[0])return c[0].focus();return clients.openWindow('/dash?k='+k)})())});`;
