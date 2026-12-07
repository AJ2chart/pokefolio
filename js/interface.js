'use strict';
/* ============ UI helpers ============ */
function toast(msg,action){
  document.querySelectorAll('.toast').forEach(x=>x.remove());
  const d=document.createElement('div');d.className='toast';d.textContent=msg;
  if(action){const b=document.createElement('button');b.className='toast-act';b.textContent=action.label;b.onclick=()=>{d.remove();action.fn()};d.appendChild(b)}
  document.body.appendChild(d);setTimeout(()=>d.remove(),action?5000:2600);
}
// Modals get their own history entry so the phone's back button / back gesture closes them
let modalHist=false,fwdDone=false,ignorePop=false,backPending=null,backInFlight=false,pushWanted=false;
// closing a modal and opening another one right away (scan → card sheet…) reuses the same history entry, and a « back » still
// in flight is awaited before pushing a new one — otherwise the next close went one step too far (back to another tab, or out of the app)
function histPush(){if(backInFlight){pushWanted=true;return}try{history.pushState({gvModal:1},'',location.href);modalHist=true}catch(_){}}
function closeModal(fromPop){
  if(typeof recovGuard==='function'&&recovGuard(fromPop))return;   // « new password » window of a reset link: asks first (compte.js)
  document.querySelector('.imgfs')?.remove();
  const root=document.getElementById('modalRoot');const had=!!root.innerHTML;
  root.innerHTML='';document.body.style.overflow='';
  // keyboard users get their place back (not on touch screens: focusing could pop the keyboard up)
  if(had&&modalOpener&&modalOpener.isConnected&&/^(BUTTON|A)$/.test(modalOpener.tagName)&&matchMedia('(pointer:fine)').matches)try{modalOpener.focus({preventScroll:true})}catch(_){}
  if(had)modalOpener=null;
  if(modalHist&&fromPop!==true){modalHist=false;if(had&&!backPending)backPending=setTimeout(()=>{backPending=null;ignorePop=true;backInFlight=true;backHash=location.hash;fwdDone=false;history.back()},0)}
  else if(fromPop===true)modalHist=false;
}
// Our own history.back() (modal closed by ✕ or code) must not be confused with a tab switch made at the same moment:
// - a hash change fires its own popstate with another hash than the one we are returning to → not ours: remember it, keep waiting,
//   and go there once our back has landed (Chrome may drop that entry when the back completes);
// - landing on a modal entry means that tab switch was pushed after it → step forward once so the switch wins.
// A modal entry left over from a reload is neutralised at start.
try{if(history.state&&history.state.gvModal)history.replaceState(null,'',location.href)}catch(_){}
let backHash='',userHash='';
window.addEventListener('popstate',()=>{if(ignorePop){if(!fwdDone){if(history.state&&history.state.gvModal){fwdDone=true;history.forward();return}if(location.hash!==backHash){userHash=location.hash;return}}fwdDone=false;ignorePop=false;backInFlight=false;if(userHash){const h=userHash;userHash='';if(location.hash!==h){location.hash=h;return}}if(pushWanted){pushWanted=false;if(document.getElementById('ov'))histPush()}return}if(modalHist)closeModal(true)});
let modalOpener=null;
function openModal(html,cls=''){
  const root=document.getElementById('modalRoot');
  // the « new password » window of a reset link stays on top: the other window is built aside, never shown (compte.js)
  if(typeof recovBlocks==='function'&&recovBlocks(cls)){const d=document.createElement('div');d.innerHTML=`<div class="modal ${cls}">${html}</div>`;return d.firstChild}
  if(!document.getElementById('ov'))modalOpener=document.activeElement;
  root.innerHTML=`<div class="ov" id="ov"><div class="modal ${cls}" role="dialog" aria-modal="true" tabindex="-1"><button class="iconbtn mclose" id="mclose" aria-label="${t('close')}">✕</button>${html}</div></div>`;
  {const md=root.querySelector('.modal'),h=md.querySelector('h1,h2,h3');if(h){h.id=h.id||'mtitle';md.setAttribute('aria-labelledby',h.id)}try{md.focus({preventScroll:true})}catch(_){}}
  document.body.style.overflow='hidden';
  if(backPending){clearTimeout(backPending);backPending=null;modalHist=true}else if(!modalHist&&!pushWanted)histPush();
  root.querySelector('#mclose').onclick=()=>closeModal();
  root.querySelector('#ov').addEventListener('mousedown',e=>{if(e.target.id==='ov')closeModal()});
  return root.querySelector('.modal');
}
function confirmBox(msg){return new Promise(res=>{
  const m=openModal(`<div class="mpad"><p style="margin:10px 30px 20px 0">${esc(msg)}</p><div style="display:flex;gap:8px;justify-content:flex-end"><button class="btn" id="cNo">${t('cancel')}</button><button class="btn primary" id="cYes">${t('confirm')}</button></div></div>`,'sm');
  m.querySelector('#cNo').onclick=()=>{closeModal();res(false)};
  m.querySelector('#cYes').onclick=()=>{closeModal();res(true)};
})}
document.addEventListener('keydown',e=>{if(e.key==='Escape')closeModal()});
/* images: TCGdex (card language) → TCGdex EN → Scrydex (EN scans, covers very recent sets) → text */
const SCRYDEX_SET={'30th':'me55','30th-c':'me55c'};
// sets whose numbering differs on Scrydex: explicit localId → number map, unknown cards get no fallback
const SCRYDEX_NUM={'30th-c':{'001':'4','002':'5','003':'11','004':'11g','005':'18','006':'19','007':'25','008':'33','009':'41','010':'43','011':'47','012':'50','013':'57','014':'58','015':'69','016':'85','017':'89','018':'94','019':'99','020':'100','021':'101','022':'106p','023':'106m','024':'106','025':'108','026':'114','027':'123','028':'138','029':'149','030':'203'}};
function scrydexId(setId,localId){
  if(!setId||!localId)return null;
  if(SCRYDEX_NUM[setId]){const n=SCRYDEX_NUM[setId][localId];return n?SCRYDEX_SET[setId]+'-'+n:null}
  let s=SCRYDEX_SET[setId];
  if(!s){const m=/^([a-z]+)0*(\d+)(\.5)?([a-z]*)$/i.exec(setId);s=m?m[1]+m[2]+(m[3]?(m[1]==='sm'?'5':'pt5'):'')+m[4]:setId}
  const l=/^\d+$/.test(localId)?String(parseInt(localId,10)):localId;
  return s+'-'+l;
}
function imgCandidates(base,setId,localId,q,lang=''){
  if(base&&base.startsWith('https://cards.scryfall.io/'))return[q==='high'?base.replace('/normal/','/large/'):base];
  if(base&&base.startsWith('https://optcgapi.com/'))return[base];
  if(lang==='ja'||(base&&base.includes('/ja/')))return base?[`${base}/${q==='high'?'high.webp':'low.webp'}`]:[];
  const out=[],ext=q==='high'?'high.webp':'low.webp';
  if(base){out.push(`${base}/${ext}`);if(base.includes('/fr/'))out.push(`${base.replace('/fr/','/en/')}/${ext}`)}
  const sid=scrydexId(setId,localId);if(sid)out.push(`https://images.scrydex.com/pokemon/${encodeURIComponent(sid)}/${q==='high'?'large':'medium'}`);
  return out;
}
const noImg=new Set(LS.get('pf_noimg',[]).filter(x=>typeof x==='string'));let noImgT=null;
const noImgSave=()=>{clearTimeout(noImgT);noImgT=setTimeout(()=>LS.set('pf_noimg',[...noImg].slice(-2000)),400)};
// picture source that worked, per card and size: tried first next time, so a card whose picture comes from a backup source
// does not show an empty box (failed first source) each time its screen is redrawn
const imgOk=new Map(Object.entries(LS.get('pf_imgok',{})).filter(([k,v])=>typeof v==='string'));let imgOkT=null;
const imgOkSave=()=>{clearTimeout(imgOkT);imgOkT=setTimeout(()=>LS.set('pf_imgok',Object.fromEntries([...imgOk].slice(-3000))),600)};
window.pfImgLoad=el=>{const w=el.naturalWidth,h=el.naturalHeight;if(el.src.includes('scrydex')&&((w===367&&h===511)||(w===640&&h===892)||(w===245&&h===341))){if(el.dataset.ok&&imgOk.delete(el.dataset.ok))imgOkSave();pfImgErr(el);return}if(el.dataset.k&&noImg.delete(el.dataset.k))noImgSave();
  if(el.dataset.ok&&imgOk.get(el.dataset.ok)!==el.src){imgOk.set(el.dataset.ok,el.src);imgOkSave()}};
window.pfImgErr=el=>{if(el.dataset.ok&&imgOk.get(el.dataset.ok)===el.src){imgOk.delete(el.dataset.ok);imgOkSave()}   // remembered source no longer works
  const c=(el.dataset.c||'').split('|').filter(Boolean);if(c.length){el.dataset.c=c.slice(1).join('|');el.src=c[0]}else{if(el.dataset.k&&!noImg.has(el.dataset.k)){noImg.add(el.dataset.k);noImgSave()}const d=document.createElement('div');d.className='noimg';d.textContent=el.alt;el.replaceWith(d)}};
function imgTag(base,setId,localId,alt,q='low',cls='',lang=''){
  let c=imgCandidates(base,setId,localId,q,lang);const k=lang&&setId&&localId?`${lang}|${setId}|${localId}`:'',ok=k?`${k}|${q}`:'';
  if(!c.length){if(k&&!noImg.has(k)){noImg.add(k);noImgSave()}return `<div class="noimg">${esc(alt)}</div>`}
  const good=ok&&imgOk.get(ok);if(good&&c.includes(good))c=[good,...c.filter(x=>x!==good)];   // only reorders our own sources
  return `<img ${cls?`class="${cls}"`:''} loading="lazy" src="${esc(c[0])}" data-c="${esc(c.slice(1).join('|'))}"${k?` data-k="${esc(k)}" data-ok="${esc(ok)}"`:''} alt="${esc(alt)}" data-err="pf">`;
}
const gradeStr=e=>e?.grade?.co?`${e.grade.co} ${e.grade.g}`:'';
// number as printed on the card, for marketplace searches: letter cards (Mew R/G/B → "R/RGB"),
// galleries (TG05 → "TG05/TG30", GG12 → "GG12/GG70": the total is the highest number of that prefix in the set)
function printedNum(setId,localId,off,lang){
  const l=String(localId||'');
  if(/^[RGB]$/.test(l))return l+'/RGB';
  const m=l.match(/^([A-Z]+)(\d+)$/);
  if(m){const cards=idx[lang]?.cards||idx.en?.cards||[];let max=0;
    for(const c of cards){if(c.s!==setId)continue;const k=String(c.l).match(/^([A-Z]+)(\d+)$/);if(k&&k[1]===m[1])max=Math.max(max,+k[2])}
    return max?`${l}/${m[1]}${String(max).padStart(m[2].length,'0')}`:l}
  return numLabel(l,off);
}
// reprints print the number of the ORIGINAL card (Classic Collection of the 30th anniversary: n° 014 of the app = Pikachu 58/102;
// Celebrations Classic Collection: « 4_A » at TCGdex = Charizard 4/102): sellers write that number and the edition's name
// (seen on real listings: « 30th Celebration … Classic Collection », « 30e Anniversaire », « Célébrations »).
// The original total is not known here, so only the number: eBay also finds « 58/102 » with « 58 ».
const REPRINT_KW={'30':{fr:'(30e,"30 ans",30eme,30ème,anniversaire)',en:'30th'},cel:{fr:'(célébrations,celebrations)',en:'celebrations'}};
function reprintNum(setId,num){
  const l=String(num||'').split('/')[0];
  if(setId==='30th-c'){const n=SCRYDEX_NUM['30th-c'][l];return n?String(parseInt(n,10)):''}
  if(/^cel25c/.test(setId||'')){const m=/^(\d+)_/.exec(l);return m?m[1]:''}
  return '';
}
function ebayUrl(name,num,setName,grade,lang,setId,sold=true,game='pk',id=''){
  const host=settings.lang==='fr'?'www.ebay.fr':'www.ebay.com';
  // a raw card is compared with raw cards (graded slabs sell at other prices), and obvious fakes are left out
  const X=[grade?'':'-psa -bgs -cgc -graded -gradée -gradé','-proxy -custom -orica -replica'].filter(Boolean).join(' ');
  if(game==='op'){const L={fr:'-english -anglais -eng -japanese -japonais -jap',en:'-japanese -japonais -jap -jpn -francais -français -french',ja:'japanese'}[lang]||'';
    const ver={par:'parallel',alt:'"alternate art"',manga:'manga',sp:'SP'}[opVerOfId(id)]??'-parallel -manga -"alt art" -alternate -sp -gold',nm=String(name||'').replace(/\./g,' ').replace(/\s+/g,' ').trim();
    return `https://${host}/sch/i.html?_nkw=${encodeURIComponent(['one piece',num,nm,ver,grade,L,X].filter(Boolean).join(' '))}${sold?'&LH_Sold=1&LH_Complete=1':'&_sop=15'}`}
  if(game==='mg'){const L={fr:'-english -anglais -anglaise -eng',en:'-francais -français -french -vf'}[lang]||'';
    return `https://${host}/sch/i.html?_nkw=${encodeURIComponent(['mtg',name,setName,grade,L,X].filter(Boolean).join(' '))}${sold?'&LH_Sold=1&LH_Complete=1':'&_sop=15'}`}
  // card language: exclude the OTHER languages (many sellers don't state the language of their own card); the number already pins the card, so the set name is left out
  const L={fr:'-english -anglais -anglaise -eng -japanese -japonais -japonaise -jap -jpn',en:'-francais -français -francaise -française -french -vf -japanese -japonais -japonaise -jap -jpn'}[lang];
  let ed='';const rn=reprintNum(setId,num);if(rn){num=rn;ed=REPRINT_KW[setId.startsWith('cel25c')?'cel':'30'][lang==='fr'?'fr':'en']}
  const q=lang==='ja'?['pokemon japanese',setId,num,grade,X].filter(Boolean).join(' '):[name,num,ed,grade,L,X].filter(Boolean).join(' ');
  // sold = completed sales (to value a card); otherwise live listings, cheapest first incl. shipping (to buy it)
  return `https://${host}/sch/i.html?_nkw=${encodeURIComponent(q)}&_sacat=183454${sold?'&LH_Sold=1&LH_Complete=1':'&_sop=15'}`;
}
function cmUrl(name,setName,game='pk',direct=''){
  if(game==='op')return `https://www.cardmarket.com/${settings.lang==='fr'?'fr':'en'}/OnePiece/Products/Search?searchString=${encodeURIComponent(name)}`;
  // a link given by the source is used only if it really goes to Cardmarket (a javascript: or foreign link would run or redirect)
  if(game==='mg')return (/^https:\/\/(www\.)?cardmarket\.com\//.test(direct)?direct:'')||`https://www.cardmarket.com/${settings.lang==='fr'?'fr':'en'}/Magic/Products/Search?searchString=${encodeURIComponent(name)}`;
  return `https://www.cardmarket.com/${settings.lang==='fr'?'fr':'en'}/Pokemon/Products/Search?searchString=${encodeURIComponent(name+(setName?' '+setName:''))}`;
}
const numLabel=(l,off)=>off&&/^\d+$/.test(l)?`${l}/${String(off).padStart(String(l).replace(/\D/g,'').length||1,'0')}`:l;

