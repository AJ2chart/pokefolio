'use strict';
if(window.top!==window.self){try{window.top.location.replace(location.href)}catch(_){document.documentElement.innerHTML='<body style="font:16px system-ui;padding:24px"><a href="'+location.href.replace(/"/g,'')+'" target="_top" rel="noopener">Gleamvault</a></body>'}throw new Error('framed')}
/* No inline code anywhere (the security policy forbids it, so injected event attributes (onerror, onclick…) never run):
   picture fallbacks and the few action buttons are handled here. data-err: pf = try the next picture source, rm = drop
   the picture, rmp = drop its parent. A picture can finish loading before it is in the page (template built aside):
   checked when it is added. */
function imgEv(el,ok){const a=el.dataset.err,k=el.src+'|'+ok;if(!a||el.__k===k)return;el.__k=k;   // each outcome of each source handled once
  if(a==='pf')ok?pfImgLoad(el):pfImgErr(el);else if(!ok)a==='rmp'?el.parentNode?.remove():el.remove()}
document.addEventListener('load',e=>{if(e.target instanceof HTMLImageElement)imgEv(e.target,true)},true);
document.addEventListener('error',e=>{if(e.target instanceof HTMLImageElement)imgEv(e.target,false)},true);
new MutationObserver(ms=>{for(const m of ms)for(const n of m.addedNodes){if(n.nodeType!==1)continue;
  for(const im of n.matches?.('img[data-err]')?[n]:n.querySelectorAll?.('img[data-err]')||[])if(im.complete&&im.src)imgEv(im,im.naturalWidth>0)}}).observe(document.documentElement,{childList:true,subtree:true});
document.addEventListener('click',e=>{const b=e.target.closest?.('[data-act]');if(b&&b.dataset.act==='reload')location.reload()});
/* error journal (Settings → Help): the last 20 errors, kept on the device, to diagnose a problem seen on a phone */
function logErr(msg,src){try{const l=JSON.parse(localStorage.getItem('pf_errlog')||'[]');l.unshift({t:Date.now(),v:typeof APP_VERSION==='string'?APP_VERSION:'',m:String(msg||'').slice(0,300),s:String(src||'').slice(0,200),h:location.hash});localStorage.setItem('pf_errlog',JSON.stringify(logTrim(l)))}catch(_){}}
// journal plafonné à 20 lignes (le plus récent en tête) ; les lignes du scan (diagnostic, source 'scan', 3 déc. 2026) sont au plus 12
// et partent les premières : elles ne chassent jamais une vraie erreur
function logTrim(l){let n=0;l=l.filter(r=>!(r&&r.s==='scan')||++n<=12);
  while(l.length>20){const i=l.map(r=>r&&r.s).lastIndexOf('scan');l.splice(i<0?l.length-1:i,1)}return l}
addEventListener('error',e=>{if(e.message)logErr(e.message,(e.filename||'').split('/').pop()+':'+e.lineno+':'+e.colno)});
addEventListener('unhandledrejection',e=>{const r=e.reason;logErr('promise: '+(r&&(r.message||r.name)||r),r&&r.stack&&String(r.stack).split('\n').slice(0,3).join(' | '))});
/* ============ constants ============ */
const API = 'https://api.tcgdex.net/v2';
const APP_VERSION = document.querySelector('meta[name=app-version]')?.content||'0';
// oldest version still allowed to run: raise it to APP_VERSION only for a critical change (e.g. sync data format).
// Older apps then show a blocking « update needed » screen and stop syncing until updated.
const MIN_VERSION = document.querySelector('meta[name=app-min-version]')?.content||'0';
const INDEX_TTL = 24*3600*1000;
const INDEX_VER = 2; // bump when the cached index format changes
const AUTO_REFRESH = 20*3600*1000;   // prices change once a day at the sources: one automatic refresh a day is enough (was 12 h)
// Data Saver (Android « Lite mode » / « Économiseur de données »): nothing is downloaded on the app's own initiative
const saveData=()=>!!(navigator.connection&&navigator.connection.saveData);
const INDEX_MAX_AGE=7*864e5;   // the card list is downloaded again at least once a week, and sooner if the sets changed
const LANG_NAMES={fr:'Français',en:'English',ja:'日本語'};
// FLAGS: drawing in icons.js
const CONDITIONS = ['MT','NM','EX','GD','LP','PL','PO'];
const VARIANTS = ['normal','reverse','holo','firstEdition','foil'];
/* ============ games: Pokémon (TCGdex) and Magic (Scryfall). A card's game comes from its id: Magic ids start with "mg:" ============ */
const GAMES={pk:{n:'Pokémon',ab:'PK',c:'#FFCB3D',langs:['fr','en','ja']},mg:{n:'Magic',ab:'MG',c:'#E08A4F',langs:['fr','en']},op:{n:'One Piece',ab:'OP',c:'#D9534F',langs:['fr','en','ja']}};
const gameOf=x=>{const s=String(typeof x==='string'?x:(x?.cardId||''));return s.startsWith('mg:')?'mg':s.startsWith('op:')?'op':'pk'};
// per-task caches: tiles ask for these thousands of times during one render (was O(n²) with big collections).
// Valid for the current task only (cleared on the next microtask) and dropped if the collection array changes.
const taskCache=(build)=>{let v=null,ref=null,len=-1;return()=>{if(v===null||ref!==collection||len!==collection.length){v=build();ref=collection;len=collection.length;queueMicrotask(()=>{v=null})}return v}};
const gamesUsed=taskCache(()=>new Set(collection.map(gameOf)));
const multiGame=()=>gamesUsed().size>1;
// hybrid view: with one game nothing changes; with several, a pill in the header switches between "all games" and one game
const gvActive=()=>multiGame()&&settings.gameView&&settings.gameView!=='all'&&gamesUsed().has(settings.gameView);
const inView=e=>!gvActive()||gameOf(e)===settings.gameView;
const gameOn=()=>true;   // the game picker in Ajouter is always there: it is how a second game is discovered
const gdot=g=>`<span class="gdot" style="background:${GAMES[g].c}" aria-hidden="true">${GAMES[g].ab}</span>`;

/* ============ i18n: every text (I18N) is in i18n.js, loaded before this file ============ */

/* ============ state & storage ============ */
const LS = {
  // a value of the wrong shape (damaged or tampered storage) is ignored: the default is used instead
  get(k,d){try{const v=localStorage.getItem(k);if(!v)return d;const x=JSON.parse(v);
    if(Array.isArray(d)&&!Array.isArray(x))return d;if(d&&typeof d==='object'&&!Array.isArray(d)&&(!x||typeof x!=='object'||Array.isArray(x)))return d;
    if(typeof d==='number'&&typeof x!=='number')return d;return x}catch(e){return d}},
  set(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){toast('Storage error')}}
};
// settings are only identifiers, numbers and switches: anything else (damaged or tampered storage, old format) is dropped
const SET_ENUM={addKind:['cards','sealed'],lang:['fr','en'],cardLang:['fr','en','ja'],theme:['dark','light'],game:['pk','mg','op'],gameView:['all','pk','mg','op'],mgLang:['fr','en']};
const SET_NUM=['dealPct','lastSync','lastRefresh','pricesAt','lastBackup','backupLater'];
const BAD_KEYS=new Set(['__proto__','constructor','prototype']);
function cleanSettings(s){
  const o={};if(!s||typeof s!=='object'||Array.isArray(s))return o;
  for(const [k,v] of Object.entries(s)){
    if(BAD_KEYS.has(k)||!/^\w{1,40}$/.test(k))continue;
    if(SET_ENUM[k]){if(SET_ENUM[k].includes(v))o[k]=v;continue}
    if(SET_NUM.includes(k)){if(typeof v==='number'&&isFinite(v))o[k]=v;continue}
    if(typeof v==='boolean'||(typeof v==='number'&&isFinite(v)))o[k]=v;
    else if(typeof v==='string'){if(/^[\w.-]{0,64}$/.test(v))o[k]=v}
    else if(Array.isArray(v))o[k]=v.filter(x=>typeof x==='string'&&/^[\w-]{1,64}$/.test(x)).slice(0,1000);
    else if(v&&typeof v==='object')o[k]=Object.fromEntries(Object.entries(v).filter(([a,b])=>/^[\w-]{1,40}$/.test(a)&&(typeof b==='boolean'||typeof b==='number'&&isFinite(b))));
  }
  if('dealPct'in o)o.dealPct=Math.min(25,Math.max(5,Math.round(o.dealPct)));
  return o;
}
const settings = Object.assign({lang:'fr',cardLang:'fr',theme:'dark',lastRefresh:0,sort:'value'}, cleanSettings(LS.get('pf_settings',{})));
// Entries can come from a backup file, another device (sync), the local copy or an older version. Identifiers and codes are
// forced to safe values here, so that a crafted file can never inject markup through them (names and free texts are
// escaped wherever they are shown). Applied when the collection is read, restored or merged.
const MY_SRCS=['ebay','vinted','cm','shop','other'];
const safeId=v=>String(v??'').replace(/[<>"'`&\\\s]/g,'').slice(0,120);
// nested values (prices, grade, alert…) from outside: only plain data, finite numbers, short texts, no prototype keys
function cleanDeep(v,depth=0){
  if(typeof v==='number')return isFinite(v)?v:null;
  if(typeof v==='string')return v.slice(0,300);
  if(typeof v==='boolean'||v==null)return v??null;
  if(depth>4)return null;
  if(Array.isArray(v))return v.slice(0,200).map(x=>cleanDeep(x,depth+1)).filter(x=>x!=null);
  if(typeof v==='object'){const o={};for(const k of Object.keys(v).slice(0,200))if(!BAD_KEYS.has(k))o[k]=cleanDeep(v[k],depth+1);return o}
  return null;
}
const money=v=>{v=+v;return isFinite(v)?Math.min(1e7,Math.max(0,v)):0};   // 10 M€ a card is more than any real price
const obj=v=>v&&typeof v==='object'&&!Array.isArray(v);
// vérification pour la gradation (js/gradation.js) venue d'une sauvegarde ou d'un autre appareil : seulement des clés connues,
// des dixièmes entre 500 et 1000, des zones et une liste connues ; le statut est recalculé, jamais repris tel quel
function cleanGc(v){
  if(!obj(v)||!/^\d{4}-\d{2}-\d{2}$/.test(String(v.d||'')))return null;
  // sk (6 déc.) : face mesurée sur une photo prise de biais, gardé seulement s'il vaut exactement true ;
  // u (13 déc.) : marge d'incertitude en dixièmes de point, entier de 1 à 50, sinon oubliée (marge par défaut)
  const face=x=>obj(x)&&Number.isInteger(x.lr)&&Number.isInteger(x.tb)&&x.lr>=500&&x.lr<=1000&&x.tb>=500&&x.tb<=1000?
    {lr:x.lr,tb:x.tb,...Number.isInteger(x.u)&&x.u>=1&&x.u<=99?{u:x.u}:{},...x.sk===true?{sk:true}:{}}:null;
  const Z=['tl','tr','bl','br','t','r','b','l'],zs=a=>Array.isArray(a)?[...new Set(a.filter(z=>Z.includes(z)))]:[];
  // edges.f (13 déc.) : blanchiment repéré au recto, gardé seulement s'il y en a (sinon absent, comme avant)
  const zf=zs(v.edges?.f),g={d:String(v.d),f:face(v.f),b:face(v.b),edges:{b:zs(v.edges?.b),...zf.length?{f:zf}:{}},
    chk:[0,1,2,3].map(i=>Array.isArray(v.chk)&&v.chk[i]===true),nb:v.nb===true,...v.p===true?{p:true}:{}};   // p (14 déc.) : mesuré sur les photos du vendeur
  g.st=typeof gcStatus==='function'?gcStatus(g):'check';   // gradation.js pas encore chargé : « à vérifier », recalculé à l'affichage
  return g;
}
// rentabilité d'une gradation (lot 11a, 22 déc. 2026) : notes saisies par société, de la plus basse à la plus haute ; b = les deux
// notes qui décident, s = notes spéciales, un simple bonus. BGS : 9 et 9.5, car son 10 est déjà une note spéciale (Gold ou Black Label).
const RENT_NOTES={psa:{n:'PSA',b:['9','10'],s:[]},ccc:{n:'CCC',b:['9','10'],s:['gold','black']},
  bgs:{n:'BGS',b:['9','9.5'],s:['gold','black']},cgc:{n:'CGC',b:['9','10'],s:['pristine']}};
// e.rent = {co : société affichée, raw : valeur brute saisie (absente : prix de l'app), v : {société : {note : valeur}}} ; prix > 0 seulement
function cleanRent(r){
  if(!obj(r))return null;
  const pos=x=>typeof x==='number'&&isFinite(x)&&x>0,o={co:Object.keys(RENT_NOTES).includes(r.co)?r.co:'psa',v:{}};
  if(pos(r.raw))o.raw=money(r.raw);
  for(const [co,N] of Object.entries(RENT_NOTES)){
    const src=obj(r.v)&&obj(r.v[co])?r.v[co]:{},v={};
    for(const k of [...N.b,...N.s])if(pos(src[k]))v[k]=money(src[k]);
    if(Object.keys(v).length)o.v[co]=v;
  }
  return o.raw||Object.keys(o.v).length?o:null;
}
// produit scellé (brief scelle-pokemon-fr.md, 15 déc.) : id Cardmarket « cm:<nombre> », type parmi SEALED_TYPES,
// seulement les champs ci-dessous (ni version, ni état, ni gradation) ; tout autre champ est rejeté
const SEALED_TYPES=['display','etb','coffret','booster','tin','blister','deck','kit'];
const SEALED_KEYS=['uid','kind','cardId','lang','name','setId','setName','ptype','status','qty','buy','date','added','upd','notes','price','hist','alert','prio','ord','keptSince','myPrice'];
const isSealed=e=>e?.kind==='sealed';
const SEALED_LANGS=['fr','en','ja'];   // langue de l'exemplaire (15 déc.) : le prix reste celui de toutes les langues
function cleanEntry(e){
  if(!obj(e))return null;
  for(const k of BAD_KEYS)if(Object.prototype.hasOwnProperty.call(e,k))delete e[k];
  if(e.kind!=null&&e.kind!=='sealed')delete e.kind;
  if(isSealed(e)){
    for(const k of Object.keys(e))if(!SEALED_KEYS.includes(k))delete e[k];
    if(!/^cm:\d{1,9}$/.test(String(e.cardId??'')))return null;
    e.ptype=SEALED_TYPES.includes(e.ptype)?e.ptype:'coffret';e.lang=SEALED_LANGS.includes(e.lang)?e.lang:'fr';
  }
  for(const k of ['price','tcp','grade','alert'])if(e[k]!=null)e[k]=obj(e[k])?cleanDeep(e[k]):null;
  if(e.price){if(e.price.value!=null&&!(typeof e.price.value==='number'&&isFinite(e.price.value)&&e.price.value>=0))delete e.price.value;else if(e.price.value!=null)e.price.value=money(e.price.value)}
  if(e.alert){e.alert.price=money(e.alert.price);if(!['above','below'].includes(e.alert.dir))e.alert=null}
  if(e.manual!=null)e.manual=money(e.manual);
  // sous-note de centrage (14 déc.) : texte de 1 à 10, par demi-point ; sinon oubliée
  if(e.grade&&'cs' in e.grade){if(/^(10|[1-9](\.5)?)$/.test(String(e.grade.cs)))e.grade.cs=String(e.grade.cs);else delete e.grade.cs}
  if(e.gc!=null)e.gc=cleanGc(e.gc);
  if(e.rent!=null){e.rent=cleanRent(e.rent);if(!e.rent)delete e.rent}
  for(const k of ['date','added','keptSince','keepSince','nameEn'])if(e[k]!=null&&typeof e[k]!=='number')e[k]=String(e[k]).slice(0,k==='nameEn'?300:40);
  if(e.prio!=null)e.prio=!!e.prio;
  if(e.ord!=null&&!(Number.isInteger(e.ord)&&e.ord>=0&&e.ord<=9999))delete e.ord;   // rang dans le paquet de la fiche (8 déc.)
  if(e.mgTags!=null)e.mgTags=Array.isArray(e.mgTags)?e.mgTags.filter(x=>typeof x==='string').map(x=>x.slice(0,40)).slice(0,12):[];
  e.uid=/^[\w-]{1,64}$/.test(String(e.uid??''))?String(e.uid):uid();
  for(const k of ['cardId','setId','localId','variant','cond','image','official'])if(e[k]!=null)e[k]=safeId(e[k]);
  if(!e.cardId)return null;
  e.lang=['fr','en','ja'].includes(e.lang)?e.lang:'en';
  e.status=e.status==='wish'?'wish':'owned';
  e.qty=Math.min(9999,Math.max(1,parseInt(e.qty)||1));
  for(const k of ['name','setName'])if(e[k]==null)e[k]='';
  for(const k of ['name','setName','rarity','notes','artist'])if(e[k]!=null){if(typeof e[k]!=='string')e[k]=String(e[k]);if(e[k].length>(k==='notes'?2000:300))e[k]=e[k].slice(0,k==='notes'?2000:300)}
  e.hist=Array.isArray(e.hist)?e.hist.filter(x=>obj(x)&&typeof x.d==='string'&&typeof x.v==='number'&&isFinite(x.v)).slice(-800).map(x=>({d:x.d.slice(0,10),v:money(x.v)})):[];
  if(obj(e.myPrice)){e.myPrice={v:money(e.myPrice.v),est:money(e.myPrice.est),src:MY_SRCS.includes(e.myPrice.src)?e.myPrice.src:'other',d:String(e.myPrice.d??'').slice(0,10)}}else delete e.myPrice;
  if(e.buy!=null)e.buy=money(e.buy);
  return e;
}
// ordre du paquet des exemplaires (brief roue-pile-boucle.md) : rang choisi par l'utilisateur, sinon ordre d'ajout
const pileCmp=(a,b)=>(a.ord??1e9)-(b.ord??1e9)||(+a.added||0)-(+b.added||0);
const cleanList=l=>Array.isArray(l)?l.map(cleanEntry).filter(Boolean):[];
let collection = cleanList(LS.get('pf_collection',[]));   // quick copy (mirror); the real store is IndexedDB, see « collection storage » below
// value history (graph of the Value tab): one point a day; from a backup or another device, only well-formed points are kept
function cleanSnaps(l){
  if(!Array.isArray(l))return [];
  const out=l.filter(x=>obj(x)&&typeof x.d==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(x.d)).slice(-5000).map(x=>{const num=v=>{v=+v;return isFinite(v)&&v>=0&&v<=1e10?v:0};
    const s={d:x.d,value:num(x.value),cost:num(x.cost),count:Math.min(1e7,Math.max(0,parseInt(x.count)||0))};
    if(obj(x.g)){const g={};for(const [k,v] of Object.entries(x.g))if(['pk','mg','op'].includes(k)&&typeof v==='number'&&isFinite(v))g[k]=Math.min(1e10,Math.max(0,v));s.g=g}
    return s});
  return out.sort((a,b)=>a.d.localeCompare(b.d));
}
let snapshots = cleanSnaps(LS.get('pf_snapshots',[]));
const saveSettings=()=>LS.set('pf_settings',settings);
let deleted = LS.get('pf_deleted',{});
const saveCollection=()=>{persistColl();takeSnapshot();scheduleSync()};
const idx = {fr:null,en:null};       // card index per language
const loading = {fr:null,en:null};
const detailCache = {};

function t(k,vars){if(vars&&+vars.n===1){if(k.endsWith('s')&&I18N.fr[k.slice(0,-1)+'1'])k=k.slice(0,-1)+'1';else if(I18N.fr[k+'1'])k=k+'1'}let s=(I18N[settings.lang]||I18N.fr)[k]??I18N.fr[k]??k;if(vars){for(const[a,b]of Object.entries(vars))s=s.replaceAll('{'+a+'}',b);if(vars.n!=null&&s.includes('(s)')){const n=+vars.n,one=settings.lang==='fr'?n<2:n===1;s=s.replace(/\(s\)/g,one?'':'s')}}return s}   // « 1 carte », « 2 cartes » instead of « carte(s) »
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const norm=s=>String(s||'').normalize('NFKD').replace(/[̀-ͯ]/g,'').toLowerCase().replace(/[-_'’.,:]/g,' ').replace(/\s+/g,' ').trim();
const NF={},nf=(lang,cur)=>NF[lang+cur]||(NF[lang+cur]=new Intl.NumberFormat(lang==='fr'?'fr-FR':'en-GB',{style:'currency',currency:cur}));
const fmtEur=v=>settings.hidePrices?'':v==null||isNaN(v)?'—':nf(settings.lang,'EUR').format(v);
const fmtUsd=v=>settings.hidePrices?'':v==null||isNaN(v)?'—':new Intl.NumberFormat(settings.lang==='fr'?'fr-FR':'en-US',{style:'currency',currency:'USD'}).format(v);
const fmtPct=v=>settings.hidePrices||v==null||!isFinite(v)?'':(v>=0?'+':'')+v.toFixed(1).replace('.',settings.lang==='fr'?',':'.')+' %';
const fmtDate=d=>d?new Date(d).toLocaleDateString(settings.lang==='fr'?'fr-FR':'en-GB',{day:'numeric',month:'short',year:'numeric'}):'—';
// short date "24 nov." (year only when it is not this year); a 'YYYY-MM-DD' day is read at noon, local time
const fmtDay=x=>{const d=typeof x==='string'&&x.length===10?new Date(x+'T12:00'):new Date(x);
  return d.toLocaleDateString(settings.lang==='fr'?'fr-FR':'en-GB',{day:'numeric',month:'short',...(d.getFullYear()!==new Date().getFullYear()?{year:'numeric'}:{})})};
// "Prix du jour · 9 h 12" / "Prix d'hier" / "Prix du 27 nov." : last refresh that brought at least one price (pricesAt;
// lastRefresh for versions that did not record it). Not an amount: shown in Safe mode too. old = over 48 h or never.
function pricesAge(){
  if(!collection.some(e=>!e.manualCard))return null;   // only hand-made cards: no market price to date
  const ts=settings.pricesAt||settings.lastRefresh||0;
  if(!ts)return{txt:t('pa_never'),old:true};
  const d=new Date(ts),now=new Date(),loc=settings.lang==='fr'?'fr-FR':'en-GB';
  const day=x=>new Date(x.getFullYear(),x.getMonth(),x.getDate()).getTime(),diff=Math.round((day(now)-day(d))/864e5);
  const hm=settings.lang==='fr'?`${d.getHours()} h ${String(d.getMinutes()).padStart(2,'0')}`:
    d.toLocaleTimeString(loc,{hour:'2-digit',minute:'2-digit'});
  return{txt:diff<=0?t('pa_today',{h:hm}):diff===1?t('pa_yday'):t('pa_date',{d:fmtDay(ts)}),old:Date.now()-ts>48*3600e3};
}
// old prices: a touch refreshes them (a span with a button role inside the Collection summary, which is a link)
function pricesAgeTag(inLink){
  const a=pricesAge();if(!a)return'';
  if(!a.old)return`<span class="p-age">${a.txt}</span>`;
  const at=`class="p-age old" data-pa title="${esc(t('refresh'))}" aria-label="${esc(a.txt+' · '+t('refresh'))}"`;
  const tx=`${a.txt} <span aria-hidden="true">↻</span>`;
  return inLink?`<span ${at} role="button" tabindex="0">${tx}</span>`:`<button type="button" ${at}>${tx}</button>`;
}
function bindPricesAge(m){
  m.querySelectorAll('[data-pa]').forEach(b=>{const go=e=>{e.preventDefault();e.stopPropagation();refreshPrices()};
    b.onclick=go;b.onkeydown=e=>{if(e.key==='Enter'||e.key===' ')go(e)}});
}
const today=()=>new Date().toISOString().slice(0,10);
const img=(u,q='low')=>u?`${u}/${q}.webp`:'';
function uid(){return Math.random().toString(36).slice(2,10)+Date.now().toString(36)}   // hoisted: cleanEntry uses it while the stored collection is read, above

/* IndexedDB cache for big card index */
const idb = {
  db:null,
  open(){return this.db||(this.db=new Promise((res,rej)=>{const r=indexedDB.open('pokefolio',1);r.onupgradeneeded=()=>r.result.createObjectStore('kv');r.onsuccess=()=>res(r.result);r.onerror=()=>rej(r.error)}))},
  async get(k){try{const db=await this.open();return await new Promise(res=>{const q=db.transaction('kv').objectStore('kv').get(k);q.onsuccess=()=>res(q.result);q.onerror=()=>res(null)})}catch(e){return null}},
  async set(k,v){try{const db=await this.open();await new Promise(res=>{const tx=db.transaction('kv','readwrite');tx.objectStore('kv').put(v,k);tx.oncomplete=res;tx.onerror=res})}catch(e){}},
  // strict versions (errors are reported): used for the collection, where a silent failure is not acceptable
  async getS(k){const db=await this.open();return new Promise((res,rej)=>{const q=db.transaction('kv').objectStore('kv').get(k);q.onsuccess=()=>res(q.result);q.onerror=()=>rej(q.error)})},
  async setS(k,v){const db=await this.open();return new Promise((res,rej)=>{const tx=db.transaction('kv','readwrite');tx.objectStore('kv').put(v,k);tx.oncomplete=()=>res();tx.onerror=()=>rej(tx.error);tx.onabort=()=>rej(tx.error)})}
};

/* ============ collection storage ============
   The collection lives in IndexedDB (no 5 MB limit; localStorage held ~3 MB for 3 000 cards). A copy stays in localStorage while it is
   small enough (fast first read, safety net if we ever had to go back). 'pf_coll_ls' = {ts,len} of that copy: a copy written by
   someone else (older app version, restored by hand) is detected by its length and wins. Writes are grouped (150 ms) and flushed
   when the app goes to the background. If IndexedDB is unavailable or fails, the app stays on localStorage as before. */
const COLL_MIRROR_MAX=2e6;            // characters (localStorage counts 2 bytes each: ~4 MB)
let collTs=0,collIdb=!!window.indexedDB,collTimer=null,collDirty=false;
// markers in localStorage are a bonus: a full localStorage (big collection) must not make the app give up IndexedDB
const lsMark=(k,v)=>{try{localStorage.setItem(k,v)}catch(_){}};
function persistColl(now){if(collStuck){toast(t('coll_stuck_save'));return}collDirty=true;clearTimeout(collTimer);if(now)return persistCollNow();collTimer=setTimeout(persistCollNow,150)}
async function persistCollNow(){
  clearTimeout(collTimer);collTimer=null;if(!collDirty)return;collDirty=false;
  const ts=collTs=Math.max(Date.now(),collTs+1),data=collection;let mirror=false;
  try{const str=JSON.stringify(data);if(str.length<=COLL_MIRROR_MAX||!collIdb){localStorage.setItem('pf_collection',str);localStorage.setItem('pf_coll_ls',JSON.stringify({ts,len:str.length}));mirror=true}
      else{localStorage.removeItem('pf_collection');localStorage.removeItem('pf_coll_ls');localStorage.setItem('pf_coll_big','1')}
      if(mirror)localStorage.removeItem('pf_coll_big')}
  catch(e){if(collIdb)try{localStorage.removeItem('pf_collection');localStorage.removeItem('pf_coll_ls')}catch(_){}}   // without IndexedDB, keep the last copy that fit
  if(collIdb){try{await idb.setS('pf_collection',{ts,data});if(localStorage.getItem('pf_coll_idb')!=='1')lsMark('pf_coll_idb','1');return}catch(e){collIdb=false}}
  if(!mirror)toast('Storage error');
}
addEventListener('pagehide',()=>{if(collDirty)persistCollNow()});
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='hidden'&&collDirty)persistCollNow()});
async function loadCollStore(){
  if(!collIdb)return;
  try{
    const raw=localStorage.getItem('pf_collection'),meta=LS.get('pf_coll_ls',null);
    const rec=await idb.getS('pf_collection');
    const lsForeign=raw!==null&&(!meta||meta.len!==raw.length);          // written by an older version / by hand
    const lsNewer=raw!==null&&meta&&rec&&meta.ts>rec.ts;                   // IndexedDB write did not finish last time
    if(collTimedOut)return;   // too late: the session already runs on the local copy
    if(rec&&Array.isArray(rec.data)&&!lsForeign&&!lsNewer){if(rec.ts!==meta?.ts||raw===null)collection=cleanList(rec.data);collTs=rec.ts;lsMark('pf_coll_idb','1');return}
    if(raw===null&&!rec)return;                                            // nothing stored yet
    // first launch with IndexedDB (or the copy is newer): move the localStorage copy over, then read it back to check it
    const ts=collTs=Math.max(Date.now(),(rec?.ts||0)+1);
    await idb.setS('pf_collection',{ts,data:collection});
    const back=await idb.getS('pf_collection');
    if(!back||JSON.stringify(back.data)!==raw&&JSON.stringify(back.data)!==JSON.stringify(collection))throw new Error('verify');
    lsMark('pf_coll_ls',JSON.stringify({ts,len:(raw||'').length}));lsMark('pf_coll_idb','1');
    try{navigator.storage?.persist?.()}catch(_){}
  }catch(e){collIdb=false}
}
// The tabs are drawn at once and the pages show « loading » until the collection is read (a few ms; up to seconds for a huge
// collection on a slow phone). Some phones occasionally never answer an IndexedDB request: after 8 s the app goes on with
// the localStorage copy (written at every save) and ignores a late answer for this session. Without that copy, if the
// collection is known to live in IndexedDB, it is not shown as empty: a message asks to reopen the app and nothing is
// saved, so no data can be overwritten.
let collTimedOut=false,collStuck=false,collSettled=false;
const COLL_WAIT=8000;
const collReady=Promise.race([loadCollStore().finally(()=>{collSettled=true}),new Promise(r=>setTimeout(()=>{if(!collSettled){collTimedOut=true;collIdb=false;
  if(localStorage.getItem('pf_collection')===null&&(localStorage.getItem('pf_coll_big')==='1'||localStorage.getItem('pf_coll_idb')==='1')){collStuck=true;collection=[]}
  logErr('IndexedDB did not answer within '+COLL_WAIT/1000+' s'+(collStuck?' (no local copy: read-only)':' (local copy used)'),'collReady')}r()},COLL_WAIT))]);
// « already seen » flags (tour, news): also kept in IndexedDB, because a reload soon after showing them could read an older
// localStorage (the browser writes it to disk later) and show them twice. The highest value wins.
const SEEN_FLAGS=['pf_tour','pf_news','pf_scanhelp'];
const flagSet=(k,v)=>{LS.set(k,v);idb.set('flag_'+k,v)};
const flagsReady=collIdb?Promise.race([Promise.all(SEEN_FLAGS.map(async k=>{const v=await idb.get('flag_'+k);if(v!=null&&(+LS.get(k,0)||0)<+v)LS.set(k,v)})).catch(()=>{}),new Promise(r=>setTimeout(r,2500))]):Promise.resolve();

async function getJSON(url){const r=await fetch(url);if(!r.ok)throw new Error(r.status);return r.json()}

/* Japanese sets are shown with a French name: the French equivalent of the main international release when there is a clear one,
   otherwise « Extension japonaise », always followed by the Japanese set code (e.g. « 151 · SV2a »). */
const JA_SET_FR={SV1S:'Écarlate et Violet',SV1V:'Écarlate et Violet',SV2P:'Évolutions à Paldea',SV2D:'Évolutions à Paldea',SV3:'Flammes Obsidiennes',SV2A:'151',
  SV4K:'Faille Paradoxe',SV4M:'Faille Paradoxe',SV4A:'Destinées de Paldea',SV5K:'Forces Temporelles',SV5M:'Forces Temporelles',SV6:'Mascarade Crépusculaire',
  SV6A:'Fable Nébuleuse',SV7:'Couronne Stellaire',SV8:'Étincelles Déferlantes',SV8A:'Évolutions Prismatiques',SV9:'Aventures Ensemble',SV10:'Rivalités Destinées',
  SV11B:'Foudre Noire',SV11W:'Flamme Blanche',M1L:'Méga-Évolution',M1S:'Méga-Évolution'};
function setLabel(lang,id,name){
  if(lang!=='ja')return name;
  const fr=JA_SET_FR[String(id||'').toUpperCase()];
  // no clear French equivalent: the set's own (Japanese) name, more telling than a generic label repeated on every tile
  const own=/-P$/i.test(id)?'Promos':(name&&name!==id?name:'');
  return `${fr||own||(settings.lang==='en'?'Japanese set':'Extension japonaise')} · ${id}`;
}
// Japanese sets: the source's list is not in release order. Main sets follow their code (era, number, « a » = the subset that
// comes after): SM < S < SV < M. Promos, decks and special codes have no place in the chronology: kept after, in the source's order.
const JA_ERA={SM:1,S:2,SV:3,M:4};
function jaOrder(id,i){
  const m=/^(SV|SM|S|M)(\d+)([a-zA-Z]?)$/.exec(String(id||''));
  if(!m)return -100000+i;
  return JA_ERA[m[1]]*10000+(+m[2])*10+(/^a$/i.test(m[3])?5:0);
}
const idxSig=sets=>sets.length+':'+sets.reduce((a,x)=>a+(+x.cardCount?.total||0),0);
async function loadIndex(lang,force){
  if(idx[lang]&&!force)return idx[lang];
  if(loading[lang]&&!force)return loading[lang];
  loading[lang]=(async()=>{
    const cached=!force&&await idb.get('index_'+lang);
    if(cached&&cached.v===INDEX_VER&&Date.now()-cached.ts<INDEX_TTL){applySetNames(lang,cached);idx[lang]=cached;return cached}
    // mobile data: after a day, the small list of sets says whether anything was added (number of sets and of cards);
    // unchanged → the card list kept on the device is still good (the whole list, ~2 MB, is fetched again at most weekly)
    if(cached&&cached.v===INDEX_VER&&cached.sig&&Date.now()-(cached.full||cached.ts)<INDEX_MAX_AGE){
      try{const sets=await getJSON(`${API}/${lang}/sets`);if(idxSig(sets)===cached.sig){cached.ts=Date.now();idb.set('index_'+lang,cached);applySetNames(lang,cached);idx[lang]=cached;return cached}}catch(_){}
    }
    try{
      const [cards,sets,pocket,frSets]=await Promise.all([getJSON(`${API}/${lang}/cards`),getJSON(`${API}/${lang}/sets`),getJSON(`${API}/${lang}/series/tcgp`).catch(()=>({sets:[]})),lang==='en'?getJSON(`${API}/fr/sets`).catch(()=>[]):Promise.resolve([])]);
      const frName={};(frSets||[]).forEach(x=>{frName[x.id]=x.name});
      const excl=new Set((pocket.sets||[]).map(s=>s.id));
      const setMap={};sets.forEach((s,i)=>{if(!excl.has(s.id))setMap[s.id]={id:s.id,src:s.name,fr:frName[s.id],o:i,off:s.cardCount?.official,tot:s.cardCount?.total,sym:s.symbol||'',logo:s.logo||''}});
      const list=[];
      for(const c of cards){
        const sid=c.id.slice(0,c.id.length-String(c.localId).length-1);
        if(excl.has(sid)||!setMap[sid])continue;
        list.push({id:c.id,n:c.name,l:String(c.localId),s:sid,i:c.image||''});
      }
      const data={v:INDEX_VER,ts:Date.now(),full:Date.now(),sig:idxSig(sets),cards:list,sets:setMap};
      await idb.set('index_'+lang,data);applySetNames(lang,data);idx[lang]=data;return data;
    }catch(e){if(cached&&cached.v===INDEX_VER){applySetNames(lang,cached);idx[lang]=cached;return cached}loading[lang]=null;throw e}
  })();
  return loading[lang];
}
// Display names of sets: French for English and Japanese cards when the app is in French (the original name stays searchable)
function applySetNames(lang,data){
  // number of cards of a set when the source gives no count (promos): counted in the index
  const cnt={};for(const c of data.cards)cnt[c.s]=(cnt[c.s]||0)+1;
  for(const st of Object.values(data.sets)){
    if(st.oi==null)st.oi=st.o;
    if(lang==='ja')st.o=jaOrder(st.id,st.oi);
    st.cnt=cnt[st.id]||0;
    st.n=lang==='ja'?setLabel(lang,st.id,st.src):(lang==='en'&&settings.lang==='fr'&&st.fr)?st.fr:st.src;
    st.alt=st.n===st.src?'':st.src;
  }
  for(const c of data.cards)c.h=undefined;
}
const setNameFor=(lang,set)=>idx[lang]?.sets[set?.id]?.n||(lang==='ja'?setLabel(lang,set?.id,set?.name):set?.name)||'';
const SCRY='https://api.scryfall.com';
// Scryfall rate limits: /cards/search, /named, /random = 2 per second (500 ms); everything else 10 per second.
// Every Scryfall call goes through this queue, which spaces calls out and retries politely on 429 (Too Many Requests).
const scryLane={slow:{last:0,chain:Promise.resolve()},fast:{last:0,chain:Promise.resolve()}};   // two lanes: a price refresh never delays a search
function scryFetch(url,stale){
  const slow=/\/cards\/(search|named|random)/.test(url),L=scryLane[slow?'slow':'fast'];
  const run=async()=>{
    for(let i=0;;i++){
      if(stale&&stale())throw new Error('stale');   // superseded search still waiting in line: skip it
      const wait=L.last+(slow?550:110)-Date.now();if(wait>0)await new Promise(r=>setTimeout(r,wait));
      if(stale&&stale())throw new Error('stale');
      L.last=Date.now();
      const r=await fetch(url,{headers:{Accept:'application/json;q=0.9,*/*;q=0.8'}});
      if(r.status!==429||i>=2)return r;
      await new Promise(res=>setTimeout(res,(+r.headers.get('Retry-After')||1)*1000*(i+1)));
    }
  };
  const p=L.chain.then(run,run);L.chain=p.catch(()=>{});return p;
}
async function scryJSON(url){const r=await scryFetch(url);if(!r.ok)throw new Error(r.status);return r.json()}
const MG_SET_FR={fdn:'Fondations',dsk:'Duskmourn : la Maison de l’horreur',blb:'Bloomburrow',otj:'Les hors-la-loi de Croisetonnerre',mkm:'Meurtres au manoir Karlov',lci:'Les cavernes oubliées d’Ixalan',
  woe:'Les terres sauvages d’Eldraine',ltr:'Le Seigneur des Anneaux : chroniques de la Terre du Milieu',mom:'L’invasion des machines',one:'Tous phyrexians',bro:'La guerre fratricide',dmu:'Dominaria uni',
  snc:'Les rues de la Nouvelle-Capenna',neo:'Kamigawa : la dynastie néon',vow:'Innistrad : noce écarlate',mid:'Innistrad : chasse de minuit',stx:'Strixhaven : l’académie des mages',khm:'Kaldheim',
  znr:'La renaissance de Zendikar',m21:'Édition de base 2021',iko:'Ikoria : la terre des béhémoths',thb:'Theros par-delà la mort',eld:'Le trône d’Eldraine',m20:'Édition de base 2020',
  war:'La guerre des Étincelles',rna:'L’allégeance de Ravnica',grn:'Les guildes de Ravnica',m19:'Édition de base 2019',dom:'Dominaria',rix:'Les combattants d’Ixalan',xln:'Ixalan'};
function mgTags(c){
  const fe=c.frame_effects||[],pt=c.promo_types||[],T=[];
  if(pt.includes('serialized'))T.push('serial');
  if(c.border_color==='borderless')T.push('borderless');
  if(fe.includes('showcase'))T.push('showcase');
  if(fe.includes('extendedart'))T.push('extended');
  if(c.full_art&&!/basic/i.test(c.type_line||''))T.push('fullart');
  if(fe.includes('etched')||(c.finishes||[]).length===1&&c.finishes[0]==='etched')T.push('etched');
  if(pt.includes('prerelease'))T.push('prerelease');else if(pt.includes('promopack')||pt.includes('stamped')||c.promo)T.push('promo');
  return T.map(k=>t('mgv_'+k));
}
const mgSetName=(code,en)=>settings.lang==='fr'&&MG_SET_FR[code]||en;
const mgImg=(c,size)=>c.image_uris?.[size]||c.card_faces?.[0]?.image_uris?.[size]||'';
const MG_RAR={common:['Commune','Common'],uncommon:['Peu commune','Uncommon'],rare:['Rare','Rare'],mythic:['Mythique','Mythic rare'],special:['Spéciale','Special'],bonus:['Bonus','Bonus']};
function mgToDetail(c,pc){
  const p=pc.prices||{},f=c.finishes||[];
  const hasN=f.length?f.includes('nonfoil'):c.nonfoil!==false,hasF=f.length?(f.includes('foil')||f.includes('etched')):!!c.foil;
  const eur=+p.eur||null,eurF=+p.eur_foil||+p.eur_etched||null;
  return{id:'mg:'+c.id,localId:c.collector_number,name:c.printed_name||c.card_faces?.[0]?.printed_name||c.name,nameEn:c.name,image:mgImg(c,'normal'),
    rarity:(MG_RAR[c.rarity]||[c.rarity,c.rarity])[settings.lang==='fr'?0:1]+mgTags(c).map(x=>' · '+x).join(''),illustrator:c.artist||'',
    set:{id:c.set,name:mgSetName(c.set,c.set_name),cardCount:{official:null}},variants:{normal:hasN,foil:hasF},
    pricing:{cardmarket:{trend:hasN?eur:eurF,'trend-holo':eurF,updated:new Date().toISOString()},
      tcgplayer:{normal:+p.usd?{marketPrice:+p.usd}:null,holofoil:+(p.usd_foil||p.usd_etched)?{marketPrice:+(p.usd_foil||p.usd_etched)}:null}},
    mgcm:pc.purchase_uris?.cardmarket||c.purchase_uris?.cardmarket||''};
}
// Scryfall only prices the English printing: a French card takes the price of the same printing in English (same Cardmarket product)
async function mgDetail(lang,id){
  const c=await scryJSON(`${SCRY}/cards/${encodeURIComponent(id.slice(3))}`);
  let pc=c;
  if(!(+c.prices?.eur>0||+c.prices?.eur_foil>0)&&c.lang!=='en'){try{pc=await scryJSON(`${SCRY}/cards/${encodeURIComponent(c.set)}/${encodeURIComponent(c.collector_number)}`)}catch(err){if(err.message!=='404')throw err}}   // a network hiccup must not look like « no price »
  return mgToDetail(c,pc);
}
async function getDetail(lang,id){
  const k=lang+':'+id;
  if(detailCache[k])return detailCache[k];
  if(id.startsWith('mg:')){const d=await mgDetail(lang,id);detailCache[k]=d;return d}
  if(id.startsWith('op:')){const d=await opDetail(id);detailCache[k]=d;return d}
  const d=await getJSON(`${API}/${lang}/cards/${encodeURIComponent(id)}`);
  detailCache[k]=d;return d;
}

