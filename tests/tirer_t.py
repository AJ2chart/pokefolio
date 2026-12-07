# « Tirer pour actualiser » dans l'onglet Ajouter (B1 du 7 déc.), écran tactile simulé, sans réseau réel.
#   python3 tests/tirer_t.py [--slow] [--selftest] [--only geste|garde]
# geste : Pokémon (liste inchangée en ligne → pas de nouveau téléchargement ; nouvelle extension → liste rechargée,
#         recherche en cours gardée), One Piece (nouvelle extension → rechargée), Magic (recherche affichée de nouveau),
#         jamais d'actualisation des prix, Collection toujours sur les prix
# garde : liste de résultats défilée, fenêtre ouverte, hors ligne (message), geste trop court
import json
from commun import Suite, main, tcgdex

PULL = r"""async(len)=>{const m=document.getElementById('main');
  const T=y=>new Touch({identifier:1,target:m,clientX:200,clientY:y});
  const ev=(k,y)=>m.dispatchEvent(new TouchEvent(k,{touches:k==='touchend'?[]:[T(y)],changedTouches:[T(y)],bubbles:true,cancelable:true}));
  ev('touchstart',120);for(let i=1;i<=10;i++){ev('touchmove',120+len*i/10);await new Promise(r=>setTimeout(r,16))}
  window.__ptrText=document.querySelector('#ptr .ptr-tx').textContent;ev('touchend',120+len)}"""
TOASTS = "window.__toasts=[];new MutationObserver(l=>l.forEach(r=>r.addedNodes.forEach(n=>n.classList&&n.classList.contains('toast')&&__toasts.push(n.firstChild.textContent)))).observe(document.body,{childList:true})"

def fakes(state):
    def tcg(route):
        u = route.request.url
        if u.endswith('/fr/sets') or u.endswith('/en/sets'):
            n = state.get('sets', 9)
            state['sets_calls'] = state.get('sets_calls', 0) + 1
            return route.fulfill(status=200, content_type='application/json', body=json.dumps(
                [{'id': f'sv0{i}', 'name': f'Extension numéro {i}', 'cardCount': {'official': 165, 'total': 200}} for i in range(1, n + 1)]))
        if u.endswith('/fr/cards'): state['cards_calls'] = state.get('cards_calls', 0) + 1
        return tcgdex(route)
    def op(route):
        u = route.request.url
        n = state.get('op_sets', 1)
        sets = [{'set_id': f'OP0{i}', 'set_name': f'Extension OP {i}'} for i in range(1, n + 1)]
        if '/allSets/' in u: body = sets
        elif '/allSetCards/' in u:
            state['op_cards_calls'] = state.get('op_cards_calls', 0) + 1
            body = [{'card_image_id': f'OP0{i}-001', 'card_name': f'Carte OP {i}', 'set_id': f'OP0{i}', 'set_name': f'Extension OP {i}',
                     'card_set_id': f'OP0{i}-001', 'rarity': 'L', 'market_price': 1} for i in range(1, n + 1)]
        elif '/allPromoCards/' in u: body = []
        else: return route.abort()
        route.fulfill(status=200, content_type='application/json', body=json.dumps(body))
    def mg(route):
        state['mg_calls'] = state.get('mg_calls', 0) + 1
        route.fulfill(status=200, content_type='application/json', body=json.dumps({'object': 'list', 'data': [], 'has_more': False, 'total_cards': 0}))
    return {'api.tcgdex.net': tcg, 'optcgapi.com': op, 'api.scryfall.com': mg}

def open_add(s, game, state, coll=None):
    ctx, pg = s.page(412, 915, settings={'lang': 'fr', 'cardLang': 'fr', 'game': game}, coll=coll if coll is not None else [], hash='add',
                     fakes=fakes(state))
    pg.evaluate(TOASTS)
    pg.wait_for_selector('#sq,#oq,#mq', timeout=15000); pg.wait_for_timeout(800)
    pg.evaluate("refreshPrices=async()=>{window.__prices=(window.__prices||0)+1};0")   # the prices must never be refreshed from Ajouter
    return ctx, pg

def pulled(pg, wait=900):
    pg.evaluate("window.__toasts=[]"); pg.evaluate(PULL, 220); pg.wait_for_timeout(wait)
    return pg.evaluate("window.__toasts")

def body(s, only):
    if only in (None, 'geste'): geste(s)
    if only in (None, 'garde'): garde(s)

def geste(s):
    T = None
    # ---- Pokémon ----
    st = {}
    ctx, pg = open_add(s, 'pk', st)
    T = lambda k: pg.evaluate('k=>t(k)', k)
    pg.fill('#sq', 'carte 1'); pg.press('#sq', 'Enter'); pg.wait_for_timeout(400)
    c0 = st.get('cards_calls', 0)
    toasts = pulled(pg)
    s.check(pg.evaluate('window.__ptrText') == T('ptr_release'), 'pk : le bandeau « Relâche pour actualiser » apparaît en tirant')
    s.check(T('ptr_add_ok') in toasts, f'pk : liste inchangée en ligne → « Liste des cartes à jour » ({toasts})')
    s.check(st.get('cards_calls', 0) == c0, 'pk : liste inchangée → la liste complète n’est pas retéléchargée')
    st['sets'] = 10
    toasts = pulled(pg, 1500)
    s.check(T('ptr_add_new') in toasts and st.get('cards_calls', 0) > c0, f'pk : nouvelle extension en ligne → liste rechargée ({toasts})')
    s.check(pg.evaluate("document.querySelector('#sq').value") == 'carte 1' and pg.evaluate("document.querySelectorAll('#sres .tile').length") > 0,
            'pk : la recherche en cours est gardée et affichée de nouveau')
    s.check(not pg.evaluate('window.__prices||0'), 'pk : aucun prix actualisé depuis Ajouter')
    s.errors(pg, 'geste pk')
    ctx.close()
    # ---- One Piece ----
    st = {}
    ctx, pg = open_add(s, 'op', st)
    c0 = st.get('op_cards_calls', 0)
    toasts = pulled(pg)
    s.check(T('ptr_add_ok') in toasts and st.get('op_cards_calls', 0) == c0, f'op : rien de nouveau → liste à jour, pas retéléchargée ({toasts})')
    st['op_sets'] = 2
    toasts = pulled(pg, 1500)
    s.check(T('ptr_add_new') in toasts and st.get('op_cards_calls', 0) > c0, f'op : nouvelle extension → liste rechargée ({toasts})')
    s.check(not pg.evaluate('window.__prices||0'), 'op : aucun prix actualisé')
    s.errors(pg, 'geste op')
    ctx.close()
    # ---- Magic ----
    st = {}
    ctx, pg = open_add(s, 'mg', st)
    toasts = pulled(pg)
    s.check(T('ptr_add_ok') in toasts and pg.locator('#mq').count() == 1, f'mg : la vue Ajouter est affichée de nouveau ({toasts})')
    s.check(not pg.evaluate('window.__prices||0'), 'mg : aucun prix actualisé')
    s.errors(pg, 'geste mg')
    ctx.close()
    # ---- Collection: still the prices ----
    from commun import entry
    st = {}
    ctx, pg = open_add(s, 'pk', st, coll=[entry(1), entry(2)])
    pg.evaluate("location.hash='#collection'"); pg.wait_for_timeout(600)
    pulled(pg)
    s.check(pg.evaluate('window.__prices||0') == 1, 'collection : le geste actualise toujours les prix')
    ctx.close()

def garde(s):
    st = {}
    ctx, pg = open_add(s, 'pk', st)
    T = lambda k: pg.evaluate('k=>t(k)', k)
    c0 = st.get('sets_calls', 0)
    # a long list scrolled down: pulling down only scrolls it back
    pg.evaluate("document.getElementById('sres').style.minHeight='4000px';document.getElementById('main').scrollTop=600")
    toasts = pulled(pg)
    s.check(not toasts and st.get('sets_calls', 0) == c0, f'garde : liste défilée → aucune actualisation ({toasts})')
    pg.evaluate("document.getElementById('main').scrollTop=0;document.getElementById('sres').style.minHeight=''")
    # a window open (scan, card…)
    pg.evaluate("openModal('<div class=\"mpad\"><h2>X</h2></div>','sm')")
    toasts = pulled(pg)
    s.check(not toasts and st.get('sets_calls', 0) == c0, f'garde : fenêtre ouverte → aucune actualisation ({toasts})')
    pg.evaluate("closeModal()"); pg.wait_for_timeout(300)
    # too short a pull
    pg.evaluate("window.__toasts=[]"); pg.evaluate(PULL, 60); pg.wait_for_timeout(700)
    s.check(not pg.evaluate("window.__toasts") and pg.evaluate('window.__ptrText') == T('ptr_pull_add'), 'garde : geste trop court → rien, texte « Tire pour actualiser la recherche »')
    # offline
    ctx.set_offline(True); pg.wait_for_timeout(200)
    toasts = pulled(pg)
    s.check(T('err_net') in toasts and st.get('sets_calls', 0) == c0, f'garde : hors ligne → message réseau ({toasts})')
    ctx.set_offline(False)
    s.errors(pg, 'garde')
    ctx.close()

SABOTAGES = {
    'pas-sur-ajouter': {'js': [("['collection','wishlist','evolution','add'].includes(view)", "['collection','wishlist','evolution'].includes(view)")], 'only': 'geste'},
    'toujours-retelecharge': {'js': [('if(!cur?.sig||idxSig(sets)!==cur.sig){', 'if(1){')], 'only': 'geste'},
    'prix-sur-ajouter': {'js': [("await(view==='add'?refreshAdd():refreshPrices())", 'await refreshPrices()')], 'only': 'geste'},
    'liste-defilee': {'js': [("||document.querySelector('.tour')||main.scrollTop>0", "||document.querySelector('.tour')")], 'only': 'garde'},
    'hors-ligne-muet': {'js': [("if(navigator.onLine===false){toast(t('err_net'));return}\n  const g=", "if(navigator.onLine===false){return}\n  const g=")], 'only': 'garde'},
}

if __name__ == '__main__':
    main('Tirer pour actualiser dans Ajouter (tirer_t)', body, SABOTAGES)
