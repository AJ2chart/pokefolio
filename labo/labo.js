'use strict';
/* ============ Labo de gradation (RETEX 2, étape 0, 20 déc. 2026 ; brief docs/briefs/retex-2.md) ============
   Page de test à part (labo.html, reliée à rien dans l'app) : plusieurs photos d'un coup, chacune passée dans LE MÊME moteur que
   « Vérifier pour la gradation » (js/cardgeom.js, js/gradation.js, js/trouver.js, js/bord.js : chargés depuis index.html avec leur ?v=, aucune copie de code),
   verdicts « contour / lignes » en un tap, correction à la main avec les outils de l'app (cgCornerEditor, éditeur des lignes de
   gcEditorBind) qui donne la valeur de référence, bilan, export JSON (mesures et verdicts, jamais de photo).
   Chemin d'une photo, comme gcPhoto → coins validés tels quels → gcCornersOk → gcMeasureStep dans l'app :
   cgPixels(img, GC_MAXPX) → gcFind(o, {photo}) → coins bornés à la photo et remis dans l'ordre (ce que fait « Valider » de l'outil
   des coins) → gcSkew → gcMeasure → lignes automatiques, ratios gcRatio, marge u. tests/labo_t.py vérifie l'égalité avec l'app. */

const LB={mode:'photo',rows:[],busy:false,ver:''};
const LB_ENGINE=/^(i18n\.js|js\/etat\.js|js\/cardgeom\.js|js\/gradation\.js|js\/trouver\.js|js\/bord\.js)$/;   // ce que le moteur et ses outils utilisent

// fichiers du moteur, avec la version que la page de l'app nomme (même cache que l'app sur un téléphone où elle est installée)
async function lbBoot(){
  const st=document.getElementById('lbLoad');
  try{
    const html=await (await fetch('index.html',{cache:'no-cache'})).text();
    LB.ver=(html.match(/name="app-version" content="([^"]+)"/)||[])[1]||'';
    const css=(html.match(/<link rel="stylesheet" href="(styles\.css[^"]*)"/)||[])[1];
    if(css){const l=document.createElement('link');l.rel='stylesheet';l.href=css;document.head.insertBefore(l,document.head.querySelector('link'))}
    const srcs=[...html.matchAll(/<script src="([^"]+)"/g)].map(m=>m[1]).filter(s=>LB_ENGINE.test(s.split('?')[0]));
    if(srcs.length!==6)throw new Error('moteur introuvable dans index.html ('+srcs.length+'/6)');
    for(const s of srcs)await new Promise((ok,ko)=>{const e=document.createElement('script');e.src=s;e.onload=ok;e.onerror=()=>ko(new Error(s));document.body.appendChild(e)});
  }catch(e){st.textContent='Moteur non chargé : '+e.message;return}
  st.remove();lbShell();
}

/* ---------- page ---------- */
function lbShell(){
  const m=document.getElementById('labo');
  m.insertAdjacentHTML('beforeend',`<p class="small muted">Moteur de l'app : version <b id="lbVer">${esc(LB.ver)}</b></p>
    <div class="lb-bar"><div class="lb-mode" role="group" aria-label="Mode">${[['photo','🖼️ Photos du vendeur'],['main','📷 Carte en main']].map(([k,l])=>`<button type="button" class="chip ${
      LB.mode===k?'on':''}" data-lbmode="${k}" aria-pressed="${LB.mode===k}">${l}</button>`).join('')}</div>
    <input type="file" accept="image/*" multiple id="lbFiles" hidden>
    <button type="button" class="btn primary" data-lbadd>➕ Importer des photos</button>
    <button type="button" class="btn" data-lqall disabled>🎯 Tout reconnaître</button>
    <button type="button" class="btn" data-lbexp disabled>⬇️ Exporter (JSON)</button>
    <button type="button" class="linkbtn" data-lbclear>Tout effacer</button></div>
    <p class="small lq-st" id="lqSt" role="status"></p>
    <p class="small muted lb-drop" id="lbDrop">Sur ordinateur : glisse les photos ici. Le mode choisi s'applique aux photos importées ensuite.</p>
    <section id="lbSum" class="lb-sum" aria-live="polite"></section>
    <ol id="lbList" class="lb-list"></ol>
    <div id="lbEd" class="lb-ed" hidden role="dialog" aria-modal="true" aria-label="Correction à la main"><div class="lb-edin" id="lbEdBox"></div></div>`);
  const inp=document.getElementById('lbFiles');
  m.querySelector('[data-lbadd]').onclick=()=>inp.click();
  inp.onchange=()=>{lbAdd([...inp.files]);inp.value=''};
  m.querySelectorAll('[data-lbmode]').forEach(b=>b.onclick=()=>{LB.mode=b.dataset.lbmode;
    m.querySelectorAll('[data-lbmode]').forEach(x=>{const on=x===b;x.classList.toggle('on',on);x.setAttribute('aria-pressed',on)})});
  m.querySelector('[data-lbexp]').onclick=lbExport;m.querySelector('[data-lqall]').onclick=lqAllRun;
  m.querySelector('[data-lbclear]').onclick=()=>{if(LB.busy)return;LB.rows=[];lbList();lbSum()};
  document.addEventListener('dragover',e=>{e.preventDefault();document.body.classList.add('lb-over')});
  document.addEventListener('dragleave',e=>{if(!e.relatedTarget)document.body.classList.remove('lb-over')});
  document.addEventListener('drop',e=>{e.preventDefault();document.body.classList.remove('lb-over');
    lbAdd([...(e.dataTransfer?.files||[])].filter(f=>/^image\//.test(f.type)||/\.(jpe?g|png|webp|gif|bmp|hei[cf])$/i.test(f.name)))});
  lbSum();
}

// photo → pixels, comme gcPhoto ; null si illisible (err 'read' ou 'heic', comme l'app)
async function lbPixels(file){
  const url=URL.createObjectURL(file);
  try{const img=await new Promise((ok,ko)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=ko;i.src=url});return{o:cgPixels(img,GC_MAXPX)}}
  catch(_){return{err:/hei[cf]/i.test((file.type||'')+' '+(file.name||''))?'heic':'read'}}
  finally{URL.revokeObjectURL(url)}
}
// coins tels que « Valider » de l'outil des coins les rend (bornés à la photo, remis dans l'ordre)
const lbClamp=(o,C)=>cgOrder(C.map(([x,y])=>[Math.max(0,Math.min(o.w,x)),Math.max(0,Math.min(o.h,y))]));
// mesure d'une face à partir de coins validés : ce que gcCornersOk puis gcMeasureStep calculent
function lbMeasure(o,C,cc,mode){
  const sk=gcSkew(C),r=gcMeasure(o,C,cc,{photo:mode==='photo'});
  if(r.err)return{C,sk,err:r.err};
  const m=gcRatio(r.auto.L);
  return{C,sk,w:r.w,auto:r.auto,L:{...r.auto.L},nb:r.auto.nb,u:r.u,uc:r.uc,why:r.why,dist:!!r.dist,curve:r.curve,lr:m?m.lr:null,tb:m?m.tb:null};
}
// analyse automatique d'une photo, mode 'photo' (vendeur) ou 'main'
async function lbAnalyze(file,mode){
  const t0=performance.now(),p=await lbPixels(file);
  if(p.err)return{a:{err:p.err,ms:Math.round(performance.now()-t0)},o:null,q:null};
  const o=p.o,f=gcFind(o,{photo:mode==='photo'});
  let a;
  if(f.err)a={err:f.err};else if(f.nocard)a={err:'nocard',C0:f.C};else a=lbMeasure(o,lbClamp(o,f.C),f.cc,mode);
  a.ms=Math.round(performance.now()-t0);
  return{a,o,q:f.nocard?null:f.C||null};   // q : contour, même quand la mesure est refusée (étui), pour reconnaître la carte
}
// recto ou verso : le nom du fichier s'il le dit, sinon la couleur de la bordure (dos Pokémon : bleu)
function lbFace(name,a){
  if(/verso|back|dos/i.test(name))return 'b';
  if(/recto|front/i.test(name))return 'f';
  const b=a?.auto?.bc;if(!b)return 'f';
  const c=[0,1,2].map(i=>cgMedian(['l','r','t','b'].filter(k=>b[k]).map(k=>b[k].bc[i])));
  return c[2]>c[0]+40&&c[2]>c[1]+10?'b':'f';
}
async function lbAdd(files){
  if(!files.length||LB.busy)return;
  LB.busy=true;const mode=LB.mode,start=LB.rows.length;
  for(const file of files)LB.rows.push({file,name:file.name,mode,face:'f',faceSet:false,a:null,v:{c:null,l:null},ref:null,thumb:null});
  lbList();lbSum();
  for(let i=start;i<LB.rows.length;i++){
    const R=LB.rows[i];await new Promise(r=>setTimeout(r,20));   // la page se redessine entre deux photos
    const{a,o,q}=await lbAnalyze(R.file,R.mode);R.a=a;R.q=q;R.w=o?.w;R.h=o?.h;R.face=lbFace(R.name,a);
    R.thumb=o?lbThumb(o,a.C||a.C0,a.err?null:a.L):null;delete a.w;   // carte redressée oubliée (≈ 3 Mo par photo), recalculée pour une correction
    lbRow(i);lbSum();
  }
  LB.busy=false;lbSum();
}

/* ---------- vignette : photo réduite, contour et 4 lignes du cadre intérieur ramenées sur la photo ---------- */
const LB_TW=220;
function lbThumb(o,C,L,tw=LB_TW,ref=null,find=null,bord=null){
  const sc=Math.min(1,tw/o.w,1.6*tw/o.h),cv=document.createElement('canvas');cv.width=Math.round(o.w*sc);cv.height=Math.round(o.h*sc);
  const src=document.createElement('canvas');src.width=o.w;src.height=o.h;src.getContext('2d').putImageData(new ImageData(o.d,o.w,o.h),0,0);
  const x=cv.getContext('2d'),lw=tw>LB_TW?Math.max(1.5,cv.width/700):1;x.drawImage(src,0,0,cv.width,cv.height);
  const quad=(Q,col)=>{x.lineWidth=2*lw;x.strokeStyle=col;x.beginPath();Q.forEach(([px,py],i)=>i?x.lineTo(px*sc,py*sc):x.moveTo(px*sc,py*sc));x.closePath();x.stroke()};
  const lines=(Q,M,col)=>{const Hm=cgHomography(Q,GC_W,GC_H),seg=(a,b)=>{const p=Hm(a[0],a[1]),q=Hm(b[0],b[1]);x.moveTo(p[0]*sc,p[1]*sc);x.lineTo(q[0]*sc,q[1]*sc)};
    x.lineWidth=1.5*lw;x.strokeStyle=col;x.beginPath();seg([M.il,0],[M.il,GC_H]);seg([M.ir,0],[M.ir,GC_H]);seg([0,M.it],[GC_W,M.it]);seg([0,M.ib],[GC_W,M.ib]);x.stroke()};
  if(find)quad(find,'#ff9f1c');if(C)quad(C,'#2ee6c8');if(C&&L)lines(C,L,'#ff4fa3');
  if(ref?.C){quad(ref.C,'#ffd23f');if(ref.L)lines(ref.C,ref.L,'#ffd23f')}
  // vrai bord : trait plein ; cadre imprimé qui sert au centrage : pointillés
  if(bord)for(const k of LE_S){const c=bord.cotes[k];for(const[pts,dash]of[[c.bord,[]],[c.cadre,[6*lw,5*lw]]])if(pts){x.lineWidth=(dash.length?1:1.6)*lw;x.strokeStyle='#b03cff';
    x.setLineDash(dash);x.beginPath();pts.forEach(([px,py],i)=>i?x.lineTo(px*sc,py*sc):x.moveTo(px*sc,py*sc));x.stroke();x.setLineDash([])}}
  return cv.toDataURL('image/jpeg',tw>LB_TW?0.9:0.8);
}

// grande vue d'une photo : contour et lignes de la mesure automatique, et ceux de la référence corrigée à la main (en jaune)
async function lbZoom(i){
  const R=LB.rows[i],p=await lbPixels(R.file);if(p.err)return;const o=p.o,a=R.a,ed=document.getElementById('lbEd'),box=document.getElementById('lbEdBox');
  ed.hidden=false;document.body.classList.add('lb-noscroll');
  box.innerHTML=`<div class="lb-edh"><b>${esc(R.name)}</b><button type="button" class="linkbtn" data-lbcancel>Fermer</button></div><div class="lb-big"></div>
    <p class="small muted">Turquoise : contour automatique · rose : lignes automatiques${R.ref?.manual?' · jaune : référence corrigée à la main':''}${R.find&&!R.find.err?` · orange : position approximative (dessin de la carte)
      · <b>violet : vrai bord de la carte</b> (pointillés : cadre imprimé)`:''}</p>`;
  const W=Math.min((box.clientWidth-28||700)*Math.max(2,devicePixelRatio||1),1800),   // assez fin pour agrandir avec deux doigts
    img=new Image();img.alt=R.name;img.className='lb-bigimg';
  img.src=lbThumb(o,a.C||a.C0,a.err?null:a.L,W,R.ref?.manual?R.ref:null,R.find&&!R.find.err?R.find.C:null,R.find?.bord);box.querySelector('.lb-big').appendChild(img);
  box.querySelector('[data-lbcancel]').onclick=()=>{ed.hidden=true;box.innerHTML='';document.body.classList.remove('lb-noscroll')};
}

/* ---------- une ligne par photo ---------- */
const lbPct=v=>v==null?'—':gcPct(v);
const lbN=x=>String(Math.round(x*10)/10).replace('.',',');
// codes de raison d'une analyse automatique : erreur (étui, recule, small, cut, nocard, blur, glare, read, heic), biais, sans bordure, bords courbés
function lbCodes(a){
  if(!a)return[];if(a.err)return[a.err];
  return[...a.sk?.bad?['biais']:[],...(a.why||[]).map(w=>w.k==='ded'?'deduit-'+w.s:w.k==='glare'?'reflet-'+w.s:'petite-image'),...a.nb?['sans-bordure']:[],...a.dist?['bords-courbes']:[]];
}
function lbMsgs(a){
  if(!a)return '';const out=[];
  if(a.err)out.push(a.err==='nocard'?t('scan_nocard'):t('gc_err_'+a.err));
  if(a.sk?.bad)out.push(`${t('gc_skew_q').split(':')[0]} (angle ${lbN(a.sk.ang)}°, tolérance ${GC_ANG}° ; côtés ×${a.sk.side.toFixed(2).replace('.',',')})`);
  if(a.nb)out.push(t('gc_nb_short'));
  if(a.dist)out.push(t(a.mode==='main'?'gc_dist':'gc_dist_pf'));
  return out.map(s=>`<li>${esc(s)}</li>`).join('');
}
function lbRowHtml(R,i){
  const a=R.a,ref=R.ref;
  if(!a)return `<li class="lb-row wait" data-lbi="${i}"><div class="lb-th"></div><div class="lb-info"><b class="lb-name">${esc(R.name)}</b><p class="small muted"><span class="spin"></span> analyse…</p></div></li>`;
  const vb=(k,val,lbl)=>`<button type="button" class="chip ${R.v[k]===val?'on '+(val?'ok':'ko'):''}" data-lbv="${k}${val?1:0}" aria-pressed="${R.v[k]===val}">${lbl}</button>`;
  const codes=lbCodes(a);
  return `<li class="lb-row" data-lbi="${i}">
    <div class="lb-th">${R.thumb?`<button type="button" class="lb-zbtn" data-lbzoom title="Agrandir"><img src="${R.thumb}" alt="${esc(R.name)} : contour et lignes"></button>`:'<span class="muted small">illisible</span>'}</div>
    <div class="lb-info">
      <b class="lb-name">${esc(R.name)}</b>
      <div class="lb-meta small"><button type="button" class="chip" data-lbface title="Changer recto / verso">${R.face==='b'?'Verso':'Recto'}</button>
        <span class="muted">${R.mode==='photo'?'photos du vendeur':'carte en main'} · ${R.w?R.w+'×'+R.h+' px · ':''}${a.ms} ms</span></div>
      <p class="lb-m">${a.err?`<b class="gc-ko">${esc(a.err)}</b>`:`${a.nb?'<span class="muted">':''}G/D <b>${lbPct(a.lr)}</b> · H/B <b>${lbPct(a.tb)}</b> <span class="gc-pm">${gcPm(a.u)}</span>${a.nb?' (lignes par défaut)</span>':''}`}${
        codes.length&&!a.err?` <span class="lb-codes">${codes.map(c=>`<code>${c}</code>`).join(' ')}</span>`:''}</p>
      ${a.err||a.sk?.bad||a.nb||a.dist?`<ul class="small lb-msgs">${lbMsgs({...a,mode:R.mode})}</ul>`:''}
      <div class="lb-v"><span class="small">Contour</span>${vb('c',true,'✓ juste')}${vb('c',false,'✗ faux')}</div>
      <div class="lb-v"><span class="small">Lignes</span>${vb('l',true,'✓ justes')}${vb('l',false,'✗ fausses')}</div>
      ${ref?`<p class="small lb-ref">Référence : G/D <b>${lbPct(ref.lr)}</b> · H/B <b>${lbPct(ref.tb)}</b>${lbGap(R)!=null?` · écart <b>${lbN(lbGap(R))}</b> pt`:''}${
        ref.manual?` <span class="muted">(${[ref.mc?'coins':'',ref.ml?'lignes':''].filter(Boolean).join(' et ')} corrigés à la main)</span>`:''}</p>`:''}
      ${lfHtml(R)}
      ${lqBtns(R)}
      ${R.v.c===false||R.v.l===false?`<div class="lb-v"><button type="button" class="btn btn-sm" data-lbfix>✏️ ${ref?.manual?'Reprendre la correction':'Corriger à la main'}</button></div>`:''}
    </div></li>`;
}
function lbList(){document.getElementById('lbList').innerHTML=LB.rows.map(lbRowHtml).join('');lbBindAll()}
function lbRow(i){const li=document.querySelector(`#lbList [data-lbi="${i}"]`);if(!li)return lbList();li.outerHTML=lbRowHtml(LB.rows[i],i);lbBind(i)}
function lbBindAll(){LB.rows.forEach((_,i)=>lbBind(i))}
function lbBind(i){
  const li=document.querySelector(`#lbList [data-lbi="${i}"]`),R=LB.rows[i];if(!li||!R.a)return;
  li.querySelector('[data-lbzoom]')?.addEventListener('click',()=>lbZoom(i));
  li.querySelector('[data-lbface]').onclick=()=>{R.face=R.face==='b'?'f':'b';R.faceSet=true;lbRow(i)};
  li.querySelectorAll('[data-lbv]').forEach(b=>b.onclick=()=>{const k=b.dataset.lbv[0],val=b.dataset.lbv[1]==='1';
    R.v[k]=R.v[k]===val?null:val;lbRef(R);lbRow(i);lbSum();
    if(R.v[k]===false&&!R.ref?.manual)lbFix(i,k==='c'||!!R.a.err?'c':'l')});
  li.querySelector('[data-lbfind]')?.addEventListener('click',()=>lfPick(i));
  li.querySelector('[data-lqgo]')?.addEventListener('click',()=>lqRun(i));
  li.querySelectorAll('[data-lqalt]').forEach(b=>b.onclick=()=>lfRun(i,R.find.aussi[+b.dataset.lqalt]));
  li.querySelector('[data-lbfix]')?.addEventListener('click',()=>lbFix(i,R.v.c===false||R.a.err?'c':'l'));
}
// référence : verdicts tous justes → la mesure automatique ; correction faite → la mesure corrigée ; sinon rien
function lbRef(R){
  if(R.ref?.manual&&!(R.v.c&&R.v.l))return;
  R.ref=R.v.c&&R.v.l&&!R.a.err&&R.a.lr!=null?{lr:R.a.lr,tb:R.a.tb,C:R.a.C,L:R.a.L,manual:false}:null;
}
// écart entre mesure automatique et référence, en points : moyenne des écarts G/D et H/B
function lbGap(R){
  const a=R.a,r=R.ref;if(!r||!a||a.err||a.lr==null||r.lr==null)return null;
  return(Math.abs(a.lr-r.lr)+Math.abs(a.tb-r.tb))/20;
}

/* ---------- correction à la main : outil des coins de l'app, puis éditeur des lignes de l'app ---------- */
// des coins ont bougé de plus d'un demi-pixel par rapport à ceux de la mesure automatique (aucun coin automatique : bougé)
const lbMoved=(C,A)=>!A||C.some((p,i)=>Math.hypot(p[0]-A[i][0],p[1]-A[i][1])>0.5);
async function lbFix(i,from){
  const R=LB.rows[i],ed=document.getElementById('lbEd'),box=document.getElementById('lbEdBox');
  const p=await lbPixels(R.file);if(p.err)return;const o=p.o;
  ed.hidden=false;document.body.classList.add('lb-noscroll');
  const close=()=>{ed.hidden=true;box.innerHTML='';GC=null;document.body.classList.remove('lb-noscroll');lbRow(i);lbSum()};
  const head=k=>`<div class="lb-edh"><b>${esc(R.name)}</b> — ${k} <button type="button" class="linkbtn" data-lbcancel>Annuler</button></div>`;
  // m : mesure sur les coins en cours ; mc : coins corrigés à la main ; L0 : lignes de départ (correction précédente sur les mêmes coins)
  const lines=(m,mc,L0)=>{
    if(m.err){box.innerHTML=head('lignes')+`<p class="gc-err">⚠ ${esc(t('gc_err_'+m.err))}</p><div class="gc-btns"><button type="button" class="btn" data-lbback>${
      esc(t('gc_back_corners'))}</button></div>`;box.querySelector('[data-lbcancel]').onclick=close;box.querySelector('[data-lbback]').onclick=()=>corners(m.C);return}
    // l'éditeur des lignes de l'app lit l'état en cours dans GC (face f, ligne choisie) : un état de vérification à une seule face
    const F={w:m.w,auto:{...m.L},L:{...(L0||m.L)},nb:m.nb,manual:true,show:true,sk:m.sk.bad,u:m.u,dist:m.dist};
    GC={mode:R.mode,step:'fa',sel:'il',f:F};
    box.innerHTML=head('les 4 lignes du cadre intérieur')+gcAdjustStep('f');
    gcEditorBind(box,box.querySelector('#gcCv'));
    box.querySelector('[data-lbcancel]').onclick=close;
    box.querySelectorAll('[data-gccorners]').forEach(b=>b.onclick=()=>corners(m.C));
    box.querySelector('[data-gcnext]').onclick=()=>{
      const L={...F.L},r=gcRatio(L),ml=GC_LINES.some(k=>Math.abs(L[k]-m.L[k])>1e-9);
      // coins « corrigés » seulement s'ils ont vraiment bougé ; lignes bougées → verdict « Lignes : fausses » (retour du 20 déc. : bilan à 0/1
      // alors que 7 photos avaient leurs lignes corrigées)
      R.ref={lr:r?.lr??null,tb:r?.tb??null,C:m.C,L,manual:true,mc:lbMoved(m.C,R.a.C),ml};if(ml)R.v.l=false;close()};
  };
  const corners=C=>{
    GC=null;box.innerHTML=head('les 4 coins de la carte')+'<div id="lbCorners" class="gc-corners"></div>';
    box.querySelector('[data-lbcancel]').onclick=close;
    cgCornerEditor(box.querySelector('#lbCorners'),o,C,Cn=>lines(lbMeasure(o,Cn,null,R.mode),true),{big:true});
  };
  const ref=R.ref?.manual?R.ref:null;
  if(from==='c'||!R.a.C)corners(ref?.C||R.a.C||R.a.C0||cgDefault(o.w,o.h));
  else lines(lbMeasure(o,ref?.C||R.a.C,null,R.mode),!!ref?.mc,ref?.L);
}

/* ---------- bilan et export ---------- */
// cartes reconnues sans rien taper : essayées, reconnues, non reconnues, en erreur, trouvées à la main, temps médian de la recherche
function lbReco(F){
  const ms=F.filter(f=>f.auto).map(f=>f.auto.ms),ok=F.filter(f=>!f.err);
  return{rN:F.length,rOk:ok.filter(f=>f.auto).length,rMain:ok.filter(f=>!f.auto).length,rErr:F.filter(f=>f.err==='panne').length,
    rKo:F.filter(f=>f.err&&f.err!=='panne').length,rMs:ms.length?Math.round(cgMedian(ms)):null};
}
function lbStats(){
  const rs=LB.rows.filter(R=>R.a),c=rs.filter(R=>R.v.c!=null),l=rs.filter(R=>R.v.l!=null),g=rs.map(lbGap).filter(x=>x!=null);
  const gl=rs.filter(R=>lbGap(R)!=null);
  return{n:LB.rows.length,done:rs.length,cOk:c.filter(R=>R.v.c).length,cN:c.length,lOk:l.filter(R=>R.v.l).length,lN:l.length,
    gap:g.length?g.reduce((a,b)=>a+b,0)/g.length:null,gapN:g.length,
    gLr:gl.length?gl.reduce((a,R)=>a+Math.abs(R.a.lr-R.ref.lr)/10,0)/gl.length:null,gTb:gl.length?gl.reduce((a,R)=>a+Math.abs(R.a.tb-R.ref.tb)/10,0)/gl.length:null,
    err:rs.filter(R=>R.a.err).length,...lbReco(rs.map(R=>R.find).filter(Boolean))};
}
function lbSum(){
  const s=lbStats(),el=document.getElementById('lbSum');if(!el)return;
  el.innerHTML=s.n?`<div class="lb-tiles">
    <div><span class="small muted">Photos</span><b data-lbs="n">${s.done}/${s.n}</b>${s.err?`<span class="small muted">${s.err} sans mesure</span>`:''}</div>
    <div><span class="small muted">Contours justes</span><b data-lbs="c">${s.cOk}/${s.cN}</b></div>
    <div><span class="small muted">Lignes justes</span><b data-lbs="l">${s.lOk}/${s.lN}</b></div>
    <div><span class="small muted">Écart moyen auto ↔ référence</span><b data-lbs="gap">${s.gap==null?'—':lbN(s.gap)+' pt'}</b>${
      s.gap==null?'':`<span class="small muted">G/D ${lbN(s.gLr)} · H/B ${lbN(s.gTb)} · ${s.gapN} photo${s.gapN>1?'s':''}</span>`}</div>${s.rN?`
    <div><span class="small muted">Cartes reconnues</span><b data-lbs="reco">${s.rOk}/${s.rN}</b><span class="small muted" data-lbs="recod">${[
      `${s.rKo} non reconnue${s.rKo>1?'s':''}`,s.rErr?`${s.rErr} en erreur`:'',s.rMain?`${s.rMain} à la main`:'',
      s.rMs==null?'':`${lbN(s.rMs/1000)} s par photo (médiane)`].filter(Boolean).join(' · ')}</span></div>`:''}</div>`
    :'<p class="small muted">Aucune photo pour l\'instant.</p>';
  const ex=document.querySelector('[data-lbexp]');if(ex)ex.disabled=!s.done||LB.busy;lqBar();
}
const lbR=x=>x==null?null:Math.round(x*1000)/1000;
const lbQ=C=>C?C.map(p=>p.map(lbR)):null;
const lbL=L=>L?Object.fromEntries(Object.entries(L).map(([k,v])=>[k,lbR(v)])):null;
// contenu du fichier exporté : nom de chaque photo, mode, face, mesure automatique, verdicts, référence ; aucune image
function lbData(){
  return{labo:1,app:LB.ver,date:new Date().toISOString(),bilan:lbStats(),photos:LB.rows.filter(R=>R.a).map(R=>{const a=R.a;
    return{fichier:R.name,mode:R.mode,face:R.face,taille:R.w?[R.w,R.h]:null,ms:a.ms,
      auto:a.err?{err:a.err,coins:lbQ(a.C0)}:{coins:lbQ(a.C),lignes:lbL(a.L),lr:a.lr,tb:a.tb,u:a.u,codes:lbCodes(a),biais:{ang:lbR(a.sk.ang),cotes:lbR(a.sk.side)},
        courbure:lbR(a.curve)},
      verdict:{contour:R.v.c,lignes:R.v.l},
      reference:R.ref?{coins:lbQ(R.ref.C),lignes:lbL(R.ref.L),lr:R.ref.lr,tb:R.ref.tb,main:R.ref.manual,coinsMain:!!R.ref.mc,lignesMain:!!R.ref.ml}:null,ecart:lbR(lbGap(R)),
      trouver:R.find?{carte:R.find.card?.id||null,auto:R.find.auto?{par:R.find.auto.par,ms:R.find.auto.ms,verifiees:R.find.auto.n||0}:null,err:R.find.err||null,coins:lbQ(R.find.C),points:R.find.n2??null,ressemblance:R.find.like??null,ms:R.find.ms??null,
        bord:R.find.bord?{lr:R.find.bord.lr,tb:R.find.bord.tb,u:R.find.bord.u,ms:R.find.bord.ms,cotes:Object.fromEntries(LE_S.map(k=>{const c=R.find.bord.cotes[k];
          return[k,{vu:c.vu,why:c.why||null,ecart:lbR(c.e),net:lbR(c.s),bordure:lbR(c.w)}]}))}:null}:null}})};
}
function lbExport(){
  const blob=new Blob([JSON.stringify(lbData(),null,1)],{type:'application/json'}),a=document.createElement('a');
  a.href=URL.createObjectURL(blob);a.download=`labo-gradation-${new Date().toISOString().slice(0,10)}.json`;
  document.body.appendChild(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},1000);
}

lbBoot();
