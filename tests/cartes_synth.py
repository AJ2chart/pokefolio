# Cartes fabriquées pour les tests du scan (reco_mesure.py, scan_document_t.py) : toujours les mêmes (graines fixes).
# Une carte = recto 63 × 88 mm avec une illustration propre à la carte, le nom en haut et le numéro en bas, à la place
# où chaque jeu l'imprime (Pokémon : nom en haut à gauche, numéro en bas à gauche ; One Piece : numéro en bas à droite ;
# Magic : nom dans le cartouche du haut, numéro + code d'extension + langue en bas à gauche, sur la bordure noire).
# photo() la pose sur un fond (sombre uni, bois, clair, motifs), tournée, en perspective, avec grain, flou, reflet ou
# toploader, et rend aussi la position exacte des 4 coins dans la photo (pour vérifier la détection au pixel près).
import io, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

F_BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
F_REG = '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'
F_LB = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'

PK_NAMES = ['Dracaufeu', 'Pikachu', 'Salamèche', 'Bulbizarre', 'Carapuce', 'Évoli', 'Ectoplasma', 'Lucario', 'Mewtwo', 'Rondoudou',
            'Ronflex', 'Léviator']
OP_NAMES = ['Monkey.D.Luffy', 'Roronoa Zoro', 'Nami', 'Usopp', 'Sanji', 'Tony Tony.Chopper', 'Nico Robin', 'Franky', 'Brook', 'Jinbe',
            'Trafalgar Law', 'Boa Hancock']
MG_NAMES = ['Lightning Bolt', 'Counterspell', 'Llanowar Elves', 'Serra Angel', 'Shivan Dragon', 'Dark Ritual', 'Giant Growth',
            'Wrath of God', 'Birds of Paradise', 'Sol Ring', 'Swords to Plowshares', 'Brainstorm']

def cards(game, n=8):
    """Les n cartes d'un jeu : [{'id', 'name', 'num', ...}] (identifiants et numéros comme dans l'app)."""
    out = []
    for i in range(n):
        if game == 'pk':
            num = 11 + i * 17
            out.append({'id': f'zz1-{num:03}', 'name': PK_NAMES[i], 'num': f'{num:03}/165', 'local': f'{num:03}', 'set': 'zz1', 'seed': 100 + i})
        elif game == 'op':
            num = 7 + i * 13
            out.append({'id': f'OP99-{num:03}', 'name': OP_NAMES[i], 'num': f'OP99-{num:03}', 'set': 'OP-99', 'seed': 200 + i})
        else:
            num = 23 + i * 31
            out.append({'id': f'0000aaaa-0000-4000-8000-{i:012d}', 'name': MG_NAMES[i], 'num': str(num), 'set': 'zzm', 'seed': 300 + i})
    return out

def _font(path, px): return ImageFont.truetype(path, max(6, int(px)))

def _art(d, box, rng):
    """Illustration propre à la carte : dégradé + formes de couleurs (l'empreinte d'image doit distinguer les cartes), dans son cadre."""
    x0, y0, x1, y1 = [int(v) for v in box]
    tile = Image.new('RGB', (x1 - x0, y1 - y0)); _art_in(ImageDraw.Draw(tile), (0, 0, x1 - x0, y1 - y0), rng)
    d._image.paste(tile, (x0, y0))

def _art_in(d, box, rng):
    x0, y0, x1, y1 = box
    c0 = [rng.randint(20, 235) for _ in range(3)]; c1 = [rng.randint(20, 235) for _ in range(3)]
    for y in range(int(y0), int(y1)):
        f = (y - y0) / max(1, y1 - y0)
        d.line([x0, y, x1, y], fill=tuple(int(a + (b - a) * f) for a, b in zip(c0, c1)))
    w, h = x1 - x0, y1 - y0
    for _ in range(9):
        cx, cy = x0 + rng.random() * w, y0 + rng.random() * h; r = (0.08 + rng.random() * 0.25) * w
        col = tuple(rng.randint(0, 255) for _ in range(3))
        if rng.random() < 0.5: d.ellipse([cx - r, cy - r * 0.8, cx + r, cy + r * 0.8], fill=col)
        else: d.polygon([(cx + r * math.cos(a + k * 2.1), cy + r * math.sin(a + k * 2.1)) for k, a in enumerate([rng.random()] * 3)], fill=col)

def card_img(c, game, K=16, silver=False):
    """Recto de la carte c (dict de cards()) à K px/mm, coins arrondis (RGBA) ; silver : bordure argent (Pokémon depuis 2023)."""
    W, H = 63 * K, 88 * K; rng = random.Random(c['seed'])
    if game == 'pk':
        im = Image.new('RGB', (W, H), (196, 198, 204) if silver else (240, 205, 60)); d = ImageDraw.Draw(im)
        d.rectangle([3 * K, 3 * K, W - 3 * K, H - 3 * K], fill=(236, 232, 214))
        d.text((5.5 * K, 4.6 * K), c['name'], font=_font(F_BOLD, 4.6 * K), fill=(20, 20, 20))
        d.text((W - 20 * K, 5.4 * K), 'PV 120', font=_font(F_BOLD, 3.2 * K), fill=(200, 30, 30))
        _art(d, (6 * K, 11 * K, W - 6 * K, 45 * K), rng)
        d.rectangle([6 * K, 11 * K, W - 6 * K, 45 * K], outline=(150, 120, 40), width=max(1, K // 3))
        for k in range(4): d.text((7 * K, (52 + 6.5 * k) * K), ['Attaque éclair 30', 'Coup de queue 60+', 'Faiblesse  ×2', 'Résistance  -30'][k],
                                  font=_font(F_REG, 3.0 * K), fill=(30, 30, 30))
        d.text((5 * K, H - 7.2 * K), c['num'], font=_font(F_LB, 2.6 * K), fill=(25, 25, 25))
        d.text((24 * K, H - 7.2 * K), '●  Illus. Test', font=_font(F_REG, 2.2 * K), fill=(60, 60, 60))
    elif game == 'op':
        im = Image.new('RGB', (W, H), (30, 30, 34)); d = ImageDraw.Draw(im)
        _art(d, (2.5 * K, 2.5 * K, W - 2.5 * K, 62 * K), rng)
        d.rectangle([2.5 * K, 62 * K, W - 2.5 * K, H - 2.5 * K], fill=(245, 240, 228))
        d.text((6 * K, 64 * K), 'Coût 4   Puissance 5000', font=_font(F_REG, 2.8 * K), fill=(40, 40, 40))
        tw = d.textlength(c['name'], font=_font(F_BOLD, 4.2 * K))
        d.text(((W - tw) / 2, 70 * K), c['name'], font=_font(F_BOLD, 4.2 * K), fill=(15, 15, 15))
        d.text((6 * K, 77 * K), 'Pirates du Chapeau de paille', font=_font(F_REG, 2.4 * K), fill=(60, 60, 60))
        nw = d.textlength(c['num'], font=_font(F_LB, 2.8 * K))
        d.text((W - 6 * K - nw, H - 7.4 * K), c['num'], font=_font(F_LB, 2.8 * K), fill=(20, 20, 20))
        d.text((6 * K, H - 7.4 * K), 'SR', font=_font(F_LB, 2.8 * K), fill=(20, 20, 20))
    else:
        im = Image.new('RGB', (W, H), (12, 12, 12)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([3 * K, 3 * K, W - 3 * K, H - 8 * K], radius=K, fill=(196, 180, 150))
        d.rectangle([4.5 * K, 4.2 * K, W - 4.5 * K, 9.6 * K], fill=(230, 222, 200))
        d.text((6 * K, 5.0 * K), c['name'], font=_font(F_BOLD, 3.6 * K), fill=(15, 15, 15))
        _art(d, (5.5 * K, 10.6 * K, W - 5.5 * K, 48.5 * K), rng)
        d.rectangle([4.5 * K, 49.5 * K, W - 4.5 * K, 54.5 * K], fill=(230, 222, 200))
        d.text((6 * K, 50.2 * K), 'Rituel', font=_font(F_BOLD, 3.0 * K), fill=(20, 20, 20))
        d.rectangle([5.5 * K, 56 * K, W - 5.5 * K, H - 10 * K], fill=(238, 232, 214))
        d.text((7 * K, 59 * K), 'Inflige 3 blessures à n\'importe quelle cible.', font=_font(F_REG, 2.4 * K), fill=(30, 30, 30))
        f = _font(F_LB, 2.2 * K)
        d.text((4.5 * K, H - 7.4 * K), f"{int(c['num']):04d} R", font=f, fill=(235, 235, 235))
        d.text((4.5 * K, H - 4.6 * K), f"{c['set'].upper()} • FR", font=f, fill=(235, 235, 235))
    mask = Image.new('L', (W, H), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, W - 1, H - 1], radius=3 * K, fill=255)
    im = im.convert('RGBA'); im.putalpha(mask); return im

def official(c, game):
    """L'image « officielle » (comme low.webp de TCGdex : environ 245 px de large), dont l'empreinte est dans la table."""
    im = card_img(c, game, K=8).convert('RGB').resize((245, 342), Image.LANCZOS)
    return im

# ---------- fonds ----------
def background(kind, W, H, seed=1):
    rng = np.random.default_rng(seed)
    if kind == 'sombre':
        a = np.zeros((H, W, 3), np.float32) + np.array([38, 40, 46], np.float32)
    elif kind == 'clair':
        a = np.zeros((H, W, 3), np.float32) + np.array([226, 222, 214], np.float32)
    elif kind == 'bois':
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        g = np.sin((x * 0.035 + 6 * np.sin(y * 0.004) + 3 * np.sin(y * 0.021 + x * 0.002)) * 2.0) * 0.5 + 0.5
        g = 0.65 * g + 0.35 * (np.sin(x * 0.31 + np.sin(y * 0.05) * 2) * 0.5 + 0.5)
        a = np.stack([120 + 70 * g, 75 + 45 * g, 40 + 25 * g], -1)
    elif kind == 'boisclair':   # bois clair, veines fines presque droites (comme la table de la photo du 3 déc.)
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        g = np.sin((y * 0.05 + 0.8 * np.sin(x * 0.003) + 0.6 * np.sin(x * 0.017 + y * 0.003)) * 2.0) * 0.5 + 0.5
        a = np.stack([200 + 30 * g, 140 + 25 * g, 62 + 18 * g], -1)
    elif kind == 'rayures':   # rayures fines et contrastées (tissu, lattes) : beaucoup de longues droites parallèles (point B1 du 3 déc.)
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        g = ((x + 0.02 * y) // 34 % 2).astype(np.float32)   # bleu et terracotta : distincts des bordures argent, jaune et noire
        a = np.stack([70 + 130 * g, 95 + 35 * g, 150 - 80 * g], -1)
    else:   # motifs : tissu à carreaux et petites fleurs
        y, x = np.mgrid[0:H, 0:W]
        chk = ((x // 90 + y // 90) % 2).astype(np.float32)
        a = np.stack([200 - 90 * chk, 70 + 60 * chk, 80 + 100 * chk], -1).astype(np.float32)
        im = Image.fromarray(a.astype(np.uint8)); d = ImageDraw.Draw(im); r2 = random.Random(seed)
        for _ in range(260):
            cx, cy, r = r2.randrange(W), r2.randrange(H), r2.randint(8, 22)
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(r2.randint(150, 255), r2.randint(150, 255), r2.randint(0, 120)))
        a = np.asarray(im).astype(np.float32)
    return a

def _coeffs(dst, src):
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B.append(v)
    return np.linalg.solve(np.array(A, float), np.array(B, float)).tolist()

def _quad(dst, cw, ch, mm):
    """Points de la photo d'un rectangle donné en mm dans le repère de la carte (0…63 × 0…88), même perspective que la carte."""
    k = _coeffs([(0, 0), (63, 0), (63, 88), (0, 88)], dst)   # carte (mm) → photo
    f = lambda u, v: ((k[0] * u + k[1] * v + k[2]) / (k[6] * u + k[7] * v + 1), (k[3] * u + k[4] * v + k[5]) / (k[6] * u + k[7] * v + 1))
    (x0, y0), (x1, y1) = mm; return [f(x0, y0), f(x1, y0), f(x1, y1), f(x0, y1)]

# reflets placés (fractions de la carte : x0, y0, x1, y1) : sur l'illustration, ou sur le nom / le numéro d'un jeu (retour du 3 déc.)
GLARE_AT = {'art': (0.22, 0.16, 0.78, 0.42),
            'pk-nom': (0.06, 0.03, 0.5, 0.12), 'pk-numero': (0.03, 0.895, 0.36, 0.975),
            'op-numero': (0.62, 0.895, 0.97, 0.975),
            'mg-nom': (0.06, 0.035, 0.5, 0.115), 'mg-numero': (0.03, 0.9, 0.36, 0.985)}

def holo_img(c, game, **kw):
    """Carte holo : l'illustration couverte de bandes irisées (la carte des tests de reflets du 3 déc.)."""
    im = card_img(c, game, **kw); W, H = im.size; K = W / 63
    box = {'pk': (6, 11, 57, 45), 'op': (2.5, 2.5, 60.5, 62), 'mg': (5.5, 10.6, 57.5, 48.5)}[game]
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for k in range(-12, 24):
        col = [(255, 80, 200), (80, 220, 255), (255, 240, 90), (120, 255, 150)][k % 4]
        x = box[0] * K + k * 3.2 * K
        d.polygon([(x, box[1] * K), (x + 2 * K, box[1] * K), (x + 2 * K - 18 * K, box[3] * K), (x - 18 * K, box[3] * K)], fill=col + (90,))
    clip = Image.new('L', im.size, 0); ImageDraw.Draw(clip).rectangle([box[0] * K, box[1] * K, box[2] * K, box[3] * K], fill=255)
    lay.putalpha(Image.composite(lay.getchannel('A'), Image.new('L', im.size, 0), clip))
    a = im.getchannel('A'); im = Image.alpha_composite(im, lay); im.putalpha(a); return im

def photo(card, bg='sombre', W=1500, H=2000, rot=0.0, persp=0.0, size=0.78, noise=5, blur=0.0, shift=(0, 0), glare=False,
          toploader=False, seed=3, fmt='PNG'):
    """La carte posée sur un fond. Rend (octets de l'image, coins [haut-gauche, haut-droit, bas-droit, bas-gauche] de la carte dans la photo)."""
    cw, ch = card.size; card = card.copy()
    if glare:   # reflet : tache blanche saturée sur l'illustration (True / 'art'), ou sur une zone lue (GLARE_AT : nom, numéro selon le jeu)
        box = GLARE_AT.get(glare, GLARE_AT['art']); small = glare not in (True, 'art')
        gl = Image.new('L', card.size, 0); ImageDraw.Draw(gl).ellipse([cw * box[0], ch * box[1], cw * box[2], ch * box[3]], fill=255)
        gl = gl.filter(ImageFilter.GaussianBlur(cw * (0.012 if small else 0.03)))
        white = Image.new('RGBA', card.size, (255, 255, 255, 255)); a = card.getchannel('A')
        card = Image.composite(white, card, gl); card.putalpha(a)
    hh = H * size / 2; hw = hh * 63 / 88
    cx, cy = W / 2 + shift[0] * W, H / 2 + shift[1] * H
    pts = [(-hw * (1 - persp), -hh), (hw * (1 - persp), -hh), (hw, hh), (-hw, hh)]
    ang = math.radians(rot)
    dst = [(cx + x * math.cos(ang) - y * math.sin(ang), cy + x * math.sin(ang) + y * math.cos(ang)) for x, y in pts]
    out = Image.fromarray(np.clip(background(bg, W, H, seed), 0, 255).astype(np.uint8)).convert('RGBA')
    if toploader is True:   # étui rigide transparent : 2 à 4 mm plus grand que la carte, bord clair et reflet du plastique
        k = 1.075; tl = [(cx + (x - cx) * k, cy + (y - cy) * k * 0.985) for x, y in dst]
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        dl.polygon(tl, fill=(255, 255, 255, 34)); dl.line(tl + [tl[0]], fill=(235, 235, 240, 230), width=9)
        out = Image.alpha_composite(out, lay)
    if toploader == 'epais':   # retour du 3 déc. : étui rigide au rebord épais, plus sombre que le fond ; la carte dans une pochette
        # à bord noir, calée en bas de l'étui (6 mm de jeu en haut, 4 à 5 sur les côtés, 2 en bas)
        tl = _quad(dst, cw, ch, ((-5, -6), (67, 90))); ti = _quad(dst, cw, ch, ((-2.6, -3.6), (64.6, 87.6)))
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        dl.polygon(tl, fill=(70, 72, 92, 80)); dl.polygon(ti, fill=(60, 62, 80, 45))
        dl.line(tl + [tl[0]], fill=(95, 95, 110, 210), width=4); dl.line(ti + [ti[0]], fill=(230, 230, 240, 150), width=3)
        dl.polygon(_quad(dst, cw, ch, ((-1.2, -1.2), (64.2, 89.2))), fill=(22, 22, 28, 255))   # pochette à bord noir
        out = Image.alpha_composite(out, lay)
    if toploader == 'pochette':   # point B2 du 3 déc. (Zorua) : pochette souple à bord noir, 1,2 mm plus grande que la carte, sans étui rigide
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(lay).polygon(_quad(dst, cw, ch, ((-1.2, -1.2), (64.2, 89.2))), fill=(22, 22, 28, 255)); out = Image.alpha_composite(out, lay)
    warped = card.transform((W, H), Image.PERSPECTIVE, _coeffs(dst, [(0, 0), (cw, 0), (cw, ch), (0, ch)]), Image.BICUBIC)
    out = Image.alpha_composite(out, warped).convert('RGB')
    if toploader is True:   # le plastique au-dessus de la carte : léger voile
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lay).polygon(tl, fill=(255, 255, 255, 18))
        out = Image.alpha_composite(out.convert('RGBA'), lay).convert('RGB')
    if blur: out = out.filter(ImageFilter.GaussianBlur(blur))
    if noise:
        arr = np.asarray(out).astype(np.int16) + np.random.default_rng(seed).integers(-noise, noise + 1, (H, W, 3))
        out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    b = io.BytesIO(); out.save(b, fmt, quality=90) if fmt == 'JPEG' else out.save(b, fmt); return b.getvalue(), dst

# les 10 situations du jeu d'images (même liste pour la mesure avant / après) ; les deux premières : carte qui remplit la photo,
# comme l'ancien scan le supposait
CONDITIONS = [
    ('bien cadrée',         dict(bg='sombre', rot=1, size=0.97)),
    ('bien cadrée bois',    dict(bg='bois', rot=-2, size=0.95)),
    ('sombre droite',       dict(bg='sombre', rot=0, size=0.78)),
    ('bois perspective',    dict(bg='bois', rot=9, persp=0.07, size=0.72, shift=(0.03, -0.02))),
    ('fond clair',          dict(bg='clair', rot=-6, persp=0.05, size=0.75)),
    ('motifs',              dict(bg='motifs', rot=4, persp=0.10, size=0.70, shift=(-0.03, 0.02))),
    ('petite et floue',     dict(bg='sombre', rot=-14, size=0.5, blur=1.6, noise=8, shift=(0.05, 0.08))),
    ('reflet',              dict(bg='sombre', rot=3, size=0.76, glare=True)),
    ('à l\'envers',         dict(bg='sombre', rot=185, size=0.76)),
    ('toploader',           dict(bg='sombre', rot=-3, size=0.70, toploader=True)),
]
