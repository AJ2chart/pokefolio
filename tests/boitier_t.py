# Cartes gradées : étoile dans la Collection, roue des exemplaires avec boîtier dans la fiche
# (briefs boitier-gradees.md puis fiche-roue-gradees.md, 7 déc. 2026).
#   python3 tests/boitier_t.py [--slow] [--selftest] [--only vignette|meme|roue|haut|ensemble|onglets|couleurs|extreme|ecrans]
# vignette : exemplaire gradé = vignette normale, alignée (même hauteur), drapeau et compteur dans les coins, étoile dorée en bas
#            à gauche de l'image (sans nombre pour un seul gradé), plus de boîtier ni de note sur l'image ; wishlist inchangée
# meme     : même carte PSA 10 + CGC 9,5 + non gradée rangée dessus → UNE vignette (le dessus du paquet, non gradé) : étoile « 2 », compteur 3, prix des 3
#            additionnés « ×3 », roue des 3 exemplaires ; une autre langue garde sa vignette
# roue     : pile qui boucle (brief roue-pile-boucle.md) : ouverte sur l'exemplaire touché (« 2 / 3 »), cartes suivantes visibles derrière,
#            boîtier pour les gradés et image seule sinon, carte entière dans le boîtier, glisser à gauche / à droite qui boucle,
#            petit glissé sans effet, flèches et clavier qui bouclent, liste qui suit, animations réduites, toucher = agrandir,
#            un seul exemplaire non gradé → fiche inchangée, un seul gradé → boîtier sans flèches ni geste
# haut     : haut de la nouvelle fiche (brief fiche-onglets.md, étape 1) : nom + drapeau à gauche et ✕ à droite sur la même ligne, au-dessus du
#            paquet ; ligne « série · numéro · ★ rareté » ; « 3 exemplaires · … au total » seulement si on possède la carte (×2 compte pour 2,
#            total caché en Mode Safe) ; carte entière, boîtier, cartes de derrière et ombre compris : rien de rogné, visible sans défiler
#            (320 × 640, 412 × 780, 1366 × 800), au-dessus de la rangée ‹ › ; nom très long jamais sous le ✕
# ensemble : vue d'ensemble (brief fiche-onglets.md, étape 2) à la place de la liste « Mes exemplaires » : bouton « PSA 10 · 1 / 3 »
#            et appui long sur le paquet (appui court / glissé = rien), grille de 3 colonnes au-dessus du paquet, exemplaire affiché
#            entouré de jaune, toucher = afficher, OK / Échap (fiche gardée), glisser = ranger, Alt + flèches, ordre enregistré et gardé
#            après rechargement, vignette = dessus du paquet, champ ord piégé nettoyé ; 12 exemplaires à 320 px
# onglets  : « Cet exemplaire » (exemplaire du dessus : état ou note, acheté le, valeur / payé / gain, vérification pour la gradation, Modifier)
#            et « Marché » (prix, eBay, « Plus de détails » avec l'illustrateur, wishlist) : vrais onglets (clavier ← → Fin), visibles sans
#            défiler à 412 × 780, chacun tient sur un écran, onglet gardé, carte non possédée ou seulement souhaitée → marché sans onglets
# couleurs : 6 sociétés + société inconnue : une teinte par société, la même dans le boîtier et la note de la liste (dans sa ligne)
# extreme  : « Collect Aura 10 » à 320 px, nom très long, 12 exemplaires gradés → « 9+ » dans l'étoile, sans débordement
# ecrans   : 320 / 412 / 1366 × sombre / clair × FR / EN (+ Mode Safe) : étoiles, roue et boîtier + audit de a11y_t
import colorsys, io, json, re
from PIL import Image
from commun import Suite, main, entry
from a11y_t import AUDIT

COS = ['PSA', 'CGC', 'BGS', 'CCC', 'PCA', 'Collect Aura', 'Maison X']
COLL = [entry(i + 1, uid=f'g{i}', grade={'co': co, 'g': '10' if i % 2 else '9.5'}, lang=['fr', 'en', 'ja'][i % 3]) for i, co in enumerate(COS)]
COLL += [entry(20, uid='raw')]
SAME = [entry(30, uid='s1', cardId='sv05-030', grade={'co': 'PSA', 'g': '10'}), entry(31, uid='s2', cardId='sv05-030', grade={'co': 'CGC', 'g': '9.5'}),
        entry(32, uid='s3', cardId='sv05-030')]
LONG = 'Dracaufeu-ex-Méga-Évolution-Illustration-Spéciale-Extrêmement-Longue'
EXTREME = [entry(40, uid='x1', name=LONG, grade={'co': 'Collect Aura', 'g': '10'}, qty=2)] + \
          [entry(41 + k, uid=f'm{k}', cardId='sv06-041', grade={'co': 'PSA', 'g': '10'}) for k in range(12)]
WISH = entry(50, uid='w', status='wish', grade={'co': 'PSA', 'g': '10'})

def with_img(lst): return [dict(e, image=f'https://assets.tcgdex.net/fr/sv/sv01/{i:03}') for i, e in enumerate(lst)]
def card_png(route):   # image aux proportions des images TCGdex (600 × 825) : une image carrée de 1 px ne déborde jamais (bug de v-169)
    buf = io.BytesIO(); Image.new('RGB', (300, 412), (70, 120, 190)).save(buf, 'PNG'); route.fulfill(status=200, content_type='image/png', body=buf.getvalue())
FAKES = {'assets.tcgdex.net': card_png}

# vignette (uid) : hauteur, coins, étoile
TILE = r"""uid=>{const t=document.querySelector(`.tile[data-uid="${uid}"]`);if(!t)return {miss:1};const s=t.querySelector('.gstar'),im=t.querySelector('.img').getBoundingClientRect();
 const o={h:t.getBoundingClientRect().height,it:im.top-t.getBoundingClientRect().top,ih:im.height,slab:!!t.querySelector('.slab-f'),lb:!!t.querySelector(':scope>.lbadge'),badge:t.querySelector(':scope>.badge')?.textContent||'',
  gb:!!t.querySelector('.gbadge'),star:!!s};
 if(s){const r=s.getBoundingClientRect(),i=s.querySelector('i')||s;o.txt=s.textContent.trim();o.label=s.getAttribute('aria-label')||'';
  o.in=r.left>=im.left-0.5&&r.right<=im.right+0.5&&r.top>=im.top-0.5&&r.bottom<=im.bottom+0.5;o.corner=r.left-im.left<im.width*0.25&&im.bottom-r.bottom<im.height*0.12;
  o.fit=i.scrollWidth<=i.clientWidth+1&&i.scrollHeight<=i.clientHeight+1;o.bg=getComputedStyle(i).backgroundColor}
 return o}"""
# boîtier d'une diapositive de la roue (élément .slab-f)
SLAB = r"""el=>{const R=x=>x.getBoundingClientRect();const band=el.querySelector('.slab-l'),box=el.querySelector('.img'),img=box&&box.querySelector('img');
 if(!band||!img)return {miss:1};const b=R(band),i=R(img),bx=R(box),f=R(el);
 const q=img.naturalWidth/img.naturalHeight||63/88,cw=Math.min(i.width,i.height*q),ch=Math.min(i.height,i.width/q),cl=i.left+(i.width-cw)/2,ct=i.top+(i.height-ch)/2;   // carte réellement dessinée (contain, centrée)
 const side=[cl-f.left,f.right-cl-cw,f.bottom-ct-ch].map(x=>Math.round(x*10)/10);
 return {txt:band.innerText.replace(/\s+/g,' ').trim(),flag:!!band.querySelector('svg'),overlap:b.bottom>bx.top+0.5,
  fit:i.top>=bx.top-0.5&&i.bottom<=bx.bottom+0.5&&i.left>=bx.left-0.5&&i.right<=bx.right+0.5,inside:b.left>=f.left-0.5&&b.right<=f.right+0.5,
  bad:[...band.querySelectorAll('*')].filter(x=>!x.closest('svg')&&(x.scrollWidth>x.clientWidth+1||R(x).left<b.left-0.5||R(x).right>b.right+0.5)).map(x=>x.className),
  side,bg:getComputedStyle(band).backgroundColor,fg:getComputedStyle(band).color}}"""
# état de la roue de la fiche ouverte
ROUE = r"""()=>{const r=document.querySelector('#modalRoot .sh-roue');if(!r)return {none:1,img:!!document.querySelector('#modalRoot .sh-img')};
 const sl=[...r.querySelectorAll('.sh-slide')],cur=r.querySelector('.sh-slide.top'),i=sl.indexOf(cur),R=x=>x.getBoundingClientRect(),t=cur&&R(cur);
 // cartes suivantes visibles derrière : décalées à droite et en bas, plus petites, dessinées sous la carte du dessus
 const behind=!cur?[]:sl.filter(x=>x!==cur&&+getComputedStyle(x).opacity>0.5&&getComputedStyle(x).visibility!=='hidden').map(x=>{const b=R(x);
  return b.right>t.right+2&&b.top+b.height/2>t.top+t.height/2&&b.width<t.width&&+getComputedStyle(x).zIndex<+getComputedStyle(cur).zIndex});
 const w=r.parentElement.getBoundingClientRect(),pv=document.querySelector('#modalRoot .sh-prev'),nx=document.querySelector('#modalRoot .sh-next'),pr=pv&&pv.getBoundingClientRect(),nr=nx&&nx.getBoundingClientRect();
 // capture du 8 déc. (v-176) : carte petite et flèches sur les côtés ; maquette choisie : carte ≈ 60 % de l'écran, flèches sous le paquet
 const geo={wr:Math.round(w.width/innerWidth*100)/100,below:!pr||(pr.top>=w.bottom-1&&nr.top>=w.bottom-1),inside:!pr||(pr.left>=0&&nr.right<=innerWidth),
  dots:document.querySelectorAll('#modalRoot .sh-dots i').length,lbl:document.querySelector('#modalRoot .sh-plbl')?.textContent.trim()||''};
 return {n:sl.length,i,behind,geo,tf:cur?getComputedStyle(cur).transform:'',cnt:document.querySelector('#modalRoot .sh-cnt')?.textContent.trim()||'',cur:cur?.dataset.slide,slab:!!cur?.querySelector('.slab-f'),
  slabs:sl.map(x=>!!x.querySelector('.slab-f')),nav:document.querySelectorAll('#modalRoot [data-roue]').length,
  focus:[...document.querySelectorAll('#modalRoot .sh-copy')].map(x=>x.dataset.copy)}}"""
CUR_SLAB = "document.querySelector('#modalRoot .sh-slide.top .slab-f')"

def rgb(s): return [int(float(x)) for x in s[s.index('(') + 1:s.index(')')].replace(',', ' ').split()[:3]]
def hls(s):
    h, l, sat = colorsys.rgb_to_hls(*[v / 255 for v in rgb(s)]); return h * 360, sat, l
# écart horizontal (px) entre le centre de l'étoile et celui du compteur d'une vignette (demande de l'utilisateur du 8 déc. : même colonne)
ALIGN = r"""uid=>{const t=document.querySelector(`.tile[data-uid="${uid}"]`),s=t?.querySelector('.gstar'),b=t?.querySelector(':scope>.badge');if(!s||!b)return null;
 const c=x=>{const r=x.getBoundingClientRect();return r.left+r.width/2};return Math.round((c(s)-c(b))*10)/10}"""
def align(pg, uid): return pg.evaluate(f'({ALIGN})({json.dumps(uid)})')
def tile(pg, uid): return pg.evaluate(f'({TILE})({json.dumps(uid)})')
def roue(pg): return pg.evaluate(f'({ROUE})()')
def slab(pg): return pg.evaluate(f'({SLAB})({CUR_SLAB})')
def open_entry(pg, uid):
    pg.evaluate('closeModal()'); pg.wait_for_timeout(150)
    pg.evaluate(f'openEntry({json.dumps(uid)})'); pg.wait_for_selector('#modalRoot .sh-hero', timeout=20000)
    pg.wait_for_function("[...document.querySelectorAll('#modalRoot .sh-hero img')].every(i=>i.complete||i.loading==='lazy')", timeout=20000)   # hors écran : chargées à l'approche; pg.wait_for_timeout(250)
def wait_cnt(pg, want):
    try: pg.wait_for_function(f"(document.querySelector('#modalRoot .sh-cnt')?.textContent||'').trim()==={json.dumps(want)}", timeout=5000)
    except Exception: pass
    pg.wait_for_timeout(200)

def slab_ok(s, g, where):
    if not s.check(not g.get('miss'), f'{where} : boîtier (bande + image)'): return
    s.check(g['flag'], f'{where} : drapeau dans la bande')
    s.check(not g['overlap'], f'{where} : la bande ne chevauche jamais l\'image')
    s.check(g['fit'], f'{where} : la carte entière tient dans le boîtier, rien de coupé')
    s.check(not g['bad'] and g['inside'], f'{where} : rien ne déborde ni n\'est coupé dans la bande ({g["bad"]})')
    l, r, b = g['side']   # capture du 8 déc. : carte collée à gauche, grand vide à droite ; choix de l'utilisateur : 5 px autour (comme la v-171)
    s.check(abs(l - r) <= 1.5, f'{where} : carte centrée dans le boîtier (gauche {l} px, droite {r} px)')
    s.check(max(l, r) <= 8 and b <= 12, f'{where} : carte presque pleine largeur, bords d\'environ 5 px (gauche {l}, droite {r}, bas {b})')

def vignette(s):
    ctx, pg = s.page(coll=COLL + [WISH])
    raw = tile(pg, 'raw')
    for i, co in enumerate(COS):
        g = tile(pg, f'g{i}')
        s.check(abs(g['h'] - raw['h']) < 1 and abs(g['it'] - raw['it']) < 1 and abs(g['ih'] - raw['ih']) < 1 and not g['slab'],
                f'vignette {co} : alignée (même hauteur et même image qu\'une vignette normale, pas de boîtier)')
        s.check(g['lb'] and not g['gb'], f'vignette {co} : drapeau dans le coin, pas de note sur l\'image')
        if s.check(g['star'], f'vignette {co} : étoile présente'):
            s.check(g['in'] and g['corner'], f'vignette {co} : étoile en bas à gauche de l\'image')
            s.check(g['txt'] == '', f'vignette {co} : un seul exemplaire gradé → étoile sans nombre ({g["txt"]!r})')
            s.check(bool(g['label']), f'vignette {co} : étoile annoncée aux lecteurs d\'écran (aria-label)')
            h, sat, l = hls(g['bg']); s.check(35 <= h <= 55 and sat > 0.6 and l > 0.4, f'vignette {co} : étoile dorée ({g["bg"]})')
    s.check(not raw['star'] and raw['lb'], 'vignette : exemplaire non gradé sans étoile')
    pg.evaluate("location.hash='#wishlist'"); pg.wait_for_timeout(500)
    w = tile(pg, 'w'); s.check(not w.get('star') and w.get('gb'), 'vignette : wishlist inchangée (note, pas d\'étoile)')
    s.errors(pg, 'vignette'); ctx.close()

def meme(s):
    # capture du 8 déc. : 2 Mew (un gradé, un non) = 2 vignettes identiques « 2 » ; choix de l'utilisateur : une seule vignette par carte
    ctx, pg = s.page(coll=[dict(e, ord=0) if e['uid'] == 's3' else e for e in SAME] + [entry(33, uid='s4', cardId='sv05-030', lang='en')])   # Mew : non gradé rangé sur le dessus
    seen = [u for u in ('s1', 's2', 's3') if not tile(pg, u).get('miss')]
    nt = pg.evaluate("document.querySelectorAll('#cgrid .tile').length"); s.check(nt == 2, f'même carte : 2 vignettes en tout (la carte en FR et en EN) ({nt})')
    s.check(seen == ['s3'], f'même carte : une seule vignette pour les 3 exemplaires, le dessus du paquet ({seen})')
    g = tile(pg, 's3')
    if not g.get('miss'):
        s.check(g.get('txt') == '2', f'même carte : étoile « 2 » même si l\'exemplaire affiché n\'est pas gradé ({g.get("txt")!r})')
        s.check(g['badge'] == '3', f'même carte : compteur 3 ({g["badge"]})')
        p = pg.evaluate("document.querySelector('.tile[data-uid=\"s3\"] .price').textContent")
        want = pg.evaluate("fmtEur(['s1','s2','s3'].reduce((a,u)=>a+entryValue(collection.find(e=>e.uid===u)),0))")
        s.check(want in p and '×3' in p, f'même carte : prix des 3 exemplaires additionnés, « ×3 » ({p!r}, attendu {want!r})')
        d = align(pg, 's3'); s.check(d is not None and abs(d) <= 2, f'même carte : étoile centrée sous le compteur, même colonne (écart {d} px)')
    s.check(not tile(pg, 's4').get('miss'), 'même carte : un exemplaire dans une autre langue garde sa vignette')
    pg.click('.tile[data-uid="s3"]'); pg.wait_for_selector('#modalRoot .sh-hero', timeout=20000); wait_cnt(pg, '1 / 3'); r = roue(pg)
    s.check(r.get('n') == 3 and r.get('cur') == 's3', f'même carte : la vignette ouvre la roue des 3 exemplaires ({r})')
    s.errors(pg, 'meme'); ctx.close()

def drag(pg, frac, steps=6, wait=650):   # glisser horizontal sur la pile (frac × largeur ; < 0 = vers la gauche)
    b = pg.evaluate("(()=>{const r=document.querySelector('#modalRoot .sh-roue').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
    x, y = b[0] + b[2] / 2, b[1] + b[3] / 2
    pg.mouse.move(x, y); pg.mouse.down()
    for k in range(1, steps + 1): pg.mouse.move(x + b[2] * frac * k / steps, y + 2 * k / steps); pg.wait_for_timeout(16)
    pg.mouse.up(); pg.wait_for_timeout(wait)

def roue_t(s):
    ctx, pg = s.page(412, 780, coll=with_img(SAME + COLL), fakes=FAKES)   # hauteur d'un vrai téléphone (barres du navigateur ôtées)
    open_entry(pg, 's2'); r = roue(pg)
    s.check(r.get('n') == 3 and r.get('cur') == 's2' and r.get('cnt') == '2 / 3', f'roue : ouverte sur l\'exemplaire touché, « 2 / 3 » ({r})')
    s.check(r.get('slabs') == [True, True, False], f'roue : boîtier pour les 2 gradés, image seule pour l\'autre ({r.get("slabs")})')
    s.check(r.get('focus') == ['s2'], f'roue : l\'exemplaire affiché est le seul détaillé sous le paquet ({r.get("focus")})')
    gg = r.get('geo', {})
    s.check(gg.get('wr', 0) >= 0.55, f'roue : carte grande sur téléphone, au moins 55 % de l\'écran comme la maquette ({gg.get("wr")})')
    s.check(gg.get('below') and gg.get('inside'), f'roue : flèches sous le paquet, dans l\'écran ({gg})')
    s.check(gg.get('dots') == 3 and 'CGC 9.5' in gg.get('lbl', ''), f'roue : points et note de l\'exemplaire affiché entre les flèches ({gg})')
    s.check(r.get('behind') == [True, True], f'roue : pile, les 2 autres exemplaires visibles derrière (décalés, plus petits, dessous) ({r.get("behind")})')
    s.check(r.get('tf') in ('none', 'matrix(1, 0, 0, 1, 0, 0)'), f'roue : carte du dessus droite et en taille réelle ({r.get("tf")})')
    g = slab(pg); slab_ok(s, g, 'roue CGC 9.5'); s.check('CGC 9.5' in g.get('txt', ''), f'roue : « CGC 9.5 » dans la bande ({g.get("txt")!r})')
    drag(pg, -0.6); r = roue(pg)
    s.check(r.get('cur') == 's3' and r.get('cnt') == '3 / 3' and r.get('focus') == ['s3'], f'roue : glisser à gauche → carte jetée, la suivante dessus, exemplaire affiché sous le paquet qui suit ({r})')
    drag(pg, -0.6); r = roue(pg)
    s.check(r.get('cur') == 's1' and r.get('cnt') == '1 / 3' and r.get('slab'), f'roue : la pile boucle (3 / 3 → 1 / 3) ({r})')
    drag(pg, 0.6); r = roue(pg)
    s.check(r.get('cur') == 's3', f'roue : glisser à droite → la carte du dessous revient dessus, en boucle ({r})')
    drag(pg, -0.04); r = roue(pg); s.check(r.get('cur') == 's3', f'roue : un tout petit glissé ne change rien ({r.get("cur")})')
    drag(pg, -0.22, steps=2, wait=700); r = roue(pg); s.check(r.get('cur') == 's1', f'roue : glissé court mais rapide → carte suivante (élan) ({r.get("cur")})')
    s.check(pg.locator('.imgfs').count() == 0, 'roue : un glissé n\'ouvre pas l\'image en grand')
    pg.evaluate("document.querySelector('.imgfs')?.remove()")
    pg.click('#modalRoot .sh-next'); wait_cnt(pg, '2 / 3'); r = roue(pg)
    s.check(r.get('cur') == 's2' and r.get('focus') == ['s2'], f'roue : flèche suivante → exemplaire suivant ({r})')
    pg.click('#modalRoot .sh-prev'); pg.wait_for_timeout(500); pg.click('#modalRoot .sh-prev'); wait_cnt(pg, '3 / 3')
    s.check(roue(pg).get('cur') == 's3', 'roue : flèche précédente sur le 1er → dernier (boucle)')
    pg.focus('#modalRoot .sh-roue'); pg.keyboard.press('ArrowRight'); wait_cnt(pg, '1 / 3'); r = roue(pg)
    s.check(r.get('cur') == 's1', f'roue : touche → du clavier → exemplaire suivant, en boucle ({r})')
    pg.keyboard.press('ArrowLeft'); wait_cnt(pg, '3 / 3'); s.check(roue(pg).get('cur') == 's3', 'roue : touche ← du clavier → exemplaire précédent')
    a = pg.evaluate("()=>{const q=s=>document.querySelector('#modalRoot '+s);return {tab:q('.sh-roue').getAttribute('tabindex'),p:q('.sh-prev').getAttribute('aria-label')||'',n:q('.sh-next').getAttribute('aria-label')||'',"
                    "hid:[...document.querySelectorAll('#modalRoot .sh-slide')].map(x=>x.classList.contains('top')?x.getAttribute('aria-hidden')!=='true':x.getAttribute('aria-hidden')==='true')}}")
    s.check(a['tab'] == '0', f'roue : atteignable avec la touche Tab (tabindex 0) ({a})')
    s.check(len(a['p']) > 3 and len(a['n']) > 3, f'roue : flèches nommées pour les lecteurs d\'écran, pas seulement « ‹ › » ({a})')
    s.check(all(a['hid']), f'roue : seules les cartes cachées derrière sont masquées aux lecteurs d\'écran ({a["hid"]})')
    s.check(pg.evaluate("(o=>!o||o.scrollWidth<=o.clientWidth+1)(document.getElementById('ov'))"), 'roue : la pile ne fait pas défiler la fiche de côté')
    pg.click('#modalRoot .sh-zoom'); pg.wait_for_timeout(300); s.check(pg.locator('.imgfs').count() == 1, 'roue : le bouton agrandir ouvre l\'image en grand')
    pg.evaluate("document.querySelector('.imgfs')?.remove()")
    pg.click('#modalRoot .sh-slide.top img'); pg.wait_for_timeout(300); s.check(pg.locator('.imgfs').count() == 1, 'roue : toucher la carte l\'ouvre en grand')
    pg.evaluate("document.querySelector('.imgfs')?.remove()")
    open_entry(pg, 'raw'); r = roue(pg); s.check(r.get('none') and r.get('img'), f'roue : un seul exemplaire non gradé → image seule, fiche inchangée ({r})')
    open_entry(pg, 'g0'); r = roue(pg); s.check(r.get('n') == 1 and r.get('slab') and r.get('nav') == 0 and not r.get('cnt'), f'roue : un seul exemplaire gradé → boîtier sans flèches ({r})')
    slab_ok(s, slab(pg), 'roue PSA seul')
    drag(pg, -0.6); s.check(roue(pg).get('cur') == 'g0', 'roue : un seul exemplaire → le glissé ne fait rien')
    pg.evaluate("document.querySelector('.imgfs')?.remove()")
    pg.evaluate("openCard('fr','sv09-099')"); pg.wait_for_selector('#modalRoot .sh-hero', timeout=20000); r = roue(pg)
    s.check(r.get('none') and r.get('img'), f'roue : carte non possédée → image seule ({r})')
    s.errors(pg, 'roue'); ctx.close()
    # animations réduites (réglage du téléphone) : changement immédiat, sans carte qui vole
    ctx, pg = s.page(coll=with_img(SAME), fakes=FAKES, init="(()=>{const mm=matchMedia.bind(window);window.matchMedia=q=>{const m=mm(q);return /reduce/.test(q)?{matches:true,media:q,addEventListener(){},removeEventListener(){},addListener(){},removeListener(){}}:m}})();")
    open_entry(pg, 's1'); pg.click('#modalRoot .sh-next'); pg.wait_for_timeout(60); r = roue(pg)
    s.check(r.get('cur') == 's2' and r.get('tf') in ('none', 'matrix(1, 0, 0, 1, 0, 0)'), f'roue : animations réduites → changement immédiat ({r.get("cur")}, {r.get("tf")})')
    s.errors(pg, 'roue réduite'); ctx.close()

# haut de fiche : nom, ✕, ligne d'infos, ligne « exemplaires · total », et la carte entière (maquettes A et B : bas du boîtier rogné)
HAUT = r"""()=>{const q=s=>document.querySelector('#modalRoot '+s),R=x=>x.getBoundingClientRect();
 const nm=q('.sh-name'),x=q('#mclose'),hero=q('.sh-hero'),meta=q('.sh-meta'),own=q('.sh-own'),nav=q('.sh-pnav'),cta=q('.sheet-cta');
 if(!nm||!x||!hero)return {miss:1};const n=R(nm),c=R(x),h=R(hero),md=R(nm.closest('.modal')||document.body);   // ordinateur : fiche centrée
 // étendue visible d'une carte : son cadre (boîtier ou image) + son ombre portée (décalage vertical + flou)
 const ext=el=>{const r=R(el),sh=getComputedStyle(el).boxShadow;let dn=0,up=0,sd=0;
  if(sh&&sh!=='none'){const m=sh.match(/(-?[\d.]+)px (-?[\d.]+)px ([\d.]+)px(?: (-?[\d.]+)px)?/);if(m){const oy=+m[2],bl=+m[3],sp=+(m[4]||0);dn=Math.max(0,oy+bl+sp);up=Math.max(0,bl+sp-oy);sd=Math.max(0,bl+sp)}}
  return {t:r.top-up,b:r.bottom+dn,l:r.left-sd,r:r.right+sd,body:r.bottom}};
 const frames=[...document.querySelectorAll('#modalRoot .sh-slide')].filter(s=>+getComputedStyle(s).opacity>0.5).map(s=>s.querySelector('.slab-f')||s.querySelector('img')||s);
 if(!frames.length&&q('.sh-imgw img'))frames.push(q('.sh-imgw img'));
 const E=frames.map(ext),top=Math.min(...E.map(e=>e.t)),bot=Math.max(...E.map(e=>e.b)),body=Math.max(...E.map(e=>e.body)),L=Math.min(...E.map(e=>e.l)),Rr=Math.max(...E.map(e=>e.r));
 // ancêtres qui rognent (overflow ≠ visible) : la carte et son ombre doivent tenir dedans
 const clip=[];for(let a=frames[0]?.parentElement;a&&a!==document.body;a=a.parentElement){const cs=getComputedStyle(a),b=R(a);
  if(cs.overflowY!=='visible'&&(top<b.top-0.5||bot>b.bottom+0.5)&&a.id!=='ov')clip.push('y:'+(a.className||a.id));
  if(cs.overflowX!=='visible'&&(L<b.left-0.5||Rr>b.right+0.5))clip.push('x:'+(a.className||a.id))}
 const low=cta&&getComputedStyle(cta).position!=='static'?Math.min(innerHeight,R(cta).top):innerHeight;
 return {nl:Math.round(n.left-md.left),sameLine:n.top<c.bottom&&c.top<n.top+Math.min(n.height,40),under:n.right>c.left+0.5&&n.top<c.bottom,cr:Math.round(md.right-c.right),
  above:n.bottom<=h.top+1,name:nm.textContent.trim(),flag:!!nm.querySelector('.sh-flag svg'),meta:meta?meta.innerText.replace(/\s+/g,' ').trim():null,
  own:own?own.innerText.replace(/\s+/g,' ').trim():null,ownBelow:!own||!meta||R(own).top>=R(meta).bottom-1,
  top:Math.round(top),bot:Math.round(bot),low:Math.round(low),body:Math.round(body),navTop:nav?Math.round(R(nav).top):null,clip,
  side:L>=-0.5&&Rr<=innerWidth+0.5}}"""
def haut(pg): return pg.evaluate(f'({HAUT})()')

def haut_t(s):
    rar = dict(rarity='Rare Holo', setName='Écarlate et Violet')
    same = [dict(e, **rar) for e in SAME]
    for vw, vh, lang in ((412, 780, 'fr'), (320, 640, 'en'), (1366, 800, 'fr')):
        where = f'haut {vw}×{vh} {lang}'
        ctx, pg = s.page(vw, vh, settings={'lang': lang}, coll=with_img(same + COLL + EXTREME), fakes=FAKES)
        for uid in ('s2', 'g5', 'raw', 'm3'):
            open_entry(pg, uid); pg.evaluate("document.getElementById('ov').scrollTop=0"); pg.wait_for_timeout(120); h = haut(pg); w = f'{where} {uid}'
            if not s.check(not h.get('miss'), f'{w} : nom, ✕ et paquet présents'): continue
            s.check(h['sameLine'] and not h['under'] and h['nl'] < 40 and h['cr'] < 40, f'{w} : nom à gauche et ✕ à droite sur la même ligne ({h})')
            s.check(h['above'] and h['flag'], f'{w} : nom et drapeau au-dessus du paquet ({h})')
            s.check(not h['clip'] and h['side'], f'{w} : carte, boîtier, cartes de derrière et ombre jamais rognés ({h["clip"]})')
            s.check(h['bot'] <= h['low'] and h['top'] >= 0, f'{w} : carte entière et son ombre visibles sans défiler (de {h["top"]} à {h["bot"]}, écran utile {h["low"]})')
            if h['navTop'] is not None: s.check(h['body'] <= h['navTop'] + 1, f'{w} : la carte ne passe pas sous la rangée ‹ › (bas {h["body"]}, rangée {h["navTop"]})')
        open_entry(pg, 's2'); h = haut(pg)
        mp = (h.get('meta') or '').split(' · ')
        s.check(len(mp) == 3 and len(mp[0]) > 3 and re.fullmatch(r'\d+/\d+', mp[1]) and mp[2].startswith('★ '),
                f'{where} : ligne « série · numéro · ★ rareté » ({h.get("meta")!r})')
        tot = pg.evaluate("fmtEur(collection.filter(x=>x.cardId==='sv05-030').reduce((a,x)=>a+entryValue(x)*(x.qty||1),0)).replace(/\\s/g,' ')")
        want = f'3 exemplaires · {tot} au total' if lang == 'fr' else f'3 copies · {tot} total'
        s.check(h.get('own') == want and h['ownBelow'], f'{where} : « {want} » sous la ligne d\'infos ({h.get("own")!r})')
        open_entry(pg, 'x1'); o = haut(pg).get('own') or ''
        s.check(o.startswith('2 exemplaires' if lang == 'fr' else '2 copies'), f'{where} : un exemplaire ×2 compte pour 2 ({o!r})')
        open_entry(pg, 'raw'); o = haut(pg).get('own') or ''
        s.check(o.startswith('1 exemplaire ·' if lang == 'fr' else '1 copy ·'), f'{where} : « 1 exemplaire » au singulier ({o!r})')
        pg.evaluate('closeModal()'); pg.evaluate("openCard('fr','sv09-099')"); pg.wait_for_selector('#modalRoot .sh-hero', timeout=20000); pg.wait_for_timeout(200)
        h = haut(pg); s.check(h.get('own') is None and not h.get('miss') and h['sameLine'], f'{where} : carte non possédée → pas de ligne d\'exemplaires ({h.get("own")!r})')
        s.errors(pg, where); ctx.close()
    # carte seulement dans la wishlist, Mode Safe (total caché, nombre gardé), nom très long jamais sous le ✕
    ctx, pg = s.page(320, 640, settings={'hidePrices': True}, coll=with_img([WISH] + EXTREME + [entry(70, uid='long', cardId=f'zz99-{LONG}', name=LONG)]), fakes=FAKES)
    open_entry(pg, 'w'); h = haut(pg); s.check(h.get('own') is None, f'haut : carte seulement dans la wishlist → pas de ligne d\'exemplaires ({h.get("own")!r})')
    open_entry(pg, 'x1'); h = haut(pg)
    s.check((h.get('own') or '').startswith('2 exemplaires') and '€' not in (h.get('own') or ''), f'haut Mode Safe : nombre gardé, total caché ({h.get("own")!r})')
    open_entry(pg, 'long'); h = haut(pg)   # fausse source : nom « Carte <fin de l'identifiant> »
    s.check('Dracaufeu-ex' in h.get('name', '') and not h.get('under') and h.get('nl', 99) < 40, f'haut : nom très long, il passe à la ligne sans aller sous le ✕ ({h})')
    s.errors(pg, 'haut safe'); ctx.close()

def rows(pg): return pg.evaluate("[...document.querySelectorAll('#modalRoot .sh-copy')].map(x=>x.dataset.copy)")
# vue d'ensemble des exemplaires (brief fiche-onglets.md, étape 2)
ENS = r"""()=>{const v=document.querySelector('#modalRoot .sh-ens');if(!v||getComputedStyle(v).display==='none')return {open:false};const R=x=>x.getBoundingClientRect();
 const it=[...v.querySelectorAll('[data-ens]')],rr=it.map(R),ok=v.querySelector('.sh-ens-ok'),ro=document.querySelector('#modalRoot .sh-roue');
 const pt=(x,y)=>{const e=document.elementFromPoint(x,y);return !!e&&v.contains(e)};
 const over=!ro?null:(b=>pt(b.left+b.width/2,b.top+b.height/2)&&pt(b.left+8,b.bottom-8))(R(ro));
 const on=it.filter(x=>x.classList.contains('on')),cs=on[0]&&getComputedStyle(on[0]);
 const cols=rr.filter(r=>Math.abs(r.top-rr[0].top)<2).length;
 return {open:true,order:it.map(x=>x.dataset.ens),cur:it.filter(x=>x.getAttribute('aria-current')==='true').map(x=>x.dataset.ens),on:on.map(x=>x.dataset.ens),
  ring:cs?cs.boxShadow+' | '+cs.outlineStyle+' '+cs.outlineColor:'',cols,over,title:(v.querySelector('#shEnsT')?.textContent||'').trim(),
  head:(v.querySelector('.sh-ens-head')?.innerText||'').replace(/\s+/g,' ').trim(),
  lbl:it.map(x=>x.innerText.replace(/\s+/g,' ').trim()),imgs:it.filter(x=>x.querySelector('img')).length,
  okIn:!!ok&&R(ok).bottom<=innerHeight&&R(ok).top>=0&&R(ok).right<=innerWidth,inW:rr.every(r=>r.left>=0&&r.right<=innerWidth+0.5),
  modal:v.getAttribute('role')==='dialog'&&v.getAttribute('aria-modal')==='true',focusIn:v.contains(document.activeElement),
  focus:document.activeElement?.dataset?.ens||''}}"""
def ens(pg): return pg.evaluate(f'({ENS})()')
def item_xy(pg, uid):
    b = pg.evaluate(f"(()=>{{const r=document.querySelector('#modalRoot [data-ens=\"{uid}\"]').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]}})()"); return b
def drag_item(pg, uid, to_uid):
    x, y = item_xy(pg, uid); tx, ty = item_xy(pg, to_uid)
    pg.mouse.move(x, y); pg.mouse.down()
    for k in range(1, 11): pg.mouse.move(x + (tx - x) * k / 10, y + (ty - y) * k / 10); pg.wait_for_timeout(16)
    pg.mouse.up(); pg.wait_for_timeout(450)
def hold_pile(pg, ms=560, dx=0):
    b = pg.evaluate("(()=>{const r=document.querySelector('#modalRoot .sh-roue').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2,r.width]})()")
    pg.mouse.move(b[0], b[1]); pg.mouse.down()
    if dx:
        for k in range(1, 7): pg.mouse.move(b[0] + b[2] * dx * k / 6, b[1]); pg.wait_for_timeout(16)
    pg.wait_for_timeout(ms); pg.mouse.up(); pg.wait_for_timeout(450)

def ensemble(s):
    ctx, pg = s.page(412, 780, coll=with_img(SAME), fakes=FAKES)
    g = tile(pg, 's1'); s.check(not g.get('miss'), 'ensemble : sans ordre choisi, la vignette est le 1er exemplaire ajouté (dessus du paquet)')
    open_entry(pg, 's1')
    s.check(rows(pg) == ['s1'], f'ensemble : liste « Mes exemplaires » retirée, seul l\'exemplaire affiché reste sous le paquet ({rows(pg)})')
    hint = pg.evaluate("document.querySelector('#modalRoot .sh-phint')?.textContent||''"); s.check('paquet' in hint, f'ensemble : phrase « Maintiens le paquet… » sous le paquet ({hint!r})')
    bt = pg.evaluate("(b=>b?{t:b.innerText.replace(/\\s+/g,' ').trim(),pop:b.getAttribute('aria-haspopup'),tag:b.tagName}:null)(document.querySelector('#modalRoot .sh-ensbtn'))")
    s.check(bt and bt['tag'] == 'BUTTON' and 'PSA 10' in bt['t'] and '1 / 3' in bt['t'] and bt['pop'] == 'dialog', f'ensemble : bouton « PSA 10 · 1 / 3 » entre les flèches ({bt})')
    s.check(not ens(pg)['open'], 'ensemble : fermée à l\'ouverture de la fiche')
    pg.click('#modalRoot .sh-ensbtn'); pg.wait_for_timeout(300); e = ens(pg)
    if s.check(e['open'], 'ensemble : le bouton compteur ouvre la vue d\'ensemble'):
        s.check(e['modal'] and e['focusIn'] and e['focus'] == 's1', f'ensemble : vraie fenêtre (dialog), focus sur l\'exemplaire affiché ({e["modal"]}, {e["focus"]!r})')
        s.check(e['title'] == 'Mes exemplaires (3)' and 'au total' in e['head'], f'ensemble : « Mes exemplaires (3) · … au total » ({e["head"]!r})')
        s.check(e['order'] == ['s1', 's2', 's3'] and e['cols'] == 3 and e['imgs'] == 3, f'ensemble : grille de 3 colonnes avec vignettes, dans l\'ordre du paquet ({e})')
        s.check('PSA 10' in e['lbl'][0] and 'CGC 9.5' in e['lbl'][1] and 'NM' in e['lbl'][2] and all('€' in x for x in e['lbl']), f'ensemble : note ou état et valeur de chaque exemplaire ({e["lbl"]})')
        s.check(e['cur'] == ['s1'] and e['on'] == ['s1'], f'ensemble : l\'exemplaire affiché est le seul marqué ({e["cur"]}, {e["on"]})')
        s.check('255, 203, 5' in e['ring'], f'ensemble : l\'exemplaire affiché est entouré de jaune ({e["ring"]})')
        s.check(e['over'] is True, 'ensemble : la vue d\'ensemble passe au-dessus du paquet (bug vu sur maquette)')
    pg.click('#modalRoot [data-ens="s3"]'); pg.wait_for_timeout(250); e = ens(pg)
    s.check(e['open'] and e['cur'] == ['s3'] and e['on'] == ['s3'], f'ensemble : toucher une carte la marque, la vue reste ouverte ({e.get("cur")})')
    pg.click('#modalRoot .sh-ens-ok'); pg.wait_for_timeout(300); r = roue(pg)
    s.check(not ens(pg)['open'] and r.get('cur') == 's3' and r.get('cnt') == '3 / 3' and rows(pg) == ['s3'], f'ensemble : OK → retour au paquet, la carte touchée dessus ({r.get("cur")}, {r.get("cnt")}, {rows(pg)})')
    hold_pile(pg); e = ens(pg)
    s.check(e['open'] and pg.locator('.imgfs').count() == 0, f'ensemble : appui long sur le paquet → vue d\'ensemble, sans ouvrir l\'image en grand ({e["open"]})')
    s.check(e.get('cur') == ['s3'], f'ensemble : ouverte sur l\'exemplaire affiché ({e.get("cur")})')
    drag_item(pg, 's3', 's1'); e = ens(pg)
    s.check(e['open'] and e['order'] == ['s3', 's1', 's2'], f'ensemble : glisser une carte la range, la vue reste ouverte ({e.get("order")})')
    s.check(pg.evaluate("collection.filter(x=>x.cardId==='sv05-030').sort(pileCmp).map(x=>x.uid)") == ['s3', 's1', 's2'], 'ensemble : nouvel ordre enregistré dans les exemplaires')
    s.check(e.get('cur') == ['s3'], f'ensemble : un rangement ne change pas l\'exemplaire affiché ({e.get("cur")})')
    pg.focus('#modalRoot [data-ens="s2"]'); pg.keyboard.press('Alt+ArrowLeft'); pg.wait_for_timeout(300); e = ens(pg)
    s.check(e['order'] == ['s3', 's2', 's1'] and e['focus'] == 's2', f'ensemble : Alt + ← range au clavier, le focus suit la carte ({e["order"]}, {e["focus"]!r})')
    pg.keyboard.press('Alt+ArrowDown'); pg.wait_for_timeout(300); s.check(ens(pg)['order'] == ['s3', 's1', 's2'], f'ensemble : Alt + ↓ aussi ({ens(pg)["order"]})')
    k = pg.evaluate("document.querySelector('#modalRoot [data-ens]').getAttribute('aria-keyshortcuts')||''"); s.check('Alt+ArrowUp' in k, f'ensemble : raccourci annoncé aux lecteurs d\'écran ({k!r})')
    pg.keyboard.press('ArrowRight'); pg.wait_for_timeout(100); s.check(ens(pg)['focus'] == 's2', f'ensemble : flèche → passe à la carte suivante ({ens(pg)["focus"]!r})')
    pg.keyboard.press('Enter'); pg.wait_for_timeout(200); s.check(ens(pg)['cur'] == ['s2'], f'ensemble : Entrée affiche la carte ({ens(pg)["cur"]})')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
    s.check(not ens(pg)['open'] and pg.locator('#modalRoot .sh').count() == 1 and roue(pg).get('cur') == 's2', 'ensemble : Échap ferme la vue d\'ensemble seulement, la fiche reste ouverte sur la carte choisie')
    hold_pile(pg, ms=120); s.check(not ens(pg)['open'], 'ensemble : appui court sur le paquet → pas de vue d\'ensemble')
    pg.evaluate("document.querySelector('.imgfs')?.remove()")
    hold_pile(pg, ms=500, dx=-0.6); s.check(not ens(pg)['open'] and roue(pg).get('cur') == 's3', f'ensemble : un glissé maintenu tourne le paquet sans ouvrir la vue ({roue(pg).get("cur")})')
    pg.evaluate('closeModal()'); pg.wait_for_timeout(300)
    s.check(not tile(pg, 's3').get('miss') and tile(pg, 's1').get('miss'), 'ensemble : la vignette de la Collection montre le dessus du paquet (s3)')
    pg.wait_for_timeout(800); pg.reload(); pg.wait_for_selector('#cgrid .tile', timeout=20000); open_entry(pg, 's3')
    pg.click('#modalRoot .sh-ensbtn'); pg.wait_for_timeout(300); s.check(ens(pg).get('order') == ['s3', 's1', 's2'], f'ensemble : ordre gardé après rechargement ({ens(pg).get("order")})')
    bad = pg.evaluate("[ 'x', -3, 1e12, 2.5, null, 7 ].map(o=>cleanEntry({uid:'z',cardId:'sv01-001',ord:o}).ord)")
    s.check(bad == [None, None, None, None, None, 7], f'ensemble : champ ord venu d\'une sauvegarde ou d\'un autre appareil nettoyé ({bad})')
    s.errors(pg, 'ensemble'); ctx.close()
    # un seul exemplaire gradé : ni bouton ni vue ; petit écran avec 12 exemplaires : tout tient, OK visible
    for lang in ('fr', 'en'):
        ctx, pg = s.page(320, 640, settings={'lang': lang}, coll=with_img(COLL + EXTREME), fakes=FAKES)
        open_entry(pg, 'g0'); s.check(pg.locator('#modalRoot .sh-ensbtn').count() == 0, f'ensemble {lang} : un seul exemplaire → pas de bouton')
        hold_pile(pg); s.check(not ens(pg)['open'], f'ensemble {lang} : un seul exemplaire → l\'appui long n\'ouvre rien')
        pg.evaluate("document.querySelector('.imgfs')?.remove()")
        open_entry(pg, 'm4'); pg.click('#modalRoot .sh-ensbtn'); pg.wait_for_timeout(300); e = ens(pg)
        s.check(e['open'] and len(e['order']) == 12 and e['cols'] == 3 and e['inW'] and e['okIn'], f'ensemble 320 {lang} : 12 exemplaires sur 3 colonnes, dans l\'écran, OK visible ({e})')
        s.check(e['over'] is True, f'ensemble 320 {lang} : au-dessus du paquet')
        for th in ('dark', 'light'):   # audit d'accessibilité de la vue ouverte (contrastes, noms, zones de toucher), dans les 2 thèmes
            pg.evaluate(f"document.documentElement.dataset.theme='{th}'"); pg.wait_for_timeout(150); out = [f'[{c}] {m}' for c, m in pg.evaluate(AUDIT)]
            s.check(not out, f'ensemble 320 {lang} {th} : audit de la vue d\'ensemble' + ('' if not out else ' — ' + ' | '.join(out)[:600]))
        s.check(pg.evaluate("(o=>!o||o.scrollWidth<=o.clientWidth+1)(document.getElementById('ov'))"), f'ensemble 320 {lang} : pas de défilement de côté')
        s.check(pg.evaluate("(g=>g.scrollHeight<=g.clientHeight+1||getComputedStyle(g).overflowY!=='visible')(document.querySelector('#modalRoot .sh-ens-grid'))"), f'ensemble 320 {lang} : la grille défile si elle ne tient pas')
        s.errors(pg, f'ensemble {lang}'); ctx.close()

# onglets « Cet exemplaire » / « Marché » (brief fiche-onglets.md, étape 3)
TABS = r"""()=>{const q=s=>document.querySelector('#modalRoot '+s),R=x=>x.getBoundingClientRect(),vis=x=>!!x&&x.checkVisibility()&&R(x).height>0;   // affichage réel : un display du CSS l'emporte sur l'attribut hidden
 const tabs=[...document.querySelectorAll('#modalRoot [role=tab]')],pc=q('#shPanC'),pm=q('#shPanM'),tl=q('[role=tablist]'),cta=q('.sheet-cta');
 const low=cta?Math.min(innerHeight,R(cta).top):innerHeight,ex=q('#shPanC .sh-copy');
 return {tabs:tabs.map(x=>x.textContent.trim()),sel:tabs.filter(x=>x.getAttribute('aria-selected')==='true').map(x=>x.dataset.tab),
  ti:tabs.map(x=>x.tabIndex),ctl:tabs.map(x=>{const p=document.getElementById(x.getAttribute('aria-controls')||'');return !!p&&p.getAttribute('role')==='tabpanel'&&p.getAttribute('aria-labelledby')===x.id}),
  copyVis:vis(pc),mktVis:vis(pm),focus:document.activeElement?.dataset?.tab||'',
  tlBot:tl?Math.round(R(tl).bottom):null,low:Math.round(low),pcH:pc?Math.round(R(pc).height):0,pmH:pm?Math.round(R(pm).height):0,
  copy:ex?.dataset.copy||'',copyTxt:pc?pc.innerText.replace(/\s+/g,' ').trim():'',edit:(q('#shPanC [data-edit]')?.innerText||'').trim(),
  gcIn:!!q('#shPanC [data-gcgo]'),gcU:[...document.querySelectorAll('#modalRoot #shPanC [data-gcgo]')].map(x=>x.dataset.gcgo),gcOut:[...document.querySelectorAll('#modalRoot [data-gcgo]')].filter(x=>!x.closest('#shPanC')).length,
  price:vis(q('.sh-price')),sold:vis(q('.sh-sold')),wish:vis(q('.sh-wish')),wishInMkt:!!q('#shPanM .sh-wish'),
  det:(q('.sh-pdet summary span')?.textContent||'').trim(),illuIn:!!q('.sh-pdet .sh-illu'),illuOut:[...document.querySelectorAll('#modalRoot .sh-illu')].filter(x=>!x.closest('.sh-pdet')).length,
  add:!!q('#shAdd')}}"""
def tabs(pg): return pg.evaluate(f'({TABS})()')

def onglets(s):
    same = [dict(e) for e in SAME] + [entry(34, uid='s4', cardId='sv05-030')]; same[2].update(buy=20, date='2026-11-02')   # 2 non gradés : la vérification ne montre que le sien
    ctx, pg = s.page(412, 780, coll=with_img(same + [WISH, entry(80, uid='solo', cardId='sv07-080', buy=5, date='2026-11-03')]), fakes=FAKES)
    open_entry(pg, 's1'); o = tabs(pg)
    s.check(o['tabs'] == ['Cet exemplaire', 'Marché'] and o['sel'] == ['copy'], f'onglets : « Cet exemplaire » et « Marché », le premier ouvert ({o["tabs"]}, {o["sel"]})')
    s.check(all(o['ctl']) and o['ti'] == [0, -1], f'onglets : vrais onglets pour les lecteurs d\'écran (tab ↔ tabpanel, un seul atteignable par Tab) ({o["ctl"]}, {o["ti"]})')
    s.check(o['copyVis'] and not o['mktVis'], f'onglets : seul le contenu de l\'onglet ouvert est affiché ({o["copyVis"]}, {o["mktVis"]})')
    s.check(o['tlBot'] is not None and o['tlBot'] <= o['low'], f'onglets : visibles sans défiler à 412 × 780 (bas des onglets {o["tlBot"]}, écran utile {o["low"]})')
    s.check(o['copy'] == 's1' and 'PSA 10' in o['copyTxt'] and 'Valeur' in o['copyTxt'], f'onglets : « Cet exemplaire » = l\'exemplaire du dessus, note et valeur ({o["copy"]}, {o["copyTxt"][:120]!r})')
    s.check(o['edit'] == 'Modifier', f'onglets : bouton « Modifier » dans l\'onglet ({o["edit"]!r})')
    s.check(not o['gcIn'] and not o['gcOut'], 'onglets : exemplaire gradé → pas de « Vérifier pour la gradation »')
    s.check(o['pcH'] <= o['low'] - 60, f'onglets : « Cet exemplaire » tient sur un écran ({o["pcH"]} px)')
    # retour de l'utilisateur (9 déc., v-180) : léger décalage quand le paquet tourne avec « Cet exemplaire » ouvert (gradé sans bloc de
    # gradation, non gradé avec) → l'onglet garde la hauteur du plus grand exemplaire, la fiche ne bouge pas, même descendue en bas
    pg.evaluate("document.getElementById('ov').scrollTop=9999"); pg.wait_for_timeout(150)
    seen = []
    for k in range(4):
        seen.append(pg.evaluate("(()=>{const R=s=>Math.round(document.querySelector('#modalRoot '+s).getBoundingClientRect().top);return [R('.sh-hero'),R('.sh-tabs'),Math.round(document.querySelector('#modalRoot #shPanC').getBoundingClientRect().height)]})()"))
        pg.click('#modalRoot .sh-next'); pg.wait_for_timeout(450)
    pg.click('#modalRoot [data-tab=mkt]'); pg.wait_for_timeout(150); pm = tabs(pg)['pmH']; pg.click('#modalRoot [data-tab=copy]'); pg.wait_for_timeout(150)
    s.check(seen[0][2] <= pm, f'onglets : paquet mélangé, « Cet exemplaire » pas plus haut que « Marché » ({seen[0][2]} ≤ {pm} px)')
    s.check(len({tuple(x) for x in seen}) == 1, f'onglets : faire tourner le paquet avec « Cet exemplaire » ouvert ne décale rien (paquet, onglets, hauteur) ({seen})')
    pg.evaluate("document.getElementById('ov').scrollTop=0"); pg.wait_for_timeout(100)
    pg.click('#modalRoot .sh-next'); pg.wait_for_timeout(400); pg.click('#modalRoot .sh-next'); wait_cnt(pg, '3 / 4'); o = tabs(pg)
    s.check(o['copy'] == 's3' and o['gcU'] == ['s3'] and not o['gcOut'], f'onglets : le paquet tourne → l\'onglet montre le nouvel exemplaire, avec sa vérification pour la gradation ({o["copy"]}, {o["gcIn"]})')
    t3 = o['copyTxt']; s.check('NM' in t3 and 'Payé' in t3 and 'Gain' in t3 and 'Acheté le' in t3 and '2 nov. 2026' in t3, f'onglets : état, acheté le, valeur / payé / gain ({t3[:200]!r})')
    pg.click('#modalRoot [role=tab][data-tab=mkt]'); pg.wait_for_timeout(200); o = tabs(pg)
    s.check(o['sel'] == ['mkt'] and o['mktVis'] and not o['copyVis'] and o['ti'] == [-1, 0], f'onglets : toucher « Marché » l\'ouvre ({o["sel"]})')
    s.check(o['price'] and o['sold'] and o['det'] == 'Plus de détails', f'onglets : Marché = prix, ventes eBay, « Plus de détails » ({o["price"]}, {o["sold"]}, {o["det"]!r})')
    s.check(o['pmH'] <= o['low'] - 60, f'onglets : « Marché » tient sur un écran ({o["pmH"]} px)')
    s.check(o['illuIn'] and not o['illuOut'], 'onglets : l\'illustrateur est dans « Plus de détails »')
    pg.focus('#modalRoot [role=tab][data-tab=mkt]'); pg.keyboard.press('ArrowLeft'); pg.wait_for_timeout(150); o = tabs(pg)
    s.check(o['sel'] == ['copy'] and o['focus'] == 'copy' and o['copyVis'], f'onglets : flèche ← du clavier → onglet précédent, avec le focus ({o["sel"]}, {o["focus"]!r})')
    pg.keyboard.press('End'); pg.wait_for_timeout(150); s.check(tabs(pg)['sel'] == ['mkt'], 'onglets : touche Fin → dernier onglet')
    pg.click('#modalRoot .sh-ensbtn'); pg.wait_for_timeout(300); pg.click('#modalRoot .sh-ens-ok'); pg.wait_for_timeout(300)
    s.check(tabs(pg)['sel'] == ['mkt'], 'onglets : l\'onglet choisi reste ouvert après la vue d\'ensemble')
    pg.click('#modalRoot [role=tab][data-tab=copy]'); pg.click('#modalRoot #shPanC [data-edit]'); pg.wait_for_timeout(300)
    s.check(pg.locator('#modalRoot #shPanC .sh-editor[data-ed="s3"]').count() == 1, 'onglets : « Modifier » ouvre la modification dans l\'onglet')
    pg.evaluate("document.querySelector('#modalRoot .sh-editor [name=notes]').value='Échangée'"); pg.click('#modalRoot .sh-editor [type=submit]'); pg.wait_for_timeout(400)
    o = tabs(pg); s.check('Échangée' in o['copyTxt'] and o['sel'] == ['copy'] and o['copy'] == 's3', f'onglets : modification enregistrée, l\'onglet reste sur l\'exemplaire ({o["copy"]}, {o["copyTxt"][-60:]!r})')
    open_entry(pg, 'solo'); o = tabs(pg)
    # retour de l'utilisateur (9 déc., v-180) : avec « Cet exemplaire », la page bougeait un peu de haut en bas sous le doigt, pas avec « Marché »
    # (bloc de gradation avec 3 lignes d'explication) → l'onglet n'est jamais plus haut que « Marché », même non gradé avec date et prix d'achat
    pg.click('#modalRoot [data-tab=mkt]'); pg.wait_for_timeout(150); pm = tabs(pg)['pmH']; pg.click('#modalRoot [data-tab=copy]'); pg.wait_for_timeout(150)
    s.check(0 < tabs(pg)['pcH'] <= pm, f'onglets : « Cet exemplaire » (non gradé, acheté, à vérifier) pas plus haut que « Marché » ({tabs(pg)["pcH"]} ≤ {pm} px)')
    s.check(o['tabs'] == ['Cet exemplaire', 'Marché'] and o['copy'] == 'solo' and o['gcIn'], f'onglets : un seul exemplaire → mêmes onglets ({o["tabs"]})')
    pg.evaluate('closeModal()'); pg.evaluate("openCard('fr','sv09-099')"); pg.wait_for_selector('#modalRoot .sh-hero', timeout=20000); pg.wait_for_timeout(200); o = tabs(pg)
    s.check(not o['tabs'] and o['price'] and o['sold'] and o['add'], f'onglets : carte non possédée → pas d\'onglets, le marché directement ({o["tabs"]}, prix {o["price"]})')
    open_entry(pg, 'w'); o = tabs(pg)
    s.check(not o['tabs'] and o['wish'] and o['price'], f'onglets : carte seulement dans la wishlist → marché et wishlist, sans onglets ({o["tabs"]}, {o["wish"]})')
    s.errors(pg, 'onglets'); ctx.close()
    ctx, pg = s.page(412, 780, coll=with_img(SAME + [dict(WISH, cardId='sv05-030', uid='ws')]), fakes=FAKES)
    open_entry(pg, 's1'); pg.click('#modalRoot [role=tab][data-tab=mkt]'); pg.wait_for_timeout(200); o = tabs(pg)
    s.check(o['wish'] and o['wishInMkt'], 'onglets : possédée et dans la wishlist → la wishlist est dans « Marché »')
    s.errors(pg, 'onglets wishlist'); ctx.close()
    for vw, lang in ((360, 'en'), (360, 'fr'), (320, 'fr')):   # petits écrans : l'explication de la gradation ne rallonge pas l'onglet
        ctx, pg = s.page(vw, 780, settings={'lang': lang}, coll=with_img([entry(80, uid='solo', cardId='sv07-080', buy=5, date='2026-11-03')]), fakes=FAKES)
        open_entry(pg, 'solo'); pc = tabs(pg)['pcH']; pg.click('#modalRoot [data-tab=mkt]'); pg.wait_for_timeout(150); pm = tabs(pg)['pmH']
        s.check(0 < pc <= pm, f'onglets {vw} {lang} : « Cet exemplaire » pas plus haut que « Marché » ({pc} ≤ {pm} px)')
        s.errors(pg, f'onglets {vw} {lang}'); ctx.close()

# teinte attendue (degrés HSL) du texte de chaque société ; None = gris (saturation faible)
HUES = {'PSA': (345, 15), 'CGC': (200, 240), 'BGS': None, 'CCC': (160, 190), 'PCA': (255, 290), 'Collect Aura': (25, 50), 'Maison X': None}

def couleurs(s):
    ctx, pg = s.page(coll=with_img(COLL), fakes=FAKES)
    seen = {}
    for i, co in enumerate(COS):
        open_entry(pg, f'g{i}'); g = slab(pg)
        if not s.check(not g.get('miss'), f'couleurs {co} : boîtier dans la fiche'): continue
        h, sat, l = hls(g['fg']); want = HUES[co]
        ok = sat < 0.15 if want is None else sat > 0.3 and (want[0] <= h <= want[1] if want[0] < want[1] else h >= want[0] or h <= want[1])
        s.check(ok and hls(g['bg'])[2] > 0.75 and l < 0.4, f'couleurs {co} : texte foncé de la bonne teinte sur fond clair ({g["fg"]} sur {g["bg"]})')
        seen[co] = (g['bg'], g['fg'])
        b = pg.evaluate("(()=>{const x=document.querySelector('.sh-copy .gbadge'),c=getComputedStyle(x),r=x.getBoundingClientRect(),"
                        "l=x.parentElement.getBoundingClientRect();return {bg:c.backgroundColor,fg:c.color,pos:c.position,in:r.top>=l.top-2&&r.bottom<=l.bottom+2}})()")
        s.check((b['bg'], b['fg']) == seen[co], f'couleurs {co} : même couleur pour la note de la liste ({b["fg"]} sur {b["bg"]})')
        s.check(b['pos'] == 'static' and b['in'], f'couleurs {co} : la note de la liste reste dans sa ligne ({b["pos"]})')
    s.check(len(set(seen.values())) == len(COS), f'couleurs : une couleur différente par société, inconnue comprise ({len(set(seen.values()))}/{len(COS)})')
    s.check(seen.get('BGS') != seen.get('Maison X'), 'couleurs : BGS (anthracite) ≠ société inconnue (neutre)')
    s.errors(pg, 'couleurs'); ctx.close()

def extreme(s):
    for lang in ('fr', 'en'):
        ctx, pg = s.page(320, 640, settings={'lang': lang}, coll=with_img(EXTREME), fakes=FAKES)
        g = tile(pg, 'm0'); s.check(g.get('txt') == '9+' and g.get('fit'), f'extrême 320 {lang} : 12 exemplaires gradés → « 9+ » qui tient dans l\'étoile ({g.get("txt")!r})')
        x = tile(pg, 'x1'); s.check(x.get('txt') == '2' and x.get('fit'), f'extrême 320 {lang} : un exemplaire ×2 compte pour 2 ({x.get("txt")!r})')
        s.check(pg.evaluate('document.documentElement.scrollWidth<=innerWidth'), f'extrême 320 {lang} : pas de défilement horizontal')
        open_entry(pg, 'x1'); g = slab(pg); slab_ok(s, g, f'extrême 320 {lang} Collect Aura')
        s.check('Collect Aura 10' in g.get('txt', ''), f'extrême : « Collect Aura 10 » entier ({g.get("txt")!r})')
        open_entry(pg, 'm11'); r = roue(pg); s.check(r.get('n') == 12 and r.get('cnt') == '12 / 12', f'extrême : roue de 12 exemplaires ouverte sur le dernier ({r.get("cnt")})')
        s.check(pg.evaluate("(o=>!o||o.scrollWidth<=o.clientWidth+1)(document.getElementById('ov'))"), f'extrême 320 {lang} : la fiche ne défile pas de côté')
        s.errors(pg, f'extreme {lang}'); ctx.close()

def ecrans(s):
    data = with_img(COLL + SAME + EXTREME + [entry(60, uid='op', cardId='op:OP01-001', name='Luffy', grade={'co': 'BGS', 'g': '9.5'})])   # 2 jeux : sélecteur de jeu affiché
    for vw, vh in ((320, 640), (412, 915), (1366, 800)):
        for th in ('dark', 'light'):
            for lang, safe in (('fr', False), ('en', True)):
                where = f'{vw} {th} {lang}' + (' Safe' if safe else '')
                ctx, pg = s.page(vw, vh, settings={'lang': lang, 'theme': th, 'hidePrices': safe}, coll=data, fakes=FAKES)
                h = {tile(pg, u)['h'] for u in ('g0', 'raw', 's1')}
                if max(h) - min(h) >= 1: s.check(False, f'{where} : vignettes gradées et normales alignées ({sorted(h)})')
                d = align(pg, 's1')
                if d is None or abs(d) > 2: s.check(False, f'{where} : étoile centrée sous le compteur (écart {d} px)')
                out = set()
                for y in range(0, pg.evaluate('document.documentElement.scrollHeight'), vh // 2):   # étoiles visibles en faisant défiler la grille
                    pg.evaluate(f'scrollTo(0,{y})'); pg.wait_for_timeout(60)
                    out |= {f'[{c}] {m}' for c, m in pg.evaluate(AUDIT) if 'gstar' in m or c == 'CONTRAST'}
                pg.evaluate('scrollTo(0,0)')
                for uid in ('s2', 'g5', 'x1'):
                    open_entry(pg, uid); g = slab(pg); gg = roue(pg).get('geo', {})
                    if not (gg.get('below') and gg.get('inside')) or (vw < 800 and gg.get('wr', 0) < 0.55): s.check(False, f'{where} {uid} : carte assez grande et flèches sous le paquet ({gg})')
                    if g.get('miss') or g['overlap'] or not g['fit'] or g['bad'] or not g['inside'] or abs(g['side'][0] - g['side'][1]) > 1.5 or max(g['side']) > 12: s.check(False, f'{where} {uid} : boîtier correct dans la fiche ({g})')
                    elif safe: s.check(any(c.isdigit() for c in g['txt']), f'{where} {uid} : la note reste visible en Mode Safe')
                    out |= {f'[{c}] {m}' for c, m in pg.evaluate(AUDIT)}
                    if pg.locator('#modalRoot [data-tab=mkt]').count():   # onglet Marché aussi (étape 3)
                        pg.click('#modalRoot [data-tab=mkt]'); pg.wait_for_timeout(120); out |= {f'[{c}] {m} (Marché)' for c, m in pg.evaluate(AUDIT)}
                s.check(not out, f'{where} : audit des étoiles, de la roue et du boîtier' + ('' if not out else ' — ' + ' | '.join(sorted(out))[:700]))
                s.errors(pg, where); ctx.close()

def body(s, only):
    for name, f in (('vignette', vignette), ('meme', meme), ('roue', roue_t), ('haut', haut_t), ('ensemble', ensemble), ('onglets', onglets), ('couleurs', couleurs), ('extreme', extreme), ('ecrans', ecrans)):
        if only in (None, name): f(s)

SABOTAGES = {
    'pas-d-etoile': {'css': '.gstar{display:none!important}', 'only': 'vignette'},
    'etoile-haut': {'css': '.gstar{bottom:auto!important;top:6px!important}', 'only': 'vignette'},
    'etoile-sans-nom': {'js': [('<span class="gstar" role="img" aria-label="${esc(t(\'graded_n\',{n:nG}))}"', '<span class="gstar"')], 'only': 'vignette'},
    'nombre-pour-un': {'js': [("nG>9?'9+':nG>1?nG:''", "nG>9?'9+':nG")], 'only': 'vignette'},
    'boitier-grille': {'css': '.tile:has(.gstar) .img{margin-top:24px}', 'only': 'vignette'},   # vignette gradée plus haute (v-171)
    'etoile-decalee': {'css': '.gstar{left:9px!important}', 'only': 'meme'},
    'vignettes-doublees': {'js': [('return !seenK.has(k)&&seenK.add(k)', 'return true')], 'only': 'meme'},   # capture du 8 déc. : 2 vignettes Mew
    'etoile-si-grade': {'js': [('opts.wish?0:gradedCounts().get(copyKey(e))||0', "opts.wish||!e.grade?.co?0:gradedCounts().get(copyKey(e))||0")], 'only': 'meme'},
    'prix-un-seul': {'js': [('fmtEur(opts.wish?v:gv.v)', 'fmtEur(v)')], 'only': 'meme'},
    'compte-non-grades': {'js': [('if(x.grade?.co&&x.status!==\'wish\')', "if(x.status!=='wish')")], 'only': 'meme'},
    'roue-au-debut': {'js': [("sl.findIndex(x=>x.dataset.slide===(st.slide||st.focus))", "sl.findIndex(x=>x.dataset.slide===st.slide)")], 'only': 'roue'},
    'sans-boitier': {'js': [('c.grade?.co?`<div class="slab-f"', '0?`<div class="slab-f"')], 'only': 'roue'},
    'liste-ne-suit-pas': {'js': [("if(cur&&!st.editing&&cur.firstElementChild?.dataset.copy!==u)", "if(0)")], 'only': 'roue'},
    'pas-de-boucle': {'js': [('go(Math.round(pos)+ +b.dataset.roue)', 'go(Math.max(0,Math.min(n-1,Math.round(pos)+ +b.dataset.roue)))')], 'only': 'roue'},
    'sans-elan': {'js': [('pos-was.vx*160/W()', 'pos')], 'only': 'roue'},
    # trouvé en codant la pile (8 déc.) : les cartes passaient au-dessus des flèches ‹ ›, impossibles à toucher
    'fleches-sous-pile': {'css': '.sh-roue{isolation:auto!important}', 'only': 'roue'},
    'reduit-anime': {'js': [('if(reduce()){pos=t;settle();return}', '')], 'only': 'roue'},
    'derriere-lu': {'js': [("on?el.removeAttribute('aria-hidden'):el.setAttribute('aria-hidden','true')", '0')], 'only': 'roue'},
    'sans-maintien': {'js': [('openEns()},400)', 'openEns()},0)')], 'only': 'ensemble'},
    'ordre-perdu': {'js': [('if(c.ord!==i){c.ord=i;c.upd=now}', '')], 'only': 'ensemble'},
    'ord-non-nettoye': {'js': [('if(e.ord!=null&&!(Number.isInteger', 'if(0&&e.ord!=null&&!(Number.isInteger')], 'only': 'ensemble'},
    'vignette-tri': {'js': [('if(!r||pileCmp(e,r)<0)top.set(k,e)', 'if(!r)top.set(k,e)')], 'only': 'ensemble'},
    # bug vu sur la maquette C (8 déc.) : la vue d'ensemble passait sous le paquet
    'ensemble-sous-paquet': {'css': '.sh-ens{z-index:1!important}.sh-roue{isolation:auto!important}', 'only': 'ensemble'},
    'deux-colonnes': {'css': '.sh-ens-grid{grid-template-columns:1fr 1fr!important}', 'only': 'ensemble'},
    'sans-contour': {'css': '.sh-ens-it.on{box-shadow:none!important;outline:none!important}', 'only': 'ensemble'},
    'echap-ferme-fiche': {'js': [("e.preventDefault();e.stopPropagation();closeEns()", "closeEns()")], 'only': 'ensemble'},
    'toucher-ferme': {'js': [("st.slide=it.dataset.ens;markEns()", "st.slide=it.dataset.ens;closeEns()")], 'only': 'ensemble'},
    'clavier-sans-focus': {'js': [("m.querySelector(`[data-ens=\"${u}\"]`)?.focus()", "0")], 'only': 'ensemble'},
    'pas-de-clavier': {'js': [('<div class="sh-roue" tabindex="0"', '<div class="sh-roue"')], 'only': 'roue'},   # roue impossible à atteindre au clavier
    # v-169 : l'image gardait sa hauteur naturelle → bas de la carte coupé, vu sur les captures du 7 déc.
    'carte-coupee': {'css': '.sh-slide .slab-f .sh-img{position:static!important;width:100%!important;height:auto!important}', 'only': 'roue'},
    'carte-a-gauche': {'css': '.sh.compact .slab-f .sh-img{width:85%!important;right:auto!important}', 'only': 'roue'},   # capture du 8 déc.
    'bords-larges': {'css': '.slab-f{padding:0 12px 12px!important}', 'only': 'roue'},
    'bande-sur-image': {'css': '.slab-l{position:absolute!important;top:0;left:0;right:0}', 'only': 'roue'},
    'couleur-unique': {'css': '[data-co]{--gb:#fde2e2!important;--gf:#9b1c1c!important}', 'only': 'couleurs'},
    'fiche-absolue': {'css': '.sh-copy .gbadge{position:absolute}', 'only': 'couleurs'},
    'texte-coupe': {'css': '.slab-g{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:40px}', 'only': 'extreme'},
    'neuf-plus': {'js': [("nG>9?'9+'", "nG>99?'99+'")], 'only': 'extreme'},
    'contraste': {'css': '[data-co=CGC]{--gf:#8ab4f8!important}', 'only': 'ecrans'},
    # trouvé le 7 déc. (données multi-jeux) : les nombres du sélecteur de jeu à 75 % d'opacité, contraste 3,5:1
    'compteur-jeux-pale': {'css': '.gv-b em{opacity:.75}', 'only': 'ecrans'},
    'safe-cache': {'css': 'html[data-priv] .slab-g{display:none}', 'only': 'ecrans'},
    # brief fiche-onglets.md (étape 1) : maquettes A et B, bas du boîtier rogné ; nom sous le paquet (fiche v-177)
    'carte-rognee': {'css': '.sh-imgw{overflow:hidden!important}', 'only': 'haut'},
    'nom-sous-paquet': {'css': '.sh-top{order:5}.sh{display:flex!important;flex-direction:column}', 'only': 'haut'},
    'nom-sous-croix': {'css': '.sh-name{margin-right:0!important}', 'only': 'haut'},
    'compte-lignes': {'js': [("nOwn=cs.reduce((a,x)=>a+(x.qty||1),0)", "nOwn=cs.reduce((a,x)=>a+1,0)")], 'only': 'haut'},
    'onglets-tous-visibles': {'js': [("${st.tab==='mkt'?'':' hidden'}", "")], 'only': 'onglets'},
    'onglets-non-possedee': {'js': [("const tabbed=cs.length>0", "const tabbed=true")], 'only': 'onglets'},
    'onglets-sans-clavier': {'js': [("if(e.key==='ArrowLeft'||e.key==='ArrowRight'||e.key==='Home'||e.key==='End')", "if(0)")], 'only': 'onglets'},
    'onglet-oublie': {'js': [("st.tab=b.dataset.tab;", "")], 'only': 'onglets'},
    'onglet-cache-visible': {'css': '.sh-tabp[hidden]{display:block!important}', 'only': 'onglets'},
    'explication-longue': {'css': '.sh-cur .gc-intro::after{content:" Mesure le centrage du recto et du verso, et regarde les bords et les coins avant d’envoyer la carte."}', 'only': 'onglets'},
    'onglet-hauteur-variable': {'js': [("pc.style.minHeight=h+'px'", "0")], 'only': 'onglets'},
    'gradation-partout': {'js': [("gcTopBlock([c])", "gcTopBlock(copies())")], 'only': 'onglets'},
    'fleche-sans-nom': {'js': [('data-roue="1" aria-label="${esc(t(\'next_copy\'))}" title="${esc(t(\'next_copy\'))}"', 'data-roue="1"')], 'only': 'roue'},
}

if __name__ == '__main__':
    main('Cartes gradées : étoile et roue des exemplaires (boitier_t)', body, SABOTAGES)
