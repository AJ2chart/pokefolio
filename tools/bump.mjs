// Next version everywhere in index.html: meta app-version, comment APP_VERSION = '…', and ?v= of the app's own files
// (styles.css, boot.js, i18n.js, icons.js and the code files js/*.js). Format AAAA.MM.JJ-NNN: today's date, number + 1. Never touches MIN_VERSION.
//   node tools/bump.mjs            (folder: the repository root; another folder can be given, used by tests/version_t.py)
// Stops with an error, changing nothing, if the versions are not all the same before, or not all the new one after.
import fs from 'fs';

const dir = process.argv[2] || '.', file = `${dir}/index.html`;
const FILES = ['styles.css', 'boot.js', 'i18n.js', 'icons.js', 'js/etat.js', 'js/prix.js', 'js/interface.js', 'js/compte.js', 'js/collection.js', 'js/scelle.js',
  'js/recherche.js', 'js/onepiece.js', 'js/cardgeom.js', 'js/scan.js', 'js/gradation.js', 'js/trouver.js', 'js/bord.js', 'js/fiche.js', 'js/vues.js', 'js/demarrage.js'];
const fail = msg => { console.error('ERREUR : ' + msg + '\nRien n’a été modifié.'); process.exit(1); };

// every place that must carry the version; returns the problems found for version v
export function problems(html, v) {
  const out = [];
  if (!html.includes(`<meta name="app-version" content="${v}">`)) out.push('meta app-version ≠ ' + v);
  if (!new RegExp(`APP_VERSION = '${v.replace(/\./g, '\\.')}'`).test(html)) out.push(`commentaire APP_VERSION ≠ '${v}'`);
  const named = [...html.matchAll(/(?:src|href)="([\w./-]+\.(?:js|css))(?:\?v=([^"]*))?"/g)];   // the app's own files named by the page
  for (const f of FILES) {
    const n = named.filter(m => m[1] === f);
    if (n.length !== 1) out.push(`${f} est nommé ${n.length} fois dans la page (attendu : 1)`);
    else if (n[0][2] !== v) out.push(`${f}?v=${n[0][2] ?? '(rien)'} ≠ ${v}`);
  }
  for (const m of named) if (!FILES.includes(m[1]) && m[1] !== 'sw.js') out.push(`fichier ${m[1]} inconnu de bump.mjs : l'ajouter à FILES`);
  return out;
}

if (process.argv[1] && import.meta.url.endsWith(process.argv[1].split('/').pop())) {
  let html; try { html = fs.readFileSync(file, 'utf8'); } catch (e) { fail(`${file} introuvable`); }
  const m = html.match(/<meta name="app-version" content="(\d{4}\.\d{2}\.\d{2})-(\d{3,})">/);
  if (!m) fail('meta app-version introuvable ou mal formée (attendu AAAA.MM.JJ-NNN)');
  const cur = `${m[1]}-${m[2]}`, before = problems(html, cur);
  if (before.length) fail(`version incohérente avant le changement (${cur}) :\n  - ` + before.join('\n  - '));
  const d = new Date(), date = `${d.getFullYear()}.${String(d.getMonth() + 1).padStart(2, '0')}.${String(d.getDate()).padStart(2, '0')}`;
  const next = `${date}-${String(+m[2] + 1).padStart(m[2].length, '0')}`;
  const changes = [];
  const rep = (a, b, label) => { const n = html.split(a).length - 1; if (n !== 1) fail(`« ${a} » trouvé ${n} fois (attendu : 1)`); html = html.replace(a, b); changes.push(label); };
  rep(`<meta name="app-version" content="${cur}">`, `<meta name="app-version" content="${next}">`, 'meta app-version');
  rep(`APP_VERSION = '${cur}'`, `APP_VERSION = '${next}'`, 'commentaire APP_VERSION');
  for (const f of FILES) rep(`${f}?v=${cur}`, `${f}?v=${next}`, `${f}?v=`);
  const after = problems(html, next);
  if (after.length) fail('version incohérente après le changement :\n  - ' + after.join('\n  - '));
  fs.writeFileSync(file, html);
  const mv = (html.match(/<meta name="app-min-version" content="([^"]+)">/) || [])[1];
  console.log(`Version ${cur} → ${next}\nModifié dans index.html : ${changes.join(', ')}\nMIN_VERSION inchangée : ${mv || '(absente)'}`);
}
