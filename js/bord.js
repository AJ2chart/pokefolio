'use strict';
/* ============ Vrai bord de la carte et centrage (lot 10b, 22 déc. 2026 ; dans l'app depuis le lot 14a ; briefs tri-gradation.md, moteur-dans-app.md) ============
   Entrée : la photo et la position de l'IMPRESSION trouvée par js/trouver.js. Sortie, par côté : le vrai bord (la découpe), cherché sur
   la photo dans une bande étroite autour de cette position, ou « non visible » ; jamais déduit de l'image officielle (cela donnerait 50/50).
   Chaque côté est redressé en bande (80 lignes le long du côté, 12 px/mm, de 3,5 mm dehors à 7 mm dedans), puis :
   1. dessin : décalage local entre l'image officielle et la photo (objectif, carte bombée) → courbe douce a + b·u + c·(u² − 1/3), u de −1 à 1 ;
   2. bord : courbes de même forme les mieux marquées près du dessin. La plus à l'INTÉRIEUR est gardée : une ombre, le cadre noir ou l'étui
      derrière la carte sont toujours plus loin, et souvent plus contrastés que la carte. D'où aussi le logarithme (une carte sombre sur
      un fond sombre) et le plafond (un passage net vaut autant qu'un passage très net) ;
   3. contrôles : la taille imprimée est connue, donc un bord trop loin du dessin n'est pas celui de la carte ;
   4. centrage : cadre intérieur de l'image officielle, reporté sur la photo par le décalage du dessin, moins le vrai bord.
   Réglages faits sur les 36 photos du banc (tests/trouver_mesure.py). */

// min : bande au moins aussi marquée (0 à 1) ; deep/minDeep : au-delà de 0,5 mm à l'intérieur (texte du bas, reflets) il faut un bord franc ;
// far : si un cadre ou un étui est vu, un bord à plus de 0,7 mm dehors est le sien ; sum : écart de taille permis (mm, deux côtés opposés)
const LE={K:12,out:3.5,in:7,n:80,log:25,floor:12,cap:60,min:0.42,deep:0.5,minDeep:0.8,far:-0.7,sum:1,dbl:0.7};
const LE_W=Math.round((LE.out+LE.in)*LE.K),LE_O=LE.out*LE.K,LE_S=['l','r','t','b'];
const leU=i=>2*i/(LE.n-1)-1,leCurve=(a,b,c,u)=>a+b*u+c*(u*u-1/3);
const LE_T0=0.07,LE_T1=0.93;   // partie du côté lue : les coins arrondis sont laissés de côté
// point (d px de l'impression vers l'intérieur, t de 0 à 1 le long du côté) → pixel de la photo
function lePoint(H,k,d,t){
  const W=63*LE.K,Q=88*LE.K,x=k==='l'?d:k==='r'?W-d:t*W,y=k==='t'?d:k==='b'?Q-d:t*Q;
  const p=lfApply(H,x*LF.W/W-0.5,y*LF.H/Q-0.5);return[p[0]+0.5,p[1]+0.5];   // OpenCV compte depuis le centre des pixels, cgAt depuis leur coin
}
// bande d'un côté : v (couleurs, 3 par point), ok (point dans la photo)
function leStrip(o,H,k){
  const v=new Float32Array(LE.n*LE_W*3),ok=new Uint8Array(LE.n*LE_W).fill(1),px=[0,0,0],m=4;
  for(let i=0;i<LE.n;i++)for(let s=0;s<m;s++){
    const t=LE_T0+(LE_T1-LE_T0)*(i*m+s)/(LE.n*m-1);
    for(let j=0;j<LE_W;j++){
      const[x,y]=lePoint(H,k,j-LE_O,t),q=i*LE_W+j;if(!(x>=0&&y>=0&&x<o.w-1&&y<o.h-1))ok[q]=0;
      const c=cgAt(o,Math.max(0,Math.min(o.w-1.01,x)),Math.max(0,Math.min(o.h-1.01,y)),px);
      v[q*3]+=c[0]/m;v[q*3+1]+=c[1]/m;v[q*3+2]+=c[2]/m;
    }
  }
  return{v,ok};
}
// flou de Gauss d'un plan LE.n × LE_W : sx en travers du bord, sy le long du bord (efface le grain et les veines du bois)
function leBlur(a,sx,sy){
  const ker=s=>{const r=Math.ceil(3*s),k=[];let t=0;for(let i=-r;i<=r;i++){const g=Math.exp(-i*i/(2*s*s));k.push(g);t+=g}return k.map(g=>g/t)};
  const kx=ker(sx),ky=ker(sy),rx=kx.length>>1,ry=ky.length>>1,b=new Float32Array(a.length),r=new Float32Array(a.length);
  const re=(i,n)=>i<0?-i:i>=n?2*n-2-i:i;
  for(let i=0;i<LE.n;i++)for(let j=0;j<LE_W;j++){let s=0;for(let q=-rx;q<=rx;q++)s+=kx[q+rx]*a[i*LE_W+re(j+q,LE_W)];b[i*LE_W+j]=s}
  for(let i=0;i<LE.n;i++)for(let q=-ry;q<=ry;q++){const w=ky[q+ry],p=re(i+q,LE.n)*LE_W;for(let j=0;j<LE_W;j++)r[i*LE_W+j]+=w*b[p+j]}
  return r;
}
// force des passages d'une couleur à une autre (tous sens confondus) ; log : contrastes relatifs
function leGrad(S,sx,log){
  const g=new Float32Array(LE.n*LE_W);
  for(let c=0;c<3;c++){
    const p=new Float32Array(g.length);for(let q=0;q<p.length;q++){const v=S.v[q*3+c];p[q]=log?100*Math.log(1+v/LE.log):v}
    const b=leBlur(p,sx,1.5);
    for(let i=0;i<LE.n;i++)for(let j=1;j<LE_W-1;j++){const q=i*LE_W+j;if(S.ok[q-1]&&S.ok[q+1])g[q]+=Math.abs(b[q+1]-b[q-1])}
  }
  return g;
}
// force ramenée à 0-1 ligne par ligne, entre les colonnes lo et hi ; les très forts passages gardent un léger avantage (milieu d'un bord flou)
function leNorm(g,lo,hi,cap){
  const N=new Float32Array(g.length);lo=Math.max(0,Math.round(lo));hi=Math.min(LE_W,Math.round(hi));
  for(let i=0;i<LE.n;i++){
    const r=Float32Array.from(g.subarray(i*LE_W+lo,i*LE_W+hi)).sort(),top=Math.max(LE.floor,r[Math.floor(0.96*(r.length-1))]),m=Math.min(cap,top);
    for(let j=0;j<LE_W;j++){const v=g[i*LE_W+j];N[i*LE_W+j]=Math.min(1,v/m)+0.04*Math.min(1,v/top)}
  }
  return N;
}
// pour chaque position a (de a0 à a1, pas st) : meilleure courbe {a,b,c,s} ; b et c à moins de rb et rc de b0 et c0
function leCurves(N,w,a0,a1,st,b0,rb,c0,rc){
  const out=[];for(let a=a0;a<a1;a+=st)out.push({a,b:b0,c:c0,s:-1});
  const sh=new Float32Array(LE.n);
  for(let b=-rb;b<=rb+0.01;b+=1.5)for(let c=-rc;c<=rc+0.01;c+=1.5){
    const pen=0.004*(Math.abs(b)+Math.abs(c));for(let i=0;i<LE.n;i++)sh[i]=leCurve(0,b0+b,c0+c,leU(i));
    for(const P of out){
      let s=0;for(let i=0;i<LE.n;i++){const x=Math.max(0,Math.min(w-1.01,P.a+sh[i])),j=x|0,f=x-j,q=i*w+j;s+=N[q]*(1-f)+N[q+1]*f}
      s=s/LE.n-pen;if(s>P.s){P.s=s;P.b=b0+b;P.c=c0+c}
    }
  }
  return out;
}
const lePeaks=(L,r)=>L.filter((p,i)=>i&&i<L.length-1&&L.slice(Math.max(0,i-r),i+r+1).every(q=>q.s<=p.s));

// dérivée de la luminosité en travers du bord : ce qui se compare entre l'image officielle et la photo
function leProfile(S){
  const l=new Float32Array(LE.n*LE_W),d=new Float32Array(l.length);for(let q=0;q<l.length;q++)l[q]=0.299*S.v[q*3]+0.587*S.v[q*3+1]+0.114*S.v[q*3+2];
  const b=leBlur(l,2,1.2);for(let i=0;i<LE.n;i++)for(let j=1;j<LE_W-1;j++)d[i*LE_W+j]=b[i*LE_W+j+1]-b[i*LE_W+j-1];
  return d;
}
// image officielle, une fois : par côté, le profil du dessin et F, le cadre intérieur (mm ; null : carte sans bordure imprimée)
function leRef(o){
  const sx=o.w/LF.W,sy=o.h/LF.H,H=[sx,0,(sx-1)/2,0,sy,(sy-1)/2,0,0,1],R={};
  for(const k of LE_S){
    const S=leStrip(o,H,k),lo=LE_O+1.6*LE.K,hi=LE_O+5.5*LE.K,N=leNorm(leGrad(S,1.3,false),lo,hi,1e9);
    const P=lePeaks(leCurves(N,LE_W,lo,hi,1,0,1.5,0,0),5).filter(p=>p.s>0.5);
    R[k]={d:leProfile(S),F:P.length?(P[0].a-LE_O)/LE.K:null};
  }
  return R;
}
// décalage du dessin sur ce côté de la photo (px, + = vers l'intérieur), par ressemblance de 1,4 à 5,4 mm du bord
function leShift(A,B){
  const x0=LE_O+Math.round(1.4*LE.K),x1=LE_O+Math.round(5.4*LE.K),m=Math.round(1.6*LE.K),pad=14,w=2*m+1+2*pad,N=new Float32Array(LE.n*w);
  for(let i=0;i<LE.n;i++){
    const r=i*LE_W;let aa=0;for(let x=x0;x<x1;x++)aa+=A[r+x]**2;
    for(let d=-m;d<=m;d++){let ab=0,bb=0;for(let x=x0;x<x1;x++){const v=B[r+x+d];ab+=A[r+x]*v;bb+=v*v}
      N[i*w+d+m+pad]=Math.max(0,ab/(Math.sqrt(aa)+20)/(Math.sqrt(bb)+20))}
  }
  const L=leCurves(N,w,pad,pad+2*m+1,1,0,12,0,9);let j=0;L.forEach((p,i)=>{if(p.s>L[j].s)j=i});
  const p=L[j],y0=L[j-1]?.s,y2=L[j+1]?.s,q=y0!=null&&y2!=null?(y0-y2)/(2*(y0-2*p.s+y2)-1e-9):0;
  return{a:p.a-pad-m+q,b:p.b,c:p.c,s:p.s};
}
// un côté de la photo : dessin (d) et bords possibles (P, du plus à l'extérieur au plus à l'intérieur ; e : distance au dessin en mm, + = dedans)
function leSide(o,H,R,k){
  const S=leStrip(o,H,k),d=leShift(R[k].d,leProfile(S)),x=LE_O+d.a,g=leGrad(S,1.1,true);
  const N=leNorm(g,x-1.8*LE.K,x+1.4*LE.K,LE.cap);
  const P=lePeaks(leCurves(N,LE_W,x-1.9*LE.K,x+1.4*LE.K,0.5,d.b,3,d.c,6),4).filter(p=>p.s>LE.min).map(p=>({...p,e:(p.a-x)/LE.K}));
  return{d,P,F:R[k].F};
}
// choix du bord de chaque côté ; why : raison d'un bord « non visible »
function leChoose(S){
  for(const k of LE_S){const s=S[k];s.E=s.P.filter(p=>p.e<LE.deep||p.s>LE.minDeep).pop()||null;s.why=s.E?'':'aucun'}
  const dbl=LE_S.some(k=>S[k].E&&S[k].P.some(p=>p.e<S[k].E.e-LE.dbl&&p.s>0.5));
  if(dbl)for(const k of LE_S)if(!S[k].why&&S[k].E.e<LE.far)S[k].why='cadre';
  for(const[p,q]of[['l','r'],['t','b']]){
    const A=S[p],B=S[q];if(!A.E||!B.E)continue;
    const t=A.E.e+B.E.e;if(Math.abs(t)<=LE.sum)continue;
    const sg=Math.sign(t),worst=A.E.e*sg>B.E.e*sg?A:B;
    for(const s of[A,B])if(!s.why&&(s===worst||s.E.e*sg>-LE.far))s.why='taille';
  }
}
// marge ± d'un sens (G/D ou H/B), en points (lot 14b, 23 déc. 2026) : erreur possible en mm, rapportée à la somme w des deux bordures.
// - base : lecture normale d'une photo nette ;
// - désaccord : la taille de la carte est connue. Si les deux bords opposés, ensemble, s'en écartent de t mm, l'un des deux peut porter
//   tout l'écart : t / 2 sur le centrage. De même si un autre bord plausible (force ≥ rs) est tout près de celui retenu : à moins de ri mm
//   à l'intérieur (écarté à tort ?), ro mm à l'extérieur (plus loin, c'est l'étui ou l'ombre) ;
// - bord faible : moins marqué que s0 (bas d'un étui sur fond sombre, illisible à l'œil sur 3 photos du banc) ;
// - image petite : au-dessous de px pixels par mm, chaque pixel compte davantage.
// Réglée sur les 36 photos du banc et sur les mêmes photos abîmées (réduites, floues, sombres) : tests/trouver_mesure.py, partie marge.
const LE_U={base:0.08,s0:0.8,weak:0.4,rs:0.5,ri:0.8,ro:0.5,px:10,res:0.2};
// écart (mm) entre le bord retenu et l'autre bord plausible le plus éloigné ; 0 : aucun doute
function leRival(s){
  const L=s.P.filter(p=>p.s>=LE_U.rs).map(p=>p.e-s.E.e).filter(d=>d<LE_U.ri&&d>-LE_U.ro).map(Math.abs);
  return Math.max(0,...L);
}
function leMarge(A,B,w,ppm){
  const U=LE_U,mm=U.base+Math.max(Math.abs(A.E.e+B.E.e),leRival(A),leRival(B))/2
    +U.weak*(Math.max(0,U.s0-A.E.s)+Math.max(0,U.s0-B.E.s))+U.res*Math.max(0,1/ppm-1/U.px);
  return Math.ceil(1000*mm/w)/10;
}
// vrai bord des 4 côtés et centrage ; H : homographie rendue par lfFind (image officielle → photo), R : leRef
// bord, cadre : courbes sur la photo ; lr, tb : comme gcRatio, seulement si les deux bords opposés sont visibles ;
// u : {lr, tb} marge ± de chacun, en points (null comme lui) ; peut dépasser GC_UMAX : à borner avec gcUcap pour l'enregistrer
function lfEdges(o,H,R){
  const t0=performance.now(),S={},r={cotes:{},lr:null,tb:null,u:{lr:null,tb:null}};for(const k of LE_S)S[k]=leSide(o,H,R,k);
  leChoose(S);
  const line=(k,p,add)=>Array.from({length:21},(_,i)=>{const u=i/10-1;return lePoint(H,k,leCurve(p.a,p.b,p.c,u)+add,LE_T0+(LE_T1-LE_T0)*(u+1)/2)});
  for(const k of LE_S){
    const s=S[k],vu=!s.why,w=vu&&s.F?s.F-s.E.e:null;
    r.cotes[k]={vu,why:s.why,e:s.E?s.E.e:null,s:s.E?s.E.s:0,w,bord:vu?line(k,s.E,-LE_O):null,cadre:s.F?line(k,s.d,s.F*LE.K):null};
  }
  const c=r.cotes,pc=(a,b)=>a.w>0&&b.w>0?Math.round(Math.max(a.w,b.w)/(a.w+b.w)*1000):null;
  r.lr=pc(c.l,c.r);r.tb=pc(c.t,c.b);
  const at=(k,t)=>lePoint(H,k,0,t),len=(p,q)=>Math.hypot(p[0]-q[0],p[1]-q[1]),ppm=(len(at('l',0),at('l',1))+len(at('r',0),at('r',1)))/176;
  for(const[k,p,q]of[['lr','l','r'],['tb','t','b']])if(r[k])r.u[k]=leMarge(S[p],S[q],c[p].w+c[q].w,ppm);
  r.ms=Math.round(performance.now()-t0);
  return r;
}
