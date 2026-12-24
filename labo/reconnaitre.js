'use strict';
/* ============ Labo : reconnaître la carte sans rien taper (lot 10c, 22 déc. 2026 ; brief docs/briefs/tri-gradation.md) ============
   1. candidates : empreinte d'image du scan (tools/phash.mjs, tables hashes/ + labo/empreintes.json pour les promos), calculée tout autour du
      contour trouvé par le moteur actuel, donc même un peu faux (lqNear) ; le texte ne sert pas, il est illisible sous plastique ;
   2. secours, si rien n'est prouvé : empreinte calculée à toutes les places et tailles possibles dans la photo, sans contour (lqAll) ;
   3. preuve : chaque candidate est cherchée par son illustration (lfFind, js/trouver.js) ; seule une carte acceptée là est annoncée.
   Aucune carte acceptée → « non reconnue », recherche à la main. */

// max : grand côté de la photo réduite ; marge : photo gardée autour du contour ; near / all : candidates vérifiées, par lots
// de, taille, pas : hauteur de carte la plus petite (part de la place disponible), finesse des tailles et des places (part de la carte) ;
// fin : candidates dont la place est affinée
const LQ={max:420,marge:0.16,near:[3,3],de:0.42,taille:0.06,pas:0.06,fin:120,all:[4,4,4]};
let LQ_T=null;

// photo en gris réduite, sommes cumulées : moyenne d'un rectangle en 4 lectures
function lqSum(o){
  const k=Math.max(1,Math.max(o.w,o.h)/LQ.max),w=Math.floor(o.w/k),h=Math.floor(o.h/k),g=new Float32Array(w*h),n=new Uint16Array(w*h);
  for(let y=0;y<o.h;y++){const Y=Math.min(h-1,Math.floor(y/k));for(let x=0;x<o.w;x++){
    const X=Math.min(w-1,Math.floor(x/k)),i=(y*o.w+x)*4,j=Y*w+X;g[j]+=0.299*o.d[i]+0.587*o.d[i+1]+0.114*o.d[i+2];n[j]++}}
  const W=w+1,S=new Float64Array(W*(h+1));
  for(let y=0;y<h;y++){let r=0;for(let x=0;x<w;x++){r+=g[y*w+x]/n[y*w+x];S[(y+1)*W+x+1]=S[y*W+x+1]+r}}
  return{S,W,w,h};
}
// vignette 32 × 32 d'une zone (parts de la carte) de la carte posée en (x, y), taille cw × ch
function lqThumb(I,x,y,cw,ch,[a,b,c,d],out){
  const{S,W,w,h}=I,N=32,X=new Int32Array(N+1),fx=new Float32Array(N+1);
  for(let i=0;i<=N;i++){const v=Math.max(0,Math.min(w-0.001,x+cw*(a+(b-a)*i/N)));X[i]=v;fx[i]=v-X[i]}
  let prev=null;
  for(let j=0;j<=N;j++){
    const v=Math.max(0,Math.min(h-0.001,y+ch*(c+(d-c)*j/N))),Y=v|0,f=v-Y,row=new Float64Array(N+1),p=Y*W,q=p+W;
    for(let i=0;i<=N;i++){const u=X[i],e=fx[i];row[i]=(S[p+u]*(1-e)+S[p+u+1]*e)*(1-f)+(S[q+u]*(1-e)+S[q+u+1]*e)*f}
    if(prev)for(let i=0;i<N;i++)out[(j-1)*N+i]=row[i+1]-row[i]-prev[i+1]+prev[i];
    prev=row;
  }
  return out;
}
const lqBits=n=>{n-=n>>>1&0x55555555;n=(n&0x33333333)+(n>>>2&0x33333333);return Math.imul(n+(n>>>4)&0x0f0f0f0f,0x01010101)>>>24};
// tables d'empreintes : {ids, F (4 mots de 32 bits par carte)}
function lqTable(h){
  const ids=Object.keys(h),F=new Uint32Array(ids.length*4);
  ids.forEach((id,i)=>{for(let k=0;k<4;k++)F[i*4+k]=parseInt(h[id].slice(k*8,k*8+8),16)});return{ids,F};
}
// distance de chaque carte à une place : garde la meilleure de chacune
function lqPlace(I,T,mod,B,x,y,cw,ch){
  const R=mod.REGIONS.pk,F=T.F,h=mod.phash32(lqThumb(I,x,y,cw,ch,R.full,B.t))+mod.phash32(lqThumb(I,x,y,cw,ch,R.art,B.t));
  const a=parseInt(h.slice(0,8),16),b=parseInt(h.slice(8,16),16),c=parseInt(h.slice(16,24),16),d=parseInt(h.slice(24),16);
  if(B.one!=null){const j=B.one*4;return lqBits(F[j]^a)+lqBits(F[j+1]^b)+lqBits(F[j+2]^c)+lqBits(F[j+3]^d)}
  for(let i=0,j=0;i<B.s.length;i++,j+=4){
    const s1=lqBits(F[j]^a)+lqBits(F[j+1]^b);if(s1>=B.s[i])continue;
    const s=s1+lqBits(F[j+2]^c)+lqBits(F[j+3]^d);if(s<B.s[i]){B.s[i]=s;B.at[i]=[x,y,cw,ch]}
  }
}
const lqNew=(T,one)=>({s:new Uint8Array(T.ids.length).fill(255),at:new Array(T.ids.length),t:new Float32Array(1024),one});
const lqTop=(T,B,n)=>[...B.s.keys()].sort((a,b)=>B.s[a]-B.s[b]).slice(0,n).map(i=>({i,id:T.ids[i],s:B.s[i],at:B.at[i]}));

// 1. autour d'un contour C de la photo : carte redressée avec une marge, 144 cadres un peu plus grands, plus petits ou décalés
function lqNear(o,C,T,mod){
  const g=LQ.marge,H=cgHomography(C,1,1);if(!H)return[];
  const V=cgWarp(o,[[-g,-g],[1+g,-g],[1+g,1+g],[-g,1+g]].map(([a,b])=>H(a,b)),Math.round(252*(1+2*g)),Math.round(352*(1+2*g)));if(!V)return[];
  const I=lqSum(V),B=lqNew(T),W=I.w/(1+2*g),h=I.h/(1+2*g);
  for(const sx of[0.92,0.96,1,1.04])for(const sy of[0.92,0.96,1,1.04])for(const dx of[-0.04,0,0.04])for(const dy of[-0.04,0,0.04])
    lqPlace(I,T,mod,B,I.w/2+dx*W-W*sx/2,I.h/2+dy*h-h*sy/2,W*sx,h*sy);
  return lqTop(T,B,LQ.near.reduce((a,b)=>a+b));
}
// 2. toutes les places d'une carte droite dans la photo, puis place affinée des meilleures candidates
function lqAll(o,T,mod){
  const b=gcBars(o);if(b)o={d:o.d.subarray(b.y0*o.w*4,b.y1*o.w*4),w:o.w,h:b.y1-b.y0};   // bandes noires d'une capture d'écran
  const I=lqSum(o),B=lqNew(T),H=Math.min(I.h,I.w*88/63);
  const steps=(room,size)=>{const m=size*0.03,a=Math.min(-m,room),b=Math.max(room+m,0),k=Math.max(1,Math.ceil((b-a)/(size*LQ.pas)));return Array.from({length:k+1},(_,i)=>a+(b-a)*i/k)};
  for(let ch=H*1.06;ch>H*LQ.de;ch*=1-LQ.taille){const cw=ch*63/88;for(const y of steps(I.h-ch,ch))for(const x of steps(I.w-cw,cw))lqPlace(I,T,mod,B,x,y,cw,ch)}
  const L=lqTop(T,B,LQ.fin);
  for(const c of L){
    const b=lqNew({ids:[]},c.i);
    for(const k of[0.03,0.015])for(const[ux,uy,uw,uh]of[[1,0,0,0],[-1,0,0,0],[0,1,0,0],[0,-1,0,0],[-1,-1,2,2],[1,1,-2,-2],[-1,0,2,0],[1,0,-2,0],[0,-1,0,2],[0,1,0,-2]]){
      const[x,y,w,h]=c.at,q=[x+ux*k*w,y+uy*k*h,w+uw*k*w,h+uh*k*h],s=lqPlace(I,T,mod,b,...q);if(s<c.s){c.s=s;c.at=q}}
  }
  return L.sort((a,b)=>a.s-b.s).slice(0,LQ.all.reduce((a,b)=>a+b));
}

// tables et code des empreintes, chargés une seule fois (≈ 0,5 Mo compressé) ; cartes du jeu Pocket (numériques) écartées
function lqLoad(){
  return LQ_T||=(async()=>{
    const js=async u=>{const r=await fetch(u);if(!r.ok)throw new Error('empreintes non chargées');return r.json()};
    const[mod,a,b]=await Promise.all([import(new URL('tools/phash.mjs',document.baseURI).href),js('hashes/pk-fr.json'),js('labo/empreintes.json')]);
    const h={...b.h,...a.h};for(const id in h)if(/^([A-C]\d|P-[A-C])/.test(id))delete h[id];
    return{mod,T:lqTable(h),u:b.u};
  })().catch(e=>{LQ_T=null;throw e});
}
// nom et image officielle d'une candidate
async function lqCard(id,u){
  if(id===LF_DOS.id)return LF_DOS;
  const r=await fetch(LF_API+'/'+encodeURIComponent(id));if(!r.ok)throw new Error('carte illisible ('+r.status+')');
  return lfCard(await r.json(),u[id]);
}
// candidates vérifiées par l'illustration, lot par lot ; la plus ressemblante du premier lot où une carte est acceptée
// {card, F (réponse de lfFind), ref (bord), aussi : autres cartes acceptées (même illustration), n : vérifiées} ; réseau en panne partout : erreur
async function lqProve(o,L,lots,u,seen,st){
  for(let k=0,n=0;k<lots.length;n+=lots[k++]){
    const lot=L.slice(n,n+lots[k]).filter(c=>!seen.has(c.id));if(!lot.length)continue;
    lot.forEach(c=>seen.add(c.id));
    const all=await Promise.allSettled(lot.map(async c=>{const card=await lqCard(c.id,u);return{card,ref:await lfRefFrom(card.url)}}));
    const R=all.map(x=>x.value||(st.ko=(st.ko||0)+1,null)).filter(Boolean);
    st.n=(st.n||0)+R.length;
    try{
      const ok=lfScope(m=>{const ph=lfPhoto(m,o);return R.map(r=>({...r,F:lfFind(o,r.ref,ph)}))}).filter(r=>!r.F.err).sort((a,b)=>b.F.like-a.F.like);
      if(ok.length)return{card:ok[0].card,F:ok[0].F,bord:ok[0].ref.bord,aussi:ok.slice(1).map(r=>r.card)};
    }finally{R.forEach(r=>lfFree(r.ref))}
  }
  return null;
}
// photo o, contour C du moteur actuel (null s'il n'y en a pas) → carte prouvée ou null ; st : détail pour l'affichage et le banc
async function lqFind(o,C,st={}){
  const{mod,T,u}=await lqLoad(),seen=new Set(),t0=performance.now(),tick=()=>new Promise(r=>setTimeout(r,0));
  const end=(r,par)=>{st.par=par;st.ms=Math.round(performance.now()-t0);return r};
  if(C){const L=st.near=lqNear(o,C,T,mod);const r=await lqProve(o,L,LQ.near,u,seen,st);if(r)return end(r,'contour')}
  await tick();const L=st.all=lqAll(o,T,mod),r=await lqProve(o,L,LQ.all,u,seen,st);
  if(!r&&st.ko&&!st.n)throw new Error('images officielles non chargées (réseau ?)');
  return end(r,r?'partout':null);
}

/* ---------- bouton et résultat sur une ligne du labo ---------- */
async function lqRun(i){
  const R=LB.rows[i];if(R.reco)return;
  const say=s=>{R.reco=s;if(LB.rows[i]===R)lbRow(i);return new Promise(r=>setTimeout(r,30))};
  try{
    await say(LF_CV&&LQ_T?'Recherche de la carte…':'Premier chargement (environ 5 Mo, une seule fois)…');
    await Promise.all([lfLoad(),lqLoad()]);await say('Recherche de la carte…');
    const p=await lbPixels(R.file);if(p.err)throw new Error('photo illisible');
    const st={},r=await lqFind(p.o,R.q,st),auto={par:st.par,ms:st.ms,n:st.n,ko:st.ko||0};
    R.find=r?{card:{id:r.card.id,name:r.card.name},low:r.card.low||r.card.url,aussi:r.aussi,auto,...r.F,bord:lfEdges(p.o,r.F.H,r.bord)}:{card:null,err:'inconnue',auto};
  }catch(e){R.find={card:null,err:'panne',msg:typeof e==='number'?'erreur OpenCV':e.message}}
  R.reco=null;if(LB.rows[i]===R){lbRow(i);lbSum()}
}
/* ---------- « Tout reconnaître » (lot 15a, 24 déc. 2026) : le bouton de chaque ligne, appuyé pour toutes les photos l'une après l'autre ---------- */
let LQ_RUN=null;   // en cours : {k, n, stop, load} ; null sinon
// reste à faire : jamais essayée, ou en erreur (réseau…) ; une photo illisible ou vraiment non reconnue donnerait la même réponse
const lqTodo=R=>!!R.a&&(!R.find||!!R.find.err&&!/^(read|heic)$/.test(R.a.err||'')&&(R.find.err!=='inconnue'||R.find.auto.ko>0));
async function lqAllRun(){
  if(LQ_RUN){LQ_RUN.stop=true;lqBar();return}
  if(LB.busy)return;
  const L=LB.rows.filter(lqTodo),n=LB.rows.length,done=n-L.length,run=LQ_RUN={k:0,n,stop:false,load:false};
  for(const[j,R]of L.entries()){
    const i=LB.rows.indexOf(R);if(run.stop||i<0)break;   // « Arrêter », ou « Tout effacer » en route
    if(R.reco||!lqTodo(R))continue;   // déjà lancée ou trouvée par sa ligne entre-temps
    run.k=done+j+1;run.load=!(LF_CV&&LQ_T);lqBar();await lqRun(i);
  }
  LQ_RUN=null;lqBar();
}
// bouton et avancement, changés sur place : redessinés, un appui sur « Arrêter » au changement de photo se perdrait
function lqBar(){
  const b=document.querySelector('[data-lqall]'),st=document.getElementById('lqSt');if(!b)return;
  const r=LQ_RUN,n=LB.rows.filter(lqTodo).length,again=LB.rows.some(R=>R.find);
  b.textContent=r?'⏹ Arrêter':'🎯 Tout reconnaître';b.disabled=r?r.stop:LB.busy||!n;
  st.textContent=r?`${r.k} / ${r.n} · ${r.stop?'arrêt après cette photo…'
    :r.load?'premier chargement (environ 5 Mo, une seule fois)…':'recherche de la carte…'}`
    :n&&again&&!LB.busy?`Reste ${n} photo${n>1?'s':''} à reconnaître : un nouvel appui sur « Tout reconnaître » reprend ici.`:'';
}
const lqBtns=R=>R.reco?`<p class="small" role="status"><span class="spin"></span> ${esc(R.reco)}</p>`
  :`<div class="lb-v"><button type="button" class="btn btn-sm" data-lqgo>🎯 Reconnaître la carte</button>
    <button type="button" class="linkbtn" data-lbfind>${R.find&&!R.find.err?'Pas la bonne ? ':''}Chercher à la main</button></div>`;
// image officielle à comparer d'un coup d'œil ; cartes à la même illustration (réimpressions) : un appui pour changer
function lqHtml(R){
  const F=R.find;if(!F.auto||F.err)return'';
  return `<div class="lq-res"><img alt="Image officielle : ${esc(F.card.name)}" src="${esc(F.low)}"><p class="small"><span class="muted">Reconnue sans rien taper en ${lbN(F.auto.ms/1000)} s</span>${
    F.aussi.length?`<br>Même illustration, à vérifier avec le numéro : ${F.aussi.map((c,k)=>`<button type="button" class="chip" data-lqalt="${k}">${esc(c.name)} (${esc(c.id)})</button>`).join(' ')}`:''}</p></div>`;
}
