'use strict';
/* ============ routing & shell ============ */
const VIEWS=['collection','add','wishlist','evolution','data'];
// a shared wishlist link (?w=token) opens a read-only page instead of the app
const SHARED_TOKEN=(new URLSearchParams(location.search).get('w')||'').replace(/[^a-f0-9]/gi,'').slice(0,64)||null;
// TAB_ICONS: drawing in icons.js
let view='collection';
let cgShown=0,cgObs=null;
function route(){const prev=view;view=VIEWS.includes(location.hash.slice(1))?location.hash.slice(1):'collection';if(prev!==view)cgShown=0;render();if(prev!==view){const mm=document.getElementById('main');if(mm)mm.scrollTop=0;window.scrollTo(0,0)}}
window.addEventListener('hashchange',route);

// phone status bar matches the top bar of the chosen theme (navy during the intro, set in the page)
function syncThemeColor(){const tc=document.querySelector('meta[name=theme-color]');if(tc)tc.content=settings.theme==='light'?'#ffffff':'#0f1117'}
function renderShell(){
  document.documentElement.lang=settings.lang;
  document.documentElement.dataset.theme=settings.theme;
  if(!document.getElementById('splash'))syncThemeColor();
  document.documentElement.dataset.pill=settings.pill||'m';
  if(settings.hidePrices)document.documentElement.dataset.priv='1';else delete document.documentElement.dataset.priv;
  const labels={collection:'nav_collection',add:'nav_add',wishlist:'nav_wish',evolution:'nav_evo',data:'nav_data'};
  document.getElementById('nav').innerHTML=VIEWS.map(v=>`<a href="#${v}" class="${v===view?'active':''}">${t(labels[v])}</a>`).join('');
  document.getElementById('tabbar').innerHTML=VIEWS.map(v=>`<a href="#${v}" class="${v===view?'active':''}" ${v===view?'aria-current="page"':''}>${TAB_ICONS[v]}<span>${t(labels[v])}</span></a>`).join('');
  const pb=document.getElementById('privBtn');pb.innerHTML=settings.hidePrices?EYE_HIDDEN:EYE_ON;pb.classList.toggle('on',!!settings.hidePrices);pb.title=t(settings.hidePrices?'priv_show':'priv_hide');pb.setAttribute('aria-label',pb.title);pb.setAttribute('aria-pressed',!!settings.hidePrices);
  const ab=document.getElementById('accBtn');
  ab.title=user?user.email:t('login');
  ab.innerHTML=user?`<span class="acc-av">${esc((user.email||'?')[0].toUpperCase())}</span><span class="dot ${syncState}"></span>`
    :`<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-8 8-8s8 3.6 8 8"/></svg>`;
}
document.getElementById('accBtn').onclick=()=>openAccount();
function openGameView(){
  const used=gamesUsed(),wish=view==='wishlist',cnt=g=>collection.filter(e=>(wish?e.status==='wish':e.status!=='wish')&&(!g||gameOf(e)===g)).reduce((a,e)=>a+(e.qty||1),0),cur=gvActive()?settings.gameView:'all';
  const opts=[['all',t('game_all')],...Object.keys(GAMES).filter(g=>used.has(g)).map(g=>[g,GAMES[g].n])].map(([g,l])=>`<button type="button" class="g-opt ${g===cur?'on':''}" data-g="${g}" role="menuitemradio" aria-checked="${g===cur}">${g==='all'?'<span class="gdot all"></span>':gdot(g)}<span>${l}</span><small>${t('n_cards',{n:cnt(g==='all'?null:g)})}</small></button>`).join('');
  const pick=g=>{settings.gameView=g;saveSettings();render()};
  {const m=openModal(`<div class="mpad"><h2 style="margin:0 40px 10px 0">${t('game_pick')}</h2>${opts}</div>`,'sm');
    m.querySelectorAll('[data-g]').forEach(b=>b.onclick=()=>{closeModal();pick(b.dataset.g)})}
}
// game filter chip shown under the page title (only with several games)
function gameChip(){if(!multiGame())return'';const cur=gvActive()?settings.gameView:'all',wish=view==='wishlist',used=gamesUsed();
  const cnt=g=>collection.filter(e=>(wish?e.status==='wish':e.status!=='wish')&&(g==='all'||gameOf(e)===g)).reduce((a,e)=>a+(e.qty||1),0);
  return `<div class="gv-row" role="radiogroup" aria-label="${esc(t('game_pick'))}">${['all',...Object.keys(GAMES).filter(g=>used.has(g))].map(g=>`<button type="button" class="gv-b ${g===cur?'on':''}" data-gsel="${g}" role="radio" aria-checked="${g===cur}">${g==='all'?'<span class="gdot all" aria-hidden="true"></span>':gdot(g)}<span>${g==='all'?t('game_all_s'):GAMES[g].n}</span><em>${cnt(g)}</em></button>`).join('')}</div>`}
// re-tapping the Collection tab while on Collection opens the game list
document.addEventListener('click',ev=>{const a=ev.target.closest('#tabbar a[href="#collection"],#nav a[href="#collection"]');if(a&&view==='collection'&&multiGame()&&!document.getElementById('ov')){ev.preventDefault();openGameView()}},true);
const EYE_ON='<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/></svg>';
const EYE_HIDDEN='<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z" fill="currentColor" fill-opacity=".25"/><path d="M8.5 12l2.5 2.5 4.5-5"/></svg>';
function setPriv(on){settings.hidePrices=on;saveSettings();toast(t(on?'priv_on':'priv_off'));render()}
document.getElementById('privBtn').onclick=()=>setPriv(!settings.hidePrices);
document.getElementById('themeBtn').onclick=()=>{settings.theme=settings.theme==='dark'?'light':'dark';saveSettings();render()};
function setLang(l){settings.lang=l;saveSettings();if(typeof pushSave==='function')pushSave().catch(()=>{});for(const L of ['fr','en','ja'])if(idx[L])applySetNames(L,idx[L]);syncEntrySetNames();search.page=1;render()}
// keep the set names stored in the collection in line with the display names (French for English/Japanese cards)
function syncEntrySetNames(){let ch=false;for(const e of collection){if(gameOf(e)!=='pk')continue;const nm=idx[e.lang]?.sets[e.setId]?.n;if(nm&&nm!==e.setName){e.setName=nm;ch=true}}if(ch)persistColl();return ch}

let charts=[];
function render(){
  charts.forEach(c=>c.destroy());charts=[];
  renderShell();
  const m=document.getElementById('main');
  if(SHARED_TOKEN){document.documentElement.dataset.shared='1';viewShared(m);return}
  m.dataset.view=view;
  if(!collSettled&&!collTimedOut&&view!=='data'){m.innerHTML=`<div class="empty coll-wait"><span class="spin"></span><p class="muted">${t('coll_loading')}</p></div>`;return}
  if(collStuck&&view!=='data'){m.innerHTML=`<div class="empty"><div style="font-size:40px">⏳</div><h2>${t('coll_stuck_t')}</h2><p class="muted">${t('coll_stuck_d')}</p><button class="btn primary" type="button" data-act="reload">${t('coll_stuck_btn')}</button></div>`;return}
  ({collection:viewCollection,add:viewAdd,wishlist:viewWish,evolution:viewEvo,data:viewData})[view](m);
  m.querySelectorAll('[data-gsel]').forEach(b=>b.onclick=()=>{if(b.classList.contains('on'))return;settings.gameView=b.dataset.gsel;saveSettings();const mn=document.getElementById('main'),x=scrollY,y=mn.scrollTop;render();scrollTo(0,x);mn.scrollTop=y});
  m.querySelector('.gv-b.on')?.scrollIntoView({inline:'nearest',block:'nearest'});
}

/* ============ view: collection ============ */
const cfilter={q:'',set:'',lang:'',gc:'',kind:''};let cfOpen=false;
// filtre « Gradation » : '' toutes, 'cand' candidates, 'check' à vérifier, 'none' pas encore vérifiées (cartes gradées exclues)
const gcFilterOk=(e,k)=>!isSealed(e)&&(k==='none'?!e.gc&&!e.grade?.co:gcSt(e)===k);
function gcFilterRow(owned){
  if(!owned.some(e=>!e.grade?.co&&!isSealed(e)))return '';
  return `<div class="cf-gc" role="group" aria-label="${esc(t('gc_filter'))}"><span class="cf-gcl">🔍 ${t('gc_filter')}</span>${['','cand','check','none'].map(k=>
    `<button type="button" class="chip ${cfilter.gc===k?'on':''}" data-cgf="${k}" aria-pressed="${cfilter.gc===k}">${t(k?'gc_fc_'+k:'gc_fc_all')}</button>`).join('')}</div>`;
}
// filtre « Tout / Cartes / Scellé » : seulement quand la collection contient du scellé (produits scellés, 15 déc.)
function kindFilterRow(owned){
  if(!owned.some(isSealed))return '';
  return `<div class="cf-gc" role="group" aria-label="${esc(t('kind_filter'))}">${['','cards','sealed'].map(k=>
    `<button type="button" class="chip ${cfilter.kind===k?'on':''}" data-ckf="${k}" aria-pressed="${cfilter.kind===k}">${t('kind_f_'+(k||'all'))}</button>`).join('')}</div>`;
}
const kindOk=(e,k)=>!k||(k==='sealed')===isSealed(e);
function viewCollection(m){
  const owned=collection.filter(e=>e.status!=='wish'&&inView(e));
  const tt=totals(owned);
  const gainCls=tt.gain>=0?'pos':'neg';
  const sets=[...new Map(owned.map(e=>[e.lang+':'+e.setId,{k:e.setId,n:e.setName}])).values()];
  m.innerHTML=`
  ${owned.length&&settings.hidePrices?`<div class="sumbar safe"><span class="safe-l"><span class="safe-tx">🛡 ${t('safe_banner')}</span>${pricesAgeTag(false)}</span><button class="btn btn-sm" id="safeOff">${t('safe_off_short')}</button></div>`:''}
  ${owned.length&&!settings.hidePrices?`<a class="sumbar sb-b" href="#evolution">
    <span class="sb-v"><span class="muted sb-lab">${t('stat_value')}</span> <b>${fmtEur(tt.value)}</b>${pricesAgeTag(true)}</span>
    ${tt.withCost?`<span class="sb-g ${gainCls}">${(settings.hidePrices?'':tt.gain>=0?'+':'')+fmtEur(tt.gain)} <span class="small">(${fmtPct(tt.gainPct)})</span></span>`:''}
    ${(()=>{const n=priceSuspects(owned).length;return n?`<span class="sb-chk" id="sbChk" role="button" tabindex="0" title="${esc(t('chk_pill_tip',{n}))}">⚠ ${n}<span class="sb-chk-l"> ${t('chk_pill_l')}</span></span>`:''})()}
    <span class="sb-go">${t('see_value')} <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 6l6 6-6 6"/></svg></span>
  </a>`:''}
  ${alertsBanner(e=>e.status!=='wish')}${manualBanner()}${backupBanner()}
  <div class="coll-head">
    <h2 class="tbtitle">${t('my_collection')} <span class="muted small">(${tt.count})</span></h2>
    <a class="btn primary btn-sm" href="#add"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>${t('add_short')}</a>
  </div>${gameChip()}
  ${owned.length?`
  <div class="cfilters">
    <div class="cf-row">
      <label class="searchbox"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg><input maxlength="100" type="text" id="cq" aria-label="${t('filter_collection')}" placeholder="${t('filter_collection')}" value="${esc(cfilter.q)}"></label>
      <button type="button" class="btn cf-toggle ${cfOpen?'on':''}" id="cfToggle" aria-expanded="${cfOpen}" aria-label="${t('filters')}"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/></svg><span class="cf-lbl">${t('filters')}</span><span class="cf-count" id="cfCount"></span></button>
    </div>
    ${kindFilterRow(owned)}${gcFilterRow(owned)}
    <div class="cf-panel ${cfOpen?'open':''}" id="cfPanel">
      <select id="cset" aria-label="${t('set')}"><option value="">${t('all_sets')}</option>${sets.sort((a,b)=>a.n.localeCompare(b.n)).map(s=>`<option value="${esc(s.k)}" ${cfilter.set===s.k?'selected':''}>${esc(s.n)}</option>`).join('')}</select>
      <select id="clang" aria-label="${t('card_lang')}"><option value="">${t('all_langs')}</option><option value="fr" ${cfilter.lang==='fr'?'selected':''}>Français</option><option value="en" ${cfilter.lang==='en'?'selected':''}>English</option><option value="ja" ${cfilter.lang==='ja'?'selected':''}>日本語</option></select>
      <select id="csort" class="cf-sort" aria-label="${t('sort_label')}">${['value','gain','added','name','set'].map(s=>`<option value="${s}" ${settings.sort===s?'selected':''}>${t('sort_'+s)}</option>`).join('')}</select>
    </div>
  </div>
  <div class="grid" id="cgrid"></div>`:`<div class="empty"><p>${t('empty_collection')}</p><a class="btn primary" href="#add">＋ ${t('go_add')}</a></div>`}
  <p class="credit">${t(gamesUsed().has('mg')?'credit_short_mg':'credit_short')}${gamesUsed().has('op')?' · '+t('credit_op'):''} · <a href="#data">${t('about_more')}</a></p>`;
  const sc=m.querySelector('#sbChk');if(sc){const go=e=>{e.preventDefault();e.stopPropagation();openSuspectList()};sc.onclick=go;sc.onkeydown=e=>{if(e.key==='Enter'||e.key===' ')go(e)}}
  const so=m.querySelector('#safeOff');if(so)so.onclick=()=>setPriv(false);
  bindPricesAge(m);
  bindAlerts(m,e=>e.status!=='wish');bindManualBanner(m);
  m.querySelectorAll('details.fold').forEach(d=>d.addEventListener('toggle',()=>{settings.fold={...(settings.fold||{}),[d.dataset.k]:d.open};saveSettings()}));
  m.querySelectorAll('.alerts [data-open]').forEach(el=>el.onclick=()=>openEntry(el.dataset.open));
  if(!owned.length)return;
  if(!gcFilterRow(owned))cfilter.gc='';
  if(!kindFilterRow(owned))cfilter.kind='';   // filtre caché (aucune carte à vérifier) : il ne doit rien masquer
  const draw=()=>{
    const q=norm(cfilter.q);
    let list=owned.filter(e=>(!q||norm(e.name+' '+e.setName+' '+(e.localId||'')+(isSealed(e)?' '+sealedType(e.ptype):'')).includes(q))&&kindOk(e,cfilter.kind)&&(!cfilter.set||e.setId===cfilter.set)&&(!cfilter.lang||e.lang===cfilter.lang)&&(!cfilter.gc||gcFilterOk(e,cfilter.gc)));
    const s=settings.sort;
    list.sort((a,b)=>s==='name'?a.name.localeCompare(b.name):s==='added'?b.added-a.added:s==='set'?(a.setName.localeCompare(b.setName)||(parseInt(a.localId)||0)-(parseInt(b.localId)||0)):s==='gain'?gainOf(b)-gainOf(a):(entryValue(b)||0)*b.qty-(entryValue(a)||0)*a.qty);
    // une seule vignette par carte (même carte, même langue), placée selon le tri ; elle montre le dessus du paquet de la fiche (8 déc.)
    const top=new Map();for(const e of list){const k=copyKey(e),r=top.get(k);if(!r||pileCmp(e,r)<0)top.set(k,e)}
    const seenK=new Set();list=list.filter(e=>{const k=copyKey(e);return !seenK.has(k)&&seenK.add(k)}).map(e=>top.get(copyKey(e)));
    // big collections: tiles are added by pages as the end of the grid comes into view (3 000 tiles at once took seconds on a phone).
    // How far the user had scrolled is kept across re-renders of this view (editing a card re-renders the page).
    const grid=m.querySelector('#cgrid'),CPAGE=120;if(cgObs){cgObs.disconnect();cgObs=null}
    let n=Math.min(list.length,Math.max(CPAGE,cgShown));cgShown=n;
    grid.innerHTML=list.slice(0,n).map(entryTile).join('');
    grid.onclick=ev=>{const el=ev.target.closest('[data-uid]');if(el&&grid.contains(el))openEntry(el.dataset.uid)};
    m.querySelector('#cmore')?.remove();
    if(n<list.length){grid.insertAdjacentHTML('afterend','<div id="cmore" class="more-sentinel"><span class="spin"></span></div>');
      const sent=m.querySelector('#cmore'),main=document.getElementById('main'),sc=/(auto|scroll)/.test(getComputedStyle(main).overflowY)?main:null;
      cgObs=new IntersectionObserver(es=>{if(!es.some(e=>e.isIntersecting)||!grid.isConnected)return;
        const next=list.slice(n,n+CPAGE);n+=next.length;cgShown=n;grid.insertAdjacentHTML('beforeend',next.map(entryTile).join(''));
        if(n>=list.length){sent.remove();cgObs.disconnect();cgObs=null}},{root:sc,rootMargin:'0px 0px 1200px 0px'});
      cgObs.observe(sent)}
  };
  const updCount=()=>{const n=(cfilter.set?1:0)+(cfilter.lang?1:0)+(settings.sort!=='value'?1:0);const c=m.querySelector('#cfCount');c.textContent=n||'';c.style.display=n?'':'none'};updCount();
  m.querySelector('#cfToggle').onclick=e=>{cfOpen=!cfOpen;m.querySelector('#cfPanel').classList.toggle('open',cfOpen);e.currentTarget.classList.toggle('on',cfOpen);e.currentTarget.setAttribute('aria-expanded',cfOpen)};
  m.querySelector('#cq').oninput=e=>{cfilter.q=e.target.value;cgShown=0;draw()};
  m.querySelector('#cset').onchange=e=>{cfilter.set=e.target.value;cgShown=0;updCount();draw()};
  m.querySelector('#clang').onchange=e=>{cfilter.lang=e.target.value;cgShown=0;updCount();draw()};
  // filtre « Gradation » (6 déc.) : pastilles toujours visibles sous la recherche
  m.querySelectorAll('[data-ckf]').forEach(b=>b.onclick=()=>{cfilter.kind=b.dataset.ckf;cgShown=0;
    m.querySelectorAll('[data-ckf]').forEach(x=>{const on=x===b;x.classList.toggle('on',on);x.setAttribute('aria-pressed',on)});draw()});
  m.querySelectorAll('[data-cgf]').forEach(b=>b.onclick=()=>{cfilter.gc=b.dataset.cgf;cgShown=0;
    m.querySelectorAll('[data-cgf]').forEach(x=>{const on=x===b;x.classList.toggle('on',on);x.setAttribute('aria-pressed',on)});draw()});
  m.querySelector('#csort').onchange=e=>{settings.sort=e.target.value;cgShown=0;saveSettings();updCount();draw()};
  draw();
  m.querySelectorAll('[data-open]').forEach(el=>el.onclick=()=>openEntry(el.dataset.open));
}
// total copies of the same card (same card, same language, same list: owned or wishlist), across all entries
const copyKey=x=>x.cardId+'|'+x.lang+'|'+(x.status==='wish'?1:0);
const copyCounts=taskCache(()=>{const m=new Map();for(const x of collection){const k=copyKey(x);m.set(k,(m.get(k)||0)+(x.qty||1))}return m});
const copiesOf=e=>copyCounts().get(copyKey(e))||0;
const copyGroups=taskCache(()=>{const m=new Map();for(const x of collection){const k=copyKey(x);m.has(k)?m.get(k).push(x):m.set(k,[x])}return m});
// vignette de la Collection : valeur et plus-value de tous les exemplaires de la carte ({v:null} si aucun prix connu)
function groupValue(e){
  let v=null,vb=0,b=0;for(const x of copyGroups().get(copyKey(e))||[e]){const p=entryValue(x),q=x.qty||1;if(p==null)continue;v=(v||0)+p*q;if(x.buy>0){vb+=p*q;b+=x.buy*q}}
  return {v,ch:b>0?(vb-b)/b*100:null};
}
// exemplaires gradés de la même carte (étoile des vignettes, brief fiche-roue-gradees.md)
const gradedCounts=taskCache(()=>{const m=new Map();for(const x of collection)if(x.grade?.co&&x.status!=='wish'){const k=copyKey(x);m.set(k,(m.get(k)||0)+(x.qty||1))}return m});
const gainOf=e=>e.buy>0&&entryValue(e)!=null?(entryValue(e)-e.buy)*e.qty:-Infinity;
function openDealSheet(){
  const cur=settings.dealPct||5;
  const m=openModal(`<div class="mpad"><h2 style="margin:0 40px 6px 0">🏷 ${t('deal_cfg')}</h2><p class="muted small" style="margin:0 0 14px">${t('deal_cfg_d')}</p>
    <div class="ev-seg">${[5,10,15,20,25].map(p=>`<button type="button" data-dp="${p}" class="${p===cur?'on':''}">−${p} %</button>`).join('')}</div>
    <p class="muted small" style="margin:12px 0 0">${t('deal_cfg_n')}</p></div>`,'sm');
  m.querySelectorAll('[data-dp]').forEach(b=>b.onclick=()=>{settings.dealPct=+b.dataset.dp;saveSettings();closeModal();render();toast(t('deal_saved',{p:b.dataset.dp}));pushSave().catch(()=>{})});
}
function wishDeal(e){
  const v=entryValue(e);if(v==null)return null;
  const hc=histClean(e),h0=hc[0]?.v;const pct=h0&&hc.length>1?(v-h0)/h0*100:0;
  const hit=e.alert?.dir==='below'&&v<=e.alert.price;
  return hit||pct<=-(settings.dealPct||5)?{hit,pct}:null;
}
function entryTile(e,opts={}){
  const nCopies=opts.wish?1:copiesOf(e),gv=opts.wish?null:groupValue(e);
  const v=entryValue(e);
  // wishlist: change since the card was added (a drop is good news for a buyer → green); collection: gain vs purchase price
  const hc=opts.wish?histClean(e):[],h0=hc[0]?.v;   // prix suspects ignorés (lot 1)
  const ch=opts.wish?(h0&&v!=null&&hc.length>1?(v-h0)/h0*100:null):gv.ch;
  const good=opts.wish?ch<=0:ch>=0;
  // exemplaire gradé (Collection) : cadre façon boîtier, drapeau / note / compteur dans une bande au-dessus de l'image (brief du 7 déc.)
  const nG=opts.wish?0:gradedCounts().get(copyKey(e))||0;   // un exemplaire de la carte est gradé : étoile dorée (le boîtier est dans la fiche)
  return `<div class="tile ${opts.remove?'has-x':''} ${nCopies>1?'has-count':''}" data-uid="${e.uid}">
    ${nCopies>1?`<span class="badge" title="${esc(t('copies',{n:nCopies}))}">${nCopies}</span>`:''}<span class="lbadge">${FLAGS[e.lang]}</span>${
        multiGame()&&!gvActive()?`<span class="tgame">${gdot(gameOf(e))}</span>`:''}${opts.bell?`<button class="wbtn bbtn ${e.alert?'on':''} ${
        e.alert?.hit?'hit':''}" data-bell="${e.uid}" aria-label="${esc(t('alert_cfg'))}" title="${
        esc(e.alert?(e.alert.dir==='below'?'≤ ':'≥ ')+fmtEur(e.alert.price):t('alert_cfg'))}">${BELL}</button>`:''}${
        opts.remove?`<button class="wbtn xbtn" data-x="${e.uid}" aria-label="${esc(t('wish_remove'))}" title="${esc(t('wish_remove'))}">${XICON}</button>`:''}
    <div class="img${isSealed(e)?' sl-img':''}">${isSealed(e)?sealedIcon(e.ptype)+`<span class="sl-set">${esc(e.setName||sealedType(e.ptype))}</span>`:
        imgTag(e.image,e.setId,e.localId,e.name,'low','',e.lang)}${
        nG?`<span class="gstar" role="img" aria-label="${esc(t('graded_n',{n:nG}))}" title="${esc(t('graded_n',{n:nG}))}"><i>${nG>9?'9+':nG>1?nG:''}</i></span>`:
        e.grade?.co?`<span class="gbadge">${esc(gradeStr(e))}</span>`:!opts.wish&&gcSt(e)?gcBadge(e.gc):''}</div>
    <div class="nm" title="${esc(e.name)}">${opts.wish?`<button class="prio ${e.prio?'on':''}" data-prio="${e.uid}" aria-pressed="${!!e.prio}" aria-label="${esc(t('prio'))}" title="${esc(t('prio'))}">${e.prio?'★':'☆'}</button>`:''}${e.alert&&!opts.bell?`<span title="${t('alert')}">🔔 </span>`:''}${esc(e.name)}</div>
    <div class="meta">${isSealed(e)?esc(sealedType(e.ptype))+(e.setName?' · '+esc(e.setName):''):`${e.manualCard?`<span class="man-tag">${t('man_tag')}</span> `:''}${esc(e.setName||'')}${e.setName?' · ':''}${esc(numLabel(e.localId,e.official))}${e.variant&&e.variant!=='normal'?' · '+t('v_'+e.variant):''}`}</div>
    <div class="row"><span class="price">${
        (()=>{const ck=!(e.manual>0)&&!(e.myPrice?.v>0)&&priceCheck(e);return ck&&!ck.alt?`<span class="pchk" title="${esc(t('chk_tip'))}">⚠ ${
        t('chk_short')}</span>`:(opts.wish?v:gv.v)!=null?fmtEur(opts.wish?v:gv.v)+(nCopies>1&&!settings.hidePrices?` <span class="muted small">· ×${
        nCopies}</span>`:'')+(ck||(gameOf(e)!=='op'&&!(e.manual>0)&&!(e.myPrice?.v>0)&&tcpOnly(e))?` <span class="pchk-src" title="${
        esc(t(ck?'chk_tcp_tip':'tcp_only_tip'))}">TCGP</span>`:''):'<span class="muted small">'+t('price_unavailable')+'</span>'})()}${
        opts.wish&&(e.qty||1)>1?` <span class="muted small">×${e.qty}</span>`:''}</span><span class="small ${good?'pos':'neg'}" ${
        opts.wish&&ch!=null?`title="${esc(t('since_added'))}"`:''}>${ch!=null&&Math.abs(ch)>=0.05?fmtPct(ch):''}</span></div>
  </div>`;
}
/* ============ wishlist sharing: public link (Supabase table shared_wishlists, see supabase/share.sql) ============ */
const shareUrl=tok=>APP_URL+'?w='+tok;
function wishSnapshot(){
  return collection.filter(e=>e.status==='wish').sort((a,b)=>(b.prio?1:0)-(a.prio?1:0)||(entryValue(b)||0)-(entryValue(a)||0)).slice(0,300)
    .map(e=>({n:e.name,s:e.setName||'',sid:e.setId||'',l:String(e.localId||''),o:e.official||null,i:e.image||'',g:e.lang,p:e.prio?1:0,q:e.qty||1,v:entryValue(e)!=null?Math.round(entryValue(e)*100)/100:null}));
}
async function shareGet(){const{data,error}=await sb.from('shared_wishlists').select('token,show_prices').eq('user_id',user.id).maybeSingle();if(error)throw error;return data}
async function sharePush(prices){
  if(!sb||!user)return null;
  const row={user_id:user.id,data:wishSnapshot(),updated_at:new Date().toISOString()};if(prices!=null)row.show_prices=prices;
  const{data,error}=await sb.from('shared_wishlists').upsert(row,{onConflict:'user_id'}).select('token,show_prices').single();
  if(error)throw error;return data;
}
// SHARE_LOGO: drawing in icons.js
// share image: drawn on a canvas (1080 px wide, portrait), 8 cards max then "+N"
function loadImg(srcs){return new Promise(res=>{let i=0;const next=()=>{if(i>=srcs.length)return res(null);const im=new Image();im.crossOrigin='anonymous';im.onload=()=>res(im);im.onerror=next;im.src=srcs[i++]};next()})}
const wishSorted=()=>collection.filter(e=>e.status==='wish').sort((a,b)=>(b.prio?1:0)-(a.prio?1:0)||(entryValue(b)||0)-(entryValue(a)||0));
// cards chosen for the share image (settings.shareSel = uids), or the whole wishlist when nothing is chosen
const shareList=()=>{const all=wishSorted(),sel=settings.shareSel;if(!sel?.length)return all;const k=all.filter(e=>sel.includes(e.uid));return k.length?k:all};
async function makeWishImage(prices,withArt=true){
  const list=shareList();
  const n=list.reduce((a,e)=>a+(e.qty||1),0),tot=list.reduce((a,e)=>a+(entryValue(e)||0)*(e.qty||1),0);
  const show=list.length>9?list.slice(0,8):list.slice(0,9),more=list.length-show.length;
  const W=1080,P=60,G=26,cols=3,cw=(W-2*P-G*(cols-1))/cols,ch=cw*88/63,th=prices?92:84,rows=Math.ceil((show.length+(more?1:0))/cols);
  const H=Math.round(P+120+70+rows*(ch+th)+(rows-1)*G+60+P);
  const cv=document.createElement('canvas');cv.width=W;cv.height=H;const x=cv.getContext('2d');
  try{await document.fonts?.ready}catch(_){}
  const F='Outfit, system-ui, -apple-system, Segoe UI, sans-serif';
  const bg=x.createRadialGradient(W/2,0,0,W/2,0,H*.9);bg.addColorStop(0,'#1d2d55');bg.addColorStop(.45,'#14213D');bg.addColorStop(1,'#0b1226');x.fillStyle=bg;x.fillRect(0,0,W,H);
  const rr=(X,Y,w,h,r)=>{x.beginPath();x.moveTo(X+r,Y);x.arcTo(X+w,Y,X+w,Y+h,r);x.arcTo(X+w,Y+h,X,Y+h,r);x.arcTo(X,Y+h,X,Y,r);x.arcTo(X,Y,X+w,Y,r);x.closePath()};
  const fit=(txt,max)=>{if(x.measureText(txt).width<=max)return txt;while(txt.length>1&&x.measureText(txt+'…').width>max)txt=txt.slice(0,-1);return txt+'…'};
  const logo=await loadImg(['data:image/svg+xml;charset=utf-8,'+encodeURIComponent(SHARE_LOGO)]);
  if(logo){x.save();rr(P,P,96,96,22);x.clip();x.drawImage(logo,P,P,96,96);x.restore()}
  x.fillStyle='#fff';x.font=`700 54px ${F}`;x.textBaseline='alphabetic';x.fillText(t('share_img_t'),P+122,P+52);
  x.fillStyle='#aab4cc';x.font=`400 27px ${F}`;x.fillText('Gleamvault · '+fmtDate(new Date()),P+122,P+92);
  let y=P+120+46;x.font=`400 30px ${F}`;x.fillStyle='#c9d2e6';x.fillText(t('wish_count',{n}),P,y);
  if(prices&&tot){x.textAlign='right';x.font=`700 36px ${F}`;x.fillStyle='#FFC81E';const tv=fmtEur(tot)||'';x.fillText(tv,W-P,y);const tw=x.measureText(tv).width;x.font=`400 30px ${F}`;x.fillStyle='#c9d2e6';x.fillText(t('shared_budget')+' ',W-P-tw,y);x.textAlign='left'}
  y=P+120+70;
  const arts=withArt?await Promise.all(show.map(e=>loadImg(imgCandidates(e.image,e.setId,e.localId,'high',e.lang)))):[];
  show.forEach((e,i)=>{
    const cx=P+(i%cols)*(cw+G),cy=y+Math.floor(i/cols)*(ch+th+G);
    x.save();x.shadowColor='rgba(0,0,0,.4)';x.shadowBlur=24;x.shadowOffsetY=10;rr(cx,cy,cw,ch,16);x.fillStyle='#24304f';x.fill();x.restore();
    if(arts[i]){x.save();rr(cx,cy,cw,ch,16);x.clip();x.drawImage(arts[i],cx,cy,cw,ch);x.restore()}
    else{x.fillStyle='#aab4cc';x.font=`600 24px ${F}`;x.textAlign='center';x.fillText(fit(e.name,cw-30),cx+cw/2,cy+ch/2);x.textAlign='left'}
    if(e.prio){x.beginPath();x.arc(cx+30,cy+30,20,0,7);x.fillStyle='#FFC81E';x.fill();x.fillStyle='#1a1d24';x.font=`700 24px ${F}`;x.textAlign='center';x.fillText('★',cx+30,cy+39);x.textAlign='left'}
    if((e.qty||1)>1){x.beginPath();x.arc(cx+cw-30,cy+30,20,0,7);x.fillStyle='rgba(0,0,0,.65)';x.fill();x.fillStyle='#fff';x.font=`700 22px ${F}`;x.textAlign='center';x.fillText('×'+e.qty,cx+cw-30,cy+38);x.textAlign='left'}
    x.fillStyle='#fff';x.font=`700 27px ${F}`;x.fillText(fit(e.name,cw),cx,cy+ch+36);
    const v=entryValue(e),pv=prices&&v!=null?fmtEur(v):'';
    x.font=`700 24px ${F}`;const pw=pv?x.measureText(pv).width+10:0;
    x.fillStyle='#aab4cc';x.font=`400 22px ${F}`;x.fillText(fit((e.setName?e.setName+' · ':'')+numLabel(e.localId,e.official),cw-pw),cx,cy+ch+68);
    if(pv){x.fillStyle='#fff';x.font=`700 24px ${F}`;x.textAlign='right';x.fillText(pv,cx+cw,cy+ch+68);x.textAlign='left'}
  });
  if(more){const i=show.length,cx=P+(i%cols)*(cw+G),cy=y+Math.floor(i/cols)*(ch+th+G);x.setLineDash([12,10]);x.lineWidth=3;x.strokeStyle='#3a4a75';rr(cx+2,cy+2,cw-4,ch-4,16);x.stroke();x.setLineDash([]);x.fillStyle='#c9d2e6';x.font=`700 52px ${F}`;x.textAlign='center';x.fillText('+'+more,cx+cw/2,cy+ch/2+18);x.textAlign='left'}
  x.fillStyle='#8592ad';x.font=`400 23px ${F}`;x.fillText(list.some(e=>e.prio)?'★ '+t('share_img_prio'):'',P,H-P);x.textAlign='right';x.fillText(prices?t('share_img_src'):t('share_img_made'),W-P,H-P);x.textAlign='left';
  return new Promise((res,rej)=>{try{cv.toBlob(b=>b?res(b):rej(new Error('blob')),'image/png')}catch(err){rej(err)}});
}
async function wishImageBlob(prices){try{return await makeWishImage(prices,true)}catch(_){return makeWishImage(prices,false)}} // card art from another site may block export: then without art
async function openShareSheet(tab='img'){
  const m=openModal(`<div class="mpad"><h2 style="margin:0 40px 10px 0">${t('share_t')}</h2>
    <div class="ev-seg" style="margin-bottom:14px"><button type="button" data-tab="img" class="${tab==='img'?'on':''}">🖼 ${t('share_tab_img')}</button><button type="button" data-tab="link" class="${tab==='link'?'on':''}">🔗 ${t('share_tab_link')}</button></div>
    <div id="shBody"><p class="muted"><span class="spin"></span></p></div></div>`,'sm');
  m.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>{if(b.dataset.tab!==tab)openShareSheet(b.dataset.tab)});
  const body=m.querySelector('#shBody');
  if(tab==='img'){
    let prices=!!settings.shareImgPrices&&!settings.hidePrices,blob=null,url='';
    const drawImg=async()=>{
      const nSel=settings.shareSel?.length?shareList().length:0;
      body.innerHTML=`<div class="sh-imgbox"><span class="spin"></span></div>
        <div class="s-line"><span>${nSel?t('share_sel_n',{n:nSel}):t('share_sel_all')}</span><button type="button" class="btn btn-sm" id="shPick">${t('share_pick')}</button></div>
        ${settings.hidePrices?'':`<label class="s-line"><span>${t('share_prices')}</span><input type="checkbox" id="shIP" ${prices?'checked':''}></label>`}
        <button class="btn primary" id="shImgGo" style="width:100%;margin-top:12px" disabled>↗ ${t('share_img_send')}</button>`;
      const sip=m.querySelector('#shIP');if(sip)sip.onchange=e=>{prices=e.target.checked;settings.shareImgPrices=prices;saveSettings();drawImg()};
      m.querySelector('#shPick').onclick=()=>{
        const all=wishSorted();let sel=new Set((settings.shareSel?.length?shareList():all.slice(0,all.length>9?8:9)).map(e=>e.uid));
        const drawPick=()=>{body.innerHTML=`<p class="muted small" style="margin:0 0 8px">${t('share_pick_d')}</p>
          <div class="sh-pick">${all.map(e=>`<button type="button" class="sh-pc ${sel.has(e.uid)?'on':''}" data-u="${e.uid}" aria-pressed="${sel.has(e.uid)}" title="${esc(e.name)}">${imgTag(e.image,e.setId,e.localId,e.name,'low','',e.lang)}<span class="sh-ck">✓</span>${e.prio?'<span class="sh-pr">★</span>':''}<span class="sh-pn">${esc(e.name)}</span></button>`).join('')}</div>
          <div class="sh-pbar"><button type="button" class="linkbtn" id="shAll">${t('share_pick_auto')}</button><span class="muted small" id="shCnt"></span><button type="button" class="btn primary btn-sm" id="shOk">${t('share_pick_ok')}</button></div>`;
          const cnt=()=>{body.querySelector('#shCnt').textContent=t('share_sel_n',{n:sel.size})+(sel.size>9?' · '+t('share_pick_more'):'');body.querySelector('#shOk').disabled=!sel.size};cnt();
          body.querySelectorAll('.sh-pc').forEach(c=>c.onclick=()=>{const u=c.dataset.u;sel.has(u)?sel.delete(u):sel.add(u);c.classList.toggle('on',sel.has(u));c.setAttribute('aria-pressed',sel.has(u));cnt()});
          body.querySelector('#shAll').onclick=()=>{settings.shareSel=null;saveSettings();drawImg()};
          body.querySelector('#shOk').onclick=()=>{settings.shareSel=[...sel];saveSettings();drawImg()};};
        drawPick();
      };
      blob=await wishImageBlob(prices);if(url)URL.revokeObjectURL(url);url=URL.createObjectURL(blob);
      const ib=body.querySelector('.sh-imgbox');if(!ib)return;ib.innerHTML=`<img src="${url}" alt="">`;
      const go=m.querySelector('#shImgGo');go.disabled=false;
      go.onclick=async()=>{const file=new File([blob],'wishlist-gleamvault.png',{type:'image/png'});
        if(navigator.canShare&&navigator.canShare({files:[file]})){try{await navigator.share({files:[file],title:t('share_title')})}catch(_){}}
        else{const a=document.createElement('a');a.href=url;a.download=file.name;document.body.appendChild(a);a.click();a.remove();toast(t('share_img_dl'))}};
    };
    drawImg();return;
  }
  body.insertAdjacentHTML('afterend',`<button class="linkbtn" id="shPrev" style="margin-top:14px">👁 ${t('share_prev')}</button>`);
  const pv=m.querySelector('#shPrev');if(pv)pv.onclick=()=>{closeModal();const snap=wishSnapshot();setTimeout(()=>viewShared(document.getElementById('main'),{cards:settings.shareLinkPrices?snap:snap.map(c=>({...c,v:null})),prices:!!settings.shareLinkPrices,updated:new Date().toISOString()}),250)};
  if(!user||!sb){body.innerHTML=`<p class="muted">${t('share_need_acc')}</p><button class="btn primary" id="shAcc">${t('tour_acc')}</button>`;m.querySelector('#shAcc').onclick=()=>{closeModal();openAccount()};return}
  let row=null;
  const draw=()=>{
    if(!row){body.innerHTML=`<p class="muted">${t('share_link_d')}</p>
      ${settings.hidePrices?'':`<label class="s-line"><span>${t('share_prices')}</span><input type="checkbox" id="shPr"></label>`}
      <button class="btn primary" id="shMake" style="width:100%;margin-top:12px">🔗 ${t('share_make')}</button>`;
      m.querySelector('#shMake').onclick=async ev=>{ev.target.disabled=true;try{row=await sharePush(m.querySelector('#shPr')?.checked??false);settings.shareOn=user.id;settings.shareLinkPrices=!!row?.show_prices;saveSettings();draw()}catch(e){console.warn(e);body.insertAdjacentHTML('beforeend',`<p class="neg small">${t('share_err')}</p>`);ev.target.disabled=false}};
      return}
    const url=shareUrl(row.token);
    body.innerHTML=`<p class="muted small" style="margin:0 0 8px">${t('share_live')}</p>
      <div class="sh-url"><input type="text" readonly value="${esc(url)}" id="shUrl"><button class="btn btn-sm" id="shCopy">${t('copy')}</button></div>
      ${navigator.share?`<button class="btn primary" id="shSend" style="width:100%;margin-top:10px">↗ ${t('share_send')}</button>`:''}
      ${settings.hidePrices?'':`<label class="s-line"><span>${t('share_prices')}</span><input type="checkbox" id="shPr" ${row.show_prices?'checked':''}></label>`}
      <button class="linkbtn neg" id="shOff" style="margin-top:12px">${t('share_off')}</button>`;
    m.querySelector('#shUrl').onfocus=e=>e.target.select();
    m.querySelector('#shCopy').onclick=async()=>{try{await navigator.clipboard.writeText(url);toast(t('copied'))}catch(_){m.querySelector('#shUrl').select()}};
    const sd=m.querySelector('#shSend');if(sd)sd.onclick=()=>navigator.share({title:t('share_title'),url}).catch(()=>{});
    const spr=m.querySelector('#shPr');if(spr)spr.onchange=async e=>{try{row=await sharePush(e.target.checked);settings.shareLinkPrices=!!row?.show_prices;saveSettings()}catch(_){toast(t('err_net'))}};
    m.querySelector('#shOff').onclick=async()=>{if(!await confirmBox(t('share_off_q')))return;try{const{error}=await sb.from('shared_wishlists').delete().eq('user_id',user.id);if(error)throw error;row=null;settings.shareOn=false;settings.shareLinkPrices=false;saveSettings();openShareSheet()}catch(_){toast(t('err_net'))}};
  };
  try{row=await shareGet();if(row){settings.shareOn=user.id;settings.shareLinkPrices=!!row.show_prices;saveSettings();sharePush().catch(()=>{})}draw()}
  catch(e){console.warn(e);body.innerHTML=`<p class="muted">${t('share_unavail')}</p>`}
}
async function viewShared(m,local){
  m.innerHTML=`<div class="shared"><p class="muted"><span class="spin"></span></p></div>`;
  let res=local||null;
  if(!res)try{if(!sb&&sbReady)await sbReady;if(!sb)throw 0;const{data,error}=await sb.rpc('get_shared_wishlist',{p_token:SHARED_TOKEN});if(error)throw error;res=data}catch(e){console.warn(e)}
  const box=m.querySelector('.shared');if(!box)return;
  if(local)box.insertAdjacentHTML('beforebegin',`<div class="man-ban"><span>👁 ${t('share_prev_ban')}</span><a class="btn btn-sm" href="#wishlist" id="shPrevBack">${t('share_prev_back')}</a></div>`);
  const pb=m.querySelector('#shPrevBack');if(pb)pb.onclick=ev=>{ev.preventDefault();location.hash='#wishlist';render()};
  if(!res){box.innerHTML=`<h1>${t('shared_t')}</h1><p class="muted">${t('shared_gone')}</p><a class="btn primary" href="${esc(APP_URL)}">${t('shared_cta')}</a>`;return}
  // the shared data was written by someone else: numbers forced to numbers, codes to safe values, pictures to known hosts
  const IMG_OK=/^https:\/\/(assets\.tcgdex\.net|cards\.scryfall\.io|images\.scrydex\.com|optcgapi\.com|www\.optcgapi\.com|en\.onepiece-cardgame\.com)\//;
  const cards=(Array.isArray(res.cards)?res.cards:[]).filter(c=>c&&typeof c==='object').map(c=>({q:Math.min(9999,Math.max(1,parseInt(c.q)||1)),v:Number.isFinite(+c.v)&&c.v!=null&&c.v!==''?+c.v:null,
    g:['fr','en','ja'].includes(c.g)?c.g:'',i:typeof c.i==='string'&&IMG_OK.test(c.i)?safeId(c.i):'',sid:safeId(c.sid),l:safeId(c.l),o:safeId(c.o),n:String(c.n??''),s:String(c.s??''),p:!!c.p}));
  const n=cards.reduce((a,c)=>a+c.q,0),tot=res.prices?cards.reduce((a,c)=>a+(c.v||0)*c.q,0):0;
  box.innerHTML=`<h1>${t('shared_t')}</h1>
    <p class="muted" style="margin:-6px 0 14px">${t('wish_count',{n})}${res.prices&&tot&&!settings.hidePrices?` · ${t('shared_budget')} <b style="color:var(--text)">${fmtEur(tot)}</b>`:''}${res.updated?` · ${t('shared_upd',{d:esc(fmtDate(res.updated))})}`:''}</p>
    <div class="grid">${cards.map(c=>`<div class="tile"><span class="lbadge">${FLAGS[c.g]||''}</span>${c.q>1?`<span class="badge">${c.q}</span>`:''}
      <div class="img">${imgTag(c.i,c.sid,c.l,c.n,'low','',c.g)}</div>
      <div class="nm">${c.p?'<span class="prio on">★</span>':''}${esc(c.n)}</div>
      <div class="meta">${esc(c.s)}${c.s?' · ':''}${esc(numLabel(c.l,c.o))}</div>
      ${res.prices&&c.v!=null?`<div class="row"><span class="price">${fmtEur(c.v)}</span></div>`:''}</div>`).join('')}</div>
    <div class="shared-cta"><p class="muted">${t('shared_made')}</p><a class="btn primary" href="${esc(APP_URL)}">${t('shared_cta')}</a></div>`;
}
