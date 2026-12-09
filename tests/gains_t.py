# « Gains rapides » (tâches 7 à 10 du 30 nov. 2026), une partie par tâche.
#   python3 tests/gains_t.py [--slow] [--selftest] [--only prix]
# prix : « Prix du jour · 9 h 12 » / « Prix d'hier » / « Prix du 27 nov. » / jamais actualisé, sous la valeur (encart de Collection,
#        héros de Valeur, et en Mode Safe), en FR / EN ; au-delà de 48 h couleur d'alerte et un toucher actualise (hors ligne :
#        message existant) ; seule une actualisation qui a rapporté au moins un prix compte ; 320 px sans débordement.
# graph: Valeur avec 0 / 1 / 2 points ou moins de 3 jours → « Le graphique se remplit jour après jour… » sans variation ;
#        période plus longue que l'historique → « Depuis le 26 nov. : » ; Historique de la fiche avec 0 / 1 / 2 relevés ; Mode Safe.
# info : pastilles « i » de Valeur (valeur estimée, coût d'achat) : ouverture / fermeture, une seule ouverte, nom du bouton,
#        zone de toucher ≥ 24 px, explication de 3 lignes max sans montant, 320 / 412 / 1366 × sombre / clair × FR / EN.
# scan : aide en images après un scan raté (4 pictogrammes SVG intégrés, ✓ / ✗, « Reprendre une photo » inchangé) pour les
#        3 jeux × 320 / 412 / 1366 × sombre / clair × FR / EN ; aide affichée une seule fois au premier scan (drapeau pf_scanhelp,
#        retrouvé depuis IndexedDB), puis l'appareil photo du bon jeu s'ouvre.
# extreme: données extrêmes sur les zones nouvelles (5 000 cartes, montants énormes, noms très longs, 5 000 jours d'historique,
#        1 seule carte) en 320 / 412 / 1366 × sombre / clair × FR / EN × Mode Safe : ni débordement (blocs et textes), ni texte
#        cassé (clé brute, undefined, NaN, « 1 cartes »), ni erreur de script.
import time, datetime
from commun import Suite, main, entry

OFFLINE = "Object.defineProperty(Navigator.prototype,'onLine',{get:()=>false,configurable:true});"
TXT = "s=>{const e=document.querySelector(s);return e?e.textContent.replace(/\\s+/g,' ').trim():null}"
# the page never scrolls sideways, and nothing leaves the summary / the hero / the Safe screen (the top-cards strip of
# Valeur scrolls sideways on purpose, so it is not looked at)
SIDE = """()=>{const se=document.scrollingElement,vis=e=>{const q=e.getBoundingClientRect();return q.width>0&&q.height>0};
  return se.scrollWidth>innerWidth+1||[...document.querySelectorAll('.sumbar, .sumbar *, .ev-hero, .ev-hero *, .empty, .empty *, .ev-nochart, .ev-perchg')]
    .some(e=>vis(e)&&(e.getBoundingClientRect().right>innerWidth+1||e.getBoundingClientRect().left<-1))}"""

def body(s, only):
    if only in (None, 'prix'): prix(s)
    if only in (None, 'graph'): graph(s)
    if only in (None, 'info'): info(s)
    if only in (None, 'scan'): scan(s)
    if only in (None, 'extreme'): extreme(s)

def ms(dt): return int(dt.timestamp() * 1000)

def prix(s):
    now = datetime.datetime.now()
    cases = {   # name: (pricesAt, offline)
        'today': (ms(now - datetime.timedelta(seconds=5)), False),
        'yesterday': (ms(datetime.datetime.combine(now.date() - datetime.timedelta(days=1), datetime.time(12, 0))), False),
        'old': (ms(now - datetime.timedelta(days=10)), True),
        'never': (0, True),
    }
    coll = [entry(1), entry(2), entry(3)]
    for lang in ('fr', 'en'):
        T = None
        for name, (ts, off) in cases.items():
            where = f'prix {lang} {name}'
            st = {'lang': lang, 'pricesAt': ts}
            if name == 'never': st['lastRefresh'] = 0   # never refreshed (offline: no automatic refresh either)
            ctx, pg = s.page(412, 915, settings=st, coll=coll, init=OFFLINE if off else '')
            T = lambda k, **p: pg.evaluate('([k,p])=>t(k,p)', [k, p])
            if name == 'today':
                d = datetime.datetime.fromtimestamp(ts / 1000)
                want = T('pa_today', h=f'{d.hour} h {d.minute:02}' if lang == 'fr' else f'{d.hour:02}:{d.minute:02}')
            elif name == 'yesterday': want = T('pa_yday')
            elif name == 'old':
                dd = pg.evaluate("([ts,l])=>{const d=new Date(ts);return d.toLocaleDateString(l==='fr'?'fr-FR':'en-GB',"
                                 "{day:'numeric',month:'short',...(d.getFullYear()!==new Date().getFullYear()?{year:'numeric'}:{})})}", [ts, lang])
                want = T('pa_date', d=dd)
            else: want = T('pa_never')
            old = name in ('old', 'never')
            got = pg.evaluate(TXT, '.sumbar .p-age')
            s.check(got is not None and got.replace(' ↻', '') == want, f'{where} | Collection: « {want} » sous la valeur (lu : {got})')
            s.check(pg.evaluate("!!document.querySelector('.sumbar .p-age.old')") == old, f'{where} | Collection: alerte {"oui" if old else "non"}')
            if old:
                info = pg.evaluate("""()=>{const b=document.querySelector('.sumbar .p-age.old'),r=b.getBoundingClientRect(),c=getComputedStyle(b).color;
                  return {role:b.getAttribute('role'),name:b.getAttribute('aria-label')||'',h:r.height,w:r.width,c}}""")
                s.check(info['role'] == 'button' and want in info['name'] and T('refresh') in info['name'],
                        f'{where} | Collection: bouton nommé « {info["name"]} »')
                s.check(info['h'] >= 24 and info['w'] >= 24, f'{where} | Collection: zone de toucher ≥ 24 px ({info["w"]:.0f}×{info["h"]:.0f})')
                s.check(info['c'] != pg.evaluate("getComputedStyle(document.querySelector('.sb-lab')).color"), f'{where} | Collection: couleur d\'alerte ({info["c"]})')
                pg.click('.sumbar .p-age.old'); pg.wait_for_timeout(150)
                s.check(pg.evaluate('location.hash') == '#collection', f'{where} | Collection: le toucher n\'ouvre pas Valeur ({pg.evaluate("location.hash")})')
                s.check(pg.evaluate(TXT, '.toast') == T('offline_refresh'), f'{where} | Collection: hors ligne, message existant ({pg.evaluate(TXT, ".toast")})')
            # Valeur
            pg.evaluate("location.hash='#evolution'"); pg.wait_for_selector('.ev-hero')
            got = pg.evaluate(TXT, '.ev-hero .p-age')
            s.check(got is not None and got.replace(' ↻', '') == want, f'{where} | Valeur: « {want} » sous la valeur (lu : {got})')
            s.check(pg.evaluate("(()=>{const b=document.querySelector('.ev-big'),a=document.querySelector('.ev-hero .p-age');"
                                "return !!(b&&a)&&a.getBoundingClientRect().top>=b.getBoundingClientRect().bottom-1})()"), f'{where} | Valeur: placé sous le montant')
            if old:
                s.check(pg.evaluate("document.querySelector('.ev-hero .p-age.old')?.tagName") == 'BUTTON', f'{where} | Valeur: un vrai bouton')
                pg.evaluate("document.querySelectorAll('.toast').forEach(x=>x.remove())")
                pg.click('.ev-hero .p-age.old'); pg.wait_for_timeout(150)
                s.check(pg.evaluate(TXT, '.toast') == T('offline_refresh'), f'{where} | Valeur: hors ligne, message existant')
            s.errors(pg, where)
            ctx.close()

        # Mode Safe: the date is not an amount, it stays visible (Collection banner and Valeur screen)
        where = f'prix {lang} Mode Safe'
        ctx, pg = s.page(412, 915, settings={'lang': lang, 'hidePrices': True, 'pricesAt': ms(now - datetime.timedelta(days=4))}, coll=coll, init=OFFLINE)
        s.check(pg.evaluate(TXT, '.sumbar.safe .p-age.old') is not None, f'{where} | Collection: date visible dans le bandeau 🛡')
        pg.evaluate("location.hash='#evolution'"); pg.wait_for_selector('#safeOff')
        s.check(pg.evaluate(TXT, '.ev-safe-age .p-age.old') is not None, f'{where} | Valeur: date visible sur l\'écran Safe')
        s.check(not pg.evaluate("/\\d+[,.]\\d\\d\\s?€|€\\s?\\d/.test(document.getElementById('main').textContent)"), f'{where} | aucun montant affiché')
        s.errors(pg, where)
        ctx.close()

        # 320 px, dark / light: nothing goes sideways (longest texts: never refreshed, Mode Safe)
        for theme in ('dark', 'light'):
            for safe in (False, True):
                where = f'prix {lang} 320 px {theme}{" Safe" if safe else ""}'
                ctx, pg = s.page(320, 640, settings={'lang': lang, 'theme': theme, 'hidePrices': safe, 'pricesAt': 0, 'lastRefresh': 0},
                                 coll=coll, init=OFFLINE)
                s.check(not pg.evaluate(SIDE), f'{where} | Collection: rien ne dépasse')
                pg.evaluate("location.hash='#evolution'"); pg.wait_for_timeout(300)
                s.check(not pg.evaluate(SIDE), f'{where} | Valeur: rien ne dépasse')
                s.errors(pg, where)
                ctx.close()

    # a touch on an old date refreshes (online): the date becomes today's
    old = ms(now - datetime.timedelta(days=3))
    ctx, pg = s.page(412, 915, settings={'pricesAt': old}, coll=[entry(1), entry(2)])
    pg.click('.sumbar .p-age.old')
    pg.wait_for_function("document.querySelector('.sumbar .p-age')&&!document.querySelector('.sumbar .p-age.old')", timeout=20000)
    s.check(pg.evaluate("JSON.parse(localStorage.getItem('pf_settings')).pricesAt") > old, 'prix: le toucher actualise, la date devient celle du jour')
    s.errors(pg, 'prix: actualisation')
    ctx.close()

    # a refresh where every card failed does not count as a successful one
    ctx, pg = s.page(412, 915, settings={'pricesAt': old}, coll=[entry(1), entry(2)], fakes={'api.tcgdex.net': lambda r: r.abort()})
    pg.evaluate('refreshPrices(true)')
    pg.wait_for_function("JSON.parse(localStorage.getItem('pf_settings')).lastRefresh<9e12", timeout=20000)
    s.check(pg.evaluate("JSON.parse(localStorage.getItem('pf_settings')).pricesAt") == old and pg.evaluate("!!document.querySelector('.sumbar .p-age.old')"),
            'prix: une actualisation entièrement ratée ne change pas la date')
    s.errors(pg, 'prix: actualisation ratée', journal=False)
    ctx.close()

    # older versions only recorded lastRefresh: it is used until the first successful refresh
    ctx, pg = s.page(412, 915, settings={'lastRefresh': ms(now - datetime.timedelta(seconds=5))}, coll=[entry(1)])
    s.check((pg.evaluate(TXT, '.sumbar .p-age') or '').startswith(pg.evaluate("t('pa_today',{h:''})").split('·')[0].strip()),
            'prix: sans pricesAt (ancienne version), lastRefresh sert de date')
    ctx.close()

    # only hand-made cards: no market price, no date
    ctx, pg = s.page(412, 915, settings={'pricesAt': 0, 'lastRefresh': 0}, coll=[entry(1, manualCard=True, cardId='man-1')], init=OFFLINE)
    s.check(pg.evaluate("!document.querySelector('.p-age')"), 'prix: cartes faites à la main seulement, pas de date')
    s.errors(pg, 'prix: cartes à la main')
    ctx.close()

def day(n):   # 'YYYY-MM-DD', n days ago
    return (datetime.date.today() - datetime.timedelta(days=n)).isoformat()

def graph(s):
    SHORT = "([y,m,d,l])=>new Date(y,m-1,d,12).toLocaleDateString(l==='fr'?'fr-FR':'en-GB',{day:'numeric',month:'short',...(y!==new Date().getFullYear()?{year:'numeric'}:{})})"
    coll = [entry(1), entry(2), entry(3)]
    snap = lambda n, v: {'d': day(n), 'value': v, 'cost': 0, 'count': 3}
    cases = [   # name, snapshots, period, chart expected, expected change label (None: no change line)
        ('0 point', [], '30', False, None),
        ('1 point', [snap(0, 20)], '30', False, None),
        ('2 points, 1 jour', [snap(1, 18), snap(0, 20)], '30', False, None),
        ('2 points, 6 jours', [snap(6, 18), snap(0, 20)], '7', True, 'since:6'),
        ('3 points, 60 jours', [snap(60, 15), snap(5, 18), snap(0, 20)], '7', True, 'over:7'),
        ('5 jours, 1 an', [snap(i, 20 + i) for i in range(4, -1, -1)], '365', True, 'since:4'),
        ('5 jours, 30 jours', [snap(i, 20 + i) for i in range(4, -1, -1)], '30', True, 'since:4'),
        ('5 jours, tout', [snap(i, 20 + i) for i in range(4, -1, -1)], 'all', True, 'over:all'),
        ('400 jours, 30 jours', [snap(400, 10), snap(200, 15), snap(20, 18), snap(0, 20)], '30', True, 'over:30'),
    ]
    for lang in ('fr', 'en'):
        for name, snaps, per, chart, lab in cases:
            where = f'graph {lang} {name} (période {per})'
            ctx, pg = s.page(412, 915, settings={'lang': lang, 'pricesAt': 9e12}, coll=coll, seed={'pf_snapshots': snaps}, hash='evolution')
            T = lambda k, **p: pg.evaluate('([k,p])=>t(k,p)', [k, p])
            pg.wait_for_selector('.ev-hero')
            if per != '30': pg.click(f'[data-per="{per}"]'); pg.wait_for_timeout(200)
            s.check(pg.evaluate('snapshots.length') == len(snaps), f'{where}: {len(snaps)} point(s) dans l\'historique ({pg.evaluate("snapshots.length")})')
            has = pg.evaluate("!!document.querySelector('#evo')")
            s.check(has == chart, f'{where}: graphique {"affiché" if chart else "remplacé par le message"}')
            if not chart:
                got = pg.evaluate(TXT, '.ev-nochart')
                s.check(got == T('evo_empty'), f'{where}: message « {T("evo_empty")} » (lu : {got})')
                s.check(pg.evaluate("!document.querySelector('.ev-perchg')"), f'{where}: aucune variation affichée')
            else:
                got = pg.evaluate(TXT, '.ev-perchg') or ''
                kind, arg = lab.split(':')
                if kind == 'since':
                    d = datetime.date.today() - datetime.timedelta(days=int(arg))
                    want = T('ev_since', d=pg.evaluate(SHORT, [d.year, d.month, d.day, lang]))
                else: want = T('ev_over', p=T('pl_' + arg))
                s.check(got.startswith(want + ' '), f'{where}: variation « {want} … » (lu : {got})')
            s.errors(pg, where)
            ctx.close()

        # Mode Safe: Valeur keeps its Safe screen (no chart, no amount)
        where = f'graph {lang} Mode Safe'
        ctx, pg = s.page(412, 915, settings={'lang': lang, 'hidePrices': True, 'pricesAt': 9e12}, coll=coll,
                         seed={'pf_snapshots': [snap(1, 18), snap(0, 20)]}, hash='evolution')
        pg.wait_for_selector('#safeOff')
        s.check(pg.evaluate("!document.querySelector('.ev-nochart,#evo')") and
                not pg.evaluate("/\\d+[,.]\\d\\d\\s?€|€\\s?\\d/.test(document.getElementById('main').textContent)"), f'{where}: écran Safe, ni graphique ni montant')
        s.errors(pg, where)
        ctx.close()

        # card sheet, History panel: 0 / 1 reading → message; 2 readings → chart (also in Mode Safe, without amounts)
        for name, hist, chart, safe in [('0 relevé', [], False, False), ('1 relevé', [{'d': day(2), 'v': 5}], False, False),
                                        ('2 relevés', [{'d': day(9), 'v': 4}, {'d': day(2), 'v': 5}], True, False),
                                        ('1 relevé Safe', [{'d': day(2), 'v': 5}], False, True)]:
            where = f'graph {lang} fiche {name}'
            ctx, pg = s.page(412, 915, settings={'lang': lang, 'hidePrices': safe, 'pricesAt': 9e12}, coll=[entry(1, hist=hist)])
            T = lambda k, **p: pg.evaluate('([k,p])=>t(k,p)', [k, p])
            pg.evaluate("openEntry('u1')")
            # fiche en onglets (brief fiche-onglets.md) : prix et historique sont dans l'onglet « Marché » d'une carte possédée
            pg.wait_for_selector('#modalRoot .sh-hero', timeout=20000); pg.click('#modalRoot [data-tab=mkt]')
            if safe:   # Mode Safe: the whole price block (History included) is replaced by « 🛡 prix masqués »
                pg.wait_for_selector('.sh-price.safe')
                s.check(pg.evaluate("!document.querySelector('#shHist,.sh-hist')") and
                        not pg.evaluate("/\\d+[,.]\\d\\d\\s?€|€\\s?\\d/.test(document.querySelector('.modal').textContent)"), f'{where}: bloc 🛡, ni historique ni montant')
                s.errors(pg, where); ctx.close(); continue
            pg.wait_for_selector('#shHist'); pg.click('#shHist')
            pg.wait_for_selector('.sh-hempty, .sh-hchart', timeout=15000)
            if chart: s.check(pg.evaluate("!!document.querySelector('.sh-hchart canvas')"), f'{where}: graphique affiché')
            else:
                got = pg.evaluate(TXT, '.sh-hempty')
                s.check(got == T('hist_none'), f'{where}: message « {T("hist_none")} » (lu : {got})')
            s.errors(pg, where)
            ctx.close()

        # 320 px, dark / light: the message and the "since" line fit
        for theme in ('dark', 'light'):
            for snaps, per in (([], '30'), ([snap(i, 20 + i) for i in range(4, -1, -1)], '365')):
                where = f'graph {lang} 320 px {theme} {len(snaps)} point(s)'
                ctx, pg = s.page(320, 640, settings={'lang': lang, 'theme': theme, 'pricesAt': 9e12}, coll=coll, seed={'pf_snapshots': snaps}, hash='evolution')
                pg.wait_for_selector('.ev-hero')
                if per != '30': pg.click(f'[data-per="{per}"]'); pg.wait_for_timeout(200)
                s.check(not pg.evaluate(SIDE), f'{where}: rien ne dépasse')
                ctx.close()

def info(s):
    STATE = """()=>{const r={};for(const k of ['val','cost']){const b=document.querySelector(`[data-evinfo="${k}"]`),x=document.getElementById('evInfo_'+k);
      if(!b){r[k]=null;continue}const q=b.getBoundingClientRect(),cs=x&&getComputedStyle(x),lh=cs?parseFloat(cs.lineHeight):1;
      r[k]={exp:b.getAttribute('aria-expanded'),name:b.getAttribute('aria-label'),ctl:b.getAttribute('aria-controls'),w:q.width,h:q.height,
        open:!!x&&!x.hidden&&x.getBoundingClientRect().height>0,txt:x?x.textContent.trim():null,
        lines:x&&!x.hidden?Math.round((x.clientHeight-parseFloat(cs.paddingTop)-parseFloat(cs.paddingBottom))/lh):0}}return r}"""
    MONEY = "/\\d\\s?€|€\\s?\\d/"
    coll = [entry(1, buy=5), entry(2, buy=3), entry(3)]
    for vw, vh in ((320, 640), (412, 915), (1366, 800)):
        for theme in ('dark', 'light'):
            for lang in ('fr', 'en'):
                where = f'info {vw} {theme} {lang}'
                ctx, pg = s.page(vw, vh, settings={'lang': lang, 'theme': theme, 'pricesAt': 9e12}, coll=coll, hash='evolution')
                T = lambda k: pg.evaluate('k=>t(k)', k)
                pg.wait_for_selector('.ev-hero')
                st = pg.evaluate(STATE)
                ok = st['val'] and st['cost']
                s.check(bool(ok), f'{where}: pastilles « i » à côté de la valeur et du coût')
                if not ok: ctx.close(); continue
                for k in ('val', 'cost'):
                    x = st[k]
                    s.check(x['name'] == T(f'info_{k}_l') and x['ctl'] == f'evInfo_{k}', f'{where} | {k}: bouton nommé « {x["name"]} »')
                    s.check(x['w'] >= 24 and x['h'] >= 24, f'{where} | {k}: zone de toucher ≥ 24 px ({x["w"]:.0f}×{x["h"]:.0f})')
                    s.check(x['exp'] == 'false' and not x['open'], f'{where} | {k}: repliée au départ')
                pg.click('[data-evinfo="val"]'); st = pg.evaluate(STATE)
                s.check(st['val']['exp'] == 'true' and st['val']['open'] and st['val']['txt'] == T('info_val') and not st['cost']['open'],
                        f'{where}: un toucher ouvre l\'explication de la valeur')
                s.check(1 <= st['val']['lines'] <= 3, f'{where} | val: 3 lignes au plus ({st["val"]["lines"]})')
                s.check(not pg.evaluate(SIDE), f'{where} | val ouverte: rien ne dépasse')
                pg.click('[data-evinfo="cost"]'); st = pg.evaluate(STATE)
                s.check(st['cost']['open'] and st['cost']['txt'] == T('info_cost') and not st['val']['open'] and st['val']['exp'] == 'false',
                        f'{where}: ouvrir le coût referme la valeur (une seule ouverte)')
                s.check(1 <= st['cost']['lines'] <= 3, f'{where} | cost: 3 lignes au plus ({st["cost"]["lines"]})')
                s.check(not pg.evaluate(SIDE), f'{where} | cost ouverte: rien ne dépasse')
                pg.click('[data-evinfo="cost"]'); st = pg.evaluate(STATE)
                s.check(not st['cost']['open'] and st['cost']['exp'] == 'false', f'{where}: un 2ᵉ toucher referme')
                s.check(not pg.evaluate(f"{MONEY}.test(t('info_val')+t('info_cost'))"), f'{where}: explications sans montant (Mode Safe)')
                s.errors(pg, where)
                ctx.close()
    # no purchase price at all: no cost line, so no cost « i »
    ctx, pg = s.page(412, 915, settings={'pricesAt': 9e12}, coll=[entry(1), entry(2)], hash='evolution')
    pg.wait_for_selector('.ev-hero')
    st = pg.evaluate(STATE)
    s.check(st['val'] is not None and st['cost'] is None, 'info: sans prix d\'achat, seule la pastille de la valeur')
    s.errors(pg, 'info: sans prix d\'achat')
    ctx.close()

def scan(s):
    from scanfail_t import OCR, PHOTO, GAMES, done
    PUT_IDB = r"""async ([key,val])=>{const db=await new Promise((res,rej)=>{const r=indexedDB.open('pokefolio',1);
      r.onupgradeneeded=()=>r.result.createObjectStore('kv');r.onsuccess=()=>res(r.result);r.onerror=()=>rej(r.error)});
      await new Promise(res=>{const tx=db.transaction('kv','readwrite');tx.objectStore('kv').put(val,key);tx.oncomplete=res});db.close()}"""
    TIPS = """()=>{const md=document.querySelector('.modal');if(!md)return null;const L=[...md.querySelectorAll('.stip')];
      const out=e=>{const q=e.getBoundingClientRect(),m=md.getBoundingClientRect();return q.right>Math.min(innerWidth,m.right)+1||q.left<Math.max(0,m.left)-1};
      return {n:L.length,svg:L.filter(e=>e.querySelector('svg path, svg rect')).length,ext:md.querySelectorAll('.stips img, .stips image, .stips [href]').length,
        ok:L.filter(e=>e.querySelector('.stip-b.ok')?.textContent==='✓').length,ko:L.filter(e=>e.querySelector('.stip-b.ko')?.textContent==='✗').length,
        txt:L.map(e=>e.querySelector('.stip-t')?.textContent.trim()),
        side:document.scrollingElement.scrollWidth>innerWidth+1||md.scrollWidth>md.clientWidth+1||L.some(out)||
          [...md.querySelectorAll('.stip-t')].some(e=>e.scrollWidth>e.clientWidth+1)}}"""
    want_txt = lambda pg: [pg.evaluate('k=>t(k)', 'scan_h_' + k) for k in ('light', 'flat', 'bg', 'sleeve')]
    def label(inp): return f'label:has({inp})'

    # after a failed scan: tips in pictures, for the 3 games in every combination
    for vw, vh in ((320, 640), (412, 915), (1366, 800)):
        for theme in ('dark', 'light'):
            for lang in ('fr', 'en'):
                for game, inp, _search, tips in GAMES:
                    where = f'scan {vw} {theme} {lang} | {game} raté'
                    ctx, pg = s.page(vw, vh, settings={'game': game, 'lang': lang, 'theme': theme}, coll=[], hash='add', init=OCR,
                                     seed={'pf_scanhelp': 1})
                    try: pg.wait_for_selector(inp, state='attached', timeout=15000)
                    except Exception: s.check(False, f'{where}: le bouton photo existe'); ctx.close(); continue
                    pg.set_input_files(inp, PHOTO); pg.wait_for_selector('#scanStatus'); done(pg)
                    r = pg.evaluate(TIPS)
                    s.check(r and r['n'] == 4 and r['svg'] == 4, f'{where}: 4 pictogrammes dessinés ({r and r["n"]})')
                    if not r or r['n'] != 4: s.errors(pg, where); ctx.close(); continue
                    s.check(r['ok'] == 3 and r['ko'] == 1, f'{where}: 3 ✓ et 1 ✗ ({r["ok"]}/{r["ko"]})')
                    s.check(r['ext'] == 0, f'{where}: SVG intégrés, aucune image externe')
                    s.check(r['txt'] == want_txt(pg), f'{where}: légendes {r["txt"]}')
                    s.check(pg.evaluate('k=>t(k)', tips) in pg.evaluate("document.querySelector('.modal').innerText"), f'{where}: conseil écrit du jeu gardé')
                    s.check(not r['side'], f'{where}: rien ne dépasse')
                    b = pg.locator('[data-rescan]')
                    if s.check(b.count() == 1 and pg.evaluate("t('scan_again')") in b.inner_text(), f'{where}: « Reprendre une photo » inchangé'):
                        b.click(); pg.wait_for_timeout(300)
                        s.check(pg.evaluate('window.__camera||""') == inp[1:], f'{where}: il rouvre l\'appareil photo de ce jeu')
                    s.errors(pg, where)
                    ctx.close()

    # first scan: the tips once, before the camera
    for vw, vh, theme, lang in ((412, 915, 'dark', 'fr'), (320, 640, 'light', 'en'), (1366, 800, 'dark', 'en')):
        for game, inp, _search, tips in GAMES:
            where = f'scan {vw} {theme} {lang} | {game} 1er scan'
            ctx, pg = s.page(vw, vh, settings={'game': game, 'lang': lang, 'theme': theme}, coll=[], hash='add', init=OCR)
            chooser = []; pg.on('filechooser', lambda fc: chooser.append(1))
            pg.wait_for_selector(inp, state='attached', timeout=15000)
            pg.click(label(inp)); pg.wait_for_timeout(300)
            r = pg.evaluate(TIPS)
            s.check(r is not None and r['n'] == 4, f'{where}: l\'aide en images s\'affiche avant l\'appareil photo')
            if r is None: s.errors(pg, where); ctx.close(); continue
            s.check(not chooser and not pg.evaluate('window.__camera||""'), f'{where}: l\'appareil photo attend')
            s.check(pg.evaluate('k=>t(k)', tips) in pg.evaluate("document.querySelector('.modal').innerText"), f'{where}: conseil écrit du jeu')
            s.check(not r['side'], f'{where}: rien ne dépasse')
            s.check(pg.evaluate("localStorage.getItem('pf_scanhelp')") == '1' and pg.evaluate("async()=>await idb.get('flag_pf_scanhelp')") == 1,
                    f'{where}: drapeau « déjà vu » noté (localStorage et IndexedDB)')
            # scan en mode document (2 déc. 2026) : la caméra en direct remplace le choix de fichier
            pg.click('[data-scango]'); pg.wait_for_timeout(300)
            s.check(pg.locator('.scl').count() == 1 and not pg.locator('.stips').count(), f'{where}: « Prendre la photo » ouvre la caméra en direct')
            pg.evaluate('closeModal()'); pg.wait_for_timeout(200)
            pg.click(label(inp)); pg.wait_for_timeout(400)
            s.check(not pg.locator('.stips').count() and pg.locator('.scl').count() == 1, f'{where}: 2ᵉ scan, plus d\'aide, la caméra s\'ouvre directement')
            s.errors(pg, where)
            ctx.close()

    # the flag was written in IndexedDB only (localStorage cleared by the phone): the tips are not shown again
    ctx, pg = s.page(412, 915, settings={'game': 'pk'}, coll=[], hash='add', init=OCR, before=lambda p: p.evaluate(PUT_IDB, ['flag_pf_scanhelp', 1]))
    chooser = []; pg.on('filechooser', lambda fc: chooser.append(1))
    pg.wait_for_selector('#scanInput', state='attached'); pg.wait_for_timeout(500)
    pg.click(label('#scanInput')); pg.wait_for_timeout(400)
    s.check(not pg.locator('.stips').count() and pg.locator('.scl').count() == 1, 'scan: drapeau retrouvé dans IndexedDB, aide pas remontrée')
    s.errors(pg, 'scan: IndexedDB')
    ctx.close()

def extreme(s):
    # broken texts: a raw key (pa_today…), undefined / NaN / null, a wrong plural, an unreplaced {placeholder}
    BROKEN = r"""sel=>{const tx=[...document.querySelectorAll(sel)].map(e=>e.innerText).join(' \n ');const keys=Object.keys(I18N.fr);
      const raw=keys.filter(k=>/_/.test(k)&&new RegExp('(^|\\s)'+k+'(\\s|$)').test(tx));
      const bad=(tx.match(/\bundefined\b|\bNaN\b|\bnull\b|\{\w+\}|(^|\D)1 (cartes|cards|relevés|readings)\b/g)||[]);return raw.concat(bad)}"""
    # overflow, blocks and texts (a text cut silently by a container that hides its overflow, without an ellipsis, counts too)
    OVER = r"""sel=>{const out=[];for(const e of document.querySelectorAll(sel)){const q=e.getBoundingClientRect();if(!q.width||!q.height)continue;
      if(q.right>innerWidth+1||q.left<-1)out.push('sort: '+(e.className.baseVal??e.className)+' «'+e.textContent.trim().slice(0,30)+'»');
      const cs=getComputedStyle(e);if(e.scrollWidth>e.clientWidth+1&&cs.overflowX!=='visible'&&cs.textOverflow!=='ellipsis'&&e.clientWidth>0&&!e.matches('.ev-seg,.ev-seg *'))
        out.push('coupé: '+(e.className.baseVal??e.className)+' «'+e.textContent.trim().slice(0,30)+'»')}
      if(document.scrollingElement.scrollWidth>innerWidth+1)out.push('la page défile de côté');return out}"""
    ZONES = '.sumbar, .sumbar *, .ev-hero, .ev-hero *, .ev-nochart, .ev-perchg, .empty, .empty *, .modal, .modal *'
    long = 'Pikachu-VMAX-Arc-en-ciel-Secrète-Édition-Illustrateur-Spéciale-Très-Longue ' * 2
    big = [entry(i, qty=999, buy=99999.99, price={'value': 99999.99, 'updated': '2026-11-25'}, name=long) for i in range(1, 5001)]
    one = [entry(1, qty=1, buy=1.5)]
    hist = [{'d': day(i), 'value': 1e8 + i * 1000.5, 'cost': 1e8, 'count': 4995000} for i in range(4999, -1, -1)]
    short = [{'d': day(i), 'value': 1.5 + i / 10, 'cost': 1.5, 'count': 1} for i in range(9, -1, -1)]   # 10 days < the period: « Depuis le … »
    sets = [('5000 cartes', big, hist), ('1 carte', one, short)]
    for name, coll, snaps in sets:
        for vw, vh in ((320, 640), (412, 915), (1366, 800)):
            for theme in ('dark', 'light'):
                for lang in ('fr', 'en'):
                    for safe in (False, True):
                        where = f'extreme {name} {vw} {theme} {lang}{" Safe" if safe else ""}'
                        ctx, pg = s.page(vw, vh, settings={'lang': lang, 'theme': theme, 'hidePrices': safe, 'pricesAt': 0, 'lastRefresh': 0},
                                         coll=coll, seed={'pf_snapshots': snaps}, init=OFFLINE, hash='collection')
                        for screen in ('collection', 'evolution'):
                            if screen == 'evolution':
                                pg.evaluate("location.hash='#evolution'"); pg.wait_for_timeout(400)
                                if not safe and pg.locator('[data-evinfo="val"]').count():
                                    pg.click('[data-per="365"]'); pg.wait_for_timeout(200); pg.click('[data-evinfo="val"]')
                            o = pg.evaluate(OVER, ZONES); b = pg.evaluate(BROKEN, '#main')
                            s.check(not o, f'{where} | {screen}: aucun débordement' + ('' if not o else ' — ' + ' | '.join(o)))
                            s.check(not b, f'{where} | {screen}: aucun texte cassé' + ('' if not b else ' — ' + ' | '.join(b)))
                        s.errors(pg, where)
                        ctx.close()

SABOTAGES = {
    'extreme-cle': {'js': [("t('pa_never')", "'pa_never'")], 'only': 'extreme'},
    'extreme-nan': {'js': [("t('ev_since',{d:fmtDay(since)})", "t('ev_since',{d:NaN})")], 'only': 'extreme'},
    # 30 nov.: a huge value pushed « Détails › » out of the Collection banner at 320 px (column wider than the screen)
    'extreme-bandeau': {'css': '.sumbar.sb-b{grid-template-columns:1fr auto}.sumbar.sb-b .sb-v b{overflow-wrap:normal}', 'only': 'extreme'},
    'extreme-coupe': {'css': '.p-age{max-width:40px;overflow:hidden;white-space:nowrap}', 'only': 'extreme'},
    'scan-sans-images': {'js': [('<p>${t(tipsKey)}</p>${scanTipsHtml()}', '<p>${t(tipsKey)}</p>')], 'only': 'scan'},
    'scan-badge': {'js': [("${ok?'✓':'✗'}", "${'✓'}")], 'only': 'scan'},
    'scan-premier': {'js': [("if(+LS.get('pf_scanhelp',0))return live();", 'return live();')], 'only': 'scan'},
    'scan-toujours': {'js': [("    flagSet('pf_scanhelp',1);\n", '')], 'only': 'scan'},
    'scan-go': {'js': [("m.querySelector('[data-scango]').onclick=()=>{closeModal();live()};", "m.querySelector('[data-scango]').onclick=()=>{closeModal()};")],
                'only': 'scan'},
    'scan-idb': {'js': [("const SEEN_FLAGS=['pf_tour','pf_news','pf_scanhelp'];", "const SEEN_FLAGS=['pf_tour','pf_news'];")], 'only': 'scan'},
    'scan-deborde': {'css': '.stips{grid-template-columns:repeat(2,200px)}', 'only': 'scan'},
    'info-sans-effet': {'js': [(".forEach(x=>x.hidden=x.id!=='evInfo_'+evInfo)", '.forEach(x=>x)')], 'only': 'info'},
    'info-deux': {'js': [("x.hidden=x.id!=='evInfo_'+evInfo", "x.hidden=x.hidden&&x.id!=='evInfo_'+evInfo")], 'only': 'info'},
    'info-sans-nom': {'js': [('aria-controls="evInfo_${k}" aria-label="${l}"', 'aria-controls="evInfo_${k}"')], 'only': 'info'},
    'info-petit': {'css': '.ev-hero .info-i{width:16px!important;height:16px!important}', 'only': 'info'},
    'info-long': {'css': '.ev-info{font-size:19px!important}', 'only': 'info'},
    'info-cout': {'js': [("${fmtEur(tt.cost)}${evInfoBtn('cost')}", '${fmtEur(tt.cost)}')], 'only': 'info'},
    'graph-3-jours': {'js': [('/864e5<2;', '/864e5<0;')], 'only': 'graph'},
    'graph-depuis': {'js': [("const since=evoPer!=='all'&&", 'const since=false&&')], 'only': 'graph'},
    'graph-message': {'js': [("t(young?'evo_empty':'ev_no_period')", "t('ev_no_period')")], 'only': 'graph'},
    'graph-variation': {'js': [('const pd=!young&&snaps.length>1?', 'const pd=snaps.length>1?')], 'only': 'graph'},
    'graph-fiche': {'js': [("t(all.length<2?'hist_none':'hist_none_per')", "t('hist_none_per')")], 'only': 'graph'},
    'graph-deborde': {'css': '.ev-nochart{min-width:420px}', 'only': 'graph'},
    'graph-dessin': {'js': [("if(m.querySelector('#evo')){const drawEvo", 'if(snaps.length>1){const drawEvo')], 'only': 'graph'},
    'prix-echec-compte': {'js': [('if(keys.length>failed)settings.pricesAt=Date.now();', 'settings.pricesAt=Date.now();')], 'only': 'prix'},
    'prix-sans-48h': {'js': [('old:Date.now()-ts>48*3600e3', 'old:false')], 'only': 'prix'},
    'prix-hier': {'js': [("diff===1?t('pa_yday')", "diff===-9?t('pa_yday')")], 'only': 'prix'},
    'prix-lien-suivi': {'js': [('const go=e=>{e.preventDefault();e.stopPropagation();refreshPrices()}', 'const go=e=>{refreshPrices()}')], 'only': 'prix'},
    'prix-safe-cache': {'js': [("${t('safe_banner')}</span>${pricesAgeTag(false)}", "${t('safe_banner')}</span>")], 'only': 'prix'},
    'prix-deborde': {'css': '.p-age{white-space:nowrap;min-width:420px}', 'only': 'prix'},
    'prix-ancien': {'js': [('const ts=settings.pricesAt||settings.lastRefresh||0;', 'const ts=settings.pricesAt||0;')], 'only': 'prix'},
}

if __name__ == '__main__':
    main('Gains rapides (gains_t)', body, SABOTAGES)
