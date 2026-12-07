# Cartes gradées : cadre façon boîtier (brief boitier-gradees.md, 7 déc. 2026).
#   python3 tests/boitier_t.py [--slow] [--selftest] [--only bande|couleurs|meme|extreme|ecrans]
# bande    : vignette gradée = cadre + bande d'étiquette (drapeau, « PSA 10 », ×N) au-dessus de l'image, sans chevauchement,
#            ni drapeau / compteur / note en double sur l'image ; carte entière et grande (cadre de 5 px) ; wishlist inchangée
# couleurs : 6 sociétés + société inconnue : une teinte par société, la même dans la vignette et la fiche (note dans sa ligne)
# meme     : même carte PSA 10 + CGC 9,5 + non gradée → 2 boîtiers et 1 vignette normale, compteur ×3
# extreme  : nom très long, « Collect Aura 10 », ×999 à 320 px : ni débordement ni texte coupé ; jeu (multi-jeux) dans la bande
# ecrans   : 320 / 412 / 1366 × sombre / clair × FR / EN (+ Mode Safe) : géométrie + audit d'accessibilité de a11y_t (contrastes AA)
import colorsys, io, json
from PIL import Image
from commun import Suite, main, entry
from a11y_t import AUDIT

COS = ['PSA', 'CGC', 'BGS', 'CCC', 'PCA', 'Collect Aura', 'Maison X']
COLL = [entry(i + 1, uid=f'g{i}', grade={'co': co, 'g': '10' if i % 2 else '9.5'}, lang=['fr', 'en', 'ja'][i % 3]) for i, co in enumerate(COS)]
COLL += [entry(20, uid='raw')]
SAME = [entry(30, uid='s1', cardId='sv05-030', grade={'co': 'PSA', 'g': '10'}), entry(31, uid='s2', cardId='sv05-030', grade={'co': 'CGC', 'g': '9.5'}),
        entry(32, uid='s3', cardId='sv05-030')]
LONG = 'Dracaufeu-ex-Méga-Évolution-Illustration-Spéciale-Extrêmement-Longue'
EXTREME = [entry(40, uid='x1', name=LONG, grade={'co': 'Collect Aura', 'g': '10'}, qty=999), entry(41, uid='x2', grade={'co': 'PSA', 'g': '10'}),
           entry(42, uid='op', cardId='op:OP01-001', name='Luffy', grade={'co': 'BGS', 'g': '9.5'})]

# géométrie d'une vignette (uid) : bande, image, doublons, débordements
GEO = r"""uid=>{const t=document.querySelector(`.tile[data-uid="${uid}"]`);if(!t)return {miss:1};
 const R=el=>{const r=el.getBoundingClientRect();return {l:r.left,t:r.top,r:r.right,b:r.bottom,w:r.width,h:r.height}};
 const band=t.querySelector('.slab-l'),img=t.querySelector('.img');
 const o={band:!!band,txt:band?band.innerText.replace(/\s+/g,' ').trim():'',flag:!!band?.querySelector('svg'),
  corner:[...t.querySelectorAll('.lbadge,.badge,.gbadge')].filter(x=>!band||!band.contains(x)).map(x=>x.className),h:R(t).h,tile:R(t)};
 if(band){const b=R(band),i=R(img);o.overlap=b.b>i.t+0.5&&b.t<i.b&&b.r>i.l&&b.l<i.r;
  o.kids=[...band.querySelectorAll('*')].filter(x=>!x.closest('svg')).map(x=>({c:x.className.baseVal??x.className,cut:x.scrollWidth>x.clientWidth+1&&getComputedStyle(x).overflow!=='visible',
   out:R(x).l<b.l-0.5||R(x).r>b.r+0.5||R(x).w>0&&(R(x).t<b.t-0.5||R(x).b>b.b+0.5)}));
  o.bg=getComputedStyle(band).backgroundColor;o.fg=getComputedStyle(band).color;o.inside=b.l>=o.tile.l&&b.r<=o.tile.r}
 return o}"""

def rgb(s): return [int(float(x)) for x in s[s.index('(') + 1:s.index(')')].replace(',', ' ').split()[:3]]
def hue(s):
    h, l, sat = colorsys.rgb_to_hls(*[v / 255 for v in rgb(s)]); return h * 360, sat, l

def geo(pg, uid): return pg.evaluate(f'({GEO})({json.dumps(uid)})')

def tile_ok(s, g, where, count=None):
    s.check(g.get('band'), f'{where} : bande d\'étiquette présente')
    if not g.get('band'): return
    s.check(g['flag'], f'{where} : drapeau dans la bande')
    s.check(not g['corner'], f'{where} : ni drapeau, ni compteur, ni note en double sur l\'image ({g["corner"]})')
    s.check(not g['overlap'], f'{where} : la bande ne chevauche jamais l\'image')
    bad = [k['c'] for k in g['kids'] if k['cut'] or k['out']]
    s.check(not bad and g['inside'], f'{where} : rien ne déborde ni n\'est coupé dans la bande ({bad})')
    if count is not None:
        s.check((f'×{count}' in g['txt']) == (count > 1), f'{where} : compteur ×{count} ' + ('dans la bande' if count > 1 else 'absent') + f' ({g["txt"]!r})')

def card_png(route):   # image aux proportions d'une carte (63 × 88) : une image carrée de 1 px ne déborde jamais (bug de v-169)
    buf = io.BytesIO(); Image.new('RGB', (126, 176), (70, 120, 190)).save(buf, 'PNG'); route.fulfill(status=200, content_type='image/png', body=buf.getvalue())

def bande(s):
    ctx, pg = s.page(coll=[dict(e, image=f'https://assets.tcgdex.net/fr/sv/sv01/{i:03}') for i, e in enumerate(COLL)]
                     + [entry(50, uid='w', status='wish', grade={'co': 'PSA', 'g': '10'})], fakes={'assets.tcgdex.net': card_png})
    pg.wait_for_function("[...document.querySelectorAll('.slab-f img')].every(i=>i.complete&&i.naturalWidth>1)", timeout=20000)
    fit = pg.evaluate("[...document.querySelectorAll('.slab-f .img')].map(b=>{const i=b.querySelector('img').getBoundingClientRect(),r=b.getBoundingClientRect();"
                      "return i.top>=r.top-0.5&&i.bottom<=r.bottom+0.5&&i.left>=r.left-0.5&&i.right<=r.right+0.5?'':Math.round(i.height)+' px dans '+Math.round(r.height)})")
    s.check(fit and not any(fit), f'bande : la carte entière tient dans le boîtier, rien de coupé en bas ({[x for x in fit if x]})')
    g = geo(pg, 'g0'); tile_ok(s, g, 'bande PSA', 1)
    s.check('PSA 9.5' in g.get('txt', ''), f'bande : « PSA 9.5 » dans la bande ({g.get("txt")!r})')
    # choix de l'utilisateur du 7 déc. (« juste milieu » 5 px) : carte en proportions de carte, largeur normale moins le cadre (5 px + liseré de chaque côté)
    w = pg.evaluate("['g0','raw'].map(u=>{const r=document.querySelector(`.tile[data-uid=${u}] .img`).getBoundingClientRect();return [r.width,r.height]})")
    (gw, gh), (rw, _) = w
    s.check(abs(gw / gh - 63 / 88) < 0.01 and gw >= rw - 14, f'bande : carte grande dans le boîtier ({gw:.0f}×{gh:.0f} px, vignette normale {rw:.0f} px de large)')
    r = geo(pg, 'raw'); s.check(not r.get('band') and 'lbadge' in ' '.join(r['corner']), 'bande : vignette non gradée inchangée (drapeau dans le coin)')
    pg.evaluate("location.hash='#wishlist'"); pg.wait_for_timeout(500)
    w = geo(pg, 'w'); s.check(not w.get('band') and any('gbadge' in c for c in w.get('corner', [])), 'bande : wishlist inchangée (pas de boîtier)')
    s.errors(pg, 'bande'); ctx.close()

# teinte attendue (degrés HSL) du texte de chaque société ; None = gris (saturation faible)
HUES = {'PSA': (345, 15), 'CGC': (200, 240), 'BGS': None, 'CCC': (160, 190), 'PCA': (255, 290), 'Collect Aura': (25, 50), 'Maison X': None}

def couleurs(s):
    ctx, pg = s.page(coll=COLL)
    seen = {}
    for i, co in enumerate(COS):
        g = geo(pg, f'g{i}')
        if not s.check(g.get('band'), f'couleurs {co} : boîtier'): continue
        h, sat, l = hue(g['fg']); want = HUES[co]
        ok = sat < 0.15 if want is None else sat > 0.3 and (want[0] <= h <= want[1] if want[0] < want[1] else h >= want[0] or h <= want[1])
        s.check(ok and hue(g['bg'])[2] > 0.75 and l < 0.4, f'couleurs {co} : texte foncé de la bonne teinte sur fond clair ({g["fg"]} sur {g["bg"]})')
        seen[co] = (g['bg'], g['fg'])
        pg.evaluate(f"openEntry('g{i}')"); pg.wait_for_selector('.sh-copy .gbadge', timeout=20000)
        b = pg.evaluate("(()=>{const x=document.querySelector('.sh-copy .gbadge'),c=getComputedStyle(x),r=x.getBoundingClientRect(),"
                        "l=x.parentElement.getBoundingClientRect();return {bg:c.backgroundColor,fg:c.color,pos:c.position,in:r.top>=l.top-2&&r.bottom<=l.bottom+2}})()")
        s.check((b['bg'], b['fg']) == seen[co], f'couleurs {co} : même couleur dans la fiche ({b["fg"]} sur {b["bg"]})')
        s.check(b['pos'] == 'static' and b['in'], f'couleurs {co} : dans la fiche, la note reste dans sa ligne ({b["pos"]})')
        pg.evaluate('closeModal()'); pg.wait_for_timeout(250)
    s.check(len(set(seen.values())) == len(COS), f'couleurs : une couleur différente par société, inconnue comprise ({len(set(seen.values()))}/{len(COS)})')
    s.check(seen.get('BGS') != seen.get('Maison X'), 'couleurs : BGS (anthracite) ≠ société inconnue (neutre)')
    s.errors(pg, 'couleurs'); ctx.close()

def meme(s):
    ctx, pg = s.page(coll=SAME)
    for uid, lab in (('s1', 'PSA 10'), ('s2', 'CGC 9.5')):
        g = geo(pg, uid); tile_ok(s, g, f'même carte {lab}', 3)
        s.check(lab in g.get('txt', ''), f'même carte : « {lab} » dans sa bande')
    s.check(geo(pg, 's1').get('bg') != geo(pg, 's2').get('bg'), 'même carte : chaque boîtier a la couleur de sa société')
    r = geo(pg, 's3'); s.check(not r.get('band'), 'même carte : l\'exemplaire non gradé garde une vignette normale')
    n = pg.evaluate("document.querySelector('.tile[data-uid=s3] .badge')?.textContent"); s.check(n == '3', f'même carte : compteur 3 sur la vignette normale ({n})')
    s.check(pg.locator('.slab-l').count() == 2, 'même carte : 2 boîtiers')
    s.errors(pg, 'meme'); ctx.close()

def extreme(s):
    for lang in ('fr', 'en'):
        ctx, pg = s.page(320, 640, settings={'lang': lang}, coll=EXTREME)
        g = geo(pg, 'x1'); tile_ok(s, g, f'extrême 320 {lang} Collect Aura ×999', 999)
        s.check('Collect Aura 10' in g.get('txt', ''), f'extrême : « Collect Aura 10 » entier ({g.get("txt")!r})')
        s.check(pg.evaluate('document.documentElement.scrollWidth<=innerWidth'), f'extrême 320 {lang} : pas de défilement horizontal')
        o = geo(pg, 'op'); tile_ok(s, o, f'extrême 320 {lang} multi-jeux', 1)
        s.check(pg.evaluate("!!document.querySelector('.tile[data-uid=op] .slab-l .tgame')"), 'extrême : pastille du jeu dans la bande (pas sur l\'étiquette)')
        s.errors(pg, f'extreme {lang}'); ctx.close()

def ecrans(s):
    data = COLL + SAME + EXTREME
    for vw, vh in ((320, 640), (412, 915), (1366, 800)):
        for th in ('dark', 'light'):
            for lang, safe in (('fr', False), ('en', True)):
                where = f'{vw} {th} {lang}' + (' Safe' if safe else '')
                ctx, pg = s.page(vw, vh, settings={'lang': lang, 'theme': th, 'hidePrices': safe}, coll=data)
                for uid in ('g0', 'g5', 'g6', 's1', 'x1', 'op'):
                    g = geo(pg, uid)
                    if not g.get('band'): s.check(False, f'{where} {uid} : bande présente'); continue
                    bad = [k['c'] for k in g['kids'] if k['cut'] or k['out']]
                    if bad or g['overlap'] or g['corner'] or not g['inside']: s.check(False, f'{where} {uid} : bande correcte ({bad} {g["overlap"]} {g["corner"]})')
                    if safe: s.check(any(c.isdigit() for c in g['txt']), f'{where} {uid} : la note reste visible en Mode Safe')
                # contraste AA et autres contrôles de a11y_t sur chaque boîtier visible (on fait défiler la grille)
                out = set()
                for y in range(0, pg.evaluate('document.documentElement.scrollHeight'), vh // 2):
                    pg.evaluate(f'scrollTo(0,{y})'); pg.wait_for_timeout(60)
                    out |= {f'[{c}] {m}' for c, m in pg.evaluate(AUDIT) if 'slab' in m or 'gbadge' in m or c == 'CONTRAST'}
                pg.evaluate('scrollTo(0,0)')
                pg.evaluate("openEntry('g5')"); pg.wait_for_selector('.sh-copy .gbadge', timeout=20000); pg.wait_for_timeout(400)
                out |= {f'[{c}] {m}' for c, m in pg.evaluate(AUDIT) if 'gbadge' in m or c == 'CONTRAST'}
                s.check(not out, f'{where} : audit des boîtiers et de la fiche' + ('' if not out else ' — ' + ' | '.join(sorted(out))[:600]))
                s.errors(pg, where); ctx.close()

def body(s, only):
    for name, f in (('bande', bande), ('couleurs', couleurs), ('meme', meme), ('extreme', extreme), ('ecrans', ecrans)):
        if only in (None, name): f(s)

SABOTAGES = {
    'pas-de-boitier': {'js': [('const slab=!opts.wish&&e.grade?.co', 'const slab=0')], 'only': 'bande'},
    'drapeau-double': {'js': [("${slab?'':`<span class=\"lbadge\">${FLAGS[e.lang]}</span>`}", '<span class="lbadge">${FLAGS[e.lang]}</span>')], 'only': 'bande'},
    'bande-sur-image': {'css': '.slab-l{position:absolute;top:0;left:0;right:0}', 'only': 'bande'},
    # v-169 : l'image gardait sa hauteur naturelle (228 px dans 209) → bas de la carte coupé, vu sur les captures du 7 déc.
    'carte-coupee': {'css': '.slab-f{aspect-ratio:63/88!important}.tile .slab-f .img{flex:1!important;min-height:0;aspect-ratio:auto!important}.tile .slab-f img{position:static!important}', 'only': 'bande'},
    # mise en page de v-170 (boîtier à la hauteur d'une vignette normale) : carte trop petite
    'petite-carte': {'css': '.slab-f{aspect-ratio:63/88!important}.tile .slab-f .img{flex:1!important;aspect-ratio:auto!important}', 'only': 'bande'},
    'compteur-x1': {'js': [("nCopies>1?`<span class=\"slab-n\"", "nCopies>0?`<span class=\"slab-n\"")], 'only': 'bande'},
    'couleur-unique': {'css': '[data-co]{--gb:#fde2e2!important;--gf:#9b1c1c!important}', 'only': 'couleurs'},
    'fiche-absolue': {'css': '.sh-copy .gbadge{position:absolute}', 'only': 'couleurs'},
    'texte-coupe': {'css': '.slab-g{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}', 'only': 'extreme'},
    'contraste': {'css': '[data-co=PCA]{--gf:#a78bfa!important}', 'only': 'ecrans'},
    'image-absente': {'css': '.slab-f .noimg{color:var(--muted)}', 'only': 'ecrans'},
    # trouvé par cette suite le 7 déc. : les nombres du sélecteur de jeu (multi-jeux) à 75 % d'opacité, contraste 3,5:1
    'compteur-jeux-pale': {'css': '.gv-b em{opacity:.75}', 'only': 'ecrans'},
    'safe-cache': {'css': 'html[data-priv] .slab-g{display:none}', 'only': 'ecrans'},
}

if __name__ == '__main__':
    main('Cartes gradées : cadre façon boîtier (boitier_t)', body, SABOTAGES)
