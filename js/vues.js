'use strict';
/* ============ view: wishlist ============ */
function viewWish(m){
  // priority cards first, then the most expensive
  const list=collection.filter(e=>e.status==='wish'&&inView(e)).sort((a,b)=>(b.prio?1:0)-(a.prio?1:0)||(entryValue(b)||0)-(entryValue(a)||0));
  const deals=list.map(e=>({e,d:wishDeal(e)})).filter(x=>x.d).sort((a,b)=>(b.e.prio?1:0)-(a.e.prio?1:0)||a.d.pct-b.d.pct);
  const total=list.reduce((s,e)=>s+(entryValue(e)||0)*e.qty,0);
  m.innerHTML=`<div class="wish-head"><h1>${t('wish_title')}</h1>${list.length?`<button type="button" class="btn btn-sm" id="wShare"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12M7 8l5-5 5 5M5 14v5a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-5"/></svg>${t('share')}</button>`:''}</div>${gameChip()}
  ${list.length?`<div class="stat wbudget money"><div class="lbl">${t('wish_budget')}</div><div class="val">${fmtEur(total)}</div><div class="sub">${
      t('wish_count',{n:list.reduce((a,e)=>a+(e.qty||1),0)})}</div></div>${
      deals.length&&!settings.hidePrices?`<div class="deals"><div class="deals-h"><span>🏷 ${
      t('deals_title',{n:deals.length})}<button class="deals-cfg" id="dealCfg" aria-label="${
      esc(t('deal_cfg')+' · '+t('deal_rule',{p:settings.dealPct||5}))}" title="${esc(t('deal_rule',{p:settings.dealPct||5}))}">${
      GEAR}</button></span></div><div class="deals-row">${deals.map(({e,d})=>`<button class="deal" data-open="${e.uid}"><span class="deal-im">${
      eImg(e)}</span><span class="deal-t"><b>${e.prio?'★ ':''}${esc(e.name)}</b><span>${
      fmtEur(entryValue(e))} · <em class="pos">${
      d.hit?t('deal_hit'):fmtPct(d.pct)}</em></span></span></button>`).join('')}</div></div>`:''}<div class="grid">${list.map(e=>entryTile(e,{remove:true,
      bell:true,wish:true})).join('')}</div>`:`<div class="empty">${t('wish_empty')}</div>`}`;
  m.querySelectorAll('[data-uid]').forEach(el=>el.onclick=()=>openEntry(el.dataset.uid));
  m.querySelectorAll('[data-bell]').forEach(b=>b.onclick=ev=>{ev.stopPropagation();openAlertSheet(b.dataset.bell)});
  m.querySelectorAll('.deal[data-open]').forEach(b=>b.onclick=()=>openEntry(b.dataset.open));
  const dc=m.querySelector('#dealCfg');if(dc)dc.onclick=openDealSheet;
  const ws=m.querySelector('#wShare');if(ws)ws.onclick=()=>openShareSheet();
  m.querySelectorAll('[data-prio]').forEach(b=>b.onclick=ev=>{ev.stopPropagation();const e=collection.find(x=>x.uid===b.dataset.prio);if(!e)return;e.prio=!e.prio;e.upd=Date.now();saveCollection();render();toast(t(e.prio?'prio_on':'prio_off',{n:e.name}))});
  m.querySelectorAll('[data-x]').forEach(b=>b.onclick=ev=>{
    ev.stopPropagation();
    const e=collection.find(x=>x.uid===b.dataset.x);if(!e)return;
    deleted[e.uid]=Date.now();LS.set('pf_deleted',deleted);
    collection=collection.filter(x=>x!==e);saveCollection();render();
    toast(t('wish_removed',{n:e.name}),{label:t('undo'),fn:()=>{delete deleted[e.uid];LS.set('pf_deleted',deleted);e.upd=Date.now();collection.push(e);saveCollection();render()}});
  });
  m.querySelectorAll('.alerts [data-open]').forEach(el=>el.onclick=()=>openEntry(el.dataset.open));
  bindAlerts(m,e=>e.status==='wish');
}

/* ============ view: evolution ============ */
let evoPer='30',evoMov='up',evoRep='set',evoMore=false,evInfo='';   // evInfo: open explanation ('val', 'cost' or none)
// « i » next to the value / the cost: a short folded explanation, without amounts (fine in Safe mode)
const evInfoBtn=k=>{const l=esc(t('info_'+k+'_l'));
  return `<button type="button" class="info-i" data-evinfo="${k}" aria-expanded="${evInfo===k}" aria-controls="evInfo_${k}" aria-label="${l}" title="${l}">i</button>`};
const evInfoBox=k=>`<div class="ev-info" id="evInfo_${k}" ${evInfo===k?'':'hidden'}>${t('info_'+k)}</div>`;
const REP_COLORS=['#ffcb05','#8b7bff','#3ecf8e','#5ec8ff','#ff7ac3','#59617a'];
function viewEvo(m){
  const owned=collection.filter(e=>e.status!=='wish'&&inView(e));
  const tt=totals(owned);
  if(owned.length&&settings.hidePrices){m.innerHTML=`<h1>${t('evo_title')}</h1><div class="empty"><p style="font-size:28px;margin:0 0 6px">🛡</p><p>${t('safe_value')}</p>
    <div class="ev-safe-age">${pricesAgeTag(false)}</div><button class="btn primary" id="safeOff">${t('priv_show')}</button></div>`;
    m.querySelector('#safeOff').onclick=()=>setPriv(false);bindPricesAge(m);return}
  if(!owned.length){m.innerHTML=`<h1>${t('evo_title')}</h1>${gameChip()}<div class="empty"><p>${t('empty_collection')}</p><a class="btn primary" href="#add">＋ ${t('go_add')}</a></div>`;return}
  // chart period
  const days={'7':7,'30':30,'365':365,all:1e5}[evoPer];
  const from=new Date(Date.now()-days*864e5).toISOString().slice(0,10);
  const series=(gvActive()?snapshots.map(s=>({...s,value:s.g?.[settings.gameView]??null})):snapshots).filter(s=>s.value!=null);
  const snaps=series.filter(s=>s.d>=from);
  // fewer than 2 points, or fewer than 3 days covered: no chart yet, the history fills up day after day
  const young=series.length<2||(Date.parse(series[series.length-1].d)-Date.parse(series[0].d))/864e5<2;
  // the period goes back further than the history: the change is shown "since <first day>", not "over 1 year"
  const since=evoPer!=='all'&&series.length&&series[0].d>from?series[0].d:null;
  const pd=!young&&snaps.length>1?snaps[snaps.length-1].value-snaps[0].value:null,pp=pd!=null&&snaps[0].value?pd/snaps[0].value*100:null;
  // top cards
  const top=[...owned].filter(e=>entryValue(e)!=null).sort((a,b)=>entryValue(b)*b.qty-entryValue(a)*a.qty).slice(0,10);
  // movements
  const ch=owned.map(e=>{const m=move7(e);return m&&{e,c:m.c,d:m.d*e.qty,chk:m.chk}})
    .filter(x=>x&&Math.abs(x.c)>=0.5&&Math.abs(x.d)>=EVO_MIN_EUR);   // lot 1 : écart d'au moins 0,50 €
  const lists={up:ch.filter(x=>x.c>0).sort((a,b)=>a.chk-b.chk||b.c-a.c),down:ch.filter(x=>x.c<0).sort((a,b)=>a.c-b.c),
    gain:owned.filter(e=>e.buy>0&&entryValue(e)!=null).map(e=>{const v=entryValue(e);return{e,c:(v-e.buy)/e.buy*100,d:(v-e.buy)*e.qty}}).sort((a,b)=>b.d-a.d)};
  const mv=lists[evoMov],shown=evoMore?mv:mv.slice(0,5);
  // breakdown
  if(evoRep==='game'&&(gvActive()||!multiGame()))evoRep='set';
  const key={set:e=>e.setName||'—',lang:e=>e.lang,rar:e=>e.rarity||t('rar_none'),game:e=>GAMES[gameOf(e)].n}[evoRep];
  const g={};for(const e of owned){const k=key(e);g[k]=(g[k]||0)+(entryValue(e)||0)*e.qty}
  let rows=Object.entries(g).sort((a,b)=>b[1]-a[1]);const sum=rows.reduce((a,r)=>a+r[1],0)||1;
  if(rows.length>5){const rest=rows.slice(4);rows=[...rows.slice(0,4),[t('others',{n:rest.length}),rest.reduce((a,r)=>a+r[1],0),1]]}
  const lab=n=>evoRep==='lang'&&FLAGS[n]?`<span class="lflag">${FLAGS[n]}</span>${esc(LANG_NAMES[n]||n)}`:esc(n);
  // wishlist summary
  const wl=collection.filter(e=>e.status==='wish'&&inView(e));const wBudget=wl.reduce((a,e)=>a+(entryValue(e)||0)*(e.qty||1),0);const wDeals=wl.filter(wishDeal).length;
  const seg=(name,cur,opts)=>`<div class="ev-seg" role="tablist">${opts.map(([k,l])=>`<button type="button" data-${name}="${k}" class="${k===cur?'on':''}" role="tab" aria-selected="${k===cur}">${l}</button>`).join('')}</div>`;
  const thumb=e=>`<span class="ev-th">${eImg(e)}</span>`;
  m.innerHTML=`${gameChip()}
  <div class="ev-hero">
    <div class="ev-lbl">${t('ev_value')}${evInfoBtn('val')} <button class="iconbtn ev-ref hide-m" id="refreshBtn" title="${esc(t('refresh'))}" aria-label="${esc(t('refresh'))}">↻</button></div>
    <div class="ev-big">${fmtEur(tt.value)}</div>${pricesAgeTag(false)}
    ${tt.withCost?`<div class="ev-gain ${tt.gain>=0?'pos':'neg'}">${tt.gain>=0?'▲ +':'▼ '}${fmtEur(tt.gain)} <span>(${fmtPct(tt.gainPct)})</span></div>`:''}
    <div class="ev-cost">${tt.withCost?`${t('stat_cost')} ${fmtEur(tt.cost)}${evInfoBtn('cost')} · `:''}${t('n_cards',{n:tt.count})}${
      owned.some(isSealed)?` · <span class="ev-sealed">${t('ev_sealed',{v:fmtEur(owned.filter(isSealed).reduce((a,e)=>a+(entryValue(e)||0)*(e.qty||1),0))})}</span>`:''}</div>
    ${evInfoBox('val')}${tt.withCost?evInfoBox('cost'):''}
    ${(()=>{const sp=priceSuspects(owned),n=sp.filter(e=>!priceCheck(e).alt).length,a=sp.length-n;return sp.length?`<button class="ev-chk" id="evChk">⚠ ${n?t('chk_val',{n}):''}${n&&a?' · ':''}${a?t('chk_val_alt',{n:a}):''} <span>${t('see_all')} ›</span></button>`:''})()}
  </div>
  ${!young&&snaps.length>1?`<div class="ev-chart"><canvas id="evo"></canvas></div>`:`<div class="ev-nochart">${t(young?'evo_empty':'ev_no_period')}</div>`}
  ${seg('per',evoPer,[['7',t('p_7')],['30',t('p_30')],['365',t('p_365')],['all',t('p_all')]])}
  ${pd!=null?`<div class="ev-perchg">${since?t('ev_since',{d:fmtDay(since)}):t('ev_over',{p:t('pl_'+evoPer)})} <b class="${pd>=0?'pos':'neg'}">${pd>=0?'+':''}${fmtEur(pd)} (${fmtPct(pp)})</b></div>`:''}

  <div class="ev-sec"><h2>${t('ev_best')}</h2><a href="#collection" id="evAll">${t('see_all')} ›</a></div>
  <div class="ev-car">${top.map((e,i)=>`<button class="ev-cc" data-open="${e.uid}"><span class="ev-im">${eImg(e,e.name)}<span class="ev-rk">${i+1}</span></span><span class="ev-n">${esc(e.name)}${e.qty>1?` <span class="muted">×${e.qty}</span>`:''}</span><span class="ev-v">${fmtEur(entryValue(e)*e.qty)}</span></button>`).join('')}</div>

  <div class="ev-two">
  <div>
    <div class="ev-sec"><h2>${t('ev_moves')}</h2><span class="muted small">${t(evoMov==='gain'?'ev_vs_buy':'ev_7d')}</span></div>
    <div class="ev-box">
      ${seg('mov',evoMov,[['up','▲ '+t('ev_up')],['down','▼ '+t('ev_down')],['gain',t('ev_gains')]])}
      ${shown.length?shown.map(x=>`<div class="ev-row" data-open="${x.e.uid}">${thumb(x.e)}<div class="t"><div class="ev-nm"><span>${esc(x.e.name)}</span>${x.e.qty>1?`<span class="muted small">×${x.e.qty}</span>`:''}</div><div>${esc(eMeta(x.e))}</div></div><div class="r ${x.c>=0?'pos':'neg'}">${fmtPct(x.c)}<small>${x.d>=0?'+':''}${fmtEur(x.d)}</small>${x.chk?`<small class="ev-chk">⚠ ${
        t('ev_check')}</small>`:''}</div></div>`).join(''):`<p class="muted small ev-empty">${t(evoMov==='gain'?'ev_no_gain':'no_movers')}</p>`}
      ${mv.length>5?`<button class="ev-more" id="evMore">${evoMore?t('see_less'):t('ev_see_n',{n:mv.length})} ${evoMore?'‹':'›'}</button>`:''}
    </div>
  </div>
  <div>
    <div class="ev-sec"><h2>${t('ev_rep')}</h2></div>
    <div class="ev-box">
      ${seg('rep',evoRep,[...(multiGame()&&!gvActive()?[['game',t('ev_game')]]:[]),['set',t('set')],['lang',t('ev_lang')],['rar',t('rarity')]])}
      <div class="ev-stack">${rows.map(([n,v],i)=>`<i style="width:${Math.max(1.5,v/sum*100)}%;background:${REP_COLORS[i===rows.length-1&&rows[i][2]?5:i]}"></i>`).join('')}</div>
      ${rows.map(([n,v],i)=>`<div class="ev-leg"><i style="background:${REP_COLORS[i===rows.length-1&&rows[i][2]?5:i]}"></i><span>${lab(n)}</span><em>${Math.round(v/sum*100)} %</em><b>${fmtEur(v)}</b></div>`).join('')}
    </div>
  </div>
  </div>

  ${wl.length?`<a class="ev-wl" href="#wishlist"><span class="ev-wl-ic">${HEART}</span><div><b>${t('nav_wish')}</b><span>${t('wish_count',{n:wl.reduce((a,e)=>a+(e.qty||1),0)})}${wDeals?' · '+t('ev_deals',{n:wDeals}):''}</span></div><em>${fmtEur(wBudget)}</em><span class="muted">›</span></a>`:''}`;
  const rb=m.querySelector('#refreshBtn');if(rb)rb.onclick=()=>refreshPrices();
  bindPricesAge(m);
  m.querySelectorAll('[data-evinfo]').forEach(b=>b.onclick=()=>{evInfo=evInfo===b.dataset.evinfo?'':b.dataset.evinfo;   // one open at a time
    m.querySelectorAll('[data-evinfo]').forEach(x=>x.setAttribute('aria-expanded',x.dataset.evinfo===evInfo));
    m.querySelectorAll('.ev-info').forEach(x=>x.hidden=x.id!=='evInfo_'+evInfo)});
  const ck=m.querySelector('#evChk');if(ck)ck.onclick=openSuspectList;
  m.querySelectorAll('[data-open]').forEach(el=>el.onclick=()=>openEntry(el.dataset.open));
  m.querySelector('#evAll').onclick=()=>{settings.sort='value';saveSettings()};
  m.querySelectorAll('[data-per]').forEach(b=>b.onclick=()=>{evoPer=b.dataset.per;render()});
  m.querySelectorAll('[data-mov]').forEach(b=>b.onclick=()=>{evoMov=b.dataset.mov;evoMore=false;render()});
  m.querySelectorAll('[data-rep]').forEach(b=>b.onclick=()=>{evoRep=b.dataset.rep;render()});
  const mo=m.querySelector('#evMore');if(mo)mo.onclick=()=>{evoMore=!evoMore;render()};
  if(m.querySelector('#evo')){const drawEvo=()=>{   // the chart is there only with enough history (see young)
    const cv=m.querySelector('#evo'),ctx=cv.getContext('2d'),up=pd>=0,col=up?getCss('--ok'):getCss('--ko');
    const grad=ctx.createLinearGradient(0,0,0,cv.parentElement.clientHeight||170);grad.addColorStop(0,up?'rgba(62,207,142,.32)':'rgba(255,93,93,.28)');grad.addColorStop(1,'rgba(0,0,0,0)');
    const mc=getCss('--muted'),gc=getCss('--line');
    charts.push(new Chart(cv,{type:'line',data:{labels:snaps.map(s=>fmtDate(s.d)),datasets:[{data:snaps.map(s=>s.value),borderColor:col,backgroundColor:grad,fill:true,tension:.35,pointRadius:0,pointHoverRadius:5,borderWidth:2.5}]},
      options:{responsive:true,maintainAspectRatio:false,interaction:{mode:'index',intersect:false},plugins:{legend:{display:false},tooltip:{displayColors:false,callbacks:{label:x=>fmtEur(x.parsed.y)}}},
        scales:{x:{display:false},y:{position:'right',grid:{color:gc,drawTicks:false},border:{display:false},ticks:{color:mc,maxTicksLimit:4,padding:6,callback:v=>fmtEur(v).replace(/,00/,'')}}}}}));};
    // the charts library is fetched on demand (it no longer blocks the first display); offline without it, the plain message is shown
    if(window.Chart)drawEvo();else loadChart().then(()=>{if(m.querySelector('#evo')?.isConnected)drawEvo()}).catch(()=>{const c=m.querySelector('.ev-chart');if(c)c.outerHTML=`<div class="ev-nochart">${t(snapshots.length>1?'ev_no_period':'evo_empty')}</div>`})
  }
}

/* ============ view: data ============ */
function download(name,content,type){
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([content],{type}));a.download=name;document.body.appendChild(a);a.click();
  setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},500);
}
// small bottom sheet with a list of choices (Settings rows with ›)
function openChoice(title,desc,opts,cur,onPick){
  const m=openModal(`<div class="mpad"><h2 style="margin:0 40px 4px 0">${title}</h2>${desc?`<p class="muted small" style="margin:0 0 8px">${desc}</p>`:''}
    <div class="ch-list">${opts.map(([v,l])=>`<button type="button" class="ch-opt ${String(v)===String(cur)?'on':''}" data-v="${esc(String(v))}"><span>${l}</span>${String(v)===String(cur)?'<b>✓</b>':''}</button>`).join('')}</div></div>`,'sm');
  m.querySelectorAll('[data-v]').forEach(b=>b.onclick=()=>{closeModal();onPick(b.dataset.v)});
}
// SICON: drawing in icons.js
function viewData(m){
  const ico=(k,c)=>`<span class="s-ic s-${c}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">${SICON[k]}</svg></span>`;
  const line=(k,c,title,desc,right,id,tag='button')=>`<${tag} ${tag==='button'?'type="button"':''} class="s-row" ${id?`id="${id}"`:''}>${ico(k,c)}<span class="s-t"><span>${title}</span>${desc?`<small>${desc}</small>`:''}</span>${right}</${tag}>`;
  const chev='<span class="s-chev">›</span>',val=v=>`<span class="s-val">${v}</span>`;
  const sw=(on,id,label)=>`<span class="s-sw ${on?'on':''}" id="${id}" role="switch" aria-checked="${on}" aria-label="${esc(label)}"></span>`;
  const nCards=collection.filter(e=>e.status!=='wish').reduce((a,e)=>a+(e.qty||1),0);
  const notifOK='Notification' in window,notifOn=notifOK&&Notification.permission==='granted'&&settings.notif!==false;
  const pillL={s:t('pill_s'),m:t('pill_m'),l:t('pill_l')};
  m.innerHTML=`<h1 class="s-title">${t('data_title')}</h1>
  <div class="s-wrap">
  ${user?`<button type="button" class="s-acc" id="accOpen"><span class="s-av on">${esc((user.email||'?')[0].toUpperCase())}</span><span class="s-acc-t"><b>${esc(user.email)}</b><span id="syncInfo">${syncLabel()}</span></span><span class="s-chev">›</span></button>`
    :`<div class="s-acc guest"><div class="s-acc-top"><span class="s-av"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-8 8-8s8 3.6 8 8"/></svg></span><span class="s-acc-t"><b>${t('guest')}</b><span>${t('guest_d')}</span></span></div>
      <button type="button" class="btn primary s-acc-btn" id="accOpen">${t('tour_acc')}</button><button type="button" class="linkbtn s-acc-link" id="accLogin">${t('have_account')}</button></div>`}

  <div class="s-gl">${t('display')}</div>
  <div class="s-grp">
    ${line('lang','blue',t('lang_label'),'',val(settings.lang==='en'?'English':'Français')+chev,'sLang')}
    <div class="s-row">${ico('theme','violet')}<span class="s-t"><span>${t('theme_label')}</span></span><span class="s-mseg">${['dark','light'].map(v=>`<button type="button" data-tv="${v}" class="${settings.theme===v?'on':''}">${t('theme_'+v)}</button>`).join('')}</span></div>
    ${line('pill','gold',t('pill_short'),'',val(pillL[settings.pill||'m'])+chev,'sPill')}
    ${line('safe','green',t('priv_t'),t('safe_short'),sw(!!settings.hidePrices,'sSafeSw',t('priv_t')),'sSafe')}
    ${line('scan','blue',t('set_autoscan'),t('set_autoscan_d'),sw(settings.autoScan!==false,'sAutoSw',t('set_autoscan')),'sAuto')}
    ${line('scan','green',t('set_gcask'),t('set_gcask_d'),sw(settings.gcAsk!==false,'sGcAskSw',t('set_gcask')),'sGcAsk')}
  </div>

  <div class="s-gl">${t('sec_wishalerts')}</div>
  <div class="s-grp">
    ${line('deal','green',t('deal_cfg'),t('deal_short'),val('≥ '+(settings.dealPct||5)+' %')+chev,'sDeal')}
    ${line('notif','gold',t('notif_t'),!notifOK?t('notif_off'):pushOn()&&notifOn?t('push_short_on'):user&&pushSupported()?t('push_short'):t('notif_short_guest'),notifOK?sw(notifOn,'sNotifSw',t('notif_t')):'','sNotif')}
    ${pushOn()&&notifOn?line('notif','gold',t('push_test'),'',chev,'sPushTest'):''}
  </div>

  <div class="s-gl">${t('sec_mydata')}</div>
  <div class="s-grp">
    ${line('exp','blue',t('exp_json_t'),t('exp_json_d2',{n:nCards}),chev,'exJson')}
    <label class="s-row">${ico('imp','violet')}<span class="s-t"><span>${t('imp_t')}</span><small>${t('imp_d2')}</small></span>${chev}<input type="file" id="imp" accept=".json,application/json" hidden></label>
    ${line('csv','green',t('exp_csv_t'),t('exp_csv_d'),chev,'exCsv')}
  </div>
  ${user?'':`<p class="s-note">${t('data_note2')}</p>`}

  <div class="s-gl">${t('sec_help')}</div>
  <div class="s-grp">
    ${line('tour','gold',t('tour_again_t'),'',chev,'tourAgain')}
    ${line('manual','violet',t('man_list'),t('man_row_d'),(manualCards().length?val(manualCards().length):'')+chev,'sManual')}
    ${line('noimg','grey',t('ni_title'),t('ni_row_d'),val(noImgCards().length)+chev,'sNoImg')}
    ${line('reload','grey',t('rl_title'),t('rl_row_d'),chev,'sRLog')}
    ${line('reload','grey',t('el_title'),t('el_row_d',{n:LS.get('pf_errlog',[]).length}),chev,'sELog')}
    ${line('reload','grey',t('reload_t'),t('reload_d'),chev,'clr')}
  </div>

  <div class="s-about">
    <span class="s-logo">${document.querySelector('.logo svg')?.outerHTML||''}</span>
    <b>Gleamvault</b>
    <span>v${APP_VERSION} · ${t('ab_line')}</span>
    ${(()=>{const L=['fr','en','ja'].filter(l=>idx[l]);return L.length?`<span class="s-ab-n">${L.map(l=>`${FLAGS[l]} ${t('ab_ncards',{n:idx[l].cards.length.toLocaleString()})}`).join(' · ')}</span>`:''})()}
    <p>${t('ab_legal')}</p>
  </div>
  </div>`;
  const q=s=>m.querySelector(s);
  q('#accOpen').onclick=()=>openAccount();
  const al=q('#accLogin');if(al)al.onclick=()=>openAccount();
  q('#sLang').onclick=()=>openChoice(t('lang_label'),'',[['fr','🇫🇷 Français'],['en','🇬🇧 English']],settings.lang,v=>setLang(v));
  m.querySelectorAll('button[data-tv]').forEach(b=>b.onclick=()=>{settings.theme=b.dataset.tv;saveSettings();render()});
  q('#sPill').onclick=()=>openChoice(t('pill_size'),t('pill_d'),[['s',pillL.s],['m',pillL.m],['l',pillL.l]],settings.pill||'m',v=>{settings.pill=v;saveSettings();document.documentElement.dataset.pill=v;render()});
  q('#sSafe').onclick=()=>setPriv(!settings.hidePrices);
  q('#sAuto').onclick=()=>{settings.autoScan=settings.autoScan===false;saveSettings();render()};
  // « Vérifier son centrage ? » après un scan : réactivé, le compte des « Plus tard » repart de zéro
  q('#sGcAsk').onclick=()=>{settings.gcAsk=settings.gcAsk===false;if(settings.gcAsk)LS.set('pf_gc_later',0);saveSettings();render()};
  q('#sDeal').onclick=openDealSheet;
  q('#sNotif').onclick=async()=>{
    if(!notifOK)return;
    if(notifOn){settings.notif=false;saveSettings();if(pushOn())await pushOff();render();return}
    try{if(Notification.permission!=='granted')await Notification.requestPermission()}catch(_){}
    if(Notification.permission==='granted'){settings.notif=true;saveSettings();if(user&&pushSupported()&&await pushOnNow())toast(t('push_on'))}else toast(t('notif_blocked'));
    render();
  };
  if(q('#sPushTest'))q('#sPushTest').onclick=async()=>{
    try{const d=await pushFn({mode:'test'});toast(d?.sent>0?t('push_test_sent'):t('push_unavail'))}
    catch(e){const st=e?.context?.status;toast(st===429?t('push_wait'):t('push_unavail'));logErr('push test: '+(e?.message||e),'push')}
  };
  q('#exJson').onclick=exportBackup;
  q('#exCsv').onclick=()=>{
    const cols=['name','setName','localId','official','lang','variant','cond','grade','cert','qty','status','buy','date','value','manual','notes','type'];   // type : carte ou scellé (15 déc.)
    const rows=collection.map(e=>cols.map(c=>{const v=c==='type'?(isSealed(e)?t('csv_sealed')+' · '+sealedType(e.ptype):t('csv_card')):c==='value'?(entryValue(e)??''):c==='grade'?gradeStr(e):c==='cert'?(e.grade?.cert||''):e[c]??'';let x=String(v);if(typeof v==='string'&&/^[=+\-@\t\r]/.test(x))x="'"+x;   // a text starting like a formula (=, +, -, @) would be run by Excel / Sheets (CSV injection)
      return '"'+x.replace(/"/g,'""')+'"'}).join(';'));
    download(`gleamvault-${today()}.csv`,'﻿'+cols.join(';')+'\n'+rows.join('\n'),'text/csv');
  };
  q('#imp').onchange=async ev=>{
    const file=ev.target.files[0];if(!file)return;ev.target.value='';
    try{
      if(file.size>40e6)throw 0;   // a real backup of 20 000 cards weighs ~25 MB: anything bigger is not one of ours
      const data=JSON.parse(await file.text());
      const list=Array.isArray(data)?data:data?.collection;
      if(!Array.isArray(list)||list.length>50000||list.some(e=>!e||typeof e!=='object'||!e.cardId||!e.name))throw 0;
      if(collection.length&&!(await confirmBox(t('import_confirm',{a:collection.length,b:list.length}))))return;
      const now=Date.now();collection.forEach(x=>{deleted[x.uid]=now});LS.set('pf_deleted',deleted);
      collection=cleanList(list.map(e=>Object.assign({uid:uid(),qty:1,status:'owned',variant:'normal',cond:'NM',lang:'fr',added:Date.now(),hist:[]},e,{upd:now+1})));
      if(Array.isArray(data.snapshots))snapshots=cleanSnaps(data.snapshots);
      LS.set('pf_snapshots',snapshots);saveCollection();toast(t('import_ok',{n:collection.length}));render();
    }catch(e){toast(t('import_bad'))}
  };
  q('#sManual').onclick=openManualList;
  q('#sNoImg').onclick=openNoImgList;
  q('#sRLog').onclick=openRefreshLog;
  q('#sELog').onclick=openErrLog;
  q('#tourAgain').onclick=()=>{location.hash='#collection';setTimeout(tourStart,250)};
  q('#clr').onclick=async()=>{idx.fr=idx.en=idx.ja=null;loading.fr=loading.en=loading.ja=null;await loadIndex(settings.cardLang,true).catch(()=>{});toast(t('cache_cleared'))};
}

