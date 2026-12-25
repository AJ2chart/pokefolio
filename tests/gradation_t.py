# « Vérifier pour la gradation » (js/gradation.js, 1er déc. 2026) : centrage recto ET verso, bords et coins, pastille et filtre.
#   python3 tests/gradation_t.py [--selftest] [--slow] [--only mesure|biais|vide|grand|bois|etuis|faces|bareme|blanchiment|photo|sansbordure|galerie|camera|parcours|donnees|ecrans|precision|zoneverte]
# Les photos sont fabriquées ici (Pillow + numpy) : carte au centrage connu (bordure, illustration, coins arrondis), posée sur un fond,
# tournée, en vraie perspective, avec du grain et un léger flou. Rien n'est mis en dur : seuils et textes sont lus dans le code.
# mesure      : recto et verso des 3 jeux (Pokémon jaune / verso bleu, Magic bordure noire / verso brun, One Piece) à 50/50, 55/45,
#               60/40, 70/30 : chaque ratio mesuré à ± 1 point.
# biais       : 6 déc. : redressement par les 4 coins : recto et verso des 3 jeux en perspective faible, moyenne et forte, mesurés à
#               ± 1 point ; perspective forte → alerte « de biais » (pas les autres) ; homographie sabotée (selftest) → l'écart apparaît.
# vide        : photo sans carte (fond uni) → « Carte non trouvée sur la photo : place ses 4 coins. », rectangle par défaut, pas de plantage.
# grand       : retour du 6 déc. : sur un téléphone, outil des coins grand (≥ 60 % de la hauteur) et bouton de coin = zoom sur ce coin ;
#               4 lignes : image non rétrécie, ligne choisie suit le doigt glissé n'importe où, atteint le bord, loupe dans l'image.
# faces       : recto 50/50 + verso 80/20 → pas de PSA 10, « limité par le verso » ; l'inverse → « limité par le recto ».
# bareme      : les seuils du code correspondent aux textes officiels relevés (PSA, CGC, BGS), statuts « candidate » / « à vérifier ».
# blanchiment : blanchiment artificiel sur un coin du verso (3 couleurs) → bon coin signalé ; verso propre → RAS.
# bois        : retour du 3 déc. (« Carte coupée ou introuvable ») : carte sur du bois ou un tissu à motifs : trouvée et mesurée à
#               ± 1 point ; carte dans un étui sur du bois clair (aussi quand il remplit la photo) : « sors-la de son étui », jamais un centrage faux.
# etuis       : RETEX 1 du 3 déc. : étui qui remplit la photo → « sors-la de son étui », carte qui frôle le bord → « Recule un peu » (C1) ;
#               étui au rebord clair sur fond sombre → reconnu ; verso bleu, bordure blanche étroite sur fond sombre, sans étui → mesurés (C2)
# photo       : photo floue / reflet / carte coupée / carte trop petite → bonne raison et « Reprendre une photo ».
# refletbord  : reflet sur un bord → mesuré, ce côté seul incertain (marge + raison) ; bordure blanche jamais prise pour un reflet ;
#               blanc au milieu : photos du vendeur mesurées, carte en main refusée (RETEX 2, A6).
# sansbordure : recto sans bordure → message, aucun chiffre au recto, verso mesuré quand même ; placement à la main possible.
# galerie     : 6 déc. : « Importer une photo » (galerie) à côté de l'appareil photo, au recto et au verso, même analyse ;
#               fichier non image et HEIC illisible → message clair.
# camera      : 6 déc. : caméra guidée du scan dans la fenêtre (fausse caméra) : photo automatique recto et verso → mesurés,
#               reflet n'importe où sur la carte → pas de photo + consigne, Annuler, Importer, fermeture et arrière-plan → caméra arrêtée,
#               sans caméra utilisable → appareil photo du téléphone ; 320 / 412 / 1366 : rien ne déborde ; 13 déc. : guidage de la prise
#               (décentrée → « centre la carte » avant tout, inclinée, trop près, trop loin : pas de photo) ; scan simple jamais guidé.
# parcours    : fiche (bouton en haut) → recto → 4 coins (outil du scan) → 4 lignes (doigt, clavier, −/+ d'un pixel, Réinitialiser,
#               Retour aux coins ; ratios en direct colorés = ceux du résultat) → verso → résultat → liste → enregistrement → résumé sur la fiche ;
#               photo de biais → alerte, Reprendre / Continuer, face marquée, jamais « Candidate » ; proposition après un scan (Oui,
#               Plus tard ×3, Ne plus proposer, réglage) ; filtre « Gradation » en pastilles (candidates / à vérifier / pas vérifiées) ;
#               verso passé → question puis « À vérifier » ; pastilles, filtre, carte gradée sans bouton, photos oubliées à la fermeture.
# donnees     : champ gc nettoyé (sauvegarde piégée), gardé par une sauvegarde puis restauration, et par la fusion de la synchro.
# ecrans      : 320 / 412 / 1366 × sombre / clair × FR / EN × Mode Safe, données extrêmes : rien ne déborde, aucun texte cassé,
#               chaque texte conditionnel de la vérification affiché au moins une fois.
# neuf        : 23 déc. (lot 14c) : nouveau moteur dans l'écran (carte trouvée sans coins ni lignes, traits, « Corriger à la main », verso, 2ᵉ photo
#               tournée, données inchangées) et chaque secours vers l'ancien parcours sans message ; seule la recherche (OpenCV) est simulée.
# precision   : 13 déc. (brief gradation-deux-modes.md, étape 0) : banc de précision. Photos nettes, appareil incliné de 3 / 6 / 10°,
#               distorsion en barillet, 3 profils de téléphone (définition, flou, grain, JPEG), photos « de vendeur » : erreur
#               moyenne et maximale par groupe, jamais au-dessus de la référence PREC_REF ; objectif du brief affiché (INFO).
#               Étape 3 : l'erreur vraie est dans la fourchette ± marge partout ; marge plus large sur photo moins bonne ; près du seuil
#               PSA 10 (53 à 57), jamais « compatible » à tort. Étape 4 : groupe « haute définition » (3000 × 4000), photo importée
#               lue sans réduction (GC_MAXPX). Étape 6 : groupe « barillet fort » (6 et 10 %, carte décalée) : bords courbés signalés
#               (jamais sans distorsion), fourchette élargie, bord extérieur mesuré ; conseil « recule un peu et zoome ×2 » affiché.
# zoneverte   : 13 déc. (étape 2) : inclinaison estimée en degrés sur l'aperçu de la caméra (gcTilt) à ± 1° de 0 à 16° ; zone verte
#               GC_GUIDE.tilt plus stricte que l'alerte de biais (12°, inchangée) ; 3° en dessous → bien placée, 3° au-dessus → « incline moins ».
import base64, io, json, math, random, re
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from commun import Suite, main, entry, SLOW, ROOT
import cartes_synth as cs

K = 16   # carte dessinée à 16 px/mm, puis posée dans la photo
BROKEN = re.compile(r'\bundefined\b|\bNaN\b|Infinity|\[object |\bgc_[a-z_]+\b|\bnull\b')

def card_img(lr=50, tb=50, border=(235, 200, 40), bw=3.0, borderless=False, white=None, glare=False, seed=1):
    """Carte 63 × 88 mm. lr / tb : part (en %) de la marge gauche / haute dans la somme des deux marges. Rend (image RGBA, lr vrai, tb vrai)."""
    W, H = 63 * K, 88 * K
    tot = round(2 * bw * K)
    mL, mT = (0, 0) if borderless else (round(tot * lr / 100), round(tot * tb / 100))
    mR, mB = (0, 0) if borderless else (tot - mL, tot - mT)
    im = Image.new('RGB', (W, H), border); d = ImageDraw.Draw(im); rng = random.Random(seed)
    def col():
        while True:
            c = tuple(rng.randint(15, 240) for _ in range(3))
            if borderless or sum(abs(a - b) for a, b in zip(c, border)) > 110: return c
    for by in range(mT, H - mB, 46):
        for bx in range(mL, W - mR, 38):
            d.rectangle([bx, by, min(bx + 37, W - mR - 1), min(by + 45, H - mB - 1)], fill=col())
    if glare:
        d.ellipse([W * 0.3, H * 0.38, W * 0.75, H * 0.55], fill=(255, 255, 255))
    if white:   # blanchiment : liseré blanc irrégulier le long du coin demandé (bords et arrondi)
        R = 3 * K
        for k in range(160):
            a = math.pi / 2 * k / 159; r = R - 0.35 * K
            cx, cy = (R, H - R) if white == 'bl' else (W - R, R) if white == 'tr' else (R, R) if white == 'tl' else (W - R, H - R)
            sx = -1 if 'l' in white else 1; sy = 1 if 'b' in white else -1
            x, y = cx + sx * math.cos(a) * r, cy + sy * math.sin(a) * r
            d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(246, 246, 244))
        for k in range(0, int(5 * K), 3):   # 5 mm le long des deux bords, après l'arrondi
            for (x, y) in ([(R + k, H - 4), (4, H - R - k)] if white == 'bl' else [(W - R - k, 4), (W - 4, R + k)] if white == 'tr'
                           else [(R + k, 4), (4, R + k)] if white == 'tl' else [(W - R - k, H - 4), (W - 4, H - R - k)]):
                d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(246, 246, 244))
    mask = Image.new('L', (W, H), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, W - 1, H - 1], radius=3 * K, fill=255)
    im = im.convert('RGBA'); im.putalpha(mask)
    tl = None if borderless else round(max(mL, mR) / tot * 1000) / 10
    tt = None if borderless else round(max(mT, mB) / tot * 1000) / 10
    return im, tl, tt

def _coeffs(dst, src):
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B.append(v)
    return np.linalg.solve(np.array(A, float), np.array(B, float)).tolist()

def night_card(lr, tb, bw, seed):   # bordure blanche, illustration sombre presque unie (de la teinte d'une table sombre)
    im, tl, tt = card_img(lr, tb, border=(240, 240, 236), bw=bw, seed=seed); W, H = im.size; tot = round(2 * bw * K)
    mL, mT = round(tot * lr / 100), round(tot * tb / 100); d = ImageDraw.Draw(im)
    d.rectangle([mL, mT, W - (tot - mL) - 1, H - (tot - mT) - 1], fill=(52, 54, 62, 255))
    d.ellipse([W * 0.55, H * 0.12, W * 0.75, H * 0.26], fill=(150, 150, 140, 255))   # la lune
    return im, tl, tt

def photo(card, bg=(38, 40, 46), W=1500, H=1900, rot=0, persp=0.0, size=0.82, noise=5, blur=0, shift=(0, 0), seed=3, pts=None, lens=0.0, jpeg=None):
    """La carte posée sur un fond : rotation (degrés), perspective (le haut rétrécit), grain, flou. Rend un PNG.
    pts : 4 coins imposés (pose3d) ; lens : distorsion en barillet ; jpeg : qualité (photo compressée au lieu d'un PNG)."""
    cw, ch = card.size
    hh = H * size / 2; hw = hh * 63 / 88
    cx, cy = W / 2 + shift[0] * W, H / 2 + shift[1] * H
    a = math.radians(rot)
    dst = pts or [(cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a))
                  for x, y in [(-hw * (1 - persp), -hh), (hw * (1 - persp), -hh), (hw, hh), (-hw, hh)]]
    warped = card.transform((W, H), Image.PERSPECTIVE, _coeffs(dst, [(0, 0), (cw, 0), (cw, ch), (0, ch)]), Image.BICUBIC)
    if isinstance(bg, str): out = Image.fromarray(np.clip(cs.background(bg, W, H, seed), 0, 255).astype(np.uint8))   # bois, motifs…
    else: out = Image.new('RGB', (W, H), bg)
    out.paste(warped, (0, 0), warped)
    if lens: out = barrel(out, lens)
    if blur: out = out.filter(ImageFilter.GaussianBlur(blur))
    if noise:
        arr = np.asarray(out).astype(np.int16) + np.random.default_rng(seed).integers(-noise, noise + 1, (H, W, 3))
        out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    b = io.BytesIO(); out.save(b, 'JPEG', quality=jpeg) if jpeg else out.save(b, 'PNG'); return b.getvalue()

def empty_photo(bg=(38, 40, 46), W=1500, H=1900, noise=5, seed=7):
    """Fond uni sans carte (le test du 6 déc. sur fond sombre)."""
    arr = np.full((H, W, 3), bg, np.int16) + np.random.default_rng(seed).integers(-noise, noise + 1, (H, W, 3))
    b = io.BytesIO(); Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(b, 'PNG'); return b.getvalue()

def upload(data, name='photo.png'): return {'name': name, 'mimeType': 'image/png', 'buffer': data}

MEASURE = """async([b64,photo])=>{const bin=atob(b64),u=new Uint8Array(bin.length);for(let i=0;i<bin.length;i++)u[i]=bin.charCodeAt(i);
  const url=URL.createObjectURL(new Blob([u],{type:'image/png'})),img=new Image();await new Promise((a,b)=>{img.onload=a;img.onerror=b;img.src=url});
  const r=gcAnalyze(cgPixels(img,GC_MAXPX),{photo});URL.revokeObjectURL(url);if(r.err)return{err:r.err};const m=gcRatio(r.auto.L);
  return{nb:r.auto.nb,lr:m?m.lr/10:null,tb:m?m.tb/10:null,u:r.u,dist:r.dist,white:r.auto.nb?[]:gcWhitening(r.w,r.auto),why:r.why}}"""
def measure(pg, png, photo=False): return pg.evaluate(MEASURE, [base64.b64encode(png).decode(), photo])   # photo : mode photo fournie (étape 10)
# temps 1 puis 2, comme dans l'app : coins trouvés, biais, redressement par ces coins, lignes automatiques
SKEWM = """async b64=>{const bin=atob(b64),u=new Uint8Array(bin.length);for(let i=0;i<bin.length;i++)u[i]=bin.charCodeAt(i);
  const url=URL.createObjectURL(new Blob([u],{type:'image/png'})),img=new Image();await new Promise((a,b)=>{img.onload=a;img.onerror=b;img.src=url});
  const o=cgPixels(img,GC_MAXPX);URL.revokeObjectURL(url);const f=gcFind(o);if(f.err||f.nocard)return{err:f.err||'nocard',C:f.C,def:cgDefault(o.w,o.h)};
  const k=gcSkew(f.C),r=gcMeasure(o,f.C);if(r.err)return{err:r.err,bad:k.bad};const m=gcRatio(r.auto.L);
  return{bad:k.bad,ang:Math.round(k.ang*10)/10,side:Math.round(k.side*1000)/1000,nb:r.auto.nb,lr:m?m.lr/10:null,tb:m?m.tb/10:null}}"""
def skew_measure(pg, png): return pg.evaluate(SKEWM, base64.b64encode(png).decode())
ANGLES = [('faible', dict(persp=0.04, rot=5), False), ('moyen', dict(persp=0.11, rot=-8), False), ('fort', dict(persp=0.28, rot=183), True)]

GAMES = {   # (bordure du recto, fond), (bordure du verso, fond)
    'Pokémon': ((235, 200, 40), (40, 42, 48), (32, 84, 190), (40, 42, 48)),
    'Magic': ((18, 18, 20), (225, 225, 220), (112, 72, 40), (30, 32, 36)),
    'One Piece': ((238, 236, 230), (40, 42, 48), (150, 32, 38), (225, 225, 220)),
}
POSES = [dict(rot=0), dict(rot=7, persp=0.05), dict(rot=-12, noise=10), dict(rot=25, persp=0.03, blur=0.8, size=0.66)]
CENTERS = [(50, 50), (55, 50), (60, 45), (70, 40)]

def barrel(im, k):
    """Distorsion de l'objectif en barillet : un point à la distance r du centre (r = 1 au coin de la photo) vient de r·(1 + k·r²)."""
    a = np.asarray(im).astype(np.float32); H, W = a.shape[:2]; cx, cy = (W - 1) / 2, (H - 1) / 2; R2 = cx * cx + cy * cy
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); f = 1 + k * ((x - cx) ** 2 + (y - cy) ** 2) / R2
    sx, sy = np.clip(cx + (x - cx) * f, 0, W - 1.001), np.clip(cy + (y - cy) * f, 0, H - 1.001)
    x0, y0 = sx.astype(int), sy.astype(int); fx, fy = (sx - x0)[..., None], (sy - y0)[..., None]
    o = (a[y0, x0] * (1 - fx) * (1 - fy) + a[y0, x0 + 1] * fx * (1 - fy) + a[y0 + 1, x0] * (1 - fx) * fy + a[y0 + 1, x0 + 1] * fx * fy)
    return Image.fromarray(np.clip(o + 0.5, 0, 255).astype(np.uint8))

def pose3d(W, H, size=0.7, tilt=0.0, axis='x', rot=0.0, shift=(0, 0), fov=66):
    """Coins de la carte vus par un téléphone (sténopé, champ de fov degrés sur la hauteur) : carte à size de la hauteur de la photo,
    plan incliné de tilt degrés autour de l'axe horizontal (x : le haut s'éloigne) ou vertical (y), puis rotation dans la photo."""
    f = H / 2 / math.tan(math.radians(fov) / 2); Z = f * 88 / (size * H); t, a = math.radians(tilt), math.radians(rot)
    out = []
    for x, y in ((-31.5, -44), (31.5, -44), (31.5, 44), (-31.5, 44)):
        if axis == 'x': x2, y2, z = x, y * math.cos(t), y * math.sin(t)
        else: x2, y2, z = x * math.cos(t), y, x * math.sin(t)
        u, v = f * x2 / (Z + z), f * y2 / (Z + z)
        out.append((W / 2 + shift[0] * W + u * math.cos(a) - v * math.sin(a), H / 2 + shift[1] * H + u * math.sin(a) + v * math.cos(a)))
    return out

# Banc de précision (étape 0 du brief gradation-deux-modes.md). Profils de téléphone : définition de la photo, flou de l'objectif,
# grain du capteur, compression JPEG.
PHONES = {'haut de gamme': dict(W=1500, H=2000, blur=0.5, noise=3, jpeg=92), 'milieu de gamme': dict(W=1200, H=1600, blur=0.8, noise=6, jpeg=85),
          'entrée de gamme': dict(W=960, H=1280, blur=1.1, noise=9, jpeg=75)}
PCENTERS = [(50, 50), (53, 48), (55, 45), (57, 52), (60, 44), (45, 62), (65, 50), (70, 35)]
# Référence (erreurs en points de centrage, sur G/D et H/B) relevée le 13 déc. 2026 avec le code de mesure de la v-167 (identique en v-181).
# Une étape du chantier ne doit faire monter aucune de ces valeurs (tolérance : PREC_TOL), ni le nombre de mesures impossibles.
PREC_REF = {'net': (0.26, 0.7, 0), 'inclinaison': (0.27, 0.8, 0), 'distorsion': (0.31, 0.8, 0), 'téléphone haut': (0.27, 0.6, 0),
            'téléphone milieu': (0.36, 1.0, 0), 'téléphone entrée': (0.37, 1.0, 0), 'vendeur': (0.42, 1.1, 0),
            'haute définition': (0.18, 0.5, 0), 'barillet fort': (0.57, 1.3, 0), 'tout': (0.33, 1.3, 0)}
# 13 déc. : haute définition (étape 4, photo lue jusqu'à 4000 px) ; distorsion, vendeur, barillet fort et « tout » (étape 6, bords courbés)
# 14 déc. : vendeur et « tout » (étape 10 : photos de vendeur lues en mode photo fournie, les 6 recadrées serré mesurées)
PREC_TOL = (0.15, 0.3)   # (erreur moyenne, erreur maximale)
PREC_GOAL = {'net': 0.5, 'distorsion': 1.0}   # objectif de fin du chantier (erreur maximale), affiché pour information

def precision_set():
    """Les photos du banc : [(groupe, libellé, png, lr vrai, tb vrai)]."""
    out, k = [], 0
    faces = [(g, face, bc, bg) for g, (fb, fbg, bb, bbg) in GAMES.items() for face, bc, bg in (('recto', fb, fbg), ('verso', bb, bbg))]
    def add(grp, lab, ci, bc, bg, **ph):
        nonlocal k; k += 1
        lr, tb = PCENTERS[ci % len(PCENTERS)]; im, tl, tt = card_img(lr, tb, border=bc, seed=600 + k)
        W, H = ph.pop('W', 1500), ph.pop('H', 2000)
        pts = pose3d(W, H, ph.pop('size', 0.7), ph.pop('tilt', 0), ph.pop('axis', 'x'), ph.pop('rot', 0), ph.pop('shift', (0, 0)))
        out.append((grp, f'{lab} {lr}/{100 - lr}·{tb}/{100 - tb}', photo(im, bg=bg, W=W, H=H, pts=pts, seed=600 + k, **ph), tl, tt))
    hi = PHONES['haut de gamme']
    for i, (g, face, bc, bg) in enumerate(faces):   # nettes : de face, téléphone haut de gamme, sans distorsion
        for j in range(4): add('net', f'{g} {face}', i + 2 * j, bc, bg, rot=[0, 2, -3, 1][j], **hi)
    for i, (g, face, bc, bg) in enumerate(faces):   # inclinaison de l'appareil 3, 6, 10° (autour d'un axe ou de l'autre)
        for j, t in enumerate((3, 6, 10)):
            add('inclinaison', f'{g} {face} {t}°', i + 3 * j + 1, bc, bg, tilt=t if (i + j) % 2 else -t, axis='xy'[(i + j) % 2], rot=[1, -2, 3][j], **hi)
    for i, (g, face, bc, bg) in enumerate(faces):   # distorsion de l'objectif (barillet de 2 et 4 % au coin de la photo)
        for j, kk in enumerate((0.02, 0.04)):
            add('distorsion', f'{g} {face} barillet {kk:.0%}', i + 4 * j + 2, bc, bg, lens=kk, size=0.78, rot=[2, -1][j], **hi)
    for name, ph in PHONES.items():   # profils de téléphone, légère inclinaison
        for i, (g, face, bc, bg) in enumerate(faces):
            add('téléphone ' + name.split()[0], f'{g} {face} {name}', i + 3, bc, bg, tilt=2, rot=[-2, 3][i % 2], **ph)
    for i, (g, face, bc, bg) in enumerate(faces):   # photos « de vendeur » : petite définition, inclinées, recadrées serré, très compressées
        for j in range(2):
            add('vendeur', f'{g} {face} vendeur', i + 5 * j, bc, bg, W=750, H=1000, size=[0.86, 0.62][j], tilt=[5, 8][j], axis='xy'[j],
                rot=[4, -7][j], shift=[(0.02, 0.01), (-0.08, 0.06)][j], blur=0.7, noise=6, jpeg=60, lens=0.015 * j)
    for i, (g, face, bc, bg) in enumerate(faces):   # étape 6 : barillet de 6 et 10 %, carte décalée dans la photo (centrage faussé)
        for j, kk in enumerate((0.06, 0.1)):
            add('barillet fort', f'{g} {face} barillet {kk:.0%} décalé', i + 3 * j + 1, bc, bg, lens=kk, size=0.62,
                shift=([0.12, -0.12][i % 2], [0.1, -0.08][(i + j) % 2]), **PHONES['haut de gamme'])
    global K   # haute définition (13 déc., étape 4) : photo 3000 × 4000 lue sans réduction, carte dessinée plus fine (32 px/mm)
    K0, K = K, 32
    try:
        for i, (g, face, bc, bg) in enumerate(faces):
            add('haute définition', f'{g} {face} 3000 × 4000', i + 6, bc, bg, W=3000, H=4000, tilt=[0, 3, -5][i % 3], axis='xy'[i % 2], rot=[1, -2][i % 2],
                blur=1.0, noise=3, jpeg=92)
    finally: K = K0
    return out

def precision(s, pg):
    """Erreur moyenne et maximale par groupe ; une mesure impossible (raison, recto sans bordure) compte à part."""
    st = {}
    for grp, lab, png, tl, tt in precision_set():
        r = measure(pg, png, grp == 'vendeur'); d = st.setdefault(grp, {'e': [], 'ko': []})   # photos de vendeur : mode photo fournie (14 déc.)
        if r.get('err') or r.get('nb') or r.get('lr') is None: d['ko'].append(f'{lab} ({r.get("err") or "sans bordure"})'); continue
        d['e'] += [abs(r['lr'] - tl), abs(r['tb'] - tt)]; d.setdefault('u', []).append(r['u']); d['dist'] = d.get('dist', 0) + bool(r['dist'])
        if max(abs(r['lr'] - tl), abs(r['tb'] - tt)) > r['u']: d.setdefault('out', []).append(f'{lab} (erreur {max(abs(r["lr"] - tl), abs(r["tb"] - tt)):.1f} > ± {r["u"]})')
        if max(abs(r['lr'] - tl), abs(r['tb'] - tt)) > 1: print(f'INFO precision : {lab} → G/D {r["lr"]} (vrai {tl}), H/B {r["tb"]} (vrai {tt})', flush=True)
    allE = [e for d in st.values() for e in d['e']]
    st['tout'] = {'e': allE, 'ko': [x for d in st.values() for x in d['ko']], 'u': [x for d in st.values() for x in d.get('u', [])],
                  'out': [x for d in st.values() for x in d.get('out', [])]}
    res = {}
    for grp, d in st.items():
        e = d['e']; n = len(e) // 2 + len(d['ko'])
        res[grp] = (round(sum(e) / len(e), 2) if e else None, round(max(e), 1) if e else None, len(d['ko']))
        print(f'INFO precision {grp:26} : {n:3} photos, erreur moyenne {res[grp][0]} point, maximale {res[grp][1]}, mesures impossibles {len(d["ko"])}'
              + (f' ({"; ".join(d["ko"])})' if d['ko'] else ''), flush=True)
    # étape 3 : la marge calculée contient l'erreur vraie sur toutes les photos du banc ; plus large sur une photo moins bonne
    U = {g: round(sum(d['u']) / len(d['u']), 2) for g, d in st.items() if d.get('u')}
    print('INFO precision marge moyenne par groupe : ' + json.dumps(U, ensure_ascii=False), flush=True)
    s.check(not st['tout']['out'], f'precision : erreur vraie dans la fourchette ± marge sur toutes les photos ({st["tout"]["out"][:4]})')
    s.check(U['net'] < U['téléphone entrée'] < U['vendeur'] and U['net'] <= 1, f'precision : marge plus large quand la photo est moins bonne, ≤ ± 1 sur photo nette ({U})')
    # étape 6 : bords courbés signalés sur le barillet fort, jamais sur les photos sans distorsion
    D = {g: st[g].get('dist', 0) for g in st if g != 'tout'}
    print('INFO precision bords courbés signalés par groupe : ' + json.dumps(D, ensure_ascii=False), flush=True)
    s.check(D.get('barillet fort') == len(st['barillet fort']['e']) // 2 and not any(D[g] for g in ('net', 'inclinaison', 'téléphone haut', 'téléphone milieu',
            'téléphone entrée', 'haute définition')), f'precision : bords courbés signalés sur toutes les photos au barillet fort, sur aucune sans distorsion ({D})')
    for grp, goal in PREC_GOAL.items():
        m = res.get(grp, (None, None))[1]
        print(f'INFO precision objectif {grp} : erreur maximale ≤ {goal} point → {m} ({"atteint" if m is not None and m <= goal else "pas encore"})', flush=True)
    print('INFO precision résultat : ' + json.dumps(res, ensure_ascii=False), flush=True)
    for grp, (avg, mx, ko) in PREC_REF.items():
        a, m, n = res.get(grp, (None, None, 99))
        s.check(a is not None and a <= avg + PREC_TOL[0] and m <= mx + PREC_TOL[1] and n <= ko,
                f'precision {grp} : erreur moyenne {a} (référence {avg}), maximale {m} (référence {mx}), impossibles {n} (référence {ko})')
    s.check(bool(PREC_REF), 'precision : référence notée dans PREC_REF')
    # étape 4 : une photo importée de 3000 × 4000 est lue sans réduction (GC_MAXPX), jusqu'aux 4 coins à valider
    global K
    K0, K = K, 32
    try: hd = photo(card_img(55, 50, seed=870)[0], W=3000, H=4000, size=0.7, rot=2, seed=870, jpeg=90)
    finally: K = K0
    open_check(s, pg, 'u1'); pg.set_input_files('#gcFile', {'name': 'hd.jpg', 'mimeType': 'image/jpeg', 'buffer': hd})
    pg.wait_for_selector('#gcCorners .cg-cv', timeout=120000 if SLOW else 60000)
    wh = pg.evaluate('[GC.p.f.o.w,GC.p.f.o.h]'); pg.evaluate('closeModal()')
    s.check(wh == [3000, 4000], f'precision : photo importée de 3000 × 4000 lue en pleine définition ({wh[0]} × {wh[1]})')
    # étape 6 : photo aux bords courbés → conseil « recule un peu et zoome ×2 » aux lignes et au résultat ; photo droite → rien
    T = lambda k: pg.evaluate('k=>t(k)', k)
    for lab, png, want in (('bords courbés', photo(card_img(55, 50, seed=871)[0], W=1500, H=2000, size=0.62, shift=(0.12, 0.1), lens=0.1, seed=871), True),
                           ('bords droits', photo(card_img(55, 50, seed=872)[0], W=1500, H=2000, size=0.7, seed=872), False)):
        open_check(s, pg, 'u1'); send(pg, png); pg.wait_for_selector('#gcCv')
        a = T('gc_dist') in pg.inner_text('#gcBox'); pg.click('[data-gcnext]'); pg.wait_for_selector('[data-gcphoto]'); pg.click('[data-gcskip]')
        pg.wait_for_selector('.gc-grades'); b = T('gc_dist') in pg.inner_text('.gc-face >> nth=0'); pg.evaluate('closeModal()')
        s.check(a == want and b == want, f'precision : photo aux {lab} → conseil « {T("gc_dist")[:40]}… » {"affiché" if want else "absent"} (lignes {a}, résultat {b})')
    # cartes réelles juste autour du seuil PSA 10 (55/45) : « compatible » (toute la fourchette sous le seuil) seulement si c'est vrai
    P = pg.evaluate('GRADE_CENTER.psa.grades[0].f'); faces = [(g, f, bc, bg) for g, (fb, fbg, bb, bbg) in GAMES.items() for f, bc, bg in (('recto', fb, fbg), ('verso', bb, bbg))]
    bad, n, lim = [], 0, 0
    for i, (g, face, bc, bg) in enumerate(faces):
        for j, lr in enumerate((53, 54, 55, 56, 57)):
            for ph in ('haut de gamme', 'entrée de gamme'):
                k = 40 * i + 2 * j + (ph[0] == 'e'); im, tl, tt = card_img(lr, 50, border=bc, seed=800 + k); q = dict(PHONES[ph]); W, H = q.pop('W'), q.pop('H')
                r = measure(pg, photo(im, bg=bg, W=W, H=H, pts=pose3d(W, H, 0.7, [0, 3, -5][k % 3], 'xy'[k % 2]), seed=800 + k, **q))
                if r.get('err') or r.get('lr') is None: continue
                n += 1; v = max(r['lr'], r['tb']); stt = pg.evaluate('([v,a,u])=>gcFaceState(v,a,u)', [v, P, r['u']]); lim += stt == 'lim'
                if stt == 'ok' and (max(tl, tt) > P[0] or v + r['u'] > P[0] + 1e-9):   # à tort, ou fourchette qui touche le seuil
                    bad.append(f'{g} {face} vrai {max(tl, tt)}, mesuré {v} ± {r["u"]}')
    s.check(n >= 50 and not bad, f'precision : près du seuil PSA 10, jamais « compatible » à tort ni quand la fourchette touche le seuil ({n} photos, {lim} « en limite ») {bad[:3]}')

# aperçu de la caméra guidée (SCAN_PREVIEW px, contour cgDetect comme en direct) → inclinaison estimée et conseil du guidage
PREVIEW = """async b64=>{const bin=atob(b64),u=new Uint8Array(bin.length);for(let i=0;i<bin.length;i++)u[i]=bin.charCodeAt(i);
  const url=URL.createObjectURL(new Blob([u])),img=new Image();await new Promise((a,b)=>{img.onload=a;img.onerror=b;img.src=url});URL.revokeObjectURL(url);
  const k=Math.min(1,SCAN_PREVIEW/Math.max(img.width,img.height)),cv=document.createElement('canvas');cv.width=Math.round(img.width*k);cv.height=Math.round(img.height*k);
  const x=cv.getContext('2d');x.drawImage(img,0,0,cv.width,cv.height);const o={d:x.getImageData(0,0,cv.width,cv.height).data,w:cv.width,h:cv.height};
  const f=cgDetect(o,{max:SCAN_PREVIEW,lines:16});if(!f.corners||f.why)return{err:f.why||'none'};
  return{tilt:Math.round(gcTilt(f.corners,o.w,o.h)*10)/10,guide:gcGuide(f.corners,o.w,o.h)}}"""
def preview(pg, png): return pg.evaluate(PREVIEW, base64.b64encode(png).decode())

def zoneverte(s, pg):
    """Étape 2 du brief gradation-deux-modes : inclinaison estimée en degrés sur l'aperçu, zone verte GC_GUIDE.tilt."""
    G = pg.evaluate('({tilt:GC_GUIDE.tilt,ang:GC_ANG,side:GC_SIDE,fov:GC_FOV})')
    s.check(G['tilt'] < G['ang'] and G['ang'] == 12 and G['side'] == 1.15,
            f'zoneverte: zone verte ({G["tilt"]}°) plus stricte que l\'alerte de biais, qui reste à 12° / côtés × 1,15 ({G})')
    faces = [(g, face, bc, bg) for g, (fb, fbg, bb, bbg) in GAMES.items() for face, bc, bg in (('recto', fb, fbg), ('verso', bb, bbg))]
    phone = {k: v for k, v in PHONES['milieu de gamme'].items() if k not in ('W', 'H')}
    for i, (g, face, bc, bg) in enumerate(faces):
        im = card_img(*PCENTERS[i], border=bc, seed=700 + i)[0]
        for j, t in enumerate((0, 4, 8, 12, 16)):   # l'estimation suit l'inclinaison vraie (téléphone simulé : champ de 66°, comme le banc)
            ax = 'xy'[(i + j) % 2]; t2 = t if (i + j) % 2 else -t
            r = preview(pg, photo(im, bg=bg, W=1200, H=1600, pts=pose3d(1200, 1600, 0.7, t2, ax, rot=[2, -3][j % 2], fov=66), seed=700 + i, **phone))
            s.check(r.get('tilt') is not None and abs(r['tilt'] - t) <= 1,
                    f'zoneverte: {g} {face} incliné de {t}° (axe {ax}) → estimé {r.get("tilt")}° sur l\'aperçu, à ± 1° {r.get("err") or ""}')
        for t, want in ((G['tilt'] - 3, ''), (G['tilt'] + 3, 'gc_guide_tilt')):   # de part et d'autre de la zone verte, carte centrée à 70 %
            ax = 'xy'[i % 2]
            r = preview(pg, photo(im, bg=bg, W=1200, H=1600, pts=pose3d(1200, 1600, 0.7, t, ax, fov=66), seed=710 + i, **phone))
            s.check(r.get('guide') == want, f'zoneverte: {g} {face} incliné de {t}° → guidage « {want or "bien placée"} » ({r})')

def body(s, only):
    P = s.patch
    def part(n): return only in (None, n)
    ctx, pg = s.page(1280, 800, coll=[entry(1)])
    if part('mesure'):
        k = 0
        for g, (fb, fbg, bb, bbg) in GAMES.items():
            for face, bc, bg in (('recto', fb, fbg), ('verso', bb, bbg)):
                for (lr, tb), pose in zip(CENTERS, POSES):
                    k += 1
                    im, tl, tt = card_img(lr, tb, border=bc, seed=k)
                    r = measure(pg, photo(im, bg=bg, seed=k, **pose))
                    ok = not r.get('err') and not r['nb'] and abs(r['lr'] - tl) <= 1 and abs(r['tb'] - tt) <= 1
                    s.check(ok, f'mesure {g} {face} {lr}/{100 - lr}·{tb}/{100 - tb} {pose}: G/D {r.get("lr")} (vrai {tl}), H/B {r.get("tb")} (vrai {tt}) {r.get("err") or ""}')
    if part('biais'):
        k = 0
        for g, (fb, fbg, bb, bbg) in GAMES.items():
            for face, bc, bg in (('recto', fb, fbg), ('verso', bb, bbg)):
                for (lab, pose, bad), (lr, tb) in zip(ANGLES, [(55, 50), (50, 40), (60, 45)]):
                    k += 1
                    im, tl, tt = card_img(lr, tb, border=bc, seed=200 + k)
                    r = skew_measure(pg, photo(im, bg=bg, seed=200 + k, **pose))
                    ok = not r.get('err') and not r['nb'] and abs(r['lr'] - tl) <= 1 and abs(r['tb'] - tt) <= 1
                    s.check(ok, f'biais {g} {face} angle {lab} {pose}: après redressement G/D {r.get("lr")} (vrai {tl}), H/B {r.get("tb")} (vrai {tt}) {r.get("err") or ""}')
                    s.check(r.get('bad') == bad, f'biais {g} {face} angle {lab}: alerte « de biais » {"attendue" if bad else "non attendue"} (angle {r.get("ang")}°, côtés ×{r.get("side")})')
    if part('precision'): precision(s, pg)
    if part('zoneverte'): zoneverte(s, pg)
    if part('vide'):
        for bg in ((38, 40, 46), (12, 12, 14), (225, 225, 220)):
            r = skew_measure(pg, empty_photo(bg=bg))
            s.check(r.get('err') == 'nocard' and r.get('C') == r.get('def'), f'vide: fond uni {bg} sans carte → « carte non trouvée », rectangle par défaut ({r.get("err")})')
    if part('grand'):
        # retour du 6 déc. (capture d'écran de téléphone, image toute petite) : sur un téléphone, la fenêtre prend tout l'écran ; l'outil
        # des coins de la gradation doit quand même occuper ≈ 72 % de la hauteur, et un bouton de coin zoome sur ce coin (rond au centre)
        c2, p2 = s.page(412, 915, coll=[entry(1)])
        open_check(s, p2, 'u1')
        im, tl, tt = card_img(55, 50, seed=31)
        p2.set_input_files('#gcFile', upload(photo(im, W=900, H=2000, size=0.4, seed=31)))
        p2.wait_for_selector('#gcCorners .cg-cv', timeout=60000 if SLOW else 30000)
        h = p2.evaluate("document.querySelector('#gcCorners .cg-cv').getBoundingClientRect().height")
        s.check(h >= 0.6 * 915, f'grand: photo étroite sur un téléphone 412×915 → outil des coins haut de {h:.0f} px (au moins {0.6 * 915:.0f})')
        RING = """()=>{const cv=document.querySelector('#gcCorners .cg-cv'),x=cv.getContext('2d'),d=cv.width/parseFloat(cv.style.width),
          cx=cv.width/2,cy=cv.height/2,R=12*d;let n=0;for(let a=0;a<64;a++){const px=Math.round(cx+R*Math.cos(a*Math.PI/32)),py=Math.round(cy+R*Math.sin(a*Math.PI/32)),
          [r,g,b]=x.getImageData(px,py,1,1).data;if(r<130&&g>170&&b>140)n++}return n}"""
        before = p2.evaluate(RING)
        p2.click('[data-cgc="2"]'); p2.wait_for_timeout(100)
        after = p2.evaluate(RING)
        s.check(after >= 48 and after - before >= 30, f'grand: bouton « Bas droit » → zoom sur ce coin, son rond au centre de l\'image (avant {before}, après {after} points du rond)')
        # retour du 6 déc. (2) : ligne de droite « bloquée » : image rétrécie par le style (marges comptées), doigt collé au bord de l'écran
        p2.click('[data-cgc="0"]'); p2.click('[data-cgok]')
        p2.wait_for_function("!!document.querySelector('#gcCv,[data-gcskewgo]')", timeout=30000)
        if p2.locator('[data-gcskewgo]').count(): p2.click('[data-gcskewgo]')
        p2.wait_for_selector('#gcCv'); p2.wait_for_timeout(200)
        g = p2.evaluate("""()=>{const r=document.querySelector('#gcCv').getBoundingClientRect();return{w:r.width,css:parseFloat(document.querySelector('#gcCv').style.width),
          l:r.left,t:r.top,h:r.height,right:innerWidth-r.right,W:GC_W}}""")
        s.check(abs(g['w'] - g['css']) <= 1 and g['right'] >= 12, f'grand: image des 4 lignes non rétrécie ({g["w"]:.0f} affichés pour {g["css"]:.0f} prévus) et à {g["right"]:.0f} px du bord de l\'écran')
        p2.click('[data-gcline="ir"]')
        cx, cy = g['l'] + g['w'] / 2, g['t'] + g['h'] / 2
        ir0 = p2.evaluate("GC.f.L.ir")
        p2.mouse.move(cx, cy); p2.mouse.down(); p2.mouse.move(cx - 20, cy, steps=4); p2.mouse.move(cx - 40, cy, steps=4)
        lp = p2.evaluate("""()=>{const l=document.querySelector('#gcLoupe'),c=document.querySelector('#gcCv').getBoundingClientRect(),r=l.getBoundingClientRect();
          return{shown:!l.hidden,inside:r.left>=c.left-1&&r.right<=c.right+1&&r.right<=innerWidth}}""")
        ir1 = p2.evaluate("GC.f.L.ir"); p2.mouse.up(); want = 40 * g['W'] / g['w']
        s.check(abs(ir0 - ir1 - want) <= 3, f'grand: « Droite » choisie, doigt glissé de 40 px au milieu de la carte → ligne déplacée de {ir0 - ir1:.0f} px d\'image (attendu ≈ {want:.0f})')
        s.check(lp['shown'] and lp['inside'], f'grand: loupe affichée et dans l\'image pendant le glissement ({lp})')
        LP = """()=>{const l=document.querySelector('#gcLoupe'),c=document.querySelector('#gcCv').getBoundingClientRect(),r=l.getBoundingClientRect();
          return{shown:!l.hidden,inside:r.left>=c.left-1&&r.right<=c.right+1&&r.right<=innerWidth}}"""
        p2.mouse.move(cx, cy); p2.mouse.down(); p2.mouse.move(cx + 300, cy, steps=8); lp2 = p2.evaluate(LP); p2.mouse.up()
        ir2 = p2.evaluate("GC.f.L.ir")
        s.check(lp2['shown'] and lp2['inside'], f'grand: ligne au bord de la carte → loupe toujours dans l\'image et l\'écran ({lp2})')
        s.check(ir2 >= g['W'] - 3, f'grand: la ligne de droite atteint le bord de la carte ({ir2:.0f} / {g["W"]})')
        c2.close()
    if part('bois'):
        for k, (lr, tb) in enumerate([(50, 50), (55, 50)]):
            im, tl, tt = card_img(lr, tb, border=(196, 198, 204), seed=70 + 2 * k)   # bordure argent (cartes Pokémon récentes)
            for lab, png in (('sur du bois', photo(im, bg='bois', rot=[2, -6][k], seed=70 + 2 * k)),
                             ('sur un tissu à motifs', cs.photo(im, bg='motifs', size=0.8, rot=[-1.5, -6][k], seed=70 + 2 * k)[0])):
                r = measure(pg, png)
                ok = not r.get('err') and not r['nb'] and abs(r['lr'] - tl) <= 1 and abs(r['tb'] - tt) <= 1
                s.check(ok, f'bois: carte {lab} {lr}/{100 - lr}·{tb}/{100 - tb} trouvée et mesurée : G/D {r.get("lr")} (vrai {tl}), H/B {r.get("tb")} (vrai {tt}) {r.get("err") or ""}')
        # dans un étui (sur du bois clair, comme la photo du retour) : jamais un centrage chiffré, la demande de sortir la carte
        for k, pose in enumerate([dict(rot=-1.5, size=0.72), dict(rot=3, persp=0.03, size=0.8)]):
            im, tl, tt = card_img(55, 50, border=(196, 198, 204), seed=80 + k)
            r = measure(pg, cs.photo(im, bg='boisclair', toploader='epais', seed=80 + k, **pose)[0])
            s.check(r.get('err') == 'etui', f'bois: carte dans un étui {pose} → « sors-la de son étui », aucun centrage chiffré ({r})')
        # étui qui remplit presque la photo (limite du 3 déc., corrigée par le point C1 du RETEX 1) : « sors-la de son étui »
        im, tl, tt = card_img(55, 50, border=(196, 198, 204), seed=82)
        r = measure(pg, cs.photo(im, bg='boisclair', toploader='epais', seed=82, rot=-6, size=0.86)[0])
        s.check(r.get('err') == 'etui', f'bois: étui qui remplit la photo → « sors-la de son étui », aucun centrage chiffré ({r})')
    if part('etuis'):
        # C1 : contour qui frôle le bord de la photo ; carte entière à l'intérieur → étui ; sinon → « Recule un peu »
        for k, (bg, tp, size, rot) in enumerate([('boisclair', 'epais', 0.9, 3), ('sombre', True, 0.9, 2), ('clair', 'epais', 0.88, -2)]):
            im, tl, tt = card_img(55, 50, border=(196, 198, 204), seed=90 + k)
            r = measure(pg, cs.photo(im, bg=bg, toploader=tp, seed=90 + k, size=size, rot=rot)[0])
            s.check(r.get('err') == 'etui', f'etuis: étui qui remplit la photo ({bg}, {size}) → « sors-la de son étui », aucun centrage ({r})')
        for k, (lab, bc, bg) in enumerate([('Pokémon', (235, 200, 40), (40, 42, 48)), ('Magic', (18, 18, 20), (225, 225, 220))]):
            r = measure(pg, photo(card_img(55, 50, border=bc, seed=95 + k)[0], bg=bg, size=0.975, seed=95 + k))
            s.check(r.get('err') == 'recule', f'etuis: carte {lab} qui touche presque le bord de la photo → « Recule un peu », aucun centrage ({r})')
        # 14 déc., étape 10 : en mode photo fournie (vendeur), la carte recadrée au ras de la photo est mesurée, en main elle reste refusée ;
        # étui rigide qui remplit la photo, mode photo fournie : refusé, ou la carte elle-même mesurée juste ; jamais un chiffre faux
        for k, (lab, bc, bg) in enumerate([('Pokémon', (235, 200, 40), (40, 42, 48)), ('Magic', (18, 18, 20), (225, 225, 220)), ('verso bleu', (32, 84, 190), (40, 42, 48))]):
            im, tl, tt = card_img(55, 52, border=bc, seed=97 + k)
            png = photo(im, bg=bg, W=750, H=1000, pts=pose3d(750, 1000, 0.86, 5, 'x', 4, (0.02, 0.01)), seed=97 + k, blur=0.7, noise=6, jpeg=60)
            r0, r = measure(pg, png), measure(pg, png, True)
            s.check(r0.get('err') in ('etui', 'recule'), f'etuis: carte {lab} recadrée au ras de la photo, en main → refusée ({r0})')
            s.check(r.get('lr') is not None and abs(r['lr'] - tl) <= r['u'] and abs(r['tb'] - tt) <= r['u'],
                    f'etuis: même photo en mode photo fournie → mesurée dans sa fourchette (vrai {tl}/{tt}) ({r})')
        for k, (bg, tp, size, rot) in enumerate([('boisclair', 'epais', 0.9, 3), ('sombre', True, 0.9, 2), ('clair', 'epais', 0.88, -2)]):
            im, tl, tt = card_img(55, 50, border=(196, 198, 204), seed=90 + k)
            r = measure(pg, cs.photo(im, bg=bg, toploader=tp, seed=90 + k, size=size, rot=rot)[0], True)
            ok = r.get('err') == 'etui' or (r.get('lr') is not None and abs(r['lr'] - tl) <= r['u'] and abs(r['tb'] - tt) <= r['u'])
            s.check(ok, f'etuis: étui qui remplit la photo ({bg}, {size}), mode photo fournie → refusé ou mesuré juste (vrai {tl}/{tt}) ({r})')
        # C2 : étui au rebord clair sur fond sombre → reconnu (recto jaune, argent, verso bleu)
        for k, pose in enumerate([dict(rot=0, size=0.7), dict(rot=6, persp=0.04, size=0.66), dict(rot=-10, size=0.72), dict(rot=2, persp=0.02, size=0.74)]):
            for nm, bd in (('jaune', (235, 200, 40)), ('verso bleu', (32, 84, 190)), ('argent', (196, 198, 204))):
                im, tl, tt = card_img(55, 50, border=bd, seed=100 + k)
                r = measure(pg, cs.photo(im, bg='sombre', toploader=True, seed=100 + k, **pose)[0])
                s.check(r.get('err') == 'etui', f'etuis: étui au rebord clair sur fond sombre, carte {nm} {pose} → « sors-la de son étui » ({r})')
        # dans l'autre sens : sans étui, jamais « étui » ; mesuré à ± 1 point (verso bleu sur fond sombre : l'ancienne règle s'y trompait ;
        # bordure blanche étroite ou bordure claire sur fond sombre : une bande claire, mais suivie de l'illustration, pas du fond)
        for k, (nm, bd, bw, pose) in enumerate([('verso bleu', (32, 84, 190), 3.0, dict(rot=0)), ('verso bleu', (32, 84, 190), 3.0, dict(rot=7, persp=0.05)),
                                                ('verso bleu', (32, 84, 190), 3.0, dict(rot=-12, noise=10)), ('verso bleu', (32, 84, 190), 3.0, dict(rot=3, size=0.7)),
                                                ('bordure blanche de 1,2 mm', (240, 240, 236), 1.2, dict(rot=4)), ('bordure blanche de 1,6 mm', (240, 240, 236), 1.6, dict(rot=-6, persp=0.03)),
                                                ('bordure jaune de 1,2 mm', (235, 200, 40), 1.2, dict(rot=2))]):
            im, tl, tt = card_img(55, 50, border=bd, bw=bw, seed=120 + k)
            r = measure(pg, photo(im, bg=(40, 42, 48), seed=120 + k, **pose))
            ok = not r.get('err') and not r['nb'] and abs(r['lr'] - tl) <= 1 and abs(r['tb'] - tt) <= 1
            s.check(ok, f'etuis: sans étui, {nm} sur fond sombre {pose} → mesuré, pas « étui » : G/D {r.get("lr")} (vrai {tl}), H/B {r.get("tb")} (vrai {tt}) {r.get("err") or ""}')
        # bordure blanche et illustration sombre (scène de nuit) sur une table sombre : bande claire avec le « fond » des deux côtés,
        # mais trop large (3 mm) pour un rebord, ou de largeur inégale (carte décentrée : 0,8 et 2 mm)
        for k, (lr, tb, bw) in enumerate([(50, 50, 3.0), (30, 50, 1.4), (50, 30, 1.4)]):
            im, tl, tt = night_card(lr, tb, bw, seed=130 + k)
            r = measure(pg, photo(im, bg=(40, 42, 48), seed=130 + k, rot=[0, 3, -4][k]))
            near = not r.get('err') and not r['nb'] and abs(r['lr'] - tl) <= 1 and abs(r['tb'] - tt) <= 1
            # (bordure de 0,8 mm d'un côté : la mesure du centrage s'écarte de quelques points, limite connue affichée, hors du lot C)
            ok = near if bw >= 2 else not r.get('err') and not r['nb']
            s.check(ok, f'etuis: bordure blanche de {bw} mm ({lr}/{tb}), illustration sombre, sur fond sombre → mesuré, pas « étui » : G/D {r.get("lr")} (vrai {tl}), H/B {r.get("tb")} (vrai {tt}) {r.get("err") or ""}')
            if bw < 2: print(f'INFO etuis : bordure de {round(bw * 2 * min(lr, 100 - lr, tb, 100 - tb) / 100, 1)} mm d\'un côté, centrage mesuré {r.get("lr")}/{r.get("tb")} (vrai {tl}/{tt}) : limite connue (bordure très fine)', flush=True)
        # carte au cadre intérieur net (proportions ≈ 0,70), au bord de la photo : ce cadre n'est pas une carte dans un étui → « Recule un peu »
        for k, bg in enumerate(['sombre', 'clair']):
            c = cs.cards('pk', 2)[k]; b = cs.photo(cs.card_img(c, 'pk'), bg=bg, seed=140 + k, size=0.975, rot=0)[0]
            r = measure(pg, b)
            s.check(r.get('err') == 'recule', f'etuis: carte au cadre intérieur net, au bord de la photo ({bg}) → « Recule un peu » ({r})')
    if part('faces'):
        def grades(f, b, nb=False): return pg.evaluate('g=>gcGrades(g)', {'d': '2026-12-01', 'f': f, 'b': b, 'nb': nb, 'edges': {'b': []}, 'chk': [True] * 4})
        g1 = grades({'lr': 500, 'tb': 500}, {'lr': 800, 'tb': 500})
        psa = next(x for x in g1 if x['co'] == 'psa')
        s.check(psa['g'] != '10' and psa['by'] == 'b', f'faces: recto 50/50 + verso 80/20 → pas PSA 10, limité par le verso ({psa})')
        g2 = grades({'lr': 700, 'tb': 500}, {'lr': 500, 'tb': 500})
        psa2 = next(x for x in g2 if x['co'] == 'psa')
        s.check(psa2['g'] != '10' and psa2['by'] == 'f', f'faces: recto 70/30 + verso 50/50 → pas PSA 10, limité par le recto ({psa2})')
        s.check(all(x.get('need') == 'b' for x in grades({'lr': 500, 'tb': 500}, None)), 'faces: sans verso, aucune note (chaque note exige les deux faces)')
        nb = grades(None, {'lr': 520, 'tb': 510}, nb=True)
        s.check(all(x.get('fna') and x['g'] for x in nb), f'faces: recto sans bordure → note sur le verso seul, signalée ({nb[0]})')
        st3 = lambda v, u: pg.evaluate('([v,u])=>gcFaceState(v,GRADE_CENTER.psa.grades[0].f,u)', [v, u])
        s.check([st3(54.0, 0.8), st3(54.4, 0.8), st3(55.5, 0.8), st3(60.7, 0.8), st3(61.0, 0.8)] == ['ok', 'lim', 'lim', 'lim', 'ko'],
                'faces: fourchette (± 0,8) : 54,0 compatible, 54,4 et 55,5 en limite (la fourchette touche 55), 60,7 en limite, 61,0 au-delà de PSA 10')
        tight = grades({'lr': 545, 'tb': 500, 'u': 4}, {'lr': 500, 'tb': 500, 'u': 4}); wide = grades({'lr': 545, 'tb': 500, 'u': 9}, {'lr': 500, 'tb': 500, 'u': 4})
        s.check(next(x for x in tight if x['co'] == 'psa')['st'] == 'ok' and next(x for x in wide if x['co'] == 'psa')['st'] == 'lim',
                'faces: recto 54,5 : ± 0,4 → PSA 10 compatible, ± 0,9 → en limite (la marge enregistrée compte)')
        lim = next(x for x in grades({'lr': 580, 'tb': 500}, {'lr': 500, 'tb': 500}) if x['co'] == 'psa')
        s.check(lim['g'] == '10' and lim['st'] == 'lim', f'faces: recto 58/42 → PSA 10 « en limite » (zone 55/45 à 60/40) ({lim})')
    if part('bareme'):
        G = pg.evaluate('GRADE_CENTER')
        psa = {x['g']: x for x in G['psa']['grades']}
        s.check(psa['10']['f'] == [55, 60] and psa['10']['b'] == 75 and psa['9']['f'] == [60, 65] and psa['9']['b'] == 90
                and psa['8']['f'] == [65, 70] and psa['8']['b'] == 90, f'bareme: PSA 10 / 9 / 8 conformes au texte officiel ({psa["10"]}, {psa["9"]}, {psa["8"]})')
        cgc = G['cgc']
        s.check(cgc['grades'][0]['f'] == [55, 55] and cgc['grades'][0]['b'] == 75 and cgc['elite'][0]['f'] == 50 and cgc['elite'][0]['b'] is None,
                'bareme: CGC Gem Mint 10 55/45 | 75/25, Pristine 10 50/50 | verso non précisé')
        bgs = {x['g']: x for x in G['bgs']['grades']}
        s.check(bgs['10']['f'] == [50, 50] and bgs['10']['b'] == 55 and bgs['9.5']['f'] == [55, 55] and bgs['9.5']['b'] == 60
                and bgs['9']['b'] == 70 and bgs['8']['b'] == 80, 'bareme: BGS 10 / 9.5 / 9 / 8 conformes au texte officiel')
        s.check(all(G[c]['src'].startswith('https://') for c in ('psa', 'cgc', 'bgs')) and re.match(r'\d{4}-\d{2}-\d{2}$', G['d']), 'bareme: date et liens des sources dans le code')
        st = lambda g: pg.evaluate('g=>gcStatus(g)', g)
        base = {'d': '2026-12-01', 'f': {'lr': 520, 'tb': 510}, 'b': {'lr': 600, 'tb': 550}, 'edges': {'b': []}, 'chk': [True] * 4, 'nb': False}
        s.check(st(base) == 'cand', 'bareme: recto 52/48 + verso 60/40, RAS, liste cochée → « Candidate »')
        for lab, ch in (('verso non mesuré', {'b': None}), ('liste incomplète', {'chk': [True, True, False, True]}), ('blanchiment', {'edges': {'b': ['bl']}}),
                        ('blanchiment au recto', {'edges': {'b': [], 'f': ['tr']}}),
                        ('recto en limite', {'f': {'lr': 570, 'tb': 500}}), ('verso au-delà de 75/25', {'b': {'lr': 780, 'tb': 500}})):
            s.check(st({**base, **ch}) == 'check', f'bareme: {lab} → « À vérifier »')
        s.check(st({**base, 'f': None, 'nb': True}) == 'check', 'bareme: recto sans bordure (verso seul) → jamais « Candidate » (lot 11b, C1)')
        # lot 11a (22 déc.) : BGS Gold = trois 10 et un 9.5, qui peut être celui du centrage → limite du 9.5 (55/45 | 60/40), pas du 10
        el = {x['k']: x for x in G['bgs']['elite']}
        s.check((el['bgs_gold']['f'], el['bgs_gold']['b'], el['bgs_black']['f'], el['bgs_black']['b']) == (55, 60, 50, 55),
                f'bareme: BGS Gold 55/45 | 60/40, Black Label 50/50 | 55/45 ({el})')
        F = lambda lr, u=5: {'lr': lr, 'tb': 500, 'u': u}
        ex = lambda f, b: {x['k']: x['st'] for x in pg.evaluate('g=>gcElite(g)', {'f': f, 'b': b})}
        for lab, f, b, want in (('54/46 | 58/42', F(540), F(580), ('nex', 'ex', 'ex')), ('57/43 | 50/50', F(570), F(500), ('ex', 'ex', 'ex')),
                                ('50/50 | 62/38', F(500), F(620), ('ex', 'ex', 'nex')), ('50/50 | 50/50', F(500), F(500), ('nex',) * 3),
                                ('50,8 ± 1 : la marge touche le seuil', F(508, 10), F(500), ('nex',) * 3),
                                ('sans verso', F(500), None, ('?',) * 3), ('sans verso, recto 57/43', F(570), None, ('ex',) * 3), ('sans recto', None, F(500), ('?',) * 3)):
            r = ex(f, b)
            s.check((r['bgs_gold'], r['bgs_black'], r['cgc_pristine']) == want, f'bareme: notes spéciales, {lab} → Gold, Black, Pristine {want} ({r})')
    if part('blanchiment'):
        for i, (g, bc, bg) in enumerate((('Pokémon', (32, 84, 190), (40, 42, 48)), ('Magic', (112, 72, 40), (30, 32, 36)), ('One Piece', (150, 32, 38), (225, 225, 220)))):
            corner = ['bl', 'tr', 'br'][i]
            r = measure(pg, photo(card_img(55, 50, border=bc, white=corner, seed=40 + i)[0], bg=bg, rot=[0, 6, -9][i], seed=40 + i))
            s.check(r.get('white') == [corner], f'blanchiment {g}: coin {corner} blanchi → signalé à cet endroit seulement ({r.get("white")} {r.get("err") or ""})')
            r2 = measure(pg, photo(card_img(55, 50, border=bc, seed=50 + i)[0], bg=bg, rot=[0, 6, -9][i], seed=50 + i))
            s.check(r2.get('white') == [], f'blanchiment {g}: verso propre → RAS ({r2.get("white")} {r2.get("err") or ""})')
        # 13 déc., étape 8 : recto, même méthode ; bordure claire (blanche, crème) → null : non vérifiable, jamais « RAS »
        for i, (g, bc, bg, ok) in enumerate((('Pokémon jaune', (235, 200, 40), (40, 42, 48), True), ('Magic noir', (18, 18, 20), (225, 225, 220), True),
                                             ('argenté', (190, 192, 196), (40, 42, 48), True), ('One Piece blanc', (238, 236, 230), (40, 42, 48), False))):
            for j, corner in enumerate((None, 'tl', 'br')):
                pose = [dict(rot=0), dict(rot=7, persp=0.05), dict(rot=-3, W=960, H=1280, blur=1.1, noise=9, jpeg=75)][j]
                r = measure(pg, photo(card_img(55, 50, border=bc, white=corner, seed=60 + 3 * i + j)[0], bg=bg, seed=60 + 3 * i + j, **pose))
                want = ([corner] if corner else []) if ok else None
                s.check(r.get('white') == want, f'blanchiment recto {g} {corner or "propre"}: {want} ({r.get("white")} {r.get("err") or ""})')
    if part('photo'):
        im = card_img(55, 50)[0]
        for lab, png, want in (('floue', photo(im, blur=7), 'blur'), ('reflet', photo(card_img(55, 50, glare=True)[0]), 'glare'),
                               ('carte coupée', photo(im, shift=(0.3, 0)), 'cut'), ('carte trop petite', photo(im, size=0.3), 'small'),
                               ('léger flou accepté', photo(im, blur=1.2), None)):
            r = measure(pg, png)
            s.check(r.get('err') == want, f'photo {lab}: raison « {want} » ({r.get("err")})')
    if part('refletbord'):
        # RETEX 2, A6 (21 déc. 2026) : reflet (tache blanche) sur un bord → ce côté seul incertain (marge + raison), mesure juste ; un reflet
        # de 2 mm faisait perdre la bordure des 4 côtés (« sans bordure »). Bordure blanche : jamais prise pour un reflet. Blanc au milieu de
        # la carte : photos du vendeur mesurées (centrage lu sur les bordures), carte en main refusée comme avant.
        i = 0
        for bc in ((235, 200, 40), (32, 84, 190)):
            for side in 'lrtb':
                for size, off in ((2, 0.2), (7, 0.7)):
                    i += 1; lr, tb = (45, 55, 58, 50)[i % 4], (52, 47, 56, 50)[i % 4]
                    im, tl, tt = card_img(lr, tb, border=bc, seed=400 + i); W, H = im.size; r_ = size * K; c = 0.2 + 0.6 * off
                    x, y = {'l': (1.5 * K, c * H), 'r': (W - 1.5 * K, c * H), 't': (c * W, 1.5 * K), 'b': (c * W, H - 1.5 * K)}[side]
                    ImageDraw.Draw(im).ellipse([x - r_, y - r_ * 1.6, x + r_, y + r_ * 1.6], fill=(255, 255, 255))
                    r = measure(pg, photo(im, rot=(i % 7) - 3, seed=500 + i), i % 2 == 0)
                    e = None if r.get('err') or r.get('nb') else max(abs(r['lr'] - tl), abs(r['tb'] - tt))
                    s.check(e is not None and e <= r['u'] and {'k': 'glare', 's': side} in (r.get('why') or []),
                            f"refletbord: bordure {bc} reflet {size} mm côté {side} → mesuré, erreur {e} ≤ ± {r.get('u')}, raison {r.get('why')} {r.get('err') or ''}")
        for lab, bc in (('blanche éclatante (scan)', (253, 253, 251)), ('jaune', (235, 200, 40))):
            r = measure(pg, photo(card_img(55, 50, border=bc, seed=450)[0], seed=451), True)
            s.check(not r.get('err') and not [w for w in r.get('why') or [] if w['k'] == 'glare'], f'refletbord: bordure {lab} sans reflet → aucun côté « reflet » ({r.get("why")})')
        im = card_img(55, 50, glare=True)[0]
        rp, rm = measure(pg, photo(im), True), measure(pg, photo(im))
        s.check(not rp.get('err') and not rp.get('nb') and abs(rp['lr'] - 55) <= rp['u'] and rm.get('err') == 'glare',
                f'refletbord: blanc au milieu de la carte → photos du vendeur mesurées ({rp.get("err") or rp.get("lr")}), en main « reflet » ({rm.get("err")})')
    if part('sansbordure'):
        r = measure(pg, photo(card_img(borderless=True, seed=9)[0], rot=4))
        s.check(r.get('nb') is True, f'sansbordure: recto sans bordure reconnu ({r})')
    ctx.close()
    if part('sansbordure') or part('parcours') or part('galerie'): parcours(s, only)
    if part('lignes'): lignes(s)
    if part('deuxieme'): deuxieme(s)
    if part('neuf'): neuf(s)
    if part('recto'): recto(s)
    if part('fournie'): fournie(s)
    if part('impasse'): impasse(s)
    if part('notes'): notes(s)
    if part('camera'): camera(s)
    if part('donnees'): donnees(s)
    if part('ecrans'): ecrans(s)

FRONT = lambda **k: photo(card_img(52, 50, seed=11)[0], rot=3, seed=11, **k)
BACK = lambda lr=55, white=None, **k: photo(card_img(lr, 50, border=(32, 84, 190), white=white, seed=12)[0], rot=-4, seed=12, **k)

def open_check(s, pg, uid):
    # 6 déc. : bouton bien visible en haut de la fiche (plus dans les options repliées de l'exemplaire)
    pg.evaluate('u=>{closeModal();openEntry(u)}', uid); pg.wait_for_selector(f'[data-gcgo="{uid}"]', timeout=15000)
    pg.click(f'[data-gcgo="{uid}"]'); pg.wait_for_selector('#gcBox')

AFTER = "!!document.querySelector('#gcCv,.gc-err,.gc-nb,.gc-grades,[data-gcskewgo],#gcCorners .cg-cv')"
def after_photo(pg, corners=True, skew='go'):
    """Après une photo : temps 1 (les 4 coins, validés tels que détectés si corners), alerte de biais (continuer si skew='go')."""
    wait = 60000 if SLOW else 30000
    pg.wait_for_function("!document.querySelector('.gc-busy')&&" + AFTER, timeout=wait)
    if corners and pg.locator('#gcCorners .cg-cv').count():
        pg.wait_for_timeout(100); pg.click('[data-cgok]')
        pg.wait_for_function("!document.querySelector('#gcCorners')&&" + AFTER, timeout=wait)
    if skew == 'go' and pg.locator('[data-gcskewgo]').count(): pg.click('[data-gcskewgo]'); pg.wait_for_function(AFTER, timeout=wait)
    pg.wait_for_timeout(150)

def send(pg, png, **k):
    pg.set_input_files('#gcFile', upload(png)); after_photo(pg, **k)

# ---------- 6 déc. : la caméra guidée du scan dans « Vérifier pour la gradation » ----------
CAM = r"""
HTMLInputElement.prototype.click=function(){if(this.type==='file'){window.__picker=this.id;return}return HTMLElement.prototype.click.call(this)};
window.__cam={img:null,calls:0,tracks:[]};
if(navigator.mediaDevices)navigator.mediaDevices.getUserMedia=async c=>{__cam.calls++;
  const cv=document.createElement('canvas');cv.width=1500;cv.height=1900;const x=cv.getContext('2d');   // la taille d'une photo de téléphone
  const draw=()=>{x.fillStyle='#000';x.fillRect(0,0,1500,1900);const q=__cam.glisse?performance.now()/170:0;if(__cam.img)x.drawImage(__cam.img,q&&110*Math.cos(q),q&&110*Math.sin(q),1500,1900)};
  draw();setInterval(draw,40);const s=cv.captureStream(25);__cam.tracks.push(...s.getTracks());return s};
"""
def cam_set(pg, png):
    pg.evaluate("""async b=>{const r=Uint8Array.from(atob(b),c=>c.charCodeAt(0)),i=new Image();
      await new Promise((a,z)=>{i.onload=a;i.onerror=z;i.src=URL.createObjectURL(new Blob([r],{type:'image/png'}))});__cam.img=i}""", base64.b64encode(png).decode())
def cam_ended(pg): return pg.evaluate("__cam.tracks.length>0&&__cam.tracks.every(k=>k.readyState==='ended')")

def camera(s):
    coll = [entry(1)]
    ctx, pg = s.page(412, 915, coll=coll, init=CAM)
    T = lambda k, **v: pg.evaluate('([k,v])=>t(k,v)', [k, v])
    wait = 60000 if SLOW else 30000
    # recto : « Photo du recto » ouvre la caméra guidée dans la fenêtre (la vérification reste ouverte), photo automatique, mesure
    open_check(s, pg, 'u1'); cam_set(pg, FRONT()); pg.click('[data-gcphoto]')
    s.check(pg.locator('#gcBox #gcCam .scl-view').count() == 1 and pg.locator('#gcBox .gc-steps').count() == 1,
            'camera: « Photo du recto » → caméra guidée dans la fenêtre de la vérification (étapes toujours là)')
    pg.wait_for_selector('#gcCorners .cg-cv', timeout=wait)
    s.check(pg.locator('[data-cgc]').count() == 4, 'camera: carte immobile → photo automatique, puis les 4 coins à valider (outil du scan)')
    after_photo(pg)
    s.check(pg.locator('#gcCv').count() == 1 and pg.locator('[data-gcline]').count() == 4, 'camera: coins validés → recto redressé, 4 lignes à ajuster')
    lr = pg.evaluate('gcRatio(GC.f.L).lr') / 10   # en millièmes du côté le plus large (521 = 52,1/47,9)
    s.check(abs(lr - 52) <= 1, f'camera: centrage du recto mesuré à travers la caméra à ± 1 point (52 attendu : {lr:.1f})')
    s.check(cam_ended(pg), 'camera: après la photo, caméra arrêtée')
    log = pg.evaluate("JSON.parse(localStorage.getItem('pf_errlog')||'[]').map(x=>x.m).filter(m=>/scan fin/.test(m))")
    s.check(any('gradation' in m and 'photo auto : oui' in m for m in log), f'camera: journal du scan « gradation », photo auto ({log})')
    # verso : pareil, puis le résultat chiffré
    pg.click('[data-gcnext]'); pg.wait_for_selector('[data-gcphoto]'); cam_set(pg, BACK()); pg.click('[data-gcphoto]')
    pg.wait_for_selector('#gcCorners .cg-cv', timeout=wait); after_photo(pg); pg.click('[data-gcnext]'); pg.wait_for_selector('.gc-grades')
    s.check(re.search(r'\d+[,.]?\d*/\d', pg.inner_text('.gc-face >> nth=1')) is not None, 'camera: verso pris par la caméra guidée → mesuré')
    # 13 déc. (étape 3b) : chaque face affiche sa fourchette, celle qui est enregistrée (« ± 0,8 », virgule en français, point en anglais)
    pm = pg.evaluate("[GC.f.u,GC.b.u].map(u=>gcPm(u))"); txt = [pg.inner_text(f'.gc-face >> nth={i}') for i in (0, 1)]
    saved = pg.evaluate('gcCurrent()'); en = pg.evaluate("(()=>{const l=settings.lang;settings.lang='en';const a=gcPm(0.8);settings.lang=l;return a})()")
    s.check(all(p in x for p, x in zip(pm, txt)) and re.match(r'± \d,\d$', pm[0]) and en == '± 0.8'
            and [saved['f'].get('u'), saved['b'].get('u')] == pg.evaluate('[GC.f.u,GC.b.u].map(u=>Math.round(u*10))'),
            f'camera: résultat « {pm} » sur chaque face, marge enregistrée en dixièmes, « ± 0.8 » en anglais ({txt}, {saved["f"]}, {en})')
    pg.evaluate('closeModal()'); s.errors(pg, 'camera recto verso')
    # reflet au milieu de l'illustration (le scan prendrait la photo) : pour la gradation, pas de photo, consigne dédiée
    open_check(s, pg, 'u1'); cam_set(pg, photo(card_img(glare=True)[0])); pg.click('[data-gcphoto]'); pg.wait_for_timeout(3500)
    hint = pg.evaluate("document.querySelector('#gcCam .scl-hint')?.textContent||''")
    s.check(pg.locator('#gcCv').count() == 0 and pg.locator('#gcCam').count() == 1, 'camera: reflet sur l\'illustration → pas de photo automatique')
    s.check(hint == T('gc_live_glare'), f'camera: reflet → « {T("gc_live_glare")} » ({hint!r})')
    # guidage de la prise (13 déc., étape 1 du brief gradation-deux-modes) : un conseil à la fois, dans l'ordre centrer → incliner moins →
    # reculer ; aucune photo automatique tant qu'un conseil s'affiche (le déclencheur reste utilisable)
    gim = card_img(55, 50, seed=21)[0]
    for lab, png, want in (('décentrée et inclinée', photo(gim, pts=pose3d(1500, 1900, 0.6, tilt=22, shift=(0.2, 0)), seed=21), 'gc_guide_center'),
                           ('décentrée vers le haut', photo(gim, size=0.6, shift=(0, -0.14), seed=21), 'gc_guide_center'),
                           ('centrée mais inclinée', photo(gim, pts=pose3d(1500, 1900, 0.7, tilt=22), seed=21), 'gc_guide_tilt'),
                           ('trop près', photo(gim, size=0.9, seed=21), 'gc_guide_back'),
                           ('trop loin', photo(gim, size=0.42, seed=21), 'gc_guide_closer')):
        # attendre le conseil attendu (et non un délai fixe : sur processeur ralenti ×6, l'analyse suivante arrive après 2,5 s
        # et l'ancien conseil restait affiché — alerte du Contrôle béton du 14 déc.) ; un mauvais conseil qui reste finit en échec
        cam_set(pg, png)
        oks = [T(want)] + ([T('scan_live_closer')] if want == 'gc_guide_closer' else [])
        for _ in range(48 if SLOW else 10):   # 12 s en ralenti, 2,5 s sinon
            pg.wait_for_timeout(250)
            if pg.evaluate("document.querySelector('#gcCam .scl-hint')?.textContent||''") in oks:
                break
        hint = pg.evaluate("document.querySelector('#gcCam .scl-hint')?.textContent||''")
        ok = hint in oks
        s.check(ok and pg.locator('#gcCam').count() == 1 and pg.locator('#gcCorners').count() == 0,
                f'camera: guidage, carte {lab} → « {T(want)} », pas de photo automatique ({hint!r})')
    # Annuler : retour aux consignes, caméra arrêtée
    pg.click('[data-sclcancel]'); pg.wait_for_timeout(200)
    s.check(pg.locator('[data-gcphoto]').count() == 1 and pg.locator('#gcCam').count() == 0 and cam_ended(pg), 'camera: Annuler → retour aux consignes, caméra arrêtée')
    # « Importer une photo » depuis la caméra : la galerie s'ouvre, caméra arrêtée
    pg.evaluate('window.__picker=null'); pg.click('[data-gcphoto]'); pg.wait_for_timeout(400); pg.click('#gcCam [data-sclimp]'); pg.wait_for_timeout(200)
    s.check(pg.evaluate('window.__picker') == 'gcGal' and cam_ended(pg) and pg.locator('#gcCam').count() == 0, f'camera: « Importer une photo » → galerie, caméra arrêtée ({pg.evaluate("window.__picker")})')
    # fenêtre fermée pendant la caméra → caméra arrêtée ; appli en arrière-plan → caméra arrêtée
    pg.click('[data-gcphoto]'); pg.wait_for_timeout(400); pg.evaluate('closeModal()'); pg.wait_for_timeout(200)
    s.check(cam_ended(pg), 'camera: fenêtre fermée → caméra arrêtée')
    open_check(s, pg, 'u1'); pg.click('[data-gcphoto]'); pg.wait_for_timeout(400)
    pg.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});document.dispatchEvent(new Event('visibilitychange'))"); pg.wait_for_timeout(200)
    s.check(cam_ended(pg), 'camera: appli en arrière-plan → caméra arrêtée')
    pg.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>false});closeModal()")
    # le scan simple n'est pas guidé : carte décentrée → photo automatique quand même, jamais un conseil de la gradation
    cam_set(pg, photo(card_img(55, 50, seed=22)[0], size=0.6, shift=(0.2, 0), seed=22))
    pg.evaluate("window.__shot=0;window.__hints=new Set();scanLive(null,()=>{window.__shot=1});"
                "new MutationObserver(()=>{const h=document.querySelector('.scl-hint');if(h)__hints.add(h.textContent)}).observe(document.body,{subtree:true,childList:true,characterData:true})")
    pg.wait_for_function('window.__shot===1', timeout=wait)
    guided = [h for h in pg.evaluate('[...__hints]') if h in [T(k) for k in ('gc_guide_center', 'gc_guide_tilt', 'gc_guide_back', 'gc_guide_closer')]]
    s.check(not guided, f'camera: scan simple, carte décentrée → photo automatique, aucun conseil de la gradation ({guided})')
    pg.evaluate('closeModal()'); s.errors(pg, 'camera'); ctx.close()
    # sans caméra utilisable par la page : l'appareil photo du téléphone (entrée fichier avec capture), comme avant
    ctx, pg = s.page(412, 915, coll=coll, init=CAM + "Object.defineProperty(navigator,'mediaDevices',{configurable:true,get:()=>undefined});")
    open_check(s, pg, 'u1'); pg.evaluate('window.__picker=null'); pg.click('[data-gcphoto]'); pg.wait_for_timeout(200)
    s.check(pg.evaluate('window.__picker') == 'gcFile' and pg.locator('#gcCam').count() == 0, 'camera: sans caméra utilisable → appareil photo du téléphone')
    s.errors(pg, 'camera absente'); ctx.close()
    # écrans : la caméra dans la fenêtre tient sans déborder (aperçu, conseil, boutons, Annuler)
    for vw, vh in ((320, 640), (412, 915), (1366, 768)):
        ctx, pg = s.page(vw, vh, coll=coll, init=CAM); open_check(s, pg, 'u1'); cam_set(pg, photo(card_img(glare=True)[0])); pg.click('[data-gcphoto]'); pg.wait_for_timeout(800)
        side = pg.evaluate("(()=>{const md=document.querySelector('.modal');return document.scrollingElement.scrollWidth>innerWidth+1||md.scrollWidth>md.clientWidth+1})()")
        bad = pg.evaluate("""[...document.querySelectorAll('#gcCam .scl-hint, #gcCam button')].map(e=>{e.scrollIntoView({block:'nearest'});const r=e.getBoundingClientRect();
          return r.width<24||r.height<24||r.left<0||r.right>innerWidth+0.5||r.top<0||r.bottom>innerHeight+0.5?(e.textContent||e.className).trim().slice(0,30)+' '+Math.round(r.width)+'×'+Math.round(r.height):null}).filter(Boolean)""")
        s.check(not side and not bad, f'camera {vw}: rien ne déborde, conseil et boutons visibles ({bad})')
        pg.evaluate('closeModal()'); s.errors(pg, f'camera {vw}'); ctx.close()

GMEAS = lambda lr: {'d': '2026-12-01', 'f': {'lr': lr, 'tb': 505, 'u': 8}, 'b': {'lr': 550, 'tb': 520, 'u': 8}, 'edges': {'b': []}, 'chk': [True] * 4, 'nb': False}
def notes(s):
    # 14 déc., étape 9 : sous-note de centrage (grade.cs) d'une carte mesurée avant l'envoi, comparée à la note maximale prévue par l'app ;
    # écart moyen à partir de 3 cartes comparées. Prévisions (marge ± 0,8) : BGS 52/48 → 9,5 ; PSA 58/42 → 10 (limite) ; CGC 52/48 → 10.
    coll = [entry(1, grade={'co': 'BGS', 'g': '9.5', 'cert': '1'}, gc=GMEAS(520)), entry(2, grade={'co': 'PSA', 'g': '9', 'cert': '2', 'cs': '9'}, gc=GMEAS(580)),
            entry(3, grade={'co': 'CCC', 'g': '10', 'cert': '', 'cs': '9.5'}, gc=GMEAS(520)), entry(4, grade={'co': 'CGC', 'g': '10', 'cert': '', 'cs': '10'}, gc=GMEAS(520)),
            entry(5, grade={'co': 'PSA', 'g': '10', 'cert': '', 'cs': 'x'}), entry(6)]
    ctx, pg = s.page(412, 915, coll=coll)
    T = lambda k, **v: pg.evaluate('([k,v])=>t(k,v)', [k, v])
    clean = lambda cs: pg.evaluate('c=>cleanEntry({uid:"z1",cardId:"sv01-001",name:"x",grade:{co:"BGS",g:"9.5",cs:c}}).grade.cs??null', cs)
    for cs, want in (('9.5', '9.5'), ('10', '10'), (9.5, '9.5'), ('1', '1'), ('0', None), ('10.5', None), ('9.25', None), ('<b>', None), (None, None)):
        s.check(clean(cs) == want, f'notes: sous-note {cs!r} → {want!r} ({clean(cs)!r})')
    s.check('cs' not in pg.evaluate("collection.find(e=>e.uid==='u5').grade"), 'notes: sous-note invalide oubliée au chargement')
    def fiche(uid):
        pg.evaluate('u=>{closeModal();openEntry(u)}', uid); pg.wait_for_selector(f'[data-edit="{uid}"]', timeout=15000); pg.wait_for_timeout(150)
        return pg.inner_text('.gc-cmp') if pg.locator('.gc-cmp').count() else None
    few = lambda n: T('gc_cmp_few', n=n, m=3)
    txt = fiche('u1')
    s.check(txt and T('gc_cmp_pred', g='BGS 9,5') in txt and T('gc_cmp_add', e=T('edit'), o=T('gc_cs')) in txt and few(2) not in txt,
            f'notes: BGS sans sous-note → prévision « BGS 9,5 », invitation à l\'ajouter ({txt!r})')
    txt = fiche('u2')
    s.check(txt and T('gc_cmp_got', g='9') in txt and T('gc_cmp_dn', n='1') in txt and few(2) in txt,
            f'notes: PSA, sous-note 9 pour une prévision de 10 → « plus basse de 1 », écart moyen pas encore (2 sur 3) ({txt!r})')
    txt = fiche('u3'); s.check(txt and T('gc_cmp_noscale', co='CCC') in txt and T('gc_cmp_got', g='9,5') in txt, f'notes: CCC → pas de barème, sous-note montrée ({txt!r})')
    txt = fiche('u4'); s.check(txt and T('gc_cmp_d0') in txt and T('gc_cmp_pred', g='CGC Gem Mint 10') in txt, f'notes: CGC 10 prévu, 10 reçu → « vu juste » ({txt!r})')
    s.check(fiche('u5') is None and fiche('u6') is None, 'notes: carte gradée non mesurée, carte non gradée → pas de comparaison')
    # la sous-note s'ajoute dans le formulaire de l'exemplaire ; elle déclenche l'écart moyen (3 cartes comparées)
    # lot 3 : pastilles (plus de liste déroulante), cachées derrière « + Sous-note de centrage » tant qu'aucune n'est indiquée
    fiche('u1'); pg.click('[data-edit="u1"]'); pg.wait_for_selector('.sh-editor [name="gcs"]', state='attached')
    opts = pg.evaluate("[...document.querySelectorAll('.sh-editor [data-pick=gcs]')].map(o=>o.dataset.val)")
    s.check(opts == [''] + pg.evaluate('GRADES') and pg.input_value('.sh-editor [name="gcs"]') == '', f'notes: champ « Sous-note de centrage » facultatif, de 10 à 1 ({opts})')
    pg.click('.sh-editor [data-afopen=af-cs]'); pg.click('.sh-editor [data-pick=gcs][data-val="9.5"]'); pg.evaluate("document.querySelector('.sh-editor').requestSubmit()"); pg.wait_for_timeout(300)
    s.check(pg.evaluate("collection.find(e=>e.uid==='u1').grade") == {'co': 'BGS', 'g': '9.5', 'cert': '1', 'cs': '9.5'}, 'notes: sous-note enregistrée avec la note')
    txt = fiche('u1'); avg = T('gc_cmp_avg', n=3, a='0,3', s=T('gc_cmp_s_dn'))
    s.check(txt and T('gc_cmp_d0') in txt and avg in txt, f'notes: 3 cartes comparées (écarts 0, −1, 0) → « {avg} » ({txt!r})')
    pg.click('[data-edit="u1"]'); pg.wait_for_selector('.sh-editor [name="gcs"]', state='attached'); s.check(pg.input_value('.sh-editor [name="gcs"]') == '9.5', 'notes: sous-note reprise à la modification')
    pg.click('.sh-editor [data-pick=gcs][data-val=""]'); pg.evaluate("document.querySelector('.sh-editor').requestSubmit()"); pg.wait_for_timeout(300)
    s.check('cs' not in pg.evaluate("collection.find(e=>e.uid==='u1').grade"), 'notes: sous-note retirée → plus enregistrée')
    s.errors(pg, 'notes')
    ctx.close()

SELLER = lambda lr, tb, bc, bg, seed: photo(card_img(lr, tb, border=bc, seed=seed)[0], bg=bg, W=750, H=1000, seed=seed, blur=0.7, noise=6, jpeg=60,
                                           pts=pose3d(750, 1000, 0.86, 5, 'x', 4, (0.02, 0.01)))   # photo d'annonce recadrée au ras de la carte
def fournie(s):
    # 14 déc., étape 10b : Wishlist → « Vérifier avec les photos du vendeur » : import seulement, liste pour le vendeur (copiable),
    # photo recadrée au ras acceptée, résultat « indicatif », pas de 2ᵉ photo, jamais « Candidate » ; le mode en main ne change pas
    ctx, pg = s.page(412, 915, coll=[entry(1, status='wish'), entry(2)])
    try: ctx.grant_permissions(['clipboard-read', 'clipboard-write'])
    except Exception: pass
    T = lambda k, **v: pg.evaluate('([k,v])=>t(k,v)', [k, v])
    pg.evaluate("u=>{closeModal();openEntry(u)}", 'u1'); pg.wait_for_selector('[data-gcgo="u1"]', timeout=15000)
    s.check(pg.inner_text('[data-gcgo="u1"]').strip().endswith(T('gc_wish_go')) and T('gc_wish_intro') in pg.inner_text('.gc-top'),
            'fournie: carte de la Wishlist → « Vérifier avec les photos du vendeur » dans sa fiche')
    pg.click('[data-gcgo="u1"]'); pg.wait_for_selector('#gcBox [data-gcgal]')
    txt = pg.inner_text('#gcBox')
    s.check(pg.locator('#gcBox [data-gcphoto]').count() == 0 and pg.locator('#gcFile').count() == 0 and pg.inner_text('[data-gcgal]').strip().endswith(T('gc_imp_f'))
            and pg.evaluate("!document.getElementById('gcGal').hasAttribute('capture')"),
            'fournie: import seulement (pas d\'appareil photo), « Importer la photo du recto »')
    s.check(T('gc_seller_t') in txt and all(T(k) in txt for k in ('gc_seller_1', 'gc_seller_2', 'gc_seller_3', 'gc_seller_4')), 'fournie: liste à demander au vendeur affichée')
    pg.click('[data-gccopy]'); pg.wait_for_timeout(300)
    clip = pg.evaluate("navigator.clipboard.readText().catch(()=>null)")
    s.check(clip == pg.evaluate('gcSellerText()') and T('gc_seller_4') in (clip or ''), f'fournie: « Copier la liste » copie la liste ({clip!r})')
    pg.set_input_files('#gcGal', upload(SELLER(52, 50, (235, 200, 40), (40, 42, 48), 31))); after_photo(pg)
    s.check(pg.locator('#gcCv').count() == 1, 'fournie: recto recadré au ras de la carte → accepté et mesuré (refusé en main)')
    pg.click('[data-gcnext]'); pg.wait_for_selector('#gcBox [data-gcgal]')
    s.check(T('gc_pf_b') in pg.inner_text('#gcBox') and T('gc_seller_t') not in pg.inner_text('#gcBox'), 'fournie: verso → « Importe la photo du verso », liste pas répétée')
    pg.set_input_files('#gcGal', upload(SELLER(55, 50, (32, 84, 190), (40, 42, 48), 32))); after_photo(pg); pg.click('[data-gcnext]'); pg.wait_for_selector('.gc-grades')
    s.check(pg.locator('.gc-ind').count() == 1 and T('gc_ind_d') in pg.inner_text('.gc-ind'), 'fournie: résultat marqué « Indicatif : mesuré sur les photos du vendeur »')
    pg.evaluate("(()=>{const L=GC.f.L,s=L.il-L.ol+L.or-L.ir;L.il=L.ol+s*0.57;L.ir=L.or-s*0.43;gcDraw()})()")   # recto 57/43 : en limite
    s.check(pg.evaluate("gcFaceState(gcWorst(gcCurrent().f),GRADE_CENTER.psa.grades[0].f,gcU(gcCurrent().f))") == 'lim' and pg.locator('[data-gc2nd]').count() == 0,
            'fournie: face en limite → pas de 2ᵉ photo proposée (photo du vendeur)')
    pg.evaluate("(()=>{const L=GC.f.L,s=L.il-L.ol+L.or-L.ir;L.il=L.ol+s*0.52;L.ir=L.or-s*0.48;gcDraw()})()")
    for i in range(4): pg.check(f'[data-gcchk="{i}"]')
    g = pg.evaluate('gcCurrent()'); alone = pg.evaluate('g=>{const x={...g};delete x.p;return gcStatus(x)}', g)
    s.check(g.get('p') is True and g['st'] == 'check' and alone == 'cand', f'fournie: mesure qui serait « Candidate » carte en main → « À vérifier » ({g["st"]}, sans p : {alone})')
    pg.click('[data-gcsave]'); pg.wait_for_selector('[data-gcgo="u1"]', timeout=15000)
    e = pg.evaluate("collection.find(x=>x.uid==='u1')")
    s.check(e['status'] == 'wish' and e['gc']['p'] is True and e['gc']['st'] == 'check', 'fournie: enregistré sur la carte de la Wishlist, marqué photos du vendeur')
    top = pg.inner_text('.gc-top')
    s.check(T('gc_ind') in top and T('gc_redo') in top and T('gc_badge_cand') not in top, f'fournie: fiche → « Indicatif », résumé, « Refaire » ({top!r})')
    # données : p gardé seulement s'il vaut true ; une carte achetée garde la mesure indicative, « À vérifier »
    cl = lambda p: pg.evaluate('p=>cleanGc({d:"2026-12-14",f:{lr:520,tb:505},b:{lr:550,tb:520},edges:{b:[]},chk:[true,true,true,true],p})', p)
    s.check(cl(True)['p'] is True and cl(True)['st'] == 'check' and 'p' not in cl('oui') and 'p' not in cl(1) and cl(None)['st'] == 'cand', 'fournie: p gardé seulement s\'il vaut true')
    pg.evaluate("(()=>{const e=collection.find(x=>x.uid==='u1');e.status='owned';closeModal();openEntry('u1')})()"); pg.wait_for_selector('[data-gcgo="u1"]')
    s.check(pg.evaluate("gcSt(collection.find(x=>x.uid==='u1'))") == 'check', 'fournie: carte achetée → mesure indicative gardée, « À vérifier » (à refaire en main)')
    # le mode en main ne change pas
    pg.evaluate("u=>{closeModal();openEntry(u)}", 'u2'); pg.wait_for_selector('[data-gcgo="u2"]'); pg.click('[data-gcgo="u2"]'); pg.wait_for_selector('#gcBox [data-gcphoto]')
    s.check(pg.locator('#gcFile').count() == 1 and pg.locator('.gc-seller').count() == 0, 'fournie: carte possédée → appareil photo et consignes de prise, comme avant')
    pg.set_input_files('#gcFile', upload(SELLER(52, 50, (235, 200, 40), (40, 42, 48), 31))); after_photo(pg)
    s.check(pg.locator('.gc-err').count() == 1, 'fournie: en main, la même photo recadrée au ras reste refusée (recule / étui)')
    pg.evaluate('closeModal()'); s.errors(pg, 'fournie')
    ctx.close()

def impasse(s):
    # RETEX 2, A4 (20 déc. 2026) : jamais d'impasse après un refus. Photos du vendeur : message « demande au vendeur… », « Placer les coins
    # à la main » (photo gardée) et « Passer le recto » ; carte en main dans un étui : « Continuer quand même » → coins → mesure à marge
    # élargie, face marquée « carte en étui »
    ctx, pg = s.page(412, 915, coll=[entry(1, status='wish'), entry(2)])
    T = lambda k, **v: pg.evaluate('([k,v])=>t(k,v)', [k, v])
    pg.evaluate("u=>{closeModal();openEntry(u)}", 'u1'); pg.wait_for_selector('[data-gcgo="u1"]', timeout=15000)
    pg.click('[data-gcgo="u1"]'); pg.wait_for_selector('#gcBox [data-gcgal]')
    # vraie photo d'annonce (RETEX 2, cas 6 : Dracaufeu-ex 151 en toploader, encore refusée « étui » en photo fournie)
    p151 = upload(open(f'{ROOT}/tests/photos/retex2/dracaufeu-151-recto-toploader.jpg', 'rb').read(), 'p.jpg')
    p151['mimeType'] = 'image/jpeg'
    pg.set_input_files('#gcGal', p151); after_photo(pg)
    err = pg.inner_text('#gcBox .gc-err') if pg.locator('#gcBox .gc-err').count() else ''
    s.check(T('gc_err_etui_p') in err and pg.locator('[data-gchand]').count() == 1 and T('gc_skew_go') in pg.inner_text('[data-gchand]')
            and pg.locator('[data-gcskipf]').count() == 1,
            f'impasse: vendeur, carte en étui → « demande au vendeur une photo hors étui », « Continuer quand même », « Passer le recto » ({err!r})')
    s.check(pg.evaluate("['small','recule','cut','etui'].every(k=>gcErrK(k)==='gc_err_'+k+'_p')&&gcErrK('blur')==='gc_err_blur'"),
            'impasse: vendeur → messages « demande au vendeur… » pour carte trop petite, au bord, coupée, en étui')
    pg.click('[data-gchand]'); pg.wait_for_selector('#gcCorners .cg-cv')
    s.check(pg.evaluate("GC.step==='fc'&&!!GC.p.f&&GC.p.f.C.length===4&&GC.p.f.etui===true"), 'impasse: « Continuer quand même » → outil des coins sur la même photo')
    pg.click('[data-gcretake]'); pg.wait_for_selector('#gcBox [data-gcgal]')
    pg.set_input_files('#gcGal', p151); after_photo(pg)
    pg.click('[data-gcskipf]'); pg.wait_for_selector('#gcBox [data-gcgal]')
    s.check(pg.evaluate("GC.step") == 'b' and T('gc_pf_b') in pg.inner_text('#gcBox'), 'impasse: « Passer le recto » → photo du verso')
    pg.evaluate('closeModal()')
    # carte en main dans un étui : message d'avant, « Continuer quand même »
    pg.evaluate("u=>{closeModal();openEntry(u)}", 'u2'); pg.wait_for_selector('[data-gcgo="u2"]'); pg.click('[data-gcgo="u2"]'); pg.wait_for_selector('#gcBox [data-gcphoto]')
    im, tl, tt = card_img(55, 50, border=(235, 200, 40), seed=100)
    pg.set_input_files('#gcFile', upload(cs.photo(im, bg='sombre', toploader=True, seed=100, rot=0, size=0.7)[0])); after_photo(pg)
    err = pg.inner_text('#gcBox .gc-err') if pg.locator('#gcBox .gc-err').count() else ''
    s.check(pg.evaluate("gcErrK('small')") == 'gc_err_small', 'impasse: en main → messages d\'avant (« rapproche-toi »)')
    s.check(T('gc_err_etui') in err and pg.locator('[data-gchand]').count() == 1 and T('gc_skew_go') in pg.inner_text('[data-gchand]'),
            f'impasse: en main, carte dans un étui → « sors-la… » et « Continuer quand même » ({err!r})')
    pg.click('[data-gchand]'); pg.wait_for_selector('#gcCorners .cg-cv'); pg.wait_for_timeout(100); pg.click('[data-cgok]')
    after_photo(pg)
    r = pg.evaluate("(()=>{const F=GC.f;if(!F)return null;const o=GC.p.f,m=gcMeasure(o.o,o.C);return{etui:!!F.etui,u:F.u,u0:m.u}})()")
    # 21 déc. (A6) : marge selon la photo, pas élargie d'office parce que la carte est en étui
    s.check(bool(r) and r['etui'] and r['u'] == r['u0'] and T('gc_etui_mark') in pg.inner_text('#gcBox'),
            f'impasse: « Continuer quand même » → mesurée, marge de la photo (pas élargie d\'office), « carte en étui » affiché ({r})')
    pg.evaluate('closeModal()'); s.errors(pg, 'impasse')
    ctx.close()

def recto(s):
    # 13 déc., étape 8 : blanchiment au recto, même méthode que le verso ; repéré → signalé, entouré, enregistré, « À vérifier » ;
    # bordure claire → « non vérifiable », jamais « RAS » ; recto propre → « RAS » au recto, rien d'enregistré en plus
    ctx, pg = s.page(412, 915, coll=[entry(1), entry(2), entry(3)])
    T = lambda k, **v: pg.evaluate('([k,v])=>t(k,v)', [k, v])
    def run(uid, front):
        open_check(s, pg, uid); send(pg, front); pg.click('[data-gcnext]'); send(pg, BACK()); pg.click('[data-gcnext]'); pg.wait_for_selector('.gc-grades')
        for i in range(4): pg.check(f'[data-gcchk="{i}"]')
        return pg.inner_text('#gcBox')
    def saved(uid):
        pg.click('[data-gcsave]'); pg.wait_for_selector('.sh', timeout=15000); return pg.evaluate(f"collection.find(e=>e.uid==='{uid}').gc")
    txt = run('u1', photo(card_img(52, 50, white='tl', seed=13)[0], rot=3, seed=13))
    ko = T('gc_face_f') + ' · ' + T('gc_white_ko', z=T('gc_z_tl'))
    s.check(ko in txt and T('gc_white_ok') in txt, f'recto: coin haut gauche blanchi → « {ko} », verso RAS')
    s.check(pg.locator('[data-gcz="ftl"].hit').count() == 1 and pg.locator('.gc-z.hit').count() == 1, 'recto: zone entourée sur la vue agrandie du recto seulement')
    g = saved('u1'); s.check(g['edges'] == {'b': [], 'f': ['tl']} and g['st'] == 'check', f'recto: blanchiment du recto enregistré → « À vérifier » ({g["edges"]}, {g["st"]})')
    txt = run('u2', photo(card_img(52, 50, border=(238, 236, 230), white='br', seed=14)[0], rot=3, seed=14))
    nv = T('gc_white_nv', f=T('gc_face_f'))
    s.check(nv in txt and T('gc_white_ok_f') not in txt, f'recto: bordure blanche → « {nv} », jamais « RAS »')
    g = saved('u2'); s.check(g['edges'] == {'b': []}, f'recto: non vérifiable → rien enregistré ({g["edges"]})')
    txt = run('u3', FRONT())
    # 14 déc., étape 11 : CCC en mesure seule, même quand la mesure permet « Candidate » ailleurs : mention, aucune note, aucune pastille
    ccc = pg.evaluate("[...document.querySelectorAll('.gc-grades li')].filter(l=>l.querySelector('.gc-co')?.textContent==='CCC').map(l=>[l.textContent,!!l.querySelector('.gc-gr')])")
    s.check(len(ccc) == 1 and T('gc_ccc') in ccc[0][0] and not ccc[0][1] and not any(r['co'] == 'ccc' for r in pg.evaluate('gcGrades(gcCurrent())')),
            f'recto: CCC → « centrage mesuré seulement, pas de seuil chiffré », aucune note estimée ({ccc})')
    s.check(T('gc_white_ok_f') in txt and T('gc_white_ok') in txt and pg.locator('.gc-z.hit').count() == 0, 'recto: recto et verso propres → RAS sur les deux')
    g = saved('u3'); s.check(g['edges'] == {'b': []} and g['st'] == 'cand', f'recto: propre → format inchangé, « Candidate » ({g["edges"]}, {g["st"]})')
    s.errors(pg, 'recto')
    ctx.close()

def lignes(s):
    # lot 11b (22 déc., RETEX 2 B2, B3, C2, C3) : gauche et haut affichés en premier, ligne aimantée au doigt seulement, marge élargie si une
    # ligne est placée à la main, vert réservé à la note maximale
    ctx, pg = s.page(412, 915, coll=[entry(1)])
    T = lambda k, **v: pg.evaluate('([k,v])=>t(k,v)', [k, v])
    shares = lambda txt: [float(x.replace(',', '.')) for x in re.findall(r'(\d+(?:,\d)?)/\d', txt)]
    im, _, _ = card_img(42, 56, seed=71); open_check(s, pg, 'u1'); send(pg, photo(im, seed=71))
    live = shares(pg.inner_text('#gcLive'))
    s.check(len(live) == 2 and abs(live[0] - 42) <= 1.5 and abs(live[1] - 56) <= 1.5, f'lignes: bordure gauche plus fine → « G/D 42/58 », haut plus large → « H/B 56/44 » ({live})')
    u0 = pg.evaluate('gcFaceU(GC.f)'); auto = pg.evaluate('({...GC.f.L})')
    s.check(T('gc_border_d') in pg.inner_text('#gcBox') and pg.is_visible('.gc-bd svg'), 'lignes: explication et schéma de la bordure')
    true = {'il': 72 * .42, 'ir': 756 - 72 * .58, 'it': 72 * .56, 'ib': 1056 - 72 * .44}   # bordures de 3 mm en moyenne, 12 px par mm
    for k in ('il', 'ir', 'it', 'ib'):
        hor = k in ('il', 'ir')
        def drag(d):
            pg.locator('#gcCv').scroll_into_view_if_needed(); b = pg.locator('#gcCv').bounding_box(); sc = b['width'] / pg.evaluate('GC_W'); v = pg.evaluate('k=>GC.f.L[k]', k)
            x, y = (b['x'] + v * sc, b['y'] + b['height'] * .45) if hor else (b['x'] + b['width'] * .45, b['y'] + v * sc)
            pg.mouse.move(x, y); pg.mouse.down()
            if d: pg.mouse.move(x + (d * sc if hor else 0), y + (0 if hor else d * sc), steps=3)
            pg.mouse.up(); return pg.evaluate('k=>GC.f.L[k]', k)
        v = drag(0); s.check(v == auto[k], f'lignes: {k} touchée sans bouger → inchangée')
        v = drag(5); s.check(abs(v - true[k]) <= 1.5, f'lignes: {k} lâchée à 5 px de la bordure → collée dessus ({v:.1f} / {true[k]:.1f})')
        pg.click('[data-gcreset]')
    pg.click('[data-gcline="il"]')
    for _ in range(4): pg.click('[data-gcstep="1"]')
    s.check(abs(pg.evaluate('GC.f.L.il') - auto['il'] - 4) < .01, 'lignes: bouton + → libre, jamais aimantée')
    u1 = pg.evaluate('gcFaceU(GC.f)'); s.check(u1 > u0 and u1 >= 1.5, f'lignes: ligne placée à la main → marge élargie ({u0} → {u1})')
    pg.click('[data-gcreset]'); s.check(pg.evaluate('gcFaceU(GC.f)') == u0, 'lignes: Réinitialiser → marge d\'avant')
    snap = lambda js: pg.evaluate(js)
    s.check(snap("(()=>{const d=new Uint8ClampedArray(GC_W*GC_H*4).fill(120);for(let y=0;y<GC_H;y++)for(let x=0;x<43;x++)d.fill(125,(y*GC_W+x)*4,(y*GC_W+x)*4+3);return gcSnap({w:GC_W,h:GC_H,d},'il',40)})()") == 40, 'lignes: bord à peine visible à côté → la ligne reste où elle est posée')
    s.check(snap("(()=>{const d=new Uint8ClampedArray(GC_W*GC_H*4).fill(120);for(let y=0;y<GC_H;y++)for(let x=0;x<4;x++)d.fill(0,(y*GC_W+x)*4,(y*GC_W+x)*4+3);return gcSnap({w:GC_W,h:GC_H,d},'il',10)})()") == 10,
            'lignes: jamais collée au bord de la carte')
    pg.click('[data-gcstep="1"]'); pg.click('[data-gcnext]'); send(pg, BACK()); pg.click('[data-gcnext]'); pg.wait_for_selector('.gc-grades')
    face = pg.inner_text('.gc-face >> nth=0'); s.check(T('gc_hand_mark') in face and abs(shares(face)[0] - 42) <= 1.7, f'lignes: résultat → même sens, « lignes placées à la main » ({face!r})')
    s.check(T('gc_hand_mark') not in pg.inner_text('.gc-face >> nth=1'), 'lignes: verso automatique → pas de mention')
    s.check(set(pg.evaluate('gcCurrent().f')) == {'lr', 'tb', 'u'}, 'lignes: rien de nouveau dans les données enregistrées')
    cls = lambda f, b: pg.evaluate("([f,b])=>{GC.f.avg={...f,tb:500,u:.5};GC.b.avg={...b,tb:500,u:.5};gcDraw();return[...document.querySelectorAll('.gc-grades .gc-gr')].slice(0,3).map(x=>x.textContent+'|'+x.closest('li').className)}", [{'lr': f}, {'lr': b}])
    for f, b, want in ((500, 500, ['PSA 10|gc-g ok', 'CGC Gem Mint 10|gc-g ok', 'BGS 10|gc-g lim']), (530, 500, ['PSA 10|gc-g ok', 'CGC Gem Mint 10|gc-g ok', 'BGS 9.5|gc-g lim']),
                       (680, 500, ['PSA 8|gc-g lim', T('gc_below', g='CGC Gem Mint 10') + '|gc-g ko', 'BGS 6|gc-g lim'])):
        r = cls(f, b); s.check(r == want, f'lignes: {f/10} | {b/10} → vert seulement pour la note maximale ({r})')
    s.errors(pg, 'lignes'); ctx.close()

def deuxieme(s):
    ctx, pg = s.page(412, 915, coll=[entry(5)])
    T = lambda k, **v: pg.evaluate('([k,v])=>t(k,v)', [k, v])
    # 13 déc., étape 7 : 2ᵉ photo, carte tournée d'un demi-tour, proposée seulement si la face est « en limite » ; moyenne des deux
    # mesures, côtés remis dans le bon ordre ; deux mesures qui ne concordent pas → « Mesure instable », la 1ʳᵉ mesure est gardée
    cb = pg.evaluate("""()=>{const L=(l,r,t,b)=>({ol:0,il:l,ir:l+100,or:l+100+r,ot:0,it:t,ib:t+100,ob:t+100+b});
      return[gcCombine({L:L(30,20,25,25),u:2.5},{L:L(22,28,25,25),u:2.5}),gcCombine({L:L(30,20,20,30),u:2.5},{L:L(22,28,30,20),u:2.5}),
        gcCombine({L:L(30,20,25,25),u:1},{L:L(20,30,25,25),u:1}),gcCombine({L:L(30,20,25,25),u:1},{L:L(30,20,25,25),u:1})]}""")
    s.check(cb[0] == {'lr': 580, 'tb': 500, 's': [580, 500], 'u': 2.0}, f'deuxieme: 60/40 puis 44/56 tournée → moyenne 58/42, marge = moitié de l’écart ({cb[0]})')
    s.check(cb[1] == {'lr': 580, 'tb': 600, 's': [580, 400], 'u': 2.0}, f'deuxieme: haut et bas remis dans le bon ordre aussi ({cb[1]})')
    s.check(cb[2] == {'lr': 600, 'tb': 500, 's': [600, 500], 'u': 0.8}, f'deuxieme: deux photos identiques (une fois la carte retournée) → même valeur, marge resserrée ({cb[2]})')
    s.check(cb[3] is None, f'deuxieme: 60/40 puis 60/40 sans retourner la carte → instable ({cb[3]})')
    lim = lambda seed: photo(card_img(56, 50, seed=seed)[0], rot=3, seed=seed)
    def result(front):
        send(pg, front); pg.click('[data-gcnext]'); send(pg, BACK()); pg.click('[data-gcnext]'); pg.wait_for_selector('.gc-grades')
    def states(): return pg.evaluate("""(()=>{const g=gcCurrent(),P=GRADE_CENTER.psa.grades[0];
      return['f','b'].map(k=>[gcFaceState(gcWorst(g[k]),k==='f'?P.f:P.b,gcU(g[k])),!!document.querySelector(`[data-gc2nd="${k}"]`)])})()""")
    open_check(s, pg, 'u5'); result(FRONT())
    st = states(); s.check(all(not b for _, b in st), f'deuxieme: faces conformes → pas de 2ᵉ photo proposée ({st})')
    pg.evaluate('closeModal()')
    open_check(s, pg, 'u5'); result(lim(21)); st = states(); f1 = pg.evaluate('({...gcCurrent().f})')
    s.check(st == [['lim', True], ['ok', False]], f'deuxieme: recto 56/44 « en limite » → proposée au recto seulement ({st})')
    s.check(T('gc_2nd_d') in pg.inner_text('.gc-face >> nth=0'), 'deuxieme: la proposition dit pourquoi')
    # Annuler : retour au résultat, rien de changé
    pg.click('[data-gc2nd="f"]'); pg.wait_for_selector('[data-gc2ndno]')
    s.check(T('gc_2nd_tip') in pg.inner_text('#gcBox') and pg.locator('[data-gcskip]').count() == 0, 'deuxieme: photo 2 → consigne du demi-tour, « Annuler » à la place de « Passer »')
    pg.click('[data-gc2ndno]'); pg.wait_for_selector('.gc-grades')
    s.check(pg.evaluate('({...gcCurrent().f})') == f1 and states()[0][1], 'deuxieme: annulée → 1ʳᵉ mesure intacte, toujours proposée')
    # carte tournée : moyenne
    p1 = pg.evaluate('GC.p.f.o.w')
    pg.click('[data-gc2nd="f"]'); pg.wait_for_selector('[data-gc2ndno]')
    # 2ᵉ photo un peu différente (57/43 : l'écart d'une mesure à l'autre), pour voir la moyenne bouger
    im = card_img(57, 50, seed=21)[0].rotate(180); send(pg, photo(im, rot=-2, seed=22))
    s.check(pg.locator('#gcCv').count() == 1 and pg.locator('[data-gcline]').count() == 4, 'deuxieme: photo 2 → lignes à ajuster comme d’habitude')
    pg.click('[data-gcnext]'); pg.wait_for_selector('.gc-grades')
    f2 = pg.evaluate('({...gcCurrent().f})'); txt = pg.inner_text('.gc-face >> nth=0')
    s.check(T('gc_2nd_done') in txt and not pg.locator('[data-gc2nd]').count() and T('gc_2nd_unstable') not in txt,
            f'deuxieme: 2 photos concordantes → « moyenne de 2 photos », plus de proposition ({txt!r})')
    s.check(f1['lr'] < f2['lr'] and abs(f2['lr'] - (f1['lr'] + 570) / 2) <= 4 and abs(f2['tb'] - 500) <= 8 and f2['u'] < f1['u'],
            f'deuxieme: 56/44 puis 57/43 → moyenne vers 56,5/43,5, marge resserrée ({f1} → {f2})')
    s.check(pg.evaluate('GC.p.f.o.w') == p1 and pg.evaluate('GC.first==null&&GC.second==null'), 'deuxieme: la 1ʳᵉ photo reprend sa place, rien en attente')
    pg.click('[data-gcsave]'); pg.wait_for_timeout(300)
    if pg.locator('[data-gcforce]').count(): pg.click('[data-gcforce]')
    pg.wait_for_selector('.sh', timeout=15000)
    g = pg.evaluate("collection.find(e=>e.uid==='u5').gc.f")
    s.check(g['lr'] == f2['lr'] and g['tb'] == f2['tb'] and g['u'] == f2['u'], f'deuxieme: la moyenne est enregistrée ({g})')
    # deux mesures qui ne concordent pas
    open_check(s, pg, 'u5'); result(lim(23)); f1 = pg.evaluate('({...gcCurrent().f})')
    pg.click('[data-gc2nd="f"]'); pg.wait_for_selector('[data-gc2ndno]')
    send(pg, photo(card_img(50, 56, seed=24)[0].rotate(180), rot=2, seed=24)); pg.click('[data-gcnext]'); pg.wait_for_selector('.gc-grades')
    txt = pg.inner_text('.gc-face >> nth=0')
    s.check(T('gc_2nd_unstable') in txt and pg.locator('.gc-face >> nth=0').locator('[role="alert"]').count() == 1,
            f'deuxieme: 2 photos qui ne concordent pas → « Mesure instable, reprends une photo » ({txt!r})')
    s.check(pg.evaluate('({...gcCurrent().f})') == f1 and pg.evaluate('!GC.f.avg') and pg.locator('[data-gc2nd="f"]').count() == 1,
            'deuxieme: instable → 1ʳᵉ mesure gardée, 2ᵉ photo de nouveau proposée')
    pg.evaluate('closeModal()')
    s.errors(pg, 'deuxieme')
    ctx.close()

# ---------- 23 déc. (lot 14c) : nouveau moteur dans l'écran ; hors ligne : seule la recherche de la carte (OpenCV) est simulée ----------
NEO = r"""async L=>{window.NEO={urls:[],load:0,H:null,err:null};const px=async b=>{const i=new Image();i.src='data:image/png;base64,'+b;await i.decode();return cgPixels(i,2000)};
  const I={f:await px(L[0]),b:await px(L[1])},R={f:leRef(I.f),b:leRef(I.b)};NEO.blanc=await px(L[2]);lfLoad=async()=>{NEO.load++;if(NEO.wait)await NEO.wait;if(NEO.off)throw new Error('hors ligne')};
  lfRefFrom=async u=>{NEO.urls.push(u);if(NEO.noimg)throw new Error('image');return{bord:R[u.includes('dos-')?'b':'f'],img:NEO.img||I[u.includes('dos-')?'b':'f'],desc:{delete(){NEO.free=(NEO.free||0)+1}},g:{delete(){}}}};
  lfPix=async u=>{if(NEO.off)throw new Error('hors ligne');return NEO.img||I[u.includes('dos-')?'b':'f']};
  lfFind=()=>NEO.err?{err:NEO.err}:{H:NEO.H}}"""
def T_(pg, k): return pg.evaluate('k=>t(k)', k)
def neo_on(pg):   # images officielles : la carte et le dos, parfaitement centrés
    def b64(im): b = io.BytesIO(); im.convert('RGB').save(b, 'PNG'); return base64.b64encode(b.getvalue()).decode()
    pg.evaluate(NEO, [b64(card_img(seed=31)[0]), b64(card_img(border=(28, 60, 150), seed=32)[0]), b64(card_img(seed=31, glare=True)[0])])   # la 3ᵉ : grand blanc imprimé
def neo_shot(pg, lr, tb, verso=False, rot=3, turn=False, persp=0.0, glare=False):
    """Photo d'une carte dont le dessin est décalé (découpe connue), et la position que la recherche donnerait."""
    im = card_img(lr, tb, border=(28, 60, 150) if verso else (235, 200, 40), seed=32 if verso else 31, glare=glare)[0]; W, H = 1500, 1900
    hh = H * 0.41; hw = hh * 63 / 88; a = math.radians(rot + (180 if turn else 0))
    dst = [(W / 2 + x * math.cos(a) - y * math.sin(a), H / 2 + x * math.sin(a) + y * math.cos(a)) for x, y in ((-hw * (1 - persp), -hh), (hw * (1 - persp), -hh), (hw, hh), (-hw, hh))]
    M = np.array(_coeffs([(0, 0), (63, 0), (63, 88), (0, 88)], dst) + [1]).reshape(3, 3); dx, dy = 6 * (lr - 50) / 100, 6 * (tb - 50) / 100
    def at(x, y): q = M @ [x + dx, y + dy, 1]; return (q[0] / q[2] - .5, q[1] / q[2] - .5)
    pg.evaluate('h=>{NEO.H=h}', _coeffs([(-.5, -.5), (359.5, -.5), (359.5, 494.5), (-.5, 494.5)], [at(0, 0), at(63, 0), at(63, 88), at(0, 88)]) + [1])
    return photo(im, pts=dst, seed=31)
def neuf(s):
    ctx, pg = s.page(412, 915, coll=[entry(1, image='https://assets.tcgdex.net/fr/sv/sv02/001'), entry(2, cardId='mg:abc'), entry(3, lang='ja', image='https://assets.tcgdex.net/ja/SV/SV1a/001'), entry(4, status='wish')])
    T = lambda k, **v: pg.evaluate('([k,v])=>t(k,v)', [k, v]); neo_on(pg)
    face = lambda k: pg.evaluate('k=>{const F=GC[k],g=gcCurrent()[k];return{...g,s:gcRatio(F.L).s,step:GC.step,why:F.why.map(w=>w.k)}}', k)
    def shoot(png, sel='#gcFd,#gcCorners .cg-cv,.gc-err'): pg.set_input_files('#gcFile', upload(png)); pg.wait_for_selector(sel, timeout=30000); pg.wait_for_timeout(100)
    open_check(s, pg, 'u1')
    s.check(T('gc_dl') in pg.inner_text('#gcBox') and pg.evaluate('NEO.load') == 0, 'neuf: premier usage → téléchargement annoncé, rien de chargé en ouvrant la fenêtre')
    shoot(neo_shot(pg, 55, 48)); r = face('f'); txt = pg.inner_text('#gcBox')
    s.check(r['step'] == 'fn' and pg.locator('#gcCorners').count() == 0 and T('gc_found') in txt, 'neuf: photo → carte trouvée et mesurée, ni coins ni lignes à placer')
    s.check(abs(r['s'][0] - 550) <= r['u'] and abs(r['s'][1] - 480) <= r['u'] and r['u'] <= 45, f"neuf: découpe 55/45 · 48/52 retrouvée dans la marge ± ({r['s']}, ± {r['u'] / 10})")
    s.check(len(re.findall(r'\d/\d', pg.inner_text('#gcLive'))) == 2 and '±' in pg.inner_text('#gcLive'), f"neuf: centrage et marge affichés ({pg.inner_text('#gcLive')!r})")
    s.check(pg.evaluate("(()=>{const r=document.querySelector('[data-gcnext]').getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight})()"), 'neuf: « Continuer » visible sans défiler')
    # traits dessinés sur la vraie découpe : la couleur du bord (vert d'eau) à 4 mm du tour de la vue, au milieu de chaque côté
    d = pg.evaluate("""(()=>{const c=document.getElementById('gcFd'),x=c.getContext('2d'),k=GC_VW.k,W=c.width,H=c.height,R=[],hit=(X,Y,w,h)=>{const d=x.getImageData(X,Y,w,h).data;for(let i=0;i<d.length;i+=4)if(d[i]<90&&d[i+1]>200&&d[i+2]>170)return true;return false};
      const m=GC_VW.m*k,z=6;return[hit(m-z-2.4,H/2,2*z,3),hit(W-m-z-2.4,H/2,2*z,3),hit(W/2,m-z,3,2*z),hit(W/2,H-m-z,3,2*z)]})()""")
    s.check(all(d), f'neuf: bord trouvé dessiné sur les 4 côtés de la carte ({d})')
    s.check(pg.evaluate('NEO.urls.join()') == 'https://assets.tcgdex.net/fr/sv/sv02/001/high.webp' and pg.evaluate('NEO.free') == 1, 'neuf: image officielle de la carte, mémoire rendue ensuite')
    pg.click('[data-gcfix]'); pg.wait_for_selector('#gcCv'); r2 = face('f')
    s.check(r2['s'] == r['s'] and r2['u'] == r['u'], 'neuf: « Corriger à la main » → 4 lignes posées sur la même mesure')
    pg.click('[data-gcstep="1"]'); s.check(face('f')['s'] != r['s'] and face('f')['u'] >= r['u'], 'neuf: ligne corrigée → chiffre recalculé, marge jamais plus serrée')
    pg.click('[data-gcreset]'); pg.click('[data-gcnext]'); pg.wait_for_selector('[data-gcskip]')
    s.check(T('gc_dl') not in pg.inner_text('#gcBox'), 'neuf: téléchargement annoncé une seule fois')
    shoot(neo_shot(pg, 47, 53, verso=True)); b = face('b')
    s.check(b['step'] == 'bn' and pg.evaluate('NEO.urls.at(-1)') == 'icons/dos-pokemon.webp' and abs(b['s'][0] - 470) <= b['u'] and abs(b['s'][1] - 530) <= b['u'], f"neuf: verso mesuré avec le dos Pokémon ({b['s']}, ± {b['u'] / 10})")
    pg.click('[data-gcnext]'); pg.wait_for_selector('.gc-grades')
    # 2ᵉ photo, carte tournée : le nouveau moteur lit la carte à l'endroit, rien à retourner
    pg.evaluate("GC.step='r';gcDraw()"); st = pg.locator('[data-gc2nd="f"]').count(); s.check(st == 1, 'neuf: recto en limite → 2ᵉ photo proposée')
    if st:
        pg.click('[data-gc2nd="f"]'); pg.wait_for_selector('[data-gc2ndno]'); shoot(neo_shot(pg, 55, 48, turn=True)); pg.click('[data-gcnext]'); pg.wait_for_selector('.gc-grades')
        m = pg.evaluate('GC.f.avg'); s.check(m and abs(m['s'][0] - 550) <= 15 and m['u'] * 10 < r['u'], f"neuf: 2ᵉ photo tournée d'un demi-tour → moyenne juste, marge plus petite ({m})")
    pg.click('[data-gcsave]'); pg.wait_for_selector('.sh', timeout=15000); g = pg.evaluate("collection.find(e=>e.uid==='u1').gc")
    s.check(sorted(g['f']) == ['lr', 'tb', 'u'] and sorted(g['b']) == ['lr', 'tb', 'u'], f"neuf: forme des données enregistrées inchangée ({g['f']})")
    # photo de biais : même alerte qu'avant, puis la mesure du nouveau moteur, marquée
    open_check(s, pg, 'u1'); shoot(neo_shot(pg, 50, 50, persp=0.2), '[data-gcskewgo],#gcFd'); s.check(pg.locator('[data-gcskewgo]').count() == 1, 'neuf: photo de biais → alerte gardée')
    if pg.locator('[data-gcskewgo]').count(): pg.click('[data-gcskewgo]'); pg.wait_for_selector('#gcFd'); s.check(face('f').get('sk') is True and T('gc_sk_mark') in pg.inner_text('#gcBox'), 'neuf: de biais → mesure marquée')
    # secours : l'ancien parcours (les 4 coins), sans message d'erreur
    def fallback(uid, js, why, verso=False):
        pg.evaluate('()=>{closeModal();Object.assign(NEO,{off:false,noimg:false,err:null,wait:null})}'); open_check(s, pg, uid); pg.evaluate(js)
        if verso: pg.evaluate("GC.step='b';gcDraw()")
        shoot(neo_shot(pg, 52, 50, verso=verso)); s.check(pg.locator('#gcCorners .cg-cv').count() == 1 and pg.locator('.gc-err').count() == 0, f'neuf: {why} → ancien parcours (coins), sans message d\'erreur')
    fallback('u1', '()=>{NEO.off=true}', 'hors ligne'); fallback('u1', '()=>{NEO.noimg=true}', 'image officielle illisible'); fallback('u1', "()=>{NEO.err='autre'}", 'carte non trouvée')
    fallback('u1', '()=>{GC_WAIT.cv=200;NEO.wait=new Promise(()=>{})}', 'téléchargement trop long'); pg.evaluate('GC_WAIT.cv=30000')
    fallback('u1', '()=>{window.__e=lfEdges;lfEdges=(...a)=>{const r=__e(...a);r.cotes.b.vu=false;r.cotes.b.bord=null;r.tb=null;return r}}', 'un bord non visible'); pg.evaluate('lfEdges=__e;1')
    fallback('u1', '()=>{lfEdges=(...a)=>{const r=__e(...a);r.cotes.b.w=r.cotes.b.cadre=r.tb=r.u.tb=null;return r}}', 'carte sans cadre imprimé'); pg.evaluate('lfEdges=__e;1')
    n = pg.evaluate('NEO.load'); fallback('u2', '()=>{}', 'carte Magic'); s.check(T('gc_dl') not in pg.inner_text('#gcBox') and pg.evaluate('NEO.load') == n, 'neuf: Magic → OpenCV jamais demandé')
    fallback('u3', '()=>{}', 'verso japonais', verso=True); s.check(pg.evaluate('NEO.load') == n, 'neuf: verso japonais → OpenCV jamais demandé')
    pg.evaluate('()=>{closeModal();NEO.err=null}'); open_check(s, pg, 'u3'); shoot(neo_shot(pg, 52, 50)); s.check(pg.locator('#gcFd').count() == 1, 'neuf: recto japonais → mesuré')
    # floue : refusée comme avant, même quand la carte est trouvée
    pg.evaluate('()=>closeModal()'); open_check(s, pg, 'u1'); im = Image.open(io.BytesIO(neo_shot(pg, 50, 50))).filter(ImageFilter.GaussianBlur(9)); o = io.BytesIO(); im.save(o, 'PNG'); shoot(o.getvalue())
    s.check(T('gc_err_blur') in pg.inner_text('#gcBox'), 'neuf: photo floue toujours refusée')
    # lot 14c-2 : blanc au milieu de la carte en main. Vrai reflet (l'image officielle n'est pas blanche là) refusé comme avant ; blanc imprimé mesuré
    white = neo_shot(pg, 50, 50, glare=True); pg.evaluate('closeModal()'); open_check(s, pg, 'u1'); shoot(white)
    s.check(pg.evaluate('GC.err') == 'glare' and T('gc_err_glare') in pg.inner_text('#gcBox'), 'neuf: vrai reflet au milieu de la carte → toujours refusé')
    pg.evaluate('()=>{closeModal();NEO.img=NEO.blanc}'); open_check(s, pg, 'u1'); shoot(white); hot = pg.evaluate('GC.p.f?.hot')
    s.check(pg.locator('#gcFd').count() == 1 and hot == 0, f'neuf: blanc imprimé sur la carte → mesurée, pas « reflet » (blanc inexpliqué : {hot})'); pg.evaluate('NEO.img=null')
    # lot 14c-2 : photos du vendeur (Wishlist), même moteur ; résultat toujours « indicatif », ancien parcours en secours
    pg.evaluate("()=>{closeModal();LS.set('pf_gc_cv',0);NEO.load=0}"); open_check(s, pg, 'u4')
    def sold(png): pg.set_input_files('#gcGal', upload(png)); pg.wait_for_selector('#gcFd,#gcCorners .cg-cv,.gc-err', timeout=30000); pg.wait_for_timeout(100)
    s.check(T('gc_dl') in pg.inner_text('#gcBox') and pg.evaluate('NEO.load') == 0, 'neuf: vendeur, premier usage → téléchargement annoncé, rien de chargé en ouvrant la fenêtre')
    sold(neo_shot(pg, 55, 48)); r = face('f') if pg.locator('#gcFd').count() else {'step': None, 's': [0, 0], 'u': 0}; txt = pg.inner_text('#gcBox')
    s.check(r['step'] == 'fn' and abs(r['s'][0] - 550) <= r['u'] and abs(r['s'][1] - 480) <= r['u'], f"neuf: photo du vendeur → mesurée sans coins ni lignes ({r['s']}, ± {r['u'] / 10})")
    s.check(T('gc_reimp') in txt and T('gc_retake') not in txt, 'neuf: vendeur → « Importer une autre photo », pas « Reprendre une photo »')
    if r['step']:
        pg.click('[data-gcnext]'); pg.wait_for_selector('[data-gcskip]'); s.check(T('gc_dl') not in pg.inner_text('#gcBox'), 'neuf: vendeur, téléchargement annoncé une seule fois')
        sold(neo_shot(pg, 47, 53, verso=True)); s.check(pg.evaluate("GC.step==='bn'&&NEO.urls.at(-1)==='icons/dos-pokemon.webp'"), 'neuf: vendeur, verso mesuré avec le dos Pokémon')
        pg.click('[data-gcnext]'); pg.wait_for_selector('.gc-grades'); s.check(T('gc_ind_d') in pg.inner_text('.gc-ind') and pg.locator('[data-gc2nd]').count() == 0, 'neuf: vendeur → « indicatif », pas de 2ᵉ photo')
        pg.click('[data-gcsave]'); pg.wait_for_selector('.sh', timeout=15000); g = pg.evaluate("collection.find(e=>e.uid==='u4').gc")
        s.check(g['p'] is True and g['st'] == 'check' and sorted(g['f']) == ['lr', 'tb', 'u'], f'neuf: vendeur → données inchangées, marquées photos du vendeur ({g})')
    pg.evaluate('()=>{closeModal();NEO.off=true}'); open_check(s, pg, 'u4'); sold(neo_shot(pg, 52, 50))
    s.check(pg.locator('#gcCorners .cg-cv').count() == 1 and pg.locator('.gc-err').count() == 0, "neuf: vendeur hors ligne → ancien parcours (coins), sans message d'erreur"); pg.evaluate('NEO.off=false')
    # fenêtre fermée pendant le téléchargement, puis rouverte : l'ancienne photo ne revient pas
    pg.evaluate('()=>{closeModal();NEO.wait=new Promise(r=>{NEO.go=r})}'); open_check(s, pg, 'u1'); pg.set_input_files('#gcFile', upload(neo_shot(pg, 50, 50))); pg.wait_for_function('NEO.wait&&GC.busy')
    pg.wait_for_timeout(600); open_check(s, pg, 'u1'); pg.evaluate('NEO.go()'); pg.wait_for_timeout(1200)
    s.check(pg.evaluate("GC.step==='f'&&!GC.busy&&!GC.f") and pg.locator('[data-gcphoto]').count() == 1, 'neuf: fermée pendant la mesure → rien ne revient dans la nouvelle fenêtre')
    pg.evaluate('closeModal()'); s.errors(pg, 'neuf'); ctx.close()
    # lot 14d : caméra guidée, même règle : le blanc imprimé ne bloque plus la photo automatique, un vrai reflet toujours ; sans image officielle, comme avant
    ctx, pg = s.page(412, 915, coll=[entry(1, image='https://assets.tcgdex.net/fr/sv/sv02/001')], init=CAM); neo_on(pg)
    wait = 60000 if SLOW else 30000
    for lab, js, turn, ok in (('blanc imprimé', 'NEO.img=NEO.blanc', False, True), ('blanc imprimé, carte tournée', 'NEO.img=NEO.blanc', True, True),
                              ('vrai reflet', 'NEO.img=null', False, False), ('hors ligne', 'NEO.off=true', False, False)):
        pg.evaluate('js=>{closeModal();Object.assign(NEO,{img:null,off:false});eval(js)}', js)
        cam_set(pg, neo_shot(pg, 50, 50, glare=True, rot=1, turn=turn)); open_check(s, pg, 'u1'); pg.click('[data-gcphoto]')
        if ok:
            try: pg.wait_for_selector('#gcFd,#gcCorners .cg-cv,.gc-err', timeout=wait); got = pg.locator('#gcFd').count() == 1
            except Exception: got = False
            s.check(got, f'neuf: caméra, {lab} → photo automatique, carte mesurée')
        else:
            pg.wait_for_function("k=>document.querySelector('#gcCam .scl-hint')?.textContent===t(k)", arg='gc_live_glare', timeout=wait); pg.wait_for_timeout(9000 if SLOW else 2500)
            s.check(pg.locator('#gcCam').count() == 1, f'neuf: caméra, {lab} → pas de photo automatique, consigne du reflet')
    # lot 14g (25 déc. 2026 : 55 s d'attente chez l'utilisateur, « pas_de_contour ») : contour jamais vu → la carte est cherchée par son dessin,
    # et la photo ne part que si c'est elle, entière, bien placée, sans reflet et immobile ; mémoire rendue en fermant
    pg.evaluate("window.__det=cgDetect;cgDetect=()=>{const t=performance.now();while(performance.now()-t<(__cam.lent||0));return{corners:null,why:'none'}}")
    for lab, js, k, want in (('contour jamais vu', '', {}, None), ('autre carte', "NEO.err='autre'", {}, 'gc_live_aim'), ('penchée', '', {'persp': 0.16}, 'gc_guide_tilt'),
                             ('vrai reflet', '', {'glare': True}, 'gc_live_glare'), ('carte qui glisse', '__cam.glisse=true', {}, 'gc_live_aim'),
                             ('carte qui glisse, téléphone lent', '__cam.glisse=true;__cam.lent=80', {}, 'gc_live_aim'), ('hors ligne', 'NEO.off=true', {}, 'scan_live_closer')):
        pg.evaluate('closeModal()'); pg.wait_for_timeout(200)   # la mémoire de la fenêtre d'avant est rendue juste après sa fermeture
        pg.evaluate("js=>{Object.assign(NEO,{img:null,off:false,err:null,free:0});__cam.glisse=false;__cam.lent=0;eval(js)}", js)
        cam_set(pg, neo_shot(pg, 50, 50, rot=1, **k)); open_check(s, pg, 'u1'); pg.click('[data-gcphoto]')
        if not want:
            try: pg.wait_for_selector('#gcFd,#gcCorners .cg-cv,.gc-err', timeout=wait); got = pg.locator('#gcFd').count() == 1
            except Exception: got = False
            s.check(got, f'neuf: dessin, {lab} → photo automatique, carte mesurée')
            s.check(any('photo auto : oui' in m and 'trouvé' in m for m in pg.evaluate("JSON.parse(localStorage.getItem('pf_errlog')||'[]').map(r=>r.m)")), 'neuf: dessin, noté dans le journal du scan')
            continue
        hints = set()
        for _ in range(40 if SLOW else 14): pg.wait_for_timeout(250); hints.add(pg.evaluate("document.querySelector('#gcCam .scl-hint')?.textContent||''"))
        s.check(pg.locator('#gcCam .scl-view').count() == 1 and T_(pg, want) in hints, f'neuf: dessin, {lab} → pas de photo, « {T_(pg, want)} » ({hints})')
        if lab == 'penchée': pg.evaluate('closeModal()'); pg.wait_for_timeout(200); s.check(pg.evaluate('NEO.free') == 1, 'neuf: dessin, fenêtre fermée → mémoire rendue')
    pg.evaluate('cgDetect=__det;0')
    pg.evaluate('closeModal()'); s.errors(pg, 'neuf caméra'); ctx.close()

def parcours(s, only):
    P = s.patch
    coll = [entry(1), entry(2), entry(3, grade={'co': 'PSA', 'g': '10', 'cert': '1'}), entry(4), entry(5)]
    ctx, pg = s.page(412, 915, coll=coll)
    T = lambda k, **v: pg.evaluate('([k,v])=>t(k,v)', [k, v])
    if only in (None, 'sansbordure'):
        open_check(s, pg, 'u4'); send(pg, photo(card_img(borderless=True, seed=9)[0], rot=4))
        s.check(T('gc_nb_f') in pg.inner_text('#gcBox'), 'sansbordure: message clair au recto')
        pg.click('[data-gcnbskip]'); send(pg, BACK()); pg.click('[data-gcnext]'); pg.wait_for_selector('.gc-grades')
        txt = pg.inner_text('#gcBox')
        front = pg.inner_text('.gc-face >> nth=0')
        s.check(T('gc_nb_short') in front and not re.search(r'\d+[,.]?\d*/\d', front), f'sansbordure: aucun chiffre au recto ({front!r})')
        s.check(re.search(r'\d+[,.]?\d*/\d', pg.inner_text('.gc-face >> nth=1')) is not None, 'sansbordure: verso mesuré quand même')
        s.check(T('gc_fna', g='PSA 10') in txt and pg.locator('.gc-g.ok').count() == 0, 'sansbordure: notes signalées « recto non mesuré », aucune en vert')
        pg.evaluate('closeModal()')
        open_check(s, pg, 'u4'); send(pg, photo(card_img(borderless=True, seed=9)[0], rot=4)); pg.click('[data-gcmanual]'); pg.wait_for_selector('#gcCv')
        s.check(pg.inner_text('#gcLive').strip() not in ('', '—'), 'sansbordure: placement du recto à la main possible (mesure affichée)')
        pg.evaluate('closeModal()')
    if only in (None, 'galerie'):
        # 6 déc. : photo déjà prise (galerie), à côté de l'appareil photo, au recto et au verso ; même analyse ; fichier illisible → message clair
        def gal(png, name='photo.png', mime='image/png'):
            pg.set_input_files('#gcGal', {'name': name, 'mimeType': mime, 'buffer': png}); after_photo(pg)
        def gal_btn(where):
            b = pg.evaluate("""(()=>{const e=document.querySelector('[data-gcgal]'),g=document.getElementById('gcGal'),c=document.getElementById('gcFile');if(!e||!g||!c)return null;
              const r=e.getBoundingClientRect();return{vis:r.width>=44&&r.height>=36&&r.top>=0&&r.bottom<=innerHeight,galerie:!g.hasAttribute('capture'),camera:c.hasAttribute('capture')}})()""")
            s.check(b and b['vis'] and b['galerie'] and b['camera'], f'galerie: {where} → « Importer une photo » visible, galerie (sans appareil photo imposé) à côté de l\'appareil photo ({b})')
        open_check(s, pg, 'u1'); pg.locator('[data-gcgal]').scroll_into_view_if_needed(); gal_btn('recto')
        s.check(pg.inner_text('[data-gcgal]').strip().endswith(T('scan_live_import')), 'galerie: le bouton dit « Importer une photo »')
        gal(FRONT())
        s.check(pg.locator('#gcCv').count() == 1 and pg.locator('[data-gcline]').count() == 4, 'galerie: recto importé → coins, redressé, 4 lignes à ajuster')
        pg.click('[data-gcnext]'); pg.wait_for_selector('[data-gcgal]'); pg.locator('[data-gcgal]').scroll_into_view_if_needed(); gal_btn('verso')
        gal(BACK()); pg.click('[data-gcnext]'); pg.wait_for_selector('.gc-grades')
        s.check(re.search(r'\d+[,.]?\d*/\d', pg.inner_text('.gc-face >> nth=1')) is not None, 'galerie: verso importé → mesuré')
        pg.evaluate('closeModal()')
        open_check(s, pg, 'u1')
        gal(b'pas une image', 'notes.txt', 'text/plain')
        txt = pg.inner_text('.gc-err') if pg.locator('.gc-err').count() else ''
        s.check(T('gc_err_read') in txt, f'galerie: fichier non image → message clair ({txt!r})')
        s.check(pg.locator('[data-gcphoto]').count() == 1 and pg.locator('[data-gcgal]').count() == 1, 'galerie: après l\'erreur, reprendre ou importer une autre photo')
        gal(b'\x00\x00\x00\x18ftypheic' + bytes(64), 'IMG_1.HEIC', 'image/heic')
        txt = pg.inner_text('.gc-err') if pg.locator('.gc-err').count() else ''
        s.check(T('gc_err_heic') in txt, f'galerie: HEIC illisible → message HEIC ({txt!r})')
        pg.evaluate('closeModal()')
        s.errors(pg, 'galerie')
    if only in (None, 'parcours'):
        # carte gradée : pas de bouton
        pg.evaluate("closeModal();openEntry('u3')"); pg.wait_for_selector('[data-edit="u3"]'); pg.click('[data-edit="u3"]'); pg.wait_for_timeout(300)
        s.check(not pg.locator('[data-gcgo]').count() and not pg.locator('.gc-top').count(), 'parcours: carte déjà gradée → pas de « Vérifier pour la gradation »')
        # point d'entrée (6 déc.) : bouton visible dès l'ouverture de la fiche, sans défiler ni déplier quoi que ce soit
        pg.evaluate("closeModal();openEntry('u4')"); pg.wait_for_selector('[data-gcgo="u4"]'); pg.wait_for_timeout(200)
        vis = pg.evaluate("(()=>{const r=document.querySelector('[data-gcgo=\"u4\"]').getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight&&!document.querySelector('.gc-fold')})()")
        s.check(vis and pg.inner_text('[data-gcgo="u4"]').strip().endswith(T('gc_go')), 'parcours: fiche → « Vérifier pour la gradation » visible en haut, hors des options repliées')
        open_check(s, pg, 'u1')
        s.check(pg.locator('.stip').count() >= 4, 'parcours: consignes en pictogrammes avant la photo du recto')
        # temps 1 : l'outil des 4 coins du scan (coins, zoom −/+, Recentrer, Valider), coins détectés automatiquement
        pg.set_input_files('#gcFile', upload(FRONT())); pg.wait_for_selector('#gcCorners .cg-cv', timeout=60000 if SLOW else 30000)
        tool = pg.evaluate("""[...document.querySelectorAll('#gcCorners [data-cgc]')].map(b=>b.textContent).join('|')+'#'+document.querySelectorAll('#gcCorners [data-cgz]').length
          +'#'+!!document.querySelector('#gcCorners [data-cgreset]')+'#'+!!document.querySelector('#gcCorners [data-cgok]')""")
        s.check(tool == '|'.join(T(f'cg_c{i}') for i in range(4)) + '#2#true#true', f'parcours: temps 1 = outil des coins du scan (4 coins, −/+, Recentrer, Valider) ({tool})')
        s.check(T('scan_nocard') not in pg.inner_text('#gcBox'), 'parcours: carte trouvée → pas de « Carte non trouvée »')
        pg.click('[data-cgok]'); pg.wait_for_selector('#gcCv'); auto = pg.evaluate('GC.p.f.C')
        s.check(pg.locator('#gcCv').count() == 1 and pg.locator('[data-gcline]').count() == 4, 'parcours: coins validés → recto redressé, 4 lignes à ajuster (cadre intérieur)')
        s.check([pg.inner_text(f'[data-gcline="{k}"]') for k in ('il', 'ir', 'it', 'ib')] == [T('gc_ln_' + k) for k in ('il', 'ir', 'it', 'ib')],
                'parcours: boutons Gauche / Droite / Haut / Bas')
        live0 = pg.inner_text('#gcLive')
        s.check(pg.locator('#gcLive b.gc-ok').count() == 2, f'parcours: ratios en direct en vert (52/48, compatible PSA 10) ({live0!r})')
        # au doigt : on tire la bordure gauche vers la droite
        box = pg.locator('#gcCv').bounding_box(); L = pg.evaluate('GC.f.L'); sc = box['width'] / pg.evaluate('GC_W')
        x0 = box['x'] + L['il'] * sc; y0 = box['y'] + box['height'] / 2
        pg.mouse.move(x0, y0); pg.mouse.down(); pg.mouse.move(x0 + 8, y0, steps=4)
        s.check(pg.is_visible('#gcLoupe'), 'parcours: une loupe s’affiche pendant le déplacement')
        pg.mouse.up()
        s.check(pg.evaluate('GC.f.L.il') > L['il'] + 4 and pg.inner_text('#gcLive') != live0, 'parcours: ligne déplacée au doigt, mesure mise à jour')
        pg.click('[data-gcreset]')
        s.check(abs(pg.evaluate('GC.f.L.il') - L['il']) < 0.01, 'parcours: « Réinitialiser » remet la ligne détectée')
        pg.click('[data-gcline="ir"]'); pg.focus('#gcCv'); v = pg.evaluate('GC.f.L.ir'); pg.keyboard.press('ArrowLeft'); pg.keyboard.press('Shift+ArrowLeft')
        s.check(abs(pg.evaluate('GC.f.L.ir') - (v - 11)) < 0.01, 'parcours: au clavier, flèche = 1 px, Maj + flèche = 10 px')
        v = pg.evaluate('GC.f.L.ir'); pg.click('[data-gcstep="1"]'); pg.click('[data-gcstep="1"]'); pg.click('[data-gcstep="-1"]')
        s.check(abs(pg.evaluate('GC.f.L.ir') - (v + 1)) < 0.01 and pg.is_visible('#gcLoupe'), 'parcours: −/+ déplacent la ligne choisie d’un pixel (loupe affichée)')
        # tirée loin : rouge (au-delà de 60/40)
        pg.evaluate("GC.f.L.il=GC_W*0.11;"); pg.click('[data-gcstep="1"]')
        s.check(pg.locator('#gcLive b.gc-ko').count() >= 1, f'parcours: ratio au-delà de la limite PSA 10 → en rouge ({pg.inner_text("#gcLive")!r})')
        # « Retour aux coins » : l'outil des coins revient avec les coins validés, puis on revient aux lignes
        pg.click('[data-gccorners]'); pg.wait_for_selector('#gcCorners .cg-cv')
        s.check(pg.evaluate('GC.p.f.C') == auto, 'parcours: « Retour aux coins » → outil des coins, coins validés repris')
        pg.click('[data-cgok]'); pg.wait_for_selector('#gcCv')
        s.check(pg.locator('[data-gcline]').count() == 4, 'parcours: coins revalidés → lignes de nouveau')
        pg.click('[data-gcreset]')
        s.check(abs(pg.evaluate('GC.f.L.il') - L['il']) < 0.01, 'parcours: « Réinitialiser » remet la détection automatique')
        pg.evaluate("GC.f.L.il+=7;"); pg.click('[data-gcstep="1"]'); pg.click('[data-gcstep="-1"]')   # ratios ajustés à la main : ceux du résultat
        live_f = pg.inner_text('#gcLive').replace('✓', '').replace('≈', '').replace('✗', '').split()
        pg.click('[data-gcnext]')
        s.check(pg.locator('[data-gcskip]').count() == 1, 'parcours: verso proposé, passable')
        send(pg, BACK(white='bl')); pg.click('[data-gcnext]'); pg.wait_for_selector('.gc-grades')
        txt = pg.inner_text('#gcBox')
        res_f = pg.inner_text('.gc-face >> nth=0 >> .gc-fh span').split()
        s.check(live_f == res_f, f'parcours: ratios en direct = ratios du résultat ({live_f} / {res_f})')
        top = pg.evaluate("(()=>{const r=document.querySelector('.gc-steps').getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight})()")
        s.check(top, 'parcours: le résultat s’affiche depuis le haut (étapes et ratios visibles, pas déjà défilé)')
        s.check(T('gc_max') in txt and 'PSA 10' in txt and T('gc_approx') in txt, 'parcours: résultat avec note maximale et mention ± 1 point')
        s.check(pg.locator('.gc-face').count() == 2 and pg.locator('.gc-bar').count() == 2, 'parcours: ratios et barre pour le recto et le verso')
        s.check(T('gc_white_ko', z=T('gc_z_bl')) in txt and pg.locator('.gc-z.hit').count() >= 1, 'parcours: blanchiment probable au coin bas gauche, zone entourée')
        s.check(pg.locator('.gc-z').count() == 16, 'parcours: 4 coins + 4 bords en gros plan, recto et verso')
        pg.click('.gc-elite summary')
        s.check(pg.is_visible('.gc-elite li') and T('gc_bgs_black') in pg.inner_text('.gc-elite'), 'parcours: bloc « Cibles exigeantes » (Pristine, Gold, Black Label)')
        for i in range(4): pg.check(f'[data-gcchk="{i}"]')
        pg.click('[data-gcsave]'); pg.wait_for_selector('.sh', timeout=15000)
        g = pg.evaluate("collection.find(e=>e.uid==='u1').gc")
        s.check(g and g['f'] and g['b'] and g['edges']['b'] == ['bl'] and g['chk'] == [True] * 4 and g['st'] == 'check' and re.match(r'\d{4}-', g['d']),
                f'parcours: mesures enregistrées avec la date ; blanchiment → « À vérifier » ({g})')
        s.check(pg.evaluate('GC') is None, 'parcours: photos oubliées après l’enregistrement')
        # même carte, verso propre → candidate
        open_check(s, pg, 'u1'); send(pg, FRONT()); pg.click('[data-gcnext]'); send(pg, BACK()); pg.click('[data-gcnext]'); pg.wait_for_selector('.gc-grades')
        s.check(all(pg.is_checked(f'[data-gcchk="{i}"]') for i in range(4)), 'parcours: la liste cochée est reprise à la vérification suivante')
        pg.click('[data-gcsave]'); pg.wait_for_selector('.sh', timeout=15000)
        s.check(pg.evaluate("collection.find(e=>e.uid==='u1').gc.st") == 'cand', 'parcours: verso propre, liste cochée → « Candidate »')
        # fiche d'une carte vérifiée : résumé en une ligne (pastille, note permise, date) et « Refaire la vérification »
        pg.wait_for_selector('[data-gcgo="u1"]'); top = pg.inner_text('.gc-top')
        s.check(T('gc_badge_cand') in top and T('gc_sum', g='PSA 10') in top and T('gc_redo') in top and T('gc_go') not in top,
                f'parcours: carte vérifiée → résumé (pastille, « {T("gc_sum", g="PSA 10")} », date) et « Refaire la vérification » ({top!r})')
        # verso passé → question → enregistrer quand même → à vérifier + rappel
        open_check(s, pg, 'u2'); send(pg, FRONT()); pg.click('[data-gcnext]'); pg.click('[data-gcskip]'); pg.wait_for_selector('.gc-grades')
        s.check(T('gc_remind_b') in pg.inner_text('#gcBox') and T('gc_need_b') in pg.inner_text('#gcBox'), 'parcours: verso passé → rappel et pas de note')
        pg.click('[data-gcsave]'); pg.wait_for_timeout(200)
        s.check(T('gc_noback_q') in pg.inner_text('#gcBox'), 'parcours: verso redemandé à l’enregistrement')
        pg.click('[data-gcforce]'); pg.wait_for_selector('.sh', timeout=15000)
        s.check(pg.evaluate("collection.find(e=>e.uid==='u2').gc.st") == 'check', 'parcours: sans verso → « À vérifier »')
        # fermeture sans enregistrer : photos oubliées, rien d'enregistré
        open_check(s, pg, 'u4'); send(pg, FRONT()); pg.evaluate('closeModal()'); pg.wait_for_timeout(200)
        s.check(pg.evaluate('GC') is None and pg.evaluate("!collection.find(e=>e.uid==='u4').gc"), 'parcours: fermée sans enregistrer → photos oubliées, rien gardé')
        # pastilles et filtre
        pg.evaluate("closeModal();location.hash='#collection'"); pg.wait_for_timeout(500)
        s.check(pg.locator('[data-uid="u1"] .gcbadge.cand').count() == 1 and pg.locator('[data-uid="u2"] .gcbadge.check').count() == 1
                and pg.locator('[data-uid="u3"] .gcbadge').count() == 0 and pg.locator('[data-uid="u4"] .gcbadge').count() == 0,
                'parcours: pastilles « Candidate » / « À vérifier », rien si jamais vérifiée')
        s.check(pg.get_attribute('[data-uid="u1"] .gcbadge', 'aria-label') == T('gc_st_cand'), 'parcours: pastille nommée pour les lecteurs d’écran')
        ids = lambda: pg.evaluate("[...document.querySelectorAll('#cgrid [data-uid]')].map(e=>e.dataset.uid)")
        vis = pg.evaluate("(()=>{const r=document.querySelector('.cf-gc')?.getBoundingClientRect();return !!r&&r.height>0&&!document.querySelector('#cfPanel .cf-gc')})()")
        s.check(vis and pg.locator('[data-cgf]').count() == 4, 'parcours: filtre « Gradation » mis en avant (pastilles visibles, hors du panneau replié)')
        s.check(T('gc_badge_cand') in pg.inner_text('[data-uid="u1"] .gcbadge'), 'parcours: pastille lisible sur la vignette (« Candidate » écrit)')
        pg.click('[data-cgf="cand"]'); pg.wait_for_timeout(300)
        s.check(ids() == ['u1'], 'parcours: filtre « candidates »')
        pg.click('[data-cgf="check"]'); pg.wait_for_timeout(300)
        s.check(ids() == ['u2'], 'parcours: filtre « à vérifier »')
        pg.click('[data-cgf="none"]'); pg.wait_for_timeout(300)
        s.check(sorted(ids()) == ['u4', 'u5'], f'parcours: filtre « pas vérifiées » (sans les cartes gradées) ({ids()})')
        pg.click('[data-cgf=""]'); pg.evaluate("settings.hidePrices=true;saveSettings();render()"); pg.wait_for_timeout(400)
        s.check(pg.locator('.gcbadge').count() == 2, 'parcours: pastilles visibles en Mode Safe')
        pg.evaluate("settings.hidePrices=false;saveSettings();render()")
        # photo sans carte (fond uni) : « Carte non trouvée sur la photo : place ses 4 coins. », rectangle par défaut, pas de plantage
        open_check(s, pg, 'u5'); send(pg, empty_photo(), corners=False)
        dflt = pg.evaluate('(()=>{const P=GC.p.f;return JSON.stringify(P.C)===JSON.stringify(cgDefault(P.o.w,P.o.h))})()')
        s.check(pg.locator('#gcCorners .cg-cv').count() == 1 and T('scan_nocard') in pg.inner_text('#gcBox') and dflt,
                'vide: dans l\'app → outil des coins, « Carte non trouvée sur la photo : place ses 4 coins. », rectangle par défaut')
        pg.click('[data-cgok]'); pg.wait_for_timeout(400)
        s.check(pg.locator('#gcBox').count() == 1, 'vide: coins validés sur le fond uni → pas de plantage (raison affichée ou lignes)')
        # photo de biais : alerte, « Reprendre », puis « Continuer quand même » → face marquée, jamais « Candidate »
        pg.evaluate('closeModal()'); open_check(s, pg, 'u5'); skewed = photo(card_img(52, 50, seed=13)[0], persp=0.3, rot=2, seed=13)
        send(pg, skewed, skew='stop')
        s.check(pg.locator('[data-gcskewgo]').count() == 1 and T('gc_skew_q') in pg.inner_text('#gcBox'), 'parcours: photo trop de biais → alerte (Reprendre / Continuer quand même)')
        pg.click('[data-gcretake]'); pg.wait_for_selector('[data-gcphoto]')
        s.check(pg.evaluate('!GC.p.f&&GC.step') == 'f', 'parcours: « Reprendre » → nouvelle photo du recto')
        send(pg, skewed, skew='stop'); pg.click('[data-gcskewgo]'); pg.wait_for_selector('#gcCv')
        s.check(T('gc_sk_mark') in pg.inner_text('#gcBox'), 'parcours: « Continuer quand même » → lignes, face signalée « de biais »')
        pg.click('[data-gcnext]'); send(pg, BACK()); pg.click('[data-gcnext]'); pg.wait_for_selector('.gc-grades')
        s.check(T('gc_sk_mark') in pg.inner_text('.gc-face >> nth=0'), 'parcours: résultat → recto signalé « de biais »')
        for i in range(4): pg.check(f'[data-gcchk="{i}"]')
        pg.click('[data-gcsave]'); pg.wait_for_selector('[data-gcgo="u5"]', timeout=15000)
        g5 = pg.evaluate("collection.find(e=>e.uid==='u5').gc")
        s.check(g5['f'].get('sk') is True and 'sk' not in g5['b'] and g5['st'] == 'check', f'parcours: face de biais enregistrée (sk), jamais « Candidate » ({g5})')
        s.check(T('gc_sk_short') in pg.inner_text('.gc-top'), 'parcours: résumé de la fiche → « photo de biais »')
        # juste après l'ajout d'une carte par scan : « Vérifier son centrage ? » (Oui / Plus tard), « Ne plus proposer », réglage
        def scan_add(card):
            pg.evaluate("c=>{closeModal();openCard('fr',c);scanPickAt=Date.now()}", card)   # la fenêtre du scan vient de se fermer
            pg.wait_for_selector('#shCta', timeout=15000); pg.wait_for_timeout(150); pg.click('#shCta'); pg.wait_for_timeout(300)
            if pg.locator('#shAdd').count(): pg.click('#shCta'); pg.wait_for_timeout(300)   # carte déjà possédée : le 1er appui ouvre le formulaire
            return pg.locator('.gc-ask').count() == 1
        def plain_add(card):
            pg.evaluate("c=>{closeModal();scanPickAt=0;openCard('fr',c)}", card); pg.wait_for_selector('#shCta', timeout=15000); pg.wait_for_timeout(150)
            pg.click('#shCta'); pg.wait_for_timeout(300); return pg.locator('.gc-ask').count() == 1
        pg.evaluate("LS.set('pf_gc_later',0)")
        s.check(not plain_add('sv08-107'), 'entree: carte ajoutée sans scan → pas de proposition')
        s.check(scan_add('sv09-108'), 'entree: carte ajoutée après un scan → « Vérifier son centrage ? »')
        ask = pg.inner_text('.gc-ask')
        s.check(T('gc_ask_t') in ask and T('gc_ask_yes') in ask and T('gc_ask_later') in ask and T('gc_ask_never') in ask, f'entree: Oui / Plus tard / Ne plus proposer ({ask!r})')
        uid = pg.evaluate("collection.find(e=>e.cardId==='sv09-108').uid")
        pg.click('[data-gcyes]'); pg.wait_for_selector('#gcBox')
        s.check(pg.evaluate('GC&&GC.uid') == uid, 'entree: « Oui » → vérification de la carte ajoutée')
        for i in range(3): s.check(scan_add('sv09-108'), f'entree: « Plus tard » n°{i + 1} → proposée'); pg.click('[data-gclater]')
        s.check(not scan_add('sv09-108'), 'entree: après 3 « Plus tard » de suite → plus proposée')
        pg.evaluate("closeModal();location.hash='#data'"); pg.wait_for_selector('#sGcAsk')
        s.check(pg.get_attribute('#sGcAskSw', 'aria-checked') in ('true', None), 'entree: réglage « Proposer de vérifier le centrage après un scan » dans les Réglages')
        pg.click('#sGcAsk'); pg.click('#sGcAsk')
        s.check(scan_add('sv09-108'), 'entree: réglage réactivé → proposée de nouveau')
        pg.click('[data-gcnever]'); pg.wait_for_timeout(200)
        s.check(pg.evaluate('settings.gcAsk') is False and not scan_add('sv09-108'), 'entree: « Ne plus proposer » → réglage coupé, plus proposée')
        s.errors(pg, 'parcours')
    ctx.close()

def donnees(s):
    ctx, pg = s.page(1280, 800, coll=[entry(1)])
    trap = {'d': '2026-12-01', 'f': {'lr': 1e9, 'tb': '<img src=x>', '__proto__': {'x': 1}}, 'b': {'lr': 612, 'tb': 540, 'zz': 1},
            'edges': {'b': ['bl', '<b>', 'bl', 7], 'x': 1}, 'chk': [True, 'yes', 1, True, True], 'nb': 'oui', 'st': 'cand', 'evil': '<script>'}
    r = pg.evaluate('g=>cleanEntry({uid:"z1",cardId:"sv01-001",name:"x",gc:g}).gc', trap)
    s.check(r == {'d': '2026-12-01', 'f': None, 'b': {'lr': 612, 'tb': 540}, 'edges': {'b': ['bl']}, 'chk': [True, False, False, True], 'nb': False, 'st': 'check'},
            f'donnees: gc piégé nettoyé (bornes, types, clés connues, statut recalculé) ({r})')
    s.check(pg.evaluate('g=>cleanEntry({uid:"z1",cardId:"sv01-001",name:"x",gc:g}).gc', {'d': '<x>', 'b': {'lr': 600, 'tb': 600}}) is None, 'donnees: gc sans date valide → retiré')
    # 6 déc. : sk (face mesurée de biais) gardé seulement s'il vaut true ; une face de biais n'est jamais « Candidate »
    r = pg.evaluate('g=>cleanEntry({uid:"z1",cardId:"sv01-001",name:"x",gc:g}).gc', {'d': '2026-12-06', 'f': {'lr': 520, 'tb': 505, 'sk': True},
        'b': {'lr': 600, 'tb': 550, 'sk': 'oui'}, 'edges': {'b': []}, 'chk': [True] * 4, 'st': 'cand'})
    s.check(r['f'] == {'lr': 520, 'tb': 505, 'sk': True} and r['b'] == {'lr': 600, 'tb': 550} and r['st'] == 'check', f'donnees: sk gardé seulement s\'il vaut true, statut « À vérifier » ({r})')
    # 13 déc., étape 8 : blanchiment au recto (edges.f) nettoyé comme le verso, absent s'il n'y en a pas ; il retire « Candidate »
    for ef, want in ((['tr', '<b>', 'tr', 3], ['tr']), ([], None), ('tl', None), (None, None)):
        r = pg.evaluate('g=>cleanEntry({uid:"z1",cardId:"sv01-001",name:"x",gc:g}).gc', {'d': '2026-12-13', 'f': {'lr': 520, 'tb': 505},
            'b': {'lr': 600, 'tb': 550}, 'edges': {'b': [], 'f': ef}, 'chk': [True] * 4})
        s.check(r['edges'] == ({'b': [], 'f': want} if want else {'b': []}) and r['st'] == ('check' if want else 'cand'),
                f'donnees: blanchiment au recto {ef!r} → {want} ({r["edges"]}, {r["st"]})')
    # 13 déc. : marge u (dixièmes de point) gardée seulement si c'est un entier de 1 à 99 (50 jusqu'au 21 déc. : une marge de
    # ± 9,8 d'une photo aux bords courbés était oubliée à l'enregistrement et revenait à ± 1)
    for u, keep in ((8, True), (50, True), (98, True), (99, True), (0, False), (100, False), (2.5, False), ('8', False), (None, False)):
        r = pg.evaluate('g=>cleanEntry({uid:"z1",cardId:"sv01-001",name:"x",gc:g}).gc', {'d': '2026-12-13', 'f': {'lr': 520, 'tb': 505, 'u': u},
            'b': {'lr': 600, 'tb': 550}, 'edges': {'b': []}, 'chk': [True] * 4})
        s.check(r['f'] == ({'lr': 520, 'tb': 505, 'u': u} if keep else {'lr': 520, 'tb': 505}), f'donnees: marge u = {u!r} {"gardée" if keep else "oubliée"} ({r["f"]})')
    good = {'d': '2026-12-01', 'f': {'lr': 520, 'tb': 505}, 'b': {'lr': 600, 'tb': 550}, 'edges': {'b': []}, 'chk': [True] * 4, 'nb': False, 'st': 'cand'}
    pg.evaluate('g=>{collection[0].gc=g;saveCollection()}', good)
    with pg.expect_download() as dl:
        pg.evaluate("location.hash='#data'"); pg.wait_for_timeout(500); pg.evaluate('exportBackup()')
    raw = open(dl.value.path(), encoding='utf-8').read()
    s.check('"gc"' in raw and '"lr":520' in raw.replace(' ', ''), 'donnees: la sauvegarde contient la vérification')
    pg.evaluate('collection.length=0;saveCollection()')
    pg.set_input_files('#imp', {'name': 'sauvegarde.json', 'mimeType': 'application/json', 'buffer': raw.encode()}); pg.wait_for_timeout(1200)
    s.check(pg.evaluate("collection.find(e=>e.uid==='u1')?.gc") == good, 'donnees: restaurée avec la vérification intacte')
    # synchro : la fusion garde la version la plus récente de l'exemplaire, vérification comprise
    m = pg.evaluate("""g=>{const a={...collection[0],upd:1},b={...collection[0],gc:g,upd:2};delete a.gc;
      const r=cleanList(mergeData({collection:[a]},{collection:[b]}).collection);return r.find(e=>e.uid==='u1')?.gc||null}""", good)
    s.check(m == good, f'donnees: la fusion de la synchro garde la vérification la plus récente ({m})')
    s.errors(pg, 'donnees'); ctx.close()

# textes conditionnels de la vérification : chacun doit apparaître au moins une fois dans les écrans ci-dessous
COND = ['scan_nocard', 'gc_skew_q', 'gc_sk_mark', 'gc_dist', 'gc_ccc', 'gc_dist_pf', 'gc_wish_go', 'gc_wish_intro', 'gc_ind', 'gc_ind_d', 'gc_pf_f', 'gc_pf_b', 'gc_imp_f', 'gc_imp_b', 'gc_reimp',
        'gc_seller_t', 'gc_seller_1', 'gc_seller_2', 'gc_seller_3', 'gc_seller_4', 'gc_copy', 'gc_cmp_pred', 'gc_cmp_noscale', 'gc_cmp_got', 'gc_cmp_add', 'gc_cmp_d0', 'gc_cmp_up', 'gc_cmp_dn',
        'gc_cmp_avg', 'gc_cmp_s_up', 'gc_cmp_s_dn', 'gc_cmp_s_0', 'gc_cmp_few', 'gc_white_ok_f', 'gc_white_nv', 'gc_2nd', 'gc_2nd_d', 'gc_2nd_tip', 'gc_2nd_done', 'gc_2nd_unstable',
        'gc_sk_short', 'gc_sum', 'gc_sum_need_b', 'gc_live_leg', 'gc_nb_f', 'gc_nb_b', 'gc_need_b', 'gc_by_f', 'gc_by_b', 'gc_by_fb', 'gc_lim',
        'gc_below', 'gc_fna', 'gc_bgs_sub', 'gc_white_ok', 'gc_white_ko',
        'gc_white_na', 'gc_ex', 'gc_nex', 'gc_yes', 'gc_miss', 'gc_na', 'gc_unk', 'gc_remind_b', 'gc_noback_q', 'gc_err_blur', 'gc_err_glare', 'gc_err_cut', 'gc_err_small',
        'gc_err_read', 'gc_err_heic', 'gc_err_etui', 'gc_err_recule', 'gc_checked_on', 'gc_badge_cand', 'gc_badge_check', 'gc_not_measured', 'gc_nb_short', 'gc_intro', 'gc_redo', 'gc_border_d', 'gc_hand_mark',
        'gc_found', 'gc_found_d', 'gc_key_edge', 'gc_key_frame', 'gc_fix', 'gc_why_neo', 'gc_dl', 'gc_dl_busy', 'gc_nb_lines']
OVER = """()=>{const m=document.querySelector('.modal')||document.body,R=m.getBoundingClientRect(),bad=[];
  const ov=document.getElementById('ov');if(ov&&ov.scrollWidth>ov.clientWidth+1)bad.push('fenêtre qui défile de côté');
  if(m.scrollWidth>m.clientWidth+1)bad.push('fenêtre plus large que l’écran');
  for(const e of m.querySelectorAll('*')){if(!e.offsetParent&&getComputedStyle(e).position!=='fixed')continue;const r=e.getBoundingClientRect();if(!r.width)continue;
    if(r.right>R.right+1||r.left<R.left-1)bad.push((e.className||e.tagName)+' sort de la fenêtre');
    const cs=getComputedStyle(e),longTxt=cs.textOverflow==='ellipsis'&&e.textContent.trim().length>24;   // long nom en colonne étroite : points de suspension voulus
    if(e.children.length===0&&e.scrollWidth>e.clientWidth+1&&cs.overflow!=='visible'&&e.tagName!=='CANVAS'&&!longTxt)bad.push((e.className||e.tagName)+' texte coupé')}
  return [...new Set(bad)].slice(0,6)}"""
TOUCH = """()=>[...document.querySelectorAll('#gcBox button,#gcBox input,#gcBox summary,#gcBox select')].filter(e=>{const r=e.getBoundingClientRect();
  return r.width&&(r.width<24||r.height<24)&&!(e.type==='file')}).map(e=>(e.textContent||e.type).trim().slice(0,30)).slice(0,5)"""
NAMES = """()=>[...document.querySelectorAll('#gcBox button,#gcBox input:not([type=file]),#gcBox canvas[tabindex],.gcbadge')].filter(e=>{
  const n=(e.getAttribute('aria-label')||e.textContent||e.closest('label')?.textContent||'').trim();return !n}).map(e=>e.outerHTML.slice(0,60)).slice(0,5)"""
def ecrans(s):
    long = 'Dracaufeu-ex Illustration Spéciale Ultra Rare Méga Évolution' * 2
    shown = set()
    combos = [(320, 640, 'dark', 'fr', False), (320, 640, 'light', 'en', False), (412, 915, 'dark', 'en', False), (412, 915, 'light', 'fr', True),
              (1366, 800, 'dark', 'fr', False), (1366, 800, 'light', 'en', True)]
    fpng, bpng = FRONT(), BACK(white='tr')
    for vw, vh, theme, lang, safe in combos:
        where = f'ecrans {vw} {theme} {lang}{" safe" if safe else ""}'
        coll = [entry(1, name=long, setName=long), entry(2, gc={'d': '2026-12-01', 'f': {'lr': 520, 'tb': 505}, 'b': {'lr': 600, 'tb': 550}, 'edges': {'b': []},
                'chk': [True] * 4, 'nb': False, 'st': 'cand'}), entry(3, gc={'d': '2026-11-30', 'f': None, 'b': None, 'edges': {'b': []}, 'chk': [False] * 4, 'nb': True}),
                entry(4, gc={'d': '2026-12-06', 'f': {'lr': 560, 'tb': 505, 'sk': True}, 'b': {'lr': 600, 'tb': 550}, 'edges': {'b': []}, 'chk': [True] * 4, 'nb': False}),
                entry(5, grade={'co': 'BGS', 'g': '9.5', 'cert': ''}, gc=GMEAS(520)), entry(6, grade={'co': 'PSA', 'g': '9', 'cert': '', 'cs': '9'}, gc=GMEAS(580)),
                entry(7, grade={'co': 'Collect Aura', 'g': '10', 'cert': '', 'cs': '9.5'}, gc=GMEAS(520)), entry(8, grade={'co': 'CGC', 'g': '10', 'cert': '', 'cs': '10'}, gc=GMEAS(520)),
                entry(9, name=long, status='wish'), entry(10, status='wish', gc={**GMEAS(520), 'p': True})]
        ctx, pg = s.page(vw, vh, coll=coll, settings={'lang': lang, 'theme': theme, 'hidePrices': safe})
        texts = []
        def look(label):
            pg.wait_for_timeout(250)
            txt = pg.inner_text('.modal') if pg.locator('.modal').count() else pg.inner_text('#main'); texts.append(txt)
            bad = sorted(set(BROKEN.findall(txt)))
            s.check(not bad, f'{where} | {label}: aucun texte cassé {bad}')
            o = pg.evaluate(OVER); s.check(not o, f'{where} | {label}: rien ne déborde {o}')
            tch = pg.evaluate(TOUCH); s.check(not tch, f'{where} | {label}: zones de toucher ≥ 24 px {tch}')
            nm = pg.evaluate(NAMES); s.check(not nm, f'{where} | {label}: chaque bouton et case a un nom {nm}')
        try:
            look('collection (pastilles)')
            # 14 déc., étape 9 : comparaison de la sous-note de centrage (prévision, sous-note, écart, écart moyen et tendance)
            for uid, js in (('u5', ''), ('u6', ''), ('u7', ''), ('u8', ''), ('u5', "u5.grade.cs='10'"), ('u6', "u6.grade.cs='10'"), ('u8', "u5.grade.cs='9.5'")):
                pg.evaluate(f"()=>{{const u5=collection.find(e=>e.uid==='u5'),u6=collection.find(e=>e.uid==='u6');{js}}}")
                pg.evaluate('u=>{closeModal();openEntry(u)}', uid); pg.wait_for_selector('.gc-cmp'); look(f'fiche gradée {uid} {js}')
            # 14 déc., étape 10b : Wishlist, photos du vendeur (fiche, recto avec la liste, verso, résultat indicatif)
            pg.evaluate("u=>{closeModal();openEntry(u)}", 'u10'); pg.wait_for_selector('[data-gcgo="u10"]'); look('fiche wishlist vérifiée')
            pg.evaluate("u=>{closeModal();openEntry(u)}", 'u9'); pg.wait_for_selector('[data-gcgo="u9"]'); look('fiche wishlist')
            pg.click('[data-gcgo="u9"]'); pg.wait_for_selector('#gcBox [data-gcgal]'); look('photos du vendeur : recto')
            pg.evaluate("GC.step='b';gcDraw()"); look('photos du vendeur : verso'); pg.evaluate("GC.step='r';gcDraw()"); look('photos du vendeur : résultat vide')
            pg.evaluate("GC.step='b';gcDraw()"); pg.set_input_files('#gcGal', upload(fpng)); pg.wait_for_selector('#gcCorners .cg-cv'); look('photos du vendeur : coins'); after_photo(pg); pg.evaluate("GC.b.dist=true;gcDraw()"); look('photos du vendeur : bords courbés (lignes)')
            for uid in ('u2', 'u3', 'u4', 'u1'):
                pg.evaluate('u=>{closeModal();openEntry(u)}', uid); pg.wait_for_selector(f'[data-gcgo="{uid}"]'); look(f'fiche {uid}')
            pg.click('[data-gcgo]'); pg.wait_for_selector('#gcBox'); look('recto (consignes)')
            # temps 1 : carte trouvée, puis photo sans carte (fond uni) → « Carte non trouvée », rectangle par défaut
            pg.evaluate("GC.busy=true;gcDraw()"); look('téléchargement'); pg.evaluate("GC.busy=false;gcDraw()")
            pg.set_input_files('#gcFile', upload(fpng)); pg.wait_for_selector('#gcCorners .cg-cv'); look('coins (carte trouvée)')
            neo_on(pg); pg.click('[data-gcretake]'); pg.set_input_files('#gcFile', upload(neo_shot(pg, 55, 50))); pg.wait_for_selector('#gcFd')
            pg.evaluate("GC.f.why=[{k:'neo'}];GC.f.sk=true;gcDraw()"); look('nouveau moteur : carte trouvée'); pg.evaluate("NEO.err='autre'")
            pg.click('[data-gcretake]'); send(pg, photo(card_img()[0], size=0.0001), corners=False); look('coins (carte non trouvée)')
            pg.click('[data-gcretake]'); send(pg, photo(card_img(55, 50, seed=5)[0], persp=0.3, seed=5), skew='stop'); look('photo de biais')
            pg.click('[data-gcskewgo]'); pg.wait_for_selector('#gcCv'); look('lignes (face de biais)')
            pg.evaluate("GC.step='f';GC.err=null;gcDraw()")
            for lab, png in (('floue', photo(card_img()[0], blur=7)), ('reflet', photo(card_img(glare=True)[0])), ('coupée', photo(card_img()[0], shift=(0.3, 0))),
                             ('petite', photo(card_img()[0], size=0.3)), ('dans un étui', cs.photo(card_img()[0], bg='sombre', toploader=True, size=0.7)[0]),
                             ('trop près du bord', photo(card_img()[0], size=0.975))):
                send(pg, png); look(f'photo {lab}')
            pg.set_input_files('#gcFile', {'name': 'x.png', 'mimeType': 'image/png', 'buffer': b'pas une image'}); pg.wait_for_selector('.gc-err'); look('photo illisible')
            pg.set_input_files('#gcGal', {'name': 'IMG_1.HEIC', 'mimeType': 'image/heic', 'buffer': b'\x00\x00\x00\x18ftypheic' + bytes(64)})
            pg.wait_for_function("document.querySelector('.gc-err')?.textContent.includes('HEIC')"); look('photo HEIC (galerie)')
            send(pg, photo(card_img(borderless=True, seed=9)[0])); look('recto sans bordure')
            pg.evaluate("GC.f.manual=true;gcDraw()"); look('recto sans bordure, lignes à placer'); pg.evaluate("GC.f.manual=false;gcDraw()")
            pg.click('[data-gcnbskip]'); pg.click('[data-gcskip]'); pg.wait_for_selector('.gc-grades'); look('résultat sans recto ni verso')
            pg.click('[data-gcsave]'); look('verso redemandé')
            pg.click('[data-gcgob]'); send(pg, bpng); look('verso (lignes)')
            pg.click('[data-gcnext]'); pg.wait_for_selector('.gc-grades'); pg.wait_for_timeout(150)   # « Continuer » tout en bas (petit écran : fenêtre défilée)
            top = pg.evaluate("(()=>{const r=document.querySelector('.gc-steps').getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight})()")
            s.check(top, f'{where} | résultat: affiché depuis le haut (étapes et ratios visibles)')
            pg.evaluate("GC.step='ba';gcDraw()")
            # verso sans bordure reconnue → lignes à la main
            pg.evaluate("GC.b.nb=true;GC.b.manual=true;gcDraw()"); look('verso sans bordure')
            pg.evaluate("GC.b.nb=false;GC.step='r';gcDraw()"); pg.click('.gc-elite summary'); look('résultat recto sans bordure, verso blanchi')
            pg.evaluate("GC.b.dist=true;GC.step='ba';gcDraw()"); look('verso aux bords courbés (lignes)')
            pg.evaluate("GC.step='r';gcDraw()"); look('résultat, verso aux bords courbés'); pg.evaluate("GC.b.dist=false;gcDraw()")
            pg.evaluate("GC.step='f';GC.err=null;gcDraw()"); send(pg, fpng); pg.click('[data-gcnext]'); pg.wait_for_selector('.gc-grades')
            for lab, fl, bl in (('recto 58/42 en limite', 0.58, 0.5), ('verso 80/20', 0.5, 0.8), ('recto 70/30 et verso 95/5', 0.7, 0.97), ('tout 50/50', 0.5, 0.5)):
                pg.evaluate("""([a,b])=>{for(const[k,r]of[['f',a],['b',b]]){const L=GC[k].L,s=L.il-L.ol+L.or-L.ir;L.il=L.ol+s*r;L.ir=L.or-s*(1-r);GC[k].show=true}
                  GC.b.white=[];gcDraw();document.querySelector('.gc-elite').open=true}""", [fl, bl]); look(lab)
            # 13 déc., étape 7 : recto en limite → 2ᵉ photo proposée ; mesure instable ; moyenne faite ; consigne de la 2ᵉ photo
            pg.evaluate("""()=>{const L=GC.f.L,s=L.il-L.ol+L.or-L.ir;L.il=L.ol+s*0.57;L.ir=L.or-s*0.43;GC.err2='f';gcDraw()}"""); look('recto en limite, mesure instable')
            pg.evaluate("GC.err2=null;GC.f.avg={lr:565,tb:505,u:0.6};gcDraw()"); look('recto, moyenne de 2 photos'); pg.evaluate("delete GC.f.avg;gcDraw()")
            pg.evaluate("GC.f.hand=true;gcDraw()"); look('lignes placées à la main'); pg.evaluate("GC.f.hand=false;gcDraw()")
            pg.click('[data-gc2nd="f"]'); pg.wait_for_selector('[data-gc2ndno]'); look('2ᵉ photo (consigne)'); pg.click('[data-gc2ndno]'); pg.wait_for_selector('.gc-grades')
            # 13 déc., étape 8 : blanchiment au recto repéré, puis non vérifiable (bordure claire)
            pg.evaluate("GC.f.white=['tl','b'];gcDraw()"); look('blanchiment au recto'); pg.evaluate("GC.f.white=null;gcDraw()"); look('recto non vérifiable')
            s.errors(pg, where)
        except Exception as ex: s.check(False, f'{where}: ' + str(ex).split('\n')[0][:200])
        T = lambda k: pg.evaluate('k=>t(k,{n:k.startsWith("gc_cmp")?"§":2,d:"§",z:"§",g:"§",f:"§",co:"§",e:"§",o:"§",a:"§",s:"§",m:"§"})', k)
        for k in COND:
            parts = [p for p in re.split(r'§|\(s\)', T(k)) if len(p.strip()) > 3]
            if parts and all(any(p in x for x in texts) for p in parts): shown.add(k)
        ctx.close()
    miss = [k for k in COND if k not in shown]
    s.check(not miss, f'ecrans: chaque texte conditionnel affiché au moins une fois (manquent : {miss})')

SABOTAGES = {
    'camera ignoree':    {'js': [("if(!navigator.mediaDevices?.getUserMedia)return inp.click();GC.cam=true;", "return inp.click();GC.cam=true;")], 'only': 'camera'},
    'camera nouvelle fenetre': {'js': [("const m=opt.host?(opt.host.innerHTML=html,opt.host):openModal(html,'sm scanlive');", "const m=openModal(html,'sm scanlive');")], 'only': 'camera'},
    'camera reflet':     {'js': [("if(opt.anyGlare&&!gz&&q&&q.glare>SCAN_GLARE)gz='carte'", "")], 'only': 'camera'},
    # Annuler arrête la caméra deux fois (directement, et par le guetteur quand elle disparaît) : chacun suffit, d'où les deux ensemble
    'camera allumee':    {'js': [("const cancel=m.querySelector('[data-sclcancel]');if(cancel)cancel.onclick=()=>{stop();", "const cancel=m.querySelector('[data-sclcancel]');if(cancel)cancel.onclick=()=>{"),
                                 ("{childList:true,subtree:!!opt.host}", "{childList:true}")], 'only': 'camera'},
    'galerie absente':   {'js': [("}<button type=\"button\" class=\"btn\" data-gcgal>", "}<button type=\"button\" class=\"btn\" style=\"display:none\" data-gcgal>")], 'only': 'galerie'},
    # (14 déc.) l'étape des photos du vendeur a aussi une entrée gcGal : le sabotage vise celle de la vérification en main
    'galerie camera':    {'js': [('id="gcFile" hidden><input type="file" accept="image/*" id="gcGal" hidden>',
                                  'id="gcFile" hidden><input type="file" accept="image/*" capture="environment" id="gcGal" hidden>')], 'only': 'galerie'},
    'vendeur camera':    {'js': [("${t('gc_busy')}</p>`:`<input type=\"file\" accept=\"image/*\" id=\"gcGal\" hidden>",
                                  "${t('gc_busy')}</p>`:`<input type=\"file\" accept=\"image/*\" capture=\"environment\" id=\"gcGal\" hidden>")], 'only': 'fournie'},
    'galerie muette':    {'js': [("gal.onchange=()=>{const fl=gal.files?.[0];if(fl)gcPhoto(GC.step,fl)}", "gal.onchange=()=>{}")], 'only': 'galerie'},
    'galerie heic':      {'js': [("r={err:/hei[cf]/i.test(", "r={err:0&&/hei[cf]/i.test(")], 'only': 'galerie'},
    'bois introuvable':  {'js': [("    if(f.err==='cut')f={corners:cgRefineEdges(o,d.corners)||d.corners}}else d=null}", "    }else d=null}")], 'only': 'bois'},
    'rebord':            {'js': [('function cgRim(o,C){', 'function cgRim(o,C){return false;')], 'only': 'etuis'},
    'rebord-plastique':  {'js': [('if(inn-out>60||inn-out<-10)continue;', '')], 'only': 'etuis'},
    'rebord-largeur':    {'js': [('b<=Math.min(N-1,a+Math.ceil(2.2*mm/st));b++){if(-g(b)<30)', 'b<=Math.min(N-1,a+Math.ceil(5*mm/st));b++){if(-g(b)<30)')], 'only': 'etuis'},
    'rebord-constant':   {'js': [('  return Math.max(...ws)<=1.8*Math.min(...ws);', '  return true;')], 'only': 'etuis'},
    'bord-photo':        {'js': [('const GC_EDGE=0.02;', 'const GC_EDGE=0;')], 'only': 'etuis'},
    'bord-photo-large':  {'js': [('const GC_EDGE=0.02;', 'const GC_EDGE=0.04;')], 'only': 'mesure'},
    'interieur':         {'js': [('  if(!d?.cands)return false;const A=cgArea(outer);', '  return false;const A=cgArea(outer);')], 'only': 'etuis'},
    'interieur-6388':    {'js': [('&&Math.abs(cgRatioOf(Q)-63/88)<0.02})}', '})}')], 'only': 'etuis'},
    'etui mesuré':       {'js': [("if(d.etui==='colore')return{err:'etui',C:d.corners};", "")], 'only': 'bois'},
    'etui partout':      {'js': [("if(d.etui==='colore')return{err:'etui',C:d.corners};", "if(d.etui)return{err:'etui'};")], 'only': 'mesure'},
    'impasse coins':     {'js': [("if(r.err){GC.err=r.err;if(o)GC.raw=", "if(r.err){GC.err=r.err;if(0)GC.raw=")], 'only': 'impasse'},
    'impasse recto':     {'js': [("const skip=f==='f'&&GC.second!==f?", "const skip=0?")], 'only': 'impasse'},
    'impasse message':   {'js': [("const gcErrK=err=>GC.mode==='photo'&&", "const gcErrK=err=>0&&")], 'only': 'impasse'},
    'impasse marge':     {'js': [("  if(P.etui)F.etui=true;", "  if(P.etui){F.etui=true;F.u+=1}")], 'only': 'impasse'},
    'impasse étui muet': {'js': [("GC.p[R.step]={o:R.o,C:R.C||cgDefault(R.o.w,R.o.h),nocard:!R.C,etui:R.err==='etui'}", "GC.p[R.step]={o:R.o,C:R.C||cgDefault(R.o.w,R.o.h),nocard:!R.C}")], 'only': 'impasse'},
    'précision perdue':  {'js': [('return{lr:Math.round(Math.max(l,r)/(l+r)*1000)', 'return{lr:Math.round(Math.max(l,r)/(l+r)*1012)')], 'only': 'precision'},
    'ratio faux':        {'js': [('return{lr:Math.round(Math.max(l,r)/(l+r)*1000)', 'return{lr:Math.round(Math.max(l,r)/(l+r)*1040)')], 'only': 'mesure'},
    'bords grossiers':   {'js': [('  C=cgOrder(cgRefine(o,C,bg,S,thr)||C);', '  C=cgOrder(C);')], 'only': 'mesure'},
    'gold trop strict':  {'js': [("{k:'bgs_gold',f:55,b:60}", "{k:'bgs_gold',f:50,b:55}")], 'only': 'bareme'},
    'spéciale sans marge': {'js': [("gcFaceState(v,thr,u)!=='ko'?'yes'", "v<=thr?'yes'")], 'only': 'bareme'},
    'verso ignoré':      {'js': [('const sf=fv==null?\'na\':gcFaceState(fv,gr.f,fu),sb=gcFaceState(bv,gr.b,bu);', "const sf=fv==null?'na':gcFaceState(fv,gr.f,fu),sb='ok';")], 'only': 'faces'},
    'pas de limite':     {'js': [("return v+u<=a?'ok':v-u>Math.max(a,b)?'ko':'lim';", "return v<=b?'ok':'ko';")], 'only': 'faces'},
    'fourchette ignorée': {'js': [("return v+u<=a?'ok':v-u>Math.max(a,b)?'ko':'lim';", "return v<=a?'ok':v-u>Math.max(a,b)?'ko':'lim';")], 'only': 'precision'},
    'courbure ignorée':  {'js': [('const GC_DIST={curve:1.0,', 'const GC_DIST={curve:99,')], 'only': 'precision'},
    'bord non mesuré':   {'js': [('k:0.5,outer:true}', 'k:0.5,outer:false}')], 'only': 'precision'},
    'conseil muet':      {'js': [("${m&&GC[k]?.dist?`<p class=\"small gc-warn\">⚠ ${t(gcDistK())}</p>`:''}", '')], 'only': 'precision'},
    'conseil en main':   {'js': [("const gcDistK=()=>GC?.mode==='photo'?'gc_dist_pf':'gc_dist';", "const gcDistK=()=>'gc_dist';")], 'only': 'ecrans'},
    'photo réduite':     {'js': [('const GC_MAXPX=4000;', 'const GC_MAXPX=2000;')], 'only': 'precision'},
    '2e photo partout':  {'js': [("return st==='lim'?`${bad}", "return st!=='na'?`${bad}")], 'only': 'deuxieme'},
    'côtés non remis':   {'js': [("b=sh(B.L).map(x=>100-x)", "b=sh(B.L)")], 'only': 'deuxieme'},
    'instable accepté':  {'js': [("  if(!(d<=uA+uB))return null;\n", "")], 'only': 'deuxieme'},
    'sens perdu':        {'js': [("s:[Math.round(l/(l+r)*1000),Math.round(tp/(tp+bt)*1000)]", "s:[Math.round(Math.max(l,r)/(l+r)*1000),Math.round(Math.max(tp,bt)/(tp+bt)*1000)]")], 'only': 'lignes'},
    'sans aimant':       {'js': [("set(drag,gcSnap(F.w,drag,F.L[drag]))", "void 0")], 'only': 'lignes'},
    'aimant sans seuil': {'js': [("return best[1]>=GC_SNAP.min&&best[1]>=GC_SNAP.k*cgMedian(pts.map(x=>x[1]))?best[0]:v;", "return best[0];")], 'only': 'lignes'},
    'marge à la main':   {'js': [("F.show=F.hand=true}", "F.show=true}")], 'only': 'lignes'},
    'vert partout':      {'js': [("r.g===S.grades[0].g?r.st:'lim'", "r.st")], 'only': 'lignes'},
    'verso seul vert':   {'js': [("r.fna?'na':", "")], 'only': 'sansbordure'},
    'verso seul candidat': {'js': [("const okF=fv!=null&&", "const okF=fv==null||")], 'only': 'bareme'},
    'moyenne oubliée':   {'js': [("const m=F.avg?{lr:F.avg.lr,tb:F.avg.tb}:gcRatio(F.L);", "const m=gcRatio(F.L);")], 'only': 'deuxieme'},
    '1re photo perdue':  {'js': [("if(GC.p0)GC.p[f]=GC.p0;", "")], 'only': 'deuxieme'},
    'recto non vérifié': {'js': [("  F.white=r.auto.nb?null:gcWhitening(r.w,r.auto);", "  F.white=f==='b'?(r.auto.nb?null:gcWhitening(r.w,r.auto)):[];")], 'only': 'recto'},
    'bordure claire RAS': {'js': [("  if(Object.values(B).some(b=>lum(b)>GC_WLIGHT))return null;\n", "")], 'only': 'blanchiment'},
    'recto hors statut': {'js': [("const clean=!(g.edges?.b?.length||g.edges?.f?.length)", "const clean=!(g.edges?.b?.length)")], 'only': 'bareme'},
    'recto oublié':      {'js': [("...zf.length?{f:zf}:{}}", "}")], 'only': 'donnees'},
    'écart à l\'envers': {'js': [("Math.round((+cs-gcGn(r.g))*10)/10", "Math.round((gcGn(r.g)-cs)*10)/10")], 'only': 'notes'},
    'sous-note perdue':  {'js': [("...f.gcs.value?{cs:f.gcs.value}:{}", "")], 'only': 'notes'},
    'sous-note sale':    {'js': [("if(/^(10|[1-9](\\.5)?)$/.test(String(e.grade.cs)))", "if(1)")], 'only': 'notes'},
    'moyenne trop tôt':  {'js': [("const GC_CMP_MIN=3;", "const GC_CMP_MIN=2;")], 'only': 'notes'},
    'vendeur refusé':    {'js': [("  if(outer&&opt.photo&&Math.abs(cgRatioOf(outer)-63/88)<GC_PRAT)return", "  if(0)return")], 'only': 'etuis'},
    'vendeur grossier':  {'js': [("return{C:cgRefineEdges(o,outer)||outer};", "return{C:outer};")], 'only': 'etuis'},
    'étui fourni':       {'js': [("const GC_PRAT=0.02;", "const GC_PRAT=0.2;")], 'only': 'etuis'},
    'candidate fournie': {'js': [("  if(g.p)return 'check';", "")], 'only': 'fournie'},
    'fournie en main':   {'js': [("mode:e.status==='wish'?'photo':'main'", "mode:'main'")], 'only': 'fournie'},
    'liste absente':     {'js': [("${f==='f'?`<div class=\"gc-seller\">", "${0?`<div class=\"gc-seller\">")], 'only': 'fournie'},
    'p oublié':          {'js': [("...v.p===true?{p:true}:{}", "")], 'only': 'fournie'},
    'p laxiste':         {'js': [("...v.p===true?{p:true}:{}", "...v.p?{p:true}:{}")], 'only': 'fournie'},
    'ccc absent':        {'js': [("const GC_MEASURE_ONLY=['CCC'];", "const GC_MEASURE_ONLY=[];")], 'only': 'recto'},
    'marge fixe':        {'js': [('return Math.round(10*Math.max(F.min,', 'return 0.5;return Math.round(10*Math.max(F.min,')], 'only': 'precision'},
    'marge oubliée':     {'js': [('...Number.isInteger(x.u)&&x.u>=1&&x.u<=99?{u:x.u}:{}', '...{}')], 'only': 'donnees'},
    'barème PSA faux':   {'js': [("grades:[{g:'10',f:[55,60],b:75}", "grades:[{g:'10',f:[55,60],b:80}")], 'only': 'bareme'},
    'statut laxiste':    {'js': [('return okF&&okB&&clean&&list?\'cand\':\'check\';', "return okF&&okB?'cand':'check';")], 'only': 'bareme'},
    'blanchiment muet':  {'js': [('  return GC_ZONES.filter(z=>cnt[z]&&hit[z]/cnt[z]>0.03);', '  return [];')], 'only': 'blanchiment'},
    'flou accepté':      {'js': [('if(q.sharp<GC_SHARP)return{err:\'blur\',q};', '')], 'only': 'photo'},
    'reflet bord perdu': {'js': [("if(g&&g<=41*GC_SATMAX){for(let c=0;", "if(0){for(let c=0;")], 'only': 'refletbord'},
    'reflet bord muet':  {'js': [("return GC_SIDES.filter(k=>f[k]-lo>GC_GSIDE.min);", "return[];")], 'only': 'refletbord'},
    'reflet bordure blanche': {'js': [("if(GC_SIDES.some(k=>auto?.bc?.[k]&&lum(auto.bc[k].bc)>GC_WLIGHT))return[];", "")], 'only': 'refletbord'},
    'reflet vendeur refusé': {'js': [("if(q.glare>GC_GLARE&&!opt.photo&&", "if(q.glare>GC_GLARE&&")], 'only': 'refletbord'},
    'reflet accepté':    {'js': [("if(q.glare>GC_GLARE&&!opt.photo&&!(opt.hot<=GC_HOT))return{err:'glare',q};", '')], 'only': 'photo'},
    'sans bordure chiffré': {'js': [('const nb=Object.values(s).some(x=>!x);', 'const nb=false;')], 'only': 'sansbordure'},
    'clavier inopérant': {'js': [('ev.preventDefault();set(k,F.L[k]+d);paint()};', 'ev.preventDefault()};')], 'only': 'parcours'},
    'pastille absente':  {'js': [(':!opts.wish&&gcSt(e)?gcBadge(e.gc):\'\'}', ":''}")], 'only': 'parcours'},
    'filtre inopérant':  {'js': [('&&(!cfilter.gc||gcFilterOk(e,cfilter.gc)));', ');')], 'only': 'parcours'},
    'filtre caché':      {'js': [("${kindFilterRow(owned)}${gcFilterRow(owned)}", '${kindFilterRow(owned)}')], 'only': 'parcours'},
    'pas vérifiées':     {'js': [("k==='none'?!e.gc&&!e.grade?.co:", "k==='none'?!e.gc:")], 'only': 'parcours'},
    'bouton replié':     {'js': [('${c.grade?.co?gcGradedBlock(c):gcTopBlock([c])}', '${c.grade?.co?gcGradedBlock(c):\'\'}')], 'only': 'parcours'},
    'résumé absent':     {'js': [("${gcBadge(g,true)} <b>${esc(gcSummary(g))}</b>", "")], 'only': 'parcours'},
    'pas un pixel':      {'js': [("set(GC.sel,F.L[GC.sel]+(+b.dataset.gcstep))", "set(GC.sel,F.L[GC.sel]+5*(+b.dataset.gcstep))")], 'only': 'parcours'},
    'direct différent':  {'js': [("if(F.show)live.innerHTML=gcLiveHtml(gcRatio(F.L),f);", "if(F.show)live.innerHTML=gcLiveHtml(gcRatio({...F.L,il:F.L.il+6}),f);")], 'only': 'parcours'},
    'coins sautés':      {'js': [("GC.p[step]={o,C:r.C,nocard:!!r.nocard};GC.step=step+'c';gcDraw();", "GC.p[step]={o,C:r.C};gcCornersOk(step,r.C);")], 'only': 'parcours'},
    'retour coins':      {'js': [("box.querySelectorAll('[data-gccorners]').forEach(b=>b.onclick=()=>{GC.step=f+'c';gcDraw()});", "")], 'only': 'parcours'},
    'sans couleur':      {'js': [("return `<b class=\"gc-${s}\" title=", "return `<b class=\"gc-x\" title=")], 'only': 'parcours'},
    'résultat défilé':   {'js': [("if(GC.shown!==s){GC.shown=s;const ov=document.getElementById('ov');if(ov)ov.scrollTop=0}", '')], 'only': 'ecrans'},
    'photos gardées':    {'js': [("if(!document.getElementById('gcBox')){GC=null;mo.disconnect()}", "if(!document.getElementById('gcBox')){mo.disconnect()}")], 'only': 'parcours'},
    'gc non nettoyé':    {'js': [('  if(e.gc!=null)e.gc=cleanGc(e.gc);', '')], 'only': 'donnees'},
    'sk laxiste':        {'js': [("...x.sk===true?{sk:true}:{}", "...x.sk?{sk:true}:{}")], 'only': 'donnees'},
    'biais candidate':   {'js': [("if(!g||!g.b||g.f?.sk||g.b.sk)return 'check';", "if(!g||!g.b)return 'check';")], 'only': 'donnees'},
    'homographie coupée': {'js': [("return(u,v)=>{const z=h[6]*u+h[7]*v+1;", "return(u,v)=>{const a=u/W,b=v/H,q=i=>C[0][i]*(1-a)*(1-b)+C[1][i]*a*(1-b)+C[2][i]*a*b+C[3][i]*(1-a)*b;return[q(0),q(1)];const z=1;")], 'only': 'biais'},
    'biais muet':        {'js': [("bad:ang>GC_ANG||side>GC_SIDE}", "bad:false}")], 'only': 'biais'},
    'biais partout':     {'js': [("const GC_ANG=12,GC_SIDE=1.15;", "const GC_ANG=12,GC_SIDE=1.05;")], 'only': 'biais'},
    'petite image':      {'js': [("cgCornerEditor(co,P.o,P.C,C=>gcCornersOk(f,C),{big:true});", "cgCornerEditor(co,P.o,P.C,C=>gcCornersOk(f,C));")], 'only': 'grand'},
    'coin sans zoom':    {'js': [("if(op.big){z=Math.max(z,4);", "if(0){z=Math.max(z,4);")], 'only': 'grand'},
    'image rétrécie':    {'js': [("const cssW=Math.min(inW,", "const cssW=Math.min(box.clientWidth||320,"), ("k=W/(r.width||cssW);return", "k=1/sc;return")], 'only': 'grand'},
    'doigt sur la ligne': {'js': [("best=best||GC.sel;", "if(!best)return;")], 'only': 'grand'},
    'loupe dehors':      {'js': [("loupe.style.left=Math.max(0,Math.min(cssW-S,px*sc-S/2))+'px'", "loupe.style.left=(px*sc-S/2)+'px'")], 'only': 'grand'},
    'pas de défaut':     {'js': [("if(f.err==='cut'&&f.area==null)return{C:cgDefault(o.w,o.h),nocard:true};", "")], 'only': 'vide'},
    'proposition muette': {'js': [("if(!(st.fromScan&&gcAskAfterScan(added.uid,msg)))toast(msg);", "toast(msg);")], 'only': 'parcours'},
    'proposition insistante': {'js': [("(+LS.get('pf_gc_later',0)||0)>=GC_LATER)return false;", "false)return false;")], 'only': 'parcours'},
    'guidage muet':      {'js': [('anyGlare:true,guide:gcGuide,', 'anyGlare:true,')], 'only': 'camera'},
    'guidage désordre':  {'js': [("  if(Math.abs(cx/w-0.5)>GC_GUIDE.ctr", "  if(gcSkew(C).bad)return 'gc_guide_tilt';\n  if(Math.abs(cx/w-0.5)>GC_GUIDE.ctr")], 'only': 'camera'},
    'guidage au scan':   {'js': [('const g=opt.guide&&opt.guide(f.corners,o.w,o.h);', 'const g=gcGuide(f.corners,o.w,o.h);')], 'only': 'camera'},
    'zone verte laxiste': {'js': [('fill:[0.5,0.85],tilt:8}', 'fill:[0.5,0.85],tilt:20}')], 'only': 'zoneverte'},
    'inclinaison fausse': {'js': [('const GC_FOV=66;', 'const GC_FOV=40;')], 'only': 'zoneverte'},
    'zone verte ignorée': {'js': [('if(gcTilt(C,w,h)>GC_GUIDE.tilt||gcSkew(C).bad)', 'if(gcSkew(C).bad)')], 'only': 'zoneverte'},
    'fourchette cachée':  {'js': [(' <span class="gc-pm">${gcPm(gcU(m))}</span>`:extra}', '`:extra}')], 'only': 'camera'},
    'neuf sans vendeur': {'js': [("const gcRefs=(e,f)=>!e||", "const gcRefs=(e,f)=>!e||GC?.mode!=='main'||")], 'only': 'neuf'},
    'neuf blanc imprimé': {'js': [("&&!white(x,y))hot++", ")hot++")], 'only': 'neuf'},
    'neuf dessin absent': {'js': [("find:gcLiveFind(collection.find(x=>x.uid===GC.uid),f),", "")], 'only': 'neuf'},
    'neuf dessin sans placement': {'js': [("const g=gcGuide(C,o.w,o.h);if(g)return g;", "")], 'only': 'neuf'},
    'neuf dessin sans reflet': {'js': [("if(gcHot(o,x.H,R.img)>GC_HOT)return 'gc_live_glare';", "")], 'only': 'neuf'},
    'neuf dessin qui bouge': {'js': [("if(calm<SCAN_SEEK.still||", "if(")], 'only': 'neuf'},
    'neuf dessin mémoire': {'js': [("end:()=>{done=true;if(R)lfFree(R);R=null}", "end:()=>{done=true;R=null}")], 'only': 'neuf'},
    'neuf aperçu sans image': {'js': [("hot:gcLiveHot(collection.find(x=>x.uid===GC.uid),f),", "")], 'only': 'neuf'},
    'neuf aperçu à l\'endroit': {'js': [("gcHot(w,[-a,0,w.w,0,-b,w.h,0,0,1],img)", "1")], 'only': 'neuf'},
    'neuf aperçu aveugle': {'js': [("gz=h?'carte':''", "gz=''")], 'only': 'neuf'},
    'neuf reflet accepté': {'js': [("const GC_HOT=0.004,", "const GC_HOT=1,")], 'only': 'neuf'},
    'neuf débranché':    {'js': [("r=N||gcFind(", "N=null;r=gcFind(")], 'only': 'neuf'},
    'neuf sans secours': {'js': [("if(b.lr==null||b.tb==null)return null;", "")], 'only': 'neuf'},
    'neuf retourné':     {'js': [("x=>B.neo?x:100-x", "x=>100-x")], 'only': 'neuf'},
    'neuf revenant':     {'js': [("if(GC!==mine)return;   // fenêtre", "// fenêtre"), ("  if(GC!==mine)return;\n  GC.busy=false;", "  if(!GC)return;\n  GC.busy=false;")], 'only': 'neuf'},
    'texte coupé':       {'css': '.gc-fh span{white-space:nowrap;overflow:hidden;max-width:40px;display:inline-block}', 'only': 'ecrans'},
}

if __name__ == '__main__':
    main('Vérifier pour la gradation (gradation_t)', body, SABOTAGES)
