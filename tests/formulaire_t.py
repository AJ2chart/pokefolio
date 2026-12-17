# Formulaire « Ajouter un exemplaire » et « Modifier » de la fiche (lot 3a, maquette validée le 9 déc. :
# https://claude.ai/artifact/HozisELmttFNkLSwengWzd) : Brute / Gradée en tête, aperçu (carte seule ou boîtier de la société),
# société, note et sous-note en pastilles (plus de liste déroulante pour la gradation), achat sur une ligne, note derrière un lien,
# valeur manuelle seulement pour une gradée (gardée si une carte brute en avait déjà une) ; les données gardent leur forme.
#   python3 tests/formulaire_t.py [--only ajout|modifier|alerte|ecrans] [--selftest] [--slow] [--shots DIR]
import io, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
from commun import Suite, main, entry, ARGS

SHOTS = ARGS[ARGS.index('--shots') + 1] if '--shots' in ARGS else None

def card_png(route):   # image aux proportions des images TCGdex
    buf = io.BytesIO(); Image.new('RGB', (300, 412), (70, 120, 190)).save(buf, 'PNG'); route.fulfill(status=200, content_type='image/png', body=buf.getvalue())
FAKES = {'assets.tcgdex.net': card_png}
IMG = 'https://assets.tcgdex.net/fr/sv/sv05/030'
COLL = [entry(30, uid='own', cardId='sv05-030', image=IMG),
        entry(31, uid='gr', cardId='sv06-031', image=IMG, grade={'co': 'CGC', 'g': '9.5', 'cert': '123'}, buy=40, date='2026-11-02', notes='Brocante'),
        entry(32, uid='man', cardId='sv07-032', image=IMG, manual=25)]
# clés d'un exemplaire ajouté depuis la fiche, inchangées par le lot 3 (import, synchro, export)
KEYS = {'uid', 'cardId', 'lang', 'name', 'setId', 'setName', 'localId', 'official', 'rarity', 'image', 'variant', 'cond', 'qty', 'buy', 'date', 'status',
        'notes', 'added', 'price', 'tcp', 'hist', 'upd', 'grade', 'manual', 'alert'}

def shot(pg, name):
    if SHOTS: os.makedirs(SHOTS, exist_ok=True); pg.locator('#modalRoot .sh-form').screenshot(path=f'{SHOTS}/{name}.png')

def open_entry(pg, uid):
    pg.evaluate('closeModal()'); pg.wait_for_timeout(150)
    pg.evaluate(f'openEntry({json.dumps(uid)})'); pg.wait_for_selector('#modalRoot .sh-hero', timeout=20000); pg.wait_for_timeout(200)

def open_add(pg, uid='own'):
    open_entry(pg, uid); pg.click('#shCta'); pg.wait_for_selector('#shAdd'); pg.wait_for_timeout(250)

# état du formulaire : parties visibles, aperçu, pastilles choisies, listes déroulantes
STATE = r"""sel=>{const f=document.querySelector(sel);if(!f)return {miss:1};const vis=x=>{const e=f.querySelector(x);return !!e&&e.offsetParent!==null};
 const on=n=>[...f.querySelectorAll(`[data-pick="${n}"].on`)].map(b=>b.dataset.val),pv=f.querySelector('.af-prev');
 return {raw:vis('.af-raw'),gr:vis('.af-gr'),cert:vis('[name=gcert]'),man:vis('[name=manual]'),hint:vis('p.af-g'),cs:vis('.af-cs'),note:vis('[name=notes]'),
  kind:on('gkind'),co:on('gco'),g:on('gg'),gcs:on('gcs'),slab:!!pv.querySelector('.slab-f'),pco:pv.querySelector('.slab-f')?.dataset.co||'',
  ptxt:pv.innerText.replace(/\s+/g,' ').trim(),pimg:!!pv.querySelector('img'),selects:[...f.querySelectorAll('select')].map(x=>x.name),
  kindFirst:f.querySelector('.af-kind')?.compareDocumentPosition(f.querySelector('[data-pick=variant]'))===4,
  buyRow:(()=>{const a=f.querySelector('[name=buy]'),b=f.querySelector('[name=date]');if(!a||!b)return false;const r=a.getBoundingClientRect(),q=b.getBoundingClientRect();return Math.abs(r.top-q.top)<2&&q.left>r.right})()}}"""
def state(pg, sel='#shAdd'): return pg.evaluate(f'({STATE})({json.dumps(sel)})')
def last(pg): return pg.evaluate("collection.filter(e=>e.uid!=='own'&&e.uid!=='gr'&&e.uid!=='man'&&e.status==='owned').at(-1)||null")

def ajout(s):
    ctx, pg = s.page(412, 900, coll=COLL, fakes=FAKES)
    open_add(pg); o = state(pg)
    s.check(o['kind'] == ['raw'] and o['raw'] and not o['gr'] and not o['cert'] and not o['man'] and not o['hint'],
            f'ajout : « Brute » choisie par défaut, état affiché, ni société, ni note, ni certificat, ni valeur manuelle ({o})')
    s.check(o['kindFirst'] and not o['slab'] and o['pimg'] and 'NM' in o['ptxt'], f'ajout : Brute / Gradée en tête, aperçu de la carte seule avec son état ({o["ptxt"]!r})')
    s.check(o['selects'] == [] and pg.locator('#shAdd [name=adir],#shAdd [name=aprice]').count() == 0,
            f'ajout : plus aucune liste déroulante, l\'alerte de prix n\'est plus dans le formulaire (lot 3b) ({o["selects"]})')
    s.check(o['buyRow'] and not o['note'], f'ajout : prix payé et date sur une ligne, note cachée derrière « + Ajouter une note » ({o["buyRow"]}, {o["note"]})')
    shot(pg, 'ajout-brute')
    pg.click('#shAdd [data-pick=cond][data-val=EX]'); o = state(pg)
    s.check('EX' in o['ptxt'], f'ajout : l\'aperçu suit l\'état choisi ({o["ptxt"]!r})')
    pg.click('#shAdd [data-afopen=af-note]'); o = state(pg)
    s.check(o['note'] and pg.evaluate("document.activeElement?.name") == 'notes', 'ajout : « + Ajouter une note » ouvre le champ et y place le curseur')
    pg.fill('#shAdd [name=buy]', '12.5'); pg.fill('#shAdd [name=notes]', 'Vide-grenier')
    pg.click('#shAdd [data-step="1"]'); pg.evaluate("document.querySelector('#shAdd').requestSubmit()"); pg.wait_for_timeout(400)
    e = last(pg)
    s.check(e and e['grade'] is None and e['manual'] == 0 and e['cond'] == 'EX' and e['qty'] == 2 and e['buy'] == 12.5 and e['notes'] == 'Vide-grenier' and e['date'],
            f'ajout : brute enregistrée (état, quantité 2, prix, date, note ; ni gradation ni valeur manuelle) ({e and {k: e[k] for k in ("grade", "manual", "cond", "qty", "buy", "notes", "date")}})')
    s.check(e and set(e) == KEYS, f'ajout : exemplaire de même forme qu\'avant le lot 3 ({e and sorted(set(e) ^ KEYS)})')
    # gradée : société, note, sous-note, certificat, valeur
    open_add(pg); pg.click('#shAdd [data-pick=gkind][data-val=graded]'); o = state(pg)
    s.check(o['gr'] and not o['raw'] and o['cert'] and o['man'] and o['hint'] and not o['cs'],
            f'ajout : « Gradée » → société, note, certificat, valeur et son explication ; état et sous-note cachés ({o})')
    s.check(o['slab'] and o['pco'] == 'PSA' and 'PSA 10' in o['ptxt'], f'ajout : aperçu dans le boîtier PSA 10 par défaut ({o["pco"]}, {o["ptxt"]!r})')
    shot(pg, 'ajout-gradee')
    pg.click('#shAdd [data-pick=gco][data-val=CGC]'); pg.click('#shAdd [data-pick=gg][data-val="9.5"]'); o = state(pg)
    s.check(o['co'] == ['CGC'] and o['g'] == ['9.5'] and o['pco'] == 'CGC' and 'CGC 9.5' in o['ptxt'], f'ajout : CGC 9.5 choisis, l\'aperçu suit ({o["co"]}, {o["g"]}, {o["ptxt"]!r})')
    col = pg.evaluate("(()=>{const b=document.querySelector('#shAdd [data-pick=gco].on');return [getComputedStyle(b).color,getComputedStyle(b).borderTopColor]})()")
    s.check(col[0] == 'rgb(23, 74, 140)' and col[1] == 'rgb(23, 74, 140)', f'ajout : pastille de la société à sa couleur ({col})')
    pg.click('#shAdd [data-afopen=af-cs]'); pg.click('#shAdd [data-pick=gcs][data-val="9"]')
    pg.fill('#shAdd [name=gcert]', 'A-77'); pg.fill('#shAdd [name=manual]', '80')
    pg.evaluate("document.querySelector('#shAdd').requestSubmit()"); pg.wait_for_timeout(400); e = last(pg)
    s.check(e and e['grade'] == {'co': 'CGC', 'g': '9.5', 'cert': 'A-77', 'cs': '9'} and e['manual'] == 80,
            f'ajout : gradée enregistrée (société, note, certificat, sous-note, valeur) ({e and (e["grade"], e["manual"])})')
    # Gradée puis retour à Brute : rien de la gradation n'est gardé
    open_add(pg); pg.click('#shAdd [data-pick=gkind][data-val=graded]'); pg.fill('#shAdd [name=manual]', '99'); pg.click('#shAdd [data-pick=gkind][data-val=raw]')
    pg.fill('#shAdd [name=buy]', '3')   # avec un prix : pas fusionnée avec l'exemplaire brut identique déjà possédé
    o = state(pg); s.check(o['raw'] and not o['gr'] and not o['man'] and not o['slab'], f'ajout : Gradée → Brute rend l\'état et cache la gradation ({o})')
    pg.evaluate("document.querySelector('#shAdd').requestSubmit()"); pg.wait_for_timeout(400); e = last(pg)
    s.check(e and e['grade'] is None and e['manual'] == 0, f'ajout : Gradée → Brute → enregistrée sans gradation ni valeur manuelle ({e and (e["grade"], e["manual"])})')
    s.errors(pg, 'ajout'); ctx.close()

def modifier(s):
    ctx, pg = s.page(412, 900, coll=COLL, fakes=FAKES)
    open_entry(pg, 'gr'); pg.click('[data-edit="gr"]'); pg.wait_for_selector('.sh-editor'); o = state(pg, '.sh-editor')
    s.check(o['kind'] == ['graded'] and o['co'] == ['CGC'] and o['g'] == ['9.5'] and o['gr'] and not o['raw'] and o['pco'] == 'CGC',
            f'modifier : gradée reprise (Gradée, CGC, 9.5, boîtier CGC) ({o})')
    s.check(pg.input_value('.sh-editor [name=gcert]') == '123' and pg.input_value('.sh-editor [name=buy]') == '40' and o['note'] and o['buyRow'],
            'modifier : certificat, prix payé et note repris (note affichée car remplie)')
    s.check(pg.locator('.sh-editor [data-del]').count() == 1 and pg.locator('.sh-editor [data-cancel]').count() == 1, 'modifier : Supprimer, Annuler, Enregistrer gardés')
    shot(pg, 'modifier-gradee')
    pg.click('.sh-editor [data-pick=gkind][data-val=raw]'); pg.click('.sh-editor [data-pick=cond][data-val=LP]')
    pg.evaluate("document.querySelector('.sh-editor').requestSubmit()"); pg.wait_for_timeout(400)
    e = pg.evaluate("collection.find(x=>x.uid==='gr')")
    s.check(e['grade'] is None and e['cond'] == 'LP' and e['buy'] == 40 and e['notes'] == 'Brocante', f'modifier : passée en Brute → plus de gradation, le reste gardé ({e["grade"]}, {e["cond"]})')
    # carte brute qui avait déjà une valeur manuelle (avant le lot 3) : le champ reste affiché, la valeur n'est pas perdue
    open_entry(pg, 'man'); pg.click('[data-edit="man"]'); pg.wait_for_selector('.sh-editor'); o = state(pg, '.sh-editor')
    s.check(o['kind'] == ['raw'] and o['man'] and not o['cert'] and pg.input_value('.sh-editor [name=manual]') == '25', f'modifier : brute avec valeur manuelle → champ gardé ({o})')
    pg.click('.sh-editor [data-pick=gkind][data-val=graded]'); pg.click('.sh-editor [data-pick=gkind][data-val=raw]'); o = state(pg, '.sh-editor')
    s.check(o['man'] and not o['cert'], f'modifier : brute avec valeur manuelle, Gradée puis Brute → champ toujours là ({o["man"]})')
    pg.evaluate("document.querySelector('.sh-editor').requestSubmit()"); pg.wait_for_timeout(400)
    s.check(pg.evaluate("collection.find(x=>x.uid==='man').manual") == 25, 'modifier : valeur manuelle d\'une brute conservée')
    s.errors(pg, 'modifier'); ctx.close()

# rien ne dépasse, pastilles lisibles et assez grandes, à 320 / 412 / 1366, thème clair et sombre, FR et EN
LAYOUT = r"""()=>{const f=document.querySelector('#shAdd'),W=document.documentElement.clientWidth,bad=[];
 f.querySelectorAll('button,input:not([type=hidden]),label,.af-prev').forEach(x=>{if(x.offsetParent===null)return;const r=x.getBoundingClientRect();
  if(r.right>W+0.5||r.left<-0.5)bad.push('hors écran '+(x.textContent||x.name).trim().slice(0,20));
  if(x.matches('.af-chips button,.sh-seg button')&&(x.scrollWidth>x.clientWidth+1||x.scrollHeight>x.clientHeight+1))bad.push('coupé '+x.textContent.trim());
  if(x.matches('.af-chips button,.af-kind button')&&r.height<40)bad.push('petit '+x.textContent.trim()+' '+Math.round(r.height))});
 return {bad,side:document.getElementById('ov').scrollWidth>document.getElementById('ov').clientWidth+1}}"""
def ecrans(s):
    for vw, theme, lang, safe in ((320, 'dark', 'fr', False), (412, 'light', 'en', False), (1366, 'dark', 'en', False), (320, 'light', 'en', False), (412, 'dark', 'fr', True)):
        ctx, pg = s.page(vw, 800, coll=COLL, fakes=FAKES, settings={'theme': theme, 'lang': lang, 'hidePrices': safe})
        open_add(pg); pg.click('#shAdd [data-pick=gkind][data-val=graded]'); pg.click('#shAdd [data-afopen=af-cs]'); pg.click('#shAdd [data-pick=gco][data-val="Collect Aura"]')
        o = pg.evaluate(f'({LAYOUT})()')
        s.check(not o['bad'] and not o['side'], f'écrans {vw} {theme} {lang}{" Mode Safe" if safe else ""} : rien ne dépasse, pastilles lisibles et ≥ 40 px ({o})')
        if vw == 320: shot(pg, f'gradee-320-{theme}-{lang}')
        s.errors(pg, f'écrans {vw}'); ctx.close()

# lot 3b : alerte de prix d'une carte possédée dans l'onglet « Marché », enregistrée sur l'exemplaire du dessus du paquet ;
# une alerte déjà posée sur un autre exemplaire est montrée et modifiée là où elle est ; « Modifier » ne la perd pas ; Mode Safe
ALC = [entry(60, uid='a1', cardId='sv08-060', image=IMG), entry(61, uid='a2', cardId='sv08-060', image=IMG, cond='LP'),
       entry(62, uid='b1', cardId='sv09-062', image=IMG), entry(63, uid='b2', cardId='sv09-062', image=IMG, cond='EX', alert={'dir': 'above', 'price': 40, 'hit': 123})]
def alrow(pg):
    pg.click('#modalRoot [data-tab=mkt]'); pg.wait_for_timeout(150)
    return pg.evaluate("(()=>{const r=document.querySelector('#modalRoot #shPanM .sh-alrow');return r&&r.offsetParent!==null?r.innerText.replace(/\\s+/g,' ').trim():null})()")
def set_alert(pg, price, d='below'):
    pg.click('#shAlertOwn'); pg.wait_for_selector('#alForm'); pg.click(f'#alForm [data-dir={d}]'); pg.fill('#alForm [name=price]', price)
    pg.evaluate("document.querySelector('#alForm').requestSubmit()"); pg.wait_for_timeout(400)
def alerte(s):
    ctx, pg = s.page(412, 900, coll=ALC, fakes=FAKES)
    open_entry(pg, 'a1'); txt = alrow(pg)
    s.check(txt is not None and 'Alerte de prix' in txt and 'Définir' in txt, f'alerte : onglet « Marché » d\'une carte possédée → « Alerte de prix · Définir » ({txt!r})')
    s.check(pg.locator('#modalRoot #shPanC .sh-alrow').count() == 0, 'alerte : pas dans l\'onglet « Cet exemplaire »')
    set_alert(pg, '5')
    al = pg.evaluate("[collection.find(x=>x.uid==='a1').alert,collection.find(x=>x.uid==='a2').alert]")
    s.check(al[0] and al[0]['dir'] == 'below' and al[0]['price'] == 5 and al[1] is None, f'alerte : enregistrée sur l\'exemplaire du dessus seulement ({al})')
    open_entry(pg, 'a1'); txt = alrow(pg); s.check(txt and '≤ 5,00 €' in txt, f'alerte : seuil affiché dans « Marché » ({txt!r})')
    # « Modifier » garde l'alerte de l'exemplaire (avec son déclenchement)
    open_entry(pg, 'b2'); pg.click('[data-edit="b2"]'); pg.wait_for_selector('.sh-editor'); pg.evaluate("document.querySelector('.sh-editor').requestSubmit()"); pg.wait_for_timeout(400)
    al = pg.evaluate("collection.find(x=>x.uid==='b2').alert")
    s.check(al == {'dir': 'above', 'price': 40, 'hit': 123}, f'alerte : « Modifier » ne perd pas l\'alerte de l\'exemplaire ({al})')
    # alerte posée sur un autre exemplaire que celui du dessus : montrée, modifiée là où elle est, pas de seconde alerte
    open_entry(pg, 'b1'); txt = alrow(pg); s.check(txt and '≥ 40,00 €' in txt, f'alerte : alerte d\'un autre exemplaire montrée ({txt!r})')
    pg.click('#shAlertOwn'); pg.wait_for_selector('#alForm'); v = pg.input_value('#alForm [name=price]')
    pg.fill('#alForm [name=price]', '45'); pg.evaluate("document.querySelector('#alForm').requestSubmit()"); pg.wait_for_timeout(400)
    al = pg.evaluate("[collection.find(x=>x.uid==='b1').alert,collection.find(x=>x.uid==='b2').alert]")
    s.check(v == '40' and al[0] is None and al[1] and al[1]['price'] == 45, f'alerte : modifiée sur son exemplaire, aucune nouvelle ({v}, {al})')
    s.errors(pg, 'alerte'); ctx.close()
    ctx, pg = s.page(320, 700, coll=ALC, fakes=FAKES, settings={'hidePrices': True, 'lang': 'en'})
    open_entry(pg, 'b1'); txt = alrow(pg)
    o = pg.evaluate("(()=>{const r=document.querySelector('#modalRoot .sh-alrow');return [...r.querySelectorAll('*')].some(x=>x.getBoundingClientRect().right>document.documentElement.clientWidth+0.5)})()")
    s.check(txt and 'Alert on' in txt and '€' not in txt and '40' not in txt and not o, f'alerte : Mode Safe à 320 px en anglais → « Alert on », aucun montant, rien hors écran ({txt!r})')
    r = pg.evaluate("(()=>{const r=document.querySelector('#shAlertOwn').getBoundingClientRect();return [r.width,r.height]})()")
    s.check(r[0] >= 44 and r[1] >= 44, f'alerte : bouton « Set » assez grand pour le doigt à 320 px (≥ 44 × 44, trouvé à 22 px par boitier_t) ({r})')
    s.errors(pg, 'alerte safe'); ctx.close()

def body(s, only):
    for name, f in (('ajout', ajout), ('modifier', modifier), ('alerte', alerte), ('ecrans', ecrans)):
        if only in (None, name): f(s)

SABOTAGES = {
    'brute-garde-note': {'js': [("const co=f.gkind.value==='graded'?f.gco.value:''", "const co=f.gco.value")], 'only': 'ajout'},
    'valeur-toujours': {'js': [("const man=f.querySelector('.af-man')?.hidden?0:num(f.manual.value)", "const man=num(f.manual.value)")], 'only': 'ajout'},
    'apercu-fige': {'js': [("f.querySelector('.af-prev').innerHTML=afPrev(", "0&&afPrev(")], 'only': 'ajout'},
    'sections-figees': {'js': [("f.querySelector('.af-raw').hidden=gr;", "")], 'only': 'ajout'},
    'note-sans-curseur': {'js': [("(x.querySelector('input:not([type=hidden]),button')||x).focus()", "0")], 'only': 'ajout'},
    'societe-sans-couleur': {'css': '.af-co button.on{color:var(--accent-ink)!important;border-color:var(--accent)!important}', 'only': 'ajout'},
    'achat-empile': {'css': '.af-two{grid-template-columns:1fr!important}', 'only': 'ajout'},
    'valeur-brute-perdue': {'js': [("${gr||c.manual>0?'':' hidden'}", "${gr?'':' hidden'}")], 'only': 'modifier'},
    'valeur-brute-cachee': {'js': [("${c.manual>0?' data-keep':''}", "")], 'only': 'modifier'},
    'modif-pas-reprise': {'js': [("pickSeg('gkind',[['raw',t('af_raw')],['graded',t('af_graded')]],gr?'graded':'raw')", "pickSeg('gkind',[['raw',t('af_raw')],['graded',t('af_graded')]],'raw')")], 'only': 'modifier'},
    'alerte-ecrasee': {'js': [("manual:man,alert:prev?.alert||null}", "manual:man,alert:null}")], 'only': 'alerte'},
    'alerte-mauvais-ex': {'js': [("openAlertSheet((cs.find(x=>x.alert)||curCopy(cs)).uid)", "openAlertSheet(curCopy(cs).uid)")], 'only': 'alerte'},
    'alerte-montant-safe': {'js': [("al?(settings.hidePrices?t('al_active'):", "al?(0?t('al_active'):")], 'only': 'alerte'},
    'alerte-absente': {'js': [("${tabbed?`<div class=\"sh-alrow\">", "${0?`<div class=\"sh-alrow\">")], 'only': 'alerte'},
    'alerte-bouton-petit': {'css': '.sh-alrow .linkbtn{min-width:0!important;min-height:0!important;padding:4px 0!important}', 'only': 'alerte'},
    'pastilles-serrees': {'css': '.af-co{grid-template-columns:repeat(6,minmax(0,1fr))!important}', 'only': 'ecrans'},
}

if __name__ == '__main__':
    main('Formulaire d\'un exemplaire (formulaire_t)', body, SABOTAGES)
