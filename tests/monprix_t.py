# « Mon prix » calé sur le marché (v-159, retour de l'utilisateur du 3 déc. : Raikou-ex 136/103 à 29 673,75 €).
#   python3 tests/monprix_t.py [--slow] [--selftest] [--only valeur|fiche|saisie]
# Cause : la référence Cardmarket gardée à la saisie était un prix aberrant (0,43 € pour une carte vue à 160 €) ; l'écart
# (× 372) était ensuite appliqué au vrai prix (79,13 €). Désormais : écart suivi seulement s'il reste entre ×0,2 et ×5,
# sinon le prix tel que saisi ; une référence jugée suspecte par le détecteur n'est jamais gardée.
# valeur : valeur de l'exemplaire et vignette de Collection (cas de l'utilisateur, cas normal toujours calé, limites ×5 / ×0,2)
# fiche  : la fiche affiche le prix saisi sans « Calé sur le marché » quand l'écart est démesuré, et calé dans le cas normal
# saisie : prix saisi sur une carte au prix Cardmarket suspect → aucune référence ; prix crédible → référence gardée,
#          aussi quand « mon prix » est saisi avant d'ajouter la carte
import json, re
from commun import Suite, main, entry

ISR = 'Illustration spéciale rare'
COLL = [
    entry(1, uid='raikou', cardId='sv01-136', name='Raikou-ex', rarity=ISR, price={'value': 79.13, 'updated': '2026-12-03'},
          myPrice={'v': 160, 'est': 0.43, 'src': 'ebay', 'd': '2026-11-21'}),
    entry(2, uid='calee', cardId='sv01-108', name='Carte calée', rarity='Rare', price={'value': 44, 'updated': '2026-12-03'},
          myPrice={'v': 50, 'est': 40, 'src': 'ebay', 'd': '2026-11-20'}),
    entry(3, uid='x5', cardId='sv01-050', name='Carte x5', rarity='Rare', price={'value': 30, 'updated': '2026-12-03'},
          myPrice={'v': 100, 'est': 20, 'src': 'ebay', 'd': '2026-11-20'}),
    entry(4, uid='bas', cardId='sv01-051', name='Carte basse', rarity='Rare', price={'value': 10, 'updated': '2026-12-03'},
          myPrice={'v': 1, 'est': 20, 'src': 'ebay', 'd': '2026-11-20'}),
    entry(5, uid='suspecte', cardId='sv02-136', name='Carte suspecte', rarity=ISR, price={'value': 0.43, 'updated': '2026-12-03'}),
    entry(6, uid='credible', cardId='sv02-111', name='Carte crédible', rarity='Rare', price={'value': 12.5, 'updated': '2026-12-03'}),
]

def tcgdex(route):
    """Fake TCGdex: sv02-136 has an absurd Cardmarket price for its rarity (like Raikou-ex on 21 Nov), the others 12.5 €."""
    u = route.request.url
    m = re.search(r'/v2/(fr|en|ja)/cards/([^/?]+)$', u)
    if not m: return route.abort()
    cid = m.group(2); bad = cid == 'sv02-136'; v = 0.43 if bad else 12.5
    body = {'id': cid, 'localId': cid.split('-')[-1], 'name': 'Carte ' + cid, 'rarity': ISR if bad else 'Rare', 'illustrator': 'Test',
            'image': f'https://assets.tcgdex.net/fr/sv/{cid.split("-")[0]}/{cid.split("-")[-1]}',
            'set': {'id': cid.split('-')[0], 'name': 'Extension test', 'cardCount': {'official': 103, 'total': 140}},
            'variants': {'normal': True, 'reverse': False, 'holo': False},
            'pricing': {'cardmarket': {'trend': v, 'low': v, 'avg1': v, 'avg7': v, 'avg30': v, 'updated': '2026-12-03'}}}
    route.fulfill(status=200, content_type='application/json', body=json.dumps(body))

def valeur(s):
    ctx, pg = s.page(coll=COLL)
    val = lambda u: pg.evaluate(f"entryValue(collection.find(x=>x.uid==={json.dumps(u)}))")
    v = val('raikou'); s.check(v == 160, f'valeur : cas de l\'utilisateur (référence 0,43 €, Cardmarket 79,13 €) → le prix saisi, 160 € (lu : {v})')
    v = val('calee'); s.check(v == 55, f'valeur : écart normal toujours suivi (50 € saisi pour 40 €, Cardmarket 44 €) → 55 € (lu : {v})')
    v = val('x5'); s.check(v == 150, f'valeur : écart de ×5 encore suivi → 150 € (lu : {v})')
    v = val('bas'); s.check(v == 1, f'valeur : écart sous ×0,2 → le prix saisi, 1 € (lu : {v})')
    txt = pg.inner_text('#main'); norm = lambda x: re.sub(r'\s', '', x)
    good, bad = pg.evaluate('fmtEur(160)'), pg.evaluate('fmtEur(29673.75)')
    s.check(norm(good) in norm(txt) and norm(bad) not in norm(txt), f'valeur : vignette de Collection à {good}, jamais {bad}')
    s.errors(pg, 'valeur'); ctx.close()

def mkt(pg):   # fiche en onglets (brief fiche-onglets.md) : le prix est dans « Marché » (carte possédée)
    pg.wait_for_selector('#modalRoot .sh-hero', timeout=20000); pg.evaluate("document.querySelector('#modalRoot [data-tab=mkt]')?.click()")

def fiche(s):
    ctx, pg = s.page(coll=COLL, fakes={'api.tcgdex.net': tcgdex})
    cal = pg.evaluate("t('my_cal',{g:'§'}).split('§')[0]")
    for uid, want, calee in (('raikou', 160, False), ('calee', 15.63, True)):
        pg.evaluate(f"openEntry({json.dumps(uid)})"); mkt(pg); pg.wait_for_selector('.sh-price .sh-pval', timeout=20000)
        box = pg.inner_text('.sh-price'); exp = pg.evaluate(f'fmtEur({want})')
        s.check(exp in box, f'fiche {uid} : montant {exp} (lu : {box[:120]!r})')
        s.check((cal in box) == calee, f'fiche {uid} : « {cal.strip()} » ' + ('affiché' if calee else 'absent (écart démesuré)'))
        pg.evaluate('closeModal()'); pg.wait_for_timeout(300)
    s.errors(pg, 'fiche'); ctx.close()

def saisie(s):
    ctx, pg = s.page(coll=COLL, fakes={'api.tcgdex.net': tcgdex})
    def type_my(v):
        pg.click('#myEdit'); pg.fill('#myForm input[name=v]', str(v)); pg.click('#myForm button[type=submit]'); pg.wait_for_timeout(400)
    my = lambda u: pg.evaluate(f"(e=>e&&e.myPrice)(collection.find(x=>x.uid==={json.dumps(u)}))")
    pg.evaluate("openEntry('suspecte')"); mkt(pg); pg.wait_for_selector('#myEdit', timeout=20000); type_my(160)
    m = my('suspecte'); s.check(bool(m) and not (m.get('est') or 0) > 0, f'saisie : prix Cardmarket suspect (0,43 €) jamais gardé comme référence ({m})')
    v = pg.evaluate("entryValue(collection.find(x=>x.uid==='suspecte'))"); s.check(v == 160, f'saisie : valeur = prix saisi, 160 € (lu : {v})')
    pg.evaluate('closeModal()'); pg.wait_for_timeout(300)
    pg.evaluate("openEntry('credible')"); mkt(pg); pg.wait_for_selector('#myEdit', timeout=20000); type_my(15)
    m = my('credible'); s.check(bool(m) and (m.get('est') or 0) > 0, f'saisie : prix crédible gardé comme référence ({m})')
    pg.evaluate('closeModal()'); pg.wait_for_timeout(300)
    # « mon prix » typed before the card is added: the reference must follow the new copy
    n0 = pg.evaluate('collection.length')
    pg.evaluate("openCard('fr','sv03-077')"); mkt(pg); pg.wait_for_selector('#myEdit', timeout=20000); type_my(15)
    pg.click('#shCta'); pg.wait_for_timeout(500)
    e = pg.evaluate("collection.find(x=>x.cardId==='sv03-077')")
    s.check(pg.evaluate('collection.length') == n0 + 1 and bool(e), 'saisie avant ajout : la carte est ajoutée')
    m = (e or {}).get('myPrice') or {}
    s.check(m.get('v') == 15 and (m.get('est') or 0) > 0, f'saisie avant ajout : la référence suit l\'exemplaire ajouté ({m})')
    s.errors(pg, 'saisie'); ctx.close()

def body(s, only):
    if only in (None, 'valeur'): valeur(s)
    if only in (None, 'fiche'): fiche(s)
    if only in (None, 'saisie'): saisie(s)

SABOTAGES = {
    'ecart-sans-borne': {'js': [('const myCal=(mp,est)=>mp.est>0&&est>0&&mp.v/mp.est<=5&&mp.v/mp.est>=0.2;', 'const myCal=(mp,est)=>mp.est>0&&est>0;')], 'only': 'valeur'},
    'borne-haute': {'js': [('mp.v/mp.est<=5&&', '')], 'only': 'valeur'},
    'borne-basse': {'js': [('&&mp.v/mp.est>=0.2', '')], 'only': 'valeur'},
    'borne-stricte': {'js': [('mp.v/mp.est<=5', 'mp.v/mp.est<5')], 'only': 'valeur'},
    'fiche-calee': {'js': [('cal=myCal(my,p?.value)', 'cal=my.est>0&&p?.value>0')], 'only': 'fiche'},
    'reference-suspecte': {'js': [('const est=bad?0:p?.value||0', 'const est=p?.value||0')], 'only': 'saisie'},
    'reference-perdue': {'js': [('e.myPrice={v:st.pendingMy.v,est:st.pendingMy.est,', 'e.myPrice={v:st.pendingMy.v,')], 'only': 'saisie'},
}

if __name__ == '__main__':
    main('Mon prix calé sur le marché (monprix_t)', body, SABOTAGES)
