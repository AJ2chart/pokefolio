# Découpage d'app.js en js/*.js (1er déc. 2026) : rien perdu, rien en double, et l'app démarre sans erreur.
#   python3 tests/decoupage_t.py [--selftest] [--only lignes|page|demarrage] [--slow] [--root DIR]
# lignes    : chaque ligne de l'ancien app.js (v-155, lu dans l'historique git) se retrouve une fois et une seule dans les fichiers
#             js/*.js tels qu'ils étaient au commit du découpage (comparaison triée ; seul 'use strict'; est ajouté en tête de chaque
#             fichier, puisqu'il ne valait que pour son propre fichier). Lu au commit du découpage : le test ne casse pas quand le code évolue.
# page      : code actuel : chaque fichier js/*.js est chargé une fois par la page, chaque fichier nommé existe, chacun commence par 'use strict';
# demarrage : démarrage et les 5 onglets sans aucune erreur, aussi quand chaque fichier js/ arrive 0,4 s après le précédent
#             (les actions différées — base de données, minuteries — se déclenchent alors entre deux fichiers) et au premier lancement.
# --selftest : ligne perdue, ligne en double, 'use strict' oublié, fichier oublié dans la page, fichiers dans le mauvais ordre,
#              appel trop tôt, action différée qui appelle un fichier pas encore chargé : chacun doit être attrapé.
import os, re, subprocess, time
from commun import ROOT, Suite, main, entry

REF = 'fdd451d'          # v-155 : dernier commit avec app.js en un seul fichier
SPLIT = 'bb769a3'        # commit du découpage en js/*.js
STRICT = "'use strict';"
SCRIPTS = r'<script src="(js/[\w-]+\.js)\?v=[^"]*"></script>'

def git(*a): return subprocess.run(['git', '-C', ROOT, *a], capture_output=True, text=True, check=True).stdout

def split_files():
    """(where, [(name, text)]) : les fichiers js/ dans l'ordre de la page, au commit du découpage (ou dans le dossier s'il n'est pas encore enregistré)."""
    # commit du découpage fixé : dans une copie courte du dépôt (historique tronqué), « le 1er commit qui ajoute js/etat.js »
    # désignait un commit bien plus récent et la comparaison échouait à tort (Contrôle béton du 9 déc.)
    try: git('cat-file', '-e', f'{SPLIT}^{{commit}}')
    except subprocess.CalledProcessError: raise SystemExit(f'commit du découpage {SPLIT} absent : copie courte du dépôt, lancer git fetch --unshallow')
    if git('log', '--format=%H', '-1', '--', 'js/etat.js'):
        c = SPLIT; names = re.findall(SCRIPTS, git('show', f'{c}:index.html'))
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
    named = re.findall(SCRIPTS, html)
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
    if only in (None, 'demarrage'):
        coll = [entry(i) for i in range(1, 25)] + [entry(30, status='wish', name='Envie')]
        for label, delay, vw, c in (('normal 412', 0, 412, coll), ('normal 1366', 0, 1366, coll), ('chargement lent', 0.4, 412, coll),
                                    ('premier lancement lent', 0.4, 412, None)):
            try:
                if c is None:    # appareil neuf : aucune donnée, la visite guidée démarre
                    ctx, pg = page(s, P.get('html'), delay, vw=vw, wait=False); s.ready(pg, 40000); pg.wait_for_timeout(2500)
                    s.check(pg.evaluate("!!document.querySelector('.tour')"), f'demarrage {label}: la visite guidée s’ouvre')
                    s.errors(pg, f'demarrage {label}'); ctx.close(); continue
                ctx, pg = page(s, P.get('html'), delay, vw=vw, coll=c, wait=False); s.ready(pg, 40000)
                s.check(pg.evaluate("document.querySelectorAll('#tabbar a, #nav a').length") >= 5, f'demarrage {label}: onglets dessinés')
                for v in ['collection', 'add', 'wishlist', 'evolution', 'data']:
                    pg.evaluate(f"location.hash='#{v}'"); pg.wait_for_timeout(400)
                    s.check(pg.evaluate("document.getElementById('main').innerText.trim().length") > 20, f'demarrage {label}: onglet {v} affiché')
                s.errors(pg, f'demarrage {label}')
                ctx.close()
            except Exception as ex: s.check(False, f'demarrage {label}: ' + str(ex).split('\n')[0][:200])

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
    'mauvais ordre':  {'html': _swap('demarrage', 'compte'), 'only': 'demarrage'},
    'appel trop tôt': {'js': [("const SEEN_FLAGS=['pf_tour','pf_news','pf_scanhelp'];", "const SEEN_FLAGS=['pf_tour','pf_news','pf_scanhelp'];viewWish;")], 'only': 'demarrage'},
    'rappel pendant le chargement': {'js': [("const SEEN_FLAGS=['pf_tour','pf_news','pf_scanhelp'];", "const SEEN_FLAGS=['pf_tour','pf_news','pf_scanhelp'];setTimeout(()=>viewWish,0);")], 'only': 'demarrage'},
}

if __name__ == '__main__':
    main('Découpage de app.js (decoupage_t)', body, SABOTAGES)
