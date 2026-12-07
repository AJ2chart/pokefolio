# Recherche de cartes Pokémon (findCards, js/scan.js) avec un petit catalogue fabriqué (aucun réseau).
#   python3 tests/recherche_t.py [--slow] [--selftest] [--only cartes|ecran]
# cartes : findCards directement. Le nom de la carte se cherche par morceau (« lati » → Latias), le nom de l'extension
#          seulement par début de mot (« plat » → Platine, mais « lati » ne sort plus toute l'extension Platine : bug A2
#          du 7 déc.) ; nom + extension, numéro, fraction, réimpressions Collection Classique, recherche dans une
#          extension, nom alternatif, identifiant de l'extension, rien trouvé
# ecran  : la même chose dans l'onglet Ajouter (résultats affichés, « Aucun résultat » et compte dans les autres langues)
from commun import Suite, main

# Catalogue : mêmes champs que l'index de l'app (cartes id / s / l / n, extensions n / alt / o / off / tot)
DATA = r"""(()=>{const sets={
  'ex8':{n:'EX Deoxys',o:100,off:107,tot:108},
  'pl1':{n:'Platine',o:150,off:127,tot:133},
  'base1':{n:'Set de Base',o:1,off:102,tot:102},
  'sv01':{n:'Écarlate et Violet',alt:'Scarlet & Violet',o:190,off:198,tot:258},
  'sv03.5':{n:'151',o:200,off:165,tot:207},
  '30th-c':{n:'Collection Classique',o:300,off:30,tot:30}};
 const cards=[['ex8','008','Latias'],['ex8','009','Latios'],['ex8','001','Deoxys'],
  ['pl1','010','Nénupiot'],['pl1','001','Arceus'],['pl1','050','Latias GL'],
  ['base1','004','Dracaufeu'],['base1','058','Pikachu'],
  ['sv01','001','Pomdepik'],['sv03.5','006','Dracaufeu ex'],['sv03.5','004','Salamèche'],
  ['30th-c','014','Pikachu'],['30th-c','001','Dracaufeu']].map(([s,l,n])=>({id:s+'-'+l,s,l,n}));
 for(const k in sets)sets[k].id=k;
 return {v:INDEX_VER,ts:Date.now(),sets,cards}})()"""

CASES = [   # (recherche, extension choisie, cartes attendues exactement, ce qui est vérifié)
    ('lati', '', {'ex8-008', 'ex8-009', 'pl1-050'}, 'un morceau de nom ne sort que les cartes de ce nom, pas toute l’extension « Platine »'),
    ('lat', '', {'ex8-008', 'ex8-009', 'pl1-050'}, 'un début de nom ne sort pas l’extension dont un mot le contient au milieu'),
    ('gl', '', {'pl1-050'}, 'un morceau du milieu du nom de la carte'),
    ('plat', '', {'pl1-010', 'pl1-001', 'pl1-050'}, 'le début du nom de l’extension trouve toute l’extension'),
    ('platine', '', {'pl1-010', 'pl1-001', 'pl1-050'}, 'le nom entier de l’extension'),
    ('latias platine', '', {'pl1-050'}, 'nom + extension'),
    ('dracaufeu 151', '', {'sv03.5-006'}, 'nom + extension faite de chiffres'),
    ('violet', '', {'sv01-001'}, 'un mot du milieu du nom de l’extension (début de ce mot)'),
    ('scarlet', '', {'sv01-001'}, 'nom alternatif de l’extension'),
    ('ecarlate', '', {'sv01-001'}, 'sans accent'),
    ('sv03', '', {'sv03.5-006', 'sv03.5-004'}, 'identifiant de l’extension'),
    ('58/102', '', {'base1-058', '30th-c-014'}, 'fraction, avec la réimpression Collection Classique au numéro d’origine'),
    ('pikachu 58', '', {'base1-058'}, 'nom + numéro'),
    ('pikachu', '30th-c', {'30th-c-014'}, 'recherche dans une extension'),
    ('dracaufeu', '', {'base1-004', 'sv03.5-006', '30th-c-001'}, 'un nom présent dans plusieurs extensions'),
    ('zzz', '', set(), 'rien trouvé'),
]

def body(s, only):
    if only in (None, 'cartes'): cartes(s)
    if only in (None, 'ecran'): ecran(s)

def cartes(s):
    ctx, pg = s.page(412, 915, coll=[])
    pg.evaluate(f'window.__D={DATA}')
    for q, st, want, what in CASES:
        got = set(pg.evaluate('([q,st])=>findCards(__D,q,st).map(o=>o.c.id)', [q, st]))
        s.check(got == want, f'cartes | « {q} »{" dans " + st if st else ""} : {what} (attendu {sorted(want)}, obtenu {sorted(got)})')
    first = pg.evaluate("findCards(__D,'latias','')[0].c.id")
    s.check(first == 'ex8-008', f'cartes | « latias » : la carte à ce nom exact en tête ({first})')
    s.errors(pg, 'cartes')
    ctx.close()

def ecran(s):
    for vw, vh, lang in [(412, 915, 'fr'), (1366, 800, 'en')]:
        where = f'ecran {vw} {lang}'
        ctx, pg = s.page(vw, vh, settings={'lang': lang, 'cardLang': 'fr', 'game': 'pk'}, coll=[], hash='collection')
        pg.evaluate(f"idx.fr={DATA};idx.en={DATA};location.hash='#add'")
        pg.wait_for_selector('#sq', timeout=10000)
        def search(q):
            pg.fill('#sq', q); pg.press('#sq', 'Enter')
            pg.wait_for_timeout(500)
            return pg.evaluate("[...document.querySelectorAll('#sres .tile')].map(x=>x.dataset.id)")
        got = search('lati')
        s.check(set(got) == {'ex8-008', 'ex8-009', 'pl1-050'}, f'{where} | « lati » : seulement les Latias / Latios à l’écran ({got})')
        got = search('plat')
        s.check(set(got) == {'pl1-010', 'pl1-001', 'pl1-050'}, f'{where} | « plat » : l’extension Platine ({got})')
        got = search('dracaufeu 151')
        s.check(got == ['sv03.5-006'], f'{where} | « dracaufeu 151 » ({got})')
        got = search('zzz')
        txt = pg.evaluate("document.querySelector('#sres').textContent")
        s.check(not got and pg.evaluate("t('no_results')") in txt, f'{where} | « zzz » : « Aucun résultat »')
        pg.select_option('#sset', 'ex8', force=True); got = search('nenupiot')
        txt = pg.evaluate("document.querySelector('#sres').textContent")
        s.check(not got and 'Platine' in txt and pg.evaluate("t('no_results')") in txt, f'{where} | carte absente de l’extension choisie : « Aucun résultat » et l’extension où elle est')
        s.check('(1)' in pg.evaluate("[...document.querySelectorAll('#sres [data-nrl]')].map(b=>b.textContent).join(' ')"), f'{where} | « Aucun résultat » : compte dans l’autre langue')
        s.errors(pg, where)
        ctx.close()

SABOTAGES = {
    # l'ancienne recherche : chaque mot cherché n'importe où dans « nom de la carte + nom de l'extension »
    'extension-au-milieu': {'js': [("if(words.length&&!words.every(w=>c.k.includes(w)||c.w.some(x=>x.startsWith(w))))continue;",
                                    "if(words.length&&!words.every(w=>c.h.includes(w)))continue;")], 'only': 'cartes'},
    'nom-par-debut': {'js': [("words.every(w=>c.k.includes(w)||", "words.every(w=>c.k.startsWith(w)||")], 'only': 'cartes'},
    'sans-reimpression': {'js': [('if(fracs.length&&!setFilter&&out.length){', 'if(0){')], 'only': 'cartes'},
}

if __name__ == '__main__':
    main('Recherche de cartes (recherche_t)', body, SABOTAGES)
