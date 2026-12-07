# Liens eBay des cartes Pokémon (ebayUrl, js/interface.js), sans réseau : on lit la recherche envoyée à eBay.
#   python3 tests/liens_t.py [--slow] [--selftest] [--only ebay|fiche]
# ebay  : les réimpressions (Collection Classique 30 ans `30th-c`, Célébrations `cel25c`) portent le numéro de la carte
#         d'origine (Pikachu 58/102) : la recherche prend ce numéro et un mot de l'édition comme l'écrivent les vendeurs
#         (bug A3 du 7 déc. : rien n'était trouvé) ; carte normale et extension `30th` inchangées ; carte gradée
# fiche : les liens de la fiche d'une réimpression (ventes réussies et annonces) contiennent bien cette recherche
from urllib.parse import urlparse, parse_qs
from commun import Suite, main

def nkw(url):
    return parse_qs(urlparse(url).query).get('_nkw', [''])[0]

def body(s, only):
    if only in (None, 'ebay'): ebay(s)
    if only in (None, 'fiche'): fiche(s)

def ebay(s):
    for ui in ('fr', 'en'):
        ctx, pg = s.page(412, 915, settings={'lang': ui}, coll=[])
        U = lambda *a: pg.evaluate('a=>ebayUrl(...a)', list(a))
        host = 'www.ebay.fr' if ui == 'fr' else 'www.ebay.com'
        # Collection Classique 30 ans : n° 014 de l'app = Pikachu 58/102 sur la carte
        q = nkw(U('Pikachu', '014/030', 'Collection Classique', '', 'fr', '30th-c'))
        s.check(' 58 ' in f' {q} ' and '014' not in q, f'{ui} | 30th-c fr : numéro d’origine 58, pas celui de l’app ({q})')
        s.check('30e' in q and '30 ans' in q, f'{ui} | 30th-c fr : mots de l’édition en français ({q})')
        s.check('-english' in q and q.startswith('Pikachu'), f'{ui} | 30th-c fr : langue de la carte toujours filtrée ({q})')
        q = nkw(U('Pikachu', '014/030', 'Classic Collection', '', 'en', '30th-c'))
        s.check(' 58 ' in f' {q} ' and '30th' in q and '014' not in q, f'{ui} | 30th-c en : 58 + « 30th » ({q})')
        q = nkw(U('Lugia', '029/030', 'Classic Collection', '', 'en', '30th-c'))
        s.check(' 149 ' in f' {q} ', f'{ui} | 30th-c : Lugia 149 ({q})')
        q = nkw(U('Mewtwo', '022/030', 'Classic Collection', '', 'en', '30th-c'))
        s.check(' 106 ' in f' {q} ' and '106p' not in q, f'{ui} | 30th-c : numéro à lettre (106p) → chiffres seuls ({q})')
        # Célébrations Collection Classique : TCGdex numérote « 4_A », la carte porte 4/102
        q = nkw(U('Dracaufeu', '4_A', 'Célébrations', '', 'fr', 'cel25c'))
        s.check(' 4 ' in f' {q} ' and '_A' not in q and 'célébrations' in q.lower(), f'{ui} | cel25c fr : 4 + « célébrations » ({q})')
        q = nkw(U('Venusaur', '15_A1', 'Celebrations', '', 'en', 'cel25c'))
        s.check(' 15 ' in f' {q} ' and '_A' not in q and 'celebrations' in q.lower(), f'{ui} | cel25c en : 15 + « celebrations » ({q})')
        # carte normale et extension 30 ans : inchangées (le numéro de l'app est celui de la carte)
        q = nkw(U('Dracaufeu ex', '006/165', '151', '', 'fr', 'sv03.5'))
        s.check(q.startswith('Dracaufeu ex 006/165 -english') and '30' not in q, f'{ui} | carte normale inchangée ({q})')
        q = nkw(U('Pikachu', '100/210', '30th', '', 'en', '30th'))
        s.check(q.startswith('Pikachu 100/210 -francais') and '30th' not in q, f'{ui} | extension 30th : son propre numéro, inchangée ({q})')
        q = nkw(U('Pikachu', '014/030', 'Collection Classique', 'PSA 10', 'fr', '30th-c'))
        s.check('PSA 10' in q and '-psa' not in q and ' 58 ' in f' {q} ', f'{ui} | 30th-c gradée : note gardée, numéro d’origine ({q})')
        u = U('Pikachu', '014/030', 'Collection Classique', '', 'fr', '30th-c')
        s.check(urlparse(u).netloc == host and 'LH_Sold=1' in u and '_sacat=183454' in u, f'{ui} | 30th-c : même site eBay, catégorie et ventes réussies ({u[:90]})')
        s.check('_sop=15' in U('Pikachu', '014/030', 'x', '', 'fr', '30th-c', False), f'{ui} | 30th-c : lien « acheter » (annonces les moins chères)')
        s.errors(pg, f'ebay {ui}')
        ctx.close()

def fiche(s):
    # fiche d'une réimpression ouverte depuis la recherche (fausse réponse TCGdex)
    def tcg(route):
        import json
        route.fulfill(status=200, content_type='application/json', body=json.dumps({
            'id': '30th-c-014', 'localId': '014', 'name': 'Pikachu', 'rarity': 'Rare', 'illustrator': 'x',
            'set': {'id': '30th-c', 'name': 'Collection Classique', 'cardCount': {'official': 30, 'total': 30}},
            'variants': {'normal': True}, 'pricing': {}}))
    ctx, pg = s.page(412, 915, settings={'lang': 'fr', 'cardLang': 'fr'}, coll=[], fakes={'api.tcgdex.net': tcg})
    pg.evaluate("openCard('fr','30th-c-014')")
    pg.wait_for_selector('a[href*="ebay"]', timeout=15000)
    links = pg.evaluate("[...document.querySelectorAll('#modalRoot a[href*=\"ebay\"]')].map(a=>a.href)")
    qs = [nkw(u) for u in links]
    s.check(bool(qs) and all(' 58 ' in f' {q} ' and '30e' in q for q in qs), f'fiche 30th-c : tous les liens eBay cherchent « 58 » + édition ({qs})')
    s.errors(pg, 'fiche', journal=False)
    ctx.close()

SABOTAGES = {
    'numero-app': {'js': [('if(rn){num=rn;ed=', 'if(rn){ed=')], 'only': 'ebay'},
    'sans-edition': {'js': [('[name,num,ed,grade,L,X]', '[name,num,grade,L,X]')], 'only': 'ebay'},
    'cel25c-oublie': {'js': [("if(/^cel25c/.test(setId||'')){", 'if(0){')], 'only': 'ebay'},
}

if __name__ == '__main__':
    main('Liens eBay (liens_t)', body, SABOTAGES)
