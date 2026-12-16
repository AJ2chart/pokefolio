// Produits scellés Pokémon (brief docs/briefs/scelle-pokemon-fr.md, étape 1a) : écrit data/scelle-pk.json
// à partir des fichiers publics de Cardmarket (catalogue des non-singles + guide des prix, sans compte) et des
// extensions de TCGdex (nom FR / EN, date de sortie, logo). Lancé chaque nuit par .github/workflows/scelle.yml.
// Jamais de fichier vide ou cassé : si une source est en panne ou douteuse, le fichier précédent est gardé tel quel.
// Usage : node tools/scelle-pk.mjs        (sortie : data/scelle-pk.json, écrit seulement s'il a changé)
import fs from 'fs';

export const OUT = 'data/scelle-pk.json';
const CM = 'https://downloads.s3.cardmarket.com/productCatalog/';
const TCGDEX = 'https://api.tcgdex.net/v2/';
// Types gardés (catégorie Cardmarket → code court lu par l'app) ; pièces (Coins) et lots écartés (décision du 14 déc.)
export const TYPES = { 'Pokémon Booster': 'booster', 'Pokémon Display': 'display', 'Pokémon Elite Trainer Boxes': 'etb',
  'Pokémon Box Set': 'coffret', 'Pokémon Tins': 'tin', 'Pokémon Blisters': 'blister', 'Pokémon Theme Decks': 'deck',
  'Pokémon Trainer Kits': 'kit', 'PCG Set': 'coffret' };
export const LIMITS = { minProducts: 1000, minPrices: 10000, maxBytes: 3e6, minKeep: 0.8 };

// Produits d'une édition asiatique : jamais reliés à une extension FR / EN (même nom, autre contenu)
const ASIA = /\b(JP|Japanese|Chinese|CN|Korean|KR|Indonesian|ID\/TH|Thai)\b/i;
const norm = s => String(s).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase()
  .replace(/[^a-z0-9]+/g, ' ').trim();
// logo d'extension TCGdex → chemin court, seulement sur assets.tcgdex.net (toute autre adresse est ignorée)
export const logoPath = u => { const m = /^https:\/\/assets\.tcgdex\.net\/((?:fr|en)\/\w[\w.-]*\/\w[\w.-]*)\/logo$/.exec(String(u || '')); return m ? m[1] : '' };
const rnd = v => typeof v === 'number' && isFinite(v) && v > 0 ? Math.round(v * 100) / 100 : null;

// Extension TCGdex d'un nom de produit : le plus long nom d'extension par lequel il commence (« EX » et « Pokémon Card » ignorés)
function setOfName(name, sets) {
  const n = norm(name).replace(/^(ex|pokemon card|pokemon tcg) /, '');
  for (const [k, id] of sets) if (n === k || n.startsWith(k + ' ')) return id;
  return null;
}

// Construit le fichier, ou dit pourquoi il ne faut pas le publier. Fonction pure (testée par tests/scelle_t.mjs).
// list, guide : fichiers Cardmarket lus ; setsEn, setsFr : listes TCGdex ou null si TCGdex est en panne ; prev : fichier précédent ou null ;
// dates : { id d'extension TCGdex: date de sortie } (facultatif ; sans elle, la date de la veille est reprise)
export function build(list, guide, setsEn, setsFr, prev, dates = {}) {
  if (!list || !Array.isArray(list.products)) return { ok: false, why: 'catalogue illisible' };
  if (!guide || !Array.isArray(guide.priceGuides)) return { ok: false, why: 'guide des prix illisible' };
  if (guide.priceGuides.length < LIMITS.minPrices) return { ok: false, why: `guide des prix trop court (${guide.priceGuides.length})` };
  const price = new Map();
  for (const g of guide.priceGuides) if (g && Number.isInteger(g.idProduct)) price.set(g.idProduct, g);
  const prods = list.products.filter(p => p && Number.isInteger(p.idProduct) && p.idProduct > 0 && typeof p.name === 'string'
    && p.name.trim() && TYPES[p.categoryName]);
  if (prods.length < LIMITS.minProducts) return { ok: false, why: `trop peu de produits scellés (${prods.length})` };
  if (prev?.p?.length && prods.length < prev.p.length * LIMITS.minKeep)
    return { ok: false, why: `chute du nombre de produits (${prev.p.length} → ${prods.length})` };

  // Extensions : liées par le nom, à l'échelle d'une extension Cardmarket (la majorité de ses produits doit pointer la même)
  let link = {}, sets = {};
  if (Array.isArray(setsEn) && setsEn.length && Array.isArray(setsFr)) {
    const fr = new Map(setsFr.map(s => [s.id, s.name])), frLogo = new Map(setsFr.map(s => [s.id, s.logo]));
    const keys = setsEn.filter(s => s?.id && s.name && norm(s.name).length > 3).map(s => [norm(s.name), s.id])
      .sort((a, b) => b[0].length - a[0].length);
    const byExp = new Map();
    for (const p of prods) { const a = byExp.get(p.idExpansion) || []; a.push(ASIA.test(p.name) ? null : setOfName(p.name, keys)); byExp.set(p.idExpansion, a) }
    for (const [exp, ids] of byExp) {
      const c = {}; for (const id of ids) if (id) c[id] = (c[id] || 0) + 1;
      const top = Object.entries(c).sort((a, b) => b[1] - a[1])[0];
      if (top && top[1] >= ids.length / 2) link[exp] = top[0];
    }
    const day = id => { const v = dates[id] || prev?.x?.[id]?.[2] || ''; return /^\d{4}-\d\d-\d\d$/.test(v) ? v : '' };
    // produit ajouté depuis 2023 et plus de 5 ans après la sortie : homonyme (« Generations Start Decks » 2025 ≠ Generations 2016) ;
    // avant 2023, Cardmarket a ajouté en masse les anciens produits (2015-2022) : la date d'ajout n'y dit rien
    const late = (p, id) => { const r = day(id), a = String(p.dateAdded || ''); return r && a >= '2023' && Date.parse(a) - Date.parse(r) > 5 * 365.25 * 864e5 };
    for (const [exp, id] of Object.entries(link)) {
      const ps = prods.filter(p => String(p.idExpansion) === exp);
      if (ps.filter(p => late(p, id)).length > ps.length / 2) delete link[exp];
    }
    // extension : [nom FR, nom EN, date de sortie, logo FR, logo EN] ; logo = chemin TCGdex « fr/sv/sv08.5 » (l'app ajoute /logo.webp), '' sinon
    for (const s of setsEn) if (Object.values(link).includes(s.id)) sets[s.id] = [fr.get(s.id) || s.name, s.name, day(s.id), logoPath(frLogo.get(s.id)), logoPath(s.logo)];
  } else if (prev?.e && prev?.x) { link = prev.e; sets = prev.x }   // TCGdex en panne : liens de la veille

  const d = String(guide.createdAt || '').slice(0, 10);
  const out = { v: 1, d: /^\d{4}-\d\d-\d\d$/.test(d) ? d : '', e: link, x: sets,
    // un produit : [id Cardmarket, nom, type, extension TCGdex ou '', date d'ajout sur Cardmarket, prix de tendance ou null]
    p: prods.sort((a, b) => a.idProduct - b.idProduct).map(p => [p.idProduct, p.name.trim(), TYPES[p.categoryName],
      link[p.idExpansion] || '', String(p.dateAdded || '').slice(0, 10), rnd(price.get(p.idProduct)?.trend)]) };
  const text = JSON.stringify(out);
  if (text.length > LIMITS.maxBytes) return { ok: false, why: `fichier trop gros (${text.length} octets)` };
  return { ok: true, data: out, text };
}

async function getJSON(u) {
  for (let i = 0; ; i++) {
    try {
      const r = await fetch(u, { headers: { 'User-Agent': 'Gleamvault-scelle/1.0 (github.com/AJ2chart/pokefolio)', Accept: 'application/json' } });
      if (!r.ok) throw new Error('HTTP ' + r.status); return await r.json();
    } catch (e) { if (i >= 2) throw e; await new Promise(r => setTimeout(r, 2000 * (i + 1))) }
  }
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const prev = fs.existsSync(OUT) ? (() => { try { return JSON.parse(fs.readFileSync(OUT, 'utf8')) } catch { return null } })() : null;
  let list, guide, en = null, fr = null;
  try { [list, guide] = await Promise.all([getJSON(CM + 'productList/products_nonsingles_6.json'), getJSON(CM + 'priceGuide/price_guide_6.json')]) }
  catch (e) { console.log('Cardmarket injoignable, fichier précédent gardé : ' + e.message); process.exit(0) }
  try { [en, fr] = await Promise.all([getJSON(TCGDEX + 'en/sets'), getJSON(TCGDEX + 'fr/sets')]) }
  catch (e) { console.log('TCGdex injoignable, extensions de la veille reprises : ' + e.message) }
  let r = build(list, guide, en, fr, prev);
  if (r.ok && en) {   // dates de sortie des extensions reliées (une requête par extension ; une panne garde la date de la veille)
    const dates = {};
    for (const id of Object.keys(r.data.x)) { try { dates[id] = (await getJSON(TCGDEX + 'en/sets/' + encodeURIComponent(id))).releaseDate } catch {} }
    r = build(list, guide, en, fr, prev, dates);
  }
  if (!r.ok) { console.log('Fichier précédent gardé : ' + r.why); process.exit(0) }
  const linked = r.data.p.filter(p => p[3]).length;
  console.log(`${r.data.p.length} produits, ${linked} reliés à ${Object.keys(r.data.x).length} extensions, prix du ${r.data.d}, ${r.text.length} octets`);
  if (prev && JSON.stringify(prev) === r.text) { console.log('Aucun changement.'); process.exit(0) }
  fs.mkdirSync('data', { recursive: true }); fs.writeFileSync(OUT, r.text); console.log('Écrit : ' + OUT);
}
