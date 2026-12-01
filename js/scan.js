'use strict';
/* ============ scan (free OCR in the browser, Tesseract.js) ============ */
let ocrWorker=null,ocrLang=null;
let chartP=null;
function loadChart(){return window.Chart?Promise.resolve():chartP||(chartP=loadScript(LIBS.chart.src,LIBS.chart.sri).catch(e=>{chartP=null;throw e}))}
// libraries from CDNs: exact version + integrity hash (tools/sri.json, computed by a GitHub job): an altered file is refused
const LIBS={sb:{src:"https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.119.2/dist/umd/supabase.js",
    sri:"sha384-A97u3Qnt9GZHURO9YJZRe7VQgGUeFzcv6I1oIGnUTxQrCxnpQMwR0/G8F2zt9abZ"},
    ocr:{src:"https://cdn.jsdelivr.net/npm/tesseract.js@5.1.1/dist/tesseract.min.js",
    sri:"sha384-GJqSu7vueQ9qN0E9yLPb3Wtpd7OrgK8KmYzC8T1IysG1bcvxvIO4qtYR/D3A991F"},
    chart:{src:"https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js",
    sri:"sha384-bs/nf9FbdNouRbMiFcrcZfLXYPKiPaGVGplVbv7dLGECccEXDW+S3zjqSKR5ZEaD"}};
function loadScript(src,sri){return new Promise((res,rej)=>{const s=document.createElement('script');s.src=src;if(sri){s.integrity=sri;s.crossOrigin='anonymous'}s.onload=res;s.onerror=()=>rej(new Error('script'));document.head.appendChild(s)})}
async function getOcr(lang){
  if(!window.Tesseract)await loadScript(LIBS.ocr.src,LIBS.ocr.sri);
  const l=lang==='fr'?'fra':lang==='ja'?'jpn':'eng';
  if(ocrWorker&&ocrLang===l)return ocrWorker;
  if(ocrWorker){try{await ocrWorker.terminate()}catch(_){}}
  ocrWorker=await Tesseract.createWorker(l);ocrLang=l;return ocrWorker;
}
function fileToImage(file){return new Promise((res,rej)=>{const i=new Image();i.onload=()=>res(i);i.onerror=rej;i.src=URL.createObjectURL(file)})}
function cropCanvas(img,x0,x1,y0,y1,scale,filter='grayscale(1) contrast(1.7)'){
  const W=img.naturalWidth,H=img.naturalHeight,sw=(x1-x0)*W,sh=(y1-y0)*H,k=Math.min(scale,2400/sw);
  const c=document.createElement('canvas');c.width=Math.round(sw*k);c.height=Math.round(sh*k);
  const x=c.getContext('2d');x.filter=filter;x.drawImage(img,x0*W,y0*H,sw,sh,0,0,c.width,c.height);return c;
}
function parseNumber(texts){
  for(const tx of texts){const m=/(\d[\d ]{0,4}?)\s*\/\s*(\d{2,3})(?!\d)/.exec(tx);if(m){const a=m[1].replace(/\s/g,'');if(+a>0&&+m[2]>=10)return a+'/'+m[2]}}
  for(const tx of texts){const m=/\b(TG|GG|SV|RC)\s?(\d{1,3})\b/i.exec(tx);if(m)return(m[1]+m[2].padStart(2,'0')).toUpperCase()}
  return null;
}
function matchName(text,data){
  const tx=' '+norm(text)+' ';
  if(!data.names){const s=new Set();for(const c of data.cards){if(!c.k)c.k=norm(c.n);s.add(c.k)}data.names=[...s].filter(n=>n.length>=3).sort((a,b)=>b.length-a.length)}
  let best=null;
  for(const n of data.names){
    let i=tx.indexOf(' '+n+' ');if(i<0&&n.length>=6&&!n.includes(' '))i=tx.indexOf(n);
    if(i<0)continue;
    if(/(olution|olue|olves|from)\w*\s*(de|d)?\s*$/.test(tx.slice(Math.max(0,i-18),i)))continue; // skip "Évolution de : X"
    if(!best||n.length>best.n.length||(n.length===best.n.length&&i<best.i))best={n,i};
  }
  return best?.n||null;
}
/* ============ recognition by the picture: fingerprint of the photo vs fingerprints of every card (hashes/*.json, computed daily on GitHub) ============ */
let phashMod=null;const fpTables={};
// Mobile data: a table kept on the device is used for 24 h without asking anything; after that, the small hashes/status.json
// (a few hundred bytes) says whether it changed, and it is downloaded again only then (new cards: a few times a month).
let fpStat=null;
async function fpStatus(){
  if(fpStat&&Date.now()-fpStat.t<10*60e3)return fpStat.s;
  try{const r=await fetch('hashes/status.json?'+Math.floor(Date.now()/6e5),{cache:'no-cache'});if(!r.ok)throw 0;fpStat={t:Date.now(),s:await r.json()};return fpStat.s}catch(_){return null}
}
async function loadFp(key){
  if(fpTables[key])return fpTables[key];
  const c=await idb.get('fp_'+key).catch(()=>null);
  if(c&&Date.now()-c.ts<864e5){fpTables[key]=c.h;return c.h}
  if(c&&c.u){const st=await fpStatus(),u=st?.sets?.[key]?.updated;if(u&&u===c.u){idb.set('fp_'+key,{...c,ts:Date.now()});fpTables[key]=c.h;return c.h}}
  try{const r=await fetch(`hashes/${key}.json`,{cache:'no-cache'});if(!r.ok)throw new Error(r.status);const j=await r.json();if(!j||!j.h)throw new Error('empty');
    idb.set('fp_'+key,{ts:Date.now(),u:j.updated||'',h:j.h});fpTables[key]=j.h;return j.h}
  catch(_){if(c){fpTables[key]=c.h;return c.h}return null}
}
// best candidates [{id, s}] (s = 0…128, lower is closer), or null when the fingerprints are not available yet
async function recognize(img,game,lang){
  const key=game==='op'||game==='mg'?game:'pk-'+lang;
  const [mod,table]=await Promise.all([phashMod||(phashMod=import('./tools/phash.mjs')),loadFp(key)]);
  if(!table||!Object.keys(table).length)return null;
  const sc=Math.min(1,1400/Math.max(img.naturalWidth,img.naturalHeight)),w=Math.max(1,Math.round(img.naturalWidth*sc)),hh=Math.max(1,Math.round(img.naturalHeight*sc));
  const cv=document.createElement('canvas');cv.width=w;cv.height=hh;const x=cv.getContext('2d',{willReadFrequently:true});x.drawImage(img,0,0,w,hh);
  const g=mod.toGray(x.getImageData(0,0,w,hh).data,w,hh);
  return mod.bestMatches(mod.photoFingerprints(g,w,hh,game),table,6).filter(m=>m.s<=46);
}
const REC_SURE=26;   // a match this close, well ahead of the next one, is the card
const recSure=r=>r&&r.length&&r[0].s<=REC_SURE&&(!r[1]||r[1].s-r[0].s>=8);
// candidates under the scan result: tap the right card to open it
function showRec(box,rec,info,onPick){
  if(!rec||!rec.length)return false;
  const items=rec.map(r=>({...r,...(info(r.id)||{})})).filter(x=>x.n);
  if(!items.length)return false;
  box.insertAdjacentHTML('beforeend',`<div class="rec"><b>${t('scan_rec_t')}</b><p class="muted small">${t('scan_rec_d')}</p><div class="rec-grid">${
      items.map(x=>`<button type="button" class="rec-c" data-rec="${esc(x.id)}">${imgTag(x.i,x.st,x.l,x.n,'low','',x.lang)}<span class="rec-n">${
      esc(x.n)}</span><small>${esc(x.sn||'')}${x.l?' · '+esc(x.l):''}</small>${x.s==null?'':`<em class="rec-s ${x.s<=REC_SURE?'hi':''}">${
      t(x.s<=REC_SURE?'scan_rec_hi':x.s<=36?'scan_rec_mid':'scan_rec_lo')}</em>`}</button>`).join('')}</div></div>`);
  box.querySelectorAll('[data-rec]').forEach(b=>b.onclick=()=>onPick(b.dataset.rec));
  return true;
}
// failed scan: no raw text from the reader (often meaningless with a poor photo), but the tips and a new photo in one touch
// the 4 photo tips in pictures: ✓ good light, ✓ flat and filling the frame, ✓ plain background, ✗ shiny sleeve
function scanTipsHtml(){
  return `<ul class="stips">${[['light',1],['flat',1],['bg',1],['sleeve',0]].map(([k,ok])=>`<li class="stip">${SCAN_TIPS[k]}${''
    }<span class="stip-b ${ok?'ok':'ko'}" aria-hidden="true">${ok?'✓':'✗'}</span><span class="stip-t">${t('scan_h_'+k)}</span></li>`).join('')}</ul>`;
}
// first scan ever: the tips are shown once before the camera opens (« déjà vu » flag pf_scanhelp, set as soon as they are shown)
function scanFirstHelp(input,tipsKey){
  if(!input)return;
  input.addEventListener('click',ev=>{
    if(+LS.get('pf_scanhelp',0))return;
    ev.preventDefault();flagSet('pf_scanhelp',1);
    const m=openModal(`<div class="mpad"><h2 class="stip-h">📷 ${t('scan_h_title')}</h2><p class="small">${t(tipsKey)}</p>${scanTipsHtml()}
      <button class="btn primary" type="button" data-scango>📷 ${t('scan_h_go')}</button></div>`,'sm');
    m.querySelector('[data-scango]').onclick=()=>{closeModal();input.click()};
  });
}
function scanHelp(outEl,tipsKey,inputId){
  outEl.insertAdjacentHTML('beforeend',`${tipsKey?`<p>${t(tipsKey)}</p>${scanTipsHtml()}`:''}${''
    }<button class="btn primary" type="button" data-rescan>📷 ${t('scan_again')}</button>`);
  outEl.querySelector('[data-rescan]').onclick=()=>{closeModal();document.getElementById(inputId)?.click()};
}
async function scanCard(file,data,lang,apply){
  const m=openModal(`<div class="mpad"><h2 style="margin:0 40px 12px 0">📷 ${t('scan_title')}</h2>
    <div style="display:flex;gap:16px;flex-wrap:wrap;align-items:flex-start"><img id="scanPrev" alt="" style="width:150px;border-radius:10px;background:var(--card2)">
    <div style="flex:1;min-width:180px"><p id="scanStatus"><span class="spin"></span> ${t('scan_loading')}</p><div id="scanOut" class="small"></div></div></div></div>`,'sm');
  const st=m.querySelector('#scanStatus'),outEl=m.querySelector('#scanOut');
  let img;try{img=await fileToImage(file);m.querySelector('#scanPrev').src=img.src}catch(e){st.textContent=t('import_bad');return}
  const rec=recognize(img,'pk',lang).catch(()=>null);
  const pkInfo=id=>{const c=data.cards.find(x=>x.id===id);return c&&{n:c.n,i:c.i,l:c.l,st:c.s,sn:data.sets[c.s]?.n||c.s,lang}};
  const pick=id=>{closeModal();openCard(lang,id)};
  try{
    const w=await getOcr(lang);
    st.innerHTML=`<span class="spin"></span> ${t('scan_reading')}`;
    await w.setParameters({tessedit_char_whitelist:''});
    const top=(await w.recognize(cropCanvas(img,0,1,0,0.14,1.5))).data.text;
    await w.setParameters({tessedit_char_whitelist:'0123456789/ABCDEFGHIJKLMNOPQRSTUVWXYZ '});
    const b1=(await w.recognize(cropCanvas(img,0,0.55,0.91,1,4))).data.text;
    const b2=(await w.recognize(cropCanvas(img,0.45,1,0.91,1,4))).data.text;
    let num=parseNumber([b1,b2]),extra='';
    if(!num){ // full-art cards: text sits on the artwork, retry with inverted / harder contrast
      st.innerHTML=`<span class="spin"></span> ${t('scan_retry')}`;
      for(const flt of['grayscale(1) invert(1) contrast(2.2)','grayscale(1) contrast(3) brightness(1.2)','grayscale(1) invert(1) contrast(3.5) brightness(0.9)']){
        for(const[x0,x1]of[[0,0.55],[0.45,1]]){const tx=(await w.recognize(cropCanvas(img,x0,x1,0.9,1,4,flt))).data.text;extra+=' '+tx;num=parseNumber([tx]);if(num)break}
        if(num)break;
      }
    }
    await w.setParameters({tessedit_char_whitelist:''});
    const name=matchName(top,data);
    const tries=[[name,num].filter(Boolean).join(' '),num,name].filter(Boolean);
    let q=null,found=[];
    for(const tq of tries){const r=findCards(data,tq,'');if(r.length){q=tq;found=r;break}}
    const r=await rec;
    if(!q){
      if(recSure(r)){pick(r[0].id);return}
      st.innerHTML=`<b>${t(r&&r.length?'scan_rec_only':'scan_fail')}</b>`;
      outEl.innerHTML='';
      scanHelp(outEl,showRec(outEl,r,pkInfo,pick)?null:'scan_tips','scanInput');
      return;
    }
    // several cards share the number / name: the picture decides when it clearly points to one of them
    const inFound=r&&r.find(x=>found.some(f=>f.c.id===x.id));
    if(found.length>1&&inFound&&inFound.s<=36){closeModal();apply(q);openCard(lang,inFound.id);return}
    closeModal();apply(q);
    if(found.length===1)openCard(lang,found[0].c.id);
    else toast(t('scan_found',{q,n:found.length}));
  }catch(e){
    const r=await rec;   // text reading unavailable (offline engine…): the picture alone can still find the card
    if(recSure(r)){pick(r[0].id);return}
    st.innerHTML=`<b>${t(r&&r.length?'scan_rec_only':'scan_fail')}</b>`;
    if(!showRec(outEl,r,pkInfo,pick))outEl.textContent=t('err_net');
  }
}
function runSearch(data,res,lang){
  const raw=search.q.trim();
  if(!raw&&!search.set){renderAddHome(data,res,lang);return}
  let out=findCards(data,raw,search.set);
  // a name typed in another language (« Dracaufeu » while browsing English or Japanese cards) is matched through the Pokédex number.
  // Matches that only come from the set name (e.g. a promo box named after the Pokémon) rank last, and are dropped when real cards are found.
  const words=norm(raw).split(' ').filter(w=>w&&!/\d/.test(w));
  for(const o of out)if(words.length&&!words.every(w=>(o.c.k||'').includes(w)))o.score=-1;
  const nameHits=out.filter(o=>o.score>=0).length;
  const rank=list=>settings.searchSort&&settings.searchSort!=='relevance'?list:list.sort((x,y)=>y.score-x.score||(y.st?.o??-1)-(x.st?.o??-1)||(parseInt(x.c.l)||0)-(parseInt(y.c.l)||0));
  if(words.join('').length>=3&&/[a-z]/i.test(raw)&&(lang==='ja'||nameHits<3)){ // few or no cards by that name in this language: look the name up in the other ones
    const req=++jaReq;
    if(!nameHits)res.innerHTML=`<div class="empty"><span class="spin"></span> ${t('ja_searching')}</div>`;
    crossLangIds(lang,raw).then(ids=>{
      if(req!==jaReq||view!=='add'||settings.cardLang!==lang)return;
      if(ids&&ids.size){
        const rest=norm(raw).split(' ').filter(w=>/\d/.test(w)).join(' ');
        const extra=findCards(data,rest,search.set).filter(o=>ids.has(o.c.id));
        if(extra.length){
          out=out.filter(o=>o.score>=0);
          const seen=new Set(out.map(o=>o.c.id));extra.forEach(o=>{if(!seen.has(o.c.id)){o.score=2.5;out.push(o)}});
        }
      }
      renderResults(finishResults(rank(out)),data,res,lang);
    });
    if(!nameHits)return;
  }
  renderResults(finishResults(rank(out)),data,res,lang);
}
let jaReq=0;const dexCache={};
async function crossLangIds(target,q){
  const key=target+'|'+norm(q);if(key in dexCache)return dexCache[key];
  const sources=target==='ja'?(settings.lang==='en'?['en','fr']:['fr','en']):[target==='fr'?'en':'fr'];
  const phrase=norm(q).split(' ').filter(w=>!/\d/.test(w)).join(' ');let ids=null;
  for(const srcLang of sources){
    try{
      const src=await loadIndex(srcLang);
      let cand=src.cards.filter(c=>(c.k||(c.k=norm(c.n)))===phrase);
      if(!cand.length)cand=src.cards.filter(c=>c.k.startsWith(phrase));
      for(const c of cand.slice(0,3)){
        const d=await getDetail(srcLang,c.id).catch(()=>null);
        const dex=d?.dexId?.[0];if(!dex)continue;
        // the answer is only trusted when it is really about one Pokémon: not the whole card list
        // (an ignored filter returns the whole card list, which used to flood the results)
        const ok=r=>Array.isArray(r)&&r.length>0&&r.length<=1500&&!(idx[target]&&r.length>idx[target].cards.length*0.25); // size only: Japanese names have no spaces to compare
        let r=null;
        for(const u of[`${API}/${target}/dex-ids/${dex}`,`${API}/${target}/dexIds/${dex}`,`${API}/${target}/cards?dexId=eq:${dex}`,`${API}/${target}/cards?dexId=${dex}`]){
          let j=await getJSON(u).catch(()=>null);if(j&&!Array.isArray(j)&&Array.isArray(j.cards))j=j.cards;
          if(ok(j)){r=j;break}
        }
        if(r){ids=new Set(r.map(x=>x.id));break}
      }
    }catch(_){}
    if(ids)break;
  }
  dexCache[key]=ids;return ids;
}
function finishResults(out){
  if(settings.secretOnly)out=out.filter(o=>isSecret(o.c,o.st));
  const mode=settings.searchSort||'relevance';
  if(mode!=='relevance'){
    const so=o=>o.st?.o??-1;
    out.sort(mode==='num_desc'?(a,b)=>so(b)-so(a)||numKey(b.c.l)-numKey(a.c.l)
      :mode==='num_asc'?(a,b)=>so(b)-so(a)||numKey(a.c.l)-numKey(b.c.l)
      :mode==='newest'?(a,b)=>so(b)-so(a)||numKey(a.c.l)-numKey(b.c.l)
      :(a,b)=>so(a)-so(b)||numKey(a.c.l)-numKey(b.c.l));
  }
  return out;
}
// card number as a sortable value: plain numbers first, then lettered specials (TG05, GG10, SV049…) after the main numbering
const numKey=l=>{const s=String(l||'');if(/^\d+$/.test(s))return parseInt(s,10);const n=parseInt(s.replace(/\D/g,''),10)||0;return 10000+n};
// "secret" = beyond the set's official count (illustration rares, special illustration rares, gold…) or a lettered gallery/special number
// promo sets (svp, swshp, smp, mep…) use lettered numbers for ordinary promos: never "secret"
const isPromoSet=id=>/^[a-z0-9.]*p$/i.test(id||'');
const isSecret=(c,st)=>{if(/^(mg|op):/.test(String(c.id||'')))return false;const s=String(c.l||'');if(/^\d+$/.test(s))return !!st?.off&&parseInt(s,10)>st.off;return !isPromoSet(c.s)};
const isReprintSet=s=>s==='30th-c'||/^cel25c/.test(s||'');
function findCards(data,raw,setFilter){
  const tokens=norm(raw).split(' ').filter(Boolean);
  const words=tokens.filter(x=>!/^\d+\/\d+$/.test(x)&&!/^\d+$/.test(x));
  const nums=tokens.filter(x=>/^\d+$/.test(x));
  const fracs=tokens.filter(x=>/^\d+\/\d+$/.test(x)).map(x=>x.split('/').map(Number));
  const phrase=words.join(' ');
  const out=[];
  for(const c of data.cards){
    if(setFilter&&c.s!==setFilter)continue;
    const st=data.sets[c.s];
    if(!c.k)c.k=norm(c.n);
    if(!c.h)c.h=c.k+' '+norm(st?.n)+' '+norm(st?.alt)+' '+norm(c.s)+' '+norm(c.l);
    if(words.length&&!words.every(w=>c.h.includes(w)))continue;
    const ln=parseInt(c.l,10);
    if(nums.length&&!nums.every(n=>ln===+n||c.h.split(' ').includes(n)))continue;
    if(fracs.length&&!fracs.every(([a,b])=>ln===a&&(st?.off===b||st?.tot===b)))continue;
    let score=0;
    if(phrase){if(c.k===phrase)score=3;else if(c.k.startsWith(phrase))score=2;else if(c.k.includes(phrase))score=1}
    out.push({c,st,score});
  }
  // Classic Collection reprints print the ORIGINAL card number (e.g. 58/102): add same-name reprints to number searches
  if(fracs.length&&!setFilter&&out.length){
    const best=new Map();for(const o of out)best.set(o.c.k,Math.max(best.get(o.c.k)||0,o.score));
    const have=new Set(out.map(o=>o.c.id));
    for(const c of data.cards){
      if(!isReprintSet(c.s)||have.has(c.id))continue;
      if(!c.k)c.k=norm(c.n);
      if(best.has(c.k))out.push({c,st:data.sets[c.s],score:best.get(c.k)});
    }
  }
  out.sort((a,b)=>b.score-a.score||(b.st?.o??-1)-(a.st?.o??-1)||(parseInt(a.c.l)||0)-(parseInt(b.c.l)||0));
  return out;
}
const PAGE=60;let moreObs=null;
function resultTile({c,st},lang){return `
    <div class="tile" data-id="${esc(c.id)}">
      ${(()=>{const n=ownedCount(c.id,lang);return n?`<span class="badge" title="${esc(t('owned_n',{n}))}">${n}</span>`:''})()}
      <button class="wbtn ${inWishlist(c.id,lang)?'on':''}" data-wish="${esc(c.id)}" aria-label="${esc(t('quick_wish'))}" title="${esc(t('quick_wish'))}">${HEART}</button>
      <div class="img">${imgTag(c.i,c.s,c.l,c.n,'low','',lang)}<button class="qadd" data-qadd="${esc(c.id)}" aria-label="${
          esc(t('qa_title'))}" title="${
          esc(t('qa_title'))}"><svg class="qa-plus" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><path d="M12 6v12M6 12h12"/></svg><svg class="qa-ok" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 12.5l4 4 8-9"/></svg></button></div>
      <div class="nm" title="${esc(c.n)}">${esc(c.n)}</div>
      <div class="meta">${esc(st?.n||c.s)} · ${esc(numLabel(c.l,st?.off))}</div>
      ${c.tag?`<div class="meta mg-tag" title="${esc(c.tag)}">✦ ${esc(c.tag)}</div>`:isReprintSet(c.s)?`<div class="meta" style="color:var(--accent-ink)" title="${t('reprint')}">♻ ${t('reprint_short')}</div>`:isSecret(c,st)?`<div class="meta" style="color:var(--accent-ink)" title="${esc(t('secret_hint'))}">★ ${t('secret')}</div>`:''}
    </div>`}
function bindTiles(root,lang){
  root.querySelectorAll('[data-id]:not([data-b])').forEach(el=>{el.dataset.b=1;el.onclick=()=>openCard(lang,el.dataset.id)});
  root.querySelectorAll('[data-wish]:not([data-b])').forEach(b=>{b.dataset.b=1;b.onclick=ev=>{ev.stopPropagation();quickWish(lang,b.dataset.wish,b)}});
  root.querySelectorAll('[data-qadd]:not([data-b])').forEach(b=>{b.dataset.b=1;b.onclick=ev=>{ev.stopPropagation();quickAdd(lang,b.dataset.qadd,b)}});
}
function renderResults(out,data,res,lang){
  if(moreObs){moreObs.disconnect();moreObs=null}
  if(!out.length){renderNoResults(res,lang);return}
  let n=Math.min(out.length,search.page*PAGE);
  res.innerHTML=`<p class="muted small">${t('results',{n:out.length})}</p><div class="grid" id="sgrid">${out.slice(0,n).map(o=>resultTile(o,lang)).join('')}</div><div id="more" class="more-sentinel">${out.length>n?'<span class="spin"></span>':''}</div>`;
  const grid=res.querySelector('#sgrid'),sent=res.querySelector('#more');
  bindTiles(grid,lang);
  if(out.length<=n)return;
  // infinite scroll: the next 60 cards are appended as the end of the list comes into view
  const main=document.getElementById('main');const sc=/(auto|scroll)/.test(getComputedStyle(main).overflowY)?main:null;
  moreObs=new IntersectionObserver(es=>{
    if(!es.some(e=>e.isIntersecting))return;
    const next=out.slice(n,n+PAGE);n+=next.length;search.page=Math.ceil(n/PAGE);
    grid.insertAdjacentHTML('beforeend',next.map(o=>resultTile(o,lang)).join(''));bindTiles(grid,lang);
    if(n>=out.length){sent.innerHTML='';moreObs.disconnect();moreObs=null}
  },{root:sc,rootMargin:'0px 0px 800px 0px'});
  moreObs.observe(sent);
}
// search not started yet: latest sets as shortcuts + the cards opened recently, instead of an empty box
function renderAddHome(data,res,lang){
  if(moreObs){moreObs.disconnect();moreObs=null}
  const sets=Object.values(data.sets).sort((a,b)=>b.o-a.o).slice(0,8);
  const byId=new Map();const rec=LS.get('pf_recent',[]).filter(x=>obj(x)&&x.l===lang&&typeof x.id==='string');
  if(rec.length){const want=new Set(rec.map(x=>x.id));for(const c of data.cards)if(want.has(c.id))byId.set(c.id,c)}
  const recent=rec.map(x=>byId.get(x.id)).filter(Boolean).slice(0,12);
  res.innerHTML=`<p class="muted small" style="margin:2px 0 14px">${lang==='ja'?`${t('ja_hint')} ${t('ja_note')}`:t('type_to_search')}</p>
    ${sets.length?`<h3 class="ah-t">${t('ah_sets')}</h3>`:''}
    <div class="ah-sets">${sets.map(st=>`<button class="ah-set" data-set="${esc(st.id)}">${st.logo?`<span class="ah-logo"><img src="${esc(st.logo)}.webp" alt="" loading="lazy" data-err="rmp"></span>`:''}${st.sym?`<img class="ah-sym" src="${esc(st.sym)}.webp" alt="" loading="lazy" data-err="rm">`:''}<span>${esc(st.n)}</span>${(st.tot||st.off||st.cnt)?`<small class="muted">${st.tot||st.off||st.cnt} ${t('ah_cards')}</small>`:''}</button>`).join('')}</div>
    ${recent.length?`<h3 class="ah-t">${t('ah_recent')} <button class="linkbtn" id="ahClear">${t('ah_clear')}</button></h3><div class="grid">${recent.map(c=>resultTile({c,st:data.sets[c.s]},lang)).join('')}</div>`:''}`;
  bindTiles(res,lang);
  res.querySelectorAll('[data-set]').forEach(b=>b.onclick=()=>{search.set=b.dataset.set;search.parked='';search.page=1;render()});
  const cl=res.querySelector('#ahClear');if(cl)cl.onclick=()=>{LS.set('pf_recent',[]);renderAddHome(data,res,lang)};
}
// nothing found: offer to drop the filters or to look in the other card languages (with the count when that index is already loaded)
function renderNoResults(res,lang){
  const raw=search.q.trim();const filt=!!(search.set||settings.secretOnly);
  const others=['fr','en','ja'].filter(l=>l!==lang).map(l=>{let k=null;if(idx[l]&&raw){try{k=findCards(idx[l],raw,'').length}catch(_){}}return{l,k}}).filter(o=>o.k!==0);
  // searching inside a set: say in which other sets of this language the card exists (e.g. « Collection Classique 30ᵉ » vs « 30ᵉ anniversaire »)
  let inSets=[];
  if(raw&&search.set&&idx[lang]){try{const g=new Map();for(const o of findCards(idx[lang],raw,''))g.set(o.c.s,(g.get(o.c.s)||0)+1);inSets=[...g.entries()].map(([id,n])=>({id,n,st:idx[lang].sets[id]})).filter(x=>x.st).sort((a,b)=>(b.st.o??0)-(a.st.o??0)).slice(0,4)}catch(_){}}
  res.innerHTML=`<div class="empty"><p style="margin:0 0 12px">${t('no_results')}</p>
    ${inSets.length?`<p class="muted small" style="margin:0 0 8px">${t('nr_in_sets',{q:esc(raw)})}</p><div class="nr-acts" style="margin-bottom:10px">${inSets.map(x=>`<button class="btn" data-nrs="${esc(x.id)}">${esc(x.st.n)} <span class="muted">(${x.n})</span></button>`).join('')}</div>`:''}
    <div class="nr-acts">
    ${filt?`<button class="btn" id="nrClear">${t('nr_clear')}</button>`:''}
    ${raw?others.map(o=>`<button class="btn" data-nrl="${o.l}">${t('nr_in',{f:FLAGS[o.l],l:t('lang_'+o.l)})}${o.k?` <span class="muted">(${o.k})</span>`:''}</button>`).join(''):''}
  </div><p class="muted small" style="margin:16px 0 0">${t('man_hint')} <button class="linkbtn" id="nrManual">${t('man_hint_link')}</button></p></div>`;
  res.querySelector('#nrManual').onclick=()=>openManualForm({q:raw,lang});
  const c=res.querySelector('#nrClear');if(c)c.onclick=()=>{search.set='';search.parked='';settings.secretOnly=false;saveSettings();search.page=1;render()};
  res.querySelectorAll('[data-nrl]').forEach(b=>b.onclick=()=>{settings.cardLang=b.dataset.nrl;saveSettings();search.page=1;render()});
  res.querySelectorAll('[data-nrs]').forEach(b=>b.onclick=()=>{search.set=b.dataset.nrs;search.parked='';search.page=1;render()});
}

const BELL='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9a6 6 0 0 1 12 0c0 6 2.5 7.5 2.5 7.5h-17S6 15 6 9z"/><path d="M10 20a2 2 0 0 0 4 0"/></svg>';
// quick price-alert setup from the wishlist bell
function openAlertSheet(id){
  const e=collection.find(x=>x.uid===id);if(!e)return;
  const v=entryValue(e);const a=e.alert||{dir:'below',price:v!=null?Math.max(0.01,Math.floor(v*0.9*100)/100):''};
  const m=openModal(`<div class="mpad"><h2 style="margin:0 40px 4px 0">🔔 ${t('alert_cfg')}</h2>
    <p class="muted small" style="margin:0 40px 12px 0">${esc(e.name)} · ${esc(e.setName)} · <span class="money">${t('unit_value')} : <b>${fmtEur(v)}</b></span></p>
    <form class="form" id="alForm" style="grid-template-columns:1fr">
      <div class="seg" style="display:flex">${['below','above'].map(d=>`<button type="button" data-dir="${d}" class="${a.dir===d?'on':''}" style="flex:1;justify-content:center">${t(d==='below'?'al_below':'al_above')}</button>`).join('')}</div>
      <label>${t('alert_price')}<input max="10000000" type="number" name="price" min="0" step="0.01" inputmode="decimal" value="${a.price||''}"></label>
      <p class="small muted" style="margin:0">${t('alert_hint')}</p>
      <div style="display:flex;gap:8px;justify-content:space-between;flex-wrap:wrap">
        ${e.alert?`<button type="button" class="btn danger" id="alOff">${t('al_off')}</button>`:'<span></span>'}
        <button type="submit" class="btn primary">${t(e.alert?'save':'al_on')}</button>
      </div>
    </form></div>`,'sm');
  let dir=a.dir;
  m.querySelectorAll('[data-dir]').forEach(b=>b.onclick=()=>{dir=b.dataset.dir;m.querySelectorAll('[data-dir]').forEach(x=>x.classList.toggle('on',x===b))});
  const f=m.querySelector('#alForm');
  f.onsubmit=ev=>{ev.preventDefault();const p=parseFloat(String(f.price.value).replace(',','.'));if(!(p>0)){f.price.focus();return}
    const same=e.alert&&e.alert.dir===dir&&e.alert.price===p;
    e.alert={dir,price:p,hit:same?e.alert.hit:null};e.upd=Date.now();saveCollection();closeModal();
    const hits=checkAlerts(false);toast(hits.length?'🔔 '+t('alert_toast',{n:hits.length}):t('al_saved'));render()};
  const off=m.querySelector('#alOff');if(off)off.onclick=()=>{e.alert=null;e.upd=Date.now();saveCollection();closeModal();toast(t('al_removed'));render()};
}
const XICON='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><path d="M7 7l10 10M17 7L7 17"/></svg>';
const HEART='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/></svg>';
const ownedCount=(id,lang)=>collection.reduce((n,x)=>x.cardId===id&&x.lang===lang&&x.status!=='wish'?n+(x.qty||1):n,0);
const inWishlist=(id,lang)=>collection.some(x=>x.cardId===id&&x.lang===lang&&x.status==='wish');
function entryFromDetail(d,lang,o={}){
  const variants=VARIANTS.filter(v=>d.variants?.[v]);const variant=o.variant||variants[0]||'normal';
  const off=d.set?.cardCount?.official||idx[lang]?.sets[d.set?.id]?.off||null;
  const e={uid:uid(),cardId:d.id,lang,name:d.name,setId:d.set?.id,setName:setNameFor(lang,d.set),localId:String(d.localId),official:off,
    rarity:d.rarity||'',image:d.image||'',variant,cond:'NM',qty:1,buy:0,date:today(),status:'owned',notes:'',added:Date.now(),
    price:pickPrice(d.pricing,variant,d.variants?.normal),tcp:d.pricing?.tcgplayer||null,hist:[],upd:Date.now(),...o};
  pushHistory(e);return e;
}
// one tap = 1 copy, default version, Near Mint; the toast offers Undo and the card sheet stays available for details
async function quickAdd(lang,id,btn){
  if(btn.disabled)return;btn.disabled=true;btn.classList.add('busy');
  try{
    const d=await getDetail(lang,id);
    const e=entryFromDetail(d,lang);
    const same=collection.find(x=>x.cardId===e.cardId&&x.lang===lang&&x.status!=='wish'&&x.variant===e.variant&&x.cond===e.cond&&!x.grade);
    let undo;
    if(same){same.qty=(same.qty||1)+1;same.upd=Date.now();undo=()=>{same.qty=Math.max(1,same.qty-1);same.upd=Date.now()}}
    else{collection.push(e);undo=()=>{deleted[e.uid]=Date.now();LS.set('pf_deleted',deleted);collection=collection.filter(x=>x!==e)}}
    saveCollection();
    const tile=btn.closest('.tile');const upd=()=>{if(!tile)return;tile.querySelector('.badge')?.remove();const n=ownedCount(id,lang);if(n)tile.insertAdjacentHTML('afterbegin',`<span class="badge">${n}</span>`)};upd();
    btn.classList.add('done');setTimeout(()=>btn.classList.remove('done'),1100);
    toast(t('qa_added',{n:d.name}),{label:t('undo'),fn:()=>{undo();saveCollection();upd()}});
  }catch(_){toast(t('err_net'))}
  btn.disabled=false;btn.classList.remove('busy');
}
async function quickWish(lang,id,btn){
  if(btn.disabled)return;
  const existing=collection.filter(x=>x.cardId===id&&x.lang===lang&&x.status==='wish');
  if(existing.length){ // toggle off
    const now=Date.now();existing.forEach(x=>{deleted[x.uid]=now});LS.set('pf_deleted',deleted);
    collection=collection.filter(x=>!existing.includes(x));saveCollection();
    btn.classList.remove('on');toast(t('wish_removed',{n:existing[0].name}));return;
  }
  btn.disabled=true;btn.classList.add('busy');
  try{
    const d=await getDetail(lang,id);
    collection.push(entryFromDetail(d,lang,{status:'wish'}));saveCollection();
    btn.classList.add('on');toast(t('wish_added',{n:d.name}));
  }catch(e){toast(t('err_net'))}
  btn.disabled=false;btn.classList.remove('busy');
}

