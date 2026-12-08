'use strict';
/* ============ boot ============ */
initSupabase();
// fetch the charts library quietly once the app is up, so Valeur draws at once (from the cache on later launches)
addEventListener('load',()=>setTimeout(()=>{if(!saveData())loadChart().catch(()=>{})},4000),{once:true});
/* ============ guided tour (first launch, can be replayed from Settings) ============ */
const tour={i:0,steps:null,el:null,poll:null,n0:0};
function tourTarget(v){return (matchMedia('(max-width:720px)').matches?document.querySelector(`#tabbar a[href="#${v}"]`):document.querySelector(`#nav a[href="#${v}"]`))}
function tourEnd(goColl){
  clearInterval(tour.poll);tour.poll=null;flagSet('pf_tour',1);
  tour.el?.remove();tour.el=null;window.removeEventListener('resize',tourPlace);document.getElementById('main').removeEventListener('scroll',tourPlace);
  if(goColl)location.hash='#collection';
}
function tourStart(){
  tour.steps=[
    {welcome:true},
    {v:'collection',k:'tour_coll'},{v:'add',k:'tour_add'},{v:'wishlist',k:'tour_wish'},{v:'evolution',k:'tour_value'},{v:'collection',k:'tour_safe',tg:'#privBtn'},{v:'data',k:'tour_set'},
    {try:'pick'},{try:'search'},{try:'add'},{done:true}];
  tour.i=0;tour.el?.remove();
  tour.el=document.createElement('div');tour.el.className='tour';
  tour.el.innerHTML='<div class="tour-block"></div><div class="tour-ring"></div><div class="tour-bub" role="dialog" aria-live="polite"></div>';
  document.body.appendChild(tour.el);
  window.addEventListener('resize',tourPlace);document.getElementById('main').addEventListener('scroll',tourPlace,{passive:true});
  tourShow();
}
function tourShow(){
  const s=tour.steps[tour.i],b=tour.el.querySelector('.tour-bub'),total=tour.steps.filter(x=>x.v).length;
  clearInterval(tour.poll);tour.poll=null;
  const skip=`<button class="linkbtn" data-tskip>${t('tour_skip')}</button>`;
  tour.el.classList.toggle('free',!!s.try);tour.el.classList.toggle('center',!!(s.welcome||s.done));
  if(s.welcome){
    b.innerHTML=`<div class="tour-logo">${document.querySelector('.logo svg')?.outerHTML||''}</div><h2>${t('tour_hi')}</h2><p>${t('tour_hi_d')}</p><div class="tour-btns">${skip}<button class="btn primary" data-tnext>${t('tour_go')}</button></div>`;
  }else if(s.v){
    if(s.tg&&location.hash!=='#'+s.v){location.hash='#'+s.v;setTimeout(tourPlace,350)}
    const n=tour.i;b.innerHTML=`<div class="tour-step">${n} / ${total}</div><p>${t(s.k)}</p><div class="tour-btns">${skip}<button class="btn primary" data-tnext>${t(n===total?'tour_try':'tour_next')}</button></div>`;
  }else if(s.try==='pick'){
    if(location.hash!=='#add')location.hash='#add';
    b.innerHTML=`<div class="tour-step">${t('tour_trial')}</div><p>${t('tour_pick')}</p><div class="tour-btns">${skip}<button class="btn primary" data-tnext>${t('tour_next')}</button></div>`;
    setTimeout(tourPlace,350);   // Ajouter is drawn after the hash change
  }else if(s.try==='search'){
    if(location.hash!=='#add')location.hash='#add';
    b.innerHTML=`<div class="tour-step">${t('tour_trial')}</div><p>${t('tour_search')}</p><div class="tour-btns">${skip}</div>`;
    tour.n0=collection.filter(x=>x.status!=='wish').reduce((a,x)=>a+(x.qty||1),0);
    tour.poll=setInterval(()=>{if(document.querySelector('#sgrid .tile')){tour.i++;tourShow()}},400);
  }else if(s.try==='add'){
    b.innerHTML=`<div class="tour-step">${t('tour_trial')}</div><p>${t('tour_addit')}</p><div class="tour-btns">${skip}</div>`;
    tour.poll=setInterval(()=>{const n=collection.filter(x=>x.status!=='wish').reduce((a,x)=>a+(x.qty||1),0);if(n>tour.n0){tour.i++;tourShow()}else if(!document.querySelector('#sgrid .tile')&&!document.getElementById('ov')){tour.i--;tourShow()}else tourPlace()},400);
  }else if(s.done){
    b.innerHTML=user?`<div class="tour-logo big">🎉</div><h2>${t('tour_bravo')}</h2><p>${t('tour_bravo_u')}</p><div class="tour-btns"><button class="btn primary" data-tend>${t('tour_end')}</button></div>`
      :`<div class="tour-logo big">🎉</div><h2>${t('tour_bravo')}</h2><p>${t('tour_bravo_d')}</p><div class="tour-col"><button class="btn primary" data-tacc>${t('tour_acc')}</button><button class="btn" data-tend>${t('tour_local')}</button></div><p class="tour-note">${t('tour_local_d')}</p>`;
  }
  b.querySelector('[data-tskip]')?.addEventListener('click',()=>tourEnd(false));
  b.querySelector('[data-tnext]')?.addEventListener('click',()=>{tour.i++;tourShow()});
  b.querySelector('[data-tend]')?.addEventListener('click',()=>tourEnd(true));
  b.querySelector('[data-tacc]')?.addEventListener('click',()=>{tourEnd(true);setTimeout(openAccount,250)});
  requestAnimationFrame(tourPlace);
}
function tourPlace(){
  if(!tour.el)return;
  const s=tour.steps[tour.i],ring=tour.el.querySelector('.tour-ring'),b=tour.el.querySelector('.tour-bub');
  let tg=null;
  if(s.tg)tg=document.querySelector(s.tg);
  else if(s.v)tg=tourTarget(s.v);
  else if(s.try==='pick')tg=document.querySelector('.add-top');
  else if(s.try==='search')tg=(document.querySelector('#sq')||document.querySelector('#mq'))?.closest('.searchbox');
  else if(s.try==='add')tg=document.getElementById('ov')?null:document.querySelector('#sgrid .tile');
  if(!tg){ring.style.display='none';const bw=Math.min(320,innerWidth-24);b.style.cssText=tour.el.classList.contains('center')?'':`left:${(innerWidth-bw)/2}px;width:${bw}px;bottom:${matchMedia('(max-width:720px)').matches?96:24}px`;b.dataset.arrow='';return}   // centred cards: no bottom, or top+bottom would squeeze the card
  const r=tg.getBoundingClientRect(),pad=6;
  const rl=Math.max(2,r.left-pad),rr=Math.min(innerWidth-2,r.right+pad);   // keep the ring inside the screen (tabs at the edges)
  ring.style.cssText=`display:block;left:${rl}px;top:${r.top-pad}px;width:${rr-rl}px;height:${r.height+pad*2}px`;
  const bw=Math.min(320,innerWidth-24);b.style.cssText=`left:12px;top:0;width:${bw}px;visibility:hidden`;const bh=b.offsetHeight||160,below=r.bottom+16+bh<innerHeight;
  const x=Math.max(12,Math.min(innerWidth-bw-12,r.left+r.width/2-bw/2));
  b.style.cssText=`left:${x}px;width:${bw}px;${below?`top:${r.bottom+14}px`:`top:${Math.max(12,r.top-bh-18)}px`}`;
  b.dataset.arrow=below?'up':'down';b.style.setProperty('--ax',(r.left+r.width/2-x)+'px');
}

/* ============ manual cards: brand-new cards not yet in the TCGdex database ============ */
const MANUAL_DAYS=60;
const manualCards=()=>collection.filter(e=>e.manualCard);
const manualMatches={}; // uid -> TCGdex card id found for it
function manualStale(){const lim=Date.now()-MANUAL_DAYS*864e5;return manualCards().filter(e=>!manualMatches[e.uid]&&(e.keepSince||e.added||0)<lim)}
// look for the real card: same set + same number, or same name + same number
function matchManual(lang){
  const data=idx[lang];if(!data)return 0;let n=0;
  for(const e of manualCards()){
    if(e.lang!==lang||manualMatches[e.uid])continue;
    const num=parseInt(e.localId,10),nm=norm(e.name);
    const c=data.cards.find(c=>parseInt(c.l,10)===num&&((e.setId&&c.s===e.setId)||(c.k||(c.k=norm(c.n)))===nm)&&c.id!==e.dismissMatch);
    if(c){manualMatches[e.uid]=c.id;n++}
  }
  return n;
}
async function linkManual(uids){
  let ok=0;
  for(const u of uids){
    const e=collection.find(x=>x.uid===u),cid=manualMatches[u];if(!e||!cid)continue;
    try{
      const d=await getDetail(e.lang,cid);
      const variant=d.variants?.[e.variant]?e.variant:(VARIANTS.find(v=>d.variants?.[v])||e.variant);
      Object.assign(e,{cardId:cid,name:d.name,setId:d.set?.id,setName:setNameFor(e.lang,d.set),localId:String(d.localId),official:d.set?.cardCount?.official||null,rarity:d.rarity||'',image:d.image||'',variant,price:pickPrice(d.pricing,variant,d.variants?.normal),tcp:d.pricing?.tcgplayer||null,upd:Date.now()});
      delete e.manualCard;delete e.keepSince;delete e.dismissMatch;delete manualMatches[u];pushHistory(e);ok++;
    }catch(_){}
  }
  if(ok){saveCollection();render();toast(t('man_linked',{n:ok}))}else toast(t('err_net'));
}
// Backup reminder for people without an account: their collection only lives on this device. From 50 cards, then monthly:
// « Create a free account » / « Export a backup » / « Later » (30 days). An account or an export stops it.
const BACKUP_MIN=50,BACKUP_EVERY=30*864e5;
function exportBackup(){download(`gleamvault-${today()}.json`,JSON.stringify({app:'gleamvault',version:1,exported:new Date().toISOString(),collection,snapshots},null,1),'application/json');settings.lastBackup=Date.now();saveSettings();document.getElementById('bkBan')?.remove()}
const hasSavedSession=()=>{try{return Object.keys(localStorage).some(k=>/^sb-.+-auth-token$/.test(k))}catch(e){return false}};
const backupDue=()=>authKnown&&!user&&!hasSavedSession()&&!SHARED_TOKEN&&collection.length>=BACKUP_MIN&&Date.now()-Math.max(settings.lastBackup||0,settings.backupLater||0)>BACKUP_EVERY;
function backupBanner(){
  if(!backupDue())return '';
  return `<div class="man-ban bk-ban" id="bkBan"><span>💾 ${t('bk_text',{n:totals(collection.filter(e=>e.status!=='wish')).count})}</span><span class="bk-acts"><button class="btn btn-sm primary" id="bkAcc">${t('bk_account')}</button><button class="btn btn-sm" id="bkExp">${t('bk_export')}</button><button class="btn btn-sm ghost" id="bkLater">${t('bk_later')}</button></span></div>`;
}
function bindBackupBanner(m){
  const b=m.querySelector('#bkBan');if(!b)return;
  b.querySelector('#bkAcc').onclick=()=>openAccount();
  b.querySelector('#bkExp').onclick=exportBackup;
  b.querySelector('#bkLater').onclick=()=>{settings.backupLater=Date.now();saveSettings();b.remove()};
}
function manualBanner(){
  const found=manualCards().filter(e=>manualMatches[e.uid]),stale=manualStale();
  return (found.length?`<div class="man-ban ok"><span>🔗 ${t('man_found',{n:found.length})}</span><button class="btn btn-sm primary" id="manLink">${t('man_link_btn')}</button></div>`:'')
    +(stale.length?`<div class="man-ban"><span>⏳ ${t('man_stale',{n:stale.length,d:MANUAL_DAYS})}</span><button class="btn btn-sm" id="manCheck">${t('man_check')}</button></div>`:'');
}
function bindManualBanner(m){
  bindBackupBanner(m);
  const a=m.querySelector('#manLink');if(a)a.onclick=()=>linkManual(manualCards().filter(e=>manualMatches[e.uid]).map(e=>e.uid));
  const b=m.querySelector('#manCheck');if(b)b.onclick=openManualList;
}
// cards of the collection / wishlist whose picture could not be found anywhere (measured as they are displayed)
const noImgCards=()=>collection.filter(e=>!e.manualCard&&noImg.has(`${e.lang}|${e.setId}|${e.localId}`));
function openNoImgList(){
  const list=noImgCards();
  const txt=list.map(e=>`${e.name} · ${e.setName||e.setId} · ${e.localId}${e.official?'/'+e.official:''} (${(LANG_NAMES[e.lang]||e.lang)})`).join('\n');
  const m=openModal(`<div class="mpad"><h2 style="margin:0 40px 4px 0">${t('ni_title')}</h2><p class="muted small" style="margin:0 0 12px">${t('ni_d')}</p>
    ${list.length?list.map(e=>`<button type="button" class="man-row ni-row" data-ni="${e.uid}"><span class="lflag">${FLAGS[e.lang]||''}</span><span class="t"><b>${esc(e.name)}</b><span>${esc(e.setName||e.setId)} · ${esc(numLabel(e.localId,e.official))}</span></span></button>`).join('')
      +`<button class="btn" id="niCopy" style="width:100%;justify-content:center;margin-top:14px">${t('ni_copy')}</button>`
      :`<p class="muted">${t('ni_none')}</p>`}</div>`,'sm');
  m.querySelectorAll('[data-ni]').forEach(b=>b.onclick=()=>{closeModal();setTimeout(()=>openEntry(b.dataset.ni),60)});
  const cp=m.querySelector('#niCopy');if(cp)cp.onclick=async()=>{try{await navigator.clipboard.writeText(txt);toast(t('ni_copied',{n:list.length}))}catch(_){toast(t('err_net'))}};
}
function openErrLog(){
  const log=LS.get('pf_errlog',[]).filter(r=>obj(r)&&Number.isFinite(r.t)&&Math.abs(r.t)<8.64e15);
  const txt=log.map(r=>`${new Date(r.t).toISOString().slice(0,16).replace('T',' ')} v${r.v} ${r.h||''} — ${r.m}${r.s?' ('+r.s+')':''}`).join('\n');
  const m=openModal(`<div class="mpad"><h2 style="margin:0 40px 4px 0">${t('el_title')}</h2><p class="muted small" style="margin:0 0 12px">${t('el_d')}</p>
    ${log.length?`<pre class="el-pre">${esc(txt)}</pre><div class="row" style="gap:8px;margin-top:12px"><button class="btn primary" id="elCopy" type="button">${t('el_copy')}</button><button class="btn" id="elClear" type="button">${t('el_clear')}</button></div>`:`<p class="muted">${t('el_none')}</p>`}</div>`,'sm');
  m.querySelector('#elCopy')?.addEventListener('click',()=>{navigator.clipboard?.writeText(txt).then(()=>toast(t('el_copied')),()=>{})});
  m.querySelector('#elClear')?.addEventListener('click',()=>{LS.set('pf_errlog',[]);closeModal();render()});
}
function openRefreshLog(){
  // journal kept on the device: only well-formed lines (numbers forced), a damaged or tampered entry is skipped
  const N=v=>Number.isFinite(+v)?+v:0,log=LS.get('pf_rlog',[]).filter(r=>obj(r)&&Number.isFinite(r.ts)&&Math.abs(r.ts)<8.64e15).map(r=>({ts:r.ts,a:N(r.a),b:N(r.b),n:N(r.n)|0,f:N(r.f)|0,m:Array.isArray(r.m)?r.m.filter(obj).map(x=>({n:String(x.n??''),s:String(x.s??''),a:N(x.a),b:N(x.b),sa:/^\w{0,20}$/.test(x.sa)?x.sa:'',sb:/^\w{0,20}$/.test(x.sb)?x.sb:''})):[]})),hp=settings.hidePrices,src=s=>{const k='rl_s_'+(s||'none'),v=t(k);return v===k?t('rl_s_none'):v};
  const m=openModal(`<div class="mpad"><h2 style="margin:0 40px 4px 0">${t('rl_title')}</h2><p class="muted small" style="margin:0 0 12px">${t(hp?'rl_safe':'rl_d')}</p>
    ${log.length?log.map(r=>`<div class="rl-item"><div class="rl-h"><b>${fmtDate(new Date(r.ts).toISOString().slice(0,10))} ${new Date(r.ts).toTimeString().slice(0,5)}</b><span class="money">${fmtEur(r.a)} → ${fmtEur(r.b)}</span></div>
      <div class="muted small">${t('rl_cards',{n:r.n})}${r.f?' · '+t('rl_failed',{n:r.f}):''}</div>
      ${hp?'':r.m.length?r.m.map(x=>`<div class="rl-row"><span class="t">${esc(x.n)}<small>${esc(x.s)}</small></span><span class="money small">${fmtEur(x.a)} → ${fmtEur(x.b)}<small>${src(x.sa)}${x.sa!==x.sb?' → '+src(x.sb):''}</small></span></div>`).join(''):`<div class="muted small">${t('rl_nomove')}</div>`}</div>`).join(''):`<p class="muted">${t('rl_none')}</p>`}</div>`,'sm');
}
function openManualList(){
  const list=manualCards();
  const m=openModal(`<div class="mpad"><h2 style="margin:0 40px 4px 0">${t('man_list')}</h2><p class="muted small" style="margin:0 0 12px">${t('man_list_d',{d:MANUAL_DAYS})}</p>
    ${list.length?list.map(e=>{const age=Math.floor((Date.now()-(e.added||Date.now()))/864e5),stale=manualStale().includes(e);
      return `<div class="man-row"><div class="t"><b>${esc(e.name)}</b><span>${esc(e.setName||t('man_noset'))} · ${esc(e.localId)} · ${t('man_age',{n:age})}${stale?' · ⏳':''}</span></div>
      ${manualMatches[e.uid]?`<button class="btn btn-sm primary" data-mlink="${e.uid}">🔗 ${t('man_link_one')}</button>`:stale?`<button class="btn btn-sm" data-mkeep="${e.uid}">${t('man_keep')}</button>`:''}
      <button class="sh-edit sh-del" data-mdel="${e.uid}" aria-label="${esc(t('delete'))}"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7h16M10 7V4h4v3M6 7l1 13h10l1-13"/></svg></button></div>`}).join('')
      :`<p class="muted">${t('man_none')}</p>`}
    <button class="btn primary" id="manNew" style="width:100%;justify-content:center;margin-top:14px">＋ ${t('man_add')}</button></div>`,'sm');
  m.querySelectorAll('[data-mlink]').forEach(b=>b.onclick=()=>{closeModal();linkManual([b.dataset.mlink])});
  m.querySelectorAll('[data-mkeep]').forEach(b=>b.onclick=()=>{const e=collection.find(x=>x.uid===b.dataset.mkeep);e.keepSince=Date.now();e.upd=Date.now();saveCollection();render();closeModal();openManualList()});
  m.querySelectorAll('[data-mdel]').forEach(b=>b.onclick=()=>{const e=collection.find(x=>x.uid===b.dataset.mdel);if(!e)return;deleted[e.uid]=Date.now();LS.set('pf_deleted',deleted);collection=collection.filter(x=>x!==e);saveCollection();render();closeModal();openManualList();
    toast(t('deleted_n',{n:e.name}),{label:t('undo'),fn:()=>{delete deleted[e.uid];LS.set('pf_deleted',deleted);e.upd=Date.now();collection.push(e);saveCollection();render()}})});
  m.querySelector('#manNew').onclick=()=>openManualForm();
}
// prefill from the search that found nothing: words → name, a number → card number, a set code (e.g. "MEP") → set
function openManualForm(pref={}){
  const lang=pref.lang||settings.cardLang,data=idx[lang];
  const sets=data?Object.values(data.sets).sort((a,b)=>b.o-a.o):[];
  let name=pref.name||'',num=pref.num||'',set=pref.set||'';
  if(pref.q){const toks=pref.q.trim().split(/\s+/);const rest=[];
    for(const w of toks){const nw=norm(w);if(/^\d+(\/\d+)?$/.test(w)){num=w.split('/')[0]}else if(!set&&sets.some(s=>s.id===nw)){set=nw}else rest.push(w)}
    name=rest.join(' ')}
  const m=openModal(`<div class="mpad"><h2 style="margin:0 40px 4px 0">${t('man_add')}</h2><p class="muted small" style="margin:0 0 6px">${t('man_form_d')}</p>
    <form class="sh-form" id="manForm">
      <div class="sh-lbl">${t('man_name')} *</div><input maxlength="300" type="text" name="name" required value="${esc(name)}" placeholder="Kyogre">
      <div class="sh-lbl">${t('set')}</div><select name="set"><option value="">${t('man_set_other')}</option>${sets.map(s=>`<option value="${esc(s.id)}" ${s.id===set?'selected':''}>${esc(s.n)}</option>`).join('')}</select>
      <input maxlength="300" type="text" name="setName" placeholder="${esc(t('man_set_name'))}" style="margin-top:8px;${set?'display:none':''}">
      <div class="sh-lbl">${t('man_num')} *</div><input maxlength="20" type="text" name="num" required value="${esc(num)}" placeholder="117" inputmode="numeric">
      <div class="sh-lbl">${t('variant')}</div>${pickSeg('variant',[['normal',t('v_normal')],['reverse',t('v_reverse')],['holo',t('v_holo')]],'normal')}
      <div class="sh-lbl">${t('condition')}</div>${pickPills('cond','NM')}
      <div class="sh-lbl">${t('qty')}</div>${pickQty(1)}
      <div class="sh-lbl money">${t('man_value')}</div><input max="10000000" class="money" type="number" name="manual" min="0" step="0.01" inputmode="decimal" placeholder="${esc(t('man_value_ph'))}">
      <p class="muted small" style="margin:12px 0 0">${t('man_note')}</p>
      <div class="sh-edbtns"><button type="submit" class="btn" value="wish">♡ ${t('cta_wish')}</button><span></span><button type="submit" class="btn primary" value="owned">＋ ${t('add_btn')}</button></div>
    </form></div>`,'sm');
  const f=m.querySelector('#manForm');bindPickers(f);
  f.set.onchange=()=>{f.setName.style.display=f.set.value?'none':''};
  f.onsubmit=ev=>{
    ev.preventDefault();
    const st=sets.find(s=>s.id===f.set.value),nm=f.name.value.trim(),no=f.num.value.trim().replace(/^#/,'');
    if(!nm||!no)return;
    const e={uid:uid(),cardId:'manual-'+uid(),manualCard:true,lang,name:nm,setId:st?.id||'',setName:st?.n||f.setName.value.trim(),localId:no,official:st?.off||null,rarity:'',image:'',
      variant:f.variant.value,cond:f.cond.value,qty:Math.max(1,parseInt(f.qty.value)||1),buy:0,date:today(),status:ev.submitter?.value==='wish'?'wish':'owned',notes:'',
      manual:parseFloat(String(f.manual.value).replace(',','.'))||0,added:Date.now(),price:null,hist:[],upd:Date.now()};
    collection.push(e);saveCollection();closeModal();render();toast(t('man_added',{n:nm}));
    if(idx[lang]&&matchManual(lang))render();
  };
}
// at start-up (during the splash): load the card database of the search language, so Ajouter opens instantly,
// and of the manual cards' languages, to check them against it
setTimeout(()=>collReady.then(()=>{const L=new Set([settings.cardLang,...manualCards().map(e=>e.lang)]);L.forEach(l=>loadIndex(l).then(()=>{if(manualCards().some(e=>e.lang===l)&&matchManual(l))render()}).catch(()=>{}))}),300);

// first screen once the collection is read from IndexedDB (a few ms, hidden by the intro)
route();collReady.then(route);
if(!SHARED_TOKEN)collReady.then(()=>setTimeout(()=>openFromUrl(),700));
setTimeout(()=>{if(!SHARED_TOKEN&&!document.getElementById('tabbar').innerHTML){logErr('start-up watchdog: nothing drawn after 6 s','boot');try{route()}catch(e){logErr(e.message,'watchdog route')}}},6000);
setTimeout(refreshFx,1500);   // dollar → euro rate of the day
// splash: fade out once the first screen is drawn (kept at least 700 ms so it doesn't flash)
// full intro (~2 s) unless the device asks for reduced motion; a tap or a key skips it
{const t0=performance.timing?.navigationStart||Date.now(),sp=document.getElementById('splash');
 if(sp){const min=matchMedia('(prefers-reduced-motion: reduce)').matches?700:2250;let done=false;
  const hide=()=>{if(done)return;done=true;sp.classList.add('out');syncThemeColor();setTimeout(()=>sp.remove(),600)};
  sp.addEventListener('pointerdown',hide);addEventListener('keydown',hide,{once:true});
  // after the intro, wait for the first sync of the account (at most 1 s more) so the collection shows up to date
  const minWait=new Promise(r=>setTimeout(r,Math.max(0,min-(Date.now()-t0))));
  minWait.then(()=>Promise.race([bootSync,new Promise(r=>setTimeout(r,1000))])).then(hide)}}
// first launch: welcome + guided tour (only on a fresh device with an empty collection)
const NEWS_ID=2;   // bump to show the « Quoi de neuf ? » sheet once more to existing users
function openNews(){
  flagSet('pf_news',NEWS_ID);
  const it=(ic,k)=>`<div class="news-it"><span class="news-ic">${ic}</span><p>${t(k)}</p></div>`;
  const m=openModal(`<div class="mpad news"><h2 style="margin:0 40px 12px 0">✨ ${t('news_t')}</h2>${it(gdot('op'),'news_op')}${it('<span class="news-e">€</span>','news_fx')}${it('<span class="news-e">⌕</span>','news_noimg')}
    <div class="news-btns"><button class="btn" id="nwOk">${t('news_ok')}</button><button class="btn primary" id="nwTry">${t('news_try_op')}</button></div></div>`,'sm');
  m.querySelector('#nwOk').onclick=()=>closeModal();
  m.querySelector('#nwTry').onclick=()=>{settings.game='op';saveSettings();closeModal();setTimeout(()=>{location.hash='#add';render()},60)};
}
setTimeout(()=>Promise.all([collReady,flagsReady]).then(()=>{if(SHARED_TOKEN||recovOn||LINK_AT_BOOT)return;if(!LS.get('pf_tour',0)&&!collection.length&&!user){flagSet('pf_news',NEWS_ID);tourStart()}else{flagSet('pf_tour',1);if((+LS.get('pf_news',0)||0)<NEWS_ID&&!document.getElementById('ov'))openNews()}}),1400);
if('serviceWorker' in navigator&&location.protocol==='https:')navigator.serviceWorker.register('sw.js').catch(()=>{});
// An update made by an older version (up to 2026.11.29-152) stored the new page and its scripts, not styles.css (unknown to it):
// offline, the page would open without styles until the browser updates the worker. Once online, this page stores its own missing files.
if(window.caches&&navigator.serviceWorker)addEventListener('load',()=>setTimeout(async()=>{try{if(!navigator.onLine)return;
  const k=(await caches.keys()).find(n=>n.startsWith('gleamvault-'));if(!k)return;const c=await caches.open(k);
  for(const el of document.querySelectorAll('script[src],link[rel="stylesheet"][href],link[rel="prefetch"][href]')){const u=new URL(el.src||el.href,location.href);
    if(u.origin!==location.origin||!u.search.startsWith('?v=')||await c.match(u.href))continue;const r=await fetch(u.href);if(r.ok)await c.put(u.href,r)}
}catch(e){logErr('cache files: '+(e?.message||e),'sw')}},1500));
/* ============ updates: the app opens from the cache, so it checks itself whether a newer version is online ============
   - newer version → discreet bar « Update » (one tap reloads), checked at launch, on return to the foreground, every 6 h;
   - back in the foreground after 5+ min away with nothing open or being typed → updated automatically;
   - online MIN_VERSION above this app → blocking screen, syncing stopped (protects data after a format change). */
let updBlocked=false,updReady=null,updLast=0,hiddenAt=0;
const verKey=v=>String(v||'').split(/[.-]/).map(n=>+n||0);
const verCmp=(a,b)=>{const x=verKey(a),y=verKey(b);for(let i=0;i<Math.max(x.length,y.length);i++){const d=(x[i]||0)-(y[i]||0);if(d)return d<0?-1:1}return 0};
async function checkUpdate(force){
  if(SHARED_TOKEN||!/^https?:$/.test(location.protocol)&&!window.__updTest)return;
  if(!force&&Date.now()-updLast<10*60*1000)return;updLast=Date.now();
  let html;try{const r=await fetch((window.__updTest||'index.html')+'?check='+Date.now(),{cache:'no-store'});if(!r.ok)return;html=await r.text()}catch(e){return}
  const v=(html.match(/name="app-version" content="([^"]+)"/)||html.match(/APP_VERSION = '([^']+)'/)||[])[1],mv=(html.match(/name="app-min-version" content="([^"]+)"/)||html.match(/MIN_VERSION = '([^']+)'/)||[])[1];
  if(!v||verCmp(v,APP_VERSION)<=0)return;
  updReady=html;
  if(mv&&verCmp(APP_VERSION,mv)<0)return showForceUpdate();
  showUpdateBar();
}
async function applyUpdate(){
  // the service worker serves the cached page: store the new one there first, so the reload shows it right away.
  // Its code and styles files (app.js, i18n.js, icons.js, boot.js, styles.css ?v=…) go in first: the cached page must never point to a file that is not there (offline).
  try{if(updReady&&window.caches){const k=(await caches.keys()).find(n=>n.startsWith('gleamvault-'));if(k){const c=await caches.open(k);
    const srcs=[...updReady.matchAll(/<(?:script src|link rel="(?:stylesheet|prefetch)" href)="([^":]+)"/g)].map(m=>new URL(m[1],location.href).href);   // code and styles (app files only, scan and grading included)
    for(const u of srcs){const r=await fetch(u);if(!r.ok)throw new Error('script '+r.status);await c.put(u,r)}
    await c.put(new URL('index.html',location.href).href,new Response(updReady,{headers:{'content-type':'text/html; charset=utf-8'}}))}}}catch(e){logErr(e.message,'update')}
  try{sessionStorage.setItem('pf_updreload','1')}catch(e){}
  try{await persistCollNow()}catch(e){}   // a big collection lives only in IndexedDB: finish the write before reloading
  location.reload();
}
function showUpdateBar(){
  if(document.querySelector('.upd-bar'))return;
  const b=document.createElement('div');b.className='upd-bar';b.setAttribute('role','status');
  b.innerHTML=`<span>${t('upd_avail')}</span><button type="button" class="upd-go">${t('upd_btn')}</button><button type="button" class="upd-x" aria-label="✕">✕</button>`;
  b.querySelector('.upd-go').onclick=applyUpdate;b.querySelector('.upd-x').onclick=()=>b.remove();
  document.body.appendChild(b);
}
function showForceUpdate(){
  updBlocked=true;if(document.querySelector('.upd-force'))return;
  const f=document.createElement('div');f.className='upd-force';f.setAttribute('role','alertdialog');
  f.innerHTML=`<div><div style="font-size:40px">🔄</div><h2>${t('upd_force_t')}</h2><p>${t('upd_force_d')}</p><button type="button">${t('upd_btn')}</button><p class="small upd-off" style="margin-top:14px" hidden>${t('upd_force_off')}</p></div>`;
  f.querySelector('button').onclick=()=>{if(navigator.onLine===false){f.querySelector('.upd-off').hidden=false;return}applyUpdate()};
  document.body.appendChild(f);
}
const updQuiet=()=>!document.getElementById('ov')&&!document.querySelector('.tour')&&!document.getElementById('splash')&&!(document.activeElement&&/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName));
document.addEventListener('visibilitychange',async()=>{
  if(document.visibilityState==='hidden'){hiddenAt=Date.now();return}
  const away=hiddenAt&&Date.now()-hiddenAt>5*60*1000;hiddenAt=0;
  await checkUpdate(away);
  // not in the middle of the return-to-app animation: the phone may still be resizing the window
  if(away&&updReady&&!updBlocked&&updQuiet())setTimeout(()=>{if(document.visibilityState==='visible'&&updQuiet())applyUpdate()},1500);
});
// phone layout guard: the tab bar must sit inside the visible area. If the browser sized the page taller than the screen
// (seen on Android after an in-app reload), fit the page to the visible height and note it in the error journal.
function fitLayout(why){
  const tb=document.getElementById('tabbar');if(!tb||getComputedStyle(tb).display==='none'||document.visibilityState!=='visible')return;
  const vv=window.visualViewport;
  // the keyboard and pinch-zoom shrink the visible area on purpose: leave the page alone
  if(vv&&vv.scale>1.01||document.activeElement&&/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName))return;
  const vh=Math.round(Math.min(innerHeight,vv?vv.height+vv.offsetTop:innerHeight)),r=tb.getBoundingClientRect();
  if(r.bottom>vh+2){document.body.style.height=vh+'px';logErr(`layout fixed (${why}): tab bar ${Math.round(r.top)}-${Math.round(r.bottom)}, visible ${vh}, inner ${innerHeight}, screen ${screen.height}/${screen.availHeight}`,'layout')}
  else if(document.body.style.height&&Math.abs(parseFloat(document.body.style.height)-vh)>2)document.body.style.height='';
}
['resize','pageshow','orientationchange'].forEach(e=>addEventListener(e,()=>setTimeout(()=>fitLayout(e),250)));
window.visualViewport?.addEventListener('resize',()=>setTimeout(()=>fitLayout('vv'),250));
document.addEventListener('visibilitychange',()=>setTimeout(()=>fitLayout('visible'),600));
setTimeout(()=>fitLayout('start'),1200);setTimeout(()=>fitLayout('start2'),3500);
setTimeout(()=>checkUpdate(true),8000);setInterval(()=>checkUpdate(true),6*3600*1000);
loadIndex(settings.cardLang).then(()=>{if(syncEntrySetNames()&&!document.querySelector('.ov'))render()}).catch(()=>{});
const autoRefresh=()=>{if(collection.length&&!saveData()&&navigator.onLine!==false&&Date.now()-settings.lastRefresh>AUTO_REFRESH)refreshPrices(true)};
collReady.then(autoRefresh);addEventListener('online',()=>setTimeout(autoRefresh,1500));
