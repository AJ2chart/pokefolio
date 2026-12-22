#!/usr/bin/env python3
# Rentabilité d'une gradation (lot 11a, 22 déc. 2026, brief tri-gradation.md) : prix saisis par l'utilisateur, gain = valeur à la note
# − valeur brute − frais ; la décision repose sur deux notes (9 et 10 ; 9 et 9,5 chez BGS), une note spéciale est un simple bonus.
#   python3 tests/rentabilite_t.py [--only calcul|verdict|donnees|parcours|ecrans] [--selftest] [--shots DIR]
# calcul   : cas connus calculés à la main, prix manquants, prix incohérents, gain nul.
# verdict  : lot 11b, Non / À vérifier / Ça se tente (« À éviter » / « À creuser » pour un vendeur) sur des cas connus, puis dans l'app.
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

CHK = [True] * 4
def gc(f=520, b=600, u=5, **k):
    face = lambda v: None if v is None else {'lr': v, 'tb': 500, 'u': u}
    return {'d': '2026-12-22', 'f': face(f), 'b': face(b), 'edges': {'b': []}, 'chk': CHK, 'nb': f is None, **k}
SK = lambda v: {'lr': v, 'tb': 500, 'u': 5, 'sk': True}
LOW, TOP, NO, SP, MISS = ({'k': 'low', 'g': 9}, {'k': 'top', 'g': 10}, {'k': 'no', 'g': 10}, {'k': 'sp', 'g': 'gold'}, {'miss': ['fee']})
def verdict(s):
    ctx, pg = s.page(412, 915, coll=[entry(1, manual=50, gc=gc()), entry(2, status='wish', gc=gc(p=True)), entry(3, status='wish', gc=gc(700, p=True)), entry(4, manual=50, gc=gc(620)),
                                     entry(5, manual=50, gc=gc(p=True))])
    T = lambda k, **v: pg.evaluate('([k,v])=>t(k,v)', [k, v])
    def vd(g, co, r):
        r = r and {**r, **({'g': '9.5' if co == 'bgs' and r['k'] == 'top' else str(r['g'])} if 'g' in r else {})}
        d = pg.evaluate('([g,c,r])=>gcVerdict(g,c,r)', [g, co, r]); return d['v'], sorted(d['why'])
    for lab, g, co, r, want in (
            ('tout bon, rentable avec un 10', gc(), 'psa', TOP, ('go', [])), ('tout bon, rentable dès 9', gc(), 'cgc', LOW, ('go', [])),
            ('tout bon, BGS 9,5', gc(530, 540), 'bgs', TOP, ('go', [])), ('tout bon mais pas rentable', gc(), 'psa', NO, ('no', [])),
            ('recto 62/38, il faut un 10', gc(620), 'psa', TOP, ('no', ['ko_f'])), ('recto 62/38 net, un 9 en limite', gc(620), 'psa', LOW, ('check', ['lim'])),
            ('recto 58/42, un 9 suffit', gc(580), 'psa', LOW, ('go', [])), ('recto 57/43', gc(570), 'psa', TOP, ('check', ['lim'])),
            ('marge qui touche le seuil', gc(545, u=10), 'psa', TOP, ('check', ['lim'])), ('verso 80/20, il faut un 10', gc(520, 800), 'psa', TOP, ('no', ['ko_b'])),
            ('verso seul', gc(None), 'psa', LOW, ('check', ['f'])), ('verso seul 95/5', gc(None, 950), 'psa', LOW, ('no', ['ko_b'])),
            ('recto seul', gc(520, None), 'psa', TOP, ('check', ['b'])), ('recto seul 70/30', gc(700, None), 'psa', TOP, ('no', ['ko_f'])),
            ('photos du vendeur', gc(p=True), 'psa', LOW, ('check', ['p'])), ('photo de biais', {**gc(), 'f': SK(520)}, 'psa', TOP, ('check', ['sk'])),
            ('de biais et hors limite : à refaire, pas « Non »', {**gc(), 'f': SK(700)}, 'psa', TOP, ('check', ['sk'])),
            ('blanchiment', gc(edges={'b': ['tl']}), 'psa', TOP, ('check', ['white'])), ('blanchiment au recto', gc(edges={'b': [], 'f': ['tl']}), 'psa', TOP, ('check', ['white'])),
            ('contrôle à l\'œil incomplet', gc(chk=[True, True, True, False]), 'psa', TOP, ('check', ['chk'])), ('jamais mesurée', None, 'psa', LOW, ('check', ['gc'])),
            ('CCC sans seuil publié', gc(500, 500), 'ccc', LOW, ('check', ['ns'])), ('CGC 10 hors limite, 9 sans seuil', gc(620), 'cgc', LOW, ('check', ['ns'])),
            ('CGC 10 hors limite', gc(620), 'cgc', TOP, ('no', ['ko_f'])),
            ('BGS Gold seul rentable, pas exclu', gc(500, 500), 'bgs', SP, ('check', [])), ('BGS Gold exclu', gc(570, 500), 'bgs', SP, ('no', ['ko_f'])),
            ('BGS 9,5, verso au niveau d\'un 9', gc(520, 650), 'bgs', TOP, ('check', ['sub'])), ('BGS 9,5, verso sous le 9', gc(520, 750), 'bgs', TOP, ('no', ['ko_b'])),
            ('BGS 9, recto au niveau d\'un 8', gc(570, 500), 'bgs', LOW, ('check', ['sub'])), ('BGS 9, recto sous le 8', gc(620, 500), 'bgs', LOW, ('no', ['ko_f'])),
            ('prix manquants', gc(), 'psa', MISS, ('check', [])), ('prix manquants, même un 9 exclu', gc(700), 'psa', MISS, ('no', ['ko_f'])),
            ('prix manquants, 10 exclu', gc(620), 'psa', MISS, ('check', ['ko_f'])), ('prix incohérents', gc(), 'psa', {'bad': True}, ('check', [])),
            ('Wishlist, 10 exclu', gc(700, p=True), 'psa', None, ('no', ['ko_f'])), ('Wishlist, 10 pas exclu', gc(p=True), 'psa', None, ('check', ['p']))):
        got = vd(g, co, r); s.check(got == want, f'verdict: {lab} ({co}) → {want} ({got})')
    # jamais « Ça se tente » : toutes les sociétés et tous les calculs, avec une seule face, des photos de vendeur ou une photo de biais
    bad = [(lab, co, r) for lab, g in (('verso seul', gc(None, 500)), ('recto seul', gc(500, None)), ('vendeur', gc(500, 500, p=True)), ('biais', {**gc(500, 500), 'b': SK(500)}))
           for co in ('psa', 'ccc', 'bgs', 'cgc') for r in (LOW, TOP, SP) if not (co == 'psa' and r is SP) and vd(g, co, {**r, 'g': 'pristine'} if co == 'cgc' and r is SP else r)[0] == 'go']
    s.check(not bad, f'verdict: jamais « Ça se tente » avec une seule face, un vendeur ou une photo de biais {bad}')
    # dans l'app : saisie des prix → verdict en direct, puis sur la fiche ; Wishlist et photos de vendeur → « À éviter » / « À creuser »
    for uid, lbl in (('u1', 'vd_go'), ('u4', 'vd_no'), ('u5', 'vd_check_p')):
        ouvre(pg, uid); s.check(T('rt_miss', l='9, 10, ' + T('rt_m_fee')) in out(pg) if uid == 'u1' else True, 'verdict: sans prix, prix demandés')
        saisir(pg, fee='30', v_9='70', v_10='250'); o = out(pg)
        s.check(f"{T('vd_t')} : {T(lbl)}" in o and (T('gc_ex') in o) == (uid == 'u4'), f'verdict: {uid} → « {T(lbl)} » dans le calcul ({o!r})')
        pg.click('#rtForm [type=submit]'); pg.wait_for_selector('.rt-line b'); li = pg.inner_text('.rt-line')
        s.check(T(lbl) in li and T('rt_top', g='10') in li, f'verdict: {uid} → rappelé sur la fiche ({li!r})')
    for uid, lbl in (('u2', 'vd_check_p'), ('u3', 'vd_no_p')):
        pg.evaluate('u=>{closeModal();openEntry(u)}', uid); pg.wait_for_selector('.gcpill.ind')
        s.check('PSA 10 : ' + T(lbl) in pg.inner_text('.gc-top'), f'verdict: Wishlist {uid} → « {T(lbl)} »')
    # résultat de la vérification : une ligne par société, mise à jour quand on coche la liste
    pg.evaluate("""()=>{closeModal();gcOpen('u1');const w=cgWarp({w:80,h:110,d:new Uint8ClampedArray(80*110*4).fill(120)},[[0,0],[79,0],[79,109],[0,109]],GC_W,GC_H);
      const F=()=>({w,auto:{},L:{ol:0,il:36,ir:GC_W-36,or:GC_W,ot:0,it:36,ib:GC_H-36,ob:GC_H},nb:false,show:true,u:.5,white:[]});
      GC.f=F();GC.b=F();GC.chk=[true,true,true,false];GC.step='r';gcDraw()}""")
    row = lambda: pg.inner_text('#gcVd li >> nth=0')
    s.check(pg.locator('#gcVd li').count() == 4 and T('vd_check') in row() and T('vd_w_chk') in row(), f'verdict: résultat → 4 sociétés, contrôle à l\'œil demandé ({row()!r})')
    pg.check('[data-gcchk="3"]'); s.check(T('vd_go') in row() and T('vd_price') in pg.inner_text('#gcVd li >> nth=1'), f'verdict: liste cochée → « Ça se tente » tout de suite ; CCC sans prix ({row()!r})')
    pg.evaluate('setPriv(true)'); s.check(not pg.is_visible('#gcVd'), 'verdict: Mode Safe → verdict caché')
    s.errors(pg, 'verdict'); ctx.close()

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
VD = ['vd_t', 'vd_no', 'vd_check', 'vd_go', 'vd_no_p', 'vd_check_p', 'vd_price', 'vd_photo', 'vd_note'] + ['vd_w_' + k for k in (
    'ko_f', 'ko_b', 'lim', 'sub', 'ns', 'gc', 'f', 'b', 'sk', 'p', 'white', 'chk')]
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
        # lot 11b : verdict sur la fiche et dans le résultat, chaque raison au moins une fois
        for i, g in enumerate((gc(), gc(700, 960), gc(520, 960), gc(570, 650, chk=[False] * 4), gc(620), gc(None, edges={'b': ['tl']}), gc(520, None), {**gc(), 'f': SK(520)}, gc(p=True), gc(700, p=True))):
            pg.evaluate("""g=>{closeModal();const e=collection.find(x=>x.uid==='u1');e.gc=g;e.rent={co:'psa',raw:1,v:{psa:{9:900,10:9999999.99},bgs:{9:900,9.5:999}}};
              settings.gradFees={psa:1,bgs:1,ccc:1,cgc:1};
              openModal('<div class="mpad gc" id="rtBox"><div id="gcVd">'+vdList(e,g)+'</div></div>','gcm')}""", g); look(f'verdict {i}')
        pg.evaluate("closeModal();openEntry('u1')"); pg.wait_for_selector('.rt-line b'); look('fiche, vendeur')
        for k in COND + VD:
            parts = [p for p in pg.evaluate('k=>t(k,{g:"§",l:"§",v:"§",co:"§"})', k).split('§') if len(p.strip()) > 2]
            if parts and all(any(p.strip() in x for x in texts) for p in parts): shown.add(k)
        s.errors(pg, where); ctx.close()
    miss = [k for k in COND + VD if k not in shown]; s.check(not miss, f'ecrans: chaque texte affiché au moins une fois (manquent : {miss})')

def body(s, only):
    if only in (None, 'calcul', 'donnees'):
        ctx, pg = s.page(1280, 800, coll=[entry(1)])
        if only in (None, 'calcul'): calcul(s, pg)
        if only in (None, 'donnees'): donnees(s, pg)
        s.errors(pg, 'calcul'); ctx.close()
    if only in (None, 'verdict'): verdict(s)
    if only in (None, 'parcours'): parcours(s)
    if only in (None, 'ecrans'): ecrans(s)

SABOTAGES = {
    'frais oubliés':   {'js': [('(v[g]-raw-fee)*100', '(v[g]-raw)*100')], 'only': 'calcul'},
    'vendeur tenté':   {'js': [("if(g.p)why.push('p');", '')], 'only': 'verdict'},
    'verso seul tenté': {'js': [("if(!m){why.push(s);continue}", "if(!m)continue;")], 'only': 'verdict'},
    'spéciale tentée': {'js': [("r.k==='sp'?'check':'go'", "'go'")], 'only': 'verdict'},
    'biais éliminatoire': {'js': [("if(m.sk)why.push('sk');\n    else if", "if(m.sk)why.push('sk');\n    if")], 'only': 'verdict'},
    'BGS trop sévère': {'js': [("(!low||st(low,s,m)==='ko')", "true")], 'only': 'verdict'},
    'liste ignorée':   {'js': [("why.push('chk');", "void 0;")], 'only': 'verdict'},
    'liste pas en direct': {'js': [("q('#gcVd').innerHTML=", "void ")], 'only': 'verdict'},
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
