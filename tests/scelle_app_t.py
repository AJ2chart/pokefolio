# Produits scellés dans l'app, étape 1b (brief docs/briefs/scelle-pokemon-fr.md) : Ajouter → « Produits scellés ».
#   python3 tests/scelle_app_t.py [--slow] [--selftest] [--only ajouter|donnees|collection|alertes|extremes|combinaisons|ancienne]
# ajouter  : sélecteur Cartes / Produits scellés (Pokémon seulement), recherche FR et EN (mots au début d'un mot), filtres type
#            et extension, tri par date, ajout rapide + Annuler, ajout détaillé (quantité, prix d'achat, date), wishlist,
#            320 et 412 px sans débordement, champ de recherche jamais sous le clavier, FR / EN
# donnees  : exemplaire `kind:'sealed'` validé (champs inconnus rejetés, id piégé refusé), prix pris dans le fichier de la nuit,
#            jamais demandé à TCGdex ; fichier absent hors ligne → message clair, fichier gardé → liste hors ligne
# collection : vignette (pictogramme), filtre Tout / Cartes / Scellé, fiche simplifiée (tendance et date, achat, plus-value, « i »,
#            lien Cardmarket, historique, Modifier, Supprimer + Annuler, « Je l'ai »), Valeur « dont scellé », export « type », Mode Safe, EN
# alertes  : alerte de prix posée depuis la fiche, déclenchée par le prix de la nuit ; wishlist avec pictogramme et cloche
# extremes : 1 500 cartes + 200 produits scellés, nom très long, ×999 ; recherche dans 5 005 produits (--slow : processeur ×6)
# combinaisons : 320 / 412 / 1366 px, sombre / clair, FR / EN, Mode Safe : textes cassés (undefined, NaN, clé brute, « 1 exemplaires »),
#            texte qui sort de l'écran ou coupé en silence, panneau qui défile de côté, prix visible en Mode Safe
# ancienne : la version publiée juste avant le scellé reçoit ces exemplaires (synchro) : aucune erreur, exemplaires gardés tels quels
import functools, http.server, json, os, subprocess, tempfile, threading
from commun import Suite, main, entry, tcgdex, card_pictures, ROOT, SLOW
SEALED_TYPES = ['display', 'etb', 'coffret', 'booster', 'tin', 'blister', 'deck', 'kit']

# extension : [nom FR, nom EN, date, logo FR, logo EN] ; Jungle n'a que le logo anglais (l'app FR doit le prendre)
SETS = {'sv08.5': ['Évolutions Prismatiques', 'Prismatic Evolutions', '2025-01-17', 'fr/sv/sv08.5', 'en/sv/sv08.5'],
        'base2': ['Jungle', 'Jungle', '1999-06-16', '', 'en/base/base2']}
PRODUCTS = [
    [798930, 'Prismatic Evolutions Elite Trainer Box', 'etb', 'sv08.5', '2024-11-05', 144.81],
    [798947, 'Prismatic Evolutions Surprise Box', 'coffret', 'sv08.5', '2024-11-05', 56.55],
    [271900, 'Jungle Booster Box', 'display', 'base2', '2007-01-01', 9000],
    [880001, 'Pikachu Tin', 'tin', '', '2026-03-01', 25.4],
    [880002, 'Mystery Collection Box ' + 'très long nom de produit ' * 6, 'coffret', '', '2026-05-01', None],
]
FILE = {'v': 1, 'd': '2026-12-12', 'e': {}, 'x': SETS, 'p': PRODUCTS}
def serve_file(body):
    def h(route): route.fulfill(status=200, content_type='application/json', body=json.dumps(body))
    return h
def tcgdex_no_cm(route):   # TCGdex ne connaît pas les ids Cardmarket : 404 (et on compte les appels)
    if 'cm%3A' in route.request.url or '/cm:' in route.request.url:
        CALLS.append(route.request.url); return route.fulfill(status=404, body='{}')
    return tcgdex(route)
CALLS = []

def sealed_view(s, vw=412, settings=None, coll=None, file=FILE):
    ctx, pg = s.page(vw=vw, coll=coll if coll is not None else [], settings={'addKind': 'sealed', **(settings or {})}, hash='collection',
                     fakes={'api.tcgdex.net': tcgdex_no_cm})
    pg.route('**/data/scelle-pk.json', serve_file(file) if file else (lambda r: r.abort()))
    pg.evaluate("location.hash='#add'")
    return ctx, pg

def names(pg): return pg.eval_on_selector_all('#slgrid .tile .nm', 'l=>l.map(x=>x.title)')   # nom Cardmarket (anglais), gardé en info-bulle
def shown(pg): return pg.eval_on_selector_all('#slgrid .tile .nm', 'l=>l.map(x=>x.textContent)')   # nom affiché
def typing(pg, q):
    pg.fill('#slq', q); pg.wait_for_timeout(350)

def ajouter(s):
    CALLS.clear()
    ctx, pg = sealed_view(s)
    pg.wait_for_selector('#slgrid .tile')
    s.check(pg.locator('.kindseg [data-kind="sealed"].on').count() == 1, 'ajouter : sélecteur « Produits scellés » actif')
    s.check(len(names(pg)) == 5, f'ajouter : les 5 produits listés sans recherche ({len(names(pg))})')
    s.check(names(pg)[0] == 'Prismatic Evolutions Elite Trainer Box' and names(pg)[2] == 'Jungle Booster Box' and names(pg)[3].startswith('Mystery'),
            f'ajouter : tri par date, plus récent en tête, produits reliés à une extension d\'abord ({names(pg)})')
    # logo de l'extension (16 déc.) posé sur la zone du dessin (17 déc.) ; bandeau du nom seulement sans logo ; sans extension : dessin seul
    lg = pg.evaluate("""[798930,271900,880001].map(id=>{const t=document.querySelector(`[data-slid="${id}"]`),i=t.querySelector('.slv-logo'),b=t.querySelector('.slv-band');
      return [i?i.getAttribute('src'):'',!!b&&getComputedStyle(b).display!=='none']})""")
    s.check(lg[0] == ['https://assets.tcgdex.net/fr/sv/sv08.5/logo.webp', False], f'ajouter : logo FR de l\'extension, nom en texte caché ({lg[0]})')
    s.check(lg[1][0] == 'https://assets.tcgdex.net/en/base/base2/logo.webp', f'ajouter : pas de logo FR → logo anglais ({lg[1]})')
    s.check(lg[2] == ['', False] and pg.locator('[data-slid="880001"] .slv-z').count() == 0, f'ajouter : produit sans extension → dessin seul ({lg[2]})')
    # dessins (17 déc.) : un SVG par type, badge du type, zone du logo de logo-zones.json, carré qui ne bouge pas au chargement
    ZONES = json.load(open(f'{ROOT}/scelle-svg/logo-zones.json', encoding='utf-8'))
    v = pg.evaluate("""[...document.querySelectorAll('#slgrid .tile')].map(t=>{const a=t.querySelector('.slv'),r=a.getBoundingClientRect(),z=t.querySelector('.slv-z');
      const q=z&&z.getBoundingClientRect();return [t.dataset.slid,a.className,t.querySelector('.slv-art').getAttribute('src'),t.querySelector('.slv-b').textContent,
      Math.round(r.width),Math.round(r.height),q?[(q.left-r.left)/r.width*100,(q.top-r.top)/r.height*100,q.width/r.width*100,q.height/r.height*100]:null]})""")
    vis = {x[0]: x for x in v}
    s.check([vis[i][2] for i in ('798930', '798947', '271900', '880001')] == ['scelle-svg/etb.svg', 'scelle-svg/gift.svg', 'scelle-svg/display.svg', 'scelle-svg/tin.svg']
            and [vis[i][3] for i in ('798930', '798947', '271900', '880001')] == ['ETB', 'COFFRET', 'DISPLAY', 'POKÉBOX'],
            f'ajouter : dessin et badge du type ({[(x[2], x[3]) for x in v]})')
    s.check(all(x[4] == x[5] and x[4] > 0 for x in v), f'ajouter : visuel carré ({[(x[4], x[5]) for x in v]})')
    b = pg.evaluate("""[...document.querySelectorAll('#slgrid .slv')].map(a=>{const r=a.getBoundingClientRect(),q=a.querySelector('.slv-b').getBoundingClientRect();
      return q.width>0&&q.height>0&&q.left-r.left<r.width*.1&&q.top-r.top<r.height*.1})""")
    s.check(b and all(b), f'ajouter : badge du type visible en haut à gauche ({b})')
    z = vis['798930'][6]; e = ZONES['etb']
    s.check(z and all(abs(a - b) < 1 for a, b in zip(z, [e['left'], e['top'], e['width'], e['height']])), f'ajouter : logo posé sur la zone du dessin ETB ({z} / {e})')
    r = pg.evaluate("""[['Hidden Fates 10 Elite Trainer Box Case','etb'],['Detective Pikachu: Pikachu Case File','coffret'],['20th Anniversary Team Rocket Special Case','coffret'],
      ['Pokémon GO: Mini Tin Display','tin'],['Surging Sparks Booster Bundle','coffret'],['Celebrations Ultra-Premium Collection','coffret'],['Pikachu Mini Tin','tin'],
      ['Umbreon V Tin (US Version)','tin'],['Fusion Strike: Eevee 3-Pack Blister','blister'],['Charizard ex Premium Checklane','coffret'],
      ['Paradox Rift Build & Battle Box','kit'],['Lucario ex Battle Deck','deck'],['Unleashed Sampling Pack (3 Cards)','booster'],['Charizard ex Premium Collection','coffret'],
      ['Some Elite Trainer Box','etb'],['Strange Thing','display']].map(([n,t])=>sealedVis(t,n))""")
    s.check(r == ['case', 'gift', 'gift', 'display', 'bundle', 'upc', 'minitin', 'tin', 'blister', 'blister', 'kit', 'deck', 'booster', 'gift', 'etb', 'display'],
            f'ajouter : type du dessin déduit de la catégorie et du nom ({r})')
    pg.evaluate("document.querySelector('[data-slid=\"798930\"] .slv-logo').src='data:image/png;base64,AAAA'"); pg.wait_for_timeout(300)
    r = pg.evaluate("(t=>[!!t.querySelector('.slv-logo'),"
                    "getComputedStyle(t.querySelector('.slv-band')).display!=='none',Math.round(t.querySelector('.slv').getBoundingClientRect().height)])(document.querySelector('[data-slid=\"798930\"]'))")
    s.check(r[:2] == [False, True], f'ajouter : logo qui ne charge pas → retiré, bandeau du nom de l\'extension ({r})')
    s.check(r[2] == vis['798930'][5], f'ajouter : la taille du visuel ne change pas quand le logo tombe ({r[2]} / {vis["798930"][5]})')
    col = pg.eval_on_selector('[data-slid="798930"] .sl-pr', 'e=>getComputedStyle(e).color')
    s.check(col == 'rgb(255, 210, 63)', f'ajouter : prix de la tuile en #ffd23f (sombre) ({col})')
    r = pg.evaluate("""(()=>{const th=document.documentElement.dataset.theme;document.documentElement.dataset.theme='light';
      const c=getComputedStyle(document.querySelector('[data-slid="798930"] .sl-pr')).color;document.documentElement.dataset.theme=th;
      const d=document.createElement('div');d.innerHTML=sealedArt('booster','Prismatic Evolutions Booster','sv08.5','Évolutions Prismatiques');document.body.append(d);
      const z=d.querySelector('.slv-z'),tr=getComputedStyle(z).transform;d.remove();return [c,tr]})()""")
    s.check(r[0] == 'rgb(122, 82, 0)', f'ajouter : prix de la tuile en #7a5200 (clair) ({r[0]})')
    s.check(r[1] not in ('none', '') and abs(float(r[1].split('(')[1].split(',')[1]) + 0.0872) < 0.01, f'ajouter : logo du booster pivoté de −5° ({r[1]})')
    # pas de tuiles « Dernières extensions » : la liste triée par date les montrait déjà (choix de l'utilisateur, 16 déc.)
    s.check(pg.locator('#slres .ah-set').count() == 0, 'ajouter : pas de tuiles « Dernières extensions » au-dessus des produits')
    s.check(pg.is_hidden('#slNote'), 'ajouter : note « toutes langues confondues » repliée derrière la pastille « i »')
    pg.click('#slNoteI')
    s.check(pg.is_visible('#slNote') and 'toutes langues' in pg.inner_text('#slNote'), 'ajouter : la pastille « i » des résultats ouvre la note')
    # noms en français (16 déc.) : extension FR + terme courant ; fin inconnue → nom anglais entier
    s.check(shown(pg)[:3] == ['ETB Évolutions Prismatiques', 'Coffret Surprise Évolutions Prismatiques', 'Display Jungle']
            and shown(pg)[4] == 'Pikachu Tin', f'ajouter : noms français des produits courants, anglais sinon ({shown(pg)})')
    r = pg.evaluate("""[['Sv 10 Elite Trainer Box Case','sv08.5'],['Prismatic Evolutions 10 Elite Trainer Box Case','sv08.5'],
      ['Prismatic Evolutions Booster Box (36 Boosters)','sv08.5'],['EX Jungle Booster','base2'],['Prismatic Evolutions: Eevee 3-Pack Blister','sv08.5'],
      ['Prismatic Evolutions Ultra-Premium Collection','sv08.5'],['Prismatic Evolutions Booster Bundle','']].map(([n,s])=>sealedName(n,s))""")
    s.check(r == ['Sv 10 Elite Trainer Box Case', 'Carton de 10 ETB Évolutions Prismatiques', 'Display Évolutions Prismatiques (36 boosters)',
                  'Booster Jungle', 'Prismatic Evolutions: Eevee 3-Pack Blister', 'Coffret Ultra-Premium (UPC) Évolutions Prismatiques',
                  'Prismatic Evolutions Booster Bundle'], f'ajouter : traduction des noms, cas limites ({r})')
    r = pg.evaluate("""sealedFind({...sealedIdx,list:[{id:1,n:'Prismatic Evolutions 10 Elite Trainer Box Case',t:'etb',s:'sv08.5',d:'',p:null},
      {id:2,n:'Prismatic Evolutions Booster',t:'booster',s:'sv08.5',d:'',p:null}]},{q:'carton',type:'',set:'',sort:'new'}).map(p=>p.id)""")
    s.check(r == [1], f'ajouter : recherche par un mot du nom français seulement (« carton ») ({r})')
    typing(pg, 'ETB Évolutions Prismatiques')
    s.check(names(pg) == ['Prismatic Evolutions Elite Trainer Box'], f'ajouter : recherche par le nom FR de l\'extension ({names(pg)})')
    typing(pg, 'prismatic surp')
    s.check(names(pg) == ['Prismatic Evolutions Surprise Box'], f'ajouter : recherche par le nom anglais ({names(pg)})')
    typing(pg, 'jungle')
    s.check(names(pg) == ['Jungle Booster Box'], f'ajouter : recherche par extension ({names(pg)})')
    typing(pg, 'ungle')
    s.check(pg.locator('#slgrid').count() == 0 and 'Aucun' in pg.inner_text('#slres'), 'ajouter : un mot doit commencer un mot (« ungle » ne trouve rien)')
    typing(pg, '')
    pg.click('#slToggle'); pg.click('[data-slt="display"]')
    s.check(names(pg) == ['Jungle Booster Box'], f'ajouter : filtre par type ({names(pg)})')
    pg.click('[data-slt=""]'); pg.select_option('#slset', 'sv08.5')
    s.check(len(names(pg)) == 2 and pg.inner_text('#slCount') == '1', f'ajouter : filtre par extension, compteur de filtres ({names(pg)})')
    pg.select_option('#slsort', 'price')
    s.check(names(pg)[0] == 'Prismatic Evolutions Elite Trainer Box', 'ajouter : tri par prix')
    pg.select_option('#slset', ''); pg.select_option('#slsort', 'new')
    # ajout rapide puis Annuler
    pg.click('[data-sladd="798930"]')
    r = pg.evaluate("collection.filter(isSealed).map(e=>[e.kind,e.cardId,e.ptype,e.setName,e.qty,e.price&&e.price.value,e.status])")
    s.check(r == [['sealed', 'cm:798930', 'etb', 'Évolutions Prismatiques', 1, 144.81, 'owned']], f'ajouter : ajout rapide ({r})')
    s.check(pg.locator('[data-slid="798930"] .badge').inner_text() == '1', 'ajouter : pastille « 1 » sur la vignette')
    pg.click('[data-sladd="798930"]')
    s.check(pg.evaluate("collection.find(isSealed).qty") == 2, 'ajouter : second appui → quantité 2')
    pg.locator('.toast button').last.click()
    s.check(pg.evaluate("collection.find(isSealed).qty") == 1, 'ajouter : Annuler retire le dernier ajout')
    # langue de l'exemplaire (15 déc.) : même sélecteur que les cartes ; un ajout rapide dans une autre langue = un autre exemplaire
    s.check(pg.locator('#slLangSeg [data-sll="fr"].on').count() == 1, 'ajouter : sélecteur de langue, FR par défaut')
    s.check(pg.evaluate("collection.find(isSealed).lang") == 'fr', 'ajouter : ajout rapide dans la langue choisie (FR)')
    pg.click('#slLangSeg [data-sll="ja"]'); pg.wait_for_selector('#slLangSeg [data-sll="ja"].on')
    s.check(pg.evaluate("settings.cardLang") == 'ja', 'ajouter : la langue choisie est celle des cartes Pokémon (gardée)')
    pg.wait_for_selector('#slgrid .tile'); pg.click('[data-sladd="798930"]')
    r = pg.evaluate("collection.filter(isSealed).map(e=>[e.lang,e.qty]).sort()")
    s.check(r == [['fr', 1], ['ja', 1]], f'ajouter : un exemplaire japonais à part, le FR inchangé ({r})')
    s.check(pg.locator('[data-slid="798930"] .badge').inner_text() == '2', 'ajouter : pastille = toutes langues (2)')
    pg.locator('.toast button').last.click()
    s.check(pg.evaluate("collection.filter(isSealed).map(e=>e.lang)") == ['fr'], 'ajouter : Annuler retire l\'exemplaire japonais')
    pg.click('#slLangSeg [data-sll="fr"]'); pg.wait_for_selector('#slgrid .tile')
    # wishlist
    pg.click('[data-slwish="271900"]')
    s.check(pg.evaluate("collection.filter(e=>isSealed(e)&&e.status==='wish').length") == 1, 'ajouter : cœur → wishlist')
    pg.click('[data-slwish="271900"]')
    s.check(pg.evaluate("collection.filter(e=>isSealed(e)&&e.status==='wish').length") == 0, 'ajouter : second appui sur le cœur → retiré')
    # ajout détaillé
    pg.click('[data-slid="798947"] .nm')
    pg.wait_for_selector('.sl-page #slForm')
    r = [pg.inner_text('#shName'), pg.inner_text('.sl-page .sl-en') if pg.locator('.sl-page .sl-en').count() else '']
    s.check(r[0].startswith('Coffret Surprise Évolutions Prismatiques') and r[1] == 'Prismatic Evolutions Surprise Box',
            f'ajouter : fiche, nom français en titre et nom Cardmarket dessous ({r})')
    s.check(pg.locator('.sl-page .sl-hero .slv-art').count() == 1 and pg.locator('.sheet-cta #shCta').count() == 1
            and pg.locator('.sl-page .sh-tabs').count() == 0, 'ajouter : fiche comme une carte (pictogramme, barre d\'ajout, pas d\'onglets sans exemplaire)')
    s.check(pg.is_hidden('#slInfoMsg'), 'ajouter : « toutes langues confondues » replié derrière la pastille « i »')
    pg.click('#slInfo')
    s.check(pg.is_visible('#slInfoMsg') and 'toutes langues' in pg.inner_text('#slInfoMsg'), 'ajouter : la pastille « i » dit « toutes langues confondues »')
    s.check(pg.locator('#slForm [data-fl="fr"].on').count() == 1, 'ajouter : langue de l\'exemplaire proposée (FR, celle choisie)')
    pg.click('#slForm [data-fl="en"]')
    pg.fill('#slForm [name=qty]', '3'); pg.fill('#slForm [name=buy]', '49.90'); pg.fill('#slForm [name=date]', '2026-11-02')
    pg.click('#shCta')
    r = pg.evaluate("(e=>[e.qty,e.buy,e.date,e.ptype,e.lang])(collection.find(e=>e.cardId==='cm:798947'))")
    s.check(r == [3, 49.9, '2026-11-02', 'coffret', 'en'], f'ajouter : langue, quantité, prix d\'achat et date ({r})')
    s.check(pg.locator('.sl-page #shTab_copy').count() == 1 and pg.locator('.sl-page h1 .sh-flag svg').count() == 1
            and '3' in pg.inner_text('#shPanC'), 'ajouter : après l\'ajout, onglet « Cet exemplaire » et drapeau anglais')
    pg.evaluate('closeModal()')
    s.check(not CALLS, f'ajouter : jamais d\'appel TCGdex pour un produit scellé ({len(CALLS)})')
    # retour aux cartes
    pg.click('[data-kind="cards"]')
    s.check(pg.locator('#sq').count() == 1 and pg.evaluate("settings.addKind") == 'cards', 'ajouter : « Cartes » revient à la recherche de cartes')
    s.errors(pg, 'ajouter'); ctx.close()
    # Magic : pas de sélecteur
    ctx, pg = s.page(settings={'addKind': 'sealed', 'game': 'mg', 'games': {'mg': True}}, hash='add')
    s.check(pg.locator('.kindseg').count() == 0, 'ajouter : pas de sélecteur pour Magic')
    ctx.close()
    # petits écrans, anglais
    for vw in (320, 412, 1366):
        ctx, pg = sealed_view(s, vw=vw, settings={'lang': 'en'})
        pg.wait_for_selector('#slgrid .tile')
        over = pg.evaluate("document.documentElement.scrollWidth-innerWidth")
        s.check(over <= 0, f'ajouter {vw} px : rien ne dépasse en largeur ({over} px)')
        out = pg.evaluate("""[...document.querySelectorAll('#slgrid .sl-tile')].flatMap(t=>{const r=t.getBoundingClientRect();
          return [...t.querySelectorAll('.nm,.meta,.slv-band,.img')].filter(x=>{const q=x.getBoundingClientRect();return q.width>0&&(q.left<r.left-1||q.right>r.right+1)})
          .map(x=>x.className)})""")
        s.check(not out, f'ajouter {vw} px : nom, type et extension restent dans leur vignette ({out[:3]})')
        # le bandeau de chaque dessin reste dans le carré, même avec un nom d'extension long (12 types)
        band = pg.evaluate("""(()=>{const w=document.querySelector('#slgrid .slv').offsetWidth,d=document.createElement('div');d.style.cssText=`position:fixed;left:0;top:0;width:${w}px`;
          document.body.append(d);
          const r=['X Case','Booster Box','Elite Trainer Box','Ultra-Premium Collection','Bundle','Mini Tin','Tin','Blister','Build & Battle','Deck','Booster','Collection']
          .map(v=>{d.innerHTML=sealedArt('',v,`x`,'Rivalités Destinées Méga Évolution');const q=d.firstChild.getBoundingClientRect(),
          b=d.querySelector('.slv-band').getBoundingClientRect();return b.left<q.left-1||b.right>q.right+1||b.top<q.top-1||b.bottom>q.bottom+1?v:''}).filter(Boolean);d.remove();return r})()""")
        s.check(not band, f'ajouter {vw} px : le bandeau de l’extension reste dans le dessin pour les 12 types ({band})')
        pg.click('#slNoteI')
        s.check(shown(pg)[0] == 'Prismatic Evolutions Elite Trainer Box', f'ajouter {vw} px : app en anglais → noms Cardmarket ({shown(pg)[:1]})')
        s.check('Sealed products' in pg.inner_text('.kindseg') and 'all languages' in pg.inner_text('#main'), f'ajouter {vw} px : textes anglais')
        hw = pg.eval_on_selector('#slgrid .sl-img', 'e=>{const r=e.getBoundingClientRect();return r.height/r.width}')
        s.check(hw <= 1.05, f'ajouter {vw} px : tuiles du scellé moins hautes que le format carte ({hw:.2f})')
        if vw == 1366:   # grand écran : extension et tri sur la ligne de la recherche, types juste dessous
            y = pg.evaluate("['#slq','#slset','#slsort','.sl-types'].map(x=>Math.round(document.querySelector(x).getBoundingClientRect().top))")
            s.check(abs(y[0] - y[1]) < 8 and abs(y[0] - y[2]) < 8 and y[3] > y[0] + 20, f'ajouter {vw} px : filtres sur la ligne de recherche, types dessous ({y})')
        if vw == 1366: s.check(pg.inner_text('#main h1') == 'Add a sealed product', f'ajouter {vw} px : titre de la vue ({pg.inner_text("#main h1")})')
        box = pg.locator('#slq').bounding_box()
        s.check(box and box['y'] + box['height'] < 915 * 0.45, f'ajouter {vw} px : champ de recherche en haut, jamais sous le clavier ({box and int(box["y"])})')
        s.errors(pg, f'ajouter {vw} px'); ctx.close()

def donnees(s):
    ctx, pg = s.page(coll=[], fakes={'api.tcgdex.net': tcgdex_no_cm})
    r = pg.evaluate("""(()=>{const ok=cleanEntry({uid:'a',kind:'sealed',cardId:'cm:12',ptype:'nimporte',variant:'holo',grade:{co:'PSA',g:'10'},
      gc:{x:1},image:'https://x',piege:'<img>',lang:'ja',name:'Produit',qty:2});
      const bad=cleanEntry({uid:'b',kind:'sealed',cardId:'sv01-001',name:'x'}),bad2=cleanEntry({uid:'c',kind:'sealed',cardId:'cm:12<script>',name:'x'});
      const other=cleanEntry({uid:'d',kind:'autre',cardId:'sv01-001',name:'x'});
      const de=cleanEntry({uid:'e',kind:'sealed',cardId:'cm:13',name:'x',lang:'de'}),en=cleanEntry({uid:'f',kind:'sealed',cardId:'cm:14',name:'x',lang:'en'});
      return [Object.keys(ok).sort(),ok.ptype,ok.lang,bad,bad2&&bad2.cardId,'kind' in other,de.lang,en.lang]})()""")
    lg = pg.evaluate("""sealedPrep({d:'2026-12-12',x:{a:['A','A','2020-01-01','https://evil.example/x','fr/../x'],b:['B','B','','fr/sv/sv01',7]},p:[]}).x""")
    s.check(lg['a'][3:] == ['', ''] and lg['b'][3:] == ['fr/sv/sv01', ''], f'donnees : logo d\'extension accepté seulement en chemin TCGdex court ({lg})')
    s.check(r[0] == sorted(['uid', 'kind', 'cardId', 'lang', 'name', 'setName', 'ptype', 'status', 'qty', 'hist']), f'donnees : champs inconnus rejetés ({r[0]})')
    s.check(r[1] == 'coffret', f'donnees : type inconnu → coffret ({r[1]})')
    # langue de l'exemplaire (15 déc.) : FR / EN / JA gardées, toute autre → FR
    s.check(r[2] == 'ja' and r[7] == 'en' and r[6] == 'fr', f'donnees : langue gardée (ja, en), langue inconnue → FR ({r[2]}, {r[7]}, {r[6]})')
    s.check(r[3] is None and r[4] in (None, 'cm:12script'), f'donnees : id qui n\'est pas « cm:<nombre> » → refusé ({r[3]}, {r[4]})')
    s.check(r[4] is None, f'donnees : id piégé refusé ({r[4]})')
    s.check(r[5] is False, 'donnees : kind inconnu effacé (carte ordinaire)')
    ctx.close()
    # prix de la nuit appliqué à l'actualisation, TCGdex jamais appelé pour le scellé
    CALLS.clear()
    coll = [entry(1), {'uid': 's1', 'kind': 'sealed', 'cardId': 'cm:798930', 'lang': 'fr', 'name': 'ETB', 'setName': '', 'ptype': 'etb', 'status': 'owned',
                       'qty': 1, 'price': {'value': 100, 'updated': '2026-12-01'}, 'hist': []}]
    ctx, pg = s.page(coll=coll, fakes={'api.tcgdex.net': tcgdex_no_cm})
    pg.route('**/data/scelle-pk.json', serve_file(FILE))
    pg.evaluate("refreshPrices(true)"); pg.wait_for_function("!refreshing", timeout=20000)
    r = pg.evaluate("(e=>[e.price.value,e.price.updated,e.setName,e.hist.length])(collection.find(isSealed))")
    s.check(r == [144.81, '2026-12-12', 'Évolutions Prismatiques', 1], f'donnees : prix et extension repris du fichier de la nuit ({r})')
    s.check(not CALLS, f'donnees : aucun appel TCGdex pour le scellé ({CALLS[:1]})')
    s.errors(pg, 'donnees actualisation'); ctx.close()
    # hors ligne : première ouverture sans fichier → message clair ; fichier déjà gardé → liste
    ctx, pg = sealed_view(s, file=None)
    pg.wait_for_selector('#slres .empty')
    s.check('réseau' in pg.inner_text('#slres') or 'connecte' in pg.inner_text('#slres'), f'donnees : fichier injoignable → message ({pg.inner_text("#slres")[:60]})')
    s.errors(pg, 'donnees hors ligne', journal=False); ctx.close()
    ctx, pg = sealed_view(s)
    pg.wait_for_selector('#slgrid .tile'); pg.wait_for_timeout(300)
    pg.unroute('**/data/scelle-pk.json'); pg.route('**/data/scelle-pk.json', lambda r: r.abort())
    pg.reload(); s.ready(pg); pg.evaluate("location.hash='#add'")
    pg.wait_for_selector('#slgrid .tile, #slres .empty')
    s.check(pg.locator('#slgrid .tile').count() == 5, 'donnees : liste gardée sur l\'appareil, affichée sans réseau')
    s.errors(pg, 'donnees liste gardée', journal=False); ctx.close()
    # fichier mal formé : refusé, message
    ctx, pg = sealed_view(s, file={'p': 'cassé'})
    pg.wait_for_selector('#slres .empty')
    s.check(pg.locator('#slgrid').count() == 0, 'donnees : fichier mal formé refusé')
    s.errors(pg, 'donnees fichier cassé', journal=False); ctx.close()

def ancienne(s):
    # version publiée juste avant l'arrivée du scellé (parent du commit qui a créé js/scelle.js, sinon main actuel)
    try:
        first = subprocess.run(['git', '-C', ROOT, 'log', '--diff-filter=A', '--format=%H', '--', 'js/scelle.js'], capture_output=True, text=True, check=True).stdout.split()
        ref = (first[-1] + '~1') if first else 'HEAD'
        tar = subprocess.run(['git', '-C', ROOT, 'archive', ref], capture_output=True, check=True).stdout
    except subprocess.CalledProcessError:
        raise SystemExit('version précédente absente : copie courte du dépôt, lancer git fetch --unshallow')
    d = tempfile.mkdtemp(prefix='gv-old-')
    subprocess.run(['tar', '-x', '-C', d], input=tar, check=True)
    s.check(not os.path.exists(f'{d}/js/scelle.js'), 'ancienne : la version testée n\'a pas encore le scellé')
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(type('Q', (http.server.SimpleHTTPRequestHandler,), {'log_message': lambda *a: None}), directory=d))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    sealed = {'uid': 's1', 'kind': 'sealed', 'cardId': 'cm:798930', 'lang': 'fr', 'name': 'Prismatic Evolutions Elite Trainer Box', 'setId': 'sv08.5',
              'setName': 'Évolutions Prismatiques', 'ptype': 'etb', 'status': 'owned', 'qty': 2, 'buy': 120, 'date': '2026-12-01', 'added': 1, 'upd': 1,
              'price': {'value': 144.81, 'updated': '2026-12-12'}, 'hist': [{'d': '2026-12-12', 'v': 144.81}]}
    wish = {**sealed, 'uid': 's2', 'cardId': 'cm:271900', 'name': 'Jungle Booster Box', 'status': 'wish', 'ptype': 'display'}
    ctx = s.b.new_context(viewport={'width': 412, 'height': 915}, service_workers='block')
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    origin = f'http://127.0.0.1:{srv.server_port}'
    def router(route):
        u = route.request.url
        if u.startswith(origin): return route.continue_()
        if 'api.tcgdex.net' in u: return tcgdex_no_cm(route)
        if 'assets.tcgdex.net' in u: return card_pictures(route)
        return route.abort()
    pg.route('**/*', router)
    st = {'pf_tour': 1, 'pf_news': 99, 'pf_settings': {'lang': 'fr', 'lastRefresh': 9e12}, 'pf_collection': [entry(1), sealed, wish]}
    pg.add_init_script('if(!sessionStorage.getItem("seeded")){sessionStorage.setItem("seeded",1);' +
                       ''.join(f'localStorage.setItem({json.dumps(k)},{json.dumps(json.dumps(v))});' for k, v in st.items()) + '}window.Chart=class{destroy(){}update(){}};')
    pg.goto(origin + '/index.html#collection')
    pg.wait_for_function('!document.getElementById("splash")', timeout=20000)
    pg.wait_for_timeout(500)
    s.check(pg.locator('#main .tile, #main [data-open]').count() >= 2, 'ancienne : la Collection s\'affiche avec le produit scellé')
    pg.evaluate("location.hash='#wishlist'"); pg.wait_for_timeout(400); pg.evaluate("location.hash='#evolution'"); pg.wait_for_timeout(400)
    pg.evaluate("refreshPrices(true)"); pg.wait_for_function("!refreshing", timeout=20000)
    r = pg.evaluate("collection.filter(e=>e.kind==='sealed').map(e=>[e.cardId,e.qty,e.price&&e.price.value,e.ptype])")
    s.check(r == [['cm:798930', 2, 144.81, 'etb'], ['cm:271900', 2, 144.81, 'display']], f'ancienne : exemplaires gardés tels quels après une actualisation ({r})')
    r = pg.evaluate("(()=>{const a=collection.find(e=>e.uid==='s1');const m=mergeEntry({...a,qty:3,upd:9e12},{...a});return [m.kind,m.qty,m.cardId]})()")
    s.check(r == ['sealed', 3, 'cm:798930'], f'ancienne : la synchro garde le type « scellé » ({r})')
    s.check(not errs, 'ancienne : aucune erreur de script' + ('' if not errs else ' — ' + ' | '.join(errs)[:300]))
    ctx.close(); srv.shutdown()

SEALED = {'uid': 's1', 'kind': 'sealed', 'cardId': 'cm:798930', 'lang': 'fr', 'name': 'Prismatic Evolutions Elite Trainer Box', 'setId': 'sv08.5',
          'setName': 'Évolutions Prismatiques', 'ptype': 'etb', 'status': 'owned', 'qty': 2, 'buy': 100, 'date': '2026-11-02', 'added': 5, 'upd': 5,
          'price': {'value': 144.81, 'updated': '2026-12-12'}, 'hist': [{'d': '2026-12-01', 'v': 130}, {'d': '2026-12-12', 'v': 144.81}]}
SEALED_W = {**SEALED, 'uid': 's2', 'cardId': 'cm:271900', 'name': 'Jungle Booster Box', 'setId': 'base2', 'setName': 'Jungle', 'ptype': 'display',
            'status': 'wish', 'qty': 1, 'buy': 0, 'price': {'value': 9000, 'updated': '2026-12-12'}}

def collection_(s):
    coll = [entry(1), entry(2), SEALED, SEALED_W]
    for vw in (320, 412):
        ctx, pg = s.page(vw=vw, coll=coll, fakes={'api.tcgdex.net': tcgdex_no_cm})
        tile = pg.locator('[data-uid="s1"]')
        s.check(tile.locator('.slv-art[src="scelle-svg/etb.svg"]').count() == 1 and 'ETB' in tile.inner_text() and 'Évolutions Prismatiques' in tile.inner_text(),
                f'collection {vw} px : vignette du scellé avec dessin, type et extension')
        out = pg.evaluate("""(t=>{const r=t.getBoundingClientRect();return [...t.querySelectorAll('.nm,.meta,.slv-band')].filter(x=>{const q=x.getBoundingClientRect();
          return q.right>r.right+1})})(document.querySelector('[data-uid="s1"]')).length""")
        s.check(out == 0 and pg.evaluate('document.documentElement.scrollWidth-innerWidth') <= 0, f'collection {vw} px : rien ne déborde')
        s.errors(pg, f'collection {vw} px'); ctx.close()
    ctx, pg = s.page(coll=coll, fakes={'api.tcgdex.net': tcgdex_no_cm})
    n = lambda: pg.locator('#cgrid [data-uid]').count()
    s.check(n() == 3, f'collection : 2 cartes + 1 scellé ({n()})')
    pg.click('[data-ckf="sealed"]')
    s.check(n() == 1, f'collection : filtre « Scellé » ({n()})')
    pg.click('[data-ckf="cards"]')
    s.check(n() == 2 and pg.locator('[data-uid="s1"]').count() == 0, f'collection : filtre « Cartes » ({n()})')
    pg.click('[data-ckf=""]')
    s.check(pg.locator('[data-cgf="none"]').count() == 1, 'collection : filtre de gradation toujours là pour les cartes')
    pg.click('[data-cgf="none"]')
    s.check(pg.locator('[data-uid="s1"]').count() == 0, 'collection : le scellé n\'est jamais « pas encore vérifié » pour la gradation')
    pg.click('[data-cgf=""]')
    # fiche du produit (15 déc. : comme la fiche d'une carte)
    pg.wait_for_timeout(800)   # fichier du scellé lu au démarrage (prix de la nuit) : le logo apparaît dans la vignette
    s.check(pg.locator('[data-uid="s1"] .slv-logo').count() == 1, 'collection : logo de l\'extension dans la vignette du produit')
    s.check(pg.inner_text('[data-uid="s1"] .nm') == 'ETB Évolutions Prismatiques', f'collection : nom français du produit ({pg.inner_text("[data-uid=\"s1\"] .nm")!r})')
    pg.click('[data-uid="s1"] .nm')
    pg.wait_for_selector('.sl-page')
    s.check(pg.locator('.sl-page .sl-hero .slv-logo[src$="fr/sv/sv08.5/logo.webp"]').count() == 1, 'collection : logo de l\'extension dans la fiche')
    s.check(pg.locator('.sl-page #shTab_copy[aria-selected="true"]').count() == 1, 'collection : produit possédé → onglets, « Cet exemplaire » ouvert')
    txt = pg.inner_text('#shPanC')
    s.check('289,62' in txt and '200,00' in txt and '+89,62' in txt and '2 nov' in txt, f'collection : exemplaire avec valeur, payé, gain et date ({txt[:160]!r})')
    s.check(pg.locator('.sl-page .gc-top, .sl-page [data-gc], .sl-page .slab-f').count() == 0 and 'v_undefined' not in pg.inner_text('.sl-page')
            and 'gradation' not in pg.inner_text('.sl-page').lower(), 'collection : ni version, ni gradation dans la fiche du scellé')
    s.check(pg.locator('.sl-page h1 .sh-flag svg').count() == 1, 'collection : drapeau de la langue de l\'exemplaire dans la fiche')
    pg.click('#shTab_mkt')
    txt = pg.inner_text('#shPanM')
    s.check('144,81' in txt and '12 déc' in txt, f'collection : onglet « Marché », prix estimé et sa date ({txt[:120]!r})')
    pg.click('#slInfo')
    s.check('toutes langues' in pg.inner_text('#slInfoMsg'), 'collection : pastille « i » toutes langues confondues')
    href = pg.get_attribute('.sl-page a.sl-cm', 'href')
    s.check(href and 'Pokemon/Products/Search' in href and 'Prismatic' in href, f'collection : lien Cardmarket du produit ({href})')
    eb = pg.get_attribute('.sl-page a.sh-sold', 'href') or ''
    from urllib.parse import unquote
    s.check('LH_Sold=1' in eb and 'Évolutions Prismatiques' in unquote(eb) and 'ETB' in unquote(eb), f'collection : ventes eBay du produit FR, nom FR ({unquote(eb)[:120]})')
    pg.click('#shHist')
    pg.wait_for_selector('.sl-page .sh-hist', timeout=10000)
    s.check(pg.locator('.sl-page .sh-hist').count() == 1, 'collection : historique des prix dans la fiche')
    pg.click('#shTab_copy'); pg.click('[data-sledit="s1"]'); pg.wait_for_selector('#slEditF')
    s.check(pg.locator('#slEditF [data-fl="fr"].on').count() == 1, 'collection : Modifier propose la langue actuelle (FR)')
    pg.click('#slEditF [data-fl="ja"]')
    pg.fill('#slEditF [name=qty]', '4'); pg.fill('#slEditF [name=buy]', '110'); pg.fill('#slEditF [name=notes]', 'Sous blister')
    pg.click('#slEditF [type=submit]')
    r = pg.evaluate("(e=>[e.qty,e.buy,e.notes,e.lang])(collection.find(x=>x.uid==='s1'))")
    s.check(r == [4, 110, 'Sous blister', 'ja'], f'collection : Modifier langue, quantité, achat et notes ({r})')
    pg.wait_for_selector('.sl-page')
    s.check(pg.locator('.sl-page h1 .sh-flag svg circle').count() == 1, 'collection : drapeau japonais après la modification')
    pg.click('[data-sldel="s1"]')
    s.check(pg.evaluate("collection.some(x=>x.uid==='s1')") is False, 'collection : Supprimer')
    pg.locator('.toast button').last.click()
    s.check(pg.evaluate("collection.some(x=>x.uid==='s1')") is True, 'collection : Annuler remet le produit')
    pg.evaluate('closeModal()')
    # wishlist : « Ajouter à ma collection » passe le produit de la wishlist à la collection (comme une carte), Annuler remet la wishlist
    pg.evaluate("openEntry('s2')"); pg.wait_for_selector('.sheet-cta #shCta')
    s.check(pg.locator('.sl-page .sh-wish #shPrio').count() == 1 and pg.locator('.sl-page #slForm').count() == 0, 'collection : produit de la wishlist, priorité, formulaire replié')
    pg.click('#shPrio')
    s.check(pg.evaluate("collection.find(x=>x.uid==='s2').prio") is True, 'collection : étoile de priorité dans la fiche')
    pg.click('#shCta'); pg.wait_for_selector('#slForm'); pg.click('#shCta')
    r = pg.evaluate("[collection.some(x=>x.uid==='s2'),collection.filter(x=>x.cardId==='cm:271900'&&x.status==='owned').length]")
    s.check(r == [False, 1], f'collection : ajout depuis la wishlist → retiré de la wishlist, 1 exemplaire ({r})')
    pg.locator('.toast button').last.click()
    r = pg.evaluate("[collection.find(x=>x.uid==='s2')?.status,collection.filter(x=>x.cardId==='cm:271900'&&x.status==='owned').length]")
    s.check(r == ['wish', 0], f'collection : Annuler remet le produit dans la wishlist ({r})')
    pg.evaluate('closeModal()')
    # Valeur
    pg.evaluate("location.hash='#evolution'"); pg.wait_for_selector('.ev-cost')
    cost = pg.inner_text('.ev-cost')
    s.check('dont scellé' in cost and '579,24' in cost, f'collection : Valeur « dont scellé » ({cost!r})')
    s.check(pg.locator('.ev-car .slv-mini').count() >= 1, 'collection : dessin du scellé dans les meilleures valeurs')
    # export tableur
    with pg.expect_download() as dl:
        pg.evaluate("location.hash='#data'"); pg.wait_for_selector('#exCsv'); pg.click('#exCsv')
    csv = open(dl.value.path(), encoding='utf-8-sig').read().splitlines()
    head = csv[0].split(';'); ti = head.index('type')
    types = sorted(l.split(';')[ti].strip('"') for l in csv[1:])
    s.check(types == ['Carte', 'Carte', 'Scellé · Display', 'Scellé · ETB'], f'collection : colonne « type » de l\'export ({types})')
    s.errors(pg, 'collection'); ctx.close()
    # anglais, Mode Safe (prix masqués)
    ctx, pg = s.page(coll=coll, settings={'lang': 'en', 'hidePrices': True}, fakes={'api.tcgdex.net': tcgdex_no_cm})
    pg.click('[data-uid="s1"] .nm'); pg.wait_for_selector('.sl-page')
    txt = pg.inner_text('.sl-page')
    pg.click('#shTab_mkt'); txt += pg.inner_text('.sl-page')
    s.check(pg.locator('.sl-page .sh-price.safe').count() == 1 and pg.locator('.sl-page .sl-price').count() == 0,
            'collection : Mode Safe, encadré « prix masqués » à la place du prix (comme les cartes)')
    s.check('144' not in txt and '89' not in txt and 'This copy' in txt and 'Market' in txt, f'collection : Mode Safe, aucun prix dans la fiche, textes anglais ({txt[:160]!r})')
    s.errors(pg, 'collection Mode Safe'); ctx.close()

def alertes(s):
    # alerte posée depuis la fiche, puis déclenchée par le prix de la nuit ; wishlist : vignette avec cloche
    coll = [entry(1), {**SEALED, 'price': {'value': 150, 'updated': '2026-12-01'}}, SEALED_W]
    ctx, pg = s.page(coll=coll, fakes={'api.tcgdex.net': tcgdex_no_cm})
    pg.route('**/data/scelle-pk.json', serve_file(FILE))
    pg.evaluate("openEntry('s1')"); pg.wait_for_selector('[data-slbell="s1"]'); pg.click('[data-slbell="s1"]')
    pg.wait_for_selector('#alForm'); pg.click('[data-dir="below"]'); pg.fill('#alForm [name=price]', '145'); pg.click('#alForm [type=submit]')
    a = pg.evaluate("collection.find(x=>x.uid==='s1').alert")
    s.check(a and a['dir'] == 'below' and a['price'] == 145 and not a.get('hit'), f'alertes : alerte « ≤ 145 € » posée depuis la fiche ({a})')
    pg.evaluate("refreshPrices(true)"); pg.wait_for_function("!refreshing", timeout=20000)
    a = pg.evaluate("collection.find(x=>x.uid==='s1').alert")
    s.check(bool(a.get('hit')), f'alertes : prix de la nuit 144,81 € → alerte déclenchée ({a})')
    pg.evaluate("openEntry('s1')"); pg.wait_for_selector('[data-slbell="s1"]')
    s.check('145' in pg.inner_text('[data-slbell="s1"]'), 'alertes : le bouton de la fiche montre le seuil')
    pg.evaluate("closeModal();location.hash='#wishlist'"); pg.wait_for_selector('[data-uid="s2"]')
    w = pg.locator('[data-uid="s2"]')
    s.check(w.locator('.slv-art').count() == 1 and w.locator('[data-bell]').count() == 1, 'alertes : wishlist, vignette du scellé avec dessin et cloche')
    s.errors(pg, 'alertes'); ctx.close()

def extremes(s):
    # 1 500 cartes + 200 produits scellés, un nom très long, ×999 ; liste complète de 5 000 produits dans Ajouter
    coll = [entry(i) for i in range(1, 1501)]
    for i in range(200):
        coll.append({**SEALED, 'uid': f'x{i}', 'cardId': f'cm:{700000 + i}', 'name': ('Produit ' + 'très long ' * 30) if i == 0 else f'Produit {i}',
                     'qty': 999 if i == 1 else 1, 'ptype': SEALED_TYPES[i % 8], 'status': 'wish' if i % 10 == 0 else 'owned'})
    big = {**FILE, 'p': PRODUCTS + [[600000 + i, f'Produit généré {i} Booster Box', SEALED_TYPES[i % 8], 'sv08.5' if i % 3 else '', '2025-01-01', 1 + i % 50]
                                    for i in range(5000)]}
    ctx, pg = s.page(vw=320, coll=coll, fakes={'api.tcgdex.net': tcgdex_no_cm})
    s.check(pg.evaluate("collection.filter(isSealed).length") == 200, 'extrêmes : 200 produits scellés chargés')
    pg.click('[data-ckf="sealed"]')
    s.check(pg.locator('#cgrid [data-uid]').count() == 120, f'extrêmes : filtre « Scellé », première page de 120 vignettes ({pg.locator("#cgrid [data-uid]").count()})')
    s.check(pg.evaluate('document.documentElement.scrollWidth-innerWidth') <= 0, 'extrêmes : nom très long, rien ne déborde à 320 px')
    pg.evaluate("openEntry('x1')"); pg.wait_for_selector('.sl-page')
    s.check('999' in pg.inner_text('.sl-page'), 'extrêmes : ×999 dans la fiche')
    pg.evaluate("closeModal();location.hash='#evolution'"); pg.wait_for_selector('.ev-cost')
    s.check('dont scellé' in pg.inner_text('.ev-cost'), 'extrêmes : Valeur « dont scellé »')
    pg.route('**/data/scelle-pk.json', serve_file(big))
    pg.evaluate("sealedIdx=null;idb.set('sealed_pk',null)")   # la Collection a déjà lu la vraie liste (logos) : on veut la grosse
    pg.evaluate("settings.addKind='sealed';location.hash='#add'"); pg.wait_for_selector('#slgrid .tile', timeout=60000 if SLOW else 20000)
    t0 = pg.evaluate('performance.now()'); pg.fill('#slq', 'booster box'); pg.wait_for_function("/^5001\\D/.test(document.querySelector('#slres .muted')?.textContent||'')", timeout=20000)
    dt = pg.evaluate('performance.now()') - t0
    lim = 3000 if SLOW else 1000
    s.check(dt < lim, f'extrêmes : recherche dans 5 005 produits (5 001 trouvés, attente de 180 ms comprise) en moins de {lim} ms ({int(dt)} ms{", processeur ×6" if SLOW else ""})')
    s.check(pg.locator('#slgrid .tile').count() == 60, 'extrêmes : 60 vignettes par page')
    s.errors(pg, 'extrêmes'); ctx.close()

# Contrôle béton : textes cassés, débordement du texte (y compris coupé en silence), défilement de côté, prix visibles en Mode Safe
SCAN = """(root=>{const bad=[],W=innerWidth;
  const txt=root.innerText;
  for(const re of [/undefined/,/NaN/,/\\bnull\\b/,/\\b(sl|st|kind|add_k|ev|csv)_[a-z_]+\\b/,/(^|\\s)1 (exemplaires|copies|résultats)\\b/,/\\{[a-z]+\\}/])
    {const m=txt.match(re);if(m)bad.push('texte: '+m[0])}
  for(const el of root.querySelectorAll('*')){
    const r=el.getBoundingClientRect();if(!r.width||getComputedStyle(el).visibility==='hidden')continue;
    if(r.right>W+1&&!el.closest('.ev-car,.deals-row,.ah-sets'))bad.push('sort de l\\'écran: '+(el.className||el.tagName)+' '+Math.round(r.right));
    const cs=getComputedStyle(el),clip=cs.overflow!=='visible'||cs.overflowX!=='visible';
    // texte coupé : seulement les textes courts (boutons, pastilles, étiquettes), pas les noms longs prévus en points de suspension
    if(clip&&el.matches('button,.chip,.sh-fact dd,.sh-fact dt,.sh-pval,.meta,.ev-cost,.slv-band,.slv-b,label')&&el.scrollWidth>el.clientWidth+1
       &&!(el.matches('.meta')&&cs.textOverflow==='ellipsis'))bad.push('texte coupé: '+(el.className||el.tagName)+' «'+el.textContent.trim().slice(0,30)+'»');
  }
  for(const p of root.querySelectorAll('.modal,.mpad,#main'))if(p.scrollWidth>p.clientWidth+1)bad.push('défile de côté: '+(p.className||p.id));
  return bad})(document.body)"""

def combinaisons(s):
    coll = [entry(1), entry(2, name='Carte au nom ' + 'vraiment long ' * 8), {**SEALED, 'name': 'Produit ' + 'au nom très long ' * 12, 'qty': 999},
            {**SEALED_W, 'alert': {'dir': 'below', 'price': 8000}}, {**SEALED, 'uid': 's3', 'cardId': 'cm:880001', 'qty': 1, 'buy': 0, 'price': None, 'hist': [],
                                                                      'name': 'Pikachu Tin', 'ptype': 'tin', 'setId': '', 'setName': ''}]
    for vw in (320, 412, 1366):
        for theme in ('dark', 'light'):
            for lang in ('fr', 'en'):
                for safe in (False, True):
                    if (theme, lang) not in (('dark', 'fr'), ('light', 'en')) and vw != 320: continue   # toutes les combinaisons à 320 px, deux ailleurs
                    w = f'{vw} px {theme} {lang}{" Safe" if safe else ""}'
                    ctx, pg = s.page(vw=vw, coll=coll, settings={'theme': theme, 'lang': lang, 'hidePrices': safe}, fakes={'api.tcgdex.net': tcgdex_no_cm})
                    pg.route('**/data/scelle-pk.json', serve_file(FILE))
                    seen = []
                    def scan(where):
                        b = pg.evaluate(SCAN)
                        if safe:
                            # chaque morceau de texte, même à côté d'un bouton dans le même bloc (un prix collé à la pastille « i » échappait)
                            vis = pg.evaluate("""(()=>{const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT),out=[];let n;
                              while(n=w.nextNode()){const e=n.parentElement;if(/\\d[\\d\\s]*[,.]\\d\\d\\s?€|€\\s?\\d/.test(n.textContent)&&e
                                &&getComputedStyle(e).visibility!=='hidden'&&e.getBoundingClientRect().width>0)out.push(n.textContent.trim().slice(0,30))}return out})()""")
                            b += ['prix visible en Mode Safe: ' + v for v in vis]
                            dot = pg.evaluate("[...document.querySelectorAll('.meta')].map(e=>e.innerText.trim()).filter(x=>/·$/.test(x))")
                            b += ['« · » seul en fin de ligne en Mode Safe: ' + v for v in dot]
                        seen.extend(f'{where}: {x}' for x in b)
                    pg.click('[data-ckf="sealed"]') if pg.locator('[data-ckf="sealed"]').count() else None
                    scan('collection')
                    for u in ('s1', 's3'):
                        pg.evaluate(f"openEntry('{u}')"); pg.wait_for_selector('.sl-page'); pg.wait_for_timeout(150); scan('fiche ' + u)
                        if pg.locator('#shTab_mkt').count(): pg.click('#shTab_mkt'); pg.wait_for_timeout(100); scan('fiche marché ' + u)
                        if pg.locator('#slInfo').count(): pg.click('#slInfo'); scan('fiche « i » ' + u)
                        pg.evaluate('closeModal()')
                    pg.evaluate("location.hash='#wishlist'"); pg.wait_for_timeout(250); scan('wishlist')
                    pg.evaluate("location.hash='#evolution'"); pg.wait_for_timeout(250); scan('valeur')
                    pg.evaluate("settings.addKind='sealed';location.hash='#add'"); pg.wait_for_selector('#slgrid .tile')
                    if pg.locator('#slToggle').is_visible(): pg.click('#slToggle')   # grand écran : filtres toujours ouverts
                    scan('ajouter')
                    pg.click('#slgrid .tile .nm'); pg.wait_for_selector('.sl-page')
                    if not pg.locator('#slForm').count(): pg.click('#shCta')   # produit déjà possédé : formulaire replié
                    pg.wait_for_selector('#slForm'); scan('ajout détaillé'); pg.evaluate('closeModal()')
                    s.check(not seen, f'combinaisons {w} : textes, débordements, Mode Safe' + ('' if not seen else ' — ' + ' | '.join(seen)))
                    s.errors(pg, f'combinaisons {w}'); ctx.close()

def body(s, only):
    if only in (None, 'combinaisons'): combinaisons(s)
    if only in (None, 'alertes'): alertes(s)
    if only in (None, 'extremes'): extremes(s)
    if only in (None, 'collection'): collection_(s)
    if only in (None, 'ajouter'): ajouter(s)
    if only in (None, 'donnees'): donnees(s)
    if only in (None, 'ancienne'): ancienne(s)

SABOTAGES = {
    'langue-forcee': {'js': [("e.lang=SEALED_LANGS.includes(e.lang)?e.lang:'fr';", "e.lang='fr';")], 'only': 'donnees'},
    'langue-libre': {'js': [("e.lang=SEALED_LANGS.includes(e.lang)?e.lang:'fr';", "e.lang=e.lang||'fr';")], 'only': 'donnees'},
    'langue-par-defaut': {'js': [("cardId:'cm:'+p.id,lang:slLang(),", "cardId:'cm:'+p.id,lang:'fr',")], 'only': 'ajouter'},
    'rapide-toutes-langues': {'js': [("&&x.lang===L&&x.status!=='wish'", "&&x.status!=='wish'")], 'only': 'ajouter'},
    'form-langue-ignoree': {'js': [("      st.lang=slFormLang(f);\n", "")], 'only': 'ajouter'},
    'modif-langue': {'js': [("e.lang=slFormLang(f);e.qty=", "e.qty=")], 'only': 'collection'},
    'fiche-sans-drapeau': {'js': [("${esc(NM)} <span class=\"sh-flag\">${FLAGS[st.lang]}</span></h1>", "${esc(NM)}</h1>")], 'only': 'collection'},
    'ebay-sans-nom-fr': {'js': [("lang==='fr'&&P.sn?['pokemon',", "lang==='fr'&&false?['pokemon',")], 'only': 'collection'},
    'wish-reste': {'js': [("const wx=wishE();if(wx)drop(wx);", "const wx=null;")], 'only': 'collection'},
    'info-muette': {'js': [("q('#slInfoMsg').hidden=!st.info;", "")], 'only': 'ajouter'},
    'info-ouverte': {'js': [('<div class="sh-chkmsg" id="slInfoMsg" ${st.info?\'\':\'hidden\'}>', '<div class="sh-chkmsg" id="slInfoMsg">')], 'only': 'ajouter'},
    'sans-onglets': {'js': [("${cs.length?`<div class=\"sh-tabs\"", "${false?`<div class=\"sh-tabs\"")], 'only': 'collection'},
    'sans-priorite': {'js': [("q('#shPrio').onclick=()=>{w.prio=!w.prio;", "q('#shPrio').onclick=()=>{")], 'only': 'collection'},
    'debut-de-mot': {'js': [("return words.every(w=>hay.includes(' '+w));", "return words.every(w=>hay.includes(w));")], 'only': 'ajouter'},
    'sans-ext-fr': {'js': [("const hay=' '+norm([p.n,sealedName(p.n,p.s),st[0],st[1],t('st_'+p.t),p.t].join(' '))+' ';", "const hay=' '+norm([p.n,t('st_'+p.t),p.t].join(' '))+' ';")], 'only': 'ajouter'},
    'tri-date': {'js': [("const by={new:(a,b)=>(!a.s-!b.s)||b.d.localeCompare(a.d)||", "const by={new:(a,b)=>(!a.s-!b.s)||")], 'only': 'ajouter'},
    'asie-en-tete': {'js': [("const by={new:(a,b)=>(!a.s-!b.s)||", "const by={new:(a,b)=>")], 'only': 'ajouter'},
    'sans-annuler': {'js': [("toast(t('sl_added',{n:sealedName(p.n,p.s)}),{label:t('undo'),fn:()=>{undo();", "toast(t('sl_added',{n:sealedName(p.n,p.s)}),{label:t('undo'),fn:()=>{")], 'only': 'ajouter'},
    'achat-perdu': {'js': [("buy:b>0?Math.round(b*100)/100:0,", "")], 'only': 'ajouter'},
    'champs-libres': {'js': [("for(const k of Object.keys(e))if(!SEALED_KEYS.includes(k))delete e[k];", "")], 'only': 'donnees'},
    'id-libre': {'js': [("if(!/^cm:\\d{1,9}$/.test(String(e.cardId??'')))return null;", "")], 'only': 'donnees'},
    'via-tcgdex': {'js': [("collection.filter(e=>!e.manualCard&&!isSealed(e))", "collection.filter(e=>!e.manualCard)")], 'only': 'donnees'},
    'sans-cache': {'js': [("idb.set('sealed_pk',{ts:Date.now(),raw});", "")], 'only': 'donnees'},
    'fiche-carte': {'js': [("  if(isSealed(e))return openSealedSheet(e);", "")], 'only': 'collection'},
    'filtre-type': {'js': [("const kindOk=(e,k)=>!k||(k==='sealed')===isSealed(e);", "const kindOk=(e,k)=>true;")], 'only': 'collection'},
    'sans-dont-scelle': {'js': [("owned.some(isSealed)?` · <span class=\"ev-sealed\">", "false?` · <span class=\"ev-sealed\">")], 'only': 'collection'},
    'sans-type-csv': {'js': [("'manual','notes','type'];", "'manual','notes'];")], 'only': 'collection'},
    'plus-value': {'js': [("gain=c.buy>0&&v!=null?(v-c.buy)*qn:null", "gain=c.buy>0&&v!=null?(v-c.buy):null")], 'only': 'collection'},
    'safe-prix-fiche': {'js': [("    if(settings.hidePrices)return `<div class=\"sh-price safe\">🛡 ${t('safe_prices')}</div>`;\n", "")], 'only': 'collection'},
    'vignette-carte': {'js': [("${isSealed(e)?sealedArt(e.ptype,e.name,e.setId,e.setName):", "${false?sealedArt(e.ptype,e.name,e.setId,e.setName):")], 'only': 'collection'},
    'sans-cloche': {'js': [("m.querySelectorAll('[data-slbell]').forEach(b=>b.onclick=()=>openAlertSheet(b.dataset.slbell));", "")], 'only': 'alertes'},
    'alerte-sans-prix': {'js': [("  if(collection.some(isSealed))await loadSealed().then(sealedPrices).catch(()=>{});", "")], 'only': 'alertes'},
    'page-entiere': {'js': [("const list=sealedFind(d,S),shown=list.slice(0,S.page*SEALED_PAGE);", "const list=sealedFind(d,S),shown=list;")], 'only': 'extremes'},
    'qte-cachee': {'js': [('<div class="ev-nm"><span>${esc(x.e.name)}</span>', '<div><span>${esc(x.e.name)}</span>')], 'only': 'combinaisons'},
    'filtres-larges': {'css': '.cfilters:has(.sl-types){flex-wrap:nowrap!important}', 'only': 'ajouter'},
    'texte-undefined': {'js': [("const sealedType=ty=>t('st_'+ty);", "const sealedType=ty=>String(undefined);")], 'only': 'combinaisons'},
    'texte-coupe': {'css': '.sl-copy .sh-fact dd{white-space:nowrap;overflow:hidden;max-width:20px}', 'only': 'combinaisons'},
    'safe-visible': {'js': [("    if(settings.hidePrices)return `<div class=\"sh-price safe\">🛡 ${t('safe_prices')}</div>`;\n", ""),
                            ("<div class=\"sh-pval\">${fmtEur(v)}${info}</div>", "<div class=\"sh-pval\">${v.toFixed(2)+' €'}${info}</div>")], 'only': 'combinaisons'},
    'titre-carte': {'js': [("<h1 class=\"hide-m\">${t('sl_add_title')}</h1>", "<h1 class=\"hide-m\">${t('add_title')}</h1>")], 'only': 'ajouter'},
    'nom-anglais': {'js': [("const x=settings.lang==='fr'&&sealedIdx?.x?.[s];", "const x=false;")], 'only': 'ajouter'},
    'nom-melange': {'js': [(".replace('{n}',k[1]||'')}\n  return n;", ".replace('{n}',k[1]||'')}\n  return x[0]+' '+r;")], 'only': 'ajouter'},
    'nom-fr-en-anglais': {'js': [("const x=settings.lang==='fr'&&sealedIdx?.x?.[s];", "const x=sealedIdx?.x?.[s];")], 'only': 'ajouter'},
    'nom-sans-nombre': {'js': [(".replace('{n}',k[1]||'')", "")], 'only': 'ajouter'},
    'recherche-nom-fr': {'js': [("norm([p.n,sealedName(p.n,p.s),st[0]", "norm([p.n,st[0]")], 'only': 'ajouter'},
    'fiche-sans-nom-en': {'js': [("${NM!==P.n?`<div class=\"sl-en\">${esc(P.n)}</div>`:''}", "")], 'only': 'ajouter'},
    'collection-nom-en': {'js': [("${esc(isSealed(e)?sealedName(e.name,e.setId):e.name)}</div>", "${esc(e.name)}</div>")], 'only': 'collection'},
    'logo-absent': {'js': [("const v=sealedVis(ty,n),L=sealedLogo(s);", "const v=sealedVis(ty,n),L='';")], 'only': 'ajouter'},
    'vis-case-file': {'js': [("['case',/(?<!special )\\bcase$/i]", "['case',/\\bcase\\b/i]")], 'only': 'ajouter'},
    'vis-categorie': {'js': [("return SL_VIS_T[ty]||'gift'}", "return 'gift'}")], 'only': 'ajouter'},
    'sans-badge': {'css': '.slv-b{display:none!important}', 'only': 'ajouter'},
    'badge-mot': {'js': [("<span class=\"slv-b\">${t('slb_'+v)}</span>", "<span class=\"slv-b\">${v}</span>")], 'only': 'ajouter'},
    'zone-decalee': {'css': '.slv-etb .slv-z{left:10%!important}', 'only': 'ajouter'},
    'taille-bouge': {'css': '.slv{aspect-ratio:auto!important;height:auto!important}.sl-img>.slv{position:static!important}', 'only': 'ajouter'},
    'safe-point-seul': {'js': [('`<span class="money"> · <span class="sl-pr">', '` · <span class="money"><span class="sl-pr">')], 'only': 'combinaisons'},
    'bandeau-hors-dessin': {'css': '.slv-z{justify-content:flex-start!important}', 'only': 'ajouter'},
    'prix-couleur': {'css': '.sl-tile .meta .sl-pr{color:inherit!important}', 'only': 'ajouter'},
    'booster-droit': {'css': '.slv-booster .slv-z{transform:none!important}', 'only': 'ajouter'},
    'logo-sans-repli': {'js': [("settings.lang==='en'?v[4]||v[3]:v[3]||v[4]", "settings.lang==='en'?v[4]:v[3]")], 'only': 'ajouter'},
    'logo-casse-garde': {'js': [('alt="${esc(sn)}" loading="lazy" data-err="rm">', 'alt="${esc(sn)}" loading="lazy">')], 'only': 'ajouter'},
    'logo-et-texte': {'css': '.slv-z .slv-band{display:block!important}', 'only': 'ajouter'},
    'logo-non-filtre': {'js': [("const lg=v=>typeof v==='string'&&/^(fr|en)\\/\\w[\\w.-]*\\/\\w[\\w.-]*$/.test(v)?v:'';", "const lg=v=>v||'';")], 'only': 'donnees'},
    'logo-jamais-charge': {'js': [("if(!sealedIdx&&s&&!slLogoTry){slLogoTry=true;loadSealed().then(()=>render()).catch(()=>{})}", "")], 'only': 'collection'},
    'note-toujours-la': {'js': [("<p class=\"muted small\" id=\"slNote\" ${slNote?'':'hidden'}>", "<p class=\"muted small\" id=\"slNote\">")], 'only': 'ajouter'},
    'tuile-haute': {'css': '.sl-tile .sl-img{aspect-ratio:63/88!important}', 'only': 'ajouter'},
    'filtres-dessous': {'css': '.cf-panel:has(.sl-types){display:flex!important}', 'only': 'ajouter'},
    'debordement': {'css': '.sl-tile .nm{white-space:nowrap;overflow:visible;display:block;width:900px}', 'only': 'ajouter'},
}

if __name__ == '__main__':
    main('Produits scellés dans l\'app (scelle_app_t)', body, SABOTAGES)
