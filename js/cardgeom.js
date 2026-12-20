'use strict';
/* ============ géométrie de la carte, commune au scan et à « Vérifier pour la gradation » (2 déc. 2026) ============
   Canvas seulement, aucune bibliothèque (pas d'OpenCV) : où est la carte dans la photo (4 coins), homographie, carte redressée
   aux proportions exactes 63 × 88 mm, netteté et reflets. Fonctions pures sur des pixels RVBA {d, w, h}, testées par
   tests/gradation_t.py et tests/scan_document_t.py. Aucune photo n'est gardée ni envoyée.
   - cgFindCard : carte sur un fond uni (couleur du fond = tour de la photo), très précise : la gradation l'utilise seule.
   - cgDetect   : détection par les bords (gradient, lignes dominantes, quadrilatère aux proportions d'une carte) : marche aussi
                  sur un fond à motifs ou en bois, écarte un toploader autour de la carte ; utilisée par le scan (aperçu et photo).
   - cgCornerEditor : les 4 coins déplaçables au doigt (loupe) ou au clavier, quand la carte n'est pas trouvée ou à la demande. */
const CG_RATIO=63/88;
/* ---------- analyse d'image (fonctions pures sur des pixels RVBA, testées par tests/gradation_t.py) ---------- */
function cgMedian(a){const s=Float64Array.from(a).sort();return s.length?s[s.length>>1]:0}
// couleur interpolée au point (x, y) d'une image {d, w, h} (coordonnées continues : le centre du pixel i est à i + 0,5)
function cgAt(o,x,y,out){
  x-=0.5;y-=0.5;const x0=Math.max(0,Math.min(o.w-2,Math.floor(x))),y0=Math.max(0,Math.min(o.h-2,Math.floor(y)));
  const fx=Math.max(0,Math.min(1,x-x0)),fy=Math.max(0,Math.min(1,y-y0)),i=(y0*o.w+x0)*4,j=i+o.w*4,d=o.d;
  for(let c=0;c<3;c++)out[c]=(d[i+c]*(1-fx)+d[i+4+c]*fx)*(1-fy)+(d[j+c]*(1-fx)+d[j+4+c]*fx)*fy;
  return out;
}
const cgDist=(a,b)=>Math.abs(a[0]-b[0])+Math.abs(a[1]-b[1])+Math.abs(a[2]-b[2]);
// où est la carte ? fond = couleur médiane du tour de la photo ; masque des pixels éloignés du fond (seuil d'Otsu) ; plus grande
// tache ; ses 4 coins (points extrêmes en diagonale), précisés ensuite par un ajustement de droite sur chaque bord.
function cgFindCard(o){
  const S=Math.max(1,Math.max(o.w,o.h)/420),w=Math.max(8,Math.floor(o.w/S)),h=Math.max(8,Math.floor(o.h/S)),px=[0,0,0];
  const small=new Uint8ClampedArray(w*h*3);
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){cgAt(o,(x+0.5)*S,(y+0.5)*S,px);const k=(y*w+x)*3;small[k]=px[0];small[k+1]=px[1];small[k+2]=px[2]}
  const ring=[[],[],[]],bw=Math.max(1,Math.round(Math.min(w,h)*0.02));
  for(let y=0;y<h;y++)for(let x=0;x<w;x++)if(x<bw||y<bw||x>=w-bw||y>=h-bw){const k=(y*w+x)*3;for(let c=0;c<3;c++)ring[c].push(small[k+c])}
  const bg=ring.map(cgMedian);
  const dist=new Float32Array(w*h),hist=new Float64Array(766);
  for(let i=0;i<w*h;i++){const k=i*3,v=Math.abs(small[k]-bg[0])+Math.abs(small[k+1]-bg[1])+Math.abs(small[k+2]-bg[2]);dist[i]=v;hist[Math.min(765,Math.round(v))]++}
  // seuil : nettement au-dessus des écarts du fond lui-même (95e centile du tour de la photo) — pas d'Otsu, qui séparait parfois
  // la bordure de l'illustration au lieu du fond de la carte (verso brun sur fond sombre)
  const rd=[];for(let y=0;y<h;y++)for(let x=0;x<w;x++)if(x<bw||y<bw||x>=w-bw||y>=h-bw)rd.push(dist[y*w+x]);
  rd.sort((a,b)=>a-b);const thr=Math.min(120,Math.max(35,rd[Math.floor(rd.length*0.95)]*1.6+15));void hist;
  const lab=new Int32Array(w*h).fill(-1),stack=new Int32Array(w*h);let bestN=0,bestL=-1,lid=0;
  for(let s=0;s<w*h;s++){
    if(lab[s]!==-1||dist[s]<=thr)continue;
    let n=0,top=0;stack[top++]=s;lab[s]=lid;
    while(top){const i=stack[--top];n++;const x=i%w,y=(i/w)|0;
      for(const j of [x>0?i-1:-1,x<w-1?i+1:-1,y>0?i-w:-1,y<h-1?i+w:-1])if(j>=0&&lab[j]===-1&&dist[j]>thr){lab[j]=lid;stack[top++]=j}}
    if(n>bestN){bestN=n;bestL=lid}lid++;
  }
  if(bestL<0||bestN<w*h*0.01)return{err:'cut'};
  // orientation de la tache (moments d'ordre 2), puis coins = points extrêmes en diagonale dans ce repère : marche aussi
  // pour une carte nettement tournée
  let mx=0,my=0,touch=0;
  for(let i=0;i<w*h;i++)if(lab[i]===bestL){mx+=i%w+0.5;my+=((i/w)|0)+0.5}
  mx/=bestN;my/=bestN;let m20=0,m02=0,m11=0;
  for(let i=0;i<w*h;i++)if(lab[i]===bestL){const x=i%w+0.5-mx,y=((i/w)|0)+0.5-my;m20+=x*x;m02+=y*y;m11+=x*y}
  const th=0.5*Math.atan2(2*m11,m20-m02),ca=Math.cos(th),sa=Math.sin(th);
  let ex=[[0,0,Infinity],[0,0,-Infinity],[0,0,-Infinity],[0,0,Infinity]];   // min(a+b), max(a−b), max(a+b), min(a−b)
  for(let i=0;i<w*h;i++){if(lab[i]!==bestL)continue;const x=i%w+0.5,y=((i/w)|0)+0.5;
    if(x<1.5||y<1.5||x>w-1.5||y>h-1.5)touch++;
    const a=(x-mx)*ca+(y-my)*sa,b=-(x-mx)*sa+(y-my)*ca;
    if(a+b<ex[0][2])ex[0]=[x,y,a+b];if(a-b>ex[1][2])ex[1]=[x,y,a-b];if(a+b>ex[2][2])ex[2]=[x,y,a+b];if(a-b<ex[3][2])ex[3]=[x,y,a-b]}
  const area=bestN/(w*h);
  let C=cgOrder(ex.map(p=>[p[0]*S,p[1]*S]));
  if(touch>Math.max(4,(w+h)*0.02))return{err:'cut',area};
  C=cgOrder(cgRefine(o,C,bg,S,thr)||C);
  const m=Math.min(o.w,o.h)*0.004;
  if(C.some(([x,y])=>!(x>m&&y>m&&x<o.w-m&&y<o.h-m)))return{err:'cut',area};
  if(area<0.18)return{err:'small',area,corners:C,bg};
  return{corners:C,bg,area};
}
// 4 coins → ordre haut-gauche, haut-droit, bas-droit, bas-gauche de la carte en portrait : sens horaire à l'écran, le premier côté
// est un petit côté (63 mm), celui du haut (la photo est prise la carte à l'endroit, ou couchée : on prend le petit côté le plus haut)
function cgOrder(P){
  const cx=P.reduce((a,p)=>a+p[0],0)/4,cy=P.reduce((a,p)=>a+p[1],0)/4;
  const Q=[...P].sort((p,q)=>Math.atan2(p[1]-cy,p[0]-cx)-Math.atan2(q[1]-cy,q[0]-cx));
  const len=i=>Math.hypot(Q[(i+1)%4][0]-Q[i][0],Q[(i+1)%4][1]-Q[i][1]);
  const sh=len(0)+len(2)<len(1)+len(3)?[0,2]:[1,3];
  const top=sh.reduce((b,i)=>(Q[i][1]+Q[(i+1)%4][1])<(Q[b][1]+Q[(b+1)%4][1])?i:b);
  return[0,1,2,3].map(k=>Q[(top+k)%4]);
}
// chaque bord : 60 profils perpendiculaires, passage carte → fond au demi-contraste (au dixième de pixel), droite ajustée
// en écartant les points aberrants, puis les 4 coins = intersections des droites voisines
function cgRefine(o,C,bg,S,thr){
  const cx=C.reduce((a,p)=>a+p[0],0)/4,cy=C.reduce((a,p)=>a+p[1],0)/4,lines=[],px=[0,0,0];
  for(let s=0;s<4;s++){
    const P=C[s],Q=C[(s+1)%4],dx=Q[0]-P[0],dy=Q[1]-P[1],len=Math.hypot(dx,dy);if(len<10)return null;
    let nx=dy/len,ny=-dx/len;const mx=(P[0]+Q[0])/2,my=(P[1]+Q[1])/2;if((mx-cx)*nx+(my-cy)*ny<0){nx=-nx;ny=-ny}
    const R=Math.max(6,S*3),pts=[];
    for(let k=0;k<60;k++){const tt=0.12+0.76*k/59,bx=P[0]+dx*tt,by=P[1]+dy*tt,N=Math.ceil(R*4),prof=new Float32Array(2*N+1);
      for(let i=-N;i<=N;i++){cgAt(o,bx+nx*i/2,by+ny*i/2,px);prof[i+N]=cgDist(px,bg)}
      const q=Math.max(2,N>>2);let a=0,b=0;for(let i=0;i<q;i++){a+=prof[i];b+=prof[2*N-i]}a/=q;b/=q;
      if(a-b<30)continue;
      // depuis le fond vers l'intérieur : premier point qui n'est plus du fond, niveau de la carte juste là (sa bordure, pas
      // l'illustration plus loin), passage au demi-niveau au dixième de pixel
      let e=-1;for(let i=2*N;i>=0;i--)if(prof[i]>b+thr/2){e=i;break}
      if(e<6)continue;
      const edgeV=cgMedian(prof.slice(Math.max(0,e-7),e-1)),mid=(b+edgeV)/2;let best=null;
      for(let i=Math.min(2*N-1,e+2);i>=Math.max(0,e-7);i--)if(prof[i]>=mid&&prof[i+1]<mid){const f=(prof[i]-mid)/(prof[i]-prof[i+1]);best=(i+f-N)/2;break}
      if(best!=null)pts.push([bx+nx*best,by+ny*best])}
    if(pts.length<15)return null;
    lines.push(cgFitLine(pts));
  }
  const out=[];for(let s=0;s<4;s++){const p=cgCross(lines[(s+3)%4],lines[s]);if(!p)return null;out.push(p)}
  return out;
}
function cgFitLine(pts){
  let use=pts,L=null;
  for(let pass=0;pass<3;pass++){
    const n=use.length,mx=use.reduce((a,p)=>a+p[0],0)/n,my=use.reduce((a,p)=>a+p[1],0)/n;let sxx=0,syy=0,sxy=0;
    for(const[x,y]of use){sxx+=(x-mx)**2;syy+=(y-my)**2;sxy+=(x-mx)*(y-my)}
    const th=0.5*Math.atan2(2*sxy,sxx-syy);L={mx,my,dx:Math.cos(th),dy:Math.sin(th)};
    const res=pts.map(([x,y])=>Math.abs((x-mx)*L.dy-(y-my)*L.dx)),cut=Math.max(0.7,cgMedian(res)*2.5);
    const keep=pts.filter((p,i)=>res[i]<=cut);if(keep.length<8)break;use=keep;
  }
  return L;
}
function cgCross(a,b){const den=a.dx*b.dy-a.dy*b.dx;if(Math.abs(den)<1e-6)return null;const t=((b.mx-a.mx)*b.dy-(b.my-a.my)*b.dx)/den;return[a.mx+a.dx*t,a.my+a.dy*t]}
// homographie : point de la carte redressée (u, v) → point de la photo, à partir des 4 coins (haut-gauche, haut-droit, bas-droit, bas-gauche)
function cgHomography(C,W,H){
  const src=[[0,0],[W,0],[W,H],[0,H]],A=[],B=[];
  for(let i=0;i<4;i++){const[u,v]=src[i],[x,y]=C[i];A.push([u,v,1,0,0,0,-u*x,-v*x]);B.push(x);A.push([0,0,0,u,v,1,-u*y,-v*y]);B.push(y)}
  for(let c=0;c<8;c++){let p=c;for(let r=c+1;r<8;r++)if(Math.abs(A[r][c])>Math.abs(A[p][c]))p=r;[A[c],A[p]]=[A[p],A[c]];[B[c],B[p]]=[B[p],B[c]];
    if(Math.abs(A[c][c])<1e-12)return null;
    for(let r=0;r<8;r++)if(r!==c){const f=A[r][c]/A[c][c];for(let k=c;k<8;k++)A[r][k]-=f*A[c][k];B[r]-=f*B[c]}}
  const h=B.map((b,i)=>b/A[i][i]);
  return(u,v)=>{const z=h[6]*u+h[7]*v+1;return[(h[0]*u+h[1]*v+h[2])/z,(h[3]*u+h[4]*v+h[5])/z]};
}
function cgWarp(o,C,W,H){
  const Hm=cgHomography(C,W,H);if(!Hm)return null;
  const d=new Uint8ClampedArray(W*H*4),px=[0,0,0];
  for(let v=0;v<H;v++)for(let u=0;u<W;u++){const[x,y]=Hm(u+0.5,v+0.5);cgAt(o,x,y,px);const k=(v*W+u)*4;d[k]=px[0];d[k+1]=px[1];d[k+2]=px[2];d[k+3]=255}
  return{d,w:W,h:H};
}
// qualité de la photo, sur la carte redressée : flou (variance du laplacien, normalisée par le contraste) et reflets (zones saturées
// au milieu de la carte : une bordure blanche n'est pas un reflet)
// Le laplacien est calculé sur la carte réduite à 4 px/mm (moyenne de 3 × 3) : le grain de la photo ne compte pas, seule la netteté
// des contours, celle dont dépend le placement des lignes.
function cgQuality(w,K){
  const F=3,W=Math.floor(w.w/F),H=Math.floor(w.h/F),g=new Float32Array(W*H);
  for(let y=0;y<H;y++)for(let x=0;x<W;x++){let s=0;for(let j=0;j<F;j++)for(let i=0;i<F;i++){const k=((y*F+j)*w.w+x*F+i)*4;s+=0.299*w.d[k]+0.587*w.d[k+1]+0.114*w.d[k+2]}g[y*W+x]=s/(F*F)}
  let s=0,s2=0,c=0,m=0,m2=0;
  for(let y=1;y<H-1;y++)for(let x=1;x<W-1;x++){const i=y*W+x,l=4*g[i]-g[i-1]-g[i+1]-g[i-W]-g[i+W];s+=l;s2+=l*l;c++;m+=g[i];m2+=g[i]*g[i]}
  let sat=0,inn=0;const ins=Math.round(6*K);
  for(let y=ins;y<w.h-ins;y+=2)for(let x=ins;x<w.w-ins;x+=2){inn++;const k=(y*w.w+x)*4;if(w.d[k]>=250&&w.d[k+1]>=250&&w.d[k+2]>=250)sat++}
  const lv=s2/c-(s/c)**2,gv=m2/c-(m/c)**2;
  return{sharp:lv/Math.max(1,gv),glare:sat/Math.max(1,inn)};
}
// image (élément img) → pixels, plus grand côté limité (le téléphone garde la photo en mémoire le temps de la mesure seulement)
function cgPixels(img,max=2000){
  const iw=img.naturalWidth||img.videoWidth||img.width,ih=img.naturalHeight||img.videoHeight||img.height;
  const sc=Math.min(1,max/Math.max(iw,ih)),w=Math.max(1,Math.round(iw*sc)),h=Math.max(1,Math.round(ih*sc));
  const cv=document.createElement('canvas');cv.width=w;cv.height=h;const x=cv.getContext('2d',{willReadFrequently:true});x.drawImage(img,0,0,w,h);
  return{d:x.getImageData(0,0,w,h).data,w,h};
}

/* ---------- détection par les bords (scan) : fonctionne sur fond uni, bois ou motifs ---------- */
// petite image en niveaux de gris (moyenne par zones), plus grand côté ≈ max : {g, w, h, s} (s = taille d'un pixel en pixels de la photo)
function cgGray(o,max){
  if(Math.max(o.w,o.h)<=max*1.4){   // image déjà petite (aperçu dessiné à ≈ 320 px) : simple conversion en gris
    const n=o.w*o.h,g=new Float32Array(n),d=o.d;for(let i=0,k=0;i<n;i++,k+=4)g[i]=0.299*d[k]+0.587*d[k+1]+0.114*d[k+2];
    return{g,w:o.w,h:o.h,s:1};
  }
  const s=Math.max(1,Math.max(o.w,o.h)/max),w=Math.max(8,Math.round(o.w/s)),h=Math.max(8,Math.round(o.h/s)),g=new Float32Array(w*h),d=o.d;
  const st=Math.max(1,Math.floor(s/2));   // quelques échantillons par zone suffisent (aperçu : 8 à 10 analyses par seconde)
  for(let y=0;y<h;y++){const y0=Math.floor(y*s),y1=Math.min(o.h,Math.max(y0+1,Math.floor((y+1)*s)));
    for(let x=0;x<w;x++){const x0=Math.floor(x*s),x1=Math.min(o.w,Math.max(x0+1,Math.floor((x+1)*s)));let a=0,n=0;
      for(let yy=y0;yy<y1;yy+=st)for(let xx=x0;xx<x1;xx+=st){const k=(yy*o.w+xx)*4;a+=0.299*d[k]+0.587*d[k+1]+0.114*d[k+2];n++}
      g[y*w+x]=n?a/n:0}}
  return{g,w,h,s};
}
// lissage 3 × 3 (deux fois), gradient de Sobel, contours amincis (maximum local dans le sens du gradient)
function cgEdges(G){
  const{w,h}=G,a=Float32Array.from(G.g),b=new Float32Array(w*h);
  for(let p=0;p<2;p++){
    for(let y=0;y<h;y++){const r=y*w;for(let x=0;x<w;x++)b[r+x]=(a[r+(x?x-1:x)]+2*a[r+x]+a[r+(x<w-1?x+1:x)])/4}
    for(let y=0;y<h;y++){const ym=(y?y-1:y)*w,yp=(y<h-1?y+1:y)*w,r=y*w;for(let x=0;x<w;x++)a[r+x]=(b[ym+x]+2*b[r+x]+b[yp+x])/4}
  }
  const gx=new Float32Array(w*h),gy=new Float32Array(w*h),m=new Float32Array(w*h);let sum=0;
  for(let y=1;y<h-1;y++)for(let x=1;x<w-1;x++){const i=y*w+x;
    const X=a[i-w+1]+2*a[i+1]+a[i+w+1]-a[i-w-1]-2*a[i-1]-a[i+w-1],Y=a[i+w-1]+2*a[i+w]+a[i+w+1]-a[i-w-1]-2*a[i-w]-a[i-w+1];
    gx[i]=X;gy[i]=Y;m[i]=Math.hypot(X,Y);sum+=m[i]}
  const thr=Math.max(24,sum/(w*h)*1.6),e=new Uint8Array(w*h);
  for(let y=1;y<h-1;y++)for(let x=1;x<w-1;x++){const i=y*w+x,v=m[i];if(v<thr)continue;
    const ax=Math.abs(gx[i]),ay=Math.abs(gy[i]);let j;
    if(ay*2.414<ax)j=1;else if(ax*2.414<ay)j=w;else j=(gx[i]>0)===(gy[i]>0)?w+1:w-1;
    if(v>=m[i-j]&&v>=m[i+j])e[i]=1}
  return{gx,gy,m,e,thr,blur:a};
}
// transformée de Hough orientée : chaque point de contour ne vote que près de la direction de son gradient
let cgAcc=null;
function cgLines(G,E,maxN=22){
  const{w,h}=G,D=Math.ceil(Math.hypot(w,h)),NR=2*D+1,NT=180,need=NT*NR;
  if(!cgAcc||cgAcc.length<need)cgAcc=new Float32Array(need);const acc=cgAcc;acc.fill(0,0,need);
  if(!cgLines.c){cgLines.c=new Float32Array(NT);cgLines.s=new Float32Array(NT);for(let k=0;k<NT;k++){cgLines.c[k]=Math.cos(k*Math.PI/NT);cgLines.s[k]=Math.sin(k*Math.PI/NT)}}
  const C=cgLines.c,S=cgLines.s;
  for(let y=1;y<h-1;y++)for(let x=1;x<w-1;x++){const i=y*w+x;if(!E.e[i])continue;
    let t=Math.round(Math.atan2(E.gy[i],E.gx[i])*NT/Math.PI);
    for(let dk=-4;dk<=4;dk++){let k=t+dk;k=((k%NT)+NT)%NT;const r=Math.round(x*C[k]+y*S[k])+D;acc[k*NR+r]+=dk===0?1.2:1}}
  // pics : maximum local, puis on efface autour (± 4°, ± 5 px) pour ne pas garder deux fois la même droite
  const out=[],minV=Math.min(w,h)*0.16;
  for(let n=0;n<maxN;n++){let best=-1,bv=minV;for(let i=0;i<need;i++)if(acc[i]>bv){bv=acc[i];best=i}
    if(best<0)break;const k=(best/NR)|0,r=best%NR-D;out.push({k,c:C[k],s:S[k],r,v:bv});
    for(let dk=-4;dk<=4;dk++){const kk=((k+dk)%NT+NT)%NT,flip=k+dk<0||k+dk>=NT;const rr=flip?-r:r;
      for(let dr=-5;dr<=5;dr++){const q=rr+dr+D;if(q>=0&&q<NR)acc[kk*NR+q]=0}}}
  return out;
}
const cgX=(a,b)=>{const den=a.c*b.s-a.s*b.c;if(Math.abs(den)<1e-6)return null;return[(a.r*b.s-a.s*b.r)/den,(a.c*b.r-a.r*b.c)/den]};
// un côté de P à Q : part des points où un contour suit bien ce côté (gradient perpendiculaire), sur [t0, t1] (au-delà de 0…1 :
// prolongement du côté au-delà du coin) ; seuls les points dans l'image comptent (in = part dans l'image)
function cgSide(G,E,P,Q,t0,t1,n){
  const{w,h}=G,dx=Q[0]-P[0],dy=Q[1]-P[1],L=Math.hypot(dx,dy)||1,nx=-dy/L,ny=dx/L;let hit=0,cnt=0,tot=0;
  for(let k=0;k<n;k++){const t=t0+(t1-t0)*(k+0.5)/n,x=P[0]+dx*t,y=P[1]+dy*t;tot++;
    if(x<2||y<2||x>w-3||y>h-3)continue;cnt++;
    for(let o=-1.5;o<=1.5;o+=0.75){const i=Math.round(y+ny*o)*w+Math.round(x+nx*o),m=E.m[i];
      if(m>=E.thr*0.8&&Math.abs(E.gx[i]*nx+E.gy[i]*ny)>=0.85*m){hit++;break}}}
  return{f:cnt?hit/cnt:0,in:cnt/tot};
}
// niveau de gris moyen d'une bande parallèle au côté P→Q, décalée de off pixels (vers l'intérieur si off > 0)
function cgBand(G,P,Q,cx,cy,off){
  const dx=Q[0]-P[0],dy=Q[1]-P[1],L=Math.hypot(dx,dy)||1;let nx=-dy/L,ny=dx/L;
  if(((P[0]+Q[0])/2-cx)*nx+((P[1]+Q[1])/2-cy)*ny>0){nx=-nx;ny=-ny}   // normale vers l'intérieur
  let a=0,n=0;for(let k=0;k<24;k++){const t=0.15+0.7*k/23,x=Math.round(P[0]+dx*t+nx*off),y=Math.round(P[1]+dy*t+ny*off);
    if(x>=0&&y>=0&&x<G.w&&y<G.h){a+=G.g[y*G.w+x];n++}}
  return n?a/n:null;
}
// carte coupée par le bord de la photo : deux bords parallèles nets qui partent hors de l'image, reliés par un troisième bord net
// (le côté coupé n'existe pas, donc aucun quadrilatère : sans ce test, le conseil serait « approche la carte » au lieu de « recule »)
function cgCut(G,E,L){
  const{w,h}=G,inside=p=>p&&p[0]>2&&p[1]>2&&p[0]<w-3&&p[1]<h-3,m=Math.min(w,h);
  const far=(P,dx,dy)=>{let t=1e9;if(dx>1e-6)t=Math.min(t,(w-1-P[0])/dx);if(dx<-1e-6)t=Math.min(t,-P[0]/dx);
    if(dy>1e-6)t=Math.min(t,(h-1-P[1])/dy);if(dy<-1e-6)t=Math.min(t,-P[1]/dy);return[P[0]+dx*t,P[1]+dy*t]};
  for(let i=0;i<L.length;i++)for(let j=i+1;j<L.length;j++){const dij=Math.abs(L[i].k-L[j].k);if(Math.min(dij,180-dij)>10)continue;
    for(let k=0;k<L.length;k++){if(k===i||k===j)continue;const dik=Math.abs(L[i].k-L[k].k);if(Math.min(dik,180-dik)<55)continue;
      const P=cgX(L[i],L[k]),Q=cgX(L[j],L[k]);if(!inside(P)||!inside(Q))continue;
      const d=Math.hypot(Q[0]-P[0],Q[1]-P[1]);if(d<m*0.15||cgSide(G,E,P,Q,0.06,0.94,24).f<0.6)continue;
      for(const sg of[1,-1]){const dx=-L[i].s*sg,dy=L[i].c*sg,A=far(P,dx,dy),B=far(Q,dx,dy);
        if(Math.hypot(A[0]-P[0],A[1]-P[1])<d*0.3||Math.hypot(B[0]-Q[0],B[1]-Q[1])<d*0.3)continue;
        if(cgSide(G,E,P,A,0.06,0.94,24).f>=0.6&&cgSide(G,E,Q,B,0.06,0.94,24).f>=0.6)return true}}}
  return false;
}
const cgArea=Q=>Math.abs(Q.reduce((a,p,i)=>{const q=Q[(i+1)%4];return a+p[0]*q[1]-q[0]*p[1]},0))/2;
// proportions d'un quadrilatère ordonné (cgOrder) : moyenne des petits côtés / moyenne des grands côtés
function cgRatioOf(Q){const L=i=>Math.hypot(Q[(i+1)%4][0]-Q[i][0],Q[(i+1)%4][1]-Q[i][1]);return(L(0)+L(2))/Math.max(1e-6,L(1)+L(3))}
function cgConvex(Q){let sg=0;for(let i=0;i<4;i++){const a=Q[i],b=Q[(i+1)%4],c=Q[(i+2)%4];const z=(b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0]);
  const ang=Math.acos(Math.max(-1,Math.min(1,((a[0]-b[0])*(c[0]-b[0])+(a[1]-b[1])*(c[1]-b[1]))/(Math.hypot(a[0]-b[0],a[1]-b[1])*Math.hypot(c[0]-b[0],c[1]-b[1])||1))));
  if(ang<0.87||ang>2.27)return false;if(!sg)sg=Math.sign(z);else if(Math.sign(z)!==sg)return false}return true}
// le côté P→Q sépare-t-il deux zones différentes sur toute sa longueur ? part des points où l'intérieur (côté du centre c) et l'extérieur,
// à d pixels de part et d'autre, diffèrent nettement, et toujours dans le même sens (bord d'une carte : oui ; veine du bois, ligne de
// carrelage aux couleurs alternées : non) — point B3 du 3 déc. 2026
function cgSep(G,P,Q,cx,cy){
  const dx=Q[0]-P[0],dy=Q[1]-P[1],L=Math.hypot(dx,dy)||1;let nx=-dy/L,ny=dx/L;if(((P[0]+Q[0])/2-cx)*nx+((P[1]+Q[1])/2-cy)*ny>0){nx=-nx;ny=-ny}
  const d=Math.max(2,Math.min(G.w,G.h)*0.012),at=(x,y)=>{x=Math.round(x);y=Math.round(y);return x>=0&&y>=0&&x<G.w&&y<G.h?G.g[y*G.w+x]:null},v=[];
  for(let k=0;k<24;k++){const t=0.08+0.84*k/23,x=P[0]+dx*t,y=P[1]+dy*t,i=at(x+nx*d,y+ny*d),o=at(x-nx*d,y-ny*d);if(i!=null&&o!=null)v.push(i-o)}
  if(v.length<12)return 0;const sg=Math.sign(cgMedian(v))||1;return v.filter(x=>x*sg>15).length/v.length;
}
const CG_RMIN=0.65,CG_RMAX=0.84;   // proportions acceptées (63/88 = 0,716, déformé par la perspective) ; un boîtier gradé (≈ 0,59), ou un mélange de ses bords et de ceux de la carte (≈ 0,62), est écarté
// note d'un quadrilatère candidat Q (coins ordonnés, dans la petite image) ; null s'il ne ressemble pas à une carte
// rq : liste où garder les quadrilatères refusés pour leurs seules proportions (journal du scan : code « proportions ») ; anyR : sans
// la règle des proportions (pour savoir si l'un d'eux a de vrais côtés nets)
function cgScore(G,E,Q,rq,anyR){
  const r=cgRatioOf(Q);if(!anyR&&(r<CG_RMIN||r>CG_RMAX)){if(rq&&r>0.4&&r<0.95&&rq.length<400)rq.push(Q);return null}
  if(!cgConvex(Q))return null;
  const area=cgArea(Q)/(G.w*G.h);if(area<0.04||area>0.97)return null;
  const out=Q.some(([x,y])=>x<-1||y<-1||x>G.w||y>G.h);
  let sup=0,minS=1,cont=0;const qx=(Q[0][0]+Q[1][0]+Q[2][0]+Q[3][0])/4,qy=(Q[0][1]+Q[1][1]+Q[2][1]+Q[3][1])/4;
  for(let i=0;i<4;i++){const P=Q[i],R=Q[(i+1)%4],sd=cgSide(G,E,P,R,0.06,0.94,36);if(sd.in<0.5)return null;
    sup+=sd.f;minS=Math.min(minS,sd.f);
    // le côté ne doit pas se prolonger au-delà des coins (sinon c'est une ligne du décor : carreaux, lattes…), sauf s'il sépare nettement
    // deux zones sur toute sa longueur : c'est alors un bord de carte, prolongé par une veine du bois qui passe juste au coin
    const a=cgSide(G,E,P,R,-0.22,-0.04,12),b=cgSide(G,E,P,R,1.04,1.22,12),c=((a.in>0.5?a.f:0)+(b.in>0.5?b.f:0))/2;
    if(c>0.55&&cgSep(G,P,R,qx,qy)<0.85)return null;cont=Math.max(cont,c)}
  if(minS<0.5)return null;
  return{Q,area,r,sup:sup/4,minS,cont,out,score:area*area*(sup/4)*(1-0.3*cont)};   // à qualité égale, le plus grand (bord de la carte, pas son cadre intérieur)
}
const cgInside=(p,Q)=>{let s=0;for(let i=0;i<4;i++){const a=Q[i],b=Q[(i+1)%4],z=(b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]);if(!s)s=Math.sign(z);else if(Math.sign(z)!==s)return false}return true};
// teinte d'un point de la photo : parts de rouge, vert et bleu (la même sous le plastique d'un étui, un peu plus clair ou plus sombre)
function cgTint(o,x,y,t){const q=(Math.min(o.h-1,Math.max(0,Math.round(y)))*o.w+Math.min(o.w-1,Math.max(0,Math.round(x))))*4,s=o.d[q]+o.d[q+1]+o.d[q+2]+3;
  t[0]+=(o.d[q]+1)/s;t[1]+=(o.d[q+1]+1)/s;t[2]+=(o.d[q+2]+1)/s}
// teinte médiane du tour de la photo (le fond)
function cgRingTint(o){const m=Math.min(o.w,o.h)*0.01,r=[[],[],[]];
  for(let k=0;k<200;k++){const u=(k>>2)/50,t=[0,0,0],sd=k&3;
    cgTint(o,sd<2?u*(o.w-1):sd===2?m:o.w-1-m,sd<2?(sd?o.h-1-m:m):u*(o.h-1),t);for(let c=0;c<3;c++)r[c].push(t[c])}
  return r.map(cgMedian)}
// teinte moyenne d'une bande parallèle au côté P→Q de la petite image G, décalée de off (vers l'intérieur si off > 0), lue sur la photo
function cgBandTint(o,G,P,Q,cx,cy,off){
  const dx=Q[0]-P[0],dy=Q[1]-P[1],L=Math.hypot(dx,dy)||1;let nx=-dy/L,ny=dx/L;
  if(((P[0]+Q[0])/2-cx)*nx+((P[1]+Q[1])/2-cy)*ny>0){nx=-nx;ny=-ny}
  const t=[0,0,0];let n=0;for(let k=0;k<24;k++){const u=0.15+0.7*k/23,x=P[0]+dx*u+nx*off,y=P[1]+dy*u+ny*off;
    if(x>=0&&y>=0&&x<G.w&&y<G.h){cgTint(o,x*G.s,y*G.s,t);n++}}
  return n?t.map(v=>v/n):null;
}
// photo {d, w, h} → {corners (dans la photo, ordonnés), area, why} ; why : '' (carte trouvée), 'none', 'cut' (coupée), 'small'
// opt.max : taille de l'image d'analyse (aperçu ≈ 320, photo ≈ 560) ; opt.prev : coins précédents (aperçu : on garde la même carte)
function cgDetect(o,opt={}){
  const G=cgGray(o,opt.max||400),E=cgEdges(G),L=cgLines(G,E,opt.lines||22),cands=[],rq=[];
  for(let i=0;i<L.length;i++)for(let j=i+1;j<L.length;j++){
    const dij=Math.abs(L[i].k-L[j].k),par=Math.min(dij,180-dij);if(par>25)continue;
    for(let k=0;k<L.length;k++){if(k===i||k===j)continue;
      for(let l=k+1;l<L.length;l++){if(l===i||l===j)continue;
        const dkl=Math.abs(L[k].k-L[l].k);if(Math.min(dkl,180-dkl)>25)continue;
        const dik=Math.abs(L[i].k-L[k].k),cr=Math.min(dik,180-dik);if(cr<55)continue;
        if(k<i)continue;   // chaque paire de paires une seule fois
        const P=[cgX(L[i],L[k]),cgX(L[i],L[l]),cgX(L[j],L[l]),cgX(L[j],L[k])];if(P.some(p=>!p))continue;
        const s=cgScore(G,E,cgOrder(P),rq);if(s)cands.push(s)}}}
  // fond uni : la détection par la couleur du fond (celle de la gradation) donne un candidat de plus
  if(opt.blob!==false){const f=cgFindCard(o);if(f.corners){const s=cgScore(G,E,cgOrder(f.corners.map(([x,y])=>[x/G.s,y/G.s])));if(s){s.score*=1.05;cands.push(s)}}}
  const inImg=cands.filter(c=>!c.out);
  if(!inImg.length){
    // rien de retenu : un quadrilatère aux côtés nets, refusé pour ses seules proportions ? (les 12 plus grands sont essayés)
    const ratio=!cands.length&&rq.sort((a,b)=>cgArea(b)-cgArea(a)).slice(0,12).some(Q=>{const s=cgScore(G,E,Q,null,true);return s&&!s.out});
    return{why:cands.length||cgCut(G,E,L)?'cut':'none',G,ratio};
  }
  if(opt.prev){const pv=opt.prev.map(([x,y])=>[x/G.s,y/G.s]),tol=Math.min(G.w,G.h)*0.06;
    for(const c of inImg)if(c.Q.every((p,i)=>Math.hypot(p[0]-pv[i][0],p[1]-pv[i][1])<tol))c.score*=1.25}
  const bestOf=a=>a.reduce((x,y)=>y.score>x.score?y:x);
  // etui : le contour retenu d'abord était un étui transparent, la carte est à l'intérieur ('clair' : rebord plus clair que le fond ;
  // 'colore' : sur un fond coloré, rebord plus sombre)
  let best=bestOf(inImg),etui='';
  // étui transparent (toploader, sleeve rigide) : juste à l'intérieur du contour, on voit encore le fond à travers le plastique (à
  // peine plus clair, jamais plus sombre). La carte est alors le plus grand contour intérieur dont les 4 bords sont nets (bord opaque
  // de la carte), et pas un mélange de bords de l'étui et de la carte. Une bordure de carte, elle, tranche avec le fond.
  // pour chaque côté : teinte juste à l'extérieur (o) et juste à l'intérieur (n) du contour
  const band=Q=>{const cx=Q.reduce((a,p)=>a+p[0],0)/4,cy=Q.reduce((a,p)=>a+p[1],0)/4,d=Math.max(2,Math.min(G.w,G.h)*0.012);
    return[0,1,2,3].map(i=>{const o=cgBand(G,Q[i],Q[(i+1)%4],cx,cy,-d),n=cgBand(G,Q[i],Q[(i+1)%4],cx,cy,d);return o==null||n==null?null:{o,n}})};
  const edge=Q=>band(Q).map(b=>b&&b.n-b.o);
  // (boîtier gradé : le contour retenu peut mêler ses côtés en plastique à d'autres bords, l'étiquette, le bas de la carte)
  const bb=band(best.Q),ev=bb.map(b=>b&&b.n-b.o),pq=ev.map(v=>v!=null&&v>-8&&v<45),be=ev.filter((v,i)=>pq[i]);
  if(be.length>=3){
    const pl=cgMedian(be);   // l'écart de teinte que donne le plastique : un vrai bord de carte en a un autre
    // et la teinte du plastique lui-même : sous un vrai bord de carte, on voit la carte, pas le plastique (bas de l'étiquette)
    const pn=cgMedian(bb.filter((b,i)=>pq[i]).map(b=>b.n));
    // « à l'intérieur » avec 6 % de marge de chaque côté : un contour mêlé (côtés du boîtier + bas du cadre de la carte) peut couper la carte
    const bx=best.Q.reduce((a,p)=>a+p[0],0)/4,by=best.Q.reduce((a,p)=>a+p[1],0)/4,big=best.Q.map(([x,y])=>[bx+(x-bx)*1.12,by+(y-by)*1.12]);
    const inner=inImg.filter(c=>c!==best&&c.area/best.area>0.72&&c.area/best.area<0.96&&c.Q.every(p=>cgInside(p,big))&&
      band(c.Q).every(b=>b&&Math.abs(b.n-b.o)>=15&&Math.abs(b.n-b.o-pl)>12&&Math.abs(b.n-pn)>12)).sort((a,b)=>b.area-a.area)[0];
    if(inner){best=inner;etui='clair'}
  }
  // étui sur un fond coloré, rebord du plastique plus sombre que le fond (retour du 3 déc.) : le contour retenu mêle un côté net de la
  // carte à des côtés de l'étui. Côté d'étui : juste à l'intérieur, on voit le fond à travers le plastique (sa teinte, à peine plus
  // sombre ou aussi clair). Si chaque côté du contour est soit un côté d'étui, soit sur la même droite qu'un côté d'un contour intérieur
  // sans côté d'étui, ce contour intérieur est la carte. Un cadre intérieur de carte ne partage jamais de côté avec le bord de la carte ;
  // sur un fond gris, ou si la bordure a la teinte du fond (elle est alors bien plus claire ou plus sombre que lui), rien ne change.
  const ring=o.d?cgRingTint(o):null;
  if(best===bestOf(inImg)&&ring&&Math.max(...ring)-Math.min(...ring)>0.15){   // fond coloré seulement (bois : ≈ 0,4 ; gris ou noir : < 0,1)
    const tol=Math.min(G.w,G.h)*0.025;
    const pls=Q=>{const cx=Q.reduce((a,p)=>a+p[0],0)/4,cy=Q.reduce((a,p)=>a+p[1],0)/4,d=Math.max(2,Math.min(G.w,G.h)*0.024);
      return[0,1,2,3].map(i=>{const P=Q[i],R=Q[(i+1)%4],t=cgBandTint(o,G,P,R,cx,cy,d),a=cgBand(G,P,R,cx,cy,-d/2),b=cgBand(G,P,R,cx,cy,d);
        return!!t&&a>0&&b>=0.5*a&&b<=1.12*a&&Math.abs(t[0]-ring[0])+Math.abs(t[1]-ring[1])+Math.abs(t[2]-ring[2])<0.28})};
    const bp=pls(best.Q);
    if(bp.some(Boolean)){
      const onLine=(P,Q,A,B)=>{const dx=B[0]-A[0],dy=B[1]-A[1],L=Math.hypot(dx,dy)||1;
        return[P,Q].every(p=>Math.abs((p[0]-A[0])*dy-(p[1]-A[1])*dx)/L<tol)};
      const mixed=c=>{let sh=0;for(let i=0;i<4;i++){if(bp[i])continue;const A=best.Q[i],B=best.Q[(i+1)%4];
          if([0,1,2,3].some(j=>onLine(c.Q[j],c.Q[(j+1)%4],A,B)))sh++;else return false}
        return sh>=1};
      const bx=best.Q.reduce((a,p)=>a+p[0],0)/4,by=best.Q.reduce((a,p)=>a+p[1],0)/4,big=best.Q.map(([x,y])=>[bx+(x-bx)*1.04,by+(y-by)*1.04]);
      const inner=inImg.filter(c=>c!==best&&c.area/best.area>0.5&&c.area/best.area<0.96&&c.Q.every(p=>cgInside(p,big))&&mixed(c)&&
        !pls(c.Q).some(Boolean));
      if(inner.length){best=bestOf(inner);etui='colore'}
    }
  }
  const corners=best.Q.map(([x,y])=>[x*G.s,y*G.s]);
  return{corners,area:best.area,why:best.area<0.12?'small':'',G,E,score:best,etui,cands:inImg};
}
// coins précisés sur la photo en pleine résolution : sur chaque côté, 40 profils perpendiculaires, passage le plus net (au dixième
// de pixel) près de la position trouvée, droite ajustée en écartant les points aberrants, coins = intersections
function cgRefineEdges(o,C){
  const size=Math.hypot(C[2][0]-C[0][0],C[2][1]-C[0][1]),R=Math.max(4,size*0.01),px=[0,0,0],lines=[];
  const cx=C.reduce((a,p)=>a+p[0],0)/4,cy=C.reduce((a,p)=>a+p[1],0)/4,lum=(x,y)=>{cgAt(o,x,y,px);return 0.299*px[0]+0.587*px[1]+0.114*px[2]};
  for(let s=0;s<4;s++){
    const P=C[s],Q=C[(s+1)%4],dx=Q[0]-P[0],dy=Q[1]-P[1],len=Math.hypot(dx,dy);let nx=dy/len,ny=-dx/len;
    if(((P[0]+Q[0])/2-cx)*nx+((P[1]+Q[1])/2-cy)*ny<0){nx=-nx;ny=-ny}   // normale vers l'extérieur
    const pts=[],N=Math.ceil(R*2);
    for(let k=0;k<40;k++){const t=0.1+0.8*k/39,bx=P[0]+dx*t,by=P[1]+dy*t,prof=new Float32Array(2*N+1);
      for(let i=-N;i<=N;i++)prof[i+N]=lum(bx+nx*i/2,by+ny*i/2);
      let bi=-1,bv=0;for(let i=1;i<2*N;i++){const g=Math.abs(prof[i+1]-prof[i-1])*(1-0.35*Math.abs(i-N)/N);if(g>bv){bv=g;bi=i}}
      if(bi<2||bi>2*N-2||bv<8)continue;
      const a=Math.abs(prof[bi]-prof[bi-2]),b=Math.abs(prof[bi+1]-prof[bi-1]),c=Math.abs(prof[bi+2]-prof[bi]),den=a-2*b+c,f=den<0?0.5*(a-c)/den:0;
      const off=(bi+Math.max(-0.5,Math.min(0.5,f))-N)/2;pts.push([bx+nx*off,by+ny*off])}
    if(pts.length<12)return cgSleeve(o,C);
    lines.push(cgFitLine(pts));
  }
  const out=[];for(let s=0;s<4;s++){const p=cgCross(lines[(s+3)%4],lines[s]);if(!p)return cgSleeve(o,C);out.push(p)}
  // garde-fou : un affinage qui déplace un coin de plus de 3 % de la taille de la carte s'est accroché à autre chose
  if(out.some((p,i)=>Math.hypot(p[0]-C[i][0],p[1]-C[i][1])>size*0.03))return cgSleeve(o,C);
  return cgSleeve(o,out)||out;
}
/* carte dans une pochette à bord noir (point B2 du 3 déc. 2026, Zorua : bordure argent, pochette noire) : le contour trouvé est celui
   de la pochette, 1 à 2 mm trop grand. Signature : juste à l'intérieur de chaque côté, une bande sombre et uniforme, étroite (0,6 à 2 mm),
   puis un bord net vers plus clair (la bordure de la carte), à écart à peu près constant sur les 4 côtés. La carte est alors ce contour
   intérieur (droites ajustées, coins par intersection). Les proportions seules ne peuvent pas trancher : pochette 0,7235, carte 0,716,
   soit 1 % d'écart, moins que ce que fausse une légère perspective (2 à 3 %). Une bordure noire de carte (One Piece, Magic : 2,5 mm et
   plus) n'est jamais prise pour une pochette ; dans une pochette noire, elle est invisible et le contour de la pochette reste retenu. */
function cgSleeve(o,C){
  const L=i=>Math.hypot(C[(i+1)%4][0]-C[i][0],C[(i+1)%4][1]-C[i][1]),mm=(L(0)+L(2))/2/63,px=[0,0,0];if(mm<2)return null;
  const cx=C.reduce((a,p)=>a+p[0],0)/4,cy=C.reduce((a,p)=>a+p[1],0)/4,lum=(x,y)=>{cgAt(o,x,y,px);return 0.299*px[0]+0.587*px[1]+0.114*px[2]};
  const st=Math.max(0.5,mm*0.1),i0=Math.round(2.5*mm/st),N=i0+Math.round(2.8*mm/st),lines=[];
  for(let s=0;s<4;s++){
    const P=C[s],Q=C[(s+1)%4],dx=Q[0]-P[0],dy=Q[1]-P[1],len=Math.hypot(dx,dy);let nx=dy/len,ny=-dx/len;
    if(((P[0]+Q[0])/2-cx)*nx+((P[1]+Q[1])/2-cy)*ny>0){nx=-nx;ny=-ny}   // normale vers l'intérieur
    // profil de 2,5 mm à l'extérieur à 2,8 mm à l'intérieur du côté trouvé (qui peut être celui de la pochette, de la carte, ou un mélange)
    const pts=[];
    for(let k=0;k<30;k++){const t=0.15+0.7*k/29,bx=P[0]+dx*t,by=P[1]+dy*t,pr=new Float32Array(N+1);
      for(let i=0;i<=N;i++)pr[i]=lum(bx+nx*(i-i0)*st,by+ny*(i-i0)*st);
      const g=i=>pr[Math.min(N,i+1)]-pr[Math.max(0,i-1)];
      // A : le bord vers le sombre (celui de la pochette), à l'extérieur du côté trouvé ou à 0,6 mm au plus vers l'intérieur : un liseré sombre imprimé dans la bordure
      // d'une carte sans pochette est plus à l'intérieur, il n'est jamais pris ; B : le bord net de sombre à clair juste après (la carte)
      let best=null;const a0=1,a1=i0+Math.ceil(0.6*mm/st);
      for(let a=a0;a<=a1;a++){if(-g(a)<25)continue;
        for(let b=a+Math.ceil(0.6*mm/st);b<=Math.min(N-1,a+Math.floor(2*mm/st));b++)if(g(b)>=25&&(!best||g(b)-g(a)>best.v))best={b,v:g(b)-g(a)}}
      if(best)pts.push([bx+nx*(best.b-i0)*st,by+ny*(best.b-i0)*st])}
    if(pts.length<18)return null;   // le bord de la carte sur les 3/5 du côté au moins, sur chacun des 4 côtés (une carte peut être décalée dans sa pochette)
    lines.push(cgFitLine(pts));
  }
  const out=[];for(let s=0;s<4;s++){const p=cgCross(lines[(s+3)%4],lines[s]);if(!p)return null;out.push(p)}
  return out;
}
// rebord clair d'un étui rigide (point C2 du 3 déc.) : juste à l'intérieur du contour C, une bande claire étroite (0,3 à 2,2 mm) avec, de
// part et d'autre, le fond (dehors, et à travers le plastique : de 10 plus sombre à 60 plus clair), sur les 3/5 de chacun des 4 côtés, de
// largeur à peu près constante. Un verso bleu ou une bordure de carte n'a pas ce double contour (la bordure fait ≈ 3 mm, et derrière
// elle, l'illustration, pas le fond).
function cgRim(o,C){
  const L=i=>Math.hypot(C[(i+1)%4][0]-C[i][0],C[(i+1)%4][1]-C[i][1]),mm=(L(0)+L(2))/2/66,px=[0,0,0];if(mm<2)return false;
  const cx=C.reduce((a,p)=>a+p[0],0)/4,cy=C.reduce((a,p)=>a+p[1],0)/4,lum=(x,y)=>{cgAt(o,x,y,px);return 0.299*px[0]+0.587*px[1]+0.114*px[2]};
  const st=Math.max(0.5,mm*0.1),i0=Math.round(1.5*mm/st),N=i0+Math.round(4*mm/st),m1=Math.ceil(mm/st),ws=[];
  for(let s=0;s<4;s++){
    const P=C[s],Q=C[(s+1)%4],dx=Q[0]-P[0],dy=Q[1]-P[1],len=Math.hypot(dx,dy);let nx=dy/len,ny=-dx/len;
    if(((P[0]+Q[0])/2-cx)*nx+((P[1]+Q[1])/2-cy)*ny>0){nx=-nx;ny=-ny}   // normale vers l'intérieur
    const gs=[];
    for(let k=0;k<30;k++){const t=0.15+0.7*k/29,bx=P[0]+dx*t,by=P[1]+dy*t,pr=new Float32Array(N+1);
      for(let i=0;i<=N;i++)pr[i]=lum(bx+nx*(i-i0)*st,by+ny*(i-i0)*st);
      const g=i=>pr[Math.min(N,i+1)]-pr[Math.max(0,i-1)];let best=null;
      for(let a=1;a<N;a++){if(g(a)<30)continue;   // a : vers le clair (dehors → rebord) ; b : vers le sombre (rebord → plastique)
        for(let b=a+Math.ceil(0.3*mm/st);b<=Math.min(N-1,a+Math.ceil(2.2*mm/st));b++){if(-g(b)<30)continue;
          const out=cgMedian(pr.slice(Math.max(0,a-1-m1),Math.max(1,a-1))),inn=cgMedian(pr.slice(b+2,Math.min(N+1,b+2+m1)));
          if(inn-out>60||inn-out<-10)continue;
          const v=g(a)-g(b);if(!best||v>best.v)best={v,w:(b-a)*st/mm}}}
      if(best)gs.push(best.w)}
    if(gs.length<18)return false;ws.push(cgMedian(gs));
  }
  return Math.max(...ws)<=1.8*Math.min(...ws);
}
/* ---------- carte dans un étui (photos du vendeur, RETEX 2 lot A-2, 20 déc. 2026) ----------
   Toploader, pochette : les bords de l'étui sont parallèles à ceux de la carte. Leurs directions (points de fuite des droites
   dominantes, caméra de champ CG_CASE.fov) redressent toute la photo : la carte y devient un rectangle droit aux proportions
   CG_CASE.asp. 1) rectangle aux bords les plus nets, aux bonnes proportions, aux coins arrondis (le coin de ses 4 angles a la
   couleur du dehors) ; 2) côté par côté, la bande sombre que la paroi de l'étui fait autour de la carte est franchie jusqu'à la
   montée nette vers la bordure de la carte ; un côté sans bord visible (bordure sombre contre la bande) est déduit des
   proportions ; 3) chaque côté est affiné point par point. Réglé sur tests/retex2_t.py (20 photos de etuis/). */
const CG_CASE={band:2,fov:66,asp:0.7175,step:2,K:8,dark:15,gr:8,rise:10,maxr:3.5,rankp:0.5,predp:1,aspp:1,refw:0.6,rg:12};
// plus petit vecteur propre d'une matrice 3 × 3 symétrique (Jacobi)
function cgEig3min(M){
  const A=M.map(r=>[...r]),V=[[1,0,0],[0,1,0],[0,0,1]];
  for(let it=0;it<30;it++){let p=0,q=1;for(const[i,j]of[[0,2],[1,2]])if(Math.abs(A[i][j])>Math.abs(A[p][q])){p=i;q=j}
    if(Math.abs(A[p][q])<1e-12)break;
    const th=0.5*Math.atan2(2*A[p][q],A[q][q]-A[p][p]),c=Math.cos(th),s=Math.sin(th);
    for(let k=0;k<3;k++){const a=A[k][p],b=A[k][q];A[k][p]=c*a-s*b;A[k][q]=s*a+c*b}
    for(let k=0;k<3;k++){const a=A[p][k],b=A[q][k];A[p][k]=c*a-s*b;A[q][k]=s*a+c*b}
    for(let k=0;k<3;k++){const a=V[k][p],b=V[k][q];V[k][p]=c*a-s*b;V[k][q]=s*a+c*b}}
  let m=0;for(let i=1;i<3;i++)if(A[i][i]<A[m][m])m=i;
  return[V[0][m],V[1][m],V[2][m]];
}
const cgX3=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
// photo → vue redressée {img (RVB), L (gris), w, h, fwd(i, j) → point de la photo} ; null sans assez de droites
function cgCaseView(o){
  const G=cgGray(o,560),E=cgEdges(G),Ls=cgLines(G,E,60),s=G.s,w=o.w,h=o.h,f=Math.max(w,h)/2/Math.tan(CG_CASE.fov*Math.PI/360);
  const V=Ls.filter(l=>Math.min(l.k,180-l.k)<20),H=Ls.filter(l=>Math.abs(l.k-90)<20);if(V.length<2||!H.length)return null;
  const M=[[0,0,0],[0,0,0],[0,0,0]];for(const l of V){const a=[l.c,l.s,-l.r*s];for(let i=0;i<3;i++)for(let j=0;j<3;j++)M[i][j]+=l.v*a[i]*a[j]}
  const v2=cgEig3min(M),Ki=p=>[(p[0]-w/2*p[2])/f,(p[1]-h/2*p[2])/f,p[2]];
  // droite des points orthogonaux à v2 (ω v2, ω = Kiᵀ Ki), coupée par la droite presque horizontale la plus forte : v1
  const k2=Ki(v2),lo=[k2[0]/f,k2[1]/f,-w/2/f*k2[0]-h/2/f*k2[1]+k2[2]],lh=H.reduce((a,b)=>b.v>a.v?b:a),v1=cgX3([lh.c,lh.s,-lh.r*s],lo);
  const nz=v=>{const m=Math.hypot(...v)||1;return v.map(x=>x/m)};
  let d1=nz(Ki(v1)),d2=nz(Ki(v2));if(d1[0]<0)d1=d1.map(x=>-x);if(d2[1]<0)d2=d2.map(x=>-x);
  const dd=d2[0]*d1[0]+d2[1]*d1[1]+d2[2]*d1[2];d2=nz(d2.map((x,i)=>x-dd*d1[i]));
  const st=Math.max(CG_CASE.step,Math.ceil(Math.max(w,h)/1200)),u0=-0.5*w,v0=-0.5*h,W=Math.floor(w/st),Hh=Math.floor(h/st);
  const fwd=(i,j)=>{const u=u0+i*st,v=v0+j*st,X=(u*d1[0]+v*d2[0])/f,Y=(u*d1[1]+v*d2[1])/f,Z=1+(u*d1[2]+v*d2[2])/f;return Z>0.05?[f*X/Z+w/2,f*Y/Z+h/2]:null};
  const img=new Float32Array(W*Hh*3),L=new Float32Array(W*Hh),px=[0,0,0];
  for(let j=0;j<Hh;j++)for(let i=0;i<W;i++){const p=fwd(i,j),k=j*W+i;if(!p)continue;cgAt(o,p[0]+0.5,p[1]+0.5,px);
    img[3*k]=px[0];img[3*k+1]=px[1];img[3*k+2]=px[2];L[k]=0.299*px[0]+0.587*px[1]+0.114*px[2]}
  return{img,L,w:W,h:Hh,fwd};
}
const cgCI=(v,n)=>Math.min(n-1,Math.max(0,Math.round(v)));
// pics d'un profil : les n plus grandes valeurs absolues, à plus de sep l'une de l'autre
function cgPeaks(p,a0,a1,n,sep=4){const a=Array.from(p.slice(a0,a1),Math.abs),out=[];
  for(let k=0;k<n;k++){let b=-1,bv=0;for(let i=0;i<a.length;i++)if(a[i]>bv){bv=a[i];b=i}if(b<0)break;out.push(b+a0);for(let i=Math.max(0,b-sep);i<=Math.min(a.length-1,b+sep);i++)a[i]=0}
  return out}
// note d'un rectangle r = [xl, xr, yt, yb] de la vue redressée : bords nets et cohérents, coins arrondis, proportions, taille
function cgCaseScore(R,r){
  const[xl,xr,yt,yb]=r,mm=(yb-yt)/88,{w,h,img}=R;if(mm<1.5)return null;
  const S=[[0,xl,1,yt,yb],[0,xr,-1,yt,yb],[1,yt,1,xl,xr],[1,yb,-1,xl,xr]].map(([ax,pos,inw,lo,hi])=>{
    const band=(o0,o1)=>{const c=[];for(let t=0;t<30;t++){const tt=Math.trunc(lo+0.12*(hi-lo)+(0.76*(hi-lo))*t/29),m=[0,0,0];let n=0;
        for(let o=o0;o<o1;o+=Math.max(1,mm*0.2)){const x=ax?cgCI(tt,w):cgCI(pos+inw*o,w),y=ax?cgCI(pos+inw*o,h):cgCI(tt,h),k=3*(y*w+x);m[0]+=img[k];m[1]+=img[k+1];m[2]+=img[k+2];n++}
        c.push(m.map(v=>v/n))}return c};
    const bi=band(0.3*mm,1.2*mm),bo=band(-1.2*mm,-0.3*mm),lu=c=>0.299*c[0]+0.587*c[1]+0.114*c[2],stp=bi.map((c,i)=>lu(c)-lu(bo[i]));
    const mean=stp.reduce((a,b)=>a+b,0)/stp.length,abs=stp.reduce((a,b)=>a+Math.abs(b),0)/stp.length;
    return{st:cgMedian(stp),coh:Math.abs(mean)/(abs+1e-6),bin:[0,1,2].map(q=>cgMedian(bi.map(c=>c[q]))),bout:[0,1,2].map(q=>cgMedian(bo.map(c=>c[q])))}});
  let csc=0;
  for(const[cx,cy,sx,sy,a,b]of[[xl,yt,1,1,0,2],[xr,yt,-1,1,1,2],[xr,yb,-1,-1,1,3],[xl,yb,1,-1,0,3]]){const p=[0,0,0];
    for(const d of[0.25,0.4])for(const e of[0.25,0.4]){const k=3*(cgCI(cy+sy*e*mm,h)*w+cgCI(cx+sx*d*mm,w));for(let q=0;q<3;q++)p[q]+=img[k+q]/4}
    const inn=[0,1,2].map(q=>(S[a].bin[q]+S[b].bin[q])/2),out=[0,1,2].map(q=>(S[a].bout[q]+S[b].bout[q])/2),di=cgDist(p,inn),dout=cgDist(p,out);
    csc+=(di-dout)/(di+dout+1e-6)/4}
  const ssc=S.reduce((a,s)=>a+Math.min(1,Math.abs(s.st)/40)*s.coh,0)/4,asp=(xr-xl)/(yb-yt);
  return ssc+0.6*csc-Math.abs(asp-CG_CASE.asp)/0.02*0.3+(xr-xl)*(yb-yt)/(w*h);
}
// meilleur rectangle de la vue : pics des profils de gradient (lignes du milieu de init, ou de la photo), combinaisons aux bonnes
// proportions (le 4ᵉ côté peut être déduit)
function cgCaseSearch(R,init){
  const{w,h,L}=R,A=CG_CASE.asp,K=CG_CASE.K;let r0,r1,c0,c1,xm,ym;
  if(!init){r0=Math.trunc(0.3*h);r1=Math.trunc(0.7*h);c0=Math.trunc(0.3*w);c1=Math.trunc(0.7*w);xm=w/2;ym=h/2}
  else{const[xl,xr,yt,yb]=init;r0=Math.trunc(yt+0.12*(yb-yt));r1=Math.trunc(yb-0.12*(yb-yt));c0=Math.trunc(xl+0.12*(xr-xl));c1=Math.trunc(xr-0.12*(xr-xl));xm=(xl+xr)/2;ym=(yt+yb)/2}
  r0=Math.max(0,r0);r1=Math.min(h,r1);c0=Math.max(0,c0);c1=Math.min(w,c1);
  const Px=new Float32Array(w),Py=new Float32Array(h);
  for(let y=r0;y<r1;y++)for(let x=1;x<w-1;x++)Px[x]+=(L[y*w+x+1]-L[y*w+x-1])/(r1-r0);
  for(let y=1;y<h-1;y++)for(let x=c0;x<c1;x++)Py[y]+=(L[(y+1)*w+x]-L[(y-1)*w+x])/(c1-c0);
  const G=cgPeaks(Px,0,Math.trunc(xm),K),D=cgPeaks(Px,Math.trunc(xm),w,K),T=cgPeaks(Py,0,Math.trunc(ym),K),B=cgPeaks(Py,Math.trunc(ym),h,K);
  let best=null;const tryR=r=>{const s=cgCaseScore(R,r);if(s!=null&&(!best||s>best.s))best={s,r}};
  for(const xl of G)for(const xr of D){const wd=xr-xl;if(wd<0.2*w)continue;
    for(const yt of T){for(const yb of[...B.filter(b=>Math.abs((b-yt)*A/wd-1)<0.03),yt+wd/A])if(yb<h)tryR([xl,xr,yt,yb])}
    for(const yb of B){const yt=yb-wd/A;if(yt>=0)tryR([xl,xr,yt,yb])}}
  return best;
}
// luminosité médiane le long du côté k (gauche, droit, haut, bas) de r, à la distance d (px, vers l'intérieur), d de d0 à d1
function cgCaseSide(R,r,k,d0,d1){
  const[xl,xr,yt,yb]=r,{w,h,L}=R,[ax,pos,inw,lo,hi]=[[0,xl,1,yt,yb],[0,xr,-1,yt,yb],[1,yt,1,xl,xr],[1,yb,-1,xl,xr]][k],ts=[],ds=[],p=[];
  for(let t=0;t<40;t++)ts.push(Math.trunc(lo+0.12*(hi-lo)+0.76*(hi-lo)*t/39));
  for(let d=d0;d<=d1;d++){ds.push(d);p.push(cgMedian(ts.map(t=>ax?L[cgCI(pos+inw*d,h)*w+cgCI(t,w)]:L[cgCI(t,h)*w+cgCI(pos+inw*d,w)])))}
  return{ds,p};
}
// côté par côté : bords candidats vers l'intérieur (px), du plus extérieur au plus intérieur ; [0] = rien à franchir
function cgCaseInward(R,r){
  const mm=(r[3]-r[2])/88,C=CG_CASE;
  return[0,1,2,3].map(k=>{const{ds,p}=cgCaseSide(R,r,k,Math.trunc(-1.5*mm),Math.trunc(5.5*mm)),n=p.length,g=new Float32Array(n);
    for(let i=2;i<n-2;i++)g[i]=(p[i+1]+p[i+2]-p[i-1]-p[i-2])/2;
    const o=cgMedian(p.filter((_,i)=>ds[i]<-0.3*mm));let im=-1;
    for(let i=0;i<n;i++)if(ds[i]>=0.1*mm&&ds[i]<=2.5*mm&&(im<0||p[i]<p[im]))im=i;
    if(im<0||o-p[im]<=C.dark)return[0];
    const cs=[];
    for(let i=im+1;i<n-2;i++){if(ds[i]>ds[im]+C.maxr*mm)break;
      if(g[i]>=C.gr&&g[i]>=g[i-1]&&g[i]>=g[i+1]&&p[Math.min(n-1,i+Math.trunc(0.5*mm))]-p[im]>=C.rise){
        const a=g[i-1],b=g[i],c=g[i+1],den=a-2*b+c,f=den<0?0.5*(a-c)/den:0;cs.push(ds[i]+Math.max(-0.5,Math.min(0.5,f)))}}
    return cs})}
// une combinaison des bords candidats (un côté au plus déduit des proportions, de préférence le bas, que l'étui cache le plus
// souvent) : la plus proche de 63/88, aux bords les plus extérieurs
function cgCaseReconcile(r,cands){
  const[xl,xr,yt,yb]=r,C=CG_CASE,opt=cands.map(cs=>[...cs.map((c,i)=>({c,i})),{c:null,i:9,p:true}]);let best=null;
  for(const a of opt[0])for(const b of opt[1])for(const c of opt[2])for(const d of opt[3]){const t=[a,b,c,d],np=t.filter(x=>x.p).length;if(np>1)continue;
    let x0=xl+(a.c||0),x1=xr-(b.c||0),y0=yt+(c.c||0),y1=yb-(d.c||0);
    if(a.p)x0=x1-(y1-y0)*C.asp;if(b.p)x1=x0+(y1-y0)*C.asp;if(c.p)y0=y1-(x1-x0)/C.asp;if(d.p)y1=y0+(x1-x0)/C.asp;
    const err=Math.abs((x1-x0)/(y1-y0)-C.asp)/C.asp*88,pen=t.reduce((s,x,k)=>s+(x.p?C.predp+(k<3?0.2:0):Math.min(x.i,3)*C.rankp),0)+C.aspp*(err<1e-6?0:err);
    if(!best||pen<best.pen)best={pen,r:[x0,x1,y0,y1],kinds:t.map((x,k)=>x.p?'deduit':cands[k].length===1&&cands[k][0]===0?'plat':'monte')}}
  return best;
}
// chaque côté affiné point par point (40 profils, passage le plus net dans le bon sens à ± refw mm) → 4 droites → 4 coins de la vue
function cgCaseRefine(R,r,kinds){
  const[xl,xr,yt,yb]=r,{w,h,L}=R,mm=(yb-yt)/88,C=CG_CASE,lines=[];let nl=0;
  const at=(x,y)=>{x=Math.min(w-1.001,Math.max(0,x));y=Math.min(h-1.001,Math.max(0,y));const x0=Math.trunc(x),y0=Math.trunc(y),fx=x-x0,fy=y-y0,i=y0*w+x0;
    return L[i]*(1-fx)*(1-fy)+L[i+1]*fx*(1-fy)+L[i+w]*(1-fx)*fy+L[i+w+1]*fx*fy};
  [[0,xl,1,yt,yb],[0,xr,-1,yt,yb],[1,yt,1,xl,xr],[1,yb,-1,xl,xr]].forEach(([ax,pos,inw,lo,hi],k)=>{
    const base=ax?{mx:(xl+xr)/2,my:pos,dx:1,dy:0}:{mx:pos,my:(yt+yb)/2,dx:0,dy:1};
    if(kinds[k]==='deduit'){lines.push(base);return}
    const offs=[];for(let o=-1.4*mm;o<1.6*mm;o+=0.5)offs.push(o);
    const ts=[];for(let t=0;t<40;t++)ts.push(lo+0.1*(hi-lo)+0.8*(hi-lo)*t/39);
    const Pr=ts.map(t=>offs.map(o=>ax?at(t,pos+inw*o):at(pos+inw*o,t)));
    const inn=cgMedian(Pr.flatMap(p=>p.filter((_,i)=>offs[i]>0.6*mm&&offs[i]<1.4*mm))),out=cgMedian(Pr.flatMap(p=>p.filter((_,i)=>offs[i]<-0.6*mm)));
    const sg=kinds[k]==='monte'||inn>=out?1:-1,pts=[];
    Pr.forEach((p,j)=>{const n=p.length,g=new Float32Array(n);for(let i=2;i<n-2;i++)g[i]=sg*(p[i+1]+p[i+2]-p[i-1]-p[i-2]);
      let bi=-1;for(let i=0;i<n;i++)if(Math.abs(offs[i])<=C.refw*mm&&(bi<0||g[i]>g[bi]))bi=i;
      if(bi<1||bi>=n-1||g[bi]<C.rg)return;
      const a=g[bi-1],b=g[bi],c=g[bi+1],den=a-2*b+c,f=den<0?0.5*(a-c)/den:0,o=offs[bi]+0.5*Math.max(-0.5,Math.min(0.5,f));
      pts.push(ax?[ts[j],pos+inw*o]:[pos+inw*o,ts[j]])});
    if(pts.length<15)lines.push(base);else{lines.push(cgFitLine(pts));nl++}});
  const Q=[cgCross(lines[0],lines[2]),cgCross(lines[1],lines[2]),cgCross(lines[1],lines[3]),cgCross(lines[0],lines[3])];
  return Q.some(q=>!q)?null:{Q,nl};
}
// photo → {C (coins dans la photo), sides (combien franchissent une bande sombre), pen, nl} ou null
function cgCase(o){
  const R=cgCaseView(o);if(!R)return null;
  let b=cgCaseSearch(R,null);if(!b)return null;
  b=cgCaseSearch(R,b.r)||b;
  // étui : au moins 2 côtés parmi gauche, droit et haut franchissent une bande sombre étroite (la paroi du toploader) ; sinon (carte
  // nue sur un fond clair, sa bordure sombre ressemble à une bande) rien n'est franchi
  let cs=cgCaseInward(R,b.r);const mm=(b.r[3]-b.r[2])/88,etui=cs.slice(0,3).filter(c=>c.length&&c[0]>0&&c[0]<=CG_CASE.band*mm).length>=2;
  if(!etui)cs=cs.map(()=>[0]);
  const rc=cgCaseReconcile(b.r,cs),F=rc&&cgCaseRefine(R,rc.r,rc.kinds);if(!F)return null;
  const C=F.Q.map(([i,j])=>R.fwd(i,j));if(C.some(p=>!p))return null;
  return{C:C.map(([x,y])=>[x+0.5,y+0.5]),etui,kinds:rc.kinds,pen:rc.pen,nl:F.nl,score:b.s};
}
// la carte tournée d'un demi-tour (photo prise à l'envers) : mêmes coins, dans l'autre sens
const cgTurn=C=>[C[2],C[3],C[0],C[1]];
// rectangle centré aux proportions d'une carte (coins à placer à la main quand rien n'est trouvé)
function cgDefault(w,h){const ch=Math.min(h*0.8,w*0.8/CG_RATIO),cw=ch*CG_RATIO,x0=(w-cw)/2,y0=(h-ch)/2;return[[x0,y0],[x0+cw,y0],[x0+cw,y0+ch],[x0,y0+ch]]}

/* ---------- les 4 coins à la main : poignées au doigt (loupe) ou au clavier ---------- */
// box : élément où dessiner ; o : la photo {d, w, h} ; C : coins de départ ; done(C) quand on valide. Zones de toucher ≥ 24 px.
// Retour du 3 déc. 2026 : la photo prend toute la place libre de la fenêtre ; glisser à l'intérieur du cadre le déplace en entier (sans
// sortir de la photo) ; zoom au pincement, aux boutons + / −, à la molette et aux touches + / −, vue déplacée au doigt hors du cadre ;
// au clavier : flèches = coin choisi, Maj + flèches = cadre entier.
// op.big (gradation) : image plus grande (≈ 72 % de la hauteur de l'écran), coin choisi = zoom ×4 sur ce coin, loupe plus grosse
function cgCornerEditor(box,o,C,done,op={}){
  const clampP=([px,py])=>[Math.max(0,Math.min(o.w,px)),Math.max(0,Math.min(o.h,py))];
  C=C.map(clampP);let sel=0,z=1,vx=0,vy=0;
  box.innerHTML=`<div class="cg-ed"><canvas class="cg-cv" tabindex="0" role="img" aria-label="${esc(t('cg_canvas'))}"></canvas><canvas class="cg-loupe" hidden></canvas></div>
    <div class="cg-bar"><div class="cg-corners" role="group" aria-label="${esc(t('cg_corners'))}">${[0,1,2,3].map(i=>`<button type="button" class="chip ${i?'':'on'}" data-cgc="${
      i}" aria-pressed="${!i}">${t('cg_c'+i)}</button>`).join('')}</div>
    <div class="cg-zoom"><button type="button" class="chip" data-cgz="-1" aria-label="${esc(t('cg_zoom_out'))}">−</button><button type="button" class="chip" data-cgz="1" aria-label="${
      esc(t('cg_zoom_in'))}">+</button></div></div>
    <div class="gc-btns"><button type="button" class="btn" data-cgreset>${t('cg_reset')}</button><button type="button" class="btn primary" data-cgok>${t('cg_ok')}</button></div>`;
  const cv=box.querySelector('.cg-cv'),loupe=box.querySelector('.cg-loupe');
  const src=document.createElement('canvas');src.width=o.w;src.height=o.h;src.getContext('2d').putImageData(new ImageData(o.d,o.w,o.h),0,0);
  // place libre : largeur de la fenêtre, hauteur de l'écran moins le reste de la fenêtre (titre, consigne, boutons)
  cv.style.width=cv.style.height='1px';const md=box.closest('.modal'),avW=Math.max(200,box.clientWidth||320);
  const avH=op.big?Math.max(320,Math.round((window.innerHeight||700)*0.72)):Math.max(220,(window.innerHeight||700)-(md?md.getBoundingClientRect().height:300)-12);
  const sc=Math.min(avW/o.w,avH/o.h),cssW=Math.floor(o.w*sc),cssH=Math.floor(o.h*sc),dpr=Math.min(2,window.devicePixelRatio||1);
  cv.style.width=cssW+'px';cv.style.height=cssH+'px';cv.width=Math.round(cssW*dpr);cv.height=Math.round(cssH*dpr);
  const x=cv.getContext('2d'),R=12,ZMAX=8,S=()=>sc*z,toS=([px,py])=>[(px-vx)*S(),(py-vy)*S()];
  const clampView=()=>{const s=S();vx=Math.max(0,Math.min(o.w-cssW/s,vx));vy=Math.max(0,Math.min(o.h-cssH/s,vy))};
  function paint(){
    const s=S();x.setTransform(dpr,0,0,dpr,0,0);x.clearRect(0,0,cssW,cssH);x.drawImage(src,vx,vy,cssW/s,cssH/s,0,0,cssW,cssH);
    const P=C.map(toS),path=()=>{x.beginPath();P.forEach(([px,py],i)=>i?x.lineTo(px,py):x.moveTo(px,py));x.closePath()};
    x.fillStyle='rgba(0,0,0,.35)';x.beginPath();x.rect(0,0,cssW,cssH);P.forEach(([px,py],i)=>i?x.lineTo(px,py):x.moveTo(px,py));x.closePath();x.fill('evenodd');
    x.strokeStyle='#2ee6c8';x.lineWidth=2;path();x.stroke();
    P.forEach(([px,py],i)=>{x.beginPath();x.arc(px,py,R,0,Math.PI*2);x.fillStyle=i===sel?'rgba(46,230,200,.45)':'rgba(255,255,255,.25)';x.fill();
      x.lineWidth=i===sel?3:2;x.strokeStyle=i===sel?'#2ee6c8':'#fff';x.stroke()});
  }
  function showLoupe(i){
    const Z=op.big?4:3,L=op.big?150:110,lx=loupe.getContext('2d'),[px,py]=C[i],[qx,qy]=toS(C[i]);loupe.hidden=false;loupe.width=L*dpr;loupe.height=L*dpr;loupe.style.width=L+'px';loupe.style.height=L+'px';
    loupe.style.left=Math.max(0,Math.min(cssW-L,qx-L/2))+'px';loupe.style.top=(qy-L-28<0?qy+28:qy-L-28)+'px';
    lx.setTransform(dpr,0,0,dpr,0,0);const r=L/(Z*S());lx.drawImage(src,px-r/2,py-r/2,r,r,0,0,L,L);
    lx.strokeStyle='#2ee6c8';lx.lineWidth=1.5;lx.beginPath();lx.moveTo(L/2,0);lx.lineTo(L/2,L);lx.moveTo(0,L/2);lx.lineTo(L,L/2);lx.stroke();
  }
  // zoom : le point (sx, sy) de l'écran reste sous le doigt / la souris
  const zoomAt=(nz,sx,sy)=>{const ix=vx+sx/S(),iy=vy+sy/S();z=Math.max(1,Math.min(ZMAX,nz));vx=ix-sx/S();vy=iy-sy/S();clampView();paint()};
  // le coin p reste visible après un déplacement au clavier ou le choix d'un coin
  const see=p=>{const s=S(),w=cssW/s,h=cssH/s;if(p[0]<vx||p[0]>vx+w)vx=p[0]-w/2;if(p[1]<vy||p[1]>vy+h)vy=p[1]-h/2;clampView()};
  // cadre entier déplacé de (dx, dy) depuis C0, sans qu'aucun coin sorte de la photo
  const shift=(C0,dx,dy)=>{const xs=C0.map(p=>p[0]),ys=C0.map(p=>p[1]);
    dx=Math.max(-Math.min(...xs),Math.min(o.w-Math.max(...xs),dx));dy=Math.max(-Math.min(...ys),Math.min(o.h-Math.max(...ys),dy));C=C0.map(p=>[p[0]+dx,p[1]+dy])};
  const selBtns=()=>box.querySelectorAll('[data-cgc]').forEach(b=>{const on=+b.dataset.cgc===sel;b.classList.toggle('on',on);b.setAttribute('aria-pressed',on)});
  const scr=ev=>{const r=cv.getBoundingClientRect();return[ev.clientX-r.left,ev.clientY-r.top]};
  const pos=ev=>{const[sx,sy]=scr(ev);return[vx+sx/S(),vy+sy/S()]};
  const near=p=>{let best=-1,bd=28/S();C.forEach(([cx,cy],i)=>{const d=Math.hypot(cx-p[0],cy-p[1]);if(d<bd){bd=d;best=i}});return best};
  // gestes : coin (près d'une poignée), cadre (à l'intérieur), vue (ailleurs, zoomé), pincement (deux doigts)
  const pts=new Map();let mode='',drag=-1,off=[0,0],p0=null,C0=null,pinch=null;
  cv.onpointerdown=ev=>{
    pts.set(ev.pointerId,[ev.clientX,ev.clientY]);try{cv.setPointerCapture(ev.pointerId)}catch(_){}
    if(pts.size===2){ev.preventDefault();mode='pinch';drag=-1;loupe.hidden=true;const[a,b]=[...pts.values()],r=cv.getBoundingClientRect(),mx=(a[0]+b[0])/2-r.left,my=(a[1]+b[1])/2-r.top;
      pinch={d:Math.hypot(a[0]-b[0],a[1]-b[1])||1,z,I:[vx+mx/S(),vy+my/S()]};return}
    if(pts.size>2)return;
    const p=pos(ev),i=near(p);mode='';
    if(i>=0){ev.preventDefault();mode='corner';sel=drag=i;off=[C[i][0]-p[0],C[i][1]-p[1]];selBtns();paint();showLoupe(i)}
    else if(cgInside(p,C)){ev.preventDefault();mode='frame';p0=p;C0=C.map(q=>[...q])}
    else if(z>1){ev.preventDefault();mode='pan';p0=[ev.clientX,ev.clientY]}
  };
  cv.onpointermove=ev=>{
    if(!pts.has(ev.pointerId)){const p=pos(ev);cv.style.cursor=near(p)>=0?'grab':cgInside(p,C)?'move':z>1?'grab':'';return}
    pts.set(ev.pointerId,[ev.clientX,ev.clientY]);
    if(mode==='pinch'&&pts.size===2){const[a,b]=[...pts.values()],r=cv.getBoundingClientRect(),mx=(a[0]+b[0])/2-r.left,my=(a[1]+b[1])/2-r.top;
      z=Math.max(1,Math.min(ZMAX,pinch.z*Math.hypot(a[0]-b[0],a[1]-b[1])/pinch.d));vx=pinch.I[0]-mx/S();vy=pinch.I[1]-my/S();clampView();paint()}
    else if(mode==='corner'){const p=pos(ev);C[drag]=clampP([p[0]+off[0],p[1]+off[1]]);paint();showLoupe(drag)}
    else if(mode==='frame'){const p=pos(ev);shift(C0,p[0]-p0[0],p[1]-p0[1]);paint()}
    else if(mode==='pan'){const s=S();vx-=(ev.clientX-p0[0])/s;vy-=(ev.clientY-p0[1])/s;p0=[ev.clientX,ev.clientY];clampView();paint()}
  };
  cv.onpointerup=cv.onpointercancel=ev=>{pts.delete(ev.pointerId);if(!pts.size||mode==='pinch'){mode='';drag=-1;loupe.hidden=true}};
  cv.addEventListener('wheel',ev=>{ev.preventDefault();const[sx,sy]=scr(ev);zoomAt(z*(ev.deltaY<0?1.25:0.8),sx,sy)},{passive:false});
  cv.onkeydown=ev=>{
    if(ev.key==='+'||ev.key==='='||ev.key==='-'){ev.preventDefault();zoomAt(z*(ev.key==='-'?1/1.5:1.5),cssW/2,cssH/2);return}
    const st=1/S(),d={ArrowLeft:[-st,0],ArrowRight:[st,0],ArrowUp:[0,-st],ArrowDown:[0,st]}[ev.key];
    if(!d)return;ev.preventDefault();
    if(ev.shiftKey)shift(C,d[0]*5,d[1]*5);else C[sel]=clampP([C[sel][0]+d[0],C[sel][1]+d[1]]);see(C[sel]);paint()};
  box.querySelectorAll('[data-cgc]').forEach(b=>b.onclick=()=>{sel=+b.dataset.cgc;selBtns();if(op.big){z=Math.max(z,4);const s=S();vx=C[sel][0]-cssW/s/2;vy=C[sel][1]-cssH/s/2;clampView()}else see(C[sel]);paint();cv.focus({preventScroll:true})});
  box.querySelectorAll('[data-cgz]').forEach(b=>b.onclick=()=>{zoomAt(z*(+b.dataset.cgz>0?1.5:1/1.5),cssW/2,cssH/2);cv.focus({preventScroll:true})});
  box.querySelector('[data-cgreset]').onclick=()=>{C=cgDefault(o.w,o.h);z=1;vx=vy=0;paint()};
  box.querySelector('[data-cgok]').onclick=()=>done(cgOrder(C));
  paint();
}
