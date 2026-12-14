// Produits scellés, étape 0 (brief docs/briefs/scelle-pokemon-fr.md) : vérifie la source sans toucher à l'app.
// Télécharge les fichiers publics de Cardmarket (sans compte), compte le scellé Pokémon, relève les types,
// les champs, la langue, et mesure la taille du fichier réduit. Écrit seulement un rapport à l'écran.
// Usage : node tools/scelle-etape0.mjs [dossier]   (dossier : fichiers déjà téléchargés, sinon téléchargement)
import fs from 'fs';
import zlib from 'zlib';

const BASE = 'https://downloads.s3.cardmarket.com/productCatalog/';
const FILES = { list: 'productList/products_nonsingles_6.json', prices: 'priceGuide/price_guide_6.json' }; // 6 = Pokémon
const dir = process.argv[2];

async function load(rel) {
  const local = dir && `${dir}/${rel.split('/').pop()}`;
  if (local && fs.existsSync(local)) return fs.readFileSync(local);
  const r = await fetch(BASE + rel, { headers: { 'User-Agent': 'Gleamvault-scelle/0.1 (github.com/AJ2chart/pokefolio)' } });
  if (!r.ok) throw new Error(`${rel} : HTTP ${r.status}`);
  return Buffer.from(await r.arrayBuffer());
}
const ko = n => (n / 1024).toFixed(0) + ' Ko';

const rawList = await load(FILES.list), rawPrices = await load(FILES.prices);
const list = JSON.parse(rawList), guide = JSON.parse(rawPrices);
const prods = list.products, price = new Map(guide.priceGuides.map(p => [p.idProduct, p]));

console.log(`Catalogue des non-singles : ${prods.length} produits (créé le ${list.createdAt}), ${ko(rawList.length)}`);
console.log(`Guide des prix : ${guide.priceGuides.length} lignes, cartes comprises (créé le ${guide.createdAt}), ${ko(rawPrices.length)}`);
console.log('Champs du catalogue :', Object.keys(prods[0]).join(', '));
console.log('Champs du guide des prix :', Object.keys(guide.priceGuides[0]).join(', '));

const byCat = {};
for (const p of prods) byCat[p.categoryName] = (byCat[p.categoryName] || 0) + 1;
console.log('\nTypes de produits :');
for (const [c, n] of Object.entries(byCat).sort((a, b) => b[1] - a[1])) console.log(`  ${c} : ${n}`);

const withTrend = prods.filter(p => price.get(p.idProduct)?.trend).length;
console.log(`\nAvec un prix de tendance : ${withTrend} / ${prods.length}`);
console.log(`Extensions distinctes (idExpansion, sans nom dans la source) : ${new Set(prods.map(p => p.idExpansion)).size}`);

// Langue : un produit par langue, ou un seul produit toutes langues confondues ?
const lang = { FR: /\bFR\b|French|Fran[cç]ais/i, DE: /\bDE\b|German|Deutsch/i, JP: /\bJP\b|Japanese/i,
  'Chinois': /Chinese|\bCN\b/i, 'Coréen': /Korean|\bKR\b/i, 'ID/TH': /ID\/TH|Indonesian|Thai/i };
console.log('\nNoms qui citent une langue :');
for (const [k, re] of Object.entries(lang)) {
  const m = prods.filter(p => re.test(p.name));
  console.log(`  ${k} : ${m.length}${m.length ? ' (ex. ' + m.slice(0, 2).map(p => p.name).join(' ; ') + ')' : ''}`);
}

const ex = [/^Ascended Heroes Elite Trainer Box$/, /^Surging Sparks Booster Box$/, /^Prismatic Evolutions Surprise Box$/,
  /^Evolving Skies Booster Box$/, /^Base Set Booster Box$/, /^Mega Evolution Booster Box \(18 Boosters\)$/];
console.log('\nExemples (id, nom, type, ajouté le, tendance €) :');
for (const re of ex) for (const p of prods.filter(p => re.test(p.name)))
  console.log(`  ${p.idProduct} · ${p.name} · ${p.categoryName} · ${p.dateAdded.slice(0, 10)} · ${price.get(p.idProduct)?.trend ?? '—'}`);

// Fichier réduit : ce que l'app lirait (id, nom, type, extension, date, tendance)
const cats = Object.keys(byCat);
const small = { d: guide.createdAt.slice(0, 10), c: cats, p: prods.map(p => {
  const t = price.get(p.idProduct)?.trend;
  return [p.idProduct, p.name, cats.indexOf(p.categoryName), p.idExpansion, p.dateAdded.slice(0, 10), t ?? null];
}) };
const s = JSON.stringify(small);
console.log(`\nFichier réduit au scellé Pokémon : ${ko(s.length)} (${ko(zlib.gzipSync(s).length)} compressé pour le transfert)`);
