# Scan en mode document (v1, 2 déc. 2026) : photos fabriquées (tests/cartes_synth.py), faux lecteur de texte, fausse caméra.
#   python3 tests/scan_document_t.py [--slow] [--selftest] [--only <partie>]
# coins   : 3 jeux × 2 cartes × 10 situations (fonds, rotation, perspective, grain, flou, reflet, à l'envers, toploader) : coins à
#           quelques pixels près ; photo sans carte : rien ; boîtier gradé : jamais pris pour une carte
# etui    : retour du 3 déc. (carte à bordure argent dans un étui rigide sur du bois clair, rebord de l'étui plus sombre que le fond,
#           pochette à bord noir) : 3 jeux × 2 cartes × 3 poses, en photo (400 px) et en direct (320 px) : la carte, jamais l'étui ni un
#           mélange carte + étui (aussi des cartes Pokémon à bordure jaune) ; carte au bord orangé sur du bois foncé, sans étui : la carte entière
# image   : reconnaissance par l'image sur la carte redressée (chemin de tools/phash.mjs : bug du 1er déc., page servie depuis /)
# flux    : lecture limitée aux zones du nom et du numéro, nouvel essai avec la carte retournée (et seulement si rien n'est trouvé)
# qualite : photo floue / reflet → raison + « Reprendre » / « Continuer quand même » / « Ajuster les coins » ; photo nette : rien
# coins_main : pas de carte trouvée → 4 poignées (doigt + loupe, clavier, Recentrer, Valider) ; « Ajuster les coins » sur demande
# direct  : fausse caméra (canvas.captureStream) : carte immobile → photo seule, carte qui bouge → pas de photo, option coupée →
#           déclencheur, caméra arrêtée à la fermeture et en arrière-plan, caméra refusée → import, conseils, 3 jeux, chaque conseil vu
# fluide  : processeur ×6 : l'analyse saute des images au lieu de bloquer la page
# reglages: interrupteur « Photo automatique au scan »
# ecrans  : caméra en direct et coins à la main, petit téléphone / téléphone / PC × sombre / clair × FR / EN : rien ne déborde,
#           boutons ≥ 24 px atteignables
import base64, io, random
import numpy as np
from PIL import Image, ImageDraw
from commun import Suite, main, SLOW
import cartes_synth as cs

def b64(b): return base64.b64encode(b).decode()
def jpeg(im):
    o = io.BytesIO(); im.convert('RGB').save(o, 'JPEG', quality=90); return o.getvalue()

def noise_photo():   # pas de carte : du grain
    random.seed(4); im = Image.new('RGB', (420, 588)); im.putdata([(random.randint(60, 200),) * 3 for _ in range(420 * 588)]); return jpeg(im)
def plain_photo():   # fond sombre uni, sans carte
    return jpeg(Image.fromarray(np.clip(cs.background('sombre', 1200, 1600, 5), 0, 255).astype(np.uint8)))
def slab_photo():    # boîtier gradé (plastique transparent, ≈ 0,59) avec son étiquette, la carte à l'intérieur
    W, H = 1500, 2000; out = Image.fromarray(np.clip(cs.background('sombre', W, H, 6), 0, 255).astype(np.uint8)).convert('RGBA')
    sw, sh = 960, 1630; x0, y0 = (W - sw) // 2, (H - sh) // 2
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([x0, y0, x0 + sw, y0 + sh], 30, fill=(255, 255, 255, 34), outline=(240, 240, 245, 230), width=10)   # plastique transparent
    d.rectangle([x0 + 40, y0 + 40, x0 + sw - 40, y0 + 260], fill=(240, 240, 235, 255))
    d.text((x0 + 80, y0 + 110), 'PSA 10  GEM MINT', fill=(200, 30, 30, 255))
    out = Image.alpha_composite(out, lay)
    card = cs.card_img(cs.cards('pk', 1)[0], 'pk'); ch = sh - 260 - 120; cw = int(ch * 63 / 88)
    card = card.resize((cw, ch)); cx0, cy0 = (W - cw) // 2, y0 + 300
    out.alpha_composite(card, (cx0, cy0))
    C = [(cx0, cy0), (cx0 + cw, cy0), (cx0 + cw, cy0 + ch), (cx0, cy0 + ch)]
    return jpeg(out), C

def photo(game, cond, i=0, **over):
    c = cs.cards(game, 2)[i]; name, kw = [x for x in cs.CONDITIONS if x[0] == cond][0]
    b, dst = cs.photo(cs.card_img(c, game), seed=c['seed'] * 10 + 1, fmt='JPEG', **{**kw, **over}); return b, dst, c

# fausse caméra, faux lecteur de texte (il note la taille de chaque zone lue), et la photo passée au navigateur en base64
INIT = r"""
window.__b64img=async b=>{const r=Uint8Array.from(atob(b),c=>c.charCodeAt(0)),i=new Image();
  await new Promise((a,z)=>{i.onload=a;i.onerror=z;i.src=URL.createObjectURL(new Blob([r],{type:'image/jpeg'}))});return i};
window.__b64file=b=>new File([Uint8Array.from(atob(b),c=>c.charCodeAt(0))],'photo.jpg',{type:'image/jpeg'});
window.__zones=[];window.__ocr='noise';
window.Tesseract={createWorker:async()=>{let wl='';return{setParameters:async p=>{wl=p.tessedit_char_whitelist||''},terminate:async()=>{},
  recognize:async c=>{__zones.push([c.width,c.height]);const top=!wl;let tx='a , xq ~';
    if(__ocr==='pk')tx=top?'Carte 5  PV 60':'005/165';
    if(__ocr==='mgflip'&&top){window.__tops=(window.__tops||0)+1;tx=__tops===1?'Lightning Bolt':'Zzyx Qwerty'}return{data:{text:tx}}}}}};
HTMLInputElement.prototype.click=function(){if(this.type==='file'){window.__camera=this.id;return}return HTMLElement.prototype.click.call(this)};
window.__cam={mode:'stable',img:null,calls:0,tracks:[],c:null};
if(navigator.mediaDevices)navigator.mediaDevices.getUserMedia=async c=>{__cam.calls++;__cam.c=c;
  if(__cam.mode==='deny')throw new DOMException('refusée','NotAllowedError');
  const cv=document.createElement('canvas');cv.width=720;cv.height=960;const x=cv.getContext('2d');
  const draw=()=>{const dx=__cam.mode==='move'?(Math.random()-.5)*80:0;x.fillStyle='#000';x.fillRect(0,0,720,960);if(__cam.img)x.drawImage(__cam.img,dx,0,720,960)};
  draw();setInterval(draw,40);const s=cv.captureStream(25);__cam.tracks.push(...s.getTracks());return s};
"""
SEED = {'pf_scanhelp': 1}

def open_add(s, game='pk', vw=390, vh=844, theme='dark', lang='fr', seed=SEED, extra=None):
    st = {'game': game, 'lang': lang, 'theme': theme, **(extra or {})}
    return s.page(vw, vh, settings=st, coll=[], hash='add', init=INIT, seed=seed)

INP = {'pk': 'scanInput', 'op': 'oScan', 'mg': 'mScan'}
FN = {'pk': 'scanCard', 'op': 'scanOp', 'mg': 'scanMagic'}
def tap_scan(pg, game='pk'):   # comme le doigt sur le bouton photo (le label envoie un clic à l'entrée fichier)
    pg.wait_for_selector('#' + INP[game], state='attached', timeout=15000)
    pg.evaluate("id=>document.getElementById(id).dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true}))", INP[game])

def body(s, only):
    for name, f in [('coins', coins), ('etui', etui), ('image', image), ('flux', flux), ('qualite', qualite), ('coins_main', coins_main),
                    ('direct', direct), ('fluide', fluide), ('reglages', reglages), ('ecrans', ecrans)]:
        if only in (None, name): f(s)

DETECT = """async([b,dst,live])=>{const i=await __b64img(b),o=cgPixels(i,2400),k=o.w/i.naturalWidth;let f;
  if(live){const c=document.createElement('canvas'),z=320/Math.max(o.w,o.h);c.width=Math.round(o.w*z);c.height=Math.round(o.h*z);   // aperçu de la caméra
    c.getContext('2d').drawImage(i,0,0,c.width,c.height);const sm={d:c.getContext('2d').getImageData(0,0,c.width,c.height).data,w:c.width,h:c.height};
    f=cgDetect(sm,{max:320,lines:16});if(f.corners)f.corners=f.corners.map(([x,y])=>[x*o.w/sm.w,y*o.h/sm.h])}
  else f=cgDetect(o,{max:400});
  if(!f.corners||f.why)return{why:f.why||'none'};
  const C=cgRefineEdges(o,f.corners)||f.corners;if(!dst)return{C,r:cgRatioOf(C)};
  const D=dst.map(([x,y])=>[x*k,y*k]),e=K=>Math.max(...K.map((p,j)=>Math.hypot(p[0]-D[j][0],p[1]-D[j][1])));
  return{err:Math.min(e(C),e(cgTurn(C))),h:Math.hypot(D[3][0]-D[0][0],D[3][1]-D[0][1]),inside:C.every(p=>cgInside(p,D)),r:cgRatioOf(C)}}"""

def coins(s):
    ctx, pg = open_add(s)
    for game in ['pk', 'op', 'mg']:
        for i in range(2):
            for cond, _ in cs.CONDITIONS:
                b, dst, c = photo(game, cond, i)
                r = pg.evaluate(DETECT, [b64(b), dst])
                where = f'coins {game} {c["id"][:12]} {cond}'
                if 'err' in r and r['err'] <= 8: s.check(True, f'{where}: coins à {r["err"]:.1f} px'); continue
                # carte One Piece à bord noir sur fond sombre : son bord est invisible ; seul le cadre intérieur peut être pris
                # (à moins de 5 % de la hauteur de la carte), ou rien (coins à la main) — jamais un contour loin de la carte
                if game == 'op' and cs.CONDITIONS[[x[0] for x in cs.CONDITIONS].index(cond)][1].get('bg') == 'sombre':
                    ok = 'why' in r or r['err'] <= 0.05 * r['h']
                    s.check(ok, f'{where}: bord noir sur fond sombre : cadre intérieur ou coins à la main ({r})'); continue
                s.check(False, f'{where}: coins à quelques pixels ({r})')
    r = pg.evaluate(DETECT, [b64(plain_photo()), None])
    s.check('why' in r, f'coins : fond uni sans carte → aucune carte trouvée ({r})')
    r = pg.evaluate(DETECT, [b64(noise_photo()), None])
    s.check('why' in r, f'coins : grain sans carte → aucune carte trouvée ({r})')
    b, C = slab_photo(); r = pg.evaluate(DETECT, [b64(b), C])
    s.check('why' in r or r['err'] <= 8, f'coins : boîtier gradé jamais pris pour la carte ({r})')
    s.errors(pg, 'coins'); ctx.close()

ETUI_POSES = [dict(rot=-1.5, persp=0.02, size=0.72), dict(rot=-7, size=0.62), dict(rot=2, persp=0.03, size=0.68, shift=(-0.02, 0.01))]
# limite connue (signalée à l'utilisateur le 3 déc.) : une veine du bois parallèle au haut de l'étui, qui passe juste au coin de la
# carte, s'associe aux côtés de l'étui ; la règle refuse alors de trancher (son garde-fou « côté commun » évite de prendre le cadre
# intérieur de cartes sans étui : coins motifs / petite et floue). Cette pose est mesurée et affichée à chaque passage.
ETUI_LIMITE = dict(rot=4, persp=0.05, size=0.66, shift=(0.03, -0.02))

def bord_photo(c, k, **pose):   # carte à bordure argent dont le bord gauche est orangé (illustration jusqu'au bord), sur du bois foncé
    im = cs.card_img(c, 'pk', silver=True); K = im.size[0] / 63
    ImageDraw.Draw(im).rectangle([0, 0, 3 * K, im.size[1]], fill=(226, 148, 70, 255)); im.putalpha(cs.card_img(c, 'pk').getchannel('A'))
    return cs.photo(im, bg='bois', seed=60 + k, fmt='JPEG', **pose)

def etui(s):
    ctx, pg = open_add(s); lim = [0, 0]
    for game in ['pk', 'op', 'mg']:
        for i in range(2):
            c = cs.cards(game, 2)[i]
            for k, pose in enumerate(ETUI_POSES):
                # bordure argent comme les cartes Pokémon récentes (celle du retour)
                b, dst = cs.photo(cs.card_img(c, game, silver=True), bg='boisclair', toploader='epais', seed=c['seed'] * 10 + 7 + k, fmt='JPEG', **pose)
                for live in (False, True):
                    r = pg.evaluate(DETECT, [b64(b), dst, live])
                    # la carte ou le bord de sa pochette noire (1,2 mm plus grand), jamais l'étui (4 à 6 mm plus grand) ni un mélange
                    ok = 'err' in r and r['err'] <= 0.03 * r['h']
                    s.check(ok, f'etui {game} {c["id"][:12]} pose {k} {"direct" if live else "photo"} : la carte, pas l\'étui ({r})')
            b, dst = cs.photo(cs.card_img(c, game, silver=True), bg='boisclair', toploader='epais', seed=c['seed'] * 10 + 8, fmt='JPEG', **ETUI_LIMITE)
            for live in (False, True):
                r = pg.evaluate(DETECT, [b64(b), dst, live]); lim[0] += 1; lim[1] += 'err' in r and r['err'] <= 0.03 * r['h']
    # cartes Pokémon à bordure jaune dans le même étui (bordure de teinte proche du bois, mais bien plus claire que lui)
    for i in range(2):
        c = cs.cards('pk', 2)[i]
        for k, pose in enumerate(ETUI_POSES):
            b, dst = cs.photo(cs.card_img(c, 'pk'), bg='boisclair', toploader='epais', seed=c['seed'] * 10 + 7 + k, fmt='JPEG', **pose)
            for live in (False, True):
                r = pg.evaluate(DETECT, [b64(b), dst, live])
                s.check('err' in r and r['err'] <= 0.03 * r['h'], f'etui pk bordure jaune {c["id"]} pose {k} {"direct" if live else "photo"} : la carte, pas l\'étui ({r})')
    # garde-fou : sans étui, une carte dont un seul bord a la teinte du fond (illustration orangée jusqu'au bord gauche, sur du bois
    # foncé) : ce bord, bien plus clair que le fond, n'est pas un côté d'étui ; le contour sans la bande orangée n'est jamais pris
    for k, pose in enumerate([dict(rot=-2, size=0.74), dict(rot=5, persp=0.04, size=0.7)]):
        b, dst = bord_photo(cs.cards('pk', 2)[k], k, **pose)
        for live in (False, True):
            r = pg.evaluate(DETECT, [b64(b), dst, live])
            s.check('err' in r and r['err'] <= 0.03 * r['h'], f'etui bord orangé sur bois {k} {"direct" if live else "photo"} : la carte, pas son cadre intérieur ({r})')
    print(f'INFO etui : limite connue (veine du bois au coin de la carte) : {lim[1]}/{lim[0]} cas trouvés', flush=True)
    s.errors(pg, 'etui'); ctx.close()

def image(s):
    ctx, pg = open_add(s)
    u = pg.evaluate("typeof PHASH_URL==='function'?PHASH_URL():'(absent)'")
    s.check(u.endswith('/tools/phash.mjs') and '/js/tools/' not in u, f'image : chemin du module d\'empreintes depuis la page ({u})')
    ok = pg.evaluate("async()=>{try{const m=await import(new URL('tools/phash.mjs',document.baseURI).href);return typeof m.cardFingerprints==='function'}catch(e){return String(e)}}")
    s.check(ok is True, f'image : le module d\'empreintes se charge ({ok})')
    # table d'empreintes : les 8 cartes Pokémon fabriquées (images « officielles »), la photo vient d'une d'elles
    offi = {c['id']: b64(jpeg(cs.official(c, 'pk'))) for c in cs.cards('pk', 8)}
    pg.evaluate("""async o=>{const mod=await import(new URL('tools/phash.mjs',document.baseURI).href),t={};for(const id in o){const i=await __b64img(o[id]),c=document.createElement('canvas');
      c.width=i.width;c.height=i.height;const x=c.getContext('2d');x.drawImage(i,0,0);t[id]=mod.fingerprint(mod.toGray(x.getImageData(0,0,c.width,c.height).data,c.width,c.height),c.width,c.height,'pk')}
      window.loadFp=async()=>t;window.__opened=[];window.openCard=(l,id)=>__opened.push(id)}""", offi)
    for cond in ['bois perspective', 'motifs', 'toploader']:
        b, _, c = photo('pk', cond, 1)
        pg.evaluate("b=>{document.querySelectorAll('.ov').forEach(x=>x.remove());window.__opened=[];window.__done=0;scanCard(__b64file(b),{cards:[],sets:{}},'fr',()=>{}).finally(()=>__done=1)}", b64(b))
        pg.wait_for_function('window.__done', timeout=60000)
        got = pg.evaluate('window.__opened')
        s.check(got == [c['id']], f'image {cond} : la carte est reconnue par l\'image et ouverte ({got})')
    s.errors(pg, 'image'); ctx.close()

def run_file(pg, b, ocr='noise'):
    """Lance le scan d'un fichier ; rend quand il est fini (ou en attente d'un choix)."""
    pg.evaluate("""([b,o])=>{document.querySelectorAll('.ov').forEach(x=>x.remove());window.__zones=[];window.__ocr=o;window.__st=[];window.__turn=0;window.__done=0;
      if(!window.__tw){const g=scanGo;window.scanGo=(...a)=>{if(a[4]===1)__turn++;return g(...a)};window.__tw=1}
      window.openCard=(l,id)=>{(window.__opened=window.__opened||[]).push(id)};
      new MutationObserver(()=>{const e=document.getElementById('scanStatus');if(e&&__st[__st.length-1]!==e.textContent)__st.push(e.textContent)}).observe(document.body,{subtree:true,childList:true,characterData:true});
      (window.__real&&__real.scanCard||scanCard)(__b64file(b),{cards:[{id:'zz1-005',n:'Carte 5',l:'005',s:'zz1'}],sets:{zz1:{n:'Test',off:165}}},'fr',q=>{window.__q=q}).finally(()=>__done=1)}""", [b64(b), ocr])
    pg.wait_for_function("window.__done||document.querySelector('[data-anyway],.cg-ed')", timeout=60000)
    pg.wait_for_timeout(200)

def flux(s):
    ctx, pg = open_add(s)
    T = lambda k: pg.evaluate('k=>t(k)', k)
    b, _, _ = photo('pk', 'sombre droite')
    run_file(pg, b, 'pk')
    z = pg.evaluate('window.__zones')
    s.check(len(z) >= 2 and all(w / h >= 3 for w, h in z), f'flux : seules des bandes étroites (nom, numéro) sont lues, jamais la carte entière ({z})')
    s.check(pg.evaluate('window.__turn') == 0, 'flux : carte lue du premier coup → pas de nouvel essai retournée')
    s.check(pg.evaluate('window.__q||""') != '' and not pg.locator('#scanStatus').count(), 'flux : carte lue → recherche faite, fenêtre fermée')
    b, _, _ = photo('pk', "à l'envers")
    run_file(pg, b, 'noise')
    s.check(pg.evaluate('window.__turn') == 1, f'flux : rien trouvé → un seul nouvel essai avec la carte retournée ({pg.evaluate("window.__turn")})')
    s.check(any(T('scan_turn') in x for x in pg.evaluate('window.__st')), 'flux : le message du nouvel essai est affiché')
    s.check(pg.locator('[data-rescan]').count() == 1 and pg.locator('[data-cgadj]').count() == 1, 'flux : échec → « Reprendre une photo » et « Ajuster les coins »')
    pv = pg.evaluate("(()=>{const c=document.getElementById('scanPrev'),d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=3;i<d.length;i+=4)n+=d[i]>0;return n/(d.length/4)})()")
    s.check(pv > 0.9, f'flux : la carte redressée est montrée ({pv:.2f})')
    pg.locator('[data-cgadj]').click(); pg.wait_for_timeout(200)
    s.check(pg.locator('.cg-ed').count() == 1, 'flux : « Ajuster les coins » ouvre les poignées')
    s.errors(pg, 'flux', journal=False); ctx.close()
    # Magic : rien de sûr au premier essai → essai retourné ; le nom lu à l'endroit est gardé, pas celui lu à l'envers
    ctx, pg = open_add(s, 'mg')
    b, _, _ = photo('mg', 'sombre droite')
    pg.evaluate("""b=>{window.__ocr='mgflip';window.__tops=0;window.__done=0;scanMagic(__b64file(b),'fr',q=>{window.__q=q}).finally(()=>__done=1)}""", b64(b))
    pg.wait_for_function('window.__done', timeout=60000); pg.wait_for_timeout(200)
    s.check(pg.evaluate('window.__tops') == 2 and pg.evaluate('window.__q||""') == 'Lightning Bolt',
            f'flux Magic : le nom lu au premier essai est gardé ({pg.evaluate("window.__q||null")}, {pg.evaluate("window.__tops")} lectures du nom)')
    s.errors(pg, 'flux Magic', journal=False); ctx.close()

def qualite(s):
    ctx, pg = open_add(s)
    T = lambda k: pg.evaluate('k=>t(k)', k)
    for cond, over, key in [('reflet', {}, 'scan_q_glare'), ('sombre droite', {'blur': 7}, 'scan_q_blur')]:
        b, _, _ = photo('pk', cond, **over)
        run_file(pg, b, 'noise'); txt = pg.evaluate("document.querySelector('.modal')?.innerText||''")
        s.check(T(key) in txt, f'qualité {key} : la raison est donnée')
        s.check(all(pg.locator(x).count() == 1 for x in ['[data-retake]', '[data-anyway]', '[data-cgadj]']), f'qualité {key} : Reprendre / Continuer quand même / Ajuster les coins')
        s.check(not pg.evaluate('window.__zones.length'), f'qualité {key} : rien n\'est lu avant le choix')
    pg.locator('[data-anyway]').click(); pg.wait_for_function("window.__zones.length>0||document.querySelector('[data-rescan]')", timeout=60000)
    s.check(pg.evaluate('window.__zones.length') > 0, 'qualité : « Continuer quand même » lit la carte')
    b, _, _ = photo('pk', 'reflet'); run_file(pg, b, 'noise')
    pg.evaluate('window.__camera=null'); pg.locator('[data-retake]').click(); pg.wait_for_timeout(200)
    s.check(pg.evaluate('window.__camera') == 'scanInput' and not pg.locator('#scanStatus').count(), 'qualité : « Reprendre » rouvre la photo de ce jeu')
    for cond in ['sombre droite', 'bois perspective', 'toploader', 'petite et floue']:
        b, _, _ = photo('pk', cond); run_file(pg, b, 'noise')
        s.check(not pg.locator('[data-anyway]').count(), f'qualité : photo correcte ({cond}) non signalée')
    s.errors(pg, 'qualité', journal=False); ctx.close()

def coins_main(s):
    ctx, pg = open_add(s)
    T = lambda k: pg.evaluate('k=>t(k)', k)
    pg.evaluate("()=>{const w=cgWarp;window.__Cs=[];window.cgWarp=(o,C,W,H)=>{__Cs.push(C.map(p=>[...p]));return w(o,C,W,H)}}")
    run_file(pg, noise_photo(), 'noise')
    s.check(pg.locator('.cg-ed').count() == 1, 'coins à la main : pas de carte trouvée → poignées')
    s.check(T('scan_nocard') in pg.evaluate("document.getElementById('scanStatus').innerText"), 'coins à la main : le message le dit')
    s.check(pg.locator('[data-cgc]').count() == 4, 'coins à la main : 4 boutons de coin')
    small = pg.evaluate("[...document.querySelectorAll('.cg-ed ~ * button, [data-cgc], [data-cgok], [data-cgreset]')].filter(b=>{const r=b.getBoundingClientRect();return r.width<24||r.height<24}).length")
    s.check(small == 0, f'coins à la main : boutons ≥ 24 px ({small} trop petits)')
    names = pg.evaluate("[...document.querySelectorAll('.cg-ed canvas.cg-cv,[data-cgc],[data-cgok],[data-cgreset]')].every(e=>(e.getAttribute('aria-label')||e.textContent).trim())")
    s.check(names, 'coins à la main : chaque commande a un nom')
    d = pg.evaluate("(()=>{const c=document.querySelector('.cg-cv').getBoundingClientRect();return{x:c.left,y:c.top,w:c.width}})()")
    w, h = 420, 588; D = pg.evaluate(f'cgDefault({w},{h})'); sc = d['w'] / w
    # au doigt : le coin haut droit tiré de (-40, +30) px, loupe affichée pendant le geste
    x1, y1 = d['x'] + D[1][0] * sc, d['y'] + D[1][1] * sc
    pg.mouse.move(x1, y1); pg.mouse.down(); pg.mouse.move(x1 - 20, y1 + 15); pg.mouse.move(x1 - 40, y1 + 30)
    s.check(pg.evaluate("!document.querySelector('.cg-loupe').hidden"), 'coins à la main : loupe pendant le geste')
    pg.mouse.up()
    s.check(pg.evaluate("document.querySelector('.cg-loupe').hidden"), 'coins à la main : loupe cachée ensuite')
    # au clavier : coin haut gauche, Maj + flèche droite × 3 (10 px chacune), puis bas gauche, flèche haut × 5
    pg.locator('[data-cgc="0"]').click(); [pg.keyboard.press('Shift+ArrowRight') for _ in range(3)]
    pg.locator('[data-cgc="3"]').click(); [pg.keyboard.press('ArrowUp') for _ in range(5)]
    pg.evaluate('window.__Cs=[]'); pg.locator('[data-cgok]').click(); pg.wait_for_function('window.__Cs.length', timeout=60000)
    C = pg.evaluate('window.__Cs[0]')
    near = lambda a, b, tol=2.5: abs(a - b) <= tol
    s.check(near(C[1][0], D[1][0] - 40 / sc) and near(C[1][1], D[1][1] + 30 / sc), f'coins à la main : coin déplacé au doigt ({C[1]} attendu ≈ {[D[1][0] - 40 / sc, D[1][1] + 30 / sc]})')
    s.check(near(C[0][0], D[0][0] + 30 / sc) and near(C[0][1], D[0][1]), f'coins à la main : coin déplacé au clavier, Maj = 10 px ({C[0]})')
    s.check(near(C[3][1], D[3][1] - 5 / sc) and near(C[3][0], D[3][0]), f'coins à la main : flèche = 1 px ({C[3]})')
    # Recentrer : le rectangle du départ revient
    pg.locator('[data-cgadj]').click(); pg.wait_for_timeout(200)
    pg.locator('[data-cgreset]').click(); pg.evaluate('window.__Cs=[]'); pg.locator('[data-cgok]').click(); pg.wait_for_function('window.__Cs.length', timeout=60000)
    C = pg.evaluate('window.__Cs[0]')
    s.check(all(near(C[i][0], D[i][0], 1) and near(C[i][1], D[i][1], 1) for i in range(4)), f'coins à la main : « Recentrer » remet le rectangle du départ ({C})')
    s.errors(pg, 'coins à la main', journal=False); ctx.close()

def cam_img(pg, b):
    pg.evaluate("async b=>{window.__cam.img=b?await __b64img(b):null}", b64(b) if b else None)
def spy_run(pg, game):
    pg.evaluate("""f=>{window.__shots=[];window.__real=window.__real||{};if(!__real[f])__real[f]=window[f];window[f]=(src)=>{__shots.push(src&&src.pixels?{w:src.pixels.w,h:src.pixels.h,C:src.corners,t:performance.now()}:'file')};
      window.__hints=window.__hints||new Set();new MutationObserver(()=>{const h=document.querySelector('.scl-hint');if(h)__hints.add(h.textContent)}).observe(document.body,{subtree:true,childList:true,characterData:true})}""", FN[game])
def tracks_ended(pg): return pg.evaluate("__cam.tracks.length>0&&__cam.tracks.every(k=>k.readyState==='ended')")

def direct(s):
    T = lambda pg, k: pg.evaluate('k=>t(k)', k)
    b_ok, dst, _ = photo('pk', 'sombre droite')
    # carte immobile : photo seule après ½ s de contour stable, en pleine résolution, avec les coins
    ctx, pg = open_add(s); cam_img(pg, b_ok); spy_run(pg, 'pk')
    t0 = pg.evaluate('performance.now()'); tap_scan(pg)
    s.check(pg.locator('.scl').count() == 1, 'direct : le bouton photo ouvre la caméra en direct')
    try: pg.wait_for_function('window.__shots.length', timeout=15000)
    except Exception: pass
    sh = pg.evaluate('window.__shots')
    s.check(len(sh) == 1 and sh[0] != 'file' and sh[0]['C'], f'direct : carte immobile → photo prise seule, coins fournis ({str(sh)[:120]})')
    if sh and sh[0] != 'file':
        s.check(sh[0]['w'] >= 700, f'direct : photo à la résolution de la caméra ({sh[0]["w"]} px)')
        s.check(sh[0]['t'] - t0 >= 500, f'direct : pas avant ½ s de contour stable ({sh[0]["t"] - t0:.0f} ms)')
        if sh[0]['C']:
            k = sh[0]['w'] / 1500; err = max(((sh[0]['C'][i][0] - dst[i][0] * k) ** 2 + (sh[0]['C'][i][1] - dst[i][1] * k) ** 2) ** 0.5 for i in range(4))
            s.check(err < 25, f'direct : coins de la photo au bon endroit ({err:.1f} px)')
    s.check(pg.evaluate('__cam.calls') == 1, f'direct : un appui = une seule ouverture de la caméra ({pg.evaluate("__cam.calls")})')
    c = pg.evaluate('__cam.c') or {}
    v = c.get('video', {}) if isinstance(c, dict) else {}
    s.check(v.get('facingMode', {}).get('ideal') == 'environment' and v.get('width', {}).get('ideal', 0) >= 1920 and c.get('audio') is False,
            f'direct : caméra arrière, haute résolution, sans micro ({c})')
    s.check(tracks_ended(pg) and not pg.locator('.scl').count(), 'direct : après la photo, caméra arrêtée et fenêtre fermée')
    s.errors(pg, 'direct immobile'); ctx.close()
    # carte qui bouge : jamais de photo ; fermeture → caméra arrêtée
    ctx, pg = open_add(s); cam_img(pg, b_ok); spy_run(pg, 'pk'); pg.evaluate("__cam.mode='move'")
    tap_scan(pg); pg.wait_for_timeout(4000)
    s.check(pg.evaluate('window.__shots.length') == 0 and pg.locator('.scl').count() == 1, 'direct : carte qui bouge → pas de photo')
    pg.evaluate('closeModal()'); pg.wait_for_timeout(200)
    s.check(tracks_ended(pg), 'direct : fenêtre fermée → caméra arrêtée')
    s.errors(pg, 'direct bouge'); ctx.close()
    # option coupée : pas de photo seule, conseil « appuie sur le déclencheur », le déclencheur prend la photo avec les coins
    ctx, pg = open_add(s, extra={'autoScan': False}); cam_img(pg, b_ok); spy_run(pg, 'pk')
    tap_scan(pg); pg.wait_for_timeout(3000)
    s.check(pg.evaluate('window.__shots.length') == 0, 'direct : option coupée → pas de photo seule')
    s.check(pg.evaluate("document.querySelector('.scl-hint').textContent") == T(pg, 'scan_live_tap'), 'direct : option coupée → « appuie sur le déclencheur »')
    pg.locator('[data-sclshot]').click(); pg.wait_for_timeout(300)
    sh = pg.evaluate('window.__shots')
    s.check(len(sh) == 1 and sh[0] != 'file' and sh[0]['C'], f'direct : le déclencheur prend la photo avec le contour trouvé ({str(sh)[:100]})')
    s.errors(pg, 'direct option coupée'); ctx.close()
    # arrière-plan : caméra arrêtée, puis rouverte au retour
    ctx, pg = open_add(s, extra={'autoScan': False}); cam_img(pg, b_ok); spy_run(pg, 'pk')
    tap_scan(pg); pg.wait_for_function('__cam.calls==1&&document.querySelector(".scl-v").videoWidth>0', timeout=10000)
    pg.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});document.dispatchEvent(new Event('visibilitychange'))")
    pg.wait_for_timeout(200)
    s.check(tracks_ended(pg), 'direct : appli en arrière-plan → caméra arrêtée')
    pg.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>false});document.dispatchEvent(new Event('visibilitychange'))")
    pg.wait_for_timeout(800)
    s.check(pg.evaluate("__cam.calls==2&&__cam.tracks[__cam.tracks.length-1].readyState==='live'"), 'direct : retour dans l\'appli → caméra rouverte')
    pg.evaluate('closeModal()'); pg.wait_for_timeout(200)
    s.check(tracks_ended(pg), 'direct : puis fermée → caméra arrêtée')
    s.errors(pg, 'direct arrière-plan'); ctx.close()
    # caméra refusée : message, import d'une photo (qui passe par le même redressement : entrée fichier de ce jeu)
    ctx, pg = open_add(s); spy_run(pg, 'pk'); pg.evaluate("__cam.mode='deny'")
    tap_scan(pg); pg.wait_for_timeout(500)
    s.check(pg.evaluate("document.querySelector('.scl-hint').textContent") == T(pg, 'scan_live_nocam'), 'direct : caméra refusée → message')
    s.check(pg.evaluate("document.querySelector('.scl-view').hidden&&document.querySelector('[data-sclshot]').hidden"), 'direct : caméra refusée → ni aperçu ni déclencheur')
    pg.evaluate('window.__camera=null'); pg.locator('[data-sclimp]').click(); pg.wait_for_timeout(200)
    s.check(pg.evaluate('window.__camera') == 'scanInput' and not pg.locator('.scl').count(), 'direct : « Importer une photo » ouvre le choix de fichier')
    s.errors(pg, 'direct refusée'); ctx.close()
    # premier scan : les conseils d'abord, puis la caméra
    ctx, pg = open_add(s, seed={}); cam_img(pg, b_ok); spy_run(pg, 'pk')
    tap_scan(pg); pg.wait_for_timeout(200)
    s.check(pg.locator('[data-scango]').count() == 1 and not pg.locator('.scl').count(), 'direct : premier scan → conseils d\'abord')
    pg.locator('[data-scango]').click(); pg.wait_for_timeout(300)
    s.check(pg.locator('.scl').count() == 1, 'direct : puis la caméra en direct')
    s.errors(pg, 'direct conseils'); ctx.close()
    # les autres jeux : même caméra, même photo seule ; conseils selon la situation (rien, carte coupée, reflet, fond)
    for game in ['op', 'mg']:
        ctx, pg = open_add(s, game); b, _, _ = photo(game, 'bois perspective'); cam_img(pg, b); spy_run(pg, game)
        tap_scan(pg, game)
        try: pg.wait_for_function('window.__shots.length', timeout=15000)
        except Exception: pass
        s.check(pg.evaluate("window.__shots.length==1&&window.__shots[0]!=='file'"), f'direct {game} : caméra en direct et photo seule')
        s.errors(pg, 'direct ' + game); ctx.close()
    ctx, pg = open_add(s, extra={'autoScan': False}); spy_run(pg, 'pk'); seen = set()
    for b in [None, photo('pk', 'sombre droite', shift=(0.33, 0))[0], photo('pk', 'reflet')[0], b_ok]:
        cam_img(pg, b); tap_scan(pg); pg.wait_for_timeout(5200 if b is None else 2500)
        seen |= set(pg.evaluate('[...window.__hints]')); pg.evaluate('closeModal()'); pg.wait_for_timeout(150)
    ctx.close()
    ctx, pg = open_add(s); cam_img(pg, b_ok); spy_run(pg, 'pk'); tap_scan(pg); pg.wait_for_timeout(2500)
    seen |= set(pg.evaluate('[...window.__hints]')); ctx.close()
    ctx, pg = open_add(s); spy_run(pg, 'pk'); pg.evaluate("__cam.mode='deny'"); tap_scan(pg); pg.wait_for_timeout(500)
    seen |= set(pg.evaluate('[...window.__hints]'))
    keys = ['scan_live_starting', 'scan_live_closer', 'scan_live_cut', 'scan_live_glare', 'scan_live_still', 'scan_live_bg', 'scan_live_tap', 'scan_live_nocam']
    miss = [k for k in keys if T(pg, k) not in seen]
    s.check(not miss, f'direct : chaque conseil apparaît dans sa situation (manquent : {miss})')
    ctx.close()

def fluide(s):
    ctx, pg = open_add(s, extra={'autoScan': False})
    if not SLOW: ctx.new_cdp_session(pg).send('Emulation.setCPUThrottlingRate', {'rate': 6})
    b, _, _ = photo('pk', 'sombre droite'); cam_img(pg, b); spy_run(pg, 'pk')
    pg.evaluate("()=>{const d=cgDetect;window.__an=[];window.cgDetect=(o,p)=>{const t=performance.now(),r=d(o,p);__an.push([t,performance.now()-t]);return r}}")
    tap_scan(pg); pg.wait_for_function('__cam.calls==1&&document.querySelector(".scl-v").videoWidth>0', timeout=20000)
    pg.evaluate('window.__an=[]'); pg.wait_for_timeout(5000)
    an = pg.evaluate('window.__an')
    if s.check(len(an) >= 4, f'fluide ×6 : l\'analyse tourne ({len(an)} analyses en 5 s)'):
        busy = sum(x[1] for x in an) / max(1, an[-1][0] + an[-1][1] - an[0][0])
        s.check(busy <= 0.5, f'fluide ×6 : la page reste libre plus de la moitié du temps (analyse {busy * 100:.0f} % du temps)')
        gaps = [an[i + 1][0] - an[i][0] for i in range(len(an) - 1)]
        s.check(min(gaps) >= 95, f'fluide ×6 : 10 analyses par seconde au plus ({min(gaps):.0f} ms entre deux)')
        s.check(pg.evaluate("document.querySelector('.scl-hint').textContent") == pg.evaluate("t('scan_live_tap')"), 'fluide ×6 : la carte est quand même trouvée')
    s.errors(pg, 'fluide'); ctx.close()

def reglages(s):
    ctx, pg = s.page(390, 844, settings={}, coll=[], hash='data', init=INIT)
    pg.wait_for_selector('#sAuto')
    s.check(pg.get_attribute('#sAutoSw', 'aria-checked') == 'true', 'réglages : photo automatique activée par défaut')
    pg.click('#sAuto'); pg.wait_for_timeout(200)
    s.check(pg.evaluate('settings.autoScan') is False and pg.get_attribute('#sAutoSw', 'aria-checked') == 'false', 'réglages : un appui la coupe')
    s.check(pg.evaluate("JSON.parse(localStorage.getItem('pf_settings')).autoScan") is False, 'réglages : le choix est gardé')
    pg.click('#sAuto'); pg.wait_for_timeout(200)
    s.check(pg.evaluate('settings.autoScan') is True, 'réglages : un second appui la remet')
    s.errors(pg, 'réglages'); ctx.close()

def fits(pg, where, s, sel):
    side = pg.evaluate("(()=>{const md=document.querySelector('.modal');return document.scrollingElement.scrollWidth>innerWidth+1||(md&&md.scrollWidth>md.clientWidth+1)})()")
    s.check(not side, f'{where}: rien ne déborde sur le côté')
    bad = pg.evaluate("""s=>[...document.querySelectorAll(s)].filter(e=>!e.hidden).map(e=>{e.scrollIntoView({block:'nearest'});const r=e.getBoundingClientRect();
      return r.width<24||r.height<24||r.left<0||r.right>innerWidth+0.5||r.top<0||r.bottom>innerHeight+0.5?(e.textContent||e.className).trim().slice(0,30)+' '+Math.round(r.width)+'×'+Math.round(r.height):null}).filter(Boolean)""", sel)
    s.check(not bad, f'{where}: boutons ≥ 24 px, entièrement visibles ({bad})')

def ecrans(s):
    b_ok, _, _ = photo('pk', 'sombre droite')
    for vw, vh, label in [(340, 640, 'petit téléphone'), (390, 844, 'téléphone'), (1280, 800, 'PC')]:
        for theme, lang in [('dark', 'fr'), ('light', 'en')]:
            where = f'écrans {label} {theme} {lang}'
            ctx, pg = open_add(s, 'pk', vw, vh, theme, lang, extra={'autoScan': False, 'hidePrices': theme == 'light'})
            cam_img(pg, b_ok); spy_run(pg, 'pk'); tap_scan(pg); pg.wait_for_timeout(1500)
            fits(pg, where + ' caméra', s, '.scl button, .mclose')
            vis = pg.evaluate("(()=>{const r=document.querySelector('.scl-hint').getBoundingClientRect();return r.height>0&&r.bottom<=innerHeight})()")
            s.check(vis, f'{where} caméra : le conseil est visible')
            pg.evaluate('closeModal()'); pg.wait_for_timeout(150)
            run_file(pg, noise_photo(), 'noise')
            fits(pg, where + ' coins à la main', s, '[data-cgc], [data-cgok], [data-cgreset], .mclose')
            cw = pg.evaluate("(()=>{const c=document.querySelector('.cg-cv').getBoundingClientRect(),m=document.querySelector('.modal').getBoundingClientRect();return c.left>=m.left&&c.right<=m.right})()")
            s.check(cw, f'{where} coins à la main : la photo tient dans la fenêtre')
            b, _, _ = photo('pk', 'reflet'); run_file(pg, b, 'noise')
            fits(pg, where + ' photo signalée', s, '.scan-btns button, .mclose')
            s.errors(pg, where, journal=False); ctx.close()

SABOTAGES = {
    'toploader': {'js': [('    if(inner){best=inner;etui=\'clair\'}', '')], 'only': 'coins'},
    'etui-clarte': {'js': [('a>0&&b>=0.5*a&&b<=1.12*a&&', '')], 'only': 'etui'},
    'etui-teinte': {'js': [('Math.abs(t[2]-ring[2])<0.28})};', 'Math.abs(t[2]-ring[2])<0})};')], 'only': 'etui'},
    'etui-cote-commun': {'js': [('if([0,1,2,3].some(j=>onLine(c.Q[j],c.Q[(j+1)%4],A,B)))sh++;else return false}', 'sh++}')], 'only': 'coins'},
    'etui-fond-gris': {'js': [('Math.max(...ring)-Math.min(...ring)>0.15', 'true')], 'only': 'coins'},
    'etui-melange': {'js': [('      if(inner.length){best=bestOf(inner);etui=\'colore\'}', '')], 'only': 'etui'},
    'proportions': {'js': [('const CG_RMIN=0.65,CG_RMAX=0.84;', 'const CG_RMIN=0.5,CG_RMAX=0.84;')], 'only': 'coins'},
    'marge': {'js': [('c.Q.every(p=>cgInside(p,big))', 'c.Q.every(p=>cgInside(p,best.Q))')], 'only': 'coins'},
    'sous-plastique': {'js': [('&&Math.abs(b.n-pn)>12)', ')')], 'only': 'coins'},
    'coupee': {'js': [("return{why:cands.length||cgCut(G,E,L)?'cut':'none',G};", "return{why:cands.length?'cut':'none',G};")], 'only': 'direct'},
    'affinage': {'js': [('  if(out.some((p,i)=>Math.hypot(p[0]-C[i][0],p[1]-C[i][1])>size*0.03))return null;', '  out.forEach(p=>{p[0]+=9});')], 'only': 'coins'},
    'chemin': {'js': [('import(PHASH_URL())', "import('./tools/phash.mjs')")], 'only': 'image'},
    'empreinte': {'js': [("const fp=img.cgCard?mod.cardFingerprints(g,w,hh,game):", "const fp=0?mod.cardFingerprints(g,w,hh,game):"),
                         ("  const g=mod.toGray(x.getImageData(0,0,w,hh).data,w,hh);", "  const g=mod.toGray(x.getImageData(0,0,w,hh).data,w,hh).map((v,i)=>i%w<w*0.2?0:v);")], 'only': 'image'},
    'zone': {'js': [("pk:{name:[0.02,0.78,0.02,0.12],", "pk:{name:[0,1,0,1],")], 'only': 'flux'},
    'retournee': {'js': [('return scanGo(ui,px,cgTurn(C),o,1,res,true);', 'return;')], 'only': 'flux'},
    'retour-inutile': {'js': [("    closeModal();apply(q);\n    if(found.length===1)", "    if(!last)return{retry:true,r};closeModal();apply(q);\n    if(found.length===1)")], 'only': 'flux'},
    'nom-retourne': {'js': [("const nm=/\\p{L}{3,}/u.test(prev?.top||'')?prev.top:top;", "const nm=top;")], 'only': 'flux'},
    'reflet': {'js': [('const SCAN_SHARP=0.035,SCAN_GLARE=0.02;', 'const SCAN_SHARP=0.035,SCAN_GLARE=2;')], 'only': 'qualite'},
    'flou': {'js': [('const SCAN_SHARP=0.035,SCAN_GLARE=0.02;', 'const SCAN_SHARP=0.5,SCAN_GLARE=0.02;')], 'only': 'qualite'},
    'clavier': {'js': [("ArrowUp:[0,-st],ArrowDown:[0,st]}[ev.key];", "ArrowUp:[0,-st],ArrowDown:[0,st]}[ev.key+'x'];")], 'only': 'coins_main'},
    'loupe': {'js': [('  function showLoupe(i){', '  function showLoupe(i){return;')], 'only': 'coins_main'},
    'recentrer': {'js': [("box.querySelector('[data-cgreset]').onclick=()=>{C=cgDefault(o.w,o.h);paint()};", "box.querySelector('[data-cgreset]').onclick=()=>{paint()};")], 'only': 'coins_main'},
    'stable': {'js': [('    if(!steady)stableAt=now;\n', '')], 'only': 'direct'},
    'trop-tot': {'js': [('const SCAN_STILL=500;', 'const SCAN_STILL=0;')], 'only': 'direct'},
    'camera-ouverte': {'js': [('const stop=()=>{alive=false;cancelAnimationFrame(raf);scanCamStop();', 'const stop=()=>{alive=false;cancelAnimationFrame(raf);')], 'only': 'direct'},
    'arriere-plan': {'js': [('const vis=()=>{if(document.hidden){scanCamStop();cancelAnimationFrame(raf)}', 'const vis=()=>{if(document.hidden){cancelAnimationFrame(raf)}')], 'only': 'direct'},
    'option': {'js': [("    if(settings.autoScan===false){say('scan_live_tap');return}\n", '')], 'only': 'direct'},
    'refus': {'js': [("    catch(_){return nocam()}", "    catch(_){return}")], 'only': 'direct'},
    'double-ecoute': {'js': [('input.scanRun=run;if(input.scanWired)return;input.scanWired=1;', 'input.scanRun=run;')], 'only': 'direct'},
    'cadence': {'js': [('next=now+Math.max(100,2.5*dt);', 'next=0;')], 'only': 'fluide'},
    'interrupteur': {'js': [("q('#sAuto').onclick=()=>{settings.autoScan=settings.autoScan===false;saveSettings();render()};", "q('#sAuto').onclick=()=>{};")], 'only': 'reglages'},
    'deborde': {'css': '.scl-btns{width:900px}', 'only': 'ecrans'},
    'petit-bouton': {'css': '.cg-corners .chip{min-height:0;padding:0 4px;font-size:9px;line-height:10px}', 'only': 'ecrans'},
}

if __name__ == '__main__':
    main('Scan en mode document (scan_document_t)', body, SABOTAGES)
