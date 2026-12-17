// Audio jobs on GitHub Actions (the sandbox can't reach Freesound or incompetech). usage: node tools/audio.mjs <id>
//  type "sfx-search": {queries:[ "text" | {q, maxDur, per} ], per:4, maxDur:8} -> assets/sfx/<title-slug>-<id>.mp3 + index.json (CC0 only) + CREDITS.md
//  type "fetch": {items:[{url, file, credit}]} -> downloads files (e.g. Kevin MacLeod music) to the given paths
// File names come from the real Freesound TITLE (since 17 Dec; same rule as tools/sfx_rename.py). The search word is kept in index.json as "query".
// New files are unscreened until tools/sfx_screen.py (sfx-screen.yml) has listened to them: use only "verified" or "cleared" sounds.
import { readFileSync, writeFileSync, mkdirSync, existsSync, appendFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
const id = process.argv[2]; const job = JSON.parse(readFileSync(`audio/${id}.json`, 'utf8'));
const res = join('results', id); mkdirSync(res, { recursive: true });
const log = []; const say = (s) => { log.push(s); console.log(s); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
// Same rule as tools/sfx_rename.py: title without extension, lowercase, date stamps dropped, at most 6 words.
const titleSlug = (t) => { const w0 = (t || '').trim().replace(/\.(wav|mp3|aiff?|flac|ogg|m4a)$/i, '').toLowerCase().split(/[^a-z0-9]+/).filter(Boolean); const w = w0.filter((x) => !/^\d{6,}$/.test(x)); return ((w.length ? w : w0).slice(0, 6).join('-')) || 'sound'; };

async function sfx() {
  const key = process.env.FREESOUND_API_KEY || process.env.FREESOUND; if (!key) throw new Error('FREESOUND_API_KEY secret missing');
  mkdirSync('assets/sfx', { recursive: true }); const idxPath = 'assets/sfx/index.json'; const idx = existsSync(idxPath) ? JSON.parse(readFileSync(idxPath, 'utf8')) : [];
  const have = new Set(idx.map((x) => x.id)); let added = 0;
  for (const qq of job.queries) {
    const q = typeof qq === 'string' ? qq : qq.q; const maxDur = qq.maxDur ?? job.maxDur ?? 8; const per = qq.per ?? job.per ?? 4;
    const url = `https://freesound.org/apiv2/search/text/?query=${encodeURIComponent(q)}&filter=${encodeURIComponent(`license:"Creative Commons 0" duration:[0.1 TO ${maxDur}]`)}&fields=id,name,duration,license,username,avg_rating,num_downloads,tags,description,previews&page_size=20&sort=rating_desc&token=${key}`;
    const r = await fetch(url); if (!r.ok) { say(`search "${q}": HTTP ${r.status}`); continue; } const j = await r.json();
    const picks = (j.results || []).filter((x) => /zero|publicdomain/i.test(x.license)).sort((a, b) => (b.num_downloads || 0) - (a.num_downloads || 0)).slice(0, per);
    say(`"${q}": ${j.count} CC0 hits, taking ${picks.length}`);
    for (const p of picks) {
      if (have.has(p.id)) continue; const b = await fetch(p.previews['preview-hq-mp3']); if (!b.ok) continue;
      const file = `assets/sfx/${titleSlug(p.name)}-${p.id}.mp3`; writeFileSync(file, Buffer.from(await b.arrayBuffer()));
      idx.push({ id: p.id, query: q, file, name: p.name, duration: p.duration, user: p.username, downloads: p.num_downloads, rating: p.avg_rating, tags: (p.tags || []).slice(0, 12), description: (p.description || '').replace(/<[^>]+>/g, '').slice(0, 300) });
      have.add(p.id); added++; appendFileSync('assets/CREDITS.md', `- ${file}: "${p.name}" by ${p.username}, Freesound #${p.id}, CC0\n`);
    }
    await sleep(400);
  }
  writeFileSync(idxPath, JSON.stringify(idx, null, 1)); return `${added} new sounds, library now ${idx.length}`;
}
async function fetchItems() {
  let n = 0;
  for (const it of job.items) {
    const r = await fetch(it.url, { headers: { 'user-agent': 'Mozilla/5.0' } }); if (!r.ok) { say(`${it.url}: HTTP ${r.status}`); continue; }
    mkdirSync(dirname(it.file), { recursive: true }); writeFileSync(it.file, Buffer.from(await r.arrayBuffer())); n++; say(`saved ${it.file}`);
    if (it.credit) appendFileSync('assets/CREDITS.md', `- ${it.file}: ${it.credit}\n`);
  }
  return n ? `${n} of ${job.items.length} files saved` : null;
}
let summary = null, ok = false;
try { summary = job.type === 'sfx-search' ? await sfx() : job.type === 'fetch' ? await fetchItems() : (() => { throw new Error('unknown type'); })(); ok = !!summary; } catch (e) { say(`ERROR ${e.message}`); }
if (!ok && log.some((l) => /secret missing/.test(l))) { console.log('waiting for secret; job left pending'); process.exit(0); }
writeFileSync(join(res, 'report.md'), `# ${id}: ${ok ? 'PASSED' : 'FAILED'}\n\n${summary ?? ''}\n\n${log.map((l) => '- ' + l.trim()).join('\n')}\n`);
writeFileSync(join(res, 'result.json'), JSON.stringify({ id, status: ok ? 'passed' : 'failed' }, null, 2) + '\n');
