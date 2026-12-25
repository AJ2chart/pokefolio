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
// failed scan: no raw text from the reader (often meaningless with a poor photo), but the tips and a new photo in one touch
// the 4 photo tips in pictures: ✓ good light, ✓ flat and filling the frame, ✓ plain background, ✗ shiny sleeve
function scanTipsHtml(){
  return `<ul class="stips">${[['light',1],['flat',1],['bg',1],['sleeve',0]].map(([k,ok])=>`<li class="stip">${SCAN_TIPS[k]}${''
    }<span class="stip-b ${ok?'ok':'ko'}" aria-hidden="true">${ok?'✓':'✗'}</span><span class="stip-t">${t('scan_h_'+k)}</span></li>`).join('')}</ul>`;
}
// first scan ever: the tips are shown once before the camera opens (« déjà vu » flag pf_scanhelp, set as soon as they are shown)
// Scan in document mode (2 Dec. 2026): a tap on the scan button opens the live camera (scanLive) instead of the file chooser;
// « Importer une photo » there opens the file chooser for real (input.dataset.direct lets that one click through).
// Called again on the same button (the Add view is wired a second time when the card index arrives): one listener only, with the
// latest run (two listeners opened the camera twice).
function scanFirstHelp(input,tipsKey,run){
  if(!input)return;
  input.scanRun=run;if(input.scanWired)return;input.scanWired=1;
  input.addEventListener('click',ev=>{
    if(input.dataset.direct){delete input.dataset.direct;return}
    ev.preventDefault();
    const live=()=>scanLive(input,input.scanRun);
    if(+LS.get('pf_scanhelp',0))return live();
    flagSet('pf_scanhelp',1);
    const m=openModal(`<div class="mpad"><h2 class="stip-h">📷 ${t('scan_h_title')}</h2><p class="small">${t(tipsKey)}</p>${scanTipsHtml()}
      <button class="btn primary" type="button" data-scango>📷 ${t('scan_h_go')}</button></div>`,'sm');
    m.querySelector('[data-scango]').onclick=()=>{closeModal();live()};
  });
}
// open the file chooser itself (gallery or camera of the phone), not the live scanner
function scanImport(input){if(!input)return;input.dataset.direct='1';input.click();delete input.dataset.direct}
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
/* La carte bouge-t-elle ? (lot 14f, 25 déc. 2026) Jugé sur l'image de la carte, plus sur le contour : il saute tout seul d'une
   image à l'autre (saut médian 2 % sur les étuis du banc, carte immobile), et la photo automatique ne partait presque jamais carte en main.
   SCAN_MOVE : vitesse permise, en % du petit côté de l'image par seconde (le tremblement d'une main reste au-dessous) ;
   SCAN_GAP : au-delà de ce temps (ms) entre deux analyses (téléphone lent), la tolérance n'augmente plus
   (2,4 % : sur une carte peu contrastée, le mouvement mesuré plafonne vers 3 %, même si elle glisse vite). */
const SCAN_MOVE=20,SCAN_GAP=120,SCAN_CELL=4;
/* recherche du dessin en direct (lot 14g, 25 déc. 2026, option find) : le contour reste introuvable sur certaines cartes (étui, fond sombre ;
   55 s d'attente chez l'utilisateur). wait : ms de caméra avant la 1re recherche ; still : aperçus immobiles d'affilée ; gap : pause mini entre deux ;
   hold : durée d'affichage du conseil qu'elle donne ; fill : cadre montré, part de l'image */
const SCAN_SEEK={wait:1200,still:2,gap:700,hold:1500,fill:0.7};
function scanFrame(w,h){
  const k=SCAN_SEEK.fill*Math.min(Math.min(w,h)/63,Math.max(w,h)/88,h/88),a=63*k/2,b=88*k/2;
  return[[-a,-b],[a,-b],[a,b],[-a,b]].map(([x,y])=>[w/2+x,h/2+y]);
}
// aperçu réduit en gris (cases de SCAN_CELL px) : efface le grain de la caméra
function scanGrid(o){
  const c=SCAN_CELL,w=Math.floor(o.w/c),h=Math.floor(o.h/c),g=new Float32Array(w*h);
  for(let y=0;y<h*c;y++)for(let x=0;x<w*c;x++){const i=(y*o.w+x)*4;g[Math.floor(y/c)*w+Math.floor(x/c)]+=(0.299*o.d[i]+0.587*o.d[i+1]+0.114*o.d[i+2])/(c*c)}
  return{g,w,h};
}
// déplacement de la carte (contour C, en px de l'aperçu) entre deux aperçus, en % du petit côté : différence des images rapportée à leurs
// dégradés ; exact pour un petit déplacement, sous-estimé mais toujours grand pour un grand
function scanShift(A,B,C){
  const X=C.map(p=>p[0]/SCAN_CELL),Y=C.map(p=>p[1]/SCAN_CELL),w=A.w,cl=(v,m)=>Math.max(1,Math.min(m-1,Math.round(v)));
  const x0=cl(Math.min(...X),w),x1=cl(Math.max(...X),w),y0=cl(Math.min(...Y),A.h),y1=cl(Math.max(...Y),A.h);
  let n=0,s=0,ss=0,gg=0;
  for(let y=y0;y<y1;y++)for(let x=x0;x<x1;x++){const i=y*w+x,d=B.g[i]-A.g[i];n++;s+=d;ss+=d*d;gg+=((A.g[i+1]-A.g[i-1])**2+(A.g[i+w]-A.g[i-w])**2)/4}
  return n&&gg?100*Math.sqrt(2*Math.max(0,ss-s*s/n)/gg)/Math.min(w,A.h):0;   // s : changement de lumière d'ensemble, pas un mouvement
}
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
// moment où la fenêtre d'un scan s'est fermée : la fiche ouverte juste après vient du scan (proposition de vérifier le centrage)
let scanPickAt=0;
function scanSessStart(mode){scanSessEnd();scanSess={t0:performance.now(),mode,time:{},cur:'',at:0,logged:'',logAt:-1e9,auto:false,manual:false};return scanSess}
function scanReason(S,code,now){
  if(!S)return;if(S.at)S.time[S.cur]=(S.time[S.cur]||0)+now-S.at;S.cur=code;S.at=now;
  if(code&&code!==S.logged&&now-S.logAt>=2000){S.logged=code;S.logAt=now;logErr('scan : '+code,'scan')}
}
function scanSessEnd(){
  const S=scanSess;if(!S)return;scanSess=null;const now=performance.now();if(S.at)S.time[S.cur]=(S.time[S.cur]||0)+now-S.at;
  const top=Object.entries(S.time).filter(e=>e[0]).sort((a,b)=>b[1]-a[1])[0];
  logErr(`scan fin : ${((now-S.t0)/1000).toFixed(1)} s · ${S.mode} · raison la plus fréquente : ${top?top[0]:'aucune'} · photo auto : ${
    S.auto?'oui':'non'} · coins à la main : ${S.manual?'oui':'non'}${
    S.seek?` · dessin : ${S.seek} essai(s), ${S.seekMs} ms${S.seekOk?', trouvé':''}`:''}`,'scan');
}
let scanCam=null;   // the open camera stream (one at a time), stopped on close and when the app goes to the background
function scanCamStop(){if(scanCam){try{scanCam.getTracks().forEach(k=>k.stop())}catch(_){}scanCam=null}}
// opt (gradation) : host = élément où afficher la caméra (dans la fenêtre déjà ouverte, au lieu d'une nouvelle), game, mode (journal),
// max (taille de la photo), anyGlare (tout reflet sur la carte bloque la photo automatique), title, onImport, onCancel,
// hot (carte redressée → true : reflet, false : seulement du blanc imprimé, null : image officielle pas là, règles habituelles),
// find (gradation) : recherche de la carte par son dessin, {ready, look (photo → '' : photo bonne, clé d'un conseil, null : pas trouvée), end},
// guide (contour, largeur, hauteur → clé du conseil de placement, '' si bien placée ; la photo automatique attend)
async function scanLive(input,run,opt={}){
  const html=`<div class="scl"><h2 class="scl-h">📷 ${t(opt.title||'scan_live_title')}</h2>
    <div class="scl-view" role="img" aria-label="${esc(t('scan_live_view'))}"><video class="scl-v" playsinline muted></video><canvas class="scl-o" aria-hidden="true"></canvas></div>
    <p class="scl-hint" aria-live="polite">${t('scan_live_starting')}</p>
    <div class="scl-btns"><button type="button" class="btn" data-sclimp>${t('scan_live_import')}</button>${''
    }<button type="button" class="scl-shot" data-sclshot aria-label="${esc(t('scan_live_shot'))}" disabled></button></div>${
    opt.host?`<button type="button" class="linkbtn scl-cancel" data-sclcancel>${t('cancel')}</button>`:''}</div>`;
  const m=opt.host?(opt.host.innerHTML=html,opt.host):openModal(html,'sm scanlive');
  const video=m.querySelector('.scl-v'),ov=m.querySelector('.scl-o'),hint=m.querySelector('.scl-hint'),shot=m.querySelector('[data-sclshot]');
  const say=k=>{const s=t(performance.now()<hold.until?hold.k:k);if(hint.textContent!==s)hint.textContent=s};
  let alive=true,raf=0,next=0,last=null,stableAt=0,still=0,miss=0,t0=0,starting=false,seen=null,shotTaken=false;
  let calm=0,seekAt=0;const hold={k:'',until:0};   // recherche du dessin (opt.find)
  const game=opt.game||SCAN_GAME[input&&input.id]||'pk',S=scanSessStart(opt.mode||'direct');
  // fermée sans photo : le scan s'arrête là (résumé dans le journal) ; avec une photo, il continue dans scanStart
  const stop=()=>{alive=false;cancelAnimationFrame(raf);scanCamStop();opt.find?.end();document.removeEventListener('visibilitychange',vis);mo.disconnect();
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
    if(ok){const w=cgWarp(o,f.corners,126,176);q=w&&cgQuality(w,2);const h=w&&opt.hot?opt.hot(w):null;
      if(h!=null){gz=h?'carte':'';if(!h)q.glare=0}
      else{gz=w?scanGlareZone(w,game):'';if(opt.anyGlare&&!gz&&q&&q.glare>SCAN_GLARE)gz='carte'}}
    const g0=scanGrid(o),shift=ok&&last&&last.C?scanShift(last.g,g0,f.corners):0,steady=ok&&!!(last&&last.C)&&shift<SCAN_MOVE*Math.min(SCAN_GAP,now-last.at)/1000;
    // coins donnés avec la photo seulement si le contour est le même que juste avant ; sinon cherchés sur la photo entière (scanStart)
    const tol=Math.min(o.w,o.h)*0.015,same=steady&&f.corners.every((p,i)=>Math.hypot(p[0]-last.C[i][0],p[1]-last.C[i][1])<tol);
    // bouge = image de la carte différente de la précédente ; sans contour précédent (1re analyse) rien n'a bougé (Contrôle béton du 15 déc.)
    const moved=!steady&&!!(last&&last.C);
    if(!steady){stableAt=now;still=0}else still++;
    if(opt.find&&settings.autoScan!==false&&seek(o,g0,now))return;
    last={C:ok?f.corners:null,o,g:g0,at:now};miss=ok?0:miss+1;
    draw(f,ok,vw/o.w);
    if(!ok){scanReason(S,f.why==='cut'?'carte_coupee':f.why==='small'?'trop_petite':f.ratio?'proportions':'pas_de_contour',now);
      say(opt.find?.ready()?'gc_live_aim':f.why==='cut'?'scan_live_cut':now-t0>4000&&miss>8?'scan_live_bg':'scan_live_closer');return}
    if(gz){stableAt=now;still=0;scanReason(S,'reflet_'+gz,now);say(gz==='nom'?'scan_live_glare_name':gz==='carte'?'gc_live_glare':'scan_live_glare_num');return}
    const g=opt.guide&&opt.guide(f.corners,o.w,o.h);
    if(g){stableAt=now;still=0;scanReason(S,g.replace('gc_','').replace('_guide',''),now);say(g);return}
    if(settings.autoScan===false){scanReason(S,'',now);say('scan_live_tap');return}
    const sharp=!!q&&q.sharp>=SCAN_SHARP;
    scanReason(S,moved?'carte_bouge':!sharp?'flou':'',now);
    say(q&&q.glare>SCAN_GLARE?'scan_glare_warn':'scan_live_still');   // reflet ailleurs : la photo part quand même
    if(now-stableAt>=SCAN_STILL&&still>=SCAN_STILL_N&&sharp){S.auto=true;take(same?f.corners.map(([x,y])=>[x/o.w,y/o.h]):null)}
  }
  // image immobile et nette au milieu : la carte est cherchée par son dessin sur une vraie photo, gardée si elle est bonne (true)
  function seek(o,g,now){
    const F=scanFrame(o.w,o.h);
    calm=last&&scanShift(last.g,g,F)<SCAN_MOVE*Math.min(SCAN_GAP,now-last.at)/1000?calm+1:0;
    if(calm<SCAN_SEEK.still||now-t0<SCAN_SEEK.wait||now<seekAt||!opt.find.ready())return false;
    const w=cgWarp(o,F,126,176);if(!w||cgQuality(w,2).sharp<SCAN_SHARP)return false;
    const a=performance.now(),px=cgPixels(video,opt.max||2400),k=opt.find.look(px),b=performance.now();
    S.seek=(S.seek||0)+1;S.seekMs=Math.round(b-a);seekAt=b+Math.max(SCAN_SEEK.gap,2*(b-a));next=b+100;
    if(k===''){S.auto=S.seekOk=true;take(null,false,px);return true}
    if(k){hold.k=k;hold.until=b+SCAN_SEEK.hold}
    return false;
  }
  // outline drawn over the picture (video shown whole, « contain »): green = a card is found, grey = nothing reliable
  function draw(f,ok,s){
    const r=ov.getBoundingClientRect(),dpr=Math.min(2,window.devicePixelRatio||1),vw=video.videoWidth,vh=video.videoHeight;
    if(ov.width!==Math.round(r.width*dpr)){ov.width=Math.round(r.width*dpr);ov.height=Math.round(r.height*dpr)}
    const x=ov.getContext('2d');x.setTransform(1,0,0,1,0,0);x.clearRect(0,0,ov.width,ov.height);
    const aim=opt.find&&!ok,C=aim?scanFrame(vw/s,vh/s):f.corners;if(!C||!vw)return;   // aim : cadre où placer la carte
    const k=Math.min(r.width/vw,r.height/vh),ox=(r.width-vw*k)/2,oy=(r.height-vh*k)/2;
    x.setTransform(dpr,0,0,dpr,0,0);x.lineWidth=ok?4:2;x.strokeStyle=ok?'#2ee66b':aim?'rgba(255,255,255,.9)':'rgba(200,200,200,.8)';x.setLineDash(aim?[10,8]:[]);x.lineJoin='round';
    x.beginPath();C.forEach(([px,py],i)=>{const X=ox+px*s*k,Y=oy+py*s*k;i?x.lineTo(X,Y):x.moveTo(X,Y)});x.closePath();x.stroke();
  }
  // the photo itself: the full picture of the camera (corners found on the small copy, given as fractions)
  // manual : déclencheur (jamais bloqué par un reflet) ; seen : dernier contour vu, pour placer les coins à la main
  function take(frac,manual,px){
    if(!alive)return;
    const o=px||cgPixels(video,opt.max||2400),sn=seen&&seen.C.map(([x,y])=>[x/seen.o.w*o.w,y/seen.o.h*o.h]);shotTaken=true;stop();if(!opt.host)closeModal();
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
    // a word matches part of the card's name (« lati » → Latias), but only the START of a word of the set (« plat » → Platine,
    // while « lati » no longer brings up the whole Platine set)
    if(!c.w)c.w=(norm(st?.n)+' '+norm(st?.alt)+' '+norm(c.s)+' '+norm(c.l)).split(' ').filter(Boolean);
    if(words.length&&!words.every(w=>c.k.includes(w)||c.w.some(x=>x.startsWith(w))))continue;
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

