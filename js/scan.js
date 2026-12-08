'use strict';
/* ============ scan (free OCR in the browser, Tesseract.js) ============ */
let ocrWorker=null,ocrLang=null;
async function getOcr(lang){
  if(!window.Tesseract)await loadScript(LIBS.ocr.src,LIBS.ocr.sri);
  const l=lang==='fr'?'fra':lang==='ja'?'jpn':'eng';
  if(ocrWorker&&ocrLang===l)return ocrWorker;
  if(ocrWorker){try{await ocrWorker.terminate()}catch(_){}}
  ocrWorker=await Tesseract.createWorker(l);ocrLang=l;return ocrWorker;
}
function fileToImage(file){return new Promise((res,rej)=>{const i=new Image();i.onload=()=>res(i);i.onerror=e=>{try{URL.revokeObjectURL(i.src)}catch(_){}rej(e)};i.src=URL.createObjectURL(file)})}
function cropCanvas(img,x0,x1,y0,y1,scale,filter='grayscale(1) contrast(1.7)'){
  const W=img.naturalWidth||img.width,H=img.naturalHeight||img.height,sw=(x1-x0)*W,sh=(y1-y0)*H,k=Math.min(scale,2400/sw);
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
// import() resolves a relative path against THIS file (js/), not the page: './tools/phash.mjs' pointed to js/tools/ (missing) since
// app.js was split on 1 Dec. 2026 and recognition by the picture silently stopped working; the path is now taken from the page
const PHASH_URL=()=>new URL('tools/phash.mjs',document.baseURI).href;
async function recognize(img,game,lang){
  const key=game==='op'||game==='mg'?game:'pk-'+lang;
  const [mod,table]=await Promise.all([phashMod||(phashMod=import(PHASH_URL()).catch(e=>{phashMod=null;throw e})),loadFp(key)]);
  if(!table||!Object.keys(table).length)return null;
  const iw=img.naturalWidth||img.width,ih=img.naturalHeight||img.height;
  const sc=Math.min(1,1400/Math.max(iw,ih)),w=Math.max(1,Math.round(iw*sc)),hh=Math.max(1,Math.round(ih*sc));
  const cv=document.createElement('canvas');cv.width=w;cv.height=hh;const x=cv.getContext('2d',{willReadFrequently:true});x.drawImage(img,0,0,w,hh);
  const g=mod.toGray(x.getImageData(0,0,w,hh).data,w,hh);
  // a straightened card (document mode) is compared as it is; a raw photo still has to guess where the card is
  const fp=img.cgCard?mod.cardFingerprints(g,w,hh,game):mod.photoFingerprints(g,w,hh,game);
  return mod.bestMatches(fp,table,6).filter(m=>m.s<=46);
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
function scanHelp(outEl,tipsKey,inputId,adjust){
  outEl.insertAdjacentHTML('beforeend',`${tipsKey?`<p>${t(tipsKey)}</p>${scanTipsHtml()}`:''}<div class="scan-btns">${''
    }<button class="btn primary" type="button" data-rescan>📷 ${t('scan_again')}</button>${adjust?`<button class="btn" type="button" data-cgadj>${
    t('scan_adjust_btn')}</button>`:''}</div>`);
  outEl.querySelector('[data-rescan]').onclick=()=>{closeModal();document.getElementById(inputId)?.click()};
  if(adjust)outEl.querySelector('[data-cgadj]').onclick=adjust;
}
/* ---------- live camera: card outline over the picture, hints, automatic shot when the card stays still ---------- */
const SCAN_STILL=500;   // ms of a steady outline before the automatic shot
// et au moins 3 analyses stables d'affilée (Contrôle béton du 3 déc. : sur un téléphone lent, la ½ s ne comptait parfois que 2 images,
// et une carte qui bougeait pouvait tomber deux fois au même endroit)
const SCAN_STILL_N=3;
// taille de l'aperçu analysé : 360 px (320 avant le 3 déc. 2026) ; mesuré sur 102 photos de test, cartes trouvées en direct : 320 px → 69,
// 360 px → 74 (import : 72), car à 320 px la bande de plastique d'un étui ne fait que 4 à 5 px et la règle de l'étui ne la voit plus ;
// 32 ou 48 droites au lieu de 16 : 69, nouvel essai à 640 px : 69 à 71 (point B1 du brief scan-retex-1)
const SCAN_PREVIEW=360;
const SCAN_SHARP=0.035,SCAN_GLARE=0.02;   // straightened card refused below this sharpness / reflection warned above this share of burnt pixels
const SCAN_GAME={scanInput:'pk',oScan:'op',mScan:'mg'};   // file input of each game
/* reflets (retour du 3 déc. 2026) : une photo n'est bloquée que si le reflet tombe sur une zone lue du jeu (nom, numéro / code
   d'extension) ; ailleurs (illustration d'une carte holo), elle part quand même, avec un avertissement */
const SCAN_ZGLARE=0.05;   // zone lue gênée au-delà de 5 % de pixels brûlés
// carte redressée w → 'nom', 'numero' (reflet sur une zone lue) ou '' (reflet ailleurs, ou aucun)
function scanGlareZone(w,game){
  const Z=SCAN_ZONES[game]||SCAN_ZONES.pk,st=Math.max(1,Math.round(w.w/300)),d=w.d;
  const part=z=>{let n=0,b=0;const x1=Math.min(w.w,Math.ceil(z[1]*w.w)),y1=Math.min(w.h,Math.ceil(z[3]*w.h));
    for(let y=Math.floor(z[2]*w.h);y<y1;y+=st)for(let x=Math.floor(z[0]*w.w);x<x1;x+=st){n++;const k=(y*w.w+x)*4;if(d[k]>=250&&d[k+1]>=250&&d[k+2]>=250)b++}
    return n?b/n:0};
  if(Z.name&&part(Z.name)>SCAN_ZGLARE)return 'nom';
  if((Z.num||Z.foot||[]).some(z=>part(z)>SCAN_ZGLARE))return 'numero';
  return '';
}
/* journal du scan (retour du 3 déc. 2026) : pourquoi la photo automatique ne part pas, une ligne quand la raison change (au plus une
   toutes les 2 s), et un résumé à la sortie du scan ; aucune image, source 'scan' (au plus 12 lignes, voir logTrim) */
let scanSess=null;
function scanSessStart(mode){scanSessEnd();scanSess={t0:performance.now(),mode,time:{},cur:'',at:0,logged:'',logAt:-1e9,auto:false,manual:false};return scanSess}
function scanReason(S,code,now){
  if(!S)return;if(S.at)S.time[S.cur]=(S.time[S.cur]||0)+now-S.at;S.cur=code;S.at=now;
  if(code&&code!==S.logged&&now-S.logAt>=2000){S.logged=code;S.logAt=now;logErr('scan : '+code,'scan')}
}
function scanSessEnd(){
  const S=scanSess;if(!S)return;scanSess=null;const now=performance.now();if(S.at)S.time[S.cur]=(S.time[S.cur]||0)+now-S.at;
  const top=Object.entries(S.time).filter(e=>e[0]).sort((a,b)=>b[1]-a[1])[0];
  logErr(`scan fin : ${((now-S.t0)/1000).toFixed(1)} s · ${S.mode} · raison la plus fréquente : ${top?top[0]:'aucune'} · photo auto : ${
    S.auto?'oui':'non'} · coins à la main : ${S.manual?'oui':'non'}`,'scan');
}
let scanCam=null;   // the open camera stream (one at a time), stopped on close and when the app goes to the background
function scanCamStop(){if(scanCam){try{scanCam.getTracks().forEach(k=>k.stop())}catch(_){}scanCam=null}}
// opt (gradation) : host = élément où afficher la caméra (dans la fenêtre déjà ouverte, au lieu d'une nouvelle), game, mode (journal),
// max (taille de la photo), anyGlare (tout reflet sur la carte bloque la photo automatique), title, onImport, onCancel
async function scanLive(input,run,opt={}){
  const html=`<div class="scl"><h2 class="scl-h">📷 ${t(opt.title||'scan_live_title')}</h2>
    <div class="scl-view" role="img" aria-label="${esc(t('scan_live_view'))}"><video class="scl-v" playsinline muted></video><canvas class="scl-o" aria-hidden="true"></canvas></div>
    <p class="scl-hint" aria-live="polite">${t('scan_live_starting')}</p>
    <div class="scl-btns"><button type="button" class="btn" data-sclimp>${t('scan_live_import')}</button>${''
    }<button type="button" class="scl-shot" data-sclshot aria-label="${esc(t('scan_live_shot'))}" disabled></button></div>${
    opt.host?`<button type="button" class="linkbtn scl-cancel" data-sclcancel>${t('cancel')}</button>`:''}</div>`;
  const m=opt.host?(opt.host.innerHTML=html,opt.host):openModal(html,'sm scanlive');
  const video=m.querySelector('.scl-v'),ov=m.querySelector('.scl-o'),hint=m.querySelector('.scl-hint'),shot=m.querySelector('[data-sclshot]');
  const say=k=>{const s=t(k);if(hint.textContent!==s)hint.textContent=s};
  let alive=true,raf=0,next=0,last=null,stableAt=0,still=0,miss=0,t0=0,starting=false,seen=null,shotTaken=false;
  const game=opt.game||SCAN_GAME[input&&input.id]||'pk',S=scanSessStart(opt.mode||'direct');
  // fermée sans photo : le scan s'arrête là (résumé dans le journal) ; avec une photo, il continue dans scanStart
  const stop=()=>{alive=false;cancelAnimationFrame(raf);scanCamStop();document.removeEventListener('visibilitychange',vis);mo.disconnect();
    if((!shotTaken||opt.host)&&scanSess===S)scanSessEnd()};
  const mo=new MutationObserver(()=>{if(!m.isConnected)stop()});mo.observe(document.getElementById('modalRoot'),{childList:true,subtree:!!opt.host});
  // retour dans l'appli : la caméra n'est rouverte que si elle a vraiment été arrêtée (jamais deux à la fois)
  const vis=()=>{if(document.hidden){scanCamStop();cancelAnimationFrame(raf)}else if(alive&&m.isConnected&&!scanCam&&!starting)start()};
  document.addEventListener('visibilitychange',vis);
  m.querySelector('[data-sclimp]').onclick=()=>{stop();if(opt.onImport)return opt.onImport();closeModal();scanImport(input)};
  const cancel=m.querySelector('[data-sclcancel]');if(cancel)cancel.onclick=()=>{stop();if(opt.onCancel)opt.onCancel()};
  const nocam=()=>{m.querySelector('.scl-view').hidden=true;shot.hidden=true;say('scan_live_nocam');m.querySelector('[data-sclimp]').classList.add('primary')};
  async function start(){
    if(!navigator.mediaDevices?.getUserMedia)return nocam();
    let s;starting=true;
    try{s=await navigator.mediaDevices.getUserMedia({audio:false,video:{facingMode:{ideal:'environment'},width:{ideal:3840},height:{ideal:2160}}})}
    catch(_){return nocam()}finally{starting=false}
    if(!alive||!m.isConnected||document.hidden){s.getTracks().forEach(k=>k.stop());return}
    scanCamStop();scanCam=s;video.srcObject=s;try{await video.play()}catch(_){}
    shot.disabled=false;t0=performance.now();last=null;stableAt=0;still=0;raf=requestAnimationFrame(tick);
  }
  // analysis of a small copy of the picture (SCAN_PREVIEW px), 8 to 10 times a second at most: slower phones skip more frames
  const small=document.createElement('canvas'),sx=small.getContext('2d',{willReadFrequently:true});
  function tick(now){
    if(!alive||!m.isConnected)return;
    raf=requestAnimationFrame(tick);
    if(now<next||!video.videoWidth)return;
    const vw=video.videoWidth,vh=video.videoHeight,k=Math.min(1,SCAN_PREVIEW/Math.max(vw,vh));
    small.width=Math.round(vw*k);small.height=Math.round(vh*k);sx.drawImage(video,0,0,small.width,small.height);
    const o={d:sx.getImageData(0,0,small.width,small.height).data,w:small.width,h:small.height};
    const f=cgDetect(o,{max:SCAN_PREVIEW,lines:16,prev:last&&last.C}),dt=performance.now()-now;
    next=now+Math.max(100,2.5*dt);
    let ok=!!f.corners&&!f.why,q=null,gz='';
    if(f.corners)seen={C:f.corners,o};   // dernier contour vu, même gris : départ des coins à la main
    if(ok){const w=cgWarp(o,f.corners,126,176);q=w&&cgQuality(w,2);gz=w?scanGlareZone(w,game):'';if(opt.anyGlare&&!gz&&q&&q.glare>SCAN_GLARE)gz='carte'}
    const tol=Math.min(o.w,o.h)*0.015,steady=ok&&last&&last.C&&f.corners.every((p,i)=>Math.hypot(p[0]-last.C[i][0],p[1]-last.C[i][1])<tol);
    if(!steady){stableAt=now;still=0}else still++;
    last={C:ok?f.corners:null,o};miss=ok?0:miss+1;
    draw(f,ok,vw/o.w);
    if(!ok){scanReason(S,f.why==='cut'?'carte_coupee':f.why==='small'?'trop_petite':f.ratio?'proportions':'pas_de_contour',now);
      say(f.why==='cut'?'scan_live_cut':now-t0>4000&&miss>8?'scan_live_bg':'scan_live_closer');return}
    if(gz){stableAt=now;still=0;scanReason(S,'reflet_'+gz,now);say(gz==='nom'?'scan_live_glare_name':gz==='carte'?'gc_live_glare':'scan_live_glare_num');return}
    if(settings.autoScan===false){scanReason(S,'',now);say('scan_live_tap');return}
    const sharp=!!q&&q.sharp>=SCAN_SHARP;
    scanReason(S,!steady?'carte_bouge':!sharp?'flou':'',now);
    say(q&&q.glare>SCAN_GLARE?'scan_glare_warn':'scan_live_still');   // reflet ailleurs : la photo part quand même
    if(now-stableAt>=SCAN_STILL&&still>=SCAN_STILL_N&&sharp){S.auto=true;take(f.corners.map(([x,y])=>[x/o.w,y/o.h]))}
  }
  // outline drawn over the picture (video shown whole, « contain »): green = a card is found, grey = nothing reliable
  function draw(f,ok,s){
    const r=ov.getBoundingClientRect(),dpr=Math.min(2,window.devicePixelRatio||1),vw=video.videoWidth,vh=video.videoHeight;
    if(ov.width!==Math.round(r.width*dpr)){ov.width=Math.round(r.width*dpr);ov.height=Math.round(r.height*dpr)}
    const x=ov.getContext('2d');x.setTransform(1,0,0,1,0,0);x.clearRect(0,0,ov.width,ov.height);
    const C=f.corners;if(!C||!vw)return;
    const k=Math.min(r.width/vw,r.height/vh),ox=(r.width-vw*k)/2,oy=(r.height-vh*k)/2;
    x.setTransform(dpr,0,0,dpr,0,0);x.lineWidth=ok?4:2;x.strokeStyle=ok?'#2ee66b':'rgba(200,200,200,.8)';x.lineJoin='round';
    x.beginPath();C.forEach(([px,py],i)=>{const X=ox+px*s*k,Y=oy+py*s*k;i?x.lineTo(X,Y):x.moveTo(X,Y)});x.closePath();x.stroke();
  }
  // the photo itself: the full picture of the camera (corners found on the small copy, given as fractions)
  // manual : déclencheur (jamais bloqué par un reflet) ; seen : dernier contour vu, pour placer les coins à la main
  function take(frac,manual){
    if(!alive)return;
    const o=cgPixels(video,opt.max||2400),sn=seen&&seen.C.map(([x,y])=>[x/seen.o.w*o.w,y/seen.o.h*o.h]);shotTaken=true;stop();if(!opt.host)closeModal();
    run({pixels:o,corners:frac&&frac.map(([a,b])=>[a*o.w,b*o.h]),seen:sn,manual:!!manual});
  }
  shot.onclick=()=>take(last&&last.C?last.C.map(([x,y])=>[x/last.o.w,y/last.o.h]):null,true);
  start();
}
/* ---------- the same steps for the 3 games: photo → corners → straightened card → quality → reading → second try turned over ---------- */
// zones read on the straightened card, in fractions of the card [x0, x1, y0, y1] (the name and the number only, never the whole card)
const SCAN_ZONES={
  pk:{name:[0.02,0.78,0.02,0.12],num:[[0,0.55,0.9,0.99],[0.45,1,0.9,0.99]]},
  op:{num:[[0.55,1,0.9,0.99],[0.5,1,0.86,0.96]]},
  mg:{name:[0.04,0.75,0.03,0.115],foot:[[0,0.55,0.9,0.985],[0,0.55,0.86,0.95]]},
};
const scanZone=(img,z,scale,flt)=>cropCanvas(img,z[0],z[1],z[2],z[3],scale,flt);
// candidates of both tries together (the closest score of each card kept)
function mergeRec(a,b){
  if(!a||!a.length)return b||a||null;if(!b||!b.length)return a;
  const m=new Map();for(const x of[...a,...b])if(!m.has(x.id)||m.get(x.id).s>x.s)m.set(x.id,x);
  return [...m.values()].sort((p,q)=>p.s-q.s).slice(0,6);
}
const scanTick=()=>new Promise(r=>setTimeout(r,30));   // lets the spinner show before a long computation
// src: a File (photo imported) or {pixels, corners} (live camera); o.read(card, ui, last, prev) reads the straightened card and
// returns {retry: true, r} when nothing was found on the first try: the card is then turned over and read again (prev = that answer)
async function scanStart(src,o){
  const m=openModal(`<div class="mpad"><h2 style="margin:0 40px 12px 0">📷 ${t('scan_title')}</h2><div id="scanEd"></div>
    <div class="scan-res"><canvas id="scanPrev" class="scan-pv" role="img" aria-label="${esc(t('scan_prev'))}" width="150" height="210"></canvas>
    <div class="scan-txt"><p id="scanStatus"><span class="spin"></span> ${t('scan_loading')}</p><div id="scanOut" class="small"></div></div></div></div>`,'sm scanm');
  const ui={m,st:m.querySelector('#scanStatus'),outEl:m.querySelector('#scanOut'),ed:m.querySelector('#scanEd'),inputId:o.inputId,
    game:SCAN_GAME[o.inputId]||'pk',manual:!!(src&&src.manual)};
  // le scan s'arrête quand cette fenêtre se ferme (résumé dans le journal) ; photo importée : un scan à elle seule
  const S=src&&src.pixels&&scanSess||scanSessStart('import'),mo=new MutationObserver(()=>{if(!m.isConnected){mo.disconnect();scanPickAt=Date.now();if(scanSess===S)scanSessEnd()}});
  mo.observe(document.getElementById('modalRoot'),{childList:true});
  let px=null,C=null,seen=null;
  if(src&&src.pixels){px=src.pixels;C=src.corners||null;seen=src.seen||null}
  else{let img;try{img=await fileToImage(src)}catch(e){
      // photo illisible (pas une image, ou HEIC que ce navigateur ne décode pas) : le dire clairement et proposer d'en reprendre une
      const heic=/hei[cf]/i.test((src&&src.type||'')+' '+(src&&src.name||''));
      m.querySelector('#scanPrev').hidden=true;ui.st.textContent=t(heic?'scan_import_heic':'scan_import_bad');scanHelp(ui.outEl,'',ui.inputId);return}
    px=cgPixels(img,2400);try{URL.revokeObjectURL(img.src)}catch(_){}}
  ui.st.innerHTML=`<span class="spin"></span> ${t('scan_finding')}`;await scanTick();
  if(!C){const f=cgDetect(px,{max:400});if(f.corners&&!f.why)C=f.corners}
  if(C)C=cgRefineEdges(px,C)||C;
  // coins à la main : le contour trouvé, sinon le dernier vu par la caméra (même gris), sinon un rectangle centré
  ui.adjust=()=>scanAdjust(ui,px,C||seen||cgDefault(px.w,px.h),o,'cg_adjust_d');
  if(!C)return scanAdjust(ui,px,seen||cgDefault(px.w,px.h),o,'scan_nocard');
  return scanGo(ui,px,C,o,0,null,false);
}
// the 4 corners by hand (nothing found, or asked with « Ajuster les coins »)
function scanAdjust(ui,px,C,o,msgKey){
  if(!ui.m.isConnected)return;
  ui.m.querySelector('.scan-res').hidden=false;ui.m.querySelector('.scan-res').classList.add('editing');ui.outEl.innerHTML='';
  ui.st.innerHTML=`<b>${t(msgKey)}</b>`;if(scanSess)scanSess.manual=true;
  cgCornerEditor(ui.ed,px,C,N=>{ui.ed.innerHTML='';ui.m.querySelector('.scan-res').classList.remove('editing');ui.adjust=()=>scanAdjust(ui,px,N,o,'cg_adjust_d');scanGo(ui,px,N,o,0,null,true)});
  ui.ed.querySelector('.cg-cv')?.focus({preventScroll:true});
}
async function scanGo(ui,px,C,o,attempt,prev,force){
  if(!ui.m.isConnected)return;
  const {st,outEl}=ui;outEl.innerHTML='';
  st.innerHTML=`<span class="spin"></span> ${t(attempt?'scan_turn':'scan_reading')}`;await scanTick();
  // straightened at the resolution of the photo: 8 to 20 pixels per millimetre (63 × 88 mm)
  const side=(Math.hypot(C[3][0]-C[0][0],C[3][1]-C[0][1])+Math.hypot(C[2][0]-C[1][0],C[2][1]-C[1][1]))/2,K=Math.max(8,Math.min(20,Math.round(side/88)));
  const w=cgWarp(px,C,63*K,88*K);if(!w){scanAdjust(ui,px,C,o,'scan_nocard');return}
  const card=document.createElement('canvas');card.width=w.w;card.height=w.h;card.getContext('2d').putImageData(new ImageData(w.d,w.w,w.h),0,0);card.cgCard=true;
  const pv=ui.m.querySelector('#scanPrev');pv.getContext('2d').drawImage(card,0,0,pv.width,pv.height);
  if(!attempt&&!force){
    // reflet sur le nom ou le numéro : photo refusée (sauf au déclencheur) ; ailleurs : lue quand même, avec un avertissement
    const q=cgQuality(w,K),gz=scanGlareZone(w,ui.game),why=gz&&!ui.manual?'scan_q_glare_'+gz:q.sharp<SCAN_SHARP?'scan_q_blur':'';
    ui.warn=!why&&(!!gz||q.glare>SCAN_GLARE);
    if(why){
      st.innerHTML=`<b>${t(why)}</b>`;
      outEl.innerHTML=`<div class="scan-btns"><button class="btn primary" type="button" data-retake>📷 ${t('scan_retake')}</button>${''
        }<button class="btn" type="button" data-anyway>${t('scan_anyway')}</button><button class="btn" type="button" data-cgadj>${t('scan_adjust_btn')}</button></div>`;
      outEl.querySelector('[data-retake]').onclick=()=>{closeModal();document.getElementById(ui.inputId)?.click()};
      outEl.querySelector('[data-anyway]').onclick=()=>scanGo(ui,px,C,o,0,null,true);
      outEl.querySelector('[data-cgadj]').onclick=ui.adjust;
      return;
    }
  }
  const res=await o.read(card,ui,attempt>0,prev);
  if(res&&res.retry&&!attempt&&ui.m.isConnected)return scanGo(ui,px,cgTurn(C),o,1,res,true);
  if(ui.warn){ui.warn=false;   // résultat montré : sous l'échec, ou en message (ajouté à celui du résultat s'il y en a un)
    if(ui.m.isConnected)ui.outEl.insertAdjacentHTML('afterbegin',`<p class="scan-warn">⚠️ ${t('scan_glare_warn')}</p>`);
    else{const tt=document.querySelector('.toast');if(tt)tt.prepend(t('scan_glare_warn')+' · ');else toast(t('scan_glare_warn'))}}
}
// Pokémon: name at the top, number at the bottom (left on recent cards, right on older ones)
function scanCard(src,data,lang,apply){return scanStart(src,{inputId:'scanInput',read:(img,ui,last,prev)=>scanReadPk(img,ui,last,prev,data,lang,apply)})}
async function scanReadPk(img,ui,last,prev,data,lang,apply){
  const {st,outEl}=ui,Z=SCAN_ZONES.pk;
  const rec=recognize(img,'pk',lang).catch(()=>null).then(r=>last?mergeRec(prev&&prev.r,r):r);
  const pkInfo=id=>{const c=data.cards.find(x=>x.id===id);return c&&{n:c.n,i:c.i,l:c.l,st:c.s,sn:data.sets[c.s]?.n||c.s,lang}};
  const pick=id=>{closeModal();openCard(lang,id)};
  const fail=r=>{st.innerHTML=`<b>${t(r&&r.length?'scan_rec_only':'scan_fail')}</b>`;outEl.innerHTML='';
    scanHelp(outEl,showRec(outEl,r,pkInfo,pick)?null:'scan_tips','scanInput',ui.adjust)};
  try{
    const w=await getOcr(lang);
    await w.setParameters({tessedit_char_whitelist:''});
    const top=(await w.recognize(scanZone(img,Z.name,1.5))).data.text;
    await w.setParameters({tessedit_char_whitelist:'0123456789/ABCDEFGHIJKLMNOPQRSTUVWXYZ '});
    const b1=(await w.recognize(scanZone(img,Z.num[0],4))).data.text;
    const b2=(await w.recognize(scanZone(img,Z.num[1],4))).data.text;
    let num=parseNumber([b1,b2]);
    if(!num){ // full-art cards: text sits on the artwork, retry with inverted / harder contrast
      st.innerHTML=`<span class="spin"></span> ${t('scan_retry')}`;
      for(const flt of['grayscale(1) invert(1) contrast(2.2)','grayscale(1) contrast(3) brightness(1.2)','grayscale(1) invert(1) contrast(3.5) brightness(0.9)']){
        for(const z of Z.num){num=parseNumber([(await w.recognize(scanZone(img,z,4,flt))).data.text]);if(num)break}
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
      if(!last)return{retry:true,r};
      fail(r);return;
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
    if(!last)return{retry:true,r};
    st.innerHTML=`<b>${t(r&&r.length?'scan_rec_only':'scan_fail')}</b>`;
    if(!showRec(outEl,r,pkInfo,pick))outEl.textContent=t('err_net');
  }
}