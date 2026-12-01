# Account windows with a fake Supabase server in the page (no real account, no network).
#   python3 tests/auth_t.py [--slow] [--selftest] [--only flows|layout]
# flows : login / sign-up / forgot password / new password / account deletion, each against a server that answers
#         ok, with an error, « address already used », « check your e-mail », network cut, or never (clock sped up)
# layout: in every combination (340 / 390 / 1280 × dark / light × FR / EN): one main button, e-mail carried from one
#         window to the next, no keyboard opened by itself on a phone, windows placed at the top, nothing sideways
from commun import Suite, main, entry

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
    if only in (None, 'layout'): layout(s)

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

def layout(s):
    combos = [(340, 640, 'small phone'), (390, 844, 'phone'), (1280, 800, 'PC')]
    for vw, vh, label in combos:
        for theme in ('dark', 'light'):
            for lang in ('fr', 'en'):
                where = f'{label} {theme} {lang}'
                ctx, pg = s.page(vw, vh, settings={'lang': lang, 'theme': theme}, coll=[])
                pg.evaluate(FAKE_SB)
                for name, js, form in [('login', 'openLogin()', '#aForm'), ('sign-up', 'openSignup()', '#uForm'), ('forgot', 'openForgot()', '#fForm'), ('new password', 'openRecovery()', '#rForm')]:
                    pg.evaluate('closeModal()'); pg.evaluate(js); pg.wait_for_selector(form); pg.wait_for_timeout(250)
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
    'delete-unlocked': {'js': [("yes.disabled=w.value.trim().toUpperCase()!==t('del_acc_word').toUpperCase()", 'yes.disabled=false')], 'only': 'flows'},
}

if __name__ == '__main__':
    main('Connexion simulée (auth_t)', body, SABOTAGES)
