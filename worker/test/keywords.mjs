// Keyword routing test (29 Nov): every comment keyword must reach ITS topic's guide, on any post, with the real own-keyword map.
// Run: node worker/test/keywords.mjs <manifest.json>   (deploy-autopilot runs it before every deploy; a failure stops the deploy)
import fs from "fs";
const src = fs.readFileSync(new URL("../src/index.js", import.meta.url), "utf8").replace(/^export default/m, "const __d =").replace(/^import RECORDER from .*$/m, "const RECORDER = \"\";").replace(/^import GUIDES_ML from .*$/m, "const GUIDES_ML = {};").replace(/^import COLLAB_TARGETS from .*$/m, "const COLLAB_TARGETS = [];")
  + "\nexport { uniqueKw, matchKeyword, KW_TOPIC, KEYWORDS, KEYWORD_REPLY, KEYWORD_OPENER, TOPICS, BOT, NEXT };\n";
const OUT = new URL("../src/_kwtest.mjs", import.meta.url);
fs.writeFileSync(OUT, src);
const man = JSON.parse(fs.readFileSync(process.argv[2] || "manifest.json", "utf8"));
globalThis.fetch = async () => ({ ok: true, json: async () => man, text: async () => "" });
const m = await import(OUT.href); fs.unlinkSync(OUT);
const env = { STATE: { get: async () => null, put: async () => {} }, LIB_BASE: "x" };
const map = man.kwmap || {}, T = m.KW_TOPIC;
const posts = ["none", ...new Set(Object.values(map).map(v => v.item))].slice(0, 400);
const resolve = async (text, item) => { const uq = await m.uniqueKw(env, text, item); return uq ? uq.base : m.matchKeyword(text); };
const fails = [];
for (const k of m.KEYWORDS) {
  const t = T[k];
  for (const [what, ok] of [["guide", m.KEYWORD_REPLY[k]], ["opener", m.KEYWORD_OPENER[k]], ["topic", m.TOPICS[t]], ["bot", m.BOT[t]], ["buttons", m.NEXT[t]]]) if (!ok) fails.push(`${k}: no ${what}`);
  const L = k.toLowerCase();
  const variants = [k, L, k[0] + L.slice(1), `${k} please`, `send ${L}`, `${k} 🙏`];
  for (let i = 2; i <= k.length - 2; i++) { if (m.KEYWORDS.includes(L.slice(0, i).toUpperCase()) || m.KEYWORDS.includes(L.slice(i).toUpperCase())) continue;   // "app rentice" really says APP
    variants.push(L.slice(0, i) + "-" + L.slice(i), L.slice(0, i) + " " + L.slice(i)); }
  const ownPost = new Set(Object.entries(map).filter(([w]) => w.replace(/\d+$/, "") === k).map(([, v]) => v.item));   // a post whose own CTA keyword is this word (old posts used e.g. EXPORT for company registration): its own guide is right there
  for (const v of variants) for (const p of (v === k ? posts : posts.slice(0, 40)).filter(p => !ownPost.has(p))) { const r = await resolve(v, p); if (T[r] !== t) { fails.push(`"${v}" on ${p} -> ${r || "nothing"} (${T[r]}), expected ${t}`); break; } }
}
for (const [w, v] of Object.entries(map)) { const r = await resolve(w, v.item); if (T[r] !== T[v.base]) fails.push(`own keyword ${w} on its post ${v.item} -> ${r}, expected ${v.base}`); }
const phrases = {};   // Art Paisa: no two-word keywords
for (const [p, t] of Object.entries(phrases)) for (const item of posts.slice(0, 60)) { const r = await resolve(p, item); if (T[r] !== t) { fails.push(`"${p}" on ${item} -> ${r}, expected ${t}`); break; } }
console.log(fails.length ? `KEYWORD TEST FAILED (${fails.length}):\n` + fails.slice(0, 80).join("\n") : `keyword test OK: ${m.KEYWORDS.length} keywords, ${Object.keys(map).length} own keywords, ${posts.length} posts`);
process.exit(fails.length ? 1 : 0);
