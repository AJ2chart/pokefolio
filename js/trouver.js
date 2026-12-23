'use strict';
/* ============ Trouver la carte par son illustration (lot 10a, 21 déc. 2026 ; dans l'app depuis le lot 14a ; briefs tri-gradation.md, moteur-dans-app.md) ============
   Entrée : une photo {d,w,h} (cgPixels) et l'image officielle de la carte. Sortie : les 4 coins de la carte sur la photo, ou un refus.
   1. position grossière : points communs AKAZE entre l'image et la photo réduite → homographie ;
   2. position fine : photo redressée dans le repère de l'image, points communs cherchés tout près de leur place → homographie corrigée ;
   3. contrôles : quadrilatère convexe, proportions, points répartis sur la carte, ressemblance de l'image redressée.
   Les coins sont ceux de l'IMPRESSION (l'image officielle reportée sur la photo), pas la découpe : ils ne donnent jamais un centrage (10b).
   OpenCV (≈ 4 Mo compressés) n'est chargé qu'à la première recherche, jamais à l'ouverture ; sw.js le garde ensuite (hors ligne).
   Utilisé par l'écran de gradation (gcNeo, js/gradation.js, lot 14c) et par le labo (labo/trouver.js). */

// changer de version : la même dans sw.js (OPENCV), vérifié par tests/sw_t.py
const LF_SRC='https://cdn.jsdelivr.net/npm/@techstark/opencv-js@4.11.0-release.1/dist/opencv.js';
const LF_SRI='sha384-oavEdO4ZHMHZLyB8LRX8Vmsn9BuESS2RmefVDvsZOcvAlEtuRiiUj4CZGMEL1fPU';
// max : grand côté de la photo cherchée ; W × H : image officielle ; near : écart permis au 2e passage (px) ; ok* : seuils d'acceptation
// (banc du 21 déc. : bonnes ≥ 219 points et ≥ 0,62 ; mauvaises ≤ 184 points et ≤ 0,50, jamais les deux ensemble)
const LF={okPts:150,okLike:0.58,okCells:15,max:800,W:360,H:495,near:11,ratio:0.8,px:4,th:0.002,thRef:0.002};
let LF_CV=null,LF_WAIT=null;

// OpenCV, chargé une seule fois ; un échec (réseau, empreinte) se retente au prochain appui
function lfLoad(){
  return LF_WAIT||=(async()=>{
    await new Promise((ok,ko)=>{const e=document.createElement('script');e.src=LF_SRC;e.integrity=LF_SRI;e.crossOrigin='anonymous';
      e.onload=ok;e.onerror=()=>{e.remove();ko(new Error('OpenCV non chargé'))};document.head.appendChild(e)});
    let c=window.cv;if(c instanceof Promise)c=await c;else if(!c.Mat)await new Promise(r=>{c.onRuntimeInitialized=r});
    LF_CV=c;
  })().catch(e=>{LF_WAIT=null;throw e});
}

// matrices OpenCV rendues à la fin quoi qu'il arrive (la mémoire de WebAssembly n'est pas ramassée toute seule)
function lfScope(fn){const bag=[],k=m=>(bag.push(m),m);try{return fn(k)}finally{for(const m of bag)try{m.delete()}catch(_){}}}

function lfGray(k,o,w,h){
  const cv=LF_CV,m=k(cv.matFromImageData({data:o.d,width:o.w,height:o.h})),g=k(new cv.Mat());
  cv.cvtColor(m,g,cv.COLOR_RGBA2GRAY);
  if(w===o.w&&h===o.h)return g;
  const r=k(new cv.Mat());cv.resize(g,r,new cv.Size(w,h),0,0,cv.INTER_AREA);return r;
}
function lfClahe(k,g){const cv=LF_CV,c=k(new cv.CLAHE(3,new cv.Size(8,8))),r=k(new cv.Mat());c.apply(g,r);return r}
// points et descripteurs ; les descripteurs restent une matrice (à rendre par l'appelant)
function lfPoints(k,g,th){
  const cv=LF_CV,a=k(new cv.AKAZE()),v=k(new cv.KeyPointVector()),no=k(new cv.Mat()),d=k(new cv.Mat());
  a.setThreshold(th);   // réglages passés au constructeur : plantage d'OpenCV 4.11 près des bords
  a.detectAndCompute(g,no,v,d);
  const p=[];for(let i=0;i<v.size();i++){const q=v.get(i).pt;p.push([q.x,q.y])}
  return{p,d};
}
const lfApply=(H,x,y)=>{const z=H[6]*x+H[7]*y+H[8];return[(H[0]*x+H[1]*y+H[2])/z,(H[3]*x+H[4]*y+H[5])/z]};
function lfHomo(k,A,B){
  const cv=LF_CV,n=A.length;if(n<8)return null;
  const a=k(cv.matFromArray(n,1,cv.CV_32FC2,A.flat())),b=k(cv.matFromArray(n,1,cv.CV_32FC2,B.flat())),mask=k(new cv.Mat());
  const H=k(cv.findHomography(a,b,cv.USAC_MAGSAC,LF.px,mask,5000,0.999));
  if(H.empty())return null;
  const h=[...H.data64F],inl=[];for(let i=0;i<n;i++)if(mask.data[i])inl.push(i);
  return{h,inl};
}

// image officielle préparée une fois : {p, desc (matrice gardée), g (gris normalisé)}
function lfRef(o){
  return lfScope(k=>{const g=lfGray(k,o,LF.W,LF.H),e=lfClahe(k,g),r=lfPoints(k,e,LF.thRef);return{p:r.p,desc:r.d.clone(),g:e.clone()}});
}
const lfFree=R=>{R.desc.delete();R.g.delete()};

// ressemblance (−1 à 1) de l'image officielle et de la photo redressée : corrélation case par case, puis quart le
// moins ressemblant : la médiane laissait passer une autre carte au même cadre (deux Noctali de Neo Discovery : 0,84)
function lfLike(k,a,b){
  const cv=LF_CV,nx=6,ny=8,out=[],w=Math.floor(LF.W/nx),h=Math.floor(LF.H/ny);
  const A=k(new cv.Mat()),B=k(new cv.Mat()),s=new cv.Size(0,0);cv.GaussianBlur(a,A,s,2.5);cv.GaussianBlur(b,B,s,2.5);
  const da=A.data,db=B.data;
  for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){
    let n=0,sa=0,sb=0,aa=0,bb=0,ab=0;
    for(let y=j*h;y<(j+1)*h;y+=2)for(let x=i*w;x<(i+1)*w;x+=2){const u=da[y*LF.W+x],v=db[y*LF.W+x];n++;sa+=u;sb+=v;aa+=u*u;bb+=v*v;ab+=u*v}
    const va=aa-sa*sa/n,vb=bb-sb*sb/n;out.push(va>0&&vb>0?(ab-sa*sb/n)/Math.sqrt(va*vb):0);
  }
  out.sort((x,y)=>x-y);return Math.round(out[out.length>>2]*100)/100;
}
// quadrilatère plausible : convexe, dans le bon sens, ni minuscule ni aplati
function lfShape(C){
  let s=0;for(let i=0;i<4;i++){const a=C[i],b=C[(i+1)%4],c=C[(i+2)%4],z=(b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0]);if(!(z>0))return false;s+=a[0]*b[1]-a[1]*b[0]}
  const L=i=>Math.hypot(C[i][0]-C[(i+1)%4][0],C[i][1]-C[(i+1)%4][1]),w=(L(0)+L(2))/2,h=(L(1)+L(3))/2;
  return s/2>6000&&w/h>0.3&&w/h<1.3&&Math.min(L(0),L(2))/Math.max(L(0),L(2))>0.5&&Math.min(L(1),L(3))/Math.max(L(1),L(3))>0.5;
}

// photo préparée : gris en pleine taille, points de la photo réduite (matrices rangées dans k)
function lfPhoto(k,o){
  const cv=LF_CV,sc=Math.min(1,LF.max/Math.max(o.w,o.h)),full=lfGray(k,o,o.w,o.h),g=k(new cv.Mat());
  cv.resize(full,g,new cv.Size(Math.round(o.w*sc),Math.round(o.h*sc)),0,0,cv.INTER_AREA);
  return{full,sc,P:lfPoints(k,lfClahe(k,g),LF.th)};
}
// carte d'image R cherchée dans la photo o (ph : photo déjà préparée, pour essayer plusieurs cartes)
function lfFind(o,R,ph=null){
  return lfScope(k=>{
    const cv=LF_CV,t0=performance.now(),{full,sc,P}=ph||lfPhoto(k,o),t1=performance.now(),info={np:P.p.length};
    if(P.p.length<12)return{err:'points',...info,ms:Math.round(performance.now()-t0)};
    const m=k(new cv.BFMatcher(cv.NORM_HAMMING,false)),vv=k(new cv.DMatchVectorVector());m.knnMatch(R.desc,P.d,vv,2);
    const A=[],B=[];
    for(let i=0;i<vv.size();i++){const q=k(vv.get(i));if(q.size()<2)continue;const a=q.get(0),b=q.get(1);if(a.distance<LF.ratio*b.distance){A.push(R.p[a.queryIdx]);B.push(P.p[a.trainIdx])}}
    let H=lfHomo(k,A,B);info.n1=H?H.inl.length:0;info.t1=Math.round(t1-t0);info.t2=Math.round(performance.now()-t0);
    const quad=M=>[[0,0],[LF.W,0],[LF.W,LF.H],[0,LF.H]].map(c=>lfApply(M,c[0],c[1]));
    if(!H||!lfShape(quad(H.h)))return{err:'forme',...info,ms:Math.round(performance.now()-t0)};
    // position en pixels de la photo d'origine
    let M=H.h.map((v,i)=>i<6?v/sc:v),like=0,n2=0,cells=0;
    for(let it=0;it<2;it++){
      const Mm=k(cv.matFromArray(3,3,cv.CV_64F,M)),W=k(new cv.Mat());
      cv.warpPerspective(full,W,Mm,new cv.Size(LF.W,LF.H),cv.INTER_LINEAR|cv.WARP_INVERSE_MAP,cv.BORDER_REPLICATE);
      const e=lfClahe(k,W);like=lfLike(k,R.g,e);
      if(it)break;
      const Q=lfPoints(k,e,LF.th),a2=[],b2=[];if(Q.p.length<12)break;
      const v2=k(new cv.DMatchVectorVector());m.knnMatch(R.desc,Q.d,v2,3);
      for(let i=0;i<v2.size();i++){const q=k(v2.get(i));for(let j=0;j<q.size();j++){const d=q.get(j),x=R.p[d.queryIdx],y=Q.p[d.trainIdx];
        if(Math.hypot(x[0]-y[0],x[1]-y[1])<LF.near){a2.push(x);b2.push(y);break}}}
      const F=lfHomo(k,a2,b2);if(!F)break;
      n2=F.inl.length;const seen=new Set(F.inl.map(i=>Math.floor(a2[i][0]/LF.W*4)+4*Math.floor(a2[i][1]/LF.H*5)));cells=seen.size;
      const C2=quad(F.h),far=Math.max(...C2.map((c,i)=>Math.hypot(c[0]-[0,LF.W,LF.W,0][i],c[1]-[0,0,LF.H,LF.H][i])));
      info.far=Math.round(far);
      if(far>60)break;
      const X=M,Y=F.h,Z=[];for(let r=0;r<3;r++)for(let c=0;c<3;c++)Z.push(X[r*3]*Y[c]+X[r*3+1]*Y[c+3]+X[r*3+2]*Y[c+6]);M=Z;
    }
    const C=quad(M),r={C,H:M,n2,cells,like,...info,ms:Math.round(performance.now()-t0)};
    if(!lfShape(C))r.err='forme';else if(n2<LF.okPts||cells<LF.okCells||like<LF.okLike)r.err='autre';
    return r;
  });
}

// pixels d'une image officielle : lus seulement si le site l'autorise (CORS), sinon l'image échoue ici
async function lfPix(url){
  const i=new Image();i.crossOrigin='anonymous';
  await new Promise((ok,ko)=>{i.onload=ok;i.onerror=()=>ko(new Error('image officielle illisible'));i.src=url});
  // dos de carte servi par Scrydex à la place d'une image absente (mêmes tailles que pfImgLoad)
  if(url.includes('scrydex')&&['367x511','640x892','245x341'].includes(i.naturalWidth+'x'+i.naturalHeight))throw new Error('pas d\'image officielle');
  return cgPixels(i,2000);
}
async function lfRefFrom(url){
  const o=await lfPix(url);return{...lfRef(o),bord:leRef(o),img:o};   // bord : pour le vrai bord et le centrage (js/bord.js) ; img : pour le blanc imprimé (gcHot)
}
