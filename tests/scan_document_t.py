# Scan en mode document (v1, 2 déc. 2026) : photos fabriquées (tests/cartes_synth.py), faux lecteur de texte, fausse caméra.
#   python3 tests/scan_document_t.py [--slow] [--selftest] [--only <partie>]
# coins   : 3 jeux × 2 cartes × 10 situations (fonds, rotation, perspective, grain, flou, reflet, à l'envers, toploader) : coins à
#           quelques pixels près ; photo sans carte : rien ; boîtier gradé : jamais pris pour une carte
# etui    : retour du 3 déc. (carte à bordure argent dans un étui rigide sur du bois clair, rebord de l'étui plus sombre que le fond,
#           pochette à bord noir) : 3 jeux × 2 cartes × 3 poses, en photo (400 px) et en direct (SCAN_PREVIEW) : la carte, jamais l'étui ni un
#           mélange carte + étui (aussi des cartes Pokémon à bordure jaune) ; carte au bord orangé sur du bois foncé, sans étui : la carte entière
# image   : reconnaissance par l'image sur la carte redressée (chemin de tools/phash.mjs : bug du 1er déc., page servie depuis /)
# flux    : lecture limitée aux zones du nom et du numéro, nouvel essai avec la carte retournée (et seulement si rien n'est trouvé)
# qualite : photo floue / reflet → raison + « Reprendre » / « Continuer quand même » / « Ajuster les coins » ; photo nette : rien
# apercu  : B1 (3 déc.) : les 102 photos de la mesure : en direct (SCAN_PREVIEW) au moins autant de cartes qu'à l'import, chacune
#           trouvée à l'import l'est aussi en direct (sauf limite connue affichée : One Piece en étui sur fond sombre)
# pochette: B2 (3 déc., Zorua) : carte argentée dans une pochette noire, 3 jeux × 2 cartes × 3 fonds × 4 poses : Pokémon à moins de
#           1 % de la largeur et 0,5° ; One Piece / Magic : la carte ou sa pochette, jamais rognée
# cadre   : A2 (3 déc.) : fenêtre « Ajuster les coins » : dernier contour vu, cadre glissé (sans sortir), Maj+flèches, zoom
#           (boutons, pincement, molette), vue déplacée, photo grande
# reflets : A3 (3 déc.) : carte holo, reflet sur l'illustration (photo prise + avertissement), sur le nom ou le numéro (bloquée),
#           déclencheur jamais bloqué
# importer : A4 (4 déc.) : photo de la galerie : bonne photo lue, orientation EXIF respectée, photo très grande réduite (coins
#           justes), fichier non image et HEIC illisible → message clair + « Reprendre une photo », caméra refusée → import en avant
# journal : A1 (3 déc.) : codes de raison, une ligne quand elle change (≤ 1 / 2 s), résumé à la sortie, 12 lignes de scan au plus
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

# carte holo (bandes irisées sur l'illustration) avec un reflet sur l'illustration ('art'), le nom ('nom') ou le numéro ('numero')
def holo_photo(game, where, i=0, **pose):
    c = cs.cards(game, 2)[i]; kw = dict(bg='sombre', rot=2, size=0.76); kw.update(pose)
    return cs.photo(cs.holo_img(c, game), glare=where if where == 'art' else f'{game}-{where}', seed=c['seed'] * 10 + 5, fmt='JPEG', **kw)
def rect_photo():   # un rectangle net presque carré (≈ 0,87 : boîte, carnet…) qui n'a pas les proportions d'une carte, sur fond sombre
    W, H = 1500, 2000; im = Image.fromarray(np.clip(cs.background('sombre', W, H, 7), 0, 255).astype(np.uint8))
    ImageDraw.Draw(im).rectangle([450, 655, 1050, 1345], fill=(210, 205, 195)); return jpeg(im)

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
  // carte qui bouge : ±60 px dans les deux sens (Contrôle béton du 15 déc. : ±40 px sur un seul axe retombait parfois 3 fois de suite au
  // même endroit, à moins de la tolérance de l'app, et la photo partait à bon droit ; il faut ici un vrai mouvement)
  // main : tremblement d'une carte tenue en main (≈ ± 1 % de la largeur) ; glisse : la carte se promène sans arrêt (≈ 45 % par seconde)
  const draw=()=>{const q=performance.now()/1000,mo=__cam.mode,mv=mo==='move';let dx=mv?(Math.random()-.5)*120:0,dy=mv?(Math.random()-.5)*120:0;
    if(mo==='main'){dx=4.3*Math.sin(6.9*q)+1.1*Math.sin(44*q)+5.8*Math.sin(1.9*q);dy=4.3*Math.cos(5.8*q)+1.1*Math.sin(39*q+1)+5.8*Math.sin(1.6*q+2)}
    if(mo==='glisse'){dx=54*Math.cos(6*q);dy=54*Math.sin(6*q)}
    x.fillStyle='#000';x.fillRect(0,0,720,960);if(__cam.img)x.drawImage(__cam.img,dx,dy,720,960)};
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
                    ('apercu', apercu), ('pochette', pochette), ('cadre', cadre), ('reflets', reflets), ('importer', importer), ('journal', journal), ('direct', direct), ('fluide', fluide), ('reglages', reglages),
                    ('ecrans', ecrans)]:
        if only in (None, name): f(s)

DETECT = """async([b,dst,live])=>{const i=await __b64img(b),o=cgPixels(i,2400),k=o.w/i.naturalWidth;let f;
  if(live){const P=SCAN_PREVIEW,c=document.createElement('canvas'),z=P/Math.max(o.w,o.h);c.width=Math.round(o.w*z);c.height=Math.round(o.h*z);   // aperçu de la caméra
    c.getContext('2d').drawImage(i,0,0,c.width,c.height);const sm={d:c.getContext('2d').getImageData(0,0,c.width,c.height).data,w:c.width,h:c.height};
    f=cgDetect(sm,{max:P,lines:16});if(f.corners)f.corners=f.corners.map(([x,y])=>[x*o.w/sm.w,y*o.h/sm.h])}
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
# limite connue (signalée à l'utilisateur le 3 déc., point B3 du RETEX 1 mesuré le même jour) : une veine du bois parallèle au haut de
# l'étui, qui passe juste au coin de la carte, s'associe aux côtés de l'étui ; la règle refuse alors de trancher (son garde-fou « côté
# commun » évite de prendre le cadre intérieur de cartes sans étui : coins motifs / petite et floue). Les bords de la pochette sont bien
# parmi les droites trouvées : c'est le contour mélangé qui gagne. Pistes mesurées sans gain (10/12) : plus de droites, côté qui doit
# séparer deux zones, un côté « autre » admis ; voisines parallèles pénalisées : 7/12. Affiché à chaque passage, jamais sous 10/12.
ETUI_LIMITE = dict(rot=4, persp=0.05, size=0.66, shift=(0.03, -0.02))
ETUI_LIMITE_MIN = 10   # mesuré le 3 déc. (sur 12)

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
    s.check(lim[1] >= ETUI_LIMITE_MIN, f'etui : veine du bois au coin, au moins {ETUI_LIMITE_MIN}/{lim[0]} cas trouvés ({lim[1]})')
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
    for b, key in [(holo_photo('pk', 'nom')[0], 'scan_q_glare_nom'), (holo_photo('pk', 'numero')[0], 'scan_q_glare_numero'),
                   (photo('pk', 'sombre droite', blur=7)[0], 'scan_q_blur')]:
        run_file(pg, b, 'noise'); txt = pg.evaluate("document.querySelector('.modal')?.innerText||''")
        s.check(T(key) in txt, f'qualité {key} : la raison est donnée')
        s.check(all(pg.locator(x).count() == 1 for x in ['[data-retake]', '[data-anyway]', '[data-cgadj]']), f'qualité {key} : Reprendre / Continuer quand même / Ajuster les coins')
        s.check(not pg.evaluate('window.__zones.length'), f'qualité {key} : rien n\'est lu avant le choix')
    pg.locator('[data-anyway]').click(); pg.wait_for_function("window.__zones.length>0||document.querySelector('[data-rescan]')", timeout=60000)
    s.check(pg.evaluate('window.__zones.length') > 0, 'qualité : « Continuer quand même » lit la carte')
    b, _ = holo_photo('pk', 'nom'); run_file(pg, b, 'noise')
    pg.evaluate('window.__camera=null'); pg.locator('[data-retake]').click(); pg.wait_for_timeout(200)
    s.check(pg.evaluate('window.__camera') == 'scanInput' and not pg.locator('#scanStatus').count(), 'qualité : « Reprendre » rouvre la photo de ce jeu')
    for cond in ['sombre droite', 'bois perspective', 'toploader', 'petite et floue', 'reflet']:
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
    names = pg.evaluate("[...document.querySelectorAll('.cg-ed canvas.cg-cv,[data-cgc],[data-cgz],[data-cgok],[data-cgreset]')].every(e=>(e.getAttribute('aria-label')||e.textContent).trim())")
    s.check(names, 'coins à la main : chaque commande a un nom')
    d = pg.evaluate("(()=>{const c=document.querySelector('.cg-cv').getBoundingClientRect();return{x:c.left,y:c.top,w:c.width}})()")
    w, h = 420, 588; D = pg.evaluate(f'cgDefault({w},{h})'); sc = d['w'] / w
    # au doigt : le coin haut droit tiré de (-40, +30) px, loupe affichée pendant le geste
    x1, y1 = d['x'] + D[1][0] * sc, d['y'] + D[1][1] * sc
    pg.mouse.move(x1, y1); pg.mouse.down(); pg.mouse.move(x1 - 20, y1 + 15); pg.mouse.move(x1 - 40, y1 + 30)
    s.check(pg.evaluate("!document.querySelector('.cg-loupe').hidden"), 'coins à la main : loupe pendant le geste')
    pg.mouse.up()
    s.check(pg.evaluate("document.querySelector('.cg-loupe').hidden"), 'coins à la main : loupe cachée ensuite')
    # au clavier : coin haut gauche, flèche droite × 30, puis bas gauche, flèche haut × 5 (1 px chacune)
    pg.locator('[data-cgc="0"]').click(); [pg.keyboard.press('ArrowRight') for _ in range(30)]
    pg.locator('[data-cgc="3"]').click(); [pg.keyboard.press('ArrowUp') for _ in range(5)]
    pg.evaluate('window.__Cs=[]'); pg.locator('[data-cgok]').click(); pg.wait_for_function('window.__Cs.length', timeout=60000)
    C = pg.evaluate('window.__Cs[0]')
    near = lambda a, b, tol=2.5: abs(a - b) <= tol
    s.check(near(C[1][0], D[1][0] - 40 / sc) and near(C[1][1], D[1][1] + 30 / sc), f'coins à la main : coin déplacé au doigt ({C[1]} attendu ≈ {[D[1][0] - 40 / sc, D[1][1] + 30 / sc]})')
    s.check(near(C[0][0], D[0][0] + 30 / sc) and near(C[0][1], D[0][1]), f'coins à la main : coin déplacé au clavier ({C[0]})')
    s.check(near(C[3][1], D[3][1] - 5 / sc) and near(C[3][0], D[3][0]), f'coins à la main : flèche = 1 px ({C[3]})')
    # Recentrer : le rectangle du départ revient
    pg.locator('[data-cgadj]').click(); pg.wait_for_timeout(200)
    pg.locator('[data-cgreset]').click(); pg.evaluate('window.__Cs=[]'); pg.locator('[data-cgok]').click(); pg.wait_for_function('window.__Cs.length', timeout=60000)
    C = pg.evaluate('window.__Cs[0]')
    s.check(all(near(C[i][0], D[i][0], 1) and near(C[i][1], D[i][1], 1) for i in range(4)), f'coins à la main : « Recentrer » remet le rectangle du départ ({C})')
    s.errors(pg, 'coins à la main', journal=False); ctx.close()

# ---------- B1 (retour du 3 déc.) : en direct, la carte est trouvée sur les mêmes photos que l'import ----------
RAYURES = [dict(rot=6, persp=0.04, size=0.7), dict(rot=-4, size=0.66, shift=(0.03, 0)), dict(rot=12, persp=0.06, size=0.72)]
def jeu_complet():
    """Les 102 photos de la mesure B1 : 10 situations, 4 poses en étui sur du bois clair, 3 sur des rayures ; 3 jeux × 2 cartes."""
    for game in ['pk', 'op', 'mg']:
        for i in range(2):
            c = cs.cards(game, 2)[i]
            for cond, _ in cs.CONDITIONS:
                b, dst, _ = photo(game, cond, i); yield f'{game}{i} {cond}', b, dst
            for k, pose in enumerate(ETUI_POSES + [ETUI_LIMITE]):
                b, dst = cs.photo(cs.card_img(c, game, silver=True), bg='boisclair', toploader='epais', seed=c['seed'] * 10 + (7 + k if k < 3 else 8), fmt='JPEG', **pose)
                yield f'{game}{i} etui{k}', b, dst
            for k, pose in enumerate(RAYURES):
                b, dst = cs.photo(cs.card_img(c, game, silver=game == 'pk'), bg='rayures', seed=c['seed'] * 10 + 30 + k, fmt='JPEG', **pose)
                yield f'{game}{i} rayures{k}', b, dst
# limite connue (mesurée le 3 déc.) : carte One Piece (bord noir) dans un étui transparent sur fond sombre : son bord se voit à peine,
# l'aperçu garde l'étui ; l'import (plus fin) trouve la carte. Affiché à chaque passage.
APERCU_LIMITES = {'op0 toploader', 'op1 toploader'}

def apercu(s):
    ctx, pg = open_add(s); n = [0, 0, 0]; lim = []
    for name, b, dst in jeu_complet():
        rp = pg.evaluate(DETECT, [b64(b), dst, False]); rl = pg.evaluate(DETECT, [b64(b), dst, True])
        okp = 'err' in rp and rp['err'] <= 0.03 * rp['h']; okl = 'err' in rl and rl['err'] <= 0.03 * rl['h']
        n[0] += 1; n[1] += okp; n[2] += okl
        if okp and not okl:
            if name in APERCU_LIMITES: lim.append(name)
            else: s.check(False, f'apercu {name} : trouvée à l\'import, ratée en direct ({rl})')
    s.check(n[2] >= n[1], f'apercu : en direct, au moins autant de cartes qu\'à l\'import ({n[2]} contre {n[1]} sur {n[0]})')
    print(f'INFO apercu : {n[2]}/{n[0]} trouvées en direct, {n[1]}/{n[0]} à l\'import ; limite connue (One Piece en étui sur fond sombre) : {", ".join(lim) or "aucune"}', flush=True)
    s.errors(pg, 'apercu'); ctx.close()

# ---------- B2 (retour du 3 déc., Zorua) : carte argentée dans une pochette souple à bord noir ----------
POCHETTE_POSES = [dict(rot=-8, persp=0.05, size=0.7), dict(rot=4, persp=0.03, size=0.74, shift=(0.02, -0.01)), dict(rot=15, persp=0.06, size=0.66), dict(rot=-2, size=0.72)]
POCHETTE = """async([b,dst])=>{const i=await __b64img(b),o=cgPixels(i,2400),k=o.w/i.naturalWidth,f=cgDetect(o,{max:400});if(!f.corners||f.why)return{why:f.why||'none'};
  const C=cgRefineEdges(o,f.corners)||f.corners,D=dst.map(([x,y])=>[x*k,y*k]),e=K=>Math.max(...K.map((p,j)=>Math.hypot(p[0]-D[j][0],p[1]-D[j][1])));
  const K=e(C)<=e(cgTurn(C))?C:cgTurn(C),w=Math.hypot(D[1][0]-D[0][0],D[1][1]-D[0][1]),ang=(P,Q)=>Math.atan2(Q[1]-P[1],Q[0]-P[0]);
  let a=0;for(let s=0;s<4;s++){let d=Math.abs(ang(K[s],K[(s+1)%4])-ang(D[s],D[(s+1)%4]))*180/Math.PI;a=Math.max(a,Math.min(d,360-d))}
  return{e:e(K)/w*100,a,inside:K.every(p=>cgInside(p,D))}}"""

def pochette(s):
    """Pokémon (bordure argent visible à travers le bord noir) : coins à moins de 1 % de la largeur et côtés à moins de 0,5° ;
    One Piece et Magic (bordure noire, invisible dans la pochette noire) : la carte ou le bord de la pochette, jamais rognée."""
    ctx, pg = open_add(s); n = [0, 0]
    for game in ['pk', 'op', 'mg']:
        for i in range(2):
            c = cs.cards(game, 2)[i]
            for bg in ['boisclair', 'clair', 'bois']:
                for k, pose in enumerate(POCHETTE_POSES):
                    b, dst = cs.photo(cs.card_img(c, game, silver=True), bg=bg, toploader='pochette', seed=c['seed'] * 10 + 50 + k, fmt='JPEG', **pose)
                    r = pg.evaluate(POCHETTE, [b64(b), dst]); where = f'pochette {game}{i} {bg} pose {k}'
                    if game == 'pk':
                        ok = 'e' in r and r['e'] < 1 and r['a'] < 0.5; n[0] += 1; n[1] += ok
                        s.check(ok, f'{where} : coins < 1 % de la largeur, côtés < 0,5° ({r})')
                    else:
                        ok = 'e' in r and r['e'] < 4 and (not r['inside'] or r['e'] < 1)
                        s.check(ok, f'{where} : la carte ou sa pochette, jamais rognée ({r})')
    # garde-fou : carte sans pochette, avec un liseré sombre imprimé dans la bordure (0,8 mm, à 1,2 mm du bord) : jamais rognée au liseré
    # (fonds où le bord de la carte se voit : sur un fond de la teinte de la bordure, la détection prend le liseré, avec ou sans affinage)
    for k, (game, bg, pose) in enumerate([('pk', 'sombre', POCHETTE_POSES[0]), ('mg', 'clair', POCHETTE_POSES[1]), ('pk', 'sombre', POCHETTE_POSES[3]),
                                          ('mg', 'clair', POCHETTE_POSES[3])]):
        c = cs.cards(game, 2)[k % 2]; im = cs.card_img(c, game, silver=k == 2); K = im.size[0] / 63
        ImageDraw.Draw(im).rectangle([1.2 * K, 1.2 * K, im.size[0] - 1.2 * K, im.size[1] - 1.2 * K], outline=(25, 25, 30, 255), width=round(0.8 * K))
        im.putalpha(cs.card_img(c, game).getchannel('A'))
        b, dst = cs.photo(im, bg=bg, seed=c['seed'] * 10 + 70 + k, fmt='JPEG', **pose); r = pg.evaluate(POCHETTE, [b64(b), dst])
        s.check('e' in r and r['e'] < 1 and r['a'] < 0.5, f'pochette : carte sans pochette à liseré sombre {game} {bg} : pas rognée au liseré ({r})')
    print(f'INFO pochette : Pokémon {n[1]}/{n[0]} à moins de 1 % et 0,5°', flush=True)
    s.errors(pg, 'pochette'); ctx.close()

# ---------- A2 (retour du 3 déc.) : fenêtre « Ajuster les coins » ----------
def ed_box(pg):
    return pg.evaluate("(()=>{const c=document.querySelector('.cg-cv').getBoundingClientRect();return{x:c.left,y:c.top,w:c.width,h:c.height}})()")
def ed_ok(pg):   # « Valider » : les coins passés au redressement
    pg.evaluate('window.__Cs=[]'); pg.locator('[data-cgok]').click(); pg.wait_for_function('window.__Cs.length', timeout=60000)
    return pg.evaluate('window.__Cs[0]')
def ed_pix(pg):   # empreinte de ce que montre la photo (pour voir le zoom et la vue bouger)
    return pg.evaluate("(()=>{const c=document.querySelector('.cg-cv'),d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let a=0;for(let i=0;i<d.length;i+=97)a=(a*31+d[i])%1000003;return a})()")
SPY_WARP = "()=>{if(window.__ws)return;window.__ws=1;const w=cgWarp;window.__Cs=[];window.cgWarp=(o,C,W,H)=>{__Cs.push(C.map(p=>[...p]));return w(o,C,W,H)}}"
PINCH = """([x,y,d0,d1])=>{const c=document.querySelector('.cg-cv'),ev=(t,id,px)=>c.dispatchEvent(new PointerEvent(t,{pointerId:id,clientX:px,clientY:y,bubbles:true,cancelable:true,pointerType:'touch'}));
  ev('pointerdown',11,x-d0);ev('pointerdown',12,x+d0);for(let k=1;k<=5;k++){const d=d0+(d1-d0)*k/5;ev('pointermove',11,x-d);ev('pointermove',12,x+d)}ev('pointerup',11,x-d1);ev('pointerup',12,x+d1)}"""

def cadre(s):
    near = lambda a, b, tol=1.5: abs(a - b) <= tol
    same = lambda C, D, dx=0, dy=0, tol=1.5: all(near(C[i][0], D[i][0] + dx, tol) and near(C[i][1], D[i][1] + dy, tol) for i in range(4))
    for vw, vh, label in [(390, 844, 'téléphone'), (340, 640, 'petit téléphone'), (1280, 800, 'PC')]:
        ctx, pg = open_add(s, vw=vw, vh=vh); pg.evaluate(SPY_WARP)
        run_file(pg, noise_photo(), 'noise')
        # la photo prend toute la place libre : toute la largeur de la fenêtre, ou toute la hauteur de l'écran
        r = pg.evaluate("""(()=>{const c=document.querySelector('.cg-cv').getBoundingClientRect(),b=document.getElementById('scanEd').clientWidth,
          m=document.querySelector('.modal').getBoundingClientRect();return{cw:c.width,bw:b,mh:m.height,vh:innerHeight}})()""")
        s.check(r['cw'] >= r['bw'] - 2 or r['mh'] >= r['vh'] - 20, f'cadre {label} : la photo prend toute la place libre ({r})')
        ctx.close()
    ctx, pg = open_add(s); pg.evaluate(SPY_WARP)
    run_file(pg, noise_photo(), 'noise')
    d = ed_box(pg); w, h = 420, 588; D = pg.evaluate(f'cgDefault({w},{h})'); sc = d['w'] / w
    cx, cy = d['x'] + d['w'] / 2, d['y'] + d['h'] / 2
    # glisser à l'intérieur du cadre : les 4 coins bougent ensemble
    pg.mouse.move(cx, cy); pg.mouse.down(); pg.mouse.move(cx + 15, cy + 10); pg.mouse.move(cx + 30, cy + 20); pg.mouse.up()
    C = ed_ok(pg)
    s.check(same(C, D, 30 / sc, 20 / sc), f'cadre : glisser à l\'intérieur déplace les 4 coins ensemble ({C})')
    # sans sortir de la photo, et sans se déformer
    pg.locator('[data-cgadj]').click(); pg.wait_for_timeout(200); d = ed_box(pg); cx, cy = d['x'] + d['w'] / 2, d['y'] + d['h'] / 2
    pg.mouse.move(cx, cy); pg.mouse.down(); pg.mouse.move(cx - 400, cy - 900, steps=4); pg.mouse.up()
    C2 = ed_ok(pg)
    s.check(near(min(p[0] for p in C2), 0, 0.6) and near(min(p[1] for p in C2), 0, 0.6) and near(C2[1][0] - C2[0][0], C[1][0] - C[0][0], 0.6),
            f'cadre : le cadre s\'arrête au bord de la photo, sans se déformer ({C2})')
    # Maj + flèches : le cadre entier (5 px d'écran par appui)
    pg.locator('[data-cgadj]').click(); pg.wait_for_timeout(200); pg.locator('[data-cgreset]').click(); sc = ed_box(pg)['w'] / w
    pg.locator('[data-cgc="2"]').click(); [pg.keyboard.press('Shift+ArrowRight') for _ in range(2)]; [pg.keyboard.press('Shift+ArrowDown') for _ in range(3)]
    C = ed_ok(pg)
    s.check(same(C, D, 10 / sc, 15 / sc), f'cadre : Maj + flèches déplace le cadre entier ({C})')
    # bouton + : zoom ×1,5 → une flèche déplace le coin de 1 px d'écran = 1 / 1,5 px de la vue d'avant
    pg.locator('[data-cgadj]').click(); pg.wait_for_timeout(200); pg.locator('[data-cgreset]').click(); sc = ed_box(pg)['w'] / w
    p0 = ed_pix(pg); pg.locator('[data-cgz="1"]').click()
    s.check(ed_pix(pg) != p0, 'cadre : le bouton + zoome')
    pg.locator('[data-cgc="0"]').click(); [pg.keyboard.press('ArrowRight') for _ in range(6)]
    C = ed_ok(pg)
    s.check(near(C[0][0], D[0][0] + 6 / (sc * 1.5), 0.5),
            f'cadre : après +, une flèche déplace le coin plus finement ({C[0][0] - D[0][0]:.2f} px, attendu {6 / (sc * 1.5):.2f})')
    # bouton − : retour à la vue entière
    pg.locator('[data-cgadj]').click(); pg.wait_for_timeout(200); pg.locator('[data-cgreset]').click(); p0 = ed_pix(pg)
    pg.locator('[data-cgz="1"]').click(); pg.locator('[data-cgz="-1"]').click()
    s.check(ed_pix(pg) == p0, 'cadre : le bouton − dézoome')
    # pincement ×2 au milieu → une flèche = 1 / 2 px
    d = ed_box(pg); sc = d['w'] / w; pg.evaluate(PINCH, [d['x'] + d['w'] / 2, d['y'] + d['h'] / 2, 30, 60])
    s.check(ed_pix(pg) != p0, 'cadre : le pincement zoome')
    pg.locator('[data-cgc="0"]').click(); [pg.keyboard.press('ArrowDown') for _ in range(8)]
    C = ed_ok(pg)
    s.check(near(C[0][1], D[0][1] + 8 / (sc * 2), 0.5), f'cadre : pincement ×2 ({C[0][1] - D[0][1]:.2f} px, attendu {8 / (sc * 2):.2f})')
    # molette près du coin haut gauche de la photo (hors du cadre), puis la vue glissée au doigt : les coins ne bougent pas
    pg.locator('[data-cgadj]').click(); pg.wait_for_timeout(200); pg.locator('[data-cgreset]').click(); d = ed_box(pg); p0 = ed_pix(pg)
    pg.mouse.move(d['x'] + 6, d['y'] + 6); [pg.mouse.wheel(0, -100) for _ in range(3)]; pg.wait_for_timeout(100)
    p1 = ed_pix(pg); s.check(p1 != p0, 'cadre : la molette zoome (PC)')
    pg.mouse.move(d['x'] + 6, d['y'] + 6); pg.mouse.down(); pg.mouse.move(d['x'] + 6 - 25, d['y'] + 6 - 25, steps=3); pg.mouse.up()
    s.check(ed_pix(pg) != p1, 'cadre : zoomé, glisser hors du cadre déplace la vue')
    C = ed_ok(pg)
    s.check(same(C, D, 0, 0, 0.5), f'cadre : déplacer la vue ne bouge pas les coins ({C})')
    s.errors(pg, 'cadre', journal=False); ctx.close()
    # pré-placement : le dernier contour vu par la caméra, même gris (carte trop petite), ramené à la pleine résolution
    b, dst, _ = photo('pk', 'sombre droite', size=0.3)
    ctx, pg = open_add(s); pg.evaluate(SPY_WARP); cam_img(pg, b)
    tap_scan(pg); pg.wait_for_timeout(2500); pg.locator('[data-sclshot]').click()
    pg.wait_for_selector('.cg-ed', timeout=60000)
    C = ed_ok(pg); k = 720 / 1500
    err = max(min(((C[i][0] - dst[j][0] * k) ** 2 + (C[i][1] - dst[j][1] * k) ** 2) ** 0.5 for j in range(4)) for i in range(4))
    s.check(err < 15, f'cadre : coins placés sur le dernier contour vu par la caméra ({err:.1f} px)')
    s.errors(pg, 'cadre contour vu', journal=False); ctx.close()
    # jamais de contour : le rectangle centré
    ctx, pg = open_add(s); pg.evaluate(SPY_WARP); cam_img(pg, None)
    tap_scan(pg); pg.wait_for_timeout(1500); pg.locator('[data-sclshot]').click()
    pg.wait_for_selector('.cg-ed', timeout=60000)
    C = ed_ok(pg); D = pg.evaluate('cgDefault(720,960)')
    s.check(same(C, D, 0, 0, 1), f'cadre : aucun contour vu → rectangle centré ({C})')
    s.errors(pg, 'cadre sans contour', journal=False); ctx.close()

# ---------- A3 (retour du 3 déc.) : reflets ----------
GLARE = """async([b,dst,game,live])=>{const i=await __b64img(b);let o=cgPixels(i,2400);const k=o.w/i.naturalWidth;let D=dst.map(([x,y])=>[x*k,y*k]);
  if(live){const z=SCAN_PREVIEW/Math.max(o.w,o.h),c=document.createElement('canvas');c.width=Math.round(o.w*z);c.height=Math.round(o.h*z);c.getContext('2d').drawImage(i,0,0,c.width,c.height);
    D=D.map(([x,y])=>[x*c.width/o.w,y*c.height/o.h]);o={d:c.getContext('2d').getImageData(0,0,c.width,c.height).data,w:c.width,h:c.height}}
  const w=live?cgWarp(o,D,126,176):cgWarp(o,D,63*12,88*12),q=cgQuality(w,live?2:12);return{z:scanGlareZone(w,game),g:q.glare,lim:SCAN_GLARE}}"""

def reflets(s):
    ctx, pg = open_add(s)
    # le masque des zones brûlées croisé avec les zones lues de chaque jeu, sur l'aperçu (direct) et sur la photo
    for game in ['pk', 'op', 'mg']:
        for where in ['art', 'nom', 'numero']:
            if game == 'op' and where == 'nom': continue   # One Piece : seul le numéro est lu
            b, dst = holo_photo(game, where)
            for live in (True, False):
                r = pg.evaluate(GLARE, [b64(b), dst, game, live]); want = '' if where == 'art' else where
                s.check(r['z'] == want, f'reflets {game} {where} {"direct" if live else "photo"} : zone « {want or "aucune"} » ({r})')
                if where == 'art': s.check(r['g'] > r['lim'], f'reflets {game} art {"direct" if live else "photo"} : reflet vu (avertissement) ({r})')
    b, dst, _ = photo('pk', 'sombre droite'); r = pg.evaluate(GLARE, [b64(b), dst, 'pk', False])
    s.check(r['z'] == '' and r['g'] <= r['lim'], f'reflets : carte sans reflet → rien ({r})')
    # photo importée : reflet sur l'illustration → lue quand même, avertissement sous le résultat (échec) ou en message (réussite)
    b, _ = holo_photo('pk', 'art'); T = lambda k: pg.evaluate('k=>t(k)', k)
    run_file(pg, b, 'noise')
    s.check(not pg.locator('[data-anyway]').count() and pg.evaluate('window.__zones.length') > 0, 'reflets : reflet sur l\'illustration → la carte est lue')
    s.check(pg.locator('.scan-warn').count() == 1 and T('scan_glare_warn') in pg.inner_text('.scan-warn'), 'reflets : avertissement sous le résultat')
    run_file(pg, b, 'pk')
    toast = pg.evaluate("document.querySelector('.toast')?.textContent||''")
    s.check(T('scan_glare_warn') in toast and not pg.locator('#scanStatus').count(), f'reflets : carte trouvée → avertissement en message ({toast})')
    pg.evaluate("document.querySelectorAll('.toast').forEach(x=>x.remove())")
    b, _, _ = photo('pk', 'sombre droite'); run_file(pg, b, 'pk')
    toast = pg.evaluate("document.querySelector('.toast')?.textContent||''")
    s.check(T('scan_glare_warn') not in toast, 'reflets : carte sans reflet → aucun avertissement')
    # déclencheur : jamais bloqué, même avec un reflet sur le nom (lue, avec l'avertissement)
    b, _ = holo_photo('pk', 'nom')
    pg.evaluate("""async b=>{document.querySelectorAll('.ov').forEach(x=>x.remove());window.__zones=[];window.__ocr='noise';window.__done=0;const i=await __b64img(b),o=cgPixels(i,2400);
      scanCard({pixels:o,corners:null,manual:true},{cards:[],sets:{}},'fr',()=>{}).finally(()=>__done=1)}""", b64(b))
    pg.wait_for_function("window.__done||document.querySelector('[data-anyway],.cg-ed')", timeout=60000); pg.wait_for_timeout(200)
    s.check(not pg.locator('[data-anyway]').count() and pg.evaluate('window.__zones.length') > 0 and pg.locator('.scan-warn').count() == 1,
            'reflets : au déclencheur, un reflet sur le nom ne bloque pas (lue, avec avertissement)')
    s.errors(pg, 'reflets', journal=False); ctx.close()
    # caméra en direct : reflet sur l'illustration → photo prise ; sur le nom ou le numéro → pas de photo, consigne
    for where, shot, hint in [('art', True, 'scan_glare_warn'), ('nom', False, 'scan_live_glare_name'), ('numero', False, 'scan_live_glare_num')]:
        ctx, pg = open_add(s); cam_img(pg, holo_photo('pk', where)[0]); spy_run(pg, 'pk'); tap_scan(pg)
        try: pg.wait_for_function('window.__shots.length', timeout=4000)
        except Exception: pass
        n = pg.evaluate('window.__shots.length'); hs = pg.evaluate('[...window.__hints]')
        s.check((n == 1) == shot, f'reflets direct {where} : photo {"prise" if shot else "bloquée"} ({n})')
        s.check(T(hint) in hs, f'reflets direct {where} : consigne « {T(hint)} » ({hs})')
        if not shot:
            pg.locator('[data-sclshot]').click(); pg.wait_for_timeout(300)
            s.check(pg.evaluate('window.__shots.length') == 1, f'reflets direct {where} : le déclencheur n\'est jamais bloqué')
        s.errors(pg, 'reflets direct ' + where); ctx.close()

# ---------- A1 (retour du 3 déc.) : journal du scan ----------
def scan_log(pg): return pg.evaluate("JSON.parse(localStorage.getItem('pf_errlog')||'[]').filter(r=>r&&r.s==='scan').map(r=>r.m)")

# ---------- A4 (4 déc.) : scanner une photo déjà prise (galerie) ----------
def run_bytes(pg, b, name, mime, ocr='pk'):
    """Comme run_file, mais avec un vrai nom et un vrai type de fichier (la galerie du téléphone)."""
    pg.evaluate("""([b,n,t,o])=>{document.querySelectorAll('.ov').forEach(x=>x.remove());window.__zones=[];window.__ocr=o;window.__turn=0;window.__done=0;window.__q='';
      if(!window.__tw){const g=scanGo;window.scanGo=(...a)=>{if(a[4]===1)__turn++;return g(...a)};window.__tw=1}
      if(!window.__pw){const g=cgPixels;window.cgPixels=(...a)=>{const r=g(...a);window.__px=[r.w,r.h];return r};window.__pw=1}
      window.__px=null;const f=new File([Uint8Array.from(atob(b),c=>c.charCodeAt(0))],n,{type:t});
      (window.__real&&__real.scanCard||scanCard)(f,{cards:[{id:'zz1-005',n:'Carte 5',l:'005',s:'zz1'}],sets:{zz1:{n:'Test',off:165}}},'fr',q=>{window.__q=q}).finally(()=>__done=1)}""", [b64(b), name, mime, ocr])
    pg.wait_for_function("window.__done||document.querySelector('[data-anyway],.cg-ed,[data-rescan]')", timeout=90000)
    pg.wait_for_timeout(300)

def importer(s):
    ctx, pg = open_add(s)
    T = lambda k: pg.evaluate('k=>t(k)', k)
    b, dst, _ = photo('pk', 'sombre droite')
    # bonne photo : même parcours que la caméra (contour, redressement, zones lues), carte trouvée, fenêtre fermée
    run_bytes(pg, b, 'IMG_2041.jpg', 'image/jpeg')
    s.check(pg.evaluate('window.__q') != '' and not pg.locator('#scanStatus').count() and pg.evaluate('window.__turn') == 0,
            f'importer : photo de la galerie → carte lue du premier coup ({pg.evaluate("window.__q")!r})')
    # orientation EXIF : la photo est enregistrée couchée avec l'étiquette « tourner de 90° » (comme un téléphone tenu de côté)
    im = Image.open(io.BytesIO(b)); W, H = im.size
    ex = Image.Exif(); ex[0x0112] = 6; buf = io.BytesIO(); im.rotate(90, expand=True).save(buf, 'JPEG', quality=92, exif=ex)
    run_bytes(pg, buf.getvalue(), 'IMG_2042.jpg', 'image/jpeg')
    px = pg.evaluate('window.__px')
    s.check(px and px[1] > px[0], f'importer : orientation EXIF respectée (photo debout : {px}, fichier couché {H}×{W})')
    s.check(pg.evaluate('window.__q') != '' and pg.evaluate('window.__turn') == 0, f'importer : photo tournée par EXIF → carte lue du premier coup (essais retournés : {pg.evaluate("window.__turn")})')
    # photo très grande (48 Mpx) : réduite avant l'analyse, coins toujours justes, lue
    big = io.BytesIO(); im.resize((W * 4, H * 4), Image.BICUBIC).save(big, 'JPEG', quality=85); big = big.getvalue()
    run_bytes(pg, big, 'IMG_2043.jpg', 'image/jpeg')
    px = pg.evaluate('window.__px')
    s.check(px and max(px) <= 2400, f'importer : photo de {W*4}×{H*4} réduite avant l\'analyse ({px})')
    s.check(pg.evaluate('window.__q') != '', 'importer : photo très grande → carte lue')
    r = pg.evaluate(DETECT, [b64(big), [[x * 4, y * 4] for x, y in dst], False])
    s.check('err' in r and r['err'] <= 0.01 * r['h'] * 63 / 88 * 1.6, f'importer : photo très grande → coins à moins de 1 % de la largeur de la carte ({r})')
    # fichier qui n'est pas une image : message clair, « Reprendre une photo », rien d'autre
    run_bytes(pg, b'Ceci n\'est pas une photo', 'notes.txt', 'text/plain')
    txt = pg.evaluate("document.getElementById('scanStatus')?.textContent||''")
    s.check(txt == T('scan_import_bad'), f'importer : fichier non image → message clair ({txt!r})')
    s.check(pg.locator('[data-rescan]').count() == 1, 'importer : fichier non image → « Reprendre une photo »')
    # HEIC que le navigateur ne sait pas lire : message qui le dit, avec la solution
    run_bytes(pg, b'\x00\x00\x00\x18ftypheic\x00\x00\x00\x00mif1heic' + bytes(200), 'IMG_2044.HEIC', 'image/heic')
    txt = pg.evaluate("document.getElementById('scanStatus')?.textContent||''")
    s.check(txt == T('scan_import_heic'), f'importer : HEIC illisible → message HEIC ({txt!r})')
    s.check(pg.locator('[data-rescan]').count() == 1, 'importer : HEIC illisible → « Reprendre une photo »')
    s.errors(pg, 'importer', journal=False); ctx.close()
    # caméra refusée ou absente (PC) : « Importer une photo » est le bouton principal, visible, dans l'aperçu caméra
    for mode in ['deny', 'none']:
        ctx, pg = open_add(s); spy_run(pg, 'pk')
        if mode == 'deny': pg.evaluate("__cam.mode='deny'")
        else: pg.evaluate("Object.defineProperty(navigator,'mediaDevices',{configurable:true,get:()=>undefined})")
        tap_scan(pg); pg.wait_for_timeout(500)
        b_imp = pg.evaluate("""(()=>{const e=document.querySelector('.scl [data-sclimp]');if(!e)return null;const r=e.getBoundingClientRect();
          return{primary:e.classList.contains('primary'),vis:r.width>=44&&r.height>=36&&r.bottom<=innerHeight&&getComputedStyle(e).visibility!=='hidden'}})()""")
        s.check(b_imp and b_imp['primary'] and b_imp['vis'], f'importer : caméra {"refusée" if mode=="deny" else "absente"} → « Importer une photo » en avant et visible ({b_imp})')
        s.errors(pg, f'importer camera {mode}'); ctx.close()
    # caméra qui marche : le bouton est là aussi, à côté du déclencheur (pas dans un menu)
    ctx, pg = open_add(s); cam_img(pg, b); spy_run(pg, 'pk'); pg.evaluate("__cam.mode='move'")
    tap_scan(pg); pg.wait_for_timeout(800)
    v = pg.evaluate("""(()=>{const e=document.querySelector('.scl [data-sclimp]');if(!e)return 0;const r=e.getBoundingClientRect();return r.width>=44&&r.height>=36&&r.bottom<=innerHeight})()""")
    s.check(v, 'importer : caméra en marche → « Importer une photo » visible sans menu')
    pg.evaluate('closeModal()'); s.errors(pg, 'importer camera'); ctx.close()

def journal(s):
    b_ok, _, _ = photo('pk', 'sombre droite')
    cases = [('pas_de_contour', None, ''), ('carte_coupee', photo('pk', 'sombre droite', shift=(0.33, 0))[0], ''),
             ('trop_petite', photo('pk', 'sombre droite', size=0.3)[0], ''), ('proportions', rect_photo(), ''),
             ('reflet_nom', holo_photo('pk', 'nom')[0], ''), ('reflet_numero', holo_photo('pk', 'numero')[0], ''),
             ('carte_bouge', b_ok, 'move'),
             # flou : l'aperçu (≈ 320 à 360 px) ne voit le flou qu'au-delà de ≈ 45 px de flou sur la photo (mesuré le 3 déc. ; noté au RETEX)
             ('flou', photo('pk', 'sombre droite', blur=60)[0], '')]
    for code, b, mode in cases:
        ctx, pg = open_add(s); cam_img(pg, b); spy_run(pg, 'pk')
        if mode: pg.evaluate(f"__cam.mode='{mode}'")
        tap_scan(pg); pg.wait_for_timeout(3000); pg.evaluate('closeModal()'); pg.wait_for_timeout(200)
        L = scan_log(pg)
        s.check('scan : ' + code in L, f'journal {code} : la raison est notée ({L})')
        # carte immobile : jamais « carte_bouge », même à la 1re analyse (Contrôle béton du 15 déc. : sans contour précédent, la 1re
        # analyse notait « carte_bouge » puis le journal se taisait 2 s, et « flou » n'arrivait jamais sur un téléphone lent)
        if mode != 'move': s.check('scan : carte_bouge' not in L, f'journal {code} : carte immobile, jamais « carte_bouge » ({L})')
        s.check(bool(L) and L[0].startswith('scan fin : ') and 'photo auto : non' in L[0] and f'raison la plus fréquente : {code}' in L[0],
                f'journal {code} : résumé à la sortie ({L[:1]})')
        s.check(all(len(m) < 300 and 'data:' not in m and 'base64' not in m for m in L), f'journal {code} : aucune image, lignes courtes')
        s.check(len([m for m in L if m.startswith('scan : ')]) <= 3, f'journal {code} : pas une ligne par image analysée ({len(L)} lignes)')
        ctx.close()
    # une ligne quand la raison change, au plus une toutes les 2 s (la raison change toutes les 250 ms pendant 5 s)
    ctx, pg = open_add(s); spy_run(pg, 'pk')
    pg.evaluate("async([a,b])=>{window.__ia=await __b64img(a);window.__ib=await __b64img(b);__cam.img=__ia;let k=0;setInterval(()=>{__cam.img=++k%2?__ib:__ia},250)}",
                [b64(photo('pk', 'sombre droite', shift=(0.33, 0))[0]), b64(rect_photo())])
    tap_scan(pg); pg.wait_for_timeout(5200)
    t = pg.evaluate("JSON.parse(localStorage.getItem('pf_errlog')||'[]').filter(r=>r.s==='scan').map(r=>r.t).reverse()")
    s.check(2 <= len(t) <= 3 and all(t[i + 1] - t[i] >= 1990 for i in range(len(t) - 1)), f'journal : au plus une ligne toutes les 2 s ({len(t)} lignes, {t})')
    ctx.close()
    # photo automatique prise, carte lue : « photo auto : oui », coins à la main : non
    ctx, pg = open_add(s); cam_img(pg, b_ok)
    pg.evaluate("window.__ocr='pk';window.openCard=()=>{}")
    tap_scan(pg); pg.wait_for_function("!document.querySelector('.scl')&&!document.getElementById('scanStatus')", timeout=30000); pg.wait_for_timeout(200)
    L = scan_log(pg)
    s.check(bool(L) and L[0].startswith('scan fin : ') and '· direct ·' in L[0] and 'photo auto : oui' in L[0] and 'coins à la main : non' in L[0],
            f'journal : photo auto prise → résumé « oui » ({L[:1]})')
    import re as _re
    s.check(bool(L) and _re.match(r'scan fin : \d+\.\d s ·', L[0]) is not None, f'journal : le résumé donne la durée ({L[:1]})')
    ctx.close()
    # rien trouvé, déclencheur, coins à la main : « coins à la main : oui »
    ctx, pg = open_add(s); cam_img(pg, None); tap_scan(pg); pg.wait_for_timeout(1500); pg.locator('[data-sclshot]').click()
    pg.wait_for_selector('.cg-ed', timeout=60000); pg.evaluate('closeModal()'); pg.wait_for_timeout(200)
    L = scan_log(pg)
    s.check(bool(L) and 'photo auto : non' in L[0] and 'coins à la main : oui' in L[0] and 'raison la plus fréquente : pas_de_contour' in L[0],
            f'journal : coins à la main → résumé « oui » ({L[:1]})')
    ctx.close()
    # photo importée : un résumé à elle seule
    ctx, pg = open_add(s); run_file(pg, noise_photo(), 'noise'); pg.evaluate('closeModal()'); pg.wait_for_timeout(200)
    L = scan_log(pg)
    s.check(len(L) == 1 and '· import ·' in L[0] and 'coins à la main : oui' in L[0], f'journal : photo importée → un résumé ({L})')
    # journal plafonné comme avant (20 lignes) ; au plus 12 lignes du scan, qui partent les premières (les vraies erreurs restent)
    r = pg.evaluate("""()=>{localStorage.setItem('pf_errlog','[]');for(let i=0;i<15;i++)logErr('vraie '+i,'test');const S=scanSessStart('direct');
      for(let i=0;i<30;i++)scanReason(S,'c'+(i%2),i*3000);const l=JSON.parse(localStorage.getItem('pf_errlog'));const a={n:l.length,vraies:l.filter(r=>r.s==='test').length};
      localStorage.setItem('pf_errlog','[]');for(let i=0;i<30;i++)scanReason(S,'c'+(i%2),1e6+i*3000);a.scan=JSON.parse(localStorage.getItem('pf_errlog')).length;
      for(let i=0;i<30;i++)logErr('vraie '+i,'test');a.fin=JSON.parse(localStorage.getItem('pf_errlog')).length;scanSess=null;return a}""")
    s.check(r['n'] == 20 and r['vraies'] == 15, f'journal : 20 lignes au plus, les vraies erreurs ne sont pas chassées ({r})')
    s.check(r['scan'] == 12 and r['fin'] == 20, f'journal : 12 lignes du scan au plus, 20 lignes en tout ({r})')
    pg.evaluate("localStorage.removeItem('pf_errlog')"); s.errors(pg, 'journal'); ctx.close()
    # le journal plein (12 lignes de scan, résumé le plus long, vraies erreurs très longues) dans Réglages → Aide : rien ne déborde
    long = 'scan fin : 123.4 s · direct · raison la plus fréquente : pas_de_contour · photo auto : non · coins à la main : oui'
    for vw, vh, theme, lang in [(320, 640, 'dark', 'fr'), (390, 844, 'light', 'en'), (1280, 800, 'light', 'fr')]:
        ctx, pg = open_add(s, 'pk', vw, vh, theme, lang)
        pg.evaluate("""l=>{for(let i=0;i<14;i++)logErr(i%3?'scan : reflet_numero':l,'scan');
          for(let i=0;i<8;i++)logErr('TypeError: Cannot read properties of undefined (reading '+'x'.repeat(180)+')','js/scan.js:'+i);openErrLog()}""", long)
        pg.wait_for_selector('.el-pre')
        r = pg.evaluate(r"""(()=>{const p=document.querySelector('.el-pre'),m=document.querySelector('.modal'),t=p.textContent;
          return{side:document.scrollingElement.scrollWidth>innerWidth+1||m.scrollWidth>m.clientWidth+1||p.scrollWidth>p.clientWidth+1,
            scan:(t.match(/\(scan\)/g)||[]).length,err:(t.match(/TypeError/g)||[]).length,fin:t.includes('scan fin')}})()""")
        s.check(not r['side'] and r['scan'] == 12 and r['err'] == 8 and r['fin'],
                f'journal plein dans Réglages ({vw} px {theme} {lang}) : 12 lignes de scan au plus, vraies erreurs gardées, rien ne déborde ({r})')
        s.errors(pg, f'journal plein {vw}', journal=False); ctx.close()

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
    # début de la 1re analyse qui voit la carte : la ½ s se compte de là (depuis l'appui, la mise en route de la caméra et les
    # 3 analyses stables d'affilée suffisaient à la masquer)
    pg.evaluate("""(()=>{window.__vu=0;const f=window.cgDetect;window.cgDetect=(...a)=>{const t=performance.now(),r=f(...a);
      if(r&&r.corners&&!r.why&&!__vu)__vu=t;return r}})()""")
    tap_scan(pg)
    s.check(pg.locator('.scl').count() == 1, 'direct : le bouton photo ouvre la caméra en direct')
    try: pg.wait_for_function('window.__shots.length', timeout=15000)
    except Exception: pass
    sh = pg.evaluate('window.__shots')
    s.check(len(sh) == 1 and sh[0] != 'file' and sh[0]['C'], f'direct : carte immobile → photo prise seule, coins fournis ({str(sh)[:120]})')
    if sh and sh[0] != 'file':
        s.check(sh[0]['w'] >= 700, f'direct : photo à la résolution de la caméra ({sh[0]["w"]} px)')
        vu = pg.evaluate('window.__vu')
        s.check(vu and sh[0]['t'] - vu >= 490, f'direct : pas avant ½ s de contour stable ({sh[0]["t"] - vu:.0f} ms après la carte vue)')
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
    # téléphone lent (Contrôle béton du 3 déc.) : chaque analyse prend 250 ms (une tous les ≈ 0,6 s) ; la ½ s de contour stable ne
    # suffit pas, il faut 3 analyses stables d'affilée : photo à la 4e analyse au plus tôt (avant : dès la 2e, une carte qui bougeait
    # pouvait tomber deux fois au même endroit)
    ctx, pg = open_add(s); cam_img(pg, b_ok); spy_run(pg, 'pk')
    pg.evaluate("""(()=>{window.__nd=0;window.__ndShot=0;const f=window.cgDetect;window.cgDetect=(...a)=>{const t=performance.now();while(performance.now()-t<250);
      __nd++;return f(...a)};const p=__shots.push.bind(__shots);__shots.push=(...a)=>{__ndShot=__nd;return p(...a)}})()""")
    tap_scan(pg)
    try: pg.wait_for_function('window.__shots.length', timeout=20000)
    except Exception: pass
    n = pg.evaluate('[window.__shots.length,window.__ndShot]')
    s.check(n[0] == 1 and n[1] >= 4, f'direct : téléphone lent → photo seulement après 3 analyses stables d\'affilée (photos, analyses avant la photo : {n})')
    s.errors(pg, 'direct lent'); ctx.close()
    # carte qui bouge : jamais de photo ; fermeture → caméra arrêtée
    ctx, pg = open_add(s); cam_img(pg, b_ok); spy_run(pg, 'pk'); pg.evaluate("__cam.mode='move'")
    tap_scan(pg); pg.wait_for_timeout(4000)
    r = pg.evaluate("[window.__shots.length,document.querySelectorAll('.scl').length,[...(window.__hints||[])]]")
    s.check(r[0] == 0 and r[1] == 1, f'direct : carte qui bouge → pas de photo (photos, fenêtre, conseils vus : {r})')
    pg.evaluate('closeModal()'); pg.wait_for_timeout(200)
    s.check(tracks_ended(pg), 'direct : fenêtre fermée → caméra arrêtée')
    s.errors(pg, 'direct bouge'); ctx.close()
    # lot 14f (25 déc. 2026, carte en main de l'utilisateur : « carte_bouge » 10 s de suite) : le contour saute tout seul (ici ± 3 %), l'image
    # presque pas → photo seule, et coins sauteurs pas repris (cherchés sur la photo) ; carte qui glisse → jamais, même sur un téléphone lent
    for mode, slow, want in (('main', 0, 1), ('main', 250, 1), ('glisse', 0, 0), ('glisse', 250, 0)):
        ctx, pg = open_add(s); cam_img(pg, b_ok); spy_run(pg, 'pk')
        pg.evaluate("""([m,w])=>{__cam.mode=m;let n=0;const f=window.cgDetect;window.cgDetect=(...a)=>{const t=performance.now();while(performance.now()-t<w);
          const r=f(...a);if(m==='main'&&r&&r.corners&&!r.why){const e=(n++%2?1:-1)*0.03*Math.min(a[0].w,a[0].h);r.corners=r.corners.map((p,i)=>i?p:[p[0]+e,p[1]])}return r}}""", [mode, slow])
        tap_scan(pg)
        try: pg.wait_for_function('window.__shots.length', timeout=15000 if want else 5000)
        except Exception: pass
        sh = pg.evaluate('window.__shots'); lab = f"direct : carte {'tenue en main, contour qui saute' if want else 'qui glisse'}{', téléphone lent' if slow else ''}"
        s.check(len(sh) == want, f"{lab} → {'photo prise seule' if want else 'pas de photo'} ({str(sh)[:90]})")
        if want and sh: s.check(sh[0]['C'] is None, f'{lab} → coins cherchés sur la photo, pas ceux qui sautent ({str(sh)[:90]})')
        s.errors(pg, f'{lab}'); ctx.close()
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
    for b in [None, photo('pk', 'sombre droite', shift=(0.33, 0))[0], holo_photo('pk', 'nom')[0], holo_photo('pk', 'numero')[0], b_ok]:
        cam_img(pg, b); tap_scan(pg); pg.wait_for_timeout(5200 if b is None else 2500)
        seen |= set(pg.evaluate('[...window.__hints]')); pg.evaluate('closeModal()'); pg.wait_for_timeout(150)
    ctx.close()
    for b in [b_ok, holo_photo('pk', 'art')[0]]:
        ctx, pg = open_add(s); cam_img(pg, b); spy_run(pg, 'pk'); tap_scan(pg); pg.wait_for_timeout(2500)
        seen |= set(pg.evaluate('[...window.__hints]')); ctx.close()
    ctx, pg = open_add(s); spy_run(pg, 'pk'); pg.evaluate("__cam.mode='deny'"); tap_scan(pg); pg.wait_for_timeout(500)
    seen |= set(pg.evaluate('[...window.__hints]'))
    keys = ['scan_live_starting', 'scan_live_closer', 'scan_live_cut', 'scan_live_glare_name', 'scan_live_glare_num', 'scan_glare_warn', 'scan_live_still',
            'scan_live_bg', 'scan_live_tap', 'scan_live_nocam']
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
            fits(pg, where + ' coins à la main', s, '[data-cgc], [data-cgz], [data-cgok], [data-cgreset], .mclose')
            cw = pg.evaluate("(()=>{const c=document.querySelector('.cg-cv').getBoundingClientRect(),m=document.querySelector('.modal').getBoundingClientRect();return c.left>=m.left&&c.right<=m.right})()")
            s.check(cw, f'{where} coins à la main : la photo tient dans la fenêtre')
            b, _ = holo_photo('pk', 'nom'); run_file(pg, b, 'noise')
            fits(pg, where + ' photo signalée', s, '.scan-btns button, .mclose')
            # A4 : photo HEIC illisible (le plus long des messages d'import) et caméra refusée (import en avant)
            run_bytes(pg, b'\x00\x00\x00\x18ftypheic' + bytes(64), 'IMG_1.HEIC', 'image/heic', 'noise')
            fits(pg, where + ' photo illisible', s, '#scanStatus, .scan-btns button, .mclose')
            pg.evaluate("closeModal();__cam.mode='deny'"); pg.wait_for_timeout(150); tap_scan(pg); pg.wait_for_timeout(500)
            fits(pg, where + ' caméra refusée', s, '.scl-hint, .scl button:not([hidden]), .mclose')
            s.errors(pg, where, journal=False); ctx.close()

SABOTAGES = {
    'toploader': {'js': [('    if(inner){best=inner;etui=\'clair\'}', '')], 'only': 'coins'},
    'etui-clarte': {'js': [('a>0&&b>=0.5*a&&b<=1.12*a&&', '')], 'only': 'etui'},
    'etui-teinte': {'js': [('Math.abs(t[2]-ring[2])<0.28})};', 'Math.abs(t[2]-ring[2])<0})};')], 'only': 'etui'},
    'etui-cote-commun': {'js': [('if([0,1,2,3].some(j=>onLine(c.Q[j],c.Q[(j+1)%4],A,B)))sh++;else return false}', 'sh++}')], 'only': 'coins'},
    'etui-fond-gris': {'js': [('Math.max(...ring)-Math.min(...ring)>0.15', 'true')], 'only': 'coins'},
    'etui-melange': {'js': [('      if(inner.length){best=bestOf(inner);etui=\'colore\'}', '')], 'only': 'etui'},
    'proportions': {'js': [('const CG_RMIN=0.65,CG_RMAX=0.84;', 'const CG_RMIN=0.5,CG_RMAX=0.84;')], 'only': 'coins'},
    'marge': {'js': [('0.72&&c.area/best.area<0.96&&c.Q.every(p=>cgInside(p,big))', '0.72&&c.area/best.area<0.96&&c.Q.every(p=>cgInside(p,best.Q))')], 'only': 'coins'},
    'sous-plastique': {'js': [('&&Math.abs(b.n-pn)>12)', ')')], 'only': 'coins'},
    'coupee': {'js': [("return{why:cands.length||cgCut(G,E,L)?'cut':'none',G,ratio};", "return{why:cands.length?'cut':'none',G,ratio};")], 'only': 'direct'},
    'affinage': {'js': [('  if(out.some((p,i)=>Math.hypot(p[0]-C[i][0],p[1]-C[i][1])>size*0.03))return cgSleeve(o,C);', '  out.forEach(p=>{p[0]+=9});')], 'only': 'coins'},
    'chemin': {'js': [('import(PHASH_URL())', "import('./tools/phash.mjs')")], 'only': 'image'},
    'empreinte': {'js': [("const fp=img.cgCard?mod.cardFingerprints(g,w,hh,game):", "const fp=0?mod.cardFingerprints(g,w,hh,game):"),
                         ("  const g=mod.toGray(x.getImageData(0,0,w,hh).data,w,hh);", "  const g=mod.toGray(x.getImageData(0,0,w,hh).data,w,hh).map((v,i)=>i%w<w*0.2?0:v);")], 'only': 'image'},
    'zone': {'js': [("pk:{name:[0.02,0.78,0.02,0.12],", "pk:{name:[0,1,0,1],")], 'only': 'flux'},
    'retournee': {'js': [('return scanGo(ui,px,cgTurn(C),o,1,res,true);', 'return;')], 'only': 'flux'},
    'retour-inutile': {'js': [("    closeModal();apply(q);\n    if(found.length===1)", "    if(!last)return{retry:true,r};closeModal();apply(q);\n    if(found.length===1)")], 'only': 'flux'},
    'nom-retourne': {'js': [("const nm=/\\p{L}{3,}/u.test(prev?.top||'')?prev.top:top;", "const nm=top;")], 'only': 'flux'},
    'reflet': {'js': [('const SCAN_SHARP=0.035,SCAN_GLARE=0.02;', 'const SCAN_SHARP=0.035,SCAN_GLARE=2;')], 'only': 'reflets'},
    'reflet-zone': {'js': [('const SCAN_ZGLARE=0.05;', 'const SCAN_ZGLARE=2;')], 'only': 'reflets'},
    'reflet-partout': {'js': [("why=gz&&!ui.manual?'scan_q_glare_'+gz:", "why=(gz||q.glare>SCAN_GLARE)&&!ui.manual?'scan_q_glare_'+(gz||'nom'):")], 'only': 'reflets'},
    'reflet-direct': {'js': [("    if(gz){stableAt=now;still=0;scanReason(", "    if(gz||q&&q.glare>SCAN_GLARE){stableAt=now;still=0;scanReason(")], 'only': 'reflets'},
    'reflet-avert': {'js': [('ui.warn=!why&&(!!gz||q.glare>SCAN_GLARE);', 'ui.warn=false;')], 'only': 'reflets'},
    'reflet-manuel': {'js': [("why=gz&&!ui.manual?", "why=gz?")], 'only': 'reflets'},
    'reflet-numero': {'js': [("if((Z.num||Z.foot||[]).some(z=>part(z)>SCAN_ZGLARE))return 'numero';", "")], 'only': 'reflets'},
    # Chrome applique toujours l'orientation EXIF (aucune option ne l'en empêche) : le sabotage simule un navigateur qui l'ignore (photo recouchée)
    'import-exif': {'js': [("i.onload=()=>res(i);i.onerror=e=>", "i.onload=()=>{const c=document.createElement('canvas');c.width=i.naturalHeight;c.height=i.naturalWidth;"
                                "const x=c.getContext('2d');x.translate(0,c.height);x.rotate(-Math.PI/2);x.drawImage(i,0,0);res(c)};i.onerror=e=>")], 'only': 'importer'},
    'import-reduit': {'js': [("px=cgPixels(img,2400);", "px=cgPixels(img,9000);")], 'only': 'importer'},
    'import-message': {'js': [("t(heic?'scan_import_heic':'scan_import_bad')", "t('import_bad')")], 'only': 'importer'},
    'import-heic': {'js': [("const heic=/hei[cf]/i.test(", "const heic=0&&/hei[cf]/i.test(")], 'only': 'importer'},
    'import-reprendre': {'js': [("scanHelp(ui.outEl,'',ui.inputId);return}", "return}")], 'only': 'importer'},
    'import-nocam': {'js': [("m.querySelector('[data-sclimp]').classList.add('primary')}", "}")], 'only': 'importer'},
    'journal-raison': {'js': [("S.logged=code;S.logAt=now;logErr('scan : '+code,'scan')", "S.logged=code;S.logAt=now")], 'only': 'journal'},
    'journal-cadence': {'js': [("if(code&&code!==S.logged&&now-S.logAt>=2000)", "if(code&&code!==S.logged)")], 'only': 'journal'},
    'journal-chaque': {'js': [("if(code&&code!==S.logged&&now-S.logAt>=2000)", "if(code&&now-S.logAt>=0)")], 'only': 'journal'},
    'journal-resume': {'js': [("  const S=scanSess;if(!S)return;scanSess=null;", "  const S=scanSess;if(!S)return;scanSess=null;return;")], 'only': 'journal'},
    'journal-auto': {'js': [("&&still>=SCAN_STILL_N&&sharp){S.auto=true;", "&&still>=SCAN_STILL_N&&sharp){")], 'only': 'journal'},
    'journal-manuel': {'js': [("if(scanSess)scanSess.manual=true;", "")], 'only': 'journal'},
    'journal-plafond': {'js': [("l=l.filter(r=>!(r&&r.s==='scan')||++n<=12);", "")], 'only': 'journal'},
    'journal-chasse': {'js': [("const i=l.map(r=>r&&r.s).lastIndexOf('scan');l.splice(i<0?l.length-1:i,1)", "l.pop()")], 'only': 'journal'},
    'journal-proportions': {'js': [("const ratio=!cands.length&&", "const ratio=false&&")], 'only': 'journal'},
    'journal-flou': {'js': [("scanReason(S,moved?'carte_bouge':!sharp?'flou':'',now);", "scanReason(S,moved?'carte_bouge':'',now);")], 'only': 'journal'},
    'journal-1re-analyse': {'js': [("const moved=!steady&&!!(last&&last.C);", "const moved=!steady;")], 'only': 'journal'},
    'pochette': {'js': [('function cgSleeve(o,C){', 'function cgSleeve(o,C){return null;')], 'only': 'pochette'},
    'pochette-bord': {'js': [('a1=i0+Math.ceil(0.6*mm/st);', 'a1=i0+Math.ceil(2.5*mm/st);')], 'only': 'pochette'},
    'separe': {'js': [('if(c>0.55&&cgSep(G,P,R,qx,qy)<0.85)return null', 'if(c>0.55)return null')], 'only': 'etui'},
    'apercu-320': {'js': [('const SCAN_PREVIEW=360;', 'const SCAN_PREVIEW=320;')], 'only': 'apercu'},
    'cadre-glisser': {'js': [("    else if(cgInside(p,C)){ev.preventDefault();mode='frame';", "    else if(0){ev.preventDefault();mode='frame';")], 'only': 'cadre'},
    'cadre-bord': {'js': [("dx=Math.max(-Math.min(...xs),Math.min(o.w-Math.max(...xs),dx));", "")], 'only': 'cadre'},
    'cadre-maj': {'js': [("if(ev.shiftKey)shift(C,d[0]*5,d[1]*5);else ", "")], 'only': 'cadre'},
    'cadre-zoom': {'js': [("box.querySelectorAll('[data-cgz]').forEach(b=>b.onclick=()=>{zoomAt(", "box.querySelectorAll('[data-cgz]').forEach(b=>b.onclick=()=>{(()=>{})(")], 'only': 'cadre'},
    'cadre-pincement': {'js': [("    if(mode==='pinch'&&pts.size===2){", "    if(0){")], 'only': 'cadre'},
    'cadre-molette': {'js': [("cv.addEventListener('wheel',ev=>{ev.preventDefault();", "cv.addEventListener('wheel',ev=>{ev.preventDefault();return;")], 'only': 'cadre'},
    'cadre-vue': {'js': [("    else if(z>1){ev.preventDefault();mode='pan';", "    else if(0){ev.preventDefault();mode='pan';")], 'only': 'cadre'},
    'cadre-petit': {'js': [("const sc=Math.min(avW/o.w,avH/o.h),", "const sc=Math.min(avW/o.w,avH/o.h)*0.6,")], 'only': 'cadre'},
    'cadre-vu': {'js': [("if(!C)return scanAdjust(ui,px,seen||cgDefault(px.w,px.h),o,'scan_nocard');", "if(!C)return scanAdjust(ui,px,cgDefault(px.w,px.h),o,'scan_nocard');")], 'only': 'cadre'},
    'cadre-vu-gris': {'js': [("    if(f.corners)seen={C:f.corners,o};", "    if(ok)seen={C:f.corners,o};")], 'only': 'cadre'},
    'flou': {'js': [('const SCAN_SHARP=0.035,SCAN_GLARE=0.02;', 'const SCAN_SHARP=0.5,SCAN_GLARE=0.02;')], 'only': 'qualite'},
    'clavier': {'js': [("ArrowUp:[0,-st],ArrowDown:[0,st]}[ev.key];", "ArrowUp:[0,-st],ArrowDown:[0,st]}[ev.key+'x'];")], 'only': 'coins_main'},
    'loupe': {'js': [('  function showLoupe(i){', '  function showLoupe(i){return;')], 'only': 'coins_main'},
    'recentrer': {'js': [("box.querySelector('[data-cgreset]').onclick=()=>{C=cgDefault(o.w,o.h);z=1;", "box.querySelector('[data-cgreset]').onclick=()=>{z=1;")], 'only': 'coins_main'},
    'stable': {'js': [('    if(!steady){stableAt=now;still=0}else still++;\n', '    still++;\n')], 'only': 'direct'},
    'main-contour': {'js': [("shift=ok&&last&&last.C?scanShift(last.g,g0,f.corners):0,", "shift=ok&&last&&last.C?100*Math.max(...f.corners.map((p,i)=>Math.hypot(p[0]-last.C[i][0],p[1]-last.C[i][1])))/Math.min(o.w,o.h):0,")], 'only': 'direct'},
    'main-glisse': {'js': [('const SCAN_MOVE=20,', 'const SCAN_MOVE=2000,')], 'only': 'direct'},
    'main-coins': {'js': [('take(same?f.corners', 'take(ok?f.corners')], 'only': 'direct'},
    'images-stables': {'js': [('&&still>=SCAN_STILL_N&&', '&&')], 'only': 'direct'},
    'trop-tot': {'js': [('const SCAN_STILL=500;', 'const SCAN_STILL=0;')], 'only': 'direct'},
    'camera-ouverte': {'js': [('const stop=()=>{alive=false;cancelAnimationFrame(raf);scanCamStop();', 'const stop=()=>{alive=false;cancelAnimationFrame(raf);')], 'only': 'direct'},
    'arriere-plan': {'js': [('const vis=()=>{if(document.hidden){scanCamStop();cancelAnimationFrame(raf)}', 'const vis=()=>{if(document.hidden){cancelAnimationFrame(raf)}')], 'only': 'direct'},
    'option': {'js': [("    if(settings.autoScan===false){scanReason(S,'',now);say('scan_live_tap');return}\n", '')], 'only': 'direct'},
    'refus': {'js': [("    catch(_){return nocam()}", "    catch(_){return}")], 'only': 'direct'},
    'double-ecoute': {'js': [('input.scanRun=run;if(input.scanWired)return;input.scanWired=1;', 'input.scanRun=run;')], 'only': 'direct'},
    'cadence': {'js': [('next=now+Math.max(100,2.5*dt);', 'next=0;')], 'only': 'fluide'},
    'interrupteur': {'js': [("q('#sAuto').onclick=()=>{settings.autoScan=settings.autoScan===false;saveSettings();render()};", "q('#sAuto').onclick=()=>{};")], 'only': 'reglages'},
    'deborde': {'css': '.scl-btns{width:900px}', 'only': 'ecrans'},
    'petit-bouton': {'css': '.cg-corners .chip{min-height:0;padding:0 4px;font-size:9px;line-height:10px}', 'only': 'ecrans'},
    'petit-zoom': {'css': '.cg-zoom .chip{min-height:0;min-width:0;padding:0 2px;font-size:9px;line-height:10px}', 'only': 'ecrans'},
}

if __name__ == '__main__':
    main('Scan en mode document (scan_document_t)', body, SABOTAGES)
