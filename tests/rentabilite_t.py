#!/usr/bin/env python3
# Rentabilité d'une gradation (lot 11a, 22 déc. 2026, brief tri-gradation.md) : prix saisis par l'utilisateur, gain = valeur à la note
# − valeur brute − frais ; la décision repose sur deux notes (9 et 10 ; 9 et 9,5 chez BGS), une note spéciale est un simple bonus.
#   python3 tests/rentabilite_t.py [--only calcul|donnees|parcours|ecrans] [--selftest] [--shots DIR]
# calcul   : cas connus calculés à la main, prix manquants, prix incohérents, gain nul.
# donnees  : champ rent nettoyé (sauvegarde piégée), gardé par la fusion de la synchro.
# parcours : fiche → saisie → conclusion en direct → enregistrement → fiche ; frais retenus pour la carte suivante ; Mode Safe,
#            carte gradée et Wishlist sans calcul ; champs visibles au-dessus du clavier.
# ecrans   : 320 / 412 / 1366 × sombre / clair × FR / EN, données extrêmes ; chaque texte conditionnel affiché au moins une fois.
import re, sys
from commun import Suite, main, entry, ARGS

SHOTS = ARGS[ARGS.index('--shots') + 1] if '--shots' in ARGS else None
BROKEN = re.compile(r'\bundefined\b|\bNaN\b|Infinity|\[object |\b(?:rt|gc)_[a-z_]+\b|\bnull\b|\{\w+\}')
OVER = """()=>{const m=document.querySelector('.modal'),R=m.getBoundingClientRect(),bad=[];if(m.scrollWidth>m.clientWidth+1)bad.push('défile de côté');
  for(const e of m.querySelectorAll('#rtBox *,.rt-line,.rt-line *')){const r=e.getBoundingClientRect();if(r.width&&(r.right>R.right+1||r.left<R.left-1))bad.push(e.className||e.tagName);
    if(r.width&&/^(BUTTON|INPUT)$/.test(e.tagName)&&(r.height<24||r.width<24))bad.push('petit : '+(e.name||e.textContent))}return[...new Set(bad)]}"""

def fiche(pg, uid):
    pg.evaluate('u=>{closeModal();openEntry(u)}', uid); pg.wait_for_selector(f'[data-edit="{uid}"]', timeout=15000); pg.wait_for_timeout(150)
def ouvre(pg, uid):
    fiche(pg, uid); pg.click(f'[data-rent="{uid}"]'); pg.wait_for_selector('#rtForm')
def saisir(pg, **kw):
    for k, v in kw.items(): pg.fill(f'#rtForm [name="{k}"]', v)
def out(pg): return re.sub(r'[\u202f\xa0]', ' ', pg.inner_text('#rtOut'))

def calcul(s, pg):
    calc = lambda *a: pg.evaluate('([c,v,r,f])=>rentCalc(c,v,r,f)', list(a))
    gains = lambda r: [x['gain'] for x in r.get('rows', [])]
    for lab, a, k, g, want in (
            ('rentable dès 9', ('psa', {'9': 100, '10': 250}, 50, 30), 'low', '9', [20, 170]),
            ('seulement avec un 10', ('psa', {'9': 70, '10': 250}, 50, 30), 'top', '10', [-10, 170]),
            ('gain nul en 9 : pas rentable dès 9', ('cgc', {'9': 80, '10': 80.01}, 50, 30), 'top', '10', [0, 0.01]),
            ('jamais, PSA', ('psa', {'9': 55, '10': 80}, 50, 30), 'no', '10', [-25, 0]),
            ('BGS Gold seulement', ('bgs', {'9': 50, '9.5': 70, 'gold': 200, 'black': 900}, 50, 30), 'sp', 'gold', [-30, -10, 120, 820]),
            ('BGS Black Label seulement', ('bgs', {'9': 50, '9.5': 70, 'gold': 75, 'black': 900}, 50, 30), 'sp', 'black', [-30, -10, -5, 820]),
            ('spéciale facultative non saisie', ('ccc', {'9': 50, '10': 70}, 50, 30), 'no', '10', [-30, -10]),
            ('même la spéciale ne suffit pas', ('cgc', {'9': 50, '10': 70, 'pristine': 80}, 50, 30), 'no', 'pristine', [-30, -10, 0]),
            ('une bonne spéciale ne change pas « seulement avec un 10 »', ('ccc', {'9': 50, '10': 100, 'black': 999}, 50, 30), 'top', '10', [-30, 20, 919]),
            ('frais à 0 €', ('psa', {'9': 51, '10': 60}, 50, 0), 'low', '9', [1, 10])):
        r = calc(*a)
        s.check((r.get('k'), r.get('g'), gains(r)) == (k, g, want), f'calcul: {lab} → {k} {g} {want} ({r})')
    for lab, a, want in (('rien de saisi', ('psa', {}, None, None), ['raw', '9', '10', 'fee']), ('sans le 9', ('psa', {'10': 500}, 50, 30), ['9']),
                         ('sans frais', ('bgs', {'9': 100, '9.5': 200}, 50, None), ['fee'])):
        s.check(calc(*a) == {'miss': want}, f'calcul: {lab} → aucune conclusion, il manque {want}')
    s.check(calc('psa', {'9': 100, '10': 90}, 50, 30) == {'bad': True} and calc('bgs', {'9': 10, '9.5': 20, 'gold': 15}, 5, 1) == {'bad': True}
            and calc('bgs', {'9': 10, '9.5': 20, 'gold': 50, 'black': 40}, 5, 1) == {'bad': True}, 'calcul: une note moins chère qu\'une note plus basse → « vérifie tes prix »')

def donnees(s, pg):
    clean = lambda r: pg.evaluate('r=>cleanEntry({uid:"z1",cardId:"sv01-001",name:"x",rent:r}).rent??null', r)
    r = clean({'co': '<b>', 'raw': -5, 'evil': 1, 'v': {'psa': {'9': 80, '10': '<img>', 'gold': 5}, 'bgs': {'9.5': 1e12, 'black': 0}, 'pca': {'9': 3}, 'cgc': 'x'}})
    s.check(r == {'co': 'psa', 'v': {'psa': {'9': 80}, 'bgs': {'9.5': 1e7}}}, f'donnees: rent piégé nettoyé ({r})')
    for bad in ('x', [], {'co': 'psa'}, {'v': {'psa': {'9': None}}}, 7): s.check(clean(bad) is None, f'donnees: rent {bad!r} → retiré')
    good = {'co': 'bgs', 'raw': 12.5, 'v': {'bgs': {'9': 20, '9.5': 50, 'black': 900}}}
    s.check(clean(good) == good, 'donnees: rent valide gardé tel quel')
    m = pg.evaluate("""g=>{const a={...collection[0],upd:1},b={...collection[0],rent:g,upd:2};delete a.rent;
      return cleanList(mergeData({collection:[a]},{collection:[b]}).collection).find(e=>e.uid==='u1')?.rent||null}""", good)
    s.check(m == good, 'donnees: la fusion de la synchro garde le calcul le plus récent')

def parcours(s):
    ctx, pg = s.page(320, 640, coll=[entry(1, manual=50), entry(2), entry(3, grade={'co': 'PSA', 'g': '9', 'cert': ''}), entry(4, status='wish'), entry(5, price=None, hist=[])])
    T = lambda k, **v: pg.evaluate('([k,v])=>t(k,v)', [k, v])
    ouvre(pg, 'u1')
    s.check(T('rt_miss', l='9, 10, ' + T('rt_m_fee')) in out(pg) and '50,00' in pg.get_attribute('#rtForm [name=raw]', 'placeholder'), f'parcours: prix de l\'app proposé en valeur brute, reste à compléter ({out(pg)!r})')
    saisir(pg, fee='30', v_9='70', v_10='250')
    s.check(T('rt_top', g='10') in out(pg) and '+170,00 €' in out(pg) and '-10,00 €' in out(pg), f'parcours: conclusion en direct ({out(pg)!r})')
    saisir(pg, raw='20'); s.check(T('rt_low', g='9') in out(pg) and '+20,00 €' in out(pg), 'parcours: valeur brute saisie → remplace celle de l\'app')
    saisir(pg, raw=''); s.check(T('rt_top', g='10') in out(pg), 'parcours: valeur brute effacée → prix de l\'app de nouveau')
    pg.click('[data-rtco=bgs]'); s.check(pg.locator('#rtForm [name="v_9.5"]').count() == 1 and pg.locator('#rtForm [name=v_10]').count() == 0 and pg.input_value('#rtForm [name=fee]') == '',
                                         'parcours: BGS → 9 et 9,5, puis Gold et Black Label ; frais propres à la société')
    pg.click('[data-rtco=psa]'); s.check(pg.input_value('#rtForm [name=v_10]') == '250' and pg.locator('#rtForm [name=v_black]').count() == 0, 'parcours: retour à PSA → saisie gardée, pas de note spéciale')
    # clavier ouvert (place visible réduite) : le champ choisi reste entièrement visible
    for co in ('psa', 'bgs'):
        pg.set_viewport_size({'width': 320, 'height': 640}); pg.click(f'[data-rtco={co}]'); pg.set_viewport_size({'width': 320, 'height': 330})
        hid = pg.evaluate("""()=>[...document.querySelectorAll('#rtForm input')].filter(i=>{i.blur();i.focus();const r=i.getBoundingClientRect();
          return r.top<0||r.bottom>innerHeight||document.elementFromPoint(r.left+r.width/2,r.top+r.height/2)!==i}).map(i=>i.name)""")
        s.check(not hid, f'parcours: clavier ouvert, {co} : chaque champ visible {hid}')
    pg.set_viewport_size({'width': 320, 'height': 640}); pg.click('[data-rtco=psa]')
    pg.click('#rtForm [type=submit]'); pg.wait_for_selector('.rt-line')
    s.check(pg.evaluate("collection.find(e=>e.uid==='u1').rent") == {'co': 'psa', 'v': {'psa': {'9': 70, '10': 250}}}, 'parcours: enregistré sur l\'exemplaire, sans figer le prix de l\'app')
    s.check(T('rt_top', g='10') in pg.inner_text('.rt-line'), 'parcours: conclusion rappelée sur la fiche')
    pg.reload(); s.ready(pg); ouvre(pg, 'u2')
    s.check(pg.input_value('#rtForm [name=fee]') == '30' and pg.input_value('#rtForm [name=v_9]') == '', 'parcours: frais retenus pour la carte suivante, pas les prix')
    saisir(pg, v_9='5'); pg.click('#mclose'); pg.wait_for_selector('.rt-line'); s.check(pg.evaluate("!collection.find(e=>e.uid==='u2').rent"), 'parcours: fermé sans enregistrer → rien de gardé')
    ouvre(pg, 'u5'); s.check(T('rt_m_raw') in out(pg), 'parcours: carte sans prix → valeur brute demandée')
    for uid, lab in (('u3', 'carte gradée'), ('u4', 'Wishlist')):
        pg.evaluate('u=>{closeModal();openEntry(u)}', uid); pg.wait_for_timeout(400)
        s.check(pg.locator('.modal [data-rent]').count() == 0, f'parcours: {lab} → pas de calcul')
    pg.evaluate('closeModal();setPriv(true)'); fiche(pg, 'u1')
    s.check(not pg.is_visible('.rt-line') and pg.evaluate("rentOpen('u1'),!document.querySelector('#rtBox')"), 'parcours: Mode Safe → ni conclusion ni calcul')
    s.errors(pg, 'parcours'); ctx.close()

COND = ['rt_go', 'rt_title', 'rt_raw', 'rt_raw_ph', 'rt_fee', 'rt_val', 'rt_note', 'rt_miss', 'rt_m_raw', 'rt_m_fee', 'rt_bad', 'rt_low', 'rt_top', 'rt_sp', 'rt_no']
def ecrans(s):
    long = 'Dracaufeu-ex Illustration Spéciale Ultra Rare Méga Évolution' * 2
    shown = set()
    for vw, vh, theme, lang in ((320, 640, 'dark', 'fr'), (320, 640, 'light', 'en'), (412, 915, 'light', 'fr'), (1366, 800, 'dark', 'en')):
        where = f'ecrans {vw} {theme} {lang}'; texts = []
        ctx, pg = s.page(vw, vh, coll=[entry(1, name=long, setName=long), entry(2, price=None, hist=[])], settings={'lang': lang, 'theme': theme})
        def look(lab):
            txt = pg.inner_text('.modal') + ' ' + ' '.join(pg.evaluate("[...document.querySelectorAll('.modal input')].map(i=>i.placeholder)")); texts.append(txt)
            bad = BROKEN.findall(txt); s.check(not bad, f'{where} | {lab}: aucun texte cassé {bad}')
            o = pg.evaluate(OVER); s.check(not o, f'{where} | {lab}: rien ne déborde, zones ≥ 24 px {o}')
            if SHOTS: pg.screenshot(path=f'{SHOTS}/{vw}-{theme}-{lang}-{lab}.png')
        ouvre(pg, 'u2'); look('sans prix'); ouvre(pg, 'u1'); look('vide')
        pg.click('[data-rtco=bgs]')
        for lab, kw in (('extrême', dict(raw='9999999.99', fee='9999999.99', v_9='9999999.97', **{'v_9.5': '9999999.98'}, v_gold='9999999.99', v_black='10000000')),
                        ('dès', dict(raw='1', fee='1', v_9='9')), ('avec', dict(v_9='1')), ('spéciale', dict(v_9='1', **{'v_9.5': '2'})), ('incohérent', dict(v_gold='1'))):
            saisir(pg, **kw); pg.evaluate("document.querySelector('#rtOut').scrollIntoView({block:'center'})"); look(lab)
        saisir(pg, v_gold='9999999.99'); pg.click('#rtForm [type=submit]'); pg.wait_for_selector('.rt-line b'); look('fiche')
        for k in COND:
            parts = [p for p in pg.evaluate('k=>t(k,{g:"§",l:"§",v:"§",co:"§"})', k).split('§') if len(p.strip()) > 2]
            if parts and all(any(p.strip() in x for x in texts) for p in parts): shown.add(k)
        s.errors(pg, where); ctx.close()
    miss = [k for k in COND if k not in shown]; s.check(not miss, f'ecrans: chaque texte affiché au moins une fois (manquent : {miss})')

def body(s, only):
    if only in (None, 'calcul', 'donnees'):
        ctx, pg = s.page(1280, 800, coll=[entry(1)])
        if only in (None, 'calcul'): calcul(s, pg)
        if only in (None, 'donnees'): donnees(s, pg)
        s.errors(pg, 'calcul'); ctx.close()
    if only in (None, 'parcours'): parcours(s)
    if only in (None, 'ecrans'): ecrans(s)

SABOTAGES = {
    'frais oubliés':   {'js': [('(v[g]-raw-fee)*100', '(v[g]-raw)*100')], 'only': 'calcul'},
    'gain nul':        {'js': [('w=rows.find(r=>r.gain>0)', 'w=rows.find(r=>r.gain>=0)')], 'only': 'calcul'},
    'spéciale décide': {'js': [("w.g===N.b[1]?'top':'sp'", "'top'")], 'only': 'calcul'},
    'incohérence':     {'js': [("  if(all.some((k,i)=>i&&v[k]<v[all[i-1]]))return{bad:true};\n", '')], 'only': 'calcul'},
    'données brutes':  {'js': [('e.rent=cleanRent(e.rent);', '')], 'only': 'donnees'},
    'frais non retenus': {'js': [('settings.gradFees=Object.fromEntries(', 'void Object.fromEntries(')], 'only': 'parcours'},
    'mode safe':       {'js': [('<div class="rt-line money">', '<div class="rt-line">')], 'only': 'parcours'},
    'haut inaccessible': {'css': '.ov:has(.modal.sm){align-items:flex-end!important}.modal.sm{margin-top:0!important}', 'only': 'parcours'},
    'déborde':         {'css': '.rt-form input{width:400px!important}', 'only': 'ecrans'},
}

if __name__ == '__main__':
    main('Rentabilité d\'une gradation (rentabilite_t)', body, SABOTAGES)
