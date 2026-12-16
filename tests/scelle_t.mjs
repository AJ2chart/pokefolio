// Tests du script des produits scellés (tools/scelle-pk.mjs) : sources fabriquées normales, vides, cassées, énormes.
// Lancer : node tests/scelle_t.mjs   (code de sortie 0 = tout est passé)
import assert from 'node:assert/strict';
import { build, LIMITS, TYPES } from '../tools/scelle-pk.mjs';

let failed = 0;
const test = (name, fn) => { try { fn(); console.log('OK   ' + name) } catch (e) { failed++; console.log('FAIL ' + name + '\n     ' + e.message) } };

// Catalogue fabriqué : N produits de chaque type gardé, plus des pièces et des lots qui doivent être écartés
const SETS_EN = [{ id: 'sv08.5', name: 'Prismatic Evolutions', logo: 'https://assets.tcgdex.net/en/sv/sv08.5/logo' }, { id: 'base2', name: 'Jungle', logo: 'https://evil.example/x/y/logo' }, { id: 'g1', name: 'Generations' }, { id: 'xy', name: 'XY' }];
const SETS_FR = [{ id: 'sv08.5', name: 'Évolutions Prismatiques', logo: 'https://assets.tcgdex.net/fr/sv/sv08.5/logo' }, { id: 'base2', name: 'Jungle' }, { id: 'g1', name: 'Générations' }];
const DATES = { 'sv08.5': '2025-01-17', base2: '1999-06-16', g1: '2016-02-22' };
function source(n = 1200) {
  const products = [], priceGuides = [];
  let id = 1;
  const add = (name, cat, exp, date, trend) => { products.push({ idProduct: id, name, idCategory: 1, categoryName: cat, idExpansion: exp, idMetacard: 0, dateAdded: date + ' 10:00:00' }); priceGuides.push({ idProduct: id, trend }); id++ };
  add('Prismatic Evolutions Elite Trainer Box', 'Pokémon Elite Trainer Boxes', 10, '2024-11-05', 144.814);
  add('Prismatic Evolutions Booster Bundle', 'Pokémon Box Set', 10, '2024-11-05', 49.9);
  add('Mystery Collection Box', 'Pokémon Box Set', 10, '2024-11-05', 0);                 // même extension, nom sans extension
  add('Jungle Booster Box', 'Pokémon Display', 11, '2007-01-01', 9000);
  add('Generations Start Decks: Pikachu', 'Pokémon Theme Decks', 12, '2025-07-01', 20);   // homonyme récent
  add('Generations Start Decks: Lugia', 'Pokémon Theme Decks', 12, '2025-07-01', 20);
  add('Jungle JP Booster Box', 'Pokémon Display', 13, '2019-01-01', 5000);               // édition japonaise
  add('Pikachu Coin', 'Pokémon Coins', 14, '2020-01-01', 3);                             // écarté
  add('Mixed Lot', 'Pokémon Lot', 14, '2020-01-01', 3);                                  // écarté
  const cats = Object.keys(TYPES);
  while (products.length < n) add('Generic Tin ' + id, cats[id % cats.length], 99, '2021-03-01', null);
  for (let i = 0; i < LIMITS.minPrices; i++) priceGuides.push({ idProduct: 1e6 + i, trend: 1 });
  return { list: { version: 1, createdAt: '2026-12-14T19:00:00+0100', products }, guide: { version: 1, createdAt: '2026-12-12T02:44:37+0100', priceGuides } };
}
const ok = r => { assert.equal(r.ok, true, r.why); return r.data };
const find = (d, name) => d.p.find(p => p[1] === name);

test('source normale : types gardés, pièces et lots écartés, prix arrondi au centime, date du prix', () => {
  const { list, guide } = source(), d = ok(build(list, guide, SETS_EN, SETS_FR, null, DATES));
  assert.equal(d.p.length, list.products.length - 2);
  assert.ok(!d.p.some(p => /Coin|Lot/.test(p[1])));
  assert.deepEqual(find(d, 'Prismatic Evolutions Elite Trainer Box'), [1, 'Prismatic Evolutions Elite Trainer Box', 'etb', 'sv08.5', '2024-11-05', 144.81]);
  assert.equal(find(d, 'Mystery Collection Box')[5], null, 'prix nul → null');
  assert.equal(d.d, '2026-12-12');
  for (const p of d.p) assert.ok(Object.values(TYPES).includes(p[2]));
});
test('extensions : nom FR, date de sortie, liaison par la majorité de l\'extension Cardmarket', () => {
  const { list, guide } = source(), d = ok(build(list, guide, SETS_EN, SETS_FR, null, DATES));
  assert.deepEqual(d.x['sv08.5'], ['Évolutions Prismatiques', 'Prismatic Evolutions', '2025-01-17', 'fr/sv/sv08.5', 'en/sv/sv08.5']);
  assert.deepEqual(d.x.base2.slice(3), ['', ''], 'logo absent ou hors de assets.tcgdex.net : ignoré');
  assert.equal(find(d, 'Mystery Collection Box')[3], 'sv08.5', 'produit de la même extension Cardmarket');
  assert.equal(find(d, 'Jungle Booster Box')[3], 'base2', 'ancien produit ajouté en 2007 : relié');
  assert.equal(find(d, 'Generic Tin 20')[3], '');
});
test('homonyme récent (ajouté en 2025, extension de 2016) et édition japonaise : non reliés', () => {
  const { list, guide } = source(), d = ok(build(list, guide, SETS_EN, SETS_FR, null, DATES));
  assert.equal(find(d, 'Generations Start Decks: Pikachu')[3], '');
  assert.equal(find(d, 'Jungle JP Booster Box')[3], '');
  assert.ok(!d.x.g1, 'extension non reliée absente du dictionnaire');
});
test('extension Cardmarket dont un seul produit cite une extension : aucun lien (règle de la majorité)', () => {
  const { list, guide } = source(); list.products.push({ idProduct: 6e5, name: 'Jungle Friends Tin', categoryName: 'Pokémon Tins', idExpansion: 99, dateAdded: '2021-03-01' });
  assert.equal(find(ok(build(list, guide, SETS_EN, SETS_FR, null, DATES)), 'Jungle Friends Tin')[3], '');
});
test('nom d\'extension trop court (« XY ») : jamais utilisé pour relier', () => {
  const { list, guide } = source(); list.products.push({ idProduct: 5e5, name: 'XY Trainer Kit', categoryName: 'Pokémon Trainer Kits', idExpansion: 77, dateAdded: '2021-01-01' });
  assert.equal(find(ok(build(list, guide, SETS_EN, SETS_FR, null, DATES)), 'XY Trainer Kit')[3], '');
});
test('TCGdex en panne : liens et extensions de la veille repris', () => {
  const { list, guide } = source(), prev = ok(build(list, guide, SETS_EN, SETS_FR, null, DATES));
  const d = ok(build(list, guide, null, null, prev));
  assert.deepEqual(d.x, prev.x); assert.equal(find(d, 'Jungle Booster Box')[3], 'base2');
});
test('date de sortie absente ce soir : celle de la veille est gardée', () => {
  const { list, guide } = source(), prev = ok(build(list, guide, SETS_EN, SETS_FR, null, DATES));
  assert.equal(ok(build(list, guide, SETS_EN, SETS_FR, prev, {})).x['sv08.5'][2], '2025-01-17');
});
test('sources vides ou cassées : rien n\'est publié (fichier précédent gardé)', () => {
  const { list, guide } = source();
  for (const [l, g, why] of [[null, guide, /catalogue/], [{ products: 'x' }, guide, /catalogue/], [list, {}, /guide/],
    [{ products: [] }, guide, /trop peu/], [list, { priceGuides: [] }, /trop court/]])
    assert.match(build(l, g, SETS_EN, SETS_FR, null).why || 'publié', why);
});
test('produits mal formés ignorés (id manquant, nom vide)', () => {
  const { list, guide } = source(); const n = ok(build(list, guide, SETS_EN, SETS_FR, null)).p.length;
  list.products.push({ name: 'Sans id', categoryName: 'Pokémon Booster' }, { idProduct: 9e5, name: '  ', categoryName: 'Pokémon Booster' }, null);
  assert.equal(ok(build(list, guide, SETS_EN, SETS_FR, null)).p.length, n);
});
test('chute brutale du nombre de produits (< 80 % de la veille) : fichier précédent gardé', () => {
  const big = source(2000), prev = ok(build(big.list, big.guide, SETS_EN, SETS_FR, null));
  const small = source(1500);
  assert.match(build(small.list, small.guide, SETS_EN, SETS_FR, prev).why, /chute/);
});
test('source énorme : fichier refusé au-delà de la taille maximale', () => {
  const { list, guide } = source(); for (const p of list.products) p.name += ' ' + 'x'.repeat(3000);
  assert.match(build(list, guide, SETS_EN, SETS_FR, null).why, /trop gros/);
});

console.log(failed ? `\n${failed} test(s) en échec` : '\nTout est passé');
process.exit(failed ? 1 : 0);
