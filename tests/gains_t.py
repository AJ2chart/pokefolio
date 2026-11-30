# « Gains rapides » (tâches 7 à 10 du 30 nov. 2026), une partie par tâche.
#   python3 tests/gains_t.py [--slow] [--selftest] [--only prix]
# prix : « Prix du jour · 9 h 12 » / « Prix d'hier » / « Prix du 27 nov. » / jamais actualisé, sous la valeur (encart de Collection,
#        héros de Valeur, et en Mode Safe), en FR / EN ; au-delà de 48 h couleur d'alerte et un toucher actualise (hors ligne :
#        message existant) ; seule une actualisation qui a rapporté au moins un prix compte ; 320 px sans débordement.
import time, datetime
from commun import Suite, main, entry

OFFLINE = "Object.defineProperty(Navigator.prototype,'onLine',{get:()=>false,configurable:true});"
TXT = "s=>{const e=document.querySelector(s);return e?e.textContent.replace(/\\s+/g,' ').trim():null}"
# the page never scrolls sideways, and nothing leaves the summary / the hero / the Safe screen (the top-cards strip of
# Valeur scrolls sideways on purpose, so it is not looked at)
SIDE = """()=>{const se=document.scrollingElement,vis=e=>{const q=e.getBoundingClientRect();return q.width>0&&q.height>0};
  return se.scrollWidth>innerWidth+1||[...document.querySelectorAll('.sumbar, .sumbar *, .ev-hero, .ev-hero *, .empty, .empty *')]
    .some(e=>vis(e)&&(e.getBoundingClientRect().right>innerWidth+1||e.getBoundingClientRect().left<-1))}"""

def body(s, only):
    if only in (None, 'prix'): prix(s)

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

SABOTAGES = {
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
