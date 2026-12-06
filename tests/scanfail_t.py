# Scan with a fake text reader in place of Tesseract (no camera, no network, no picture fingerprints).
#   python3 tests/scanfail_t.py [--slow] [--selftest] [--only fail|ok]
# fail: the reader returns noise (poor photo), for the 3 games × 340 / 390 / 1280: no raw reader text shown, tips +
#       « Take another photo » that reopens the camera of the right game, Magic noise never put in the search, nothing sideways
# ok  : the reader returns a good number / name: the card (or the search) is opened and the scan window is gone
import io, random
from PIL import Image
from commun import Suite, main

NOISE = 'a , xq ~ ;: 7l |'   # what a poor photo gives (no real word: never 3 letters in a row); « xq » must never be shown or put in the search
def photo():
    random.seed(4); im = Image.new('RGB', (420, 588))
    im.putdata([(random.randint(60, 200),) * 3 for _ in range(420 * 588)])
    b = io.BytesIO(); im.save(b, 'PNG'); return {'name': 'photo.png', 'mimeType': 'image/png', 'buffer': b.getvalue()}
PHOTO = photo()

# fake Tesseract: the answer depends on the scenario and on the characters allowed (name at the top = no list; number = list)
OCR = r"""window.Tesseract={createWorker:async()=>{let wl='';return{
  setParameters:async p=>{wl=p.tessedit_char_whitelist||''},terminate:async()=>{},
  recognize:async()=>{window.__ocrCalls=(window.__ocrCalls||0)+1;const sc=window.__scn||'noise',top=!wl;let tx='%s';
    if(sc==='pk')tx=top?'Carte 5  PV 60':'005/165';
    if(sc==='mg')tx=top?'Lightning Bolt':'%s';
    if(sc==='op')tx=top?'%s':'OP01-001';
    return{data:{text:tx}}}}}};
// the camera is not opened in a test: remember which file input was asked to open
HTMLInputElement.prototype.click=function(){if(this.type==='file'){window.__camera=this.id;return}return HTMLElement.prototype.click.call(this)};
""" % (NOISE, NOISE, NOISE)
GAMES = [('pk', '#scanInput', '#sq', 'scan_tips'), ('mg', '#mScan', '#mq', 'scan_mg_tips'), ('op', '#oScan', '#oq', 'scan_op_tips')]

def body(s, only):
    if only in (None, 'fail'): fail(s)
    if only in (None, 'ok'): ok(s)

def open_add(s, vw, vh, game, theme='dark', lang='fr'):
    ctx, pg = s.page(vw, vh, settings={'game': game, 'lang': lang, 'theme': theme}, coll=[], hash='add', init=OCR)
    return ctx, pg

def done(pg):   # the scan is over: no spinner left in the scan window, or the window is gone
    # document mode (2 Dec. 2026): this photo has no card outline, so the 4 corners are asked by hand; the test accepts the
    # rectangle offered (as a user tapping « Valider ») and the scan goes on
    for _ in range(3):
        pg.wait_for_function("!document.querySelector('#scanStatus')||!document.querySelector('#scanStatus .spin')", timeout=30000)
        pg.wait_for_timeout(300)
        b = pg.locator('[data-cgok], [data-anyway]')
        if not b.count(): return
        b.first.click()

def fail(s):
    for vw, vh, label in [(340, 640, 'small phone'), (390, 844, 'phone'), (1280, 800, 'PC')]:
        for game, inp, search, tips in GAMES:
            theme, lang = ('light', 'en') if vw == 390 else ('dark', 'fr')
            where = f'{label} {theme} {lang} | {game}'
            ctx, pg = open_add(s, vw, vh, game, theme, lang)
            try: pg.wait_for_selector(inp, state='attached', timeout=15000)
            except Exception: s.check(False, f'{where}: the photo button exists'); ctx.close(); continue
            pg.set_input_files(inp, PHOTO); pg.wait_for_selector('#scanStatus'); done(pg)
            st = pg.evaluate("document.querySelector('.modal')?.innerText||''")
            s.check(pg.evaluate('window.__ocrCalls||0') > 0, f'{where}: the fake reader was used')
            s.check(pg.evaluate("t('scan_fail')") in st or pg.evaluate("t('scan_rec_only')") in st, f'{where}: « card not identified » shown')
            s.check('xq' not in st and 'Texte lu' not in st and 'Text read' not in st, f'{where}: the raw reader text is not shown')
            s.check(pg.evaluate('k=>t(k)', tips) in st, f'{where}: tips shown')
            s.check('xq' not in (pg.evaluate(f"document.querySelector('{search}')?.value||''")), f'{where}: reader noise not put in the search')
            side = pg.evaluate("(()=>{const md=document.querySelector('.modal');return document.scrollingElement.scrollWidth>innerWidth+1||(md&&md.scrollWidth>md.clientWidth+1)})()")
            s.check(not side, f'{where}: nothing goes sideways')
            btn = pg.locator('[data-rescan]')
            if s.check(btn.count() == 1, f'{where}: « Take another photo » button'):
                btn.click(); pg.wait_for_timeout(300)
                s.check(pg.evaluate('window.__camera||""') == inp[1:], f'{where}: it reopens the camera of this game ({pg.evaluate("window.__camera||null")})')
                s.check(not pg.locator('#scanStatus').count(), f'{where}: the scan window is closed')
                # second scan in a row (a fresh photo): same behaviour, no leftover
                pg.set_input_files(inp, PHOTO); pg.wait_for_selector('#scanStatus'); done(pg)
                s.check(pg.locator('[data-rescan]').count() == 1, f'{where}: a second failed scan behaves the same')
            s.errors(pg, where)
            ctx.close()

def ok(s):
    T = lambda pg, k: pg.evaluate('k=>t(k)', k)
    # Pokémon: name + number read → the card opens
    ctx, pg = open_add(s, 390, 844, 'pk'); pg.evaluate("window.__scn='pk'")
    pg.wait_for_selector('#scanInput', state='attached'); pg.set_input_files('#scanInput', PHOTO); done(pg)
    pg.wait_for_timeout(800)
    s.check(not pg.locator('#scanStatus').count(), 'Pokémon good photo: the scan window is gone')
    q = pg.input_value('#sq')
    s.check('165' in q or 'carte' in q.lower(), f'Pokémon good photo: what was read is put in the search ({q})')
    s.check(pg.locator('#ov').count() == 1, 'Pokémon good photo: the card sheet opens')
    # 6 Dec.: card added right after the scan → « Check its centering? » offered (grading check, Yes / Later)
    pg.wait_for_selector('#shCta', timeout=15000); pg.wait_for_timeout(200); pg.click('#shCta'); pg.wait_for_timeout(400)
    s.check(pg.locator('.gc-ask [data-gcyes]').count() == 1, 'Pokémon good photo: card added → « Check its centering? » offered')
    s.errors(pg, 'Pokémon ok'); ctx.close()
    # Magic: no set code, but a real name at the top → put in the search
    ctx, pg = open_add(s, 390, 844, 'mg'); pg.evaluate("window.__scn='mg'")
    pg.wait_for_selector('#mScan', state='attached'); pg.set_input_files('#mScan', PHOTO); done(pg)
    s.check(not pg.locator('#scanStatus').count() and pg.input_value('#mq') == 'Lightning Bolt', f'Magic: name read → search « Lightning Bolt » ({pg.input_value("#mq")})')
    s.errors(pg, 'Magic ok', journal=False); ctx.close()
    # One Piece: card number read → search by number
    ctx, pg = open_add(s, 390, 844, 'op'); pg.evaluate("window.__scn='op'")
    pg.wait_for_selector('#oScan', state='attached'); pg.set_input_files('#oScan', PHOTO); done(pg)
    s.check(not pg.locator('#scanStatus').count() and pg.input_value('#oq') == 'OP01-001', f'One Piece: number read → search « OP01-001 » ({pg.input_value("#oq")})')
    s.errors(pg, 'One Piece ok', journal=False); ctx.close()

SABOTAGES = {
    'raw-text': {'js': [("if(!last)return{retry:true,r};\n      fail(r);return;",
                         "if(!last)return{retry:true,r};\n      fail(r);outEl.insertAdjacentText('afterbegin','Texte lu : '+top+' '+b1);return;")], 'only': 'fail'},
    'mg-noise': {'js': [('if(/\\p{L}{3,}/u.test(nm)){closeModal();apply(nm)', 'if(nm){closeModal();apply(nm)')], 'only': 'fail'},
    'wrong-camera': {'js': [("scanHelp(outEl,'scan_mg_tips','mScan',ui.adjust);", "scanHelp(outEl,'scan_mg_tips','scanInput',ui.adjust);")], 'only': 'fail'},
    'no-rescan': {'js': [("  outEl.querySelector('[data-rescan]').onclick=()=>{closeModal();", "  if(0)outEl.querySelector('[data-rescan]').onclick=()=>{closeModal();")], 'only': 'fail'},
    'sideways': {'css': '#scanOut{width:700px!important;white-space:nowrap}', 'only': 'fail'},
    'no-centering-offer': {'js': [('mo.disconnect();scanPickAt=Date.now();', 'mo.disconnect();')], 'only': 'ok'},
    'pk-not-opened': {'js': [('if(found.length===1)openCard(lang,found[0].c.id);', 'if(0)openCard(lang,found[0].c.id);')], 'only': 'ok'},
}

if __name__ == '__main__':
    main('Scan simulé (scanfail_t)', body, SABOTAGES)
