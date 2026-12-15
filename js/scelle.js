'use strict';
/* Produits scellés Pokémon (brief docs/briefs/scelle-pokemon-fr.md, étape 1b) : liste lue dans data/scelle-pk.json
   (écrit chaque nuit par tools/scelle-pk.mjs), gardée sur l'appareil (IndexedDB, 24 h) et chargée seulement à la première
   ouverture de « Produits scellés » ou quand la collection contient du scellé. Rien n'est demandé à Cardmarket depuis le téléphone.
   Exemplaire : kind:'sealed', cardId 'cm:<id Cardmarket>', validé par cleanEntry (etat.js). */
const SEALED_URL='data/scelle-pk.json',SEALED_TTL=24*3600e3,SEALED_PAGE=60;
let sealedIdx=null,sealedLoading=null;
const sealedSearch={q:'',type:'',set:'',sort:'new',page:1};
let slOpen=false;

// fichier brut → liste prête pour la recherche ; un fichier mal formé est refusé (null)
function sealedPrep(raw){
  if(!obj(raw)||!Array.isArray(raw.p)||!obj(raw.x))return null;
  const x={};for(const [k,v] of Object.entries(raw.x))if(Array.isArray(v))x[safeId(k)]=[String(v[0]||''),String(v[1]||''),String(v[2]||'')];
  const list=[];
  for(const p of raw.p){
    if(!Array.isArray(p)||!Number.isInteger(p[0])||p[0]<=0||typeof p[1]!=='string'||!p[1].trim())continue;
    const s=x[p[3]]?p[3]:'',st=x[s],ty=SEALED_TYPES.includes(p[2])?p[2]:'coffret';
    const pr=typeof p[5]==='number'&&isFinite(p[5])&&p[5]>0?p[5]:null;
    // date de tri : sortie de l'extension reliée, sinon date d'ajout sur Cardmarket (adaptation 3, 14 déc.)
    const dt=(st&&st[2])||(/^\d{4}-\d\d-\d\d$/.test(p[4])?p[4]:'');
    list.push({id:p[0],n:p[1].trim().slice(0,300),t:ty,s,d:dt,p:pr});
  }
  return {d:/^\d{4}-\d\d-\d\d$/.test(raw.d)?raw.d:'',x,list};
}
async function loadSealed(force){
  if(sealedIdx&&!force)return sealedIdx;
  if(sealedLoading)return sealedLoading;
  sealedLoading=(async()=>{
    const cached=await idb.get('sealed_pk');
    const ok=cached&&sealedPrep(cached.raw);
    if(ok&&!force&&Date.now()-(cached.ts||0)<SEALED_TTL)return sealedIdx=ok;
    try{
      const r=await fetch(SEALED_URL,{cache:'no-cache'});if(!r.ok)throw new Error('HTTP '+r.status);
      const raw=await r.json(),d=sealedPrep(raw);if(!d||!d.list.length)throw new Error('bad');
      idb.set('sealed_pk',{ts:Date.now(),raw});return sealedIdx=d;
    }catch(e){if(ok)return sealedIdx=ok;throw e}
  })().finally(()=>{sealedLoading=null});
  return sealedLoading;
}
const sealedSetName=(d,s)=>s&&d.x[s]?(settings.lang==='en'?d.x[s][1]:d.x[s][0]):'';
const sealedType=ty=>t('st_'+ty);
const sealedById=(d,id)=>d.list.find(p=>p.id===id);
// recherche : chaque mot tapé doit commencer un mot du nom, de l'extension (FR et EN) ou du type (même règle que les cartes, 7 déc.)
function sealedFind(d,S){
  const words=norm(S.q).split(' ').filter(Boolean);
  let list=d.list.filter(p=>(!S.type||p.t===S.type)&&(!S.set||p.s===S.set));
  if(words.length){
    list=list.filter(p=>{
      const st=d.x[p.s]||[];
      const hay=' '+norm([p.n,st[0],st[1],t('st_'+p.t),p.t].join(' '))+' ';
      return words.every(w=>hay.includes(' '+w));
    });
  }
  // « plus récents » : produits reliés à une extension d'abord (sinon les éditions asiatiques, datées par leur ajout, passent devant)
  const by={new:(a,b)=>(!a.s-!b.s)||b.d.localeCompare(a.d)||a.n.localeCompare(b.n),old:(a,b)=>(a.d||'9').localeCompare(b.d||'9')||a.n.localeCompare(b.n),
    name:(a,b)=>a.n.localeCompare(b.n),price:(a,b)=>(b.p||0)-(a.p||0)||a.n.localeCompare(b.n)}[S.sort]||((a,b)=>0);
  return list.sort(by);
}
const sealedOwned=id=>collection.reduce((n,x)=>isSealed(x)&&x.cardId==='cm:'+id&&x.status!=='wish'?n+(x.qty||1):n,0);
const sealedWished=id=>collection.some(x=>isSealed(x)&&x.cardId==='cm:'+id&&x.status==='wish');
function sealedIcon(ty,cls=''){return `<svg class="sl-ic ${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${
  SEALED_ICONS[ty]||SEALED_ICONS.coffret}</svg>`}
function sealedTile(d,p){
  const n=sealedOwned(p.id),sn=sealedSetName(d,p.s);
  return `<div class="tile sl-tile" data-slid="${p.id}">
    ${n?`<span class="badge" title="${esc(t('sl_owned_n',{n}))}">${n}</span>`:''}
    <button class="wbtn ${sealedWished(p.id)?'on':''}" data-slwish="${p.id}" aria-label="${esc(t('quick_wish'))}" title="${esc(t('quick_wish'))}">${HEART}</button>
    <div class="img sl-img">${sealedIcon(p.t)}<span class="sl-set">${esc(sn||sealedType(p.t))}</span><button class="qadd" data-sladd="${p.id}" aria-label="${
      esc(t('qa_title'))}" title="${
      esc(t('qa_title'))}"><svg class="qa-plus" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><path d="M12 6v12M6 12h12"/></svg><svg class="qa-ok" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 12.5l4 4 8-9"/></svg></button></div>
    <div class="nm" title="${esc(p.n)}">${esc(p.n)}</div>
    <div class="meta">${esc(sealedType(p.t))}${p.p!=null?` · <span class="money">${fmtEur(p.p)}</span>`:''}</div>
  </div>`;
}
const slLang=()=>SEALED_LANGS.includes(settings.cardLang)?settings.cardLang:'fr';
function sealedEntry(d,p,o={}){
  const e={uid:uid(),kind:'sealed',cardId:'cm:'+p.id,lang:slLang(),name:p.n,setId:p.s,setName:sealedSetName(d,p.s),ptype:p.t,qty:1,buy:0,date:today(),
    status:'owned',notes:'',added:Date.now(),price:p.p!=null?{value:p.p,updated:d.d}:null,hist:[],upd:Date.now(),...o};
  pushHistory(e);return cleanEntry(e);
}
// prix de la nuit appliqué aux produits de la collection (appelé par refreshPrices) ; un produit sans prix ce jour garde le dernier
function sealedPrices(d){
  if(!d)return;const by=new Map(d.list.map(p=>[p.id,p]));
  for(const e of collection.filter(isSealed)){
    const p=by.get(+e.cardId.slice(3));if(!p)continue;
    if(p.s&&!e.setName)e.setName=sealedSetName(d,p.s);
    if(p.p!=null&&!(e.price?.updated&&String(d.d)<String(e.price.updated))){e.price={value:p.p,updated:d.d};pushHistory(e)}
  }
}
// un appui = 1 exemplaire ; le message propose Annuler (comme les cartes)
function sealedQuickAdd(d,p,btn){
  const L=slLang(),same=collection.find(x=>isSealed(x)&&x.cardId==='cm:'+p.id&&x.lang===L&&x.status!=='wish'&&!(x.buy>0));
  let undo;
  if(same){same.qty=Math.min(9999,(same.qty||1)+1);same.upd=Date.now();undo=()=>{same.qty=Math.max(1,same.qty-1);same.upd=Date.now()}}
  else{const e=sealedEntry(d,p);collection.push(e);undo=()=>{deleted[e.uid]=Date.now();LS.set('pf_deleted',deleted);collection=collection.filter(x=>x!==e)}}
  saveCollection();
  const tile=btn&&btn.closest('.tile');const upd=()=>{if(!tile)return;tile.querySelector('.badge')?.remove();const n=sealedOwned(p.id);if(n)tile.insertAdjacentHTML('afterbegin',`<span class="badge">${n}</span>`)};upd();
  if(btn){btn.classList.add('done');setTimeout(()=>btn.classList.remove('done'),1100)}
  toast(t('sl_added',{n:p.n}),{label:t('undo'),fn:()=>{undo();saveCollection();upd()}});
}
function sealedQuickWish(d,p,btn){
  const ex=collection.filter(x=>isSealed(x)&&x.cardId==='cm:'+p.id&&x.status==='wish');
  if(ex.length){const now=Date.now();ex.forEach(x=>{deleted[x.uid]=now});LS.set('pf_deleted',deleted);collection=collection.filter(x=>!ex.includes(x));saveCollection();
    btn.classList.remove('on');toast(t('sl_wish_removed',{n:p.n}));return}
  collection.push(sealedEntry(d,p,{status:'wish'}));saveCollection();btn.classList.add('on');toast(t('sl_wish_added',{n:p.n}));
}
// choix de la langue de l'exemplaire dans un formulaire (drapeaux), lu par slFormLang
const slLangField=l=>`<div class="sl-langf"><span>${t('sl_lang')}</span><div class="seg langseg" role="group" aria-label="${esc(t('sl_lang'))}">${
  SEALED_LANGS.map(x=>`<button type="button" data-fl="${x}" class="${x===l?'on':''}" aria-pressed="${x===l}">${FLAGS[x]} ${LANG_NAMES[x]}</button>`).join('')}</div></div>`;
function bindSlLang(f){f.querySelectorAll('[data-fl]').forEach(b=>b.onclick=()=>f.querySelectorAll('[data-fl]').forEach(x=>{const on=x===b;x.classList.toggle('on',on);x.setAttribute('aria-pressed',on)}))}
const slFormLang=f=>{const l=f.querySelector('[data-fl].on')?.dataset.fl;return SEALED_LANGS.includes(l)?l:'fr'};
// ajout détaillé : langue, quantité, prix d'achat et date (facultatifs) ; ni version, ni état, ni gradation
function openSealedAdd(d,p){
  const sn=sealedSetName(d,p.s);
  const m=openModal(`<div class="mpad"><div class="sl-head">${sealedIcon(p.t,'big')}<div><h2 style="margin:0 40px 2px 0">${esc(p.n)}</h2>
    <p class="muted small" style="margin:0">${esc(sealedType(p.t))}${sn?' · '+esc(sn):''}</p>
    <p class="small" style="margin:6px 0 0">${p.p!=null?`<span class="money">${t('sl_trend')} : <b>${fmtEur(p.p)}</b></span>`:esc(t('sl_noprice'))}${
      p.p!=null&&d.d?` <span class="muted">· ${esc(t('price_upd',{d:fmtDate(d.d)}))}</span>`:''}</p>
    <p class="muted small" style="margin:4px 0 0">ⓘ ${esc(t('sl_lang_note'))}</p></div></div>
    <form class="form" id="slForm">
      ${slLangField(slLang())}
      <label>${t('qty')}<input type="number" name="qty" min="1" max="999" step="1" inputmode="numeric" value="1"></label>
      <label>${t('buy_price')}<input type="number" name="buy" min="0" max="10000000" step="0.01" inputmode="decimal" placeholder="${esc(t('sl_optional'))}"></label>
      <label>${t('buy_date')}<input type="date" name="date" value="${today()}"></label>
      <div class="sl-acts"><button type="button" class="btn" id="slWish">♡ ${t('add_wish_btn')}</button><button type="submit" class="btn primary">${t('add_btn')}</button></div>
    </form></div>`,'sm');
  const f=m.querySelector('#slForm');bindSlLang(f);
  f.onsubmit=ev=>{ev.preventDefault();
    const q=Math.min(999,Math.max(1,parseInt(f.qty.value)||1)),b=parseFloat(String(f.buy.value).replace(',','.'));
    const e=sealedEntry(d,p,{lang:slFormLang(f),qty:q,buy:b>0?Math.round(b*100)/100:0,date:/^\d{4}-\d\d-\d\d$/.test(f.date.value)?f.date.value:today()});
    collection.push(e);saveCollection();closeModal();
    toast(t('sl_added',{n:p.n}),{label:t('undo'),fn:()=>{deleted[e.uid]=Date.now();LS.set('pf_deleted',deleted);collection=collection.filter(x=>x!==e);saveCollection();render()}});render()};
  m.querySelector('#slWish').onclick=()=>{if(!sealedWished(p.id)){collection.push(sealedEntry(d,p,{status:'wish',lang:slFormLang(f)}));saveCollection()}closeModal();toast(t('sl_wish_added',{n:p.n}));render()};
}
// sélecteur « Cartes / Produits scellés » (Pokémon seulement)
function kindSeg(){const k=settings.addKind==='sealed'?'sealed':'cards';
  return `<div class="seg kindseg" role="group" aria-label="${esc(t('add_kind'))}">${['cards','sealed'].map(x=>`<button type="button" data-kind="${x}" class="${x===k?'on':''}" aria-pressed="${x===k}">${t('add_k_'+x)}</button>`).join('')}</div>`}
function bindKindSeg(m){m.querySelectorAll('[data-kind]').forEach(b=>b.onclick=()=>{const k=b.dataset.kind==='sealed'?'sealed':'cards';if(k===(settings.addKind||'cards'))return;settings.addKind=k;saveSettings();render()})}
function viewAddSealed(m){
  const S=sealedSearch;
  const SRCH='<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>';
  m.innerHTML=`<h1 class="hide-m">${t('sl_add_title')}</h1>
  <div class="add-top">${gamePicker()}${kindSeg()}<div class="seg langseg" id="slLangSeg" role="group" aria-label="${esc(t('sl_lang'))}">${
    SEALED_LANGS.map(l=>`<button data-sll="${l}" class="${l===slLang()?'on':''}">${FLAGS[l]} ${LANG_NAMES[l]}</button>`).join('')}</div></div>
  <div class="cfilters afilters">
    <div class="cf-row">
      <div class="searchbox">${SRCH}<input maxlength="100" type="text" class="bigsearch" id="slq" aria-label="${esc(t('sl_ph'))}" placeholder="${
        esc(t('sl_ph'))}" value="${esc(S.q)}" autocomplete="off" enterkeyhint="search"></div>
      <button type="button" class="btn cf-toggle ${slOpen?'on':''}" id="slToggle" aria-expanded="${slOpen}" aria-label="${t('filters')}"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/></svg><span class="cf-lbl">${
        t('filters')}</span><span class="cf-count" id="slCount"></span></button>
    </div>
    <div class="cf-panel ${slOpen?'open':''}" id="slPanel">
      <div class="sl-types" role="group" aria-label="${esc(t('sl_type'))}">${['',...SEALED_TYPES].map(ty=>`<button type="button" class="chip ${S.type===ty?'on':''}" data-slt="${ty}" aria-pressed="${S.type===ty}">${
        ty?sealedType(ty):t('sl_all_types')}</button>`).join('')}</div>
      <select id="slset" aria-label="${t('set')}"><option value="">${t('all_sets')}</option></select>
      <select id="slsort" aria-label="${t('sort_label')}">${['new','old','name','price'].map(k=>`<option value="${k}" ${S.sort===k?'selected':''}>${t('sl_sort_'+k)}</option>`).join('')}</select>
      <button type="button" class="linkbtn af-reset" id="slReset">↺ ${t('f_reset')}</button>
    </div>
  </div>
  <p class="muted small" style="margin:0 0 10px">ⓘ ${esc(t('sl_lang_note'))}</p>
  <div id="slres"><p class="muted small"><span class="spin"></span> ${t('sl_loading')}</p></div>`;
  bindGamePicker(m);bindKindSeg(m);
  m.querySelectorAll('[data-sll]').forEach(b=>b.onclick=()=>{if(b.dataset.sll===slLang())return;settings.cardLang=b.dataset.sll;saveSettings();render()});
  const res=m.querySelector('#slres'),q=m.querySelector('#slq'),sel=m.querySelector('#slset');
  const nF=()=>(S.type?1:0)+(S.set?1:0)+(S.sort!=='new'?1:0);
  const updCount=()=>{const n=nF(),c=m.querySelector('#slCount');c.textContent=n||'';c.style.display=n?'':'none';m.querySelector('#slReset').style.display=n?'':'none'};updCount();
  m.querySelector('#slToggle').onclick=e=>{slOpen=!slOpen;m.querySelector('#slPanel').classList.toggle('open',slOpen);e.currentTarget.classList.toggle('on',slOpen);e.currentTarget.setAttribute('aria-expanded',slOpen)};
  let d=null;
  const draw=()=>{
    if(!d)return;
    const list=sealedFind(d,S),shown=list.slice(0,S.page*SEALED_PAGE);
    if(!list.length){res.innerHTML=`<div class="empty small"><p>${t('sl_none')}</p>${nF()?`<button class="btn" id="slNoF">${t('nr_clear')}</button>`:''}</div>`;
      const nf=res.querySelector('#slNoF');if(nf)nf.onclick=()=>{S.type='';S.set='';S.sort='new';S.page=1;render()};return}
    res.innerHTML=`<p class="muted small">${t('results',{n:list.length})}</p><div class="grid" id="slgrid">${shown.map(p=>sealedTile(d,p)).join('')}</div>${
      list.length>shown.length?`<button class="btn" id="slMore" style="display:block;margin:14px auto">${t('mg_more')}</button>`:''}`;
    const g=res.querySelector('#slgrid');
    g.querySelectorAll('[data-slid]').forEach(el=>el.onclick=()=>{const p=sealedById(d,+el.dataset.slid);if(p)openSealedAdd(d,p)});
    g.querySelectorAll('[data-sladd]').forEach(b=>b.onclick=ev=>{ev.stopPropagation();const p=sealedById(d,+b.dataset.sladd);if(p)sealedQuickAdd(d,p,b)});
    g.querySelectorAll('[data-slwish]').forEach(b=>b.onclick=ev=>{ev.stopPropagation();const p=sealedById(d,+b.dataset.slwish);if(p)sealedQuickWish(d,p,b)});
    const mo=res.querySelector('#slMore');if(mo)mo.onclick=()=>{S.page++;draw()};
  };
  let tm=0;q.oninput=()=>{S.q=q.value;S.page=1;clearTimeout(tm);tm=setTimeout(draw,180)};
  m.querySelectorAll('[data-slt]').forEach(b=>b.onclick=()=>{S.type=b.dataset.slt;S.page=1;m.querySelectorAll('[data-slt]').forEach(x=>{const on=x===b;x.classList.toggle('on',on);x.setAttribute('aria-pressed',on)});updCount();draw()});
  sel.onchange=()=>{S.set=sel.value;S.page=1;updCount();draw()};
  m.querySelector('#slsort').onchange=e=>{S.sort=e.target.value;S.page=1;updCount();draw()};
  m.querySelector('#slReset').onclick=()=>{S.type='';S.set='';S.sort='new';S.page=1;render()};
  loadSealed().then(x=>{
    d=x;if(!m.isConnected)return;
    const sets=Object.entries(d.x).sort((a,b)=>(b[1][2]||'').localeCompare(a[1][2]||''));
    if(S.set&&!d.x[S.set])S.set='';
    sel.innerHTML=`<option value="">${t('all_sets')}</option>`+sets.map(([id])=>`<option value="${esc(id)}" ${S.set===id?'selected':''}>${esc(sealedSetName(d,id))}</option>`).join('');
    draw();
  }).catch(()=>{if(m.isConnected)res.innerHTML=`<div class="empty small"><p>${t(navigator.onLine===false?'sl_offline':'err_net')}</p></div>`});
}
// fiche simplifiée d'un produit scellé (étape 1c) : tendance Cardmarket et sa date, prix d'achat, plus-value, lien Cardmarket,
// historique des prix (même graphique que les cartes) ; Modifier (quantité, prix d'achat, date, notes), Supprimer avec Annuler
const sealedCmUrl=e=>`https://www.cardmarket.com/${settings.lang==='fr'?'fr':'en'}/Pokemon/Products/Search?searchString=${encodeURIComponent(e.name)}`;
function openSealedSheet(e){
  const v=entryValue(e),q=e.qty||1,own=e.status!=='wish',buy=e.buy>0?e.buy:0,gain=own&&buy&&v!=null?(v-buy)*q:null;
  const m=openModal(`<div class="mpad sl-sheet"><div class="sl-head">${sealedIcon(e.ptype,'big')}<div><h2 style="margin:0 40px 2px 0">${esc(e.name)} <span class="sh-flag">${FLAGS[e.lang]||''}</span></h2>
    <p class="muted small" style="margin:0">${esc(sealedType(e.ptype))}${e.setName?' · '+esc(e.setName):''}${own?' · '+esc(t('sl_copies',{n:q})):''}</p></div></div>
    <div class="sl-stats">
      <div class="sl-stat"><span class="muted small">${t('sl_trend')}</span><b class="money">${v!=null?fmtEur(v):esc(t('price_unavailable'))}</b>${
        e.price?.updated?`<span class="muted small">${esc(t('price_upd',{d:fmtDate(e.price.updated)}))}</span>`:''}</div>
      ${own?`<div class="sl-stat"><span class="muted small">${t('buy_price')}</span><b class="money">${buy?fmtEur(buy):'—'}</b>${
        e.date?`<span class="muted small">${esc(fmtDate(e.date))}</span>`:''}</div>
      <div class="sl-stat"><span class="muted small">${t('gain')}</span><b class="money ${gain==null?'':gain>=0?'pos':'neg'}">${
        gain==null?'—':(gain>=0&&!settings.hidePrices?'+':'')+fmtEur(gain)}</b>${q>1&&v!=null&&!settings.hidePrices?`<span class="muted small">${esc(t('sl_total',{v:fmtEur(v*q)}))}</span>`:''}</div>`:''}
    </div>
    <p class="muted small sl-info"><span class="sl-i" aria-hidden="true">i</span>${esc(t('sl_lang_note'))}</p>
    ${histPanel(e,'normal')}
    ${e.notes?`<p class="small sl-notes">${esc(e.notes)}</p>`:''}
    <div class="sl-acts">
      <span class="sl-acts-r"><a class="btn" href="${esc(sealedCmUrl(e))}" target="_blank" rel="noopener noreferrer">${t('sl_cm')} ↗</a><button type="button" class="btn ${
        e.alert?'on':''}" id="slBell">🔔 ${e.alert?esc((e.alert.dir==='below'?'≤ ':'≥ ')+fmtEur(e.alert.price)):t('alert_cfg')}</button></span>
      <span class="sl-acts-r">${own?'':`<button type="button" class="btn primary" id="slGot">${t('sl_got')}</button>`}<button type="button" class="btn" id="slEdit">${
        t('edit')}</button><button type="button" class="btn danger" id="slDel">${t('delete')}</button></span>
    </div></div>`,'sm');
  bindHistPanel(m.querySelector('.sh-hist'),e,'normal');
  m.querySelector('#slDel').onclick=()=>{
    deleted[e.uid]=Date.now();LS.set('pf_deleted',deleted);collection=collection.filter(x=>x!==e);saveCollection();closeModal();render();
    toast(t(own?'sl_deleted':'sl_wish_removed',{n:e.name}),{label:t('undo'),fn:()=>{delete deleted[e.uid];LS.set('pf_deleted',deleted);e.upd=Date.now();collection.push(e);saveCollection();render()}})};
  const got=m.querySelector('#slGot');
  if(got)got.onclick=()=>{e.status='owned';e.date=today();e.upd=Date.now();saveCollection();closeModal();render();toast(t('sl_added',{n:e.name}))};
  m.querySelector('#slEdit').onclick=()=>openSealedEdit(e);
  m.querySelector('#slBell').onclick=()=>openAlertSheet(e.uid);   // même alerte que les cartes (seuil ≤ / ≥), vérifiée à chaque actualisation
}
function openSealedEdit(e){
  const m=openModal(`<div class="mpad"><h2 style="margin:0 40px 12px 0">${esc(e.name)}</h2>
    <form class="form" id="slEditF">
      ${slLangField(e.lang)}
      <label>${t('qty')}<input type="number" name="qty" min="1" max="9999" step="1" inputmode="numeric" value="${e.qty||1}"></label>
      <label>${t('buy_price')}<input type="number" name="buy" min="0" max="10000000" step="0.01" inputmode="decimal" value="${e.buy>0?e.buy:''}" placeholder="${esc(t('sl_optional'))}"></label>
      <label>${t('buy_date')}<input type="date" name="date" value="${esc(e.date||'')}"></label>
      <label>${t('notes')}<textarea name="notes" maxlength="2000" rows="3">${esc(e.notes||'')}</textarea></label>
      <div class="sl-acts"><span></span><button type="submit" class="btn primary">${t('save')}</button></div>
    </form></div>`,'sm');
  const f=m.querySelector('#slEditF');bindSlLang(f);
  f.onsubmit=ev=>{ev.preventDefault();const b=parseFloat(String(f.buy.value).replace(',','.'));
    e.lang=slFormLang(f);e.qty=Math.min(9999,Math.max(1,parseInt(f.qty.value)||1));e.buy=b>0?Math.round(b*100)/100:0;
    e.date=/^\d{4}-\d\d-\d\d$/.test(f.date.value)?f.date.value:'';e.notes=String(f.notes.value).slice(0,2000);e.upd=Date.now();
    saveCollection();closeModal();render();openSealedSheet(e)};
}
// image d'un exemplaire dans les listes (Valeur, Wishlist) : pictogramme pour le scellé, sinon l'image de la carte
const eImg=(e,alt='')=>isSealed(e)?sealedIcon(e.ptype):imgTag(e.image,e.setId,e.localId,alt,'low','',e.lang);
// « type · extension » du scellé, « extension · numéro » d'une carte
const eMeta=e=>isSealed(e)?sealedType(e.ptype)+(e.setName?' · '+e.setName:''):(e.setName||'')+' · '+numLabel(e.localId,e.official);
