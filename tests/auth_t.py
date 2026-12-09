# Account windows with a fake Supabase server in the page (no real account, no network).
#   python3 tests/auth_t.py [--slow] [--selftest] [--only flows|layout]
# flows : login / sign-up / forgot password / new password / account deletion, each against a server that answers
#         ok, with an error, « address already used », « check your e-mail », network cut, or never (clock sped up)
# recovery: « forgot password » link (A1, 7 Dec.): the real events of the accounts library (INITIAL_SESSION, PASSWORD_RECOVERY)
#         from a fake client; the « new password » window stays on top of any other window, comes back after a reload,
#         closing it asks « keep the old password? »; a link that cannot end here (other browser, expired) says so;
#         « Change password » from the account window (success, error, network cut), FR / EN, 320 px
# layout: in every combination (340 / 390 / 1280 × dark / light × FR / EN): one main button, e-mail carried from one
#         window to the next, no keyboard opened by itself on a phone, windows placed at the top, nothing sideways
from commun import Suite, main, entry, BASE as BASE_URL

# The fake server: window.__mode decides the answer of the next call (ok, error, exists, confirm, offline, hang).
FAKE_SB = r"""()=>{
  window.__calls=[];
  const ans=async(name,ok)=>{window.__calls.push(name);const m=window.__mode||'ok';
    if(m==='hang')return new Promise(()=>{});
    if(m==='offline')throw new TypeError('Failed to fetch');
    if(m==='error')return {data:{},error:{message:name==='signIn'?'Invalid login credentials':'Something went wrong'}};
    if(m==='missing')return {data:null,error:{message:'Could not find the function public.delete_my_account',code:'PGRST202'}};
    return ok()};
  sb={auth:{
      signInWithPassword:()=>ans('signIn',()=>({data:{session:{}},error:null})),
      signUp:()=>ans('signUp',()=>{const m=window.__mode;
        if(m==='exists')return {data:{user:{id:'x',identities:[]},session:null},error:null};
        if(m==='confirm')return {data:{user:{id:'x',identities:[{}]},session:null},error:null};
        return {data:{user:{id:'x',identities:[{}]},session:{}},error:null}}),
      resetPasswordForEmail:()=>ans('reset',()=>({data:{},error:null})),
      updateUser:()=>ans('update',()=>({data:{},error:null})),
      signOut:async()=>({error:null}),onAuthStateChange:()=>{}},
    rpc:(n)=>ans('rpc:'+n,()=>({data:null,error:null})),
    from:()=>{const q={select:()=>q,eq:()=>q,maybeSingle:async()=>({data:null,error:null}),upsert:async()=>({error:null})};return q},
    functions:{invoke:async()=>({data:{}})}};
  // sped-up clock: the 20 s limit of the account forms happens after 1.2 s
  if(!window.__fastClock){window.__fastClock=1;const st=window.setTimeout;window.setTimeout=(f,d,...a)=>st(f,d>=20000?1200:d,...a)}
}"""
MSG = "s=>{const e=document.querySelector(s);return e?e.textContent.trim():null}"

def body(s, only):
    if only in (None, 'flows'): flows(s)
    if only in (None, 'recovery'): recovery(s)
    if only in (None, 'layout'): layout(s)

def settle(pg):   # the app's own history.back() after closing a window is over (see the reloads of recovery)
    pg.wait_for_function('!backPending&&!backInFlight&&!ignorePop', timeout=10000); pg.wait_for_timeout(200)

def flows(s):
    ctx, pg = s.page(1280, 800, coll=[entry(1), entry(2)])
    pg.evaluate(FAKE_SB)
    T = lambda k: pg.evaluate('k=>t(k)', k)
    def submit(form, mode, wait=True):
        pg.evaluate('m=>window.__mode=m', mode)
        pg.click(form + ' [type=submit]')
        if wait:   # the answer arrives: buttons unlocked again (or the window closed)
            pg.wait_for_function(f"!document.querySelector('{form}')||!document.querySelector('{form}').dataset.busy", timeout=15000)
            pg.wait_for_timeout(100)
    def refused(form, msg_sel, key, n):
        # refused before sending: the app's message, or the browser's own bubble (the field is marked invalid); nothing reaches the server
        m = pg.evaluate(MSG, msg_sel)
        native = pg.evaluate(f"!document.querySelector('{form}').checkValidity()")
        return (m == T(key) or native) and pg.evaluate('__calls.length') == n
    def unlocked(form):
        return pg.evaluate(f"[...document.querySelectorAll('{form} button')].every(b=>!b.disabled)")

    # ---- login ----
    pg.evaluate('openLogin()')
    pg.fill('#aForm [name=email]', 'a@b.fr'); pg.fill('#aForm [name=pwd]', 'motdepasse')
    submit('#aForm', 'hang', wait=False); pg.wait_for_timeout(250)
    s.check(pg.evaluate(MSG, '#aMsg') == T('auth_login'), 'login: « connexion en cours » shown while waiting')
    s.check(pg.evaluate("[...document.querySelectorAll('#aForm button')].every(b=>b.disabled)"), 'login: buttons locked while waiting (no double sending)')
    pg.wait_for_function("!document.querySelector('#aForm').dataset.busy", timeout=15000)
    s.check(pg.evaluate(MSG, '#aMsg') == T('err_timeout'), f'login: server never answers → timeout message ({pg.evaluate(MSG, "#aMsg")})')
    s.check(unlocked('#aForm'), 'login: buttons usable again after the timeout')
    submit('#aForm', 'error')
    s.check(pg.evaluate(MSG, '#aMsg') == T('err_login'), 'login: wrong password → clear message')
    submit('#aForm', 'offline')
    m = pg.evaluate(MSG, '#aMsg')
    s.check(bool(m) and m != T('err_login') and m != T('auth_login'), f'login: network cut → its own message, not the previous one ({m})')
    s.check(unlocked('#aForm'), 'login: buttons usable again after a network cut')
    pg.fill('#aForm [name=pwd]', '')
    n = pg.evaluate('__calls.length'); submit('#aForm', 'ok')
    s.check(pg.evaluate(MSG, '#aMsg') == T('err_fields_login') and pg.evaluate('__calls.length') == n, 'login: empty password → message, nothing sent')
    pg.fill('#aForm [name=pwd]', 'motdepasse'); submit('#aForm', 'ok')
    s.check(not pg.locator('#aForm').count(), 'login: success → window closed')

    # ---- sign-up ----
    pg.evaluate('openSignup("a@b.fr")')
    pg.fill('#uForm [name=pwd]', 'court'); pg.fill('#uForm [name=pwd2]', 'court')
    n = pg.evaluate('__calls.length'); submit('#uForm', 'ok')
    seen = pg.evaluate("[document.querySelector('#uMsg')?.textContent, document.querySelector('#uForm').checkValidity(), __calls.length, document.querySelector('#uForm [name=pwd]').value, document.querySelector('#uForm [name=pwd]').validity.tooShort]")
    s.check(refused('#uForm', '#uMsg', 'err_fields', n), f'sign-up: password under 8 characters → message, nothing sent (vu : {seen}, envois avant : {n})')
    pg.fill('#uForm [name=pwd]', 'motdepasse1'); pg.fill('#uForm [name=pwd2]', 'motdepasse2'); submit('#uForm', 'ok')
    s.check(pg.evaluate(MSG, '#uMsg') == T('err_pwd_match'), 'sign-up: the two passwords differ → message')
    pg.fill('#uForm [name=pwd2]', 'motdepasse1')
    submit('#uForm', 'exists')
    s.check(pg.evaluate(MSG, '#uMsg') == T('err_exists'), 'sign-up: address already used (server says « ok » without identity) → message')
    submit('#uForm', 'offline')
    s.check(pg.evaluate(MSG, '#uMsg') not in (None, '', T('err_exists'), T('auth_signup')) and unlocked('#uForm'), 'sign-up: network cut → message, buttons usable')
    submit('#uForm', 'hang')
    s.check(pg.evaluate(MSG, '#uMsg') == T('err_timeout') and unlocked('#uForm'), 'sign-up: no answer → timeout message, buttons usable')
    submit('#uForm', 'confirm')
    s.check(pg.evaluate(MSG, '#uMsg') == T('check_mail'), 'sign-up: e-mail confirmation needed → « check your mailbox »')
    s.check(pg.evaluate("[...document.querySelectorAll('#uForm input')].every(i=>i.disabled)&&document.querySelector('#uForm [type=submit]').hidden"),
            'sign-up: after « check your mailbox », the form cannot be sent twice')
    pg.evaluate('openSignup("c@d.fr")'); pg.fill('#uForm [name=pwd]', 'motdepasse1'); pg.fill('#uForm [name=pwd2]', 'motdepasse1')
    submit('#uForm', 'ok')
    s.check(not pg.locator('#uForm').count(), 'sign-up: success with a session → window closed')

    # ---- forgot password ----
    pg.evaluate('openForgot("a@b.fr")')
    submit('#fForm', 'ok')
    s.check(pg.evaluate(MSG, '#fMsg') == T('reset_sent'), 'forgot password: success → « e-mail sent »')
    submit('#fForm', 'offline')
    m = pg.evaluate(MSG, '#fMsg')
    s.check(m not in (None, '', T('reset_sent'), T('auth_send')), f'forgot password: network cut → error shown, not the old « sent » message ({m})')
    s.check(unlocked('#fForm'), 'forgot password: button usable again after a network cut')
    submit('#fForm', 'hang')
    s.check(pg.evaluate(MSG, '#fMsg') == T('err_timeout') and unlocked('#fForm'), 'forgot password: no answer → timeout message, button usable')
    pg.fill('#fForm [name=email]', 'pas-une-adresse'); n = pg.evaluate('__calls.length'); submit('#fForm', 'ok')
    s.check(refused('#fForm', '#fMsg', 'err_email', n), 'forgot password: invalid address → message')

    # ---- new password (link from the e-mail) ----
    pg.evaluate('openRecovery()')
    pg.fill('#rForm [name=pwd]', 'court'); n = pg.evaluate('__calls.length'); submit('#rForm', 'ok')
    s.check(refused('#rForm', '#rMsg', 'err_pwd_len', n), 'new password: too short → message')
    pg.fill('#rForm [name=pwd]', 'motdepasse')
    submit('#rForm', 'offline')
    s.check(pg.evaluate(MSG, '#rMsg') not in (None, '', T('auth_send')) and unlocked('#rForm'), 'new password: network cut → message shown, button usable')
    submit('#rForm', 'hang')
    s.check(pg.evaluate(MSG, '#rMsg') == T('err_timeout'), 'new password: no answer → timeout message')
    submit('#rForm', 'ok')
    s.check(not pg.locator('#rForm').count(), 'new password: success → window closed')

    # ---- account deletion ----
    pg.evaluate("user={id:'u1',email:'a@b.fr'};window.__mode='ok';renderShell();openAccount()")
    pg.wait_for_selector('#aDel'); pg.click('#aDel'); pg.wait_for_selector('#delWord')
    word = T('del_acc_word')
    s.check(pg.is_disabled('#delYes'), 'delete account: button locked before the word is typed')
    pg.fill('#delWord', word[:-1]); s.check(pg.is_disabled('#delYes'), 'delete account: an incomplete word keeps it locked')
    pg.fill('#delWord', word.lower()); s.check(not pg.is_disabled('#delYes'), 'delete account: the word in lower case is accepted')
    attrs = pg.evaluate("(()=>{const i=document.querySelector('#delWord'),cs=getComputedStyle(i),r=i.getBoundingClientRect();return {ac:i.getAttribute('autocorrect'),sp:i.getAttribute('spellcheck'),cap:i.getAttribute('autocapitalize'),comp:i.getAttribute('autocomplete'),fs:parseFloat(cs.fontSize),w:r.width,h:r.height}})()")
    s.check(attrs['ac'] == 'off' and attrs['sp'] == 'false' and attrs['comp'] == 'off', f'delete account: no auto-correction on the word field {attrs}')
    s.check(attrs['fs'] >= 14 and attrs['w'] >= 150 and attrs['h'] >= 32, f'delete account: word field readable {attrs}')
    pg.evaluate("window.__mode='missing'"); pg.click('#delYes')
    pg.wait_for_function("document.querySelector('#delMsg').textContent!=='…'", timeout=10000)
    s.check(pg.evaluate(MSG, '#delMsg') == T('del_acc_missing') and not pg.is_disabled('#delYes'), 'delete account: server function missing → explained, button usable')
    pg.evaluate("window.__mode='offline'"); pg.click('#delYes')
    pg.wait_for_function("document.querySelector('#delMsg').textContent!=='…'", timeout=10000)
    s.check(pg.evaluate(MSG, '#delMsg') == T('err_net'), 'delete account: network cut → message')
    s.check(pg.evaluate('!!user'), 'delete account: still signed in after a failure')
    pg.evaluate("window.__mode='ok'"); pg.click('#delYes')
    pg.wait_for_function('!user', timeout=10000)
    s.check(pg.evaluate('collection.length') == 2, 'delete account: signed out, the cards stay on this device')
    s.errors(pg, 'flows', journal=False)   # the failures provoked above are logged on purpose
    ctx.close()

# A fake accounts library installed before the app starts: the app builds its client with it and registers its listener,
# which the test then calls with the events the real library sends (window.__cb).
FAKE_CLIENT = r"""window.supabase={createClient:()=>{
  window.__calls=[];
  const ans=async(name,ok)=>{window.__calls.push(name);const m=window.__mode||'ok';
    if(m==='hang')return new Promise(()=>{});
    if(m==='offline')throw new TypeError('Failed to fetch');
    if(m==='error')return {data:{},error:{message:'New password should be different from the old password.'}};
    return ok()};
  return {auth:{onAuthStateChange:cb=>{window.__cb=cb;return {data:{subscription:{unsubscribe(){}}}}},
      updateUser:()=>ans('update',()=>({data:{},error:null})),resetPasswordForEmail:()=>ans('reset',()=>({data:{},error:null})),
      signInWithPassword:()=>ans('signIn',()=>({data:{session:{}},error:null})),signOut:async()=>({error:null})},
    rpc:async()=>({data:null,error:null}),
    from:()=>{const q={select:()=>q,eq:()=>q,delete:()=>q,maybeSingle:async()=>({data:null,error:null}),upsert:async()=>({error:null})};return q},
    functions:{invoke:async()=>({data:{}})}}}};
if(!window.__fastClock){window.__fastClock=1;const st=window.setTimeout;window.setTimeout=(f,d,...a)=>st(f,d>=20000?1200:d,...a)}"""
SESSION = "{user:{id:'u1',email:'a@b.fr'}}"

def recovery(s):
    T = None
    def setup(vw=412, vh=915, lang='fr', url=None, seed=None):
        ctx, pg = s.page(vw, vh, settings={'lang': lang}, coll=[entry(1)], init=FAKE_CLIENT, url=url, seed=seed)
        pg.wait_for_function('typeof window.__cb==="function"', timeout=10000)
        return ctx, pg
    shown = "!!document.querySelector('#modalRoot #rForm')"
    # ---- the link from the e-mail, opened where the request was made ----
    ctx, pg = setup()
    T = lambda k: pg.evaluate('k=>t(k)', k)
    pg.evaluate(f"__cb('INITIAL_SESSION',{SESSION});__cb('PASSWORD_RECOVERY',{SESSION})")
    pg.wait_for_timeout(400)
    s.check(pg.evaluate(shown), 'recovery: the « new password » window opens on the reset event')
    # windows that may open at the same moment (news, sync, a card…) never replace it
    pg.evaluate("openNews()"); pg.wait_for_timeout(100)
    s.check(pg.evaluate(shown), 'recovery: « Quoi de neuf ? » opened at the same moment does not replace it')
    pg.evaluate("openModal('<div class=\"mpad\"><h2 id=\"other\">X</h2></div>','sm')"); pg.wait_for_timeout(100)
    s.check(pg.evaluate(shown) and not pg.evaluate("!!document.getElementById('other')"), 'recovery: any other window opened by the app does not replace it')
    pg.evaluate("syncNow(true)"); pg.wait_for_timeout(500)
    s.check(pg.evaluate(shown), 'recovery: the first sync after the link leaves it open')
    # closing it without saving: confirmation, both ways
    for how, act in [('Escape', lambda: pg.keyboard.press('Escape')), ('✕', lambda: pg.click('#mclose')),
                     ('a tap beside it', lambda: pg.mouse.click(200, 880)), ('the back button', lambda: pg.go_back())]:
        if not pg.evaluate(shown):
            pg.evaluate("openRecovery()"); pg.wait_for_timeout(150)
        act(); pg.wait_for_timeout(350)
        ask = pg.evaluate("!!document.querySelector('#modalRoot #rKeep')&&!!document.querySelector('#modalRoot #rBack')")
        s.check(ask, f'recovery: closing with {how} asks « keep the old password? »')
        if ask:
            txt = pg.evaluate("document.querySelector('#modalRoot .modal').textContent")
            s.check(T('pwd_keep_q') in txt, f'recovery: the question is written in full ({how})')
            pg.click('#rBack'); pg.wait_for_timeout(150)
            s.check(pg.evaluate(shown), f'recovery: « choose a new one » brings the form back ({how})')
    # still there after a reload of the page (the flag lives in sessionStorage)
    # the app's own history moves (back / forward after closing a window) must be over first: on a 6× slower
    # processor they were still running and aborted the reload (net::ERR_ABORTED, Contrôle béton du 9 déc.)
    settle(pg); pg.reload(); s.ready(pg); pg.wait_for_function('typeof window.__cb==="function"', timeout=10000)
    pg.evaluate(f"__cb('INITIAL_SESSION',{SESSION})"); pg.wait_for_timeout(400)
    s.check(pg.evaluate(shown), 'recovery: after a reload, the « new password » window comes back')
    # keep the old password: closed for good, other windows work again
    pg.keyboard.press('Escape'); pg.wait_for_timeout(200); pg.click('#rKeep'); pg.wait_for_timeout(200)
    s.check(not pg.evaluate("!!document.getElementById('ov')"), 'recovery: « keep the old password » closes it')
    pg.evaluate("openModal('<div class=\"mpad\"><h2 id=\"other\">X</h2></div>','sm')")
    s.check(pg.evaluate("!!document.getElementById('other')"), 'recovery: other windows open normally afterwards')
    pg.evaluate("closeModal()"); settle(pg); pg.reload(); s.ready(pg); pg.wait_for_function('typeof window.__cb==="function"', timeout=10000)
    pg.evaluate(f"__cb('INITIAL_SESSION',{SESSION})"); pg.wait_for_timeout(400)
    s.check(not pg.evaluate(shown), 'recovery: after « keep the old password », a reload does not bring it back')
    # saving a new password ends it too
    pg.evaluate(f"__cb('PASSWORD_RECOVERY',{SESSION})"); pg.wait_for_timeout(300)
    pg.fill('#rForm [name=pwd]', 'court'); pg.click('#rForm [type=submit]'); pg.wait_for_timeout(150)
    short = pg.evaluate(MSG, '#rMsg') == T('err_pwd_len') or not pg.evaluate("document.querySelector('#rForm').checkValidity()")
    s.check(short and pg.evaluate(shown) and 'update' not in pg.evaluate('__calls'), 'recovery: too short → refused (message or browser bubble), window kept')
    pg.fill('#rForm [name=pwd]', 'motdepasse'); pg.evaluate("window.__mode='ok'"); pg.click('#rForm [type=submit]')
    pg.wait_for_function("!document.querySelector('#rForm')", timeout=10000)
    s.check(pg.evaluate("sessionStorage.getItem('pf_recov')") is None, 'recovery: a saved password ends the reset (nothing left to reopen)')
    s.check(pg.evaluate("[...document.querySelectorAll('.toast')].some(x=>x.textContent===t('pwd_changed'))"), 'recovery: success message shown')
    s.errors(pg, 'recovery: link in the same browser')
    ctx.close()

    # a brand-new device (empty collection, guided tour not seen): neither the tour nor « Quoi de neuf ? » covers the window
    # slow network: the library ends the link 2.5 s after the start (after the moment the tour would begin)
    ctx, pg = s.page(412, 915, settings={'lang': 'fr'}, coll=[], seed={'pf_tour': None, 'pf_news': None}, init=FAKE_CLIENT,
                     url=BASE_URL + '?code=abc123#collection')
    pg.wait_for_function('typeof window.__cb==="function"', timeout=10000); pg.wait_for_timeout(2500)
    pg.evaluate(f"history.replaceState(history.state,'',location.pathname+location.hash);__cb('INITIAL_SESSION',{SESSION});__cb('PASSWORD_RECOVERY',{SESSION})")
    pg.wait_for_timeout(600)
    s.check(pg.evaluate(shown) and not pg.evaluate("!!document.querySelector('.tour')"), 'recovery: on a new device, no guided tour over the « new password » window')
    ctx.close()

    # ---- the link opened in another browser (or expired): the library ignores the code without a word ----
    for lang in ('fr', 'en'):
        for logged, what in [(True, 'already signed in there'), (False, 'not signed in')]:
            ctx, pg = setup(url=BASE_URL + '?code=abc123#collection', lang=lang)
            pg.evaluate(f"__cb('INITIAL_SESSION',{SESSION if logged else 'null'})"); pg.wait_for_timeout(400)
            box = pg.evaluate("(()=>{const m=document.querySelector('#modalRoot .modal');return m?m.textContent:''})()")
            s.check(pg.evaluate("t('link_bad_d')") in box, f'{lang} | link in another browser, {what}: a clear message instead of silence')
            s.check('code=' not in pg.url, f'{lang} | link in another browser, {what}: the code is removed from the address')
            btn = '#lnkPwd' if logged else '#lnkAgain'
            s.check(pg.locator(btn).count() == 1, f'{lang} | link in another browser, {what}: button {btn} offered')
            if pg.locator(btn).count():
                pg.click(btn); pg.wait_for_timeout(200)
                s.check(pg.locator('#rForm' if logged else '#fForm').count() == 1, f'{lang} | link in another browser, {what}: {btn} opens the right window')
            s.errors(pg, f'{lang} | bad link {what}')
            ctx.close()
    ctx, pg = setup(url=BASE_URL + '?error=access_denied&error_code=otp_expired&error_description=Email+link+is+invalid+or+has+expired#collection')
    pg.evaluate("__cb('INITIAL_SESSION',null)"); pg.wait_for_timeout(400)
    s.check(pg.evaluate("!!document.querySelector('#modalRoot #lnkAgain')") and 'error_description' not in pg.url, 'expired link: message, address cleaned')
    ctx.close()
    ctx, pg = setup()
    pg.evaluate(f"__cb('INITIAL_SESSION',{SESSION})"); pg.wait_for_timeout(400)
    s.check(not pg.evaluate("!!document.getElementById('ov')"), 'ordinary start (no link in the address): no message')
    ctx.close()

    # ---- « Change password » from the account window, signed in ----
    for vw, vh, lang in [(320, 568, 'fr'), (320, 568, 'en'), (1366, 800, 'fr')]:
        where = f'change password {vw} {lang}'
        ctx, pg = setup(vw, vh, lang)
        pg.evaluate(f"__cb('INITIAL_SESSION',{SESSION})"); pg.wait_for_timeout(300)
        pg.evaluate("openAccount()"); pg.wait_for_selector('#aPwd', timeout=5000)
        pg.click('#aPwd'); pg.wait_for_selector('#rForm', timeout=5000); pg.wait_for_timeout(200)
        s.check(pg.evaluate("document.querySelector('#modalRoot h2').textContent") == pg.evaluate("t('pwd_change')"), f'{where}: window titled « change password »')
        geo = pg.evaluate("""(()=>{const md=document.querySelector('.modal'),i=document.querySelector('#rForm [name=pwd]'),r=i.getBoundingClientRect(),se=document.scrollingElement;
          return {top:md.getBoundingClientRect().top,ib:r.bottom,h:innerHeight,w:r.width,side:se.scrollWidth>innerWidth+1||md.scrollWidth>md.clientWidth+1,
            focus:document.activeElement&&document.activeElement.tagName,eye:!!document.querySelector('#rForm .pwdeye')}})()""")
        s.check(not geo['side'] and geo['w'] >= 150 and geo['eye'], f'{where}: field readable with its eye button, nothing sideways {geo}')
        if vw < 800:
            # a phone keyboard takes about half of the screen: the field must stay in the top part
            s.check(geo['ib'] < geo['h'] * 0.5 and geo['focus'] not in ('INPUT',), f'{where}: field in the top half (never under the keyboard), no keyboard by itself {geo}')
        pg.fill('#rForm [name=pwd]', 'nouveaumdp')
        for mode, want in [('error', None), ('offline', None), ('hang', 'err_timeout')]:
            pg.evaluate(f"window.__mode='{mode}'"); pg.click('#rForm [type=submit]')
            pg.wait_for_function("!document.querySelector('#rForm').dataset.busy", timeout=15000); pg.wait_for_timeout(100)
            m = pg.evaluate(MSG, '#rMsg')
            s.check(bool(m) and m != T('auth_send') and (want is None or m == pg.evaluate(f"t('{want}')")) and pg.evaluate(shown),
                    f'{where}: server {mode} → message shown, window kept ({m})')
        pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
        s.check(not pg.evaluate("!!document.getElementById('ov')"), f'{where}: closing it needs no confirmation (nothing pending)')
        pg.evaluate("openAccount()"); pg.wait_for_selector('#aPwd'); pg.click('#aPwd'); pg.wait_for_selector('#rForm')
        pg.fill('#rForm [name=pwd]', 'nouveaumdp'); pg.evaluate("window.__mode='ok'"); pg.click('#rForm [type=submit]')
        pg.wait_for_function("!document.querySelector('#rForm')", timeout=10000)
        s.check(pg.evaluate("[...document.querySelectorAll('.toast')].some(x=>x.textContent===t('pwd_changed'))"), f'{where}: success → message, window closed')
        s.errors(pg, where, journal=False)
        ctx.close()

def layout(s):
    combos = [(340, 640, 'small phone'), (390, 844, 'phone'), (1280, 800, 'PC')]
    for vw, vh, label in combos:
        for theme in ('dark', 'light'):
            for lang in ('fr', 'en'):
                where = f'{label} {theme} {lang}'
                ctx, pg = s.page(vw, vh, settings={'lang': lang, 'theme': theme}, coll=[])
                pg.evaluate(FAKE_SB)
                for name, js, form in [('login', 'openLogin()', '#aForm'), ('sign-up', 'openSignup()', '#uForm'), ('forgot', 'openForgot()', '#fForm'), ('new password', 'openRecovery()', '#rForm'), ('change password', 'recovSet(false);closeModal();openRecovery(true)', '#rForm')]:
                    pg.evaluate("if(typeof recovSet==='function')recovSet(false);closeModal()"); pg.evaluate(js); pg.wait_for_selector(form); pg.wait_for_timeout(250)
                    info = pg.evaluate(f"""(()=>{{const md=document.querySelector('.modal'),r=md.getBoundingClientRect(),se=document.scrollingElement;
                      const vis=e=>{{const q=e.getBoundingClientRect();return q.width>0&&q.height>0&&getComputedStyle(e).visibility!=='hidden'}};
                      return {{prim:[...md.querySelectorAll('.btn.primary')].filter(vis).length,top:r.top,h:innerHeight,
                        focus:document.activeElement&&document.activeElement.tagName,side:se.scrollWidth>innerWidth+1||md.scrollWidth>md.clientWidth+1,
                        out:[...md.querySelectorAll('*')].filter(e=>vis(e)&&(e.getBoundingClientRect().right>innerWidth+1||e.getBoundingClientRect().left<-1)).length}}}})()""")
                    s.check(info['prim'] == 1, f'{where} | {name}: one main button ({info["prim"]})')
                    s.check(not info['side'] and not info['out'], f'{where} | {name}: nothing goes sideways out of the screen')
                    if vw < 800:
                        s.check(info['focus'] not in ('INPUT', 'TEXTAREA'), f'{where} | {name}: no keyboard opened by itself on a phone')
                        s.check(info['top'] < info['h'] * 0.2, f'{where} | {name}: window placed at the top (keyboard leaves it visible) — top {int(info["top"])}')
                # the e-mail follows from one window to the next
                pg.evaluate('closeModal();openLogin()'); pg.fill('#aForm [name=email]', 'suivi@exemple.fr')
                pg.click('#aGoUp'); ok1 = pg.input_value('#uForm [name=email]') == 'suivi@exemple.fr'
                pg.click('#uGoIn'); ok2 = pg.input_value('#aForm [name=email]') == 'suivi@exemple.fr'
                pg.click('#aForgot'); ok3 = pg.input_value('#fForm [name=email]') == 'suivi@exemple.fr'
                pg.click('#fBack'); ok4 = pg.input_value('#aForm [name=email]') == 'suivi@exemple.fr'
                s.check(ok1 and ok2 and ok3 and ok4, f'{where}: e-mail carried login → sign-up → login → forgot → login ({ok1},{ok2},{ok3},{ok4})')
                if vw >= 800:
                    pg.evaluate('closeModal();openLogin()'); pg.wait_for_timeout(200)
                    s.check(pg.evaluate("document.activeElement&&document.activeElement.name==='email'"), f'{where}: on a PC the e-mail field gets the cursor')
                s.errors(pg, where)
                ctx.close()

SABOTAGES = {
    'no-timeout': {'js': [("new Promise((_,ko)=>setTimeout(()=>ko(new Error('timeout')),20000))", 'new Promise(()=>{})')], 'only': 'flows'},
    'stuck-button': {'js': [('finally{delete f.dataset.busy;btns.forEach(b=>b.disabled=false)}', 'finally{delete f.dataset.busy}')], 'only': 'flows'},
    'old-message': {'js': [("catch(e){logErr('auth: '+(e?.message||e),'auth');say(", "catch(e){logErr('auth: '+(e?.message||e),'auth');if(0)say(")], 'only': 'flows'},
    'exists-missed': {'js': [('!data.user.identities.length){', '!data.user.identities.length&&0){')], 'only': 'flows'},
    'email-lost': {'js': [("m.querySelector('#aGoUp').onclick=()=>openSignup(f.email.value.trim())", "m.querySelector('#aGoUp').onclick=()=>openSignup()")], 'only': 'layout'},
    'phone-keyboard': {'js': [("if(matchMedia('(hover: hover) and (pointer: fine)').matches)setTimeout(()=>(f.email.value?f.pwd:f.email).focus(),30);\n  f.onsubmit=ev=>{ev.preventDefault();say('');\n    if(!f.email.checkValidity()||!f.pwd.value)",
                                "setTimeout(()=>(f.email.value?f.pwd:f.email).focus(),30);\n  f.onsubmit=ev=>{ev.preventDefault();say('');\n    if(!f.email.checkValidity()||!f.pwd.value)")], 'only': 'layout'},
    'two-buttons': {'js': [("<button class=\"btn\" type=\"button\" id=\"fBack\">", "<button class=\"btn primary\" type=\"button\" id=\"fBack\">")], 'only': 'layout'},
    'recov-replaced': {'js': [("if(typeof recovBlocks==='function'&&recovBlocks(cls))", 'if(0)')], 'only': 'recovery'},
    'recov-no-ask': {'js': [("if(typeof recovGuard==='function'&&recovGuard(fromPop))return;", '')], 'only': 'recovery'},
    'recov-no-reload': {'js': [("else if(recovOn&&user)setTimeout(()=>openRecovery(),0);", '')], 'only': 'recovery'},
    'recov-tour': {'js': [('if(SHARED_TOKEN||recovOn||LINK_AT_BOOT)return;', 'if(SHARED_TOKEN)return;')], 'only': 'recovery'},
    'bad-link-silent': {'js': [('if(bad){cleanUrl();setTimeout(openBadLink,0)}', 'if(0){}')], 'only': 'recovery'},
    'pwd-error-ignored': {'js': [("if(error)throw error;if(!change)", "if(0)throw error;if(!change)")], 'only': 'recovery'},
    'delete-unlocked': {'js': [("yes.disabled=w.value.trim().toUpperCase()!==t('del_acc_word').toUpperCase()", 'yes.disabled=false')], 'only': 'flows'},
}

if __name__ == '__main__':
    main('Connexion simulée (auth_t)', body, SABOTAGES)
