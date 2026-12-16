'use strict';
/* Produits scellés Pokémon (brief docs/briefs/scelle-pokemon-fr.md, étape 1b) : liste lue dans data/scelle-pk.json
   (écrit chaque nuit par tools/scelle-pk.mjs), gardée sur l'appareil (IndexedDB, 24 h) et chargée seulement à la première
   ouverture de « Produits scellés » ou quand la collection contient du scellé. Rien n'est demandé à Cardmarket depuis le téléphone.
   Exemplaire : kind:'sealed', cardId 'cm:<id Cardmarket>', validé par cleanEntry (etat.js). */
const SEALED_URL='data/scelle-pk.json',SEALED_TTL=24*3600e3,SEALED_PAGE=60;
let sealedIdx=null,sealedLoading=null;
const sealedSearch={q:'',type:'',set:'',sort:'new',page:1};
let slOpen=false,slNote=false;

// fichier brut → liste prête pour la recherche ; un fichier mal formé est refusé (null)
function sealedPrep(raw){
  if(!obj(raw)||!Array.isArray(raw.p)||!obj(raw.x))return null;
  const lg=v=>typeof v==='string'&&/^(fr|en)\/\w[\w.-]*\/\w[\w.-]*$/.test(v)?v:'';   // logo : chemin TCGdex court, rien d'autre
  const x={};for(const [k,v] of Object.entries(raw.x))if(Array.isArray(v))x[safeId(k)]=[String(v[0]||''),String(v[1]||''),String(v[2]||''),lg(v[3]),lg(v[4])];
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
      const hay=' '+norm([p.n,sealedName(p.n,p.s),st[0],st[1],t('st_'+p.t),p.t].join(' '))+' ';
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
// nom français d'un produit (16 déc., demande de l'utilisateur) : Cardmarket n'a que le nom anglais (« Delta Reign Elite Trainer Box »).
// L'extension est remplacée par son nom FR et la fin du nom par le terme courant en France (ETB, Display, Bundle…) ; une fin
// inconnue (nom de Pokémon, édition spéciale…) → nom anglais gardé en entier, jamais de mélange. Le nom anglais reste cherchable.
const SL_FR=[
  ["booster","Booster {s}"],
  ["booster \\((\\d+) cards?\\)","Booster {s} ({n} cartes)"],
  ["booster box","Display {s}"],
  ["booster box \\((\\d+) boosters?\\)","Display {s} ({n} boosters)"],
  ["enhanced booster box","Display Enhanced {s}"],
  ["(\\d+) booster box case","Carton de {n} displays {s}"],
  ["(\\d+) enhanced booster box case","Carton de {n} displays Enhanced {s}"],
  ["sleeved booster","Booster sleevé {s}"],
  ["(\\d+) sleeved booster case","Carton de {n} boosters sleevés {s}"],
  ["elite trainer box","ETB {s}"],
  ["elite trainer box plus","ETB Plus {s}"],
  ["pok[eé]mon center elite trainer box","ETB Pokémon Center {s}"],
  ["pok[eé]mon center elite trainer box plus","ETB Plus Pokémon Center {s}"],
  ["(\\d+) elite trainer box case","Carton de {n} ETB {s}"],
  ["booster bundle","Bundle {s}"],
  ["booster bundle display","Display de bundles {s}"],
  ["booster bundle pok[eé]mon center version","Bundle Pokémon Center {s}"],
  ["booster bundle version (\\d+)","Bundle {s} (version {n})"],
  ["build & battle box","Kit d'Avant-Première {s}"],
  ["build & battle box display","Display de kits d'Avant-Première {s}"],
  ["build & battle stadium box","Stade Avant-Première {s}"],
  ["prerelease pack","Pack Avant-Première {s}"],
  ["sampling pack \\((\\d+) cards?\\)","Booster découverte {s} ({n} cartes)"],
  ["fun pack \\((\\d+) cards?\\)","Fun Pack {s} ({n} cartes)"],
  ["dollar tree booster \\((\\d+) cards?\\)","Booster Dollar Tree {s} ({n} cartes)"],
  ["mini tin display","Display de mini-Pokébox {s}"],
  ["mini tin","Mini-Pokébox {s}"],
  ["tin","Pokébox {s}"],
  ["binder collection","Coffret Classeur {s}"],
  ["poster collection","Coffret Poster {s}"],
  ["premium collection","Coffret Premium {s}"],
  ["super-premium collection","Coffret Super-Premium {s}"],
  ["ultra-premium collection","Coffret Ultra-Premium (UPC) {s}"],
  ["collector chest","Coffre du collectionneur {s}"],
  ["pin collection display","Display de coffrets Pin {s}"],
  ["full set","Set complet {s}"],
  ["main set","Set principal {s}"],
  ["reverse holo main set","Set principal reverse {s}"],
  ["trainer & special energy set","Set Dresseurs et Énergies spéciales {s}"],
  ["surprise box","Coffret Surprise {s}"],
  ["tech sticker collection display","Display de coffrets Stickers {s}"]
].map(([a,b])=>[new RegExp('^'+a+'$','i'),b]);
function sealedName(n,s){
  const x=settings.lang==='fr'&&sealedIdx?.x?.[s];if(!x||!x[0]||!x[1])return n;
  const m=String(n).replace(/^(EX |Pokémon TCG: )/i,'');if(!m.toLowerCase().startsWith(x[1].toLowerCase()))return n;
  const r=m.slice(x[1].length).replace(/^[\s:–-]+/,'').trim();
  for(const [re,tp] of SL_FR){const k=re.exec(r);if(k)return tp.replace('{s}',x[0]).replace('{n}',k[1]||'')}
  return n;
}
// logo de l'extension (TCGdex, lu dans le fichier de la nuit, 16 déc.) : dans la langue de l'app, sinon l'autre ; '' si inconnu
// liste pas encore lue (Collection sans mise à jour des prix) : lue une seule fois, puis la vue est redessinée avec les logos
let slLogoTry=false;
const sealedLogo=s=>{if(!sealedIdx&&s&&!slLogoTry){slLogoTry=true;loadSealed().then(()=>render()).catch(()=>{})}
  const v=sealedIdx?.x?.[s];const p=v&&(settings.lang==='en'?v[4]||v[3]:v[3]||v[4]);return p?`https://assets.tcgdex.net/${p}/logo.webp`:''};
// dessin d'un produit (17 déc., dessins fournis par l'utilisateur : scelle-svg/, 600×600, le même pour toutes les extensions) :
// type déduit de la catégorie Cardmarket et du nom, dans cet ordre ; « Case File » ou « Special Case » ne sont pas des cartons
const SL_VIS=[['case',/(?<!special )\bcase$/i],['display',/\bdisplay\b|\bbooster box(es)?\b/i],['etb',/elite trainer box|\betb\b/i],
  ['upc',/ultra[- ]premium/i],['bundle',/\bbundles?\b/i],['minitin',/\bmini[- ]?tins?\b/i],['tin',/\btins?\b/i],['blister',/\bblisters?\b|checklane/i],
  ['kit',/build & battle|\bprerelease\b|trainer kit|\bkit\b/i],['deck',/\bdecks?\b/i],['booster',/\bboosters?\b|\bpacks?\b/i]];
const SL_VIS_T={display:'display',etb:'etb',tin:'tin',blister:'blister',deck:'deck',kit:'kit',booster:'booster'};
function sealedVis(ty,n){for(const [k,re] of SL_VIS)if(re.test(n||''))return k;return SL_VIS_T[ty]||'gift'}
// visuel : dessin du type, badge du type en haut à gauche, logo de l'extension posé sur la zone prévue du dessin (logo-zones.json) ;
// sans logo ou en erreur : bandeau avec le nom de l'extension dans la même zone ; sans extension : dessin seul.
// Tout est dans un carré de taille fixe : rien ne bouge pendant le chargement.
function sealedArt(ty,n,s,sn){const v=sealedVis(ty,n),L=sealedLogo(s);
  return `<div class="slv slv-${v}"><img class="slv-art" src="scelle-svg/${v}.svg" alt="" draggable="false"><span class="slv-b">${t('slb_'+v)}</span>${
    s&&sn?`<span class="slv-z">${L?`<img class="slv-logo" src="${esc(L)}" alt="${esc(sn)}" loading="lazy" data-err="rm">`:''}<span class="slv-band">${
    esc(sn)}</span></span>`:''}</div>`}
function sealedTile(d,p){
  const n=sealedOwned(p.id),sn=sealedSetName(d,p.s);
  return `<div class="tile sl-tile" data-slid="${p.id}">
    ${n?`<span class="badge" title="${esc(t('sl_owned_n',{n}))}">${n}</span>`:''}
    <button class="wbtn ${sealedWished(p.id)?'on':''}" data-slwish="${p.id}" aria-label="${esc(t('quick_wish'))}" title="${esc(t('quick_wish'))}">${HEART}</button>
    <div class="img sl-img">${sealedArt(p.t,p.n,p.s,sn)}<button class="qadd" data-sladd="${p.id}" aria-label="${
      esc(t('qa_title'))}" title="${
      esc(t('qa_title'))}"><svg class="qa-plus" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><path d="M12 6v12M6 12h12"/></svg><svg class="qa-ok" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 12.5l4 4 8-9"/></svg></button></div>
    <div class="nm" title="${esc(p.n)}">${esc(sealedName(p.n,p.s))}</div>
    <div class="meta">${esc(sealedType(p.t))}${p.p!=null?`<span class="money"> · <span class="sl-pr">${fmtEur(p.p)}</span></span>`:''}</div>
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
  toast(t('sl_added',{n:sealedName(p.n,p.s)}),{label:t('undo'),fn:()=>{undo();saveCollection();upd()}});
}
function sealedQuickWish(d,p,btn){
  const ex=collection.filter(x=>isSealed(x)&&x.cardId==='cm:'+p.id&&x.status==='wish');
  if(ex.length){const now=Date.now();ex.forEach(x=>{deleted[x.uid]=now});LS.set('pf_deleted',deleted);collection=collection.filter(x=>!ex.includes(x));saveCollection();
    btn.classList.remove('on');toast(t('sl_wish_removed',{n:sealedName(p.n,p.s)}));return}
  collection.push(sealedEntry(d,p,{status:'wish'}));saveCollection();btn.classList.add('on');toast(t('sl_wish_added',{n:sealedName(p.n,p.s)}));
}
// choix de la langue de l'exemplaire dans un formulaire (drapeaux), lu par slFormLang
const slLangField=l=>`<div class="sl-langf"><span>${t('sl_lang')}</span><div class="seg langseg" role="group" aria-label="${esc(t('sl_lang'))}">${
  SEALED_LANGS.map(x=>`<button type="button" data-fl="${x}" class="${x===l?'on':''}" aria-pressed="${x===l}">${FLAGS[x]} ${LANG_NAMES[x]}</button>`).join('')}</div></div>`;
function bindSlLang(f){f.querySelectorAll('[data-fl]').forEach(b=>b.onclick=()=>f.querySelectorAll('[data-fl]').forEach(x=>{const on=x===b;x.classList.toggle('on',on);x.setAttribute('aria-pressed',on)}))}
const slFormLang=f=>{const l=f.querySelector('[data-fl].on')?.dataset.fl;return SEALED_LANGS.includes(l)?l:'fr'};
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
    res.innerHTML=`<p class="muted small sl-count">${t('results',{n:list.length})}<button type="button" class="info-i" id="slNoteI" aria-expanded="${
      slNote}" aria-label="${esc(t('sl_lang_note'))}" title="${esc(t('sl_lang_note'))}">i</button></p><p class="muted small" id="slNote" ${slNote?'':'hidden'}>${
      esc(t('sl_lang_note'))}</p><div class="grid" id="slgrid">${shown.map(p=>sealedTile(d,p)).join('')}</div>${
      list.length>shown.length?`<button class="btn" id="slMore" style="display:block;margin:14px auto">${t('mg_more')}</button>`:''}`;
    const g=res.querySelector('#slgrid'),ni=res.querySelector('#slNoteI');
    ni.onclick=()=>{slNote=!slNote;ni.setAttribute('aria-expanded',slNote);res.querySelector('#slNote').hidden=!slNote};
    g.querySelectorAll('[data-slid]').forEach(el=>el.onclick=()=>{const p=sealedById(d,+el.dataset.slid);if(p)openSealedPage(sealedProd(d,p),slLang())});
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
// fiche d'un produit scellé (15 déc., demande de l'utilisateur) : même présentation que la fiche d'une carte (nom et drapeau, grand
// pictogramme à la place de l'image, encadré du prix avec la pastille « i », ventes eBay, barre ♡ / Ajouter en bas) ; produit possédé :
// onglets « Cet exemplaire » / « Marché ». Une fiche = un produit dans une langue (comme les cartes).
const sealedCmUrl=e=>`https://www.cardmarket.com/${settings.lang==='fr'?'fr':'en'}/Pokemon/Products/Search?searchString=${encodeURIComponent(e.name)}`;
// ventes eBay : nom FR de l'extension + type pour un produit FR, nom anglais sinon ; les autres langues et les lots exclus
function sealedEbayUrl(P,lang,sold=true){
  const host=settings.lang==='fr'?'www.ebay.fr':'www.ebay.com',X='-proxy -replica -vide -empty -lot';
  const q=lang==='ja'?['pokemon japanese',P.n,X]:lang==='fr'&&P.sn?['pokemon',sealedType(P.t),P.sn,'-english -anglais -japanese -japonais',X]
    :['pokemon',P.n,'-francais -français -french -japanese -japonais',X];
  return `https://${host}/sch/i.html?_nkw=${encodeURIComponent(q.join(' '))}${sold?'&LH_Sold=1&LH_Complete=1':'&_sop=15'}`;
}
const sealedProd=(d,p)=>({id:p.id,n:p.n,t:p.t,s:p.s||'',sn:sealedSetName(d,p.s),v:p.p,upd:d.d});
const sealedProdOf=e=>({id:+e.cardId.slice(3),n:e.name,t:e.ptype,s:e.setId||'',sn:e.setName||'',v:e.price?.value??null,upd:e.price?.updated||''});
function openSealedSheet(e){openSealedPage(sealedProdOf(e),e.lang,e)}
function openSealedPage(P,lang,focus){
  const cid='cm:'+P.id,m=openModal(''),NM=sealedName(P.n,P.s);   // nom affiché (FR si connu), P.n = nom Cardmarket
  const st={lang:SEALED_LANGS.includes(lang)?lang:'fr',tab:'copy',info:false,histOpen:false};
  const copies=()=>collection.filter(x=>isSealed(x)&&x.cardId===cid&&x.lang===st.lang&&x.status!=='wish');
  const wishE=()=>collection.find(x=>isSealed(x)&&x.cardId===cid&&x.lang===st.lang&&x.status==='wish');
  st.addOpen=!copies().length&&!focus;
  const mk=o=>{const x={uid:uid(),kind:'sealed',cardId:cid,lang:st.lang,name:P.n,setId:P.s,setName:P.sn,ptype:P.t,qty:1,buy:0,date:today(),status:'owned',notes:'',
    added:Date.now(),price:P.v!=null?{value:P.v,updated:P.upd}:null,hist:[],upd:Date.now(),...o};pushHistory(x);return cleanEntry(x)};
  const drop=x=>{deleted[x.uid]=Date.now();LS.set('pf_deleted',deleted);collection=collection.filter(y=>y!==x)};
  const back=x=>{delete deleted[x.uid];LS.set('pf_deleted',deleted);x.upd=Date.now();collection.push(x)};
  const done=()=>{saveCollection();render();draw()};
  function priceBox(){
    if(settings.hidePrices)return `<div class="sh-price safe">🛡 ${t('safe_prices')}</div>`;
    const own=copies()[0]||wishE(),v=own?.price?.value??P.v,upd=own?.price?.updated||P.upd;
    const oh=own?histClean(own):[],hist=oh.length>=3?oh.map(h=>h.v):null,chg=hist?(hist[hist.length-1]-hist[0])/hist[0]*100:null;
    const info=`<button type="button" class="info-i" id="slInfo" aria-expanded="${st.info}" aria-label="${esc(t('sl_lang_note'))}" title="${esc(t('sl_lang_note'))}">i</button>`;
    return `<div class="sh-price sl-price">
      <div class="sh-plab"><span>${t('est_price')}</span><span>Cardmarket</span></div>
      <div class="sh-prow"><div>${v!=null?`<div class="sh-pval">${fmtEur(v)}${info}</div>${chg!=null&&isFinite(chg)?`<div class="sh-pchg ${chg>=0?'pos':'neg'}">${
        chg>=0?'▲':'▼'} ${fmtPct(chg)} ${t('since_track')}</div>`:''}`:`<div class="sh-pval sl-nop">${esc(t('sl_noprice'))}${info}</div>`}</div>${
        own?`<button type="button" class="sh-sparkbtn${st.histOpen?' on':''}" id="shHist" aria-expanded="${st.histOpen}">${sparkSvg(hist||[v||0,v||0])}<span>${
        t('hist_open')} ${st.histOpen?'▴':'›'}</span></button>`:''}</div>
      <div class="sh-chkmsg" id="slInfoMsg" ${st.info?'':'hidden'}>${esc(t('sl_lang_note'))}</div>
      ${own&&st.histOpen?histPanel(own,'normal'):''}
      ${v!=null&&upd?`<div class="sh-prange">${esc(t('price_upd',{d:fmtDate(upd)}))} · Cardmarket</div>`:''}
      <a class="sh-sold" target="_blank" rel="noopener" href="${esc(sealedEbayUrl(P,st.lang))}"><span class="sh-sold-ic"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg></span><span class="sh-sold-t"><b>${
        t('sold_t')}</b><small>${t('sl_sold_d')}</small></span><em>${t('sold_see')} ↗</em></a>
      <div class="sh-sold-alt">${t('sold_login')} · <a class="sl-cm" target="_blank" rel="noopener" href="${esc(sealedCmUrl({name:P.n}))}">${t('sl_cm')} ↗</a></div>
    </div>`;
  }
  function copyRow(c){
    const qn=c.qty||1,v=entryValue(c),gain=c.buy>0&&v!=null?(v-c.buy)*qn:null;
    const fact=(k,val,cls='')=>`<div class="sh-fact money"><dt>${k}</dt><dd class="${cls}">${val}</dd></div>`;
    return `<div class="sh-copy sl-copy" data-copy="${c.uid}">
      <div class="sh-ex-top"><div class="sh-ex-what"><span>${esc(sealedType(P.t))}${qn>1?` · ×${qn}`:''}</span></div>
        <button type="button" class="btn btn-sm sh-ex-edit" data-sledit="${c.uid}"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20h4L19 9l-4-4L4 16z"/><path d="M14 6l4 4"/></svg> ${
          t('edit')}</button>
        <button type="button" class="sh-edit sh-del" data-sldel="${c.uid}" aria-label="${esc(t('delete'))}" title="${esc(t('delete'))}"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7h16M10 7V4h4v3M6 7l1 13h10l1-13M10 11v6M14 11v6"/></svg></button></div>
      ${c.date?`<div class="sh-ex-date">${t('bought_on',{d:fmtDate(c.date)})}</div>`:''}
      <dl class="sh-facts">${fact(t('ex_value'),v!=null?fmtEur(v*qn):'—')}${c.buy>0?fact(t('ex_paid'),fmtEur(c.buy*qn)):''}${
        gain!=null?fact(t('ex_gain'),`${gain>=0?'+':'−'}${fmtEur(Math.abs(gain))} <small>${fmtPct(gain/(c.buy*qn)*100)}</small>`,gain>=0?'pos':'neg'):''}</dl>
      ${c.notes?`<div class="sh-ex-sub">${esc(c.notes)}</div>`:''}
      <button type="button" class="linkbtn sl-bell" data-slbell="${c.uid}">🔔 ${c.alert?(settings.hidePrices?t('al_active'):`${c.alert.dir==='below'?'≤':'≥'} ${fmtEur(c.alert.price)}`):t('al_short')}</button>
    </div>`;
  }
  const addForm=()=>`<form class="form sl-addf" id="slForm">
      ${slLangField(st.lang)}
      <label>${t('qty')}<input type="number" name="qty" min="1" max="999" step="1" inputmode="numeric" value="1"></label>
      <label>${t('buy_price')}<input type="number" name="buy" min="0" max="10000000" step="0.01" inputmode="decimal" placeholder="${esc(t('sl_optional'))}"></label>
      <label>${t('buy_date')}<input type="date" name="date" value="${today()}"></label>
    </form>`;
  function draw(){
    const cs=copies(),w=wishE(),nOwn=cs.reduce((a,x)=>a+(x.qty||1),0),tot=cs.reduce((a,x)=>{const v=entryValue(x);return v!=null?a+v*(x.qty||1):a},0);
    const scroller=document.getElementById('ov'),keep=scroller?scroller.scrollTop:0;
    const mkt=`${priceBox()}${w?`<div class="sh-wish"><span>${HEART}${t('in_wish')}</span><button type="button" class="linkbtn sh-prio ${w.prio?'on':''}" id="shPrio">${
      w.prio?'★':'☆'} ${t('prio')}</button><button type="button" class="linkbtn" id="shAlert">🔔 ${w.alert?(settings.hidePrices?t('al_active'):`${
      w.alert.dir==='below'?'≤':'≥'} ${fmtEur(w.alert.price)}`):t('al_short')}</button></div>`:''}`;
    m.setAttribute('aria-labelledby','shName');
    m.innerHTML=`<button class="iconbtn mclose" id="mclose" aria-label="${t('close')}">✕</button>
    <div class="sh sl-page">
      <div class="sh-head">
        <h1 class="sh-name" id="shName">${esc(NM)} <span class="sh-flag">${FLAGS[st.lang]}</span></h1>
        ${NM!==P.n?`<div class="sl-en">${esc(P.n)}</div>`:''}
        <div class="sh-meta">${[esc(sealedType(P.t)),esc(P.sn)].filter(Boolean).join(' · ')}</div>
        ${nOwn?`<div class="sh-own">${t('own_n',{n:nOwn})}${tot?`<span class="money"> · ${t('own_tot',{v:fmtEur(tot)})}</span>`:''}</div>`:''}
      </div>
      <div class="sh-hero"><div class="sl-hero">${sealedArt(P.t,P.n,P.s,P.sn)}</div></div>
      <div class="sh-main">
        ${cs.length?`<div class="sh-tabs" role="tablist" aria-label="${esc(t('sh_tabs'))}">${[['copy','tab_copy','shPanC'],['mkt','tab_mkt','shPanM']].map(([k,l,pn])=>
          `<button type="button" role="tab" class="sh-tab" id="shTab_${k}" data-tab="${k}" aria-controls="${pn}" aria-selected="${st.tab===k}" tabindex="${st.tab===k?0:-1}">${t(l)}</button>`).join('')}</div>
        <div class="sh-tabp" role="tabpanel" id="shPanC" aria-labelledby="shTab_copy"${st.tab==='mkt'?' hidden':''}>${cs.map(copyRow).join('')}</div>
        <div class="sh-tabp" role="tabpanel" id="shPanM" aria-labelledby="shTab_mkt"${st.tab==='mkt'?'':' hidden'}>${mkt}</div>`:mkt}
        ${st.addOpen?`<div class="sh-sec" id="shAddSec">${cs.length?t('add_copy'):t('add_btn')}</div>${addForm()}`:''}
      </div>
    </div>
    <div class="sheet-cta">
      <button type="button" class="btn cta-wish ${w?'on':''}" id="shWish" aria-label="${esc(t(w?'wish_remove':'add_wish_btn'))}" title="${esc(t(w?'wish_remove':'add_wish_btn'))}">${
        HEART}<span class="cta-lbl">${t(w?'in_wish':'cta_wish')}</span></button>
      <button type="button" class="btn primary cta-add" id="shCta">＋ ${t(st.addOpen?'add_btn':'add_copy')}</button>
    </div>`;
    if(scroller)scroller.scrollTop=keep;
    bind();
  }
  function bind(){
    const q=s=>m.querySelector(s);
    q('#mclose').onclick=closeModal;
    m.querySelectorAll('.sh-tab').forEach(b=>b.onclick=()=>{st.tab=b.dataset.tab;draw()});
    const ib=q('#slInfo');if(ib)ib.onclick=()=>{st.info=!st.info;q('#slInfoMsg').hidden=!st.info;ib.setAttribute('aria-expanded',st.info)};
    const hb=q('#shHist');if(hb)hb.onclick=()=>{st.histOpen=!st.histOpen;draw()};
    const own=copies()[0]||wishE(),hp=q('.sh-hist');if(hp&&own)bindHistPanel(hp,own,'normal');
    const f=q('#slForm');if(f)bindSlLang(f);
    m.querySelectorAll('[data-sledit]').forEach(b=>b.onclick=()=>{const c=collection.find(x=>x.uid===b.dataset.sledit);if(c)openSealedEdit(c)});
    m.querySelectorAll('[data-slbell]').forEach(b=>b.onclick=()=>openAlertSheet(b.dataset.slbell));   // même alerte que les cartes
    m.querySelectorAll('[data-sldel]').forEach(b=>b.onclick=()=>{const c=collection.find(x=>x.uid===b.dataset.sldel);if(!c)return;drop(c);done();
      toast(t('sl_deleted',{n:NM}),{label:t('undo'),fn:()=>{back(c);done()}})});
    const w=wishE();
    if(w){q('#shPrio').onclick=()=>{w.prio=!w.prio;w.upd=Date.now();done()};q('#shAlert').onclick=()=>openAlertSheet(w.uid)}
    q('#shWish').onclick=()=>{const x=wishE();if(x){drop(x);done();toast(t('sl_wish_removed',{n:NM}));return}
      collection.push(mk({status:'wish'}));done();toast(t('sl_wish_added',{n:NM}))};
    q('#shCta').onclick=()=>{
      if(!st.addOpen){st.addOpen=true;draw();q('#shAddSec')?.scrollIntoView({block:'start',behavior:'smooth'});return}
      const f=q('#slForm'),n=Math.min(999,Math.max(1,parseInt(f.qty.value)||1)),b=parseFloat(String(f.buy.value).replace(',','.'));
      st.lang=slFormLang(f);
      const e=mk({qty:n,buy:b>0?Math.round(b*100)/100:0,date:/^\d{4}-\d\d-\d\d$/.test(f.date.value)?f.date.value:today()});
      const wx=wishE();if(wx)drop(wx);   // ajouter à la collection retire le produit de la wishlist (comme les cartes)
      collection.push(e);st.addOpen=false;st.tab='copy';done();
      toast(t('sl_added',{n:NM}),{label:t('undo'),fn:()=>{drop(e);if(wx)back(wx);done()}});
    };
  }
  draw();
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
// image d'un exemplaire dans les listes (Valeur, Wishlist) : dessin du type pour le scellé, sinon l'image de la carte
const eImg=(e,alt='')=>isSealed(e)?`<img class="slv-mini" src="scelle-svg/${sealedVis(e.ptype,e.name)}.svg" alt="">`:imgTag(e.image,e.setId,e.localId,alt,'low','',e.lang);
// « type · extension » du scellé, « extension · numéro » d'une carte
const eMeta=e=>isSealed(e)?sealedType(e.ptype)+(e.setName?' · '+e.setName:''):(e.setName||'')+' · '+numLabel(e.localId,e.official);
