# Fiabilité des prix (lot 1 du fil, règles validées par l'utilisateur le 9 déc. 2026, seuil de 0,50 € choisi le 14 déc.).
#   python3 tests/prix_t.py [--slow] [--selftest] [--only historique|hausses|version]
# Cause : des prix Cardmarket faux (0,43 € pour une carte à 150 €) étaient enregistrés tels quels dans l'historique, puis la
# variation sur 7 jours était calculée sur ce prix brut et l'écart en euros appliqué à « mon prix » (valeur affichée).
# historique : un prix suspect n'est jamais enregistré ; au plus un point par jour ; rien au-delà d'un an ; un vieux point
#              suspect déjà enregistré est ignoré (variation, vignette de la Wishlist)
# hausses    : Valeur → Hausses / Baisses : variation et écart calculés sur la valeur affichée (cas Groudon, Raikou-ex,
#              Élekable, Méga-Sarmuraï-ex) ; hausse au-delà de × 5 en 7 jours marquée « à vérifier » et classée après les autres ;
#              écart de moins de 0,50 € hors classement ; FR / EN
# version    : changer la version d'un exemplaire (normale → reverse) repart d'une série vide ; la synchro ne mélange pas
#              les séries de deux versions
import json, re, datetime
from commun import Suite, main, entry

ISR = 'Illustration spéciale rare'
def day(n): return (datetime.date.today() - datetime.timedelta(days=n)).isoformat()
TCP30 = {'normal': {'marketPrice': 30}}   # TCGplayer à 30 $ : un prix Cardmarket sous ~5,4 € est suspect

def coll():
    return [
        # Groudon : un 0,40 € faux il y a 10 jours, puis le vrai prix → +4 %, jamais +6 000 %
        entry(1, uid='groudon', cardId='sv04-111', name='Groudon', rarity='Rare', tcp=TCP30, price={'value': 25, 'updated': day(0)},
              hist=[{'d': day(10), 'v': 0.40}, {'d': day(9), 'v': 24}, {'d': day(0), 'v': 25}]),
        # Raikou-ex : mon prix calé (160 € pour 150 €), un 0,43 € faux enregistré il y a 8 jours
        entry(2, uid='raikou', cardId='sv01-136', name='Raikou-ex', rarity=ISR, price={'value': 155, 'updated': day(0)},
              myPrice={'v': 160, 'est': 150, 'src': 'ebay', 'd': day(20)},
              hist=[{'d': day(9), 'v': 150}, {'d': day(8), 'v': 0.43}, {'d': day(0), 'v': 155}]),
        # Élekable : mon prix fixe (20 €) alors que Cardmarket passe de 2 à 8 € → la valeur affichée ne bouge pas
        entry(3, uid='elekable', cardId='sv02-108', name='Élekable', rarity='Rare', price={'value': 8, 'updated': day(0)},
              myPrice={'v': 20, 'est': 0, 'src': 'other', 'd': day(20)},
              hist=[{'d': day(9), 'v': 2}, {'d': day(0), 'v': 8}]),
        # Méga-Sarmuraï-ex : 2 € → 15 € en une semaine (× 7,5) → « à vérifier », après les autres hausses
        entry(4, uid='sarmurai', cardId='sv05-118', name='Méga-Sarmuraï-ex', rarity='Rare', price={'value': 15, 'updated': day(0)},
              hist=[{'d': day(8), 'v': 2}, {'d': day(0), 'v': 15}]),
        # hausse ordinaire : 10 → 12 €
        entry(5, uid='normale', cardId='sv06-010', name='Carte normale', rarity='Rare', price={'value': 12, 'updated': day(0)},
              hist=[{'d': day(8), 'v': 10}, {'d': day(0), 'v': 12}]),
        # petite carte : +50 % mais 0,20 € d'écart → hors classement ; une autre à +0,60 € → classée
        entry(6, uid='petite', cardId='sv06-011', name='Petite carte', rarity='Commune', price={'value': 0.60, 'updated': day(0)},
              hist=[{'d': day(8), 'v': 0.40}, {'d': day(0), 'v': 0.60}]),
        entry(7, uid='seuil', cardId='sv06-012', name='Carte au seuil', rarity='Commune', price={'value': 2.60, 'updated': day(0)},
              hist=[{'d': day(8), 'v': 2}, {'d': day(0), 'v': 2.60}]),
        # baisse de 0,30 € → hors classement
        entry(8, uid='baisse', cardId='sv06-013', name='Petite baisse', rarity='Commune', price={'value': 1.70, 'updated': day(0)},
              hist=[{'d': day(8), 'v': 2}, {'d': day(0), 'v': 1.70}]),
        # Wishlist : premier point faux (0,43 €) → la vignette compare au premier vrai prix (150 €)
        entry(9, uid='souhait', cardId='sv07-136', name='Carte souhaitée', rarity=ISR, status='wish', price={'value': 140, 'updated': day(0)},
              hist=[{'d': day(30), 'v': 0.43}, {'d': day(20), 'v': 150}, {'d': day(0), 'v': 140}]),
    ]

def ev(pg, uid, k='move7'):
    return pg.evaluate(f"(e=>{k}(e))(collection.find(x=>x.uid==={json.dumps(uid)}))")

def historique(s):
    ctx, pg = s.page(coll=coll())
    # prix suspect du jour (Raikou à 0,43 € pour une Illustration spéciale rare) : pas enregistré
    h = pg.evaluate("(()=>{const e=collection.find(x=>x.uid==='raikou');e.price={value:0.43,updated:today()};const n=e.hist.length;"
                    "const last=e.hist[e.hist.length-1].v;pushHistory(e);return [n,e.hist.length,e.hist[e.hist.length-1].v,last]})()")
    s.check(h[1] == h[0] and h[2] == h[3], f'historique : un prix suspect (0,43 € pour une ISR) n\'est pas enregistré ({h})')
    # prix crédible : enregistré, un seul point par jour
    h = pg.evaluate("(()=>{const e=collection.find(x=>x.uid==='normale');e.price={value:13,updated:today()};pushHistory(e);"
                    "e.price={value:14,updated:today()};pushHistory(e);return e.hist.filter(x=>x.d===today()).map(x=>x.v)})()")
    s.check(h == [14], f'historique : un seul point par jour, le dernier prix du jour (lu : {h})')
    # rien au-delà d'un an
    old, keep = day(400), day(300)
    h = pg.evaluate(f"(()=>{{const e=collection.find(x=>x.uid==='seuil');e.hist=[{{d:'{old}',v:2}},{{d:'{keep}',v:2.2}},...e.hist];"
                    "pushHistory(e);return e.hist.map(x=>x.d)})()")
    s.check(old not in h and keep in h, f'historique : un point de plus d\'un an est retiré, un point de 300 jours gardé ({h})')
    # vieux point suspect déjà enregistré : ignoré
    m = ev(pg, 'groudon')
    s.check(bool(m) and abs(m['c'] - 25 / 24 * 100 + 100) < 0.01, f'historique : Groudon, le 0,40 € faux est ignoré → +4,17 % (lu : {m})')
    w = pg.evaluate("wishDeal(collection.find(x=>x.uid==='souhait'))")
    s.check(bool(w) and abs(w['pct'] - (140 / 150 - 1) * 100) < 0.01,
            f'historique : Wishlist, baisse comptée depuis le premier vrai prix (150 €) → −6,7 % (lu : {w})')
    s.errors(pg, 'historique'); ctx.close()

def hausses(s):
    for lang in ('fr', 'en'):
        ctx, pg = s.page(coll=coll(), settings={'lang': lang}, hash='evolution')
        where = f'hausses {lang}'
        m = ev(pg, 'raikou'); v = pg.evaluate("entryValue(collection.find(x=>x.uid==='raikou'))")
        v0 = round(150 * 160 / 150, 2)
        s.check(bool(m) and abs(m['d'] - (v - v0)) < 0.01 and abs(m['c'] - (v - v0) / v0 * 100) < 0.01,
                f'{where} : Raikou-ex, variation sur mon prix calé ({v0} → {v}), le 0,43 € ignoré (lu : {m})')
        m = ev(pg, 'elekable')
        s.check(m is not None and abs(m['c']) < 0.01 and abs(m['d']) < 0.01, f'{where} : Élekable, mon prix fixe → aucune variation (lu : {m})')
        m = ev(pg, 'sarmurai')
        s.check(bool(m) and m['chk'], f'{where} : Méga-Sarmuraï-ex × 7,5 en 7 jours → à vérifier (lu : {m})')
        m = ev(pg, 'normale')
        s.check(bool(m) and not m['chk'], f'{where} : hausse ordinaire pas marquée (lu : {m})')
        pg.wait_for_selector('.ev-row', timeout=20000)
        pg.evaluate("evoMore=true;render()"); pg.wait_for_timeout(300)
        rows = pg.evaluate("[...document.querySelectorAll('.ev-row[data-open]')].map(r=>[r.dataset.open,r.querySelector('.r').innerText])")
        ids = [r[0] for r in rows]
        s.check('sarmurai' in ids and ids.index('sarmurai') == len(ids) - 1,
                f'{where} : la hausse « à vérifier » est classée après les autres ({ids})')
        chk = pg.evaluate("t('ev_check')")
        lab = dict(rows)
        s.check(chk in lab.get('sarmurai', '') and not any(chk in x for k, x in rows if k != 'sarmurai'),
                f'{where} : « {chk} » affiché sur Méga-Sarmuraï-ex seulement ({rows})')
        s.check('elekable' not in ids, f'{where} : Élekable (mon prix fixe) absent des hausses ({ids})')
        s.check('petite' not in ids and 'seuil' in ids, f'{where} : écart de 0,20 € hors classement, 0,60 € classé ({ids})')
        s.check('groudon' in ids and 'raikou' in ids, f'{where} : Groudon et Raikou-ex classés ({ids})')
        txt = lab.get('raikou', ''); d = pg.evaluate(f"fmtEur({round(v - v0, 2)})")
        s.check(re.sub(r'\s', '', d) in re.sub(r'\s', '', txt), f'{where} : écart de Raikou-ex affiché {d} (lu : {txt!r})')
        pg.evaluate("evoMov='down';render()"); pg.wait_for_timeout(300)
        ids = pg.evaluate("[...document.querySelectorAll('.ev-row[data-open]')].map(r=>r.dataset.open)")
        s.check('baisse' not in ids, f'{where} : baisse de 0,30 € hors classement ({ids})')
        pg.evaluate("evoMov='up';evoMore=false;render()")
        s.errors(pg, where); ctx.close()

def version(s):
    ctx, pg = s.page(coll=coll())
    pg.evaluate("openEntry('normale')"); pg.wait_for_selector('#modalRoot .sh-cur [data-edit]', timeout=20000)
    pg.click('#modalRoot .sh-cur [data-edit]'); pg.wait_for_selector('#modalRoot [data-pick=variant][data-val=reverse]', timeout=20000)
    pg.click('#modalRoot [data-pick=variant][data-val=reverse]')
    pg.evaluate("document.querySelector('#modalRoot [data-pick=variant]').closest('form').requestSubmit()"); pg.wait_for_timeout(500)
    e = pg.evaluate("collection.find(x=>x.uid==='normale')")
    old = [h for h in e.get('hist') or [] if h['d'] != day(0)]
    s.check(e['variant'] == 'reverse' and not old, f'version : passage en reverse → série vide (lu : {e["variant"]}, {e.get("hist")})')
    pg.evaluate('closeModal()')
    r = pg.evaluate("""(()=>{const a={variant:'reverse',hist:[{d:'2026-12-10',v:5}],price:{value:5,updated:'2026-12-10'}},
      b={variant:'normal',hist:[{d:'2026-12-01',v:1}],price:{value:1,updated:'2026-12-12'}};const r=mergeEntry(a,b);
      const c=mergeEntry({...a,variant:'normal'},b);return [r.hist.length,r.price.value,c.hist.length]})()""")
    s.check(r[0] == 1 and r[1] == 5, f'version : la synchro ne mélange pas deux versions (points {r[0]}, prix {r[1]})')
    s.check(r[2] == 2, f'version : même version → les deux séries sont réunies ({r[2]} points)')
    s.errors(pg, 'version'); ctx.close()

def body(s, only):
    if only in (None, 'historique'): historique(s)
    if only in (None, 'hausses'): hausses(s)
    if only in (None, 'version'): version(s)

SABOTAGES = {
    'suspect-enregistre': {'js': [('if(!histOk(e,e.price?.value))return;', 'if(e.price?.value==null)return;')], 'only': 'historique'},
    'pas-d-un-an': {'js': [('e.hist=e.hist.filter(h=>h.d>=old);', '')], 'only': 'historique'},
    'vieux-suspect': {'js': [('const histClean=e=>(Array.isArray(e.hist)?e.hist:[]).filter(h=>h&&histOk(e,h.v));',
                              'const histClean=e=>(Array.isArray(e.hist)?e.hist:[]).filter(h=>h&&h.v>0);')], 'only': 'historique'},
    'prix-brut': {'js': [('const v0=e.myPrice?.v>0?myValue(e.myPrice,ref.v):ref.v;', 'const v0=ref.v*v/e.price.value;')], 'only': 'hausses'},
    'sans-x5': {'js': [('chk:v/v0>5', 'chk:false')], 'only': 'hausses'},
    'x5-en-tete': {'js': [('sort((a,b)=>a.chk-b.chk||b.c-a.c)', 'sort((a,b)=>b.c-a.c)')], 'only': 'hausses'},
    'sans-seuil': {'js': [('&&Math.abs(x.d)>=EVO_MIN_EUR', '')], 'only': 'hausses'},
    'serie-gardee': {'js': [('if(variantChanged){c.hist=[];', 'if(variantChanged){')], 'only': 'version'},
    'synchro-melangee': {'js': [('if(sameV&&b.hist?.length)', 'if(b.hist?.length)')], 'only': 'version'},
}

if __name__ == '__main__':
    main('Fiabilité des prix (prix_t)', body, SABOTAGES)
