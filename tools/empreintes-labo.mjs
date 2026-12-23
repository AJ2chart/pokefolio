// Empreintes des cartes Pokémon FR sans image sur TCGdex (promos MEP, SVP, Collection Classique 30e, galeries…), pour la reconnaissance
// du labo (labo/reconnaitre.js, lot 10c) : hashes/pk-fr.json ne les a pas. Écrit labo/empreintes.json : {h: {id: empreinte}, u: {id: identifiant
// Scrydex quand sa numérotation diffère}}. Empreinte anglaise reprise si elle existe (même identifiant, même image), sinon image de Scrydex.
// À relancer à la main après une nouvelle extension de promos : npm i --no-save sharp@0.33.5, puis node tools/empreintes-labo.mjs
// (cartes déjà faites gardées). SHARP=<chemin> : sharp installé ailleurs.
import fs from 'fs';
import { toGray, fingerprint } from './phash.mjs';
const sharp = (await import(process.env.SHARP || 'sharp')).default;
const OUT = 'labo/empreintes.json', UA = { headers: { 'User-Agent': 'Gleamvault-hashes/1.0' } };
const json = async u => { const r = await fetch(u, UA); if (!r.ok) throw new Error(u + ' ' + r.status); return r.json() };
const table = k => JSON.parse(fs.readFileSync(`hashes/${k}.json`, 'utf8')).h;
// identifiant Scrydex : la fonction de l'app, lue dans son code (aucune copie de ses exceptions)
const src = fs.readFileSync('js/interface.js', 'utf8'), a = src.indexOf('const SCRYDEX_SET='), b = src.indexOf('function imgCandidates(');
if (a < 0 || b < a) throw new Error('scrydexId introuvable dans js/interface.js');
const scrydexId = new Function(src.slice(a, b) + 'return scrydexId')();

const [cards, pocket] = await Promise.all([json('https://api.tcgdex.net/v2/fr/cards'), json('https://api.tcgdex.net/v2/fr/series/tcgp')]);
const fr = table('pk-fr'), en = table('pk-en'), skip = new Set(pocket.sets.map(s => s.id)), old = fs.existsSync(OUT) ? JSON.parse(fs.readFileSync(OUT, 'utf8')).h : {};
const h = {}, u = {}, todo = []; let kept = 0, english = 0, none = 0, errors = 0;
async function print(buf) {
  const { data, info } = await sharp(buf).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
  // dos de carte servi à la place d'une image absente (mêmes tailles que pfImgLoad, js/interface.js)
  return ['367x511', '640x892', '245x341'].includes(info.width + 'x' + info.height) ? null : fingerprint(toGray(data, info.width, info.height), info.width, info.height, 'pk');
}
for (const c of cards) {
  const set = c.id.slice(0, -String(c.localId).length - 1); if (skip.has(set) || fr[c.id]) continue;
  const sid = scrydexId(set, String(c.localId)); if (!sid) continue;
  if (/^30th/.test(set)) u[c.id] = sid;
  if (old[c.id]) { h[c.id] = old[c.id]; kept++ } else if (en[c.id]) { h[c.id] = en[c.id]; english++ } else todo.push([c.id, sid]);
}
let i = 0;
await Promise.all(Array.from({ length: 8 }, async () => {
  while (i < todo.length) {
    const [id, sid] = todo[i++];
    try {
      const r = await fetch(`https://images.scrydex.com/pokemon/${encodeURIComponent(sid)}/medium`, UA);
      const f = r.ok ? await print(Buffer.from(await r.arrayBuffer())) : null;
      if (f) h[id] = f; else none++;
    } catch (_) { errors++ }
  }
}));
h['dos-pokemon'] = await print(fs.readFileSync('icons/dos-pokemon.webp'));
for (const id in u) if (!h[id]) delete u[id];
const sorted = Object.fromEntries(Object.entries(h).sort(([x], [y]) => x < y ? -1 : 1));
fs.writeFileSync(OUT, JSON.stringify({ v: 1, h: sorted, u }).replace(/","/g, '",\n"') + '\n');
console.log(`${Object.keys(h).length} empreintes (${kept} gardées, ${english} reprises de l'anglais, ${none} sans image, ${errors} erreurs)`);
