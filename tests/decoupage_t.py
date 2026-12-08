# Découpage d'app.js en js/*.js (1er déc. 2026) : rien perdu, rien en double, et l'app démarre sans erreur.
#   python3 tests/decoupage_t.py [--selftest] [--only lignes|page|demande|demarrage] [--slow] [--root DIR]
# lignes    : chaque ligne de l'ancien app.js (v-155, lu dans l'historique git) se retrouve une fois et une seule dans les fichiers
#             js/*.js tels qu'ils étaient au commit du découpage (comparaison triée ; seul 'use strict'; est ajouté en tête de chaque
#             fichier, puisqu'il ne valait que pour son propre fichier). Lu au commit du découpage : le test ne casse pas quand le code évolue.
# page      : code actuel : chaque fichier js/*.js est chargé une fois par la page, chaque fichier nommé existe, chacun commence par 'use strict';
# demande   : scan et gradation chargés à la demande (8 déc. 2026) : rien de js/cardgeom.js, scan.js, gradation.js n'est exécuté au
#             démarrage ; le bouton de la fiche ouvre la gradation, celui d'Ajouter le scan ; chaque fichier exécuté une seule fois ;
#             fichier injoignable → « Erreur réseau », puis l'essai suivant aboutit.
# demarrage : démarrage et les 5 onglets sans aucune erreur, aussi quand chaque fichier js/ arrive 0,4 s après le précédent
#             (les actions différées — base de données, minuteries — se déclenchent alors entre deux fichiers) et au premier lancement.
# --selftest : ligne perdue, ligne en double, 'use strict' oublié, fichier oublié dans la page, fichiers dans le mauvais ordre,
#              appel trop tôt, action différée qui appelle un fichier pas encore chargé : chacun doit être attrapé.
import os, re, subprocess, time
from commun import ROOT, Suite, main, entry

REF = 'fdd451d'          # v-155 : dernier commit avec app.js en un seul fichier
STRICT = "'use strict';"
SCRIPTS = r'<script src="(js/[\w-]+\.js)\?v=[^"]*"></script>'
LAZY = r'<link rel="prefetch" href="(js/[\w-]+\.js)\?v=[^"]*" as="script" data-lazy>'   # chargés à la demande, dans cet ordre
LAZY_FILES = ['js/cardgeom.js', 'js/scan.js', 'js/gradation.js']

def git(*a): return subprocess.run(['git', '-C', ROOT, *a], capture_output=True, text=True, check=True).stdout

def split_files():
    """(where, [(name, text)]) : les fichiers js/ dans l'ordre de la page, au commit du découpage (ou dans le dossier s'il n'est pas encore enregistré)."""
    added = git('log', '--diff-filter=A', '--format=%H', '--', 'js/etat.js').split()
    if added:
        c = added[-1]; names = re.findall(SCRIPTS, git('show', f'{c}:index.html'))
        return c[:7], [(n, git('show', f'{c}:{n}')) for n in names]
    names = re.findall(SCRIPTS, open(f'{ROOT}/index.html', encoding='utf-8').read())
    return 'dossier', [(n, open(f'{ROOT}/{n}', encoding='utf-8').read()) for n in names]

def check_lines(s, old, files, where):
    s.check(len(files) >= 2, f'lignes: {len(files)} fichiers js/ dans la page ({where})')
    for n, txt in files: s.check(txt.split('\n')[0] == STRICT, f"lignes: {n} commence par 'use strict'; ({where})")
    new = []
    for i, (n, txt) in enumerate(files):
        ls = txt.split('\n')
        if ls and ls[-1] == '': ls = ls[:-1]
        if i and ls and ls[0] == STRICT: ls = ls[1:]        # le 'use strict'; ajouté en tête des fichiers 2…n
        new += ls
    o = old.split('\n')
    if o and o[-1] == '': o = o[:-1]
    from collections import Counter
    co, cn = Counter(o), Counter(new)
    lost = [(l, co[l] - cn[l]) for l in co if co[l] > cn[l]]; extra = [(l, cn[l] - co[l]) for l in cn if cn[l] > co[l]]
    s.check(not lost, f'lignes: aucune ligne de app.js perdue ({len(o)} lignes)' + ''.join(f' | ×{k} {l.strip()[:70]}' for l, k in lost[:3]))
    s.check(not extra, 'lignes: aucune ligne en double ou ajoutée' + ''.join(f' | ×{k} {l.strip()[:70]}' for l, k in extra[:3]))
    s.check(sorted(o) == sorted(new), f'lignes: comparaison triée identique ({len(new)} lignes dans js/)')
    s.check(o == new, "lignes: mis bout à bout dans l'ordre de la page, les fichiers redonnent app.js dans le même ordre (déplacement pur)")

def check_page(s, html):
    lazy = re.findall(LAZY, html)
    s.check(lazy == LAZY_FILES, f'page: scan et gradation nommés pour le chargement à la demande, dans l\'ordre {LAZY_FILES} (trouvé : {lazy})')
    s.check(not set(lazy) & set(re.findall(SCRIPTS, html)), 'page: un fichier chargé à la demande n\'est pas aussi exécuté au démarrage')
    named = re.findall(SCRIPTS, html) + lazy
    disk = sorted('js/' + f for f in os.listdir(f'{ROOT}/js') if f.endswith('.js'))
    s.check(len(named) == len(set(named)), 'page: aucun fichier js/ chargé deux fois')
    s.check(sorted(set(named)) == disk, f'page: chaque fichier js/ est chargé par la page (oubliés : {sorted(set(disk) - set(named))}, absents : {sorted(set(named) - set(disk))})')
    for n in disk:
        s.check(open(f'{ROOT}/{n}', encoding='utf-8').read().split('\n')[0] == STRICT, f"page: {n} commence par 'use strict';")
    s.check('app.js' not in re.sub(r'<!--.*?-->', '', html, flags=re.S), "page: l'ancien app.js n'est plus chargé")

def page(s, html_patch, delay, **kw):
    """L'app ouverte ; html_patch modifie index.html (sabotage) ; delay : chaque fichier js/ répond après `delay` s."""
    def before(pg):
        def slow(route):
            if delay: time.sleep(delay)
            route.fallback()
        def html(route):
            r = route.fetch(); body = r.text()
            if html_patch: body = html_patch(body)
            route.fulfill(response=r, body=body)
        pg.route('**/js/*.js*', slow)            # enregistrées après celles de commun : passent en premier, puis la main à commun
        pg.route('**/index.html*', html)
    return s.page(before=before, **kw)

def body(s, only):
    P = s.patch
    if only in (None, 'lignes'):
        where, files = split_files()
        if P.get('files'): files = P['files'](files)
        check_lines(s, git('show', f'{REF}:app.js'), files, where)
    if only in (None, 'page'):
        html = open(f'{ROOT}/index.html', encoding='utf-8').read()
        check_page(s, P['html'](html) if P.get('html') else html)
    if only in (None, 'demande'):
        demande(s, P)
    if only in (None, 'demarrage'):
        coll = [entry(i) for i in range(1, 25)] + [entry(30, status='wish', name='Envie')]
        for label, delay, vw, c in (('normal 412', 0, 412, coll), ('normal 1366', 0, 1366, coll), ('chargement lent', 0.4, 412, coll),
                                    ('premier lancement lent', 0.4, 412, None)):
            try:
                if c is None:    # appareil neuf : aucune donnée, la visite guidée démarre
                    ctx, pg = page(s, P.get('html'), delay, vw=vw, wait=False); s.ready(pg, 40000, scan=False); pg.wait_for_timeout(2500)
                    s.check(pg.evaluate("!!document.querySelector('.tour')"), f'demarrage {label}: la visite guidée s’ouvre')
                    s.errors(pg, f'demarrage {label}'); ctx.close(); continue
                ctx, pg = page(s, P.get('html'), delay, vw=vw, coll=c, wait=False); s.ready(pg, 40000, scan=False)
                s.check(pg.evaluate("document.querySelectorAll('#tabbar a, #nav a').length") >= 5, f'demarrage {label}: onglets dessinés')
                for v in ['collection', 'add', 'wishlist', 'evolution', 'data']:
                    pg.evaluate(f"location.hash='#{v}'"); pg.wait_for_timeout(400)
                    s.check(pg.evaluate("document.getElementById('main').innerText.trim().length") > 20, f'demarrage {label}: onglet {v} affiché')
                s.errors(pg, f'demarrage {label}')
                ctx.close()
            except Exception as ex: s.check(False, f'demarrage {label}: ' + str(ex).split('\n')[0][:200])

LOADED = "[typeof cgDetect,typeof scanLive,typeof gcOpen].map(x=>x==='function')"
def demande(s, P):
    """Scan et gradation chargés seulement à la première ouverture."""
    coll = [entry(i) for i in range(1, 6)]
    try:
        ctx, pg = page(s, P.get('html'), 0, coll=coll, wait=False); s.ready(pg, 40000, scan=False); pg.wait_for_timeout(800)
        s.check(pg.evaluate(LOADED) == [False, False, False], f'demande: rien du scan ni de la gradation exécuté au démarrage ({pg.evaluate(LOADED)})')
        pg.evaluate("openEntry('u1')"); pg.wait_for_selector('[data-gcgo]', timeout=8000)
        s.check(pg.evaluate("!!document.querySelector('.gc-top')"), 'demande: bloc « Vérifier pour la gradation » de la fiche affiché sans le fichier de mesure')
        pg.click('[data-gcgo]')
        try: pg.wait_for_selector('#gcBox', timeout=10000); ok = True
        except Exception: ok = False
        s.check(ok and pg.evaluate(LOADED) == [True, True, True], 'demande: le bouton de la fiche charge la gradation et ouvre l\'écran de mesure')
        pg.evaluate("closeModal()"); pg.wait_for_timeout(300); pg.evaluate("openEntry('u2')"); pg.wait_for_selector('[data-gcgo]', timeout=8000); pg.click('[data-gcgo]')
        try: pg.wait_for_selector('#gcBox', timeout=10000); ok = True
        except Exception: ok = False
        n = pg.evaluate("['cardgeom','scan','gradation'].map(f=>document.querySelectorAll(`script[src*='js/${f}.js']`).length)")
        s.check(ok and n == [1, 1, 1], f'demande: 2e ouverture : chaque fichier exécuté une seule fois ({n})')
        s.errors(pg, 'demande gradation'); ctx.close()
        # bouton de scan d'Ajouter (aide déjà vue) : le scan est chargé et sa fenêtre s'ouvre
        ctx, pg = page(s, P.get('html'), 0, coll=coll, seed={'pf_scanhelp': '1'}, hash='add', wait=False); s.ready(pg, 40000, scan=False)
        pg.wait_for_selector('#scanInput', state='attached', timeout=15000); pg.wait_for_timeout(500)
        pg.evaluate("document.getElementById('scanInput').click()")
        try: pg.wait_for_function("typeof scanLive==='function'&&!!document.getElementById('ov')", timeout=10000); ok = True
        except Exception: ok = False
        s.check(ok, 'demande: le bouton de scan d\'Ajouter charge le scan et ouvre sa fenêtre')
        s.errors(pg, 'demande scan', journal=False); ctx.close()
        # fichier injoignable (réseau coupé) : message, rien d'ouvert ; l'essai suivant aboutit (sans réexécuter ce qui l'a déjà été)
        ctx, pg = page(s, P.get('html'), 0, coll=coll, wait=False); s.ready(pg, 40000, scan=False)
        cut = {'on': True}
        pg.route('**/js/scan.js*', lambda route: route.abort() if cut['on'] else route.fallback())
        pg.evaluate("openEntry('u1')"); pg.wait_for_selector('[data-gcgo]', timeout=8000); pg.click('[data-gcgo]'); pg.wait_for_timeout(1500)
        msg = pg.evaluate("[...document.querySelectorAll('.toast')].map(x=>x.innerText).join(' ')")
        s.check(not pg.evaluate("!!document.getElementById('gcBox')") and ('réseau' in msg or 'Network' in msg), f'demande: fichier injoignable → « Erreur réseau » ({msg[:80]!r})')
        cut['on'] = False; pg.click('[data-gcgo]')
        try: pg.wait_for_selector('#gcBox', timeout=10000); ok = True
        except Exception: ok = False
        s.check(ok, 'demande: après une coupure, l\'essai suivant ouvre la gradation')
        s.errors(pg, 'demande coupure', journal=False); ctx.close()
    except Exception as ex: s.check(False, 'demande: ' + str(ex).split('\n')[0][:200])

def _drop(name, needle):   # retire une ligne d'un fichier
    return lambda files: [(n, '\n'.join(l for l in t.split('\n') if not (n == name and needle in l)) if n == name else t) for n, t in files]
def _dup(name, needle):   # écrit une ligne deux fois
    def f(files):
        out = []
        for n, t in files:
            if n == name:
                line = next(l for l in t.split('\n') if needle in l); t = t.replace(line, line + '\n' + line, 1)
            out.append((n, t))
        return out
    return f
def _swap(a, b):            # place le fichier a juste avant le fichier b dans la page
    def f(h):
        ta = re.search(rf'<script src="js/{a}\.js[^>]*></script>\n', h).group(0)
        h = h.replace(ta, ''); tb = re.search(rf'<script src="js/{b}\.js', h).start(); return h[:tb] + ta + h[tb:]
    return f

SABOTAGES = {
    'ligne perdue':   {'files': _drop('js/fiche.js', 'function openEntry('), 'only': 'lignes'},
    'ligne en double': {'files': _dup('js/prix.js', 'const entryValue=e=>{'), 'only': 'lignes'},
    'sans strict':    {'files': lambda fs: [(n, t.split('\n', 1)[1] if n == 'js/scan.js' else t) for n, t in fs], 'only': 'lignes'},
    'fichier oublié': {'html': lambda h: re.sub(r'<script src="js/vues\.js[^>]*></script>\n', '', h)},
    'chargé au démarrage': {'html': lambda h: re.sub(r'<link rel="prefetch" href="(js/\w+\.js[^"]*)" as="script" data-lazy>', r'<script src="\1"></script>', h), 'only': 'demande'},
    'lien oublié':    {'html': lambda h: re.sub(r'<link rel="prefetch" href="js/gradation\.js[^>]*>\n', '', h), 'only': 'demande'},
    'pas de reprise': {'js': [(".catch(e=>{lazyP=null;throw e})", ".catch(e=>{throw e})")], 'only': 'demande'},
    'chargé deux fois': {'js': [("lazyDone.has(src)?0:", "false?0:")], 'only': 'demande'},
    'mauvais ordre':  {'html': _swap('demarrage', 'compte'), 'only': 'demarrage'},
    'appel trop tôt': {'js': [("const SEEN_FLAGS=['pf_tour','pf_news','pf_scanhelp'];", "const SEEN_FLAGS=['pf_tour','pf_news','pf_scanhelp'];viewWish;")], 'only': 'demarrage'},
    'rappel pendant le chargement': {'js': [("const SEEN_FLAGS=['pf_tour','pf_news','pf_scanhelp'];", "const SEEN_FLAGS=['pf_tour','pf_news','pf_scanhelp'];setTimeout(()=>viewWish,0);")], 'only': 'demarrage'},
}

if __name__ == '__main__':
    main('Découpage de app.js (decoupage_t)', body, SABOTAGES)
