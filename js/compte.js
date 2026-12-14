'use strict';
/* ============ accounts & cloud sync (Supabase) ============ */
const SB_URL='https://ufowenlhdsaezyshhwgz.supabase.co';
const SB_KEY='sb_publishable_jABVuv0ZIqBTt9GLTxnTVg_imtAaAqk';
const APP_URL=location.origin+location.pathname;
let sb=null,user=null,authKnown=false,syncState='off',syncTimer=null,syncing=false,syncAgain=false;
// resolved once the first sync after launch is over (or right away when there is no account): the splash waits for it, briefly
let bootSyncDone;const bootSync=new Promise(r=>bootSyncDone=r);
// the accounts library is downloaded in parallel (preloaded in <head>) instead of blocking the first display
let sbReady=null;
// « forgot password » link: the « new password » window has priority (no other window replaces it, it comes back after a reload,
// closing it asks « keep the old password? ») until a new password is saved or the user keeps the old one
let recovOn=false;try{recovOn=sessionStorage.getItem('pf_recov')==='1'||/type=recovery/.test(location.hash)}catch(_){}
function recovSet(on){recovOn=!!on;try{on?sessionStorage.setItem('pf_recov','1'):sessionStorage.removeItem('pf_recov')}catch(_){}}
const recovShown=()=>!!document.querySelector('#modalRoot .modal.recov');
// openModal: true when the window asked for must not replace the « new password » window
const recovBlocks=cls=>recovOn&&recovShown()&&!/\brecov\b/.test(cls);
// closeModal: closing the « new password » window without saving asks first (true = handled here)
function recovGuard(fromPop){
  if(!recovOn||!recovShown())return false;
  if(fromPop===true)modalHist=false;   // the back button already used the window's history entry
  if(document.getElementById('rKeep'))openRecovery();else recovAsk();
  return true;
}
function recovAsk(){
  const m=openModal(`<div class="mpad"><h2 style="margin:0 40px 8px 0">${t('new_pwd')}</h2><p>${t('pwd_keep_q')}</p>
    <div style="display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end"><button class="btn" id="rKeep" type="button">${t('pwd_keep')}</button><button class="btn primary" id="rBack" type="button">${t('pwd_choose')}</button></div></div>`,'sm auth recov');
  m.querySelector('#rKeep').onclick=()=>{recovSet(false);closeModal()};
  m.querySelector('#rBack').onclick=()=>openRecovery();
}
// a sign-in / reset link that cannot end here: opened in another browser than the one of the request (the library then ignores
// the code without a word), expired or already used. Seen once the library has started (INITIAL_SESSION).
const LINK_AT_BOOT=/[?&](code|error_description)=/.test(location.search+'&'+location.hash.replace(/^#/,''));
function openBadLink(){
  const m=openModal(`<div class="mpad"><h2 style="margin:0 40px 8px 0">${t('link_bad')}</h2><p>${t('link_bad_d')}</p>
    <div style="display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end"><button class="btn" id="lnkNo" type="button">${t('close')}</button>${user
      ?`<button class="btn primary" id="lnkPwd" type="button">${t('pwd_change')}</button>`:`<button class="btn primary" id="lnkAgain" type="button">${t('link_again')}</button>`}</div></div>`,'sm auth');
  m.querySelector('#lnkNo').onclick=()=>closeModal();
  m.querySelector('#lnkPwd')?.addEventListener('click',()=>openRecovery(true));
  m.querySelector('#lnkAgain')?.addEventListener('click',()=>openForgot());
}
function initSupabase(){sbReady=(window.supabase?.createClient?Promise.resolve():loadScript(LIBS.sb.src,LIBS.sb.sri)).then(setupSupabase,()=>{bootSyncDone();authSettled()})}
// the account is only known once Supabase has read the saved session (loaded in the background): until then no « guest » reminder
function authSettled(){if(authKnown)return;authKnown=true;if(backupDue()&&!document.getElementById('bkBan')&&view==='collection')render()}
function setupSupabase(){
  if(!window.supabase?.createClient){bootSyncDone();authSettled();return}
  try{
    sb=window.supabase.createClient(SB_URL,SB_KEY,{auth:{flowType:'pkce',persistSession:true,autoRefreshToken:true,detectSessionInUrl:true}});
  }catch(e){sb=null;bootSyncDone();authSettled();return}
  sb.auth.onAuthStateChange((ev,session)=>{
    const prev=user?.id;user=session?.user||null;
    if(ev==='INITIAL_SESSION'){
      // the library removes the code it has used: one still there (or an error from the server) means the link did not work here
      const bad=LINK_AT_BOOT&&/[?&](code|error_description)=/.test(location.search+'&'+location.hash.replace(/^#/,''));
      if(bad){cleanUrl();setTimeout(openBadLink,0)}
      else if(recovOn&&user)setTimeout(()=>openRecovery(),0);   // page reloaded before the new password was saved
      if(recovOn&&!user)recovSet(false);
    }
    if(ev==='PASSWORD_RECOVERY'){recovSet(true);setTimeout(()=>openRecovery(),0)}
    if(user&&user.id!==prev){cleanUrl();setTimeout(()=>syncNow(true),0)}
    if(!user){syncState='off';bootSyncDone()}
    if(user)document.getElementById('bkBan')?.remove();
    renderShell();authSettled();
  });
}
function cleanUrl(){if(/[?&](code|error|error_description)=/.test(location.search)||/(^#|&)(error|access_token)/.test(location.hash))history.replaceState(history.state,'',location.pathname+(VIEWS.includes(location.hash.slice(1))?location.hash:''))}
function setSync(s){syncState=s;renderShell();const el=document.getElementById('syncInfo');if(el)el.innerHTML=syncLabel()}
function syncLabel(){return syncState==='ok'?'✓ '+t('sync_ok',{d:new Date(settings.lastSync||Date.now()).toLocaleTimeString(settings.lang==='fr'?'fr-FR':'en-GB',{hour:'2-digit',minute:'2-digit'})}):syncState==='syncing'?t('sync_running'):syncState==='error'?'⚠ '+t('sync_error'):t('sync_off')}
function scheduleSync(){if(!user)return;clearTimeout(syncTimer);syncTimer=setTimeout(()=>syncNow(),1500)}
const tsOf=e=>e.upd||e.added||0;
function mergeEntry(a,b){ // a = winner (newer user edit), b = other copy: keep the freshest price data
  const r={...a};
  const sameV=(a.variant||'normal')===(b.variant||'normal');   // une série d'historique par version (lot 1)
  if(sameV&&(b.price?.updated||'')>(a.price?.updated||'')){r.price=b.price;r.tcp=b.tcp}
  if(sameV&&b.hist?.length){const m=new Map((a.hist||[]).map(h=>[h.d,h]));for(const h of b.hist)if(!m.has(h.d))m.set(h.d,h);r.hist=[...m.values()].sort((x,y)=>x.d.localeCompare(y.d)).slice(-400)}
  return r;
}
function mergeData(local,remote){
  const del={...(remote.del||{})};for(const[k,v]of Object.entries(local.del||{}))del[k]=Math.max(del[k]||0,v);
  const map=new Map();
  for(const e of[...(remote.collection||[]),...(local.collection||[])]){
    if(!e||!e.uid||(del[e.uid]&&del[e.uid]>=tsOf(e)))continue;
    const cur=map.get(e.uid);
    if(!cur)map.set(e.uid,e);else map.set(e.uid,tsOf(e)>=tsOf(cur)?mergeEntry(e,cur):mergeEntry(cur,e));
  }
  const snaps=new Map();for(const s of[...(remote.snapshots||[]),...(local.snapshots||[])])snaps.set(s.d,s);
  const limit=Date.now()-120*864e5;for(const k of Object.keys(del))if(del[k]<limit)delete del[k];
  return{collection:[...map.values()],snapshots:[...snaps.values()].sort((a,b)=>a.d.localeCompare(b.d)),del};
}
async function syncNow(first){
  await collReady;   // never merge into a collection not yet read from storage
  if(!sb||!user||updBlocked)return;
  if(syncing){syncAgain=true;return}
  syncing=true;setSync('syncing');
  try{
    const before=JSON.stringify(collection);
    const{data,error}=await sb.from('user_data').select('data').eq('user_id',user.id).maybeSingle();
    if(error)throw error;
    const merged=mergeData({collection,snapshots,del:deleted},data?.data||{});
    collection=cleanList(merged.collection);snapshots=cleanSnaps(merged.snapshots);deleted=merged.del;
    persistColl(true);LS.set('pf_snapshots',snapshots);LS.set('pf_deleted',deleted);
    const{error:e2}=await sb.from('user_data').upsert({user_id:user.id,data:{v:1,collection,snapshots,del:deleted},updated_at:new Date().toISOString()});
    if(e2)throw e2;
    settings.lastSync=Date.now();saveSettings();setSync('ok');pushSave().catch(()=>{});
    if(settings.shareOn&&settings.shareOn===user.id)sharePush().catch(()=>{});
    else if(settings.shareOn===true)shareGet().then(r=>{settings.shareOn=r?user.id:false;saveSettings();if(r)sharePush()}).catch(()=>{}); // links made before the per-account flag
    if(JSON.stringify(collection)!==before&&!document.querySelector('.ov'))render();
    if(first)toast(t('sync_first',{n:collection.length}));
  }catch(err){console.warn('sync',err);setSync('error')}
  syncing=false;bootSyncDone();
  if(syncAgain){syncAgain=false;syncNow()}
}
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible')syncNow()});
function authErr(e){
  const m=String(e?.message||e||'');
  if(/invalid login/i.test(m))return t('err_login');
  if(/not confirmed/i.test(m))return t('err_confirm');
  if(/already registered|already exists/i.test(m))return t('err_exists');
  if(/security purposes|after \d+ seconds/i.test(m))return t('err_wait');
  if(/rate limit|too many/i.test(m))return t('err_rate');
  if(/password/i.test(m))return t('err_pwd')+' ('+m+')';
  return m||t('err_net');
}
function pillControl(label=true){
  const cur=settings.pill||'m';
  return `<div class="pillset">${label?`<div class="small muted" style="margin-bottom:6px">${t('pill_size')}</div>`:''}<div class="seg" role="radiogroup">${['s','m','l'].map(k=>`<button type="button" data-pill="${k}" class="${cur===k?'on':''}" role="radio" aria-checked="${cur===k}"><span class="pdemo pd-${k}">3</span>${t('pill_'+k)}</button>`).join('')}</div></div>`;
}
function bindPill(root){root.querySelectorAll('[data-pill]').forEach(b=>{if(b.tagName!=='BUTTON')return;b.onclick=()=>{settings.pill=b.dataset.pill;saveSettings();document.documentElement.dataset.pill=settings.pill;root.querySelectorAll('button[data-pill]').forEach(x=>{const on=x.dataset.pill===settings.pill;x.classList.toggle('on',on);x.setAttribute('aria-checked',on)})}})}
async function openAccount(){
  if(!sb&&sbReady)await sbReady;
  if(!sb){const m=openModal(`<div class="mpad"><h2 style="margin-top:0">${t('account')}</h2><p>${t('sb_unavailable')}</p></div>`,'sm');return}
  if(user){
    const m=openModal(`<div class="mpad"><h2 style="margin:0 40px 6px 0">${t('account')}</h2>
      <p class="muted" style="overflow-wrap:anywhere">${esc(user.email)}</p><p id="syncInfo">${syncLabel()}</p>
      <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:14px"><button class="btn primary" id="aSync">↻ ${t('sync_now')}</button><button class="btn" id="aOut">${t('logout')}</button></div>
      <p style="margin:14px 0 0"><button class="btn" id="aPwd" type="button">${t('pwd_change')}</button></p>
      <h3 style="margin:22px 0 10px;font-size:15px">${t('display')}</h3>${pillControl()}
      <p style="margin:26px 0 0"><button class="linkbtn danger-link" id="aDel" type="button">${t('del_acc')}</button></p></div>`,'sm');
    bindPill(m);
    // account deletion (GDPR): typed confirmation, then the server removes the account and its data; cards stay on this device
    m.querySelector('#aDel').onclick=()=>{
      const m3=openModal(`<div class="mpad"><h2 style="margin:0 40px 8px 0">${t('del_acc')}</h2><p>${t('del_acc_d')}</p>
        <label class="small muted" for="delWord">${t('del_acc_type',{w:t('del_acc_word')})}</label><input id="delWord" type="text" autocomplete="off" autocapitalize="characters" autocorrect="off" spellcheck="false" enterkeyhint="done" style="margin:6px 0 14px">
        <p class="small" id="delMsg" role="alert"></p><div style="display:flex;gap:8px;justify-content:flex-end"><button class="btn" id="delNo" type="button">${t('cancel')}</button><button class="btn danger" id="delYes" type="button" disabled>${t('del_acc_btn')}</button></div></div>`,'sm auth');
      const w=m3.querySelector('#delWord'),yes=m3.querySelector('#delYes');
      w.oninput=()=>{yes.disabled=w.value.trim().toUpperCase()!==t('del_acc_word').toUpperCase()};
      m3.querySelector('#delNo').onclick=()=>closeModal();
      yes.onclick=async()=>{yes.disabled=true;const msg=m3.querySelector('#delMsg');msg.textContent='…';
        try{if(pushOn())await pushOff();const{error}=await sb.rpc('delete_my_account');if(error)throw error;
          await sb.auth.signOut().catch(()=>{});user=null;closeModal();toast(t('del_acc_done'));render()}
        catch(e){logErr('delete account: '+(e?.message||e),'rpc');msg.textContent=/function|does not exist|404|PGRST202/i.test(String(e?.message||e?.code||''))?t('del_acc_missing'):t('err_net');yes.disabled=false}};
    };
    m.querySelector('#aSync').onclick=()=>syncNow();
    m.querySelector('#aPwd').onclick=()=>openRecovery(true);
    m.querySelector('#aOut').onclick=()=>{
      const m2=openModal(`<div class="mpad"><p style="margin:10px 30px 18px 0">${t('logout_q')}</p><div style="display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end">
        <button class="btn" id="oKeep">${t('logout_keep')}</button><button class="btn danger" id="oWipe">${t('logout_wipe')}</button></div></div>`,'sm');
      const out=async wipe=>{await syncNow();if(wipe&&syncState!=='ok'){toast(t('logout_unsynced'));return}   // never erase changes the account does not have yet
        if(pushOn())await pushOff();await sb.auth.signOut();if(wipe){collection=[];snapshots=[];deleted={};persistColl(true);LS.set('pf_snapshots',[]);LS.set('pf_deleted',{})}closeModal();toast(t('logged_out'));render()};
      m2.querySelector('#oKeep').onclick=()=>out(false);m2.querySelector('#oWipe').onclick=()=>out(true);
    };
    return;
  }
  openLogin();
}
// shared by the login and sign-up forms: shows that an attempt is running, locks the buttons, always ends with a visible answer
function authForm(f,msg){
  const say=(x,ok)=>{msg.textContent=x;msg.style.color=ok?'var(--ok)':'var(--ko)'};
  const run=async(wait,fn)=>{
    if(f.dataset.busy)return;f.dataset.busy='1';const btns=[...f.querySelectorAll('button')];btns.forEach(b=>b.disabled=true);msg.style.color='';msg.textContent=t(wait);
    try{await Promise.race([fn(),new Promise((_,ko)=>setTimeout(()=>ko(new Error('timeout')),20000))])}
    catch(e){logErr('auth: '+(e?.message||e),'auth');say(/timeout/.test(String(e?.message))?t('err_timeout'):authErr(e))}
    finally{delete f.dataset.busy;btns.forEach(b=>b.disabled=false)}};
  return{say,run};
}
// login only: a single main button, so a quick tap can never create an account by mistake; sign-up is its own form
function openLogin(prefill){
  const m=openModal(`<div class="mpad"><h2 style="margin:0 40px 6px 0">${t('login')}</h2><p class="muted small">${t('account_why')}</p>
    <form class="form" id="aForm" style="grid-template-columns:1fr">
      <label>E-mail<input maxlength="254" type="email" name="email" required autocomplete="email" value="${esc(prefill||'')}"></label>
      <label>${t('password_plain')}${pwdField('pwd','current-password')}</label>
      <p id="aMsg" class="small" style="margin:0"></p>
      <div><button class="btn primary" type="submit">${t('login')}</button></div>
      <button class="linkbtn" type="button" id="aForgot" style="justify-self:start">${t('forgot')}</button>
      <p class="small" style="margin:8px 0 0;border-top:1px solid var(--line,rgba(127,127,127,.25));padding-top:12px">${t('no_account')} <button class="linkbtn" type="button" id="aGoUp">${t('signup')}</button></p>
    </form></div>`,'sm auth');
  bindPwdToggles(m);
  const f=m.querySelector('#aForm'),{say,run}=authForm(f,m.querySelector('#aMsg'));
  if(matchMedia('(hover: hover) and (pointer: fine)').matches)setTimeout(()=>(f.email.value?f.pwd:f.email).focus(),30);
  f.onsubmit=ev=>{ev.preventDefault();say('');
    if(!f.email.checkValidity()||!f.pwd.value){say(t('err_fields_login'));return}
    run('auth_login',async()=>{
      const{error}=await sb.auth.signInWithPassword({email:f.email.value.trim(),password:f.pwd.value});
      if(error)throw error;closeModal();toast(t('logged_in'))})};
  m.querySelector('#aGoUp').onclick=()=>openSignup(f.email.value.trim());
  m.querySelector('#aForgot').onclick=()=>openForgot(f.email.value.trim());
}
function openSignup(prefill){
  const m=openModal(`<div class="mpad"><h2 style="margin:0 40px 6px 0">${t('signup')}</h2><p class="muted small">${t('account_why')}</p>
    <form class="form" id="uForm" style="grid-template-columns:1fr">
      <label>E-mail<input maxlength="254" type="email" name="email" required autocomplete="email" value="${esc(prefill||'')}"></label>
      <label>${t('password')}${pwdField('pwd','new-password')}</label>
      <label>${t('pwd_confirm')}${pwdField('pwd2','new-password')}</label>
      <p id="uMsg" class="small" style="margin:0"></p>
      <div><button class="btn primary" type="submit">${t('signup_go')}</button></div>
      <p class="small" style="margin:8px 0 0;border-top:1px solid var(--line,rgba(127,127,127,.25));padding-top:12px">${t('have_account')} <button class="linkbtn" type="button" id="uGoIn">${t('login')}</button></p>
    </form></div>`,'sm auth');
  bindPwdToggles(m);
  const f=m.querySelector('#uForm'),{say,run}=authForm(f,m.querySelector('#uMsg'));
  if(matchMedia('(hover: hover) and (pointer: fine)').matches)setTimeout(()=>(f.email.value?f.pwd:f.email).focus(),30);
  f.onsubmit=ev=>{ev.preventDefault();say('');
    if(!f.email.checkValidity()||f.pwd.value.length<PWD_MIN){say(t('err_fields'));return}
    if(f.pwd.value!==f.pwd2.value){say(t('err_pwd_match'));return}
    run('auth_signup',async()=>{
      const{data,error}=await sb.auth.signUp({email:f.email.value.trim(),password:f.pwd.value,options:{emailRedirectTo:APP_URL}});
      if(error)throw error;
      // address already used: Supabase answers « ok » without creating anything (no identity) so as not to reveal it
      if(data?.user&&Array.isArray(data.user.identities)&&!data.user.identities.length){say(t('err_exists'));return}
      if(data?.session){closeModal();toast(t('logged_in'));return}
      f.querySelectorAll('input').forEach(i=>i.disabled=true);f.querySelector('[type=submit]').hidden=true;say(t('check_mail'),true)})};
  m.querySelector('#uGoIn').onclick=()=>openLogin(f.email.value.trim());
}
const PWD_MIN=8;
// EYE, EYE_OFF: drawings in icons.js
function pwdField(name,ac){return `<span class="pwdwrap"><input type="password" name="${name}" autocomplete="${ac}" ${ac==='new-password'?`minlength="${PWD_MIN}"`:''}><button type="button" class="pwdeye" aria-label="${t('show_pwd')}" title="${t('show_pwd')}">${EYE}</button></span>`}
function bindPwdToggles(root){root.querySelectorAll('.pwdeye').forEach(b=>b.onclick=()=>{const i=b.previousElementSibling,show=i.type==='password';i.type=show?'text':'password';b.innerHTML=show?EYE_OFF:EYE;b.title=b.ariaLabel=t(show?'hide_pwd':'show_pwd');i.focus()})}
function openForgot(prefill){
  const m=openModal(`<div class="mpad"><h2 style="margin:0 40px 6px 0">${t('forgot_title')}</h2><p class="muted small">${t('forgot_why')}</p>
    <form class="form" id="fForm" style="grid-template-columns:1fr">
      <label>E-mail<input maxlength="254" type="email" name="email" required autocomplete="email" value="${esc(prefill||'')}"></label>
      <p id="fMsg" class="small" style="margin:0"></p>
      <div style="display:flex;gap:8px;flex-wrap:wrap"><button class="btn primary" type="submit">${t('forgot_send')}</button><button class="btn" type="button" id="fBack">${t('back')}</button></div>
    </form></div>`,'sm auth');
  const f=m.querySelector('#fForm'),{say,run}=authForm(f,m.querySelector('#fMsg'));
  if(matchMedia('(hover: hover) and (pointer: fine)').matches)setTimeout(()=>f.email.focus(),30);
  m.querySelector('#fBack').onclick=()=>openLogin(f.email.value.trim());
  // same safety as login / sign-up: waiting message, buttons locked, 20 s limit, an answer always shown (network failure included)
  f.onsubmit=ev=>{ev.preventDefault();say('');
    if(!f.email.checkValidity()){say(t('err_email'));return}
    run('auth_send',async()=>{const{error}=await sb.auth.resetPasswordForEmail(f.email.value.trim(),{redirectTo:APP_URL});if(error)throw error;say(t('reset_sent'),true)})};
}
// change = « Change password » from the account window (signed in, nothing pending); otherwise the window of the e-mail link
function openRecovery(change){
  const m=openModal(`<div class="mpad"><h2 style="margin:0 40px 10px 0">${t(change?'pwd_change':'new_pwd')}</h2><form class="form" id="rForm" style="grid-template-columns:1fr">
    <label>${t('password')}${pwdField('pwd','new-password')}</label>
    <p id="rMsg" class="small" style="margin:0;color:var(--ko)"></p><div><button class="btn primary" type="submit">${t('save')}</button></div></form></div>`,change?'sm auth':'sm auth recov');
  bindPwdToggles(m);
  const f=m.querySelector('#rForm'),{say,run}=authForm(f,m.querySelector('#rMsg'));
  f.onsubmit=ev=>{ev.preventDefault();say('');if(f.pwd.value.length<PWD_MIN){say(t('err_pwd_len'));return}
    run('auth_send',async()=>{const{error}=await sb.auth.updateUser({password:f.pwd.value});if(error)throw error;if(!change)recovSet(false);closeModal();toast(t('pwd_changed'))})};
}

/* ============ price notifications, app closed (Web Push) ============ */
// Every morning (08:00 UTC) the server function « notify-prices » checks today's prices of the wishlist (good deals: the
// threshold set with the Wishlist cog) and the bell thresholds, and sends one grouped notification. This device's push
// address, the threshold and the language are saved on the account (save_push_sub); the sending key comes from the function.
const PUSH_FN='notify-prices';
const pushSupported=()=>'serviceWorker' in navigator&&'PushManager' in window&&'Notification' in window;
const pushOn=()=>!!user&&settings.pushOn===user.id;
const u8=b=>{const s=atob(b.replace(/-/g,'+').replace(/_/g,'/')+'==='.slice((b.length+3)%4));return Uint8Array.from(s,c=>c.charCodeAt(0))};
async function pushFn(body){const{data,error}=await sb.functions.invoke(PUSH_FN,{body});if(error)throw error;return data}
async function pushKey(){const k=LS.get('pf_pushkey',null);if(typeof k==='string'&&/^[\w-]{80,100}$/.test(k))return k;const d=await pushFn({mode:'key'});if(typeof d?.key!=='string'||!/^[\w-]{80,100}$/.test(d.key))throw new Error('no key');LS.set('pf_pushkey',d.key);return d.key}
async function pushSubscription(create){
  const reg=await navigator.serviceWorker.ready;let sub=await reg.pushManager.getSubscription();
  if(!sub&&create)sub=await reg.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:u8(await pushKey())});
  return sub;
}
// saved again when the threshold or the language changes, and once a day (a push address can change)
async function pushSave(force){
  if(!pushOn()||!pushSupported()||!sb)return;
  const sub=await pushSubscription(true),j=sub.toJSON(),dp=settings.dealPct||5,lg=settings.lang==='en'?'en':'fr',sig=[j.endpoint,dp,lg,today()].join('|');
  if(!force&&LS.get('pf_pushsig','')===sig)return;
  const{error}=await sb.rpc('save_push_sub',{p_endpoint:j.endpoint,p_p256dh:j.keys.p256dh,p_auth:j.keys.auth,p_deal_pct:dp,p_lang:lg});
  if(error)throw error;LS.set('pf_pushsig',sig);
}
async function pushOff(){   // this device stops receiving them (the account's other devices keep theirs)
  try{const sub=pushSupported()?await pushSubscription(false):null;if(sub){if(sb&&user)await sb.from('push_subs').delete().eq('endpoint',sub.endpoint);await sub.unsubscribe()}}catch(e){logErr('push off: '+(e?.message||e),'push')}
  settings.pushOn=false;saveSettings();LS.set('pf_pushsig','');
}
async function pushOnNow(){   // true once app-closed notifications are on for this device
  settings.pushOn=user.id;saveSettings();
  try{await pushSave(true);return true}
  catch(e){logErr('push on: '+(e?.name||'')+' '+(e?.message||e),'push');settings.pushOn=false;saveSettings();
    toast(/no key|Functions|404|non-2xx|not found/i.test(String(e?.name)+' '+String(e?.message))?t('push_unavail'):t('err_net'));return false}
}
// a notification touched: open the card it is about (?open=uid), also when the app was already open (message from the service worker)
function openFromUrl(href){
  try{const u=new URL(href||location.href,location.href),id=u.searchParams.get('open');
    if(!href&&id){const c=new URL(location.href);c.searchParams.delete('open');history.replaceState(history.state,'',c.pathname+c.search+c.hash)}
    if(href&&u.hash&&u.hash!==location.hash)location.hash=u.hash;
    if(id){const e=collection.find(x=>x.uid===id);if(e)setTimeout(()=>openEntry(e.uid),href?350:0)}}catch(_){}
}
navigator.serviceWorker?.addEventListener('message',ev=>{const u=ev.data&&ev.data.gvOpen;if(typeof u==='string'&&u.length<300)collReady.then(()=>openFromUrl(u))});

