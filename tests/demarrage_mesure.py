# Mesure du temps de démarrage (pas un test : sert à comparer deux versions, comme reco_mesure.py).
#   python3 tests/demarrage_mesure.py [--root DIR] [--n 15]
# L'app est ouverte n fois (collection de 60 cartes, hors ligne : les services extérieurs sont remplacés par des faux),
# processeur normal puis ralenti ×6 (téléphone modeste). Médiane de :
#   - « code prêt » : DOMContentLoaded, tous les scripts de la page téléchargés et exécutés ;
#   - « 1er écran » : premier affichage de la collection (la vignette de la 1re carte existe) ;
#   - « JS » : temps total passé à exécuter du JavaScript jusqu'au 1er écran (Chrome, Performance.getMetrics).
# L'écran de lancement n'est pas un repère : il reste exprès au moins 700 ms.
import os, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commun import ARGS, BASE, CHART_STUB, entry, tcgdex, card_pictures, ORIGIN, json
from playwright.sync_api import sync_playwright

N = int(ARGS[ARGS.index('--n') + 1]) if '--n' in ARGS else 15
COLL = [entry(i) for i in range(60)]
SEED = {'pf_tour': 1, 'pf_news': 99, 'pf_settings': {'lang': 'fr', 'lastRefresh': 9e12}, 'pf_collection': COLL}
RAW = ''.join(f'localStorage.setItem({json.dumps(k)},{json.dumps(json.dumps(v))});' for k, v in SEED.items())

def once(b, rate):
    ctx = b.new_context(viewport={'width': 412, 'height': 915}, is_mobile=True, has_touch=True, service_workers='block')
    pg = ctx.new_page()
    def router(route):
        u = route.request.url
        if u.startswith(ORIGIN): return route.continue_()
        if 'api.tcgdex.net' in u: return tcgdex(route)
        if 'assets.tcgdex.net' in u: return card_pictures(route)
        return route.abort()
    pg.route('**/*', router)
    cdp = ctx.new_cdp_session(pg); cdp.send('Performance.enable')
    if rate > 1: cdp.send('Emulation.setCPUThrottlingRate', {'rate': rate})
    pg.add_init_script(RAW + CHART_STUB)
    pg.goto(BASE + '#collection')
    pg.wait_for_function('document.querySelector(".tile")', timeout=60000)
    first = pg.evaluate('performance.now()')
    js = next(m['value'] for m in cdp.send('Performance.getMetrics')['metrics'] if m['name'] == 'ScriptDuration') * 1000
    dcl = pg.evaluate('(()=>{const n=performance.getEntriesByType("navigation")[0];return n.domContentLoadedEventEnd})()')
    errs = pg.evaluate("localStorage.getItem('pf_errlog')")
    ctx.close()
    return dcl, first, js, errs

with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    once(b, 1)   # premier passage jeté : caches de Chrome
    for rate in (1, 6):
        r = [once(b, rate) for _ in range(N)]
        med = lambda i: statistics.median(x[i] for x in r)
        bad = [x[3] for x in r if x[3] and x[3] != '[]']
        print(f'processeur ×{rate} ({N} ouvertures) : code prêt {med(0):6.0f} ms   1er écran {med(1):6.0f} ms   JS {med(2):6.0f} ms'
              + (f'   ⚠ journal d\'erreurs : {bad[0][:200]}' if bad else ''))
    b.close()
