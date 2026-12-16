# Dessins des produits scellés (scelle-svg/*.svg) : remplace chaque <text> en Archivo Black par son tracé,
# pour que les petites mentions (« 36 BOOSTERS », « ×10 ETB »…) s'affichent pareil partout, même dans une image SVG
# (une image SVG ne peut pas charger de police). À relancer seulement si un dessin est remplacé.
# Police : https://raw.githubusercontent.com/google/fonts/main/ofl/archivoblack/ArchivoBlack-Regular.ttf (licence OFL)
# Usage : python3 tools/scelle-svg-texte.py <police.ttf> [dossier, défaut scelle-svg]   (pip install fonttools)
import html, re, sys, glob
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

font = TTFont(sys.argv[1]); gs = font.getGlyphSet(); cmap = font.getBestCmap(); upm = font['head'].unitsPerEm
hmtx = font['hmtx']

def attr(tag, name, default=None):
    m = re.search(r'\s' + name + r'="([^"]*)"', tag); return m.group(1) if m else default

def text_path(tag, content):
    size = float(attr(tag, 'font-size', '16')); s = size / upm; ls = float(attr(tag, 'letter-spacing', '0'))
    x = float(attr(tag, 'x', '0')); y = float(attr(tag, 'y', '0')); anchor = attr(tag, 'text-anchor', 'start')
    chars = html.unescape(content)
    names = [cmap.get(ord(c)) for c in chars]
    if None in names: raise SystemExit(f'caractère absent de la police : {chars!r}')
    width = sum(hmtx[n][0] * s + ls for n in names)
    x0 = x - (width / 2 if anchor == 'middle' else width if anchor == 'end' else 0)
    pen = SVGPathPen(gs); cx = x0
    for n in names:
        gs[n].draw(TransformPen(pen, (s, 0, 0, -s, cx, y))); cx += hmtx[n][0] * s + ls
    keep = ''.join(f' {a}="{attr(tag, a)}"' for a in ('fill', 'opacity', 'transform') if attr(tag, a) is not None)
    return f'<path{keep} d="{pen.getCommands()}"/>'

for f in sorted(glob.glob((sys.argv[2] if len(sys.argv) > 2 else 'scelle-svg') + '/*.svg')):
    src = open(f, encoding='utf-8').read()
    out, n = re.subn(r'(<text\b[^>]*>)([^<]*)</text>', lambda m: text_path(m.group(1), m.group(2)), src)
    if n: open(f, 'w', encoding='utf-8').write(out)
    print(f'{f} : {n} texte(s) converti(s)')
