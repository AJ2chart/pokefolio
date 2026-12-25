'use strict';
/* ============ « Vérifier pour la gradation » : centrage recto ET verso, bords et coins (1er déc. 2026) ============
   Tout se fait dans le téléphone (canvas, aucune bibliothèque) : aucune photo n'est gardée ni envoyée, seules les mesures
   sont enregistrées sur l'exemplaire (champ gc, synchronisé avec la collection). Le résultat est toujours la note MAXIMALE
   que le centrage permet, jamais une note prévue ; la mesure est approximative (± 1 point). */

// Barèmes de centrage, en % du côté le plus large (55 = 55/45). f = recto [compatible jusqu'à, en limite jusqu'à] ;
// b = verso (null = non précisé par la société). Relevés le 1er déc. 2026 sur les pages officielles, textes exacts ci-dessous.
const GRADE_CENTER={
  d:'2026-12-01',
  psa:{name:'PSA',ok:true,src:'https://www.psacard.com/resources/cardgradingstandards',
    // 10 : « within a tolerance not to exceed approximately 55/45 to 60/40 percent on the front, and 75/25 percent on the reverse »
    // 9 : « approximately 60/40 to 65/35 or better on the front and 90/10 or better on the reverse »
    // 8 : « approximately 65/35 to 70/30 or better on the front and 90/10 or better on the reverse »
    // 7 : « approximately 70/30 to 75/25 or better on the front and 90/10 or better on the back »
    // 6 : « 80/20 or better on the front and 90/10 or better on the reverse » ; 5 et 4 : « 85/15 or better on the front and 90/10 »
    // 3 : « 90/10 or better on the front and back »
    grades:[{g:'10',f:[55,60],b:75},{g:'9',f:[60,65],b:90},{g:'8',f:[65,70],b:90},{g:'7',f:[70,75],b:90},{g:'6',f:[80,80],b:90},
      {g:'5',f:[85,85],b:90},{g:'3',f:[90,90],b:90}]},
  cgc:{name:'CGC',ok:true,src:'https://www.cgccards.com/card-grading/grading-scale/',
    // Gem Mint 10 : « Centering is not to exceed approximately 55/45, and reverse centering is not to exceed 75/25 »
    // Pristine 10 : « The centering is 50/50 » (verso non précisé). En dessous de 10, CGC ne donne des chiffres que
    // « for sports and non-sports cards » : rien pour les cartes TCG, donc rien d'affiché.
    grades:[{g:'Gem Mint 10',f:[55,55],b:75}],
    elite:[{k:'cgc_pristine',f:50,b:null}]},
  bgs:{name:'BGS',ok:true,src:'https://www.beckett.com/grading/scale',sub:true,
    // sous-note de centrage (texte de la page officielle, copié par l'utilisateur le 1er déc. 2026 : page protégée contre les robots)
    // Pristine 10 : « 50/50 all around on front. 55/45 or better on back. » ; Gem Mint 9.5 : « 55/45 both ways on front. 60/40 or better
    // on back. » ; Mint 9 : « 55/45 both ways on front. 70/30 or better on back. » ; 8 : « 60/40 both ways or better on front. 80/20 or
    // better on back. » ; 7 : « 65/35 … 90/10 » ; 6 : « 70/30 … 95/5 ». Black Label : les 4 sous-notes à 10 ; Gold Label (Pristine 10) :
    // « allows for one small imperfection under magnification resulting in ONE 9.5 and THREE 10's in any combination of subgrade categories ».
    // Le 9.5 toléré du Gold peut être celui du centrage : sa limite est donc celle du 9.5 (corrigé le 22 déc. 2026, avant : 50/50 et 55/45).
    grades:[{g:'10',f:[50,50],b:55},{g:'9.5',f:[55,55],b:60},{g:'9',f:[55,55],b:70},{g:'8',f:[60,60],b:80},{g:'7',f:[65,65],b:90},
      {g:'6',f:[70,70],b:95}],
    elite:[{k:'bgs_gold',f:55,b:60},{k:'bgs_black',f:50,b:55}]},
};
const GC_U=1;                     // incertitude par défaut, en points (lignes placées à la main, mesures enregistrées avant le 13 déc.)
const GC_K=12;                    // carte redressée : 12 pixels par millimètre (63 × 88 mm → 756 × 1056)
// photo lue jusqu'à 4000 px de côté (2000 avant le 13 déc.) : sur le banc, erreur moyenne 0,42 → 0,25 point, maximale 1,1 → 0,8,
// temps presque inchangé ; le redressement à 24 px/mm a été essayé et écarté (petit gain, calcul doublé). Le scan garde sa limite.
const GC_MAXPX=4000;
const GC_W=63*GC_K,GC_H=88*GC_K;
const GC_ZONES=['tl','tr','bl','br','t','r','b','l'];   // 4 coins puis 4 bords
const GC_WLIGHT=205;   // luminosité de bordure au-delà de laquelle le blanchiment n'est plus repérable (banc du 13 déc. : argent 191 repéré)
const GC_CHK=['corners','edges','surface','crease'];

/* ---------- barème : état d'une face, note maximale, statut ---------- */
// % du côté le plus large de la face (le pire des deux sens), à partir des dixièmes enregistrés ({lr:552,tb:518} → 55.2)
const gcWorst=m=>m?Math.max(m.lr,m.tb)/10:null;
// marge d'incertitude d'une face enregistrée, en points (u en dixièmes ; absente : GC_U)
const gcU=m=>m&&Number.isInteger(m.u)?m.u/10:GC_U;
// face pour une règle [compatible, limite] (ou un seuil seul), mesure v ± u (13 déc., étape 3 du brief gradation-deux-modes) :
// 'ok' seulement si toute la fourchette passe le seuil strict ; 'ko' si toute la fourchette dépasse la zone « à … » du texte officiel ;
// sinon 'lim' (« en limite ») ; 'na' : la société ne précise rien pour cette face
function gcFaceState(v,rule,u=GC_U){
  if(rule==null)return 'na';
  const [a,b]=Array.isArray(rule)?rule:[rule,rule];
  return v+u<=a?'ok':v-u>Math.max(a,b)?'ko':'lim';
}
// note maximale permise par le centrage, par société affichée : {co, g (null = sous la plus basse), st 'ok'|'lim', by 'f'|'b'|'fb'|'', fna}
// Chaque note exige les deux faces : sans verso, pas de note (need:'b'). Recto non mesurable (sans bordure) : verso seul (fna).
function gcGrades(gc){
  const out=[],fv=gcWorst(gc?.f),bv=gcWorst(gc?.b),fu=gcU(gc?.f),bu=gcU(gc?.b);
  for(const co of ['psa','cgc','bgs']){
    const S=GRADE_CENTER[co];if(!S.ok)continue;
    if(bv==null||(fv==null&&!gc?.nb)){out.push({co,need:bv==null?'b':'f'});continue}
    const top=S.grades[0],sf0=fv==null?'na':gcFaceState(fv,top.f,fu),sb0=gcFaceState(bv,top.b,bu);
    const by=(sf0==='ko'||sf0==='lim'?'f':'')+(sb0==='ko'||sb0==='lim'?'b':'');
    let r={co,g:null,st:'ko',by,fna:fv==null};
    for(const gr of S.grades){
      const sf=fv==null?'na':gcFaceState(fv,gr.f,fu),sb=gcFaceState(bv,gr.b,bu);
      if(sf!=='ko'&&sb!=='ko'){r={co,g:gr.g,st:sf==='lim'||sb==='lim'?'lim':'ok',by,fna:fv==null};break}
    }
    out.push(r);
  }
  return out;
}
// notes spéciales (Pristine, Gold, Black Label) : par face, 'yes' (dans la limite, marge de mesure comprise), 'na' (non précisé), '?' (non
// mesuré) ou le nombre de points de trop ; st (22 déc. 2026) : 'ex' (exclue) dès qu'une face dépasse à coup sûr, '?' s'il manque une
// mesure, sinon 'nex' (pas exclue) : jamais « probable »
function gcElite(gc){
  const out=[],fv=gcWorst(gc?.f),bv=gcWorst(gc?.b),fu=gcU(gc?.f),bu=gcU(gc?.b);
  const one=(v,thr,u)=>thr==null?'na':v==null?'?':gcFaceState(v,thr,u)!=='ko'?'yes':Math.max(1,Math.ceil(v-thr-u));
  for(const co of ['cgc','bgs']){const S=GRADE_CENTER[co];if(!S.ok)continue;
    for(const el of S.elite){const f=one(fv,el.f,fu),b=one(bv,el.b,bu);
      out.push({co,k:el.k,f,b,st:typeof f==='number'||typeof b==='number'?'ex':bv==null||f==='?'?'?':'nex'})}}
  return out;
}
// « Candidate » : PSA 10 et CGC Gem Mint 10 compatibles au recto ET au verso, aucun blanchiment
// signalé, liste entièrement cochée. Tout le reste : « À vérifier ». Appelé aussi par cleanEntry (données venues d'ailleurs).
function gcStatus(g){
  if(!g||!g.b||g.f?.sk||g.b.sk)return 'check';   // face mesurée de biais (6 déc.) : jamais « Candidate »
  if(g.p)return 'check';   // photos du vendeur (14 déc., étape 10) : indicatif, jamais « Candidate »
  const p=GRADE_CENTER.psa.grades[0],c=GRADE_CENTER.cgc.grades[0],fv=gcWorst(g.f),bv=gcWorst(g.b),fu=gcU(g.f),bu=gcU(g.b);
  // recto non mesuré (carte sans bordure comprise) : jamais « Candidate » (lot 11b, RETEX 2 C1)
  const okF=fv!=null&&gcFaceState(fv,p.f,fu)==='ok'&&gcFaceState(fv,c.f,fu)==='ok';
  const okB=gcFaceState(bv,p.b,bu)==='ok'&&gcFaceState(bv,c.b,bu)==='ok';
  const clean=!(g.edges?.b?.length||g.edges?.f?.length),list=Array.isArray(g.chk)&&g.chk.length===GC_CHK.length&&g.chk.every(x=>x===true);
  return okF&&okB&&clean&&list?'cand':'check';
}
// marges (px de la carte redressée) → {lr, tb} en dixièmes du côté le plus large ; s = [part de la gauche, part du haut], pour
// l'affichage seulement (« G/D 48/52 » : la gauche d'abord, RETEX 2 C3), jamais enregistré
function gcRatio(L){
  const l=L.il-L.ol,r=L.or-L.ir,tp=L.it-L.ot,bt=L.ob-L.ib;
  if(!(l>0&&r>0&&tp>0&&bt>0))return null;
  return{lr:Math.round(Math.max(l,r)/(l+r)*1000),tb:Math.round(Math.max(tp,bt)/(tp+bt)*1000),
    s:[Math.round(l/(l+r)*1000),Math.round(tp/(tp+bt)*1000)]};
}
// marge d'une face, en points : « ± 0,8 » (virgule en français)
const gcPm=u=>`± ${u.toFixed(1).replace('.',settings.lang==='fr'?',':'.')}`;
const gcPct=v=>{const a=Math.round(v)/10;return `${String(a).replace('.',settings.lang==='fr'?',':'.')}/${String(Math.round((100-a)*10)/10).replace('.',settings.lang==='fr'?',':'.')}`};

/* ---------- analyse d'image : détection des coins, homographie, redressement et qualité dans js/cardgeom.js (commun avec le scan) ---------- */
const GC_EDGE=0.02;   // contour à moins de 2 % du bord de la photo : étui qui la remplit, ou carte trop près du bord (point C1 du 3 déc.)
const GC_SHARP=0.11,GC_GLARE=0.012;   // réglés sur les images de tests/gradation_t.py : flou de 0,4 mm accepté (± 1 point tenu), 0,6 mm refusé
// cadre intérieur de chaque côté, en px depuis le bord de la carte redressée : couleur de la bordure (bande de 0,5 à 1 mm), puis
// premier passage net vers une autre couleur sur 41 lignes, au dixième de pixel ; médiane. null = pas de bordure unie de ce côté.
// Ligne éblouie (RETEX 2, A6, 21 déc. 2026 : un reflet de 2 mm sur un bord faisait perdre la bordure des 4 côtés) : juste après le
// passage trouvé, presque blanc (≥ GC_SATL sur les 3 couleurs), ou bande nettement plus claire que celle des autres lignes (bord du
// reflet) ; ignorée, sauf si c'est le cas de la plupart des lignes (bordure blanche ou argentée). Il faut alors encore GC_SATMIN
// lignes au lieu de 25. g : nombre de lignes ignorées.
const GC_SATL=245,GC_SATMAX=0.6,GC_SATMIN=12,GC_SATLUM=35;
function gcFrameSide(w,side){
  const horiz=side==='l'||side==='r',len=horiz?w.w:w.h,span=horiz?w.h:w.w,far=side==='r'||side==='b',px=[0,0,0];
  const at=(i,j)=>{const a=far?len-i:i;return horiz?cgAt(w,a,j,px):cgAt(w,j,a,px)};
  const b0=0.5*GC_K,b1=1.0*GC_K,max=Math.round(18*GC_K),pos=[],band=[[],[],[]],ln=new Array(41).fill(NaN),sat=[];
  const hot=c=>c[0]>=GC_SATL&&c[1]>=GC_SATL&&c[2]>=GC_SATL;
  for(let k=0;k<41;k++){
    const j=span*(0.2+0.6*k/40),bc=[0,0,0];let nb=0;
    for(let i=b0;i<=b1;i+=0.5){const c=at(i,j);bc[0]+=c[0];bc[1]+=c[1];bc[2]+=c[2];nb++}
    for(let c=0;c<3;c++){bc[c]/=nb;band[c].push(bc[c])}
    sat[k]=false;
    const d=new Float32Array(max);for(let i=0;i<max;i++)d[i]=cgDist(at(i+0.5,j),bc);
    const sm=d.map((v,i)=>i&&i<max-1?(d[i-1]+2*v+d[i+1])/4:v);
    let nz=0,nn=0;for(let i=Math.floor(b0);i<=b1;i++){nz+=sm[i];nn++}
    const tau=Math.min(70,Math.max(35,3*nz/nn+25));   // seuil : au-dessus du grain de la bordure elle-même
    for(let i=Math.ceil(b1);i<max-1;i++)if(sm[i]>=tau&&sm[i+1]>=tau){const f=(tau-sm[i-1])/Math.max(1e-6,sm[i]-sm[i-1]);ln[k]=i-1+Math.max(0,Math.min(1,f))+0.5;
      pos.push(ln[k]);if(hot(at(ln[k]+0.5*GC_K,j)))sat[k]=true;break}
  }
  const lum=c=>0.299*c[0]+0.587*c[1]+0.114*c[2],lb=band[0].map((_,k)=>lum([band[0][k],band[1][k],band[2][k]])),lm=cgMedian(lb);
  lb.forEach((v,k)=>{if(v>lm+GC_SATLUM)sat[k]=true});
  const g=sat.filter(Boolean).length;
  if(g&&g<=41*GC_SATMAX){for(let c=0;c<3;c++)band[c]=band[c].filter((_,k)=>!sat[k]);
    for(let k=0;k<41;k++)if(sat[k])ln[k]=NaN;pos.length=0;for(const v of ln)if(v===v)pos.push(v)}
  const sd=band.map(a=>{const m=a.reduce((x,y)=>x+y,0)/a.length;return Math.sqrt(a.reduce((x,y)=>x+(y-m)**2,0)/a.length)});
  if(pos.length<(g&&g<=41*GC_SATMAX?GC_SATMIN:25)||Math.max(...sd)>22)return null;
  pos.sort((a,b)=>a-b);const med=pos[pos.length>>1],iqr=pos[Math.floor(pos.length*0.75)]-pos[Math.floor(pos.length*0.25)];
  if(med<0.8*GC_K||iqr>1.2*GC_K)return null;
  return{p:med,bc:band.map(cgMedian),iqr,ln,g:g<=41*GC_SATMAX?g:0};
}
// courbure des bords (13 déc., étape 6 du brief gradation-deux-modes) : pour chaque côté, position du cadre intérieur au milieu
// comparée à celle du haut et du bas (ou de la gauche et de la droite), en px de la carte redressée ; la plus forte des 4.
// Sur le banc : ≤ 0,8 px sans distorsion d'objectif, ≈ 1,1 px avec un barillet de 3 %, ≈ 3 px à 10 %.
function gcCurve(s){
  const med=a=>{a=a.filter(x=>x>0).sort((p,q)=>p-q);return a.length?a[a.length>>1]:NaN};
  const c=['l','r','t','b'].map(k=>{const L=s[k].ln;return Math.abs(med(L.slice(16,25))-(med(L.slice(0,6))+med(L.slice(35,41)))/2)});
  return c.every(x=>isFinite(x))?Math.max(...c):0;
}
// bord extérieur mesuré (repris de l'essai de l'étape 5, utilisé seulement quand les bords sont courbés) : sur les 41 lignes du cadre
// intérieur, passage bordure → fond à mi-contraste jusqu'à GC_OUT mm hors du contour des coins, sur la photo d'origine ; rend la
// médiane des distances bord ↔ cadre ligne par ligne (la courbure s'annule), ou null si moins de 25 lignes lisibles.
const GC_OUT=1.5;
function gcOuterSide(o,Hm,side,S){
  const horiz=side==='l'||side==='r',span=horiz?GC_H:GC_W,len=horiz?GC_W:GC_H,far=side==='r'||side==='b',px=[0,0,0],st=0.25;
  const b0=0.5*GC_K,b1=1.0*GC_K,P=GC_OUT*GC_K,dist=[];
  for(let k=0;k<41;k++){
    if(!(S.ln[k]>0))continue;
    const j=span*(0.2+0.6*k/40),d=[],I=[];
    for(let i=b1;i>=-P;i-=st){const a=far?len-i:i,[x,y]=horiz?Hm(a,j):Hm(j,a);d.push(cgDist(cgAt(o,x,y,px),S.bc));I.push(i)}
    let dIn=0,nIn=0;for(let n=0;I[n]>=b0;n++){dIn+=d[n];nIn++}dIn/=Math.max(1,nIn);
    const out=d.slice(-Math.round(0.5*GC_K/st)).sort((a,b)=>a-b),dOut=out[out.length>>1];
    if(dOut-dIn<40)continue;
    const tau=(dIn+dOut)/2;
    for(let n=1;n<d.length-4;n++)if(d[n]>=tau&&d[n+4]>=tau){const q=I[n-1]-st*(tau-d[n-1])/Math.max(1e-6,d[n]-d[n-1]);dist.push(S.ln[k]-q);break}
  }
  if(dist.length<25)return null;
  dist.sort((a,b)=>a-b);return dist[dist.length>>1];
}
const GC_DIST={curve:1.0,k:0.5,outer:true};   // seuil de courbure (px), élargissement de la marge par px au-delà, bord mesuré
function gcDistort(o,C,auto){
  const curve=gcCurve(auto.bc);if(curve<=GC_DIST.curve)return{curve,dist:false};
  if(GC_DIST.outer){const Hm=cgHomography(C,GC_W,GC_H),L=auto.L,s=auto.bc,out={};
    for(const k of ['l','r','t','b'])out[k]=gcOuterSide(o,Hm,k,s[k]);
    if(out.l!=null)L.ol=L.il-out.l;if(out.r!=null)L.or=L.ir+out.r;if(out.t!=null)L.ot=L.it-out.t;if(out.b!=null)L.ob=L.ib+out.b}
  return{curve,dist:true};
}
// lignes automatiques d'une face : bords extérieurs (0 et la taille) et cadre intérieur ; nb = pas de bordure unie (≥ 1 côté illisible)
function gcAutoLines(w){
  const s={l:gcFrameSide(w,'l'),r:gcFrameSide(w,'r'),t:gcFrameSide(w,'t'),b:gcFrameSide(w,'b')};
  const nb=Object.values(s).some(x=>!x);
  const d=6*GC_K;
  return{nb,bc:s,L:{ol:0,or:w.w,ot:0,ob:w.h,il:s.l?s.l.p:d,ir:w.w-(s.r?s.r.p:d),it:s.t?s.t.p:d,ib:w.h-(s.b?s.b.p:d)}};
}
// blanchiment (verso) : le long de chaque bord, bande de 0,15 à 0,6 mm ; pixel « blanchi » s'il est nettement plus clair que
// la bordure et presque blanc. Coins : de 3 à 8 mm du coin sur les deux bords + l'arrondi ; bords : le reste. Zone signalée
// au-delà de 3 % de pixels blanchis.
function gcWhitening(w,auto){
  const lum=c=>0.299*c[0]+0.587*c[1]+0.114*c[2],px=[0,0,0];
  const bcol=s=>auto?.bc?.[s]?.bc||(()=>{const a=[[],[],[]];for(let k=0;k<30;k++){const j=(s==='l'||s==='r'?w.h:w.w)*(0.2+0.6*k/29),
    i=1.5*GC_K,c=s==='l'?cgAt(w,i,j,px):s==='r'?cgAt(w,w.w-i,j,px):s==='t'?cgAt(w,j,i,px):cgAt(w,j,w.h-i,px);for(let q=0;q<3;q++)a[q].push(c[q])}return a.map(cgMedian)})();
  const B={l:bcol('l'),r:bcol('r'),t:bcol('t'),b:bcol('b')},cnt={},hit={};for(const z of GC_ZONES){cnt[z]=0;hit[z]=0}
  // bordure claire (blanche, crème : recto One Piece…) : un liseré blanc ne s'y voit pas → null, « non vérifiable » (13 déc., étape 8)
  if(Object.values(B).some(b=>lum(b)>GC_WLIGHT))return null;
  const test=(c,b)=>{const L=lum(c),Lb=lum(b);return L>Lb+45&&L>150&&Math.max(...c)-Math.min(...c)<70};
  const R=3*GC_K,c0=3*GC_K,c1=8*GC_K;
  const edge=(s,a,dep)=>{const p=s==='l'?cgAt(w,dep,a,px):s==='r'?cgAt(w,w.w-dep,a,px):s==='t'?cgAt(w,a,dep,px):cgAt(w,a,w.h-dep,px);return p};
  for(const s of ['l','r','t','b']){
    const len=s==='l'||s==='r'?w.h:w.w,lo=s==='l'||s==='r'?['tl','bl']:['tl','tr'],hi=s==='l'?'bl':s==='r'?'br':s==='t'?'tr':'br',low=s==='l'?'tl':s==='r'?'tr':s==='t'?'tl':'bl';
    for(let a=c0;a<len-c0;a+=1)for(let dep=0.15*GC_K;dep<=0.6*GC_K;dep+=GC_K*0.15){
      const z=a<c1?low:a>len-c1?hi:s;cnt[z]++;if(test(edge(s,a,dep),B[s]))hit[z]++}
    void lo;
  }
  // arrondis des coins : rayon de 3 mm, bande de 1,2 à 0,4 mm à l'intérieur de l'arrondi
  for(const z of ['tl','tr','bl','br']){const cx=z[1]==='l'?R:w.w-R,cy=z[0]==='t'?R:w.h-R,sx=z[1]==='l'?-1:1,sy=z[0]==='t'?-1:1,b=B[z[0]==='t'?'t':'b'];
    for(let th=0;th<=Math.PI/2;th+=0.04)for(let r=R-1.2*GC_K;r<=R-0.4*GC_K;r+=GC_K*0.2){cnt[z]++;if(test(cgAt(w,cx+sx*Math.cos(th)*r,cy+sy*Math.sin(th)*r,px),b))hit[z]++}}
  return GC_ZONES.filter(z=>cnt[z]&&hit[z]/cnt[z]>0.03);
}
// Parcours du 6 déc. : temps 1 = les 4 coins (détection automatique, puis l'outil des coins du scan) ; temps 2 = la mesure sur la
// carte redressée. gcFind : photo → {C (coins proposés), nocard (rien trouvé : rectangle par défaut à placer)} ou {err} ;
// err : 'cut' (carte coupée), 'small', 'etui' (carte dans un étui : mesure incertaine), 'recule' (contour au bord de la photo),
// avec C quand un contour a été vu (point de départ de « Placer les coins à la main » / « Continuer quand même »).
// Principe (3 déc.) : mieux vaut aucune mesure qu'une mesure fausse.
function gcFind(o,opt={}){
  // capture d'écran (d'une annonce, ou d'une photo) : bandes noires retirées, carte cherchée dans l'image, coins remis sur la photo ;
  // dans les deux modes depuis le 20 déc. (RETEX 2, A5 : la même capture donnait « flou » ou « étui » en main et une mesure en photo fournie)
  if(!opt.crop){const B=gcBars(o);if(B){const c={d:o.d.slice(B.y0*o.w*4,B.y1*o.w*4),w:o.w,h:B.y1-B.y0},r=gcFind(c,{...opt,crop:true});
    return r.C?{...r,C:r.C.map(([x,y])=>[x,y+B.y0])}:r}}
  const r=gcFull(o,gcFindBase(o,opt));
  return opt.photo?gcCaseFind(o,r):r;
}
// carte nue qui remplit presque la photo (RETEX 2, cas 7, 21 déc. 2026 : Méga-Dracolosse sur un fond clair à motif, ombré en bas) :
// la tache de couleur touche le bord (fond non uni) et la détection par les bords ne trouve rien → « coupée ». cgCase y trouve la
// carte : sans étui, 4 côtés vus (aucun déduit), proportions d'une carte ; chaque côté est ensuite reposé sur la photo (gcFullSnap) ;
// coins à plus de GC_FULL.edge du bord de la photo, et le même passage fond → bordure sur les 4 côtés (gcFullSides : une bordure a la
// même couleur tout autour ; un côté posé sur le cadre clair de l'illustration passe du sombre au clair : refusé, jamais une mesure au
// contour faux). Les deux modes (A5 : mêmes chiffres partout).
const GC_FULL={edge:0.01,pen:0.5,st:20,out:6,in:3,step:40,pts:8,rel:0.6,q:0.25};
function gcFull(o,r){
  if(r.err!=='cut')return r;
  const k=cgCase(o);if(!k||k.etui||k.nl!==4||k.pen>GC_FULL.pen||k.kinds.includes('deduit')||!gcCardLike(k.C))return r;
  if(k.C.some(([x,y])=>Math.min(x,y,o.w-x,o.h-y)<Math.min(o.w,o.h)*GC_FULL.edge))return r;
  const sg=Math.sign(gcFullSides(o,k.C).reduce((a,b)=>a+b,0));if(!sg)return r;
  const C=gcFullSnap(o,k.C,sg);if(!C||!gcCardLike(C))return r;
  if(C.some(([x,y])=>Math.min(x,y,o.w-x,o.h-y)<Math.min(o.w,o.h)*GC_FULL.edge))return r;
  const st=gcFullSides(o,C);if(st.some(v=>Math.abs(v)>=GC_FULL.st&&Math.sign(v)===-sg))return r;
  return{C,cc:{ded:[],pen:k.pen}};
}
// chaque côté reposé sur la photo, sur le passage fond → bordure le plus net dans le sens sg (celui des côtés de cgCase), de GC_FULL.out mm
// dehors à GC_FULL.in mm dedans (RETEX 2, cas 7 : sur la capture, le redressement de cgCase, faussé de 2 %, posait le bas sur l'illustration
// et le côté gauche, bordure argentée sombre seulement en haut et en bas, sur une raie de la bordure) ; profils sans passage net
// (≥ GC_FULL.step de luminosité entre 1 mm dehors et 1 mm dedans) écartés ; null si un côté a moins de GC_FULL.pts points
function gcFullSnap(o,C,sg){
  const H=cgHomography(C,GC_W,GC_H),px=[0,0,0],F=GC_FULL,dE=0.1*GC_K,e0=-F.out*GC_K,n=Math.round((F.out+F.in)*10),bw=10;
  const lu=([x,y])=>{cgAt(o,Math.min(o.w-1,Math.max(0,x)),Math.min(o.h-1,Math.max(0,y)),px);return 0.299*px[0]+0.587*px[1]+0.114*px[2]};
  const lines=['l','r','t','b'].map(k=>{const v=k==='l'||k==='r',len=v?GC_H:GC_W,pts=[];
    const at=(a,e)=>k==='l'?[e,a]:k==='r'?[GC_W-e,a]:k==='t'?[a,e]:[a,GC_H-e];
    for(let j=0;j<40;j++){const a=len*(0.1+0.8*j/39),P=[];for(let i=0;i<=n;i++)P.push(lu(H(...at(a,e0+i*dE))));
      const S=new Float32Array(n+1);for(let i=bw;i<=n-bw;i++)S[i]=sg*(cgMedian(P.slice(i,i+bw))-cgMedian(P.slice(i-bw,i)));
      let m=bw;for(let i=bw;i<=n-bw;i++)if(S[i]>S[m])m=i;
      if(S[m]<F.step)continue;
      // bord = début du passage (un quart du chemin depuis le fond), là où l'œil voit commencer la carte, comme les coins placés à la main
      const out=cgMedian(P.slice(m-bw,m)),inn=cgMedian(P.slice(m,m+bw));let q=m;while(q>m-bw&&(P[q-1]-out)/(inn-out)>=F.q)q--;
      pts.push([...H(...at(a,e0+q*dE)),S[m]])}
    // seuls les passages nets au regard des plus nets du côté (bout du côté dans l'ombre portée, bordure argentée pâle : écartés)
    const top=pts.map(p=>p[2]).sort((a,b)=>b-a)[Math.floor(pts.length*0.1)]||0,keep=pts.filter(p=>p[2]>=F.rel*top).map(p=>[p[0],p[1]]);
    return keep.length>=F.pts?cgFitLine(keep):null});
  if(lines.some(l=>!l))return null;
  const Q=[cgCross(lines[0],lines[2]),cgCross(lines[1],lines[2]),cgCross(lines[1],lines[3]),cgCross(lines[0],lines[3])];
  return Q.some(q=>!q)?null:Q;
}
// passage dehors → dedans de chaque côté (gauche, droit, haut, bas) : luminosité médiane de 0,3 à 1,2 mm dedans, moins dehors
function gcFullSides(o,C){
  const H=cgHomography(C,GC_W,GC_H),px=[0,0,0],lu=([x,y])=>{cgAt(o,Math.min(o.w-1,Math.max(0,x)),Math.min(o.h-1,Math.max(0,y)),px);return 0.299*px[0]+0.587*px[1]+0.114*px[2]};
  return['l','r','t','b'].map(k=>{const v=k==='l'||k==='r',len=v?GC_H:GC_W,d=[];
    for(let n=0;n<30;n++){const a=len*(0.12+0.76*n/29),band=(d0,d1)=>{const q=[];
        for(let e=d0;e<=d1;e+=0.3*GC_K){const p=k==='l'?[e,a]:k==='r'?[GC_W-e,a]:k==='t'?[a,e]:[a,GC_H-e];q.push(lu(H(...p)))}return cgMedian(q)};
      d.push(band(0.3*GC_K,1.2*GC_K)-band(-1.2*GC_K,-0.3*GC_K))}
    return cgMedian(d)});
}
// carte dans un étui, photos du vendeur (RETEX 2, lot A6, 20 déc. 2026 : on mesure au lieu de refuser) : cgCase trouve la carte dans
// le toploader. Bande sombre de la paroi franchie (signature sûre d'un étui) : sa carte est retenue. Sans cette signature, seulement
// à la place d'un refus, avec 4 côtés nets et loin du bord de la photo (sinon c'est le contour de l'étui lui-même, ou de la photo).
const GC_CASE_EDGE=0.05;
function gcCaseFind(o,r){
  const k=cgCase(o);if(!k||k.nl<3)return r;
  const cc={ded:GC_SIDES.filter((_,i)=>k.kinds[i]==='deduit'),pen:k.pen};   // sûreté du contour (A6) : côtés déduits, pénalité
  if(k.etui)return{C:k.C,etui:true,cc};
  const far=k.C.every(([x,y])=>Math.min(x,y,o.w-x,o.h-y)>=Math.min(o.w,o.h)*GC_CASE_EDGE);
  return(r.err||r.nocard)&&k.nl===4&&k.pen===0&&far?{C:k.C,etui:true,cc}:r;
}
// détection sans étui (photo ou carte en main) : {C}, {C, nocard} ou {err}
// « Carte trop petite » seulement si la tache a la forme d'une carte (RETEX 2, A4, 20 déc. 2026) : sur le WebP du Dracaufeu holo argenté
// sur du bois, la tache ne couvrait que le haut de la carte (13 % de la photo, 1,8 fois plus large que haute) ; ce n'est pas la carte
const GC_SMALL_RAT=0.1;
const gcCardLike=Q=>{const r=cgRatioOf(Q);return Math.min(Math.abs(r-63/88),Math.abs(1/r-63/88))<GC_SMALL_RAT};
function gcFindBase(o,opt){
  let f=cgFindCard(o),d=null;
  if(f.err==='small'&&f.corners&&!gcCardLike(f.corners))f={err:'cut'};
  // fond en bois ou à motifs (retour du 3 déc. : « Carte coupée ou introuvable ») : la tache de couleur touche le bord de la photo ; la
  // détection par les bords du scan prend alors le relais, précisée sur la photo entière. Carte dans un étui transparent : le plastique
  // et la pochette faussent les bordures (la tache englobait l'étui : centrage faux, sans alerte) ; on demande de sortir la carte
  // (seulement pour l'étui sur fond coloré : la règle de l'étui clair se trompe parfois sur un verso bleu sur fond sombre)
  if(f.err!=='small'){d=cgDetect(o,{max:560,blob:false});if(d.corners&&!d.why){if(d.etui==='colore')return{err:'etui',C:d.corners};
    if(f.err==='cut')f={corners:cgRefineEdges(o,d.corners)||d.corners}}else d=null}
  // étui au rebord clair (C2) : signature sûre (double contour, bande claire étroite), pas l'ancienne règle « clair » qui se trompe
  // parfois sur un verso bleu posé sur un fond sombre
  if(f.corners&&cgRim(o,f.corners))return{err:'etui',C:f.corners};
  // contour qui touche ou frôle le bord de la photo (C1) : ce n'est pas la carte ; une carte entière à l'intérieur (proportions 63/88)
  // → elle est dans un étui ; sinon → reculer
  const near=C=>!!C&&C.some(([x,y])=>Math.min(x,y,o.w-x,o.h-y)<Math.min(o.w,o.h)*GC_EDGE);
  const outer=near(d?.corners)?d.corners:near(f.corners)?f.corners:null;
  // photo fournie (vendeur, 14 déc., étape 10) : on ne peut pas reculer, et l'annonce est souvent recadrée au ras de la carte ; un contour
  // au bord qui a les proportions d'une carte (63 × 88 mm) est la carte (un étui rigide, plus large, garde son refus) ; ses coins sont
  // affinés sur les bords (au ras de la photo, le premier affinage abandonne, et 1 px y vaut près de 2 points de centrage)
  // côté posé sur l'ombre du scan ramené sur la carte ici aussi (A6, 21 déc. 2026 : verso du Noctali, bas sur le fond gris → H/B 79/21)
  if(outer&&opt.photo&&Math.abs(cgRatioOf(outer)-63/88)<GC_PRAT)return{C:gcSideFix(o,cgRefineEdges(o,outer)||outer)};
  if(outer)return{err:gcInner(d,outer,near)?'etui':'recule',C:outer};
  // aucune tache assez grande (fond uni sans carte…) : rectangle par défaut et « Carte non trouvée sur la photo : place ses 4 coins. »
  if(f.err==='cut'&&f.area==null)return{C:cgDefault(o.w,o.h),nocard:true};
  if(f.err)return{err:f.err};
  return{C:gcSideFix(o,f.corners)};
}
// un côté décalé (RETEX 2, lot A3, 20 déc. 2026) : sur la carte redressée, trois côtés ont une bande de bordure de la même couleur et
// le quatrième une autre (l'ombre grise d'un scan sous la bordure jaune) avec un passage net à moins de GC_SIDEFIX.max mm : ce côté
// est sur le fond, son bord est ramené sur ce passage. Rend les coins corrigés (les mêmes s'il n'y a rien à corriger).
const GC_SIDEFIX={same:60,odd:120,max:2.5};
function gcSideFix(o,C){
  const w=cgWarp(o,C,GC_W,GC_H);if(!w)return C;
  const s=gcAutoLines(w).bc,K=['l','r','t','b'];if(K.some(k=>!s[k]))return C;
  const odd=K.filter(k=>K.filter(j=>j!==k).every(j=>cgDist(s[k].bc,s[j].bc)>GC_SIDEFIX.odd));
  if(odd.length!==1)return C;
  const k=odd[0],rest=K.filter(j=>j!==k);
  if(rest.some(a=>rest.some(b=>cgDist(s[a].bc,s[b].bc)>GC_SIDEFIX.same))||s[k].p>GC_SIDEFIX.max*GC_K)return C;
  // derrière le passage, la couleur de bordure des trois autres côtés (le jaune sous l'ombre du scan) ; sinon c'est une bordure fine
  // qui laisse voir l'illustration (carte en main, bordure blanche de 1,4 mm décentrée : rien à corriger)
  const px=[0,0,0],a=[[],[],[]],horiz=k==='l'||k==='r',far=k==='r'||k==='b',len=horiz?GC_W:GC_H,span=horiz?GC_H:GC_W;
  for(let n=0;n<21;n++){const j=span*(0.2+0.6*n/20);for(let i=s[k].p+0.5*GC_K;i<=s[k].p+1*GC_K;i+=1){const x=far?len-i:i,c=horiz?cgAt(w,x,j,px):cgAt(w,j,x,px);
    for(let q=0;q<3;q++)a[q].push(c[q])}}
  if(cgDist(a.map(cgMedian),s[rest[0]].bc)>GC_SIDEFIX.same)return C;
  const p=s[k].p,Hm=cgHomography(C,GC_W,GC_H),D=C.map(q=>[...q]);
  if(k==='t'){D[0]=Hm(0,p);D[1]=Hm(GC_W,p)}else if(k==='b'){D[3]=Hm(0,GC_H-p);D[2]=Hm(GC_W,GC_H-p)}
  else if(k==='l'){D[0]=Hm(p,0);D[3]=Hm(p,GC_H)}else{D[1]=Hm(GC_W-p,0);D[2]=Hm(GC_W-p,GC_H)}
  return D;
}
// capture d'écran (RETEX 2, lot A1, 20 déc. 2026) : en haut et en bas, bandes presque noires (barre d'état, barre de la galerie, bandes
// du format, quelques icônes claires) au-dessus d'une image claire d'un bord à l'autre (un scan sur fond blanc) : le rectangle blanc
// du scan, qui touche les bords, était pris pour la carte (« Recule un peu », « étui »). Rend {y0, y1}, les lignes gardées, ou null.
// Une carte sur fond sombre n'est pas touchée : la 1ʳᵉ ligne gardée doit être claire sur toute la largeur.
const GC_BAR={dark:40,bar:0.7,clear:0.1,min:0.03};
function gcBars(o){
  const d=o.d,W=o.w,H=o.h,dark=y=>{let n=0,c=0;for(let x=0;x<W;x+=2){const i=(y*W+x)*4;c++;if(0.299*d[i]+0.587*d[i+1]+0.114*d[i+2]<GC_BAR.dark)n++}return n/c};
  const edge=(y,s)=>{while(y>=0&&y<H&&dark(y)>=GC_BAR.bar)y+=s;return y};
  const t=edge(0,1),b=edge(H-1,-1)+1;
  const y0=t>=H*GC_BAR.min&&dark(Math.min(H-1,t+2))<=GC_BAR.clear?t:0,y1=H-b>=H*GC_BAR.min&&dark(Math.max(0,b-3))<=GC_BAR.clear?b:H;
  return(y0||y1<H)&&y1-y0>H*0.3?{y0,y1}:null;
}
// coins validés → carte redressée (homographie vers 63 × 88 mm, 1 056 px de haut) et contrôle de la photo : {err 'blur'|'glare'|'cut'} ou {w, q, auto}
// opt.photo (photos du vendeur, RETEX 2 A6, 21 déc. 2026) : un blanc éclatant au milieu de la carte ne bloque plus la mesure (le centrage
// ne se lit que sur les bordures, et la photo ne peut pas être reprise ; verso du Noctali : blanc imprimé de la Pokéball pris pour un
// reflet) ; carte en main, refus d'avant (« Reprendre une photo »). Reflet sur une bordure, dans les deux modes : ce côté incertain.
// opt.hot (lot 14c-2, nouveau moteur) : part du blanc éclatant qui n'est pas imprimée sur la carte (gcHot) ; au plus GC_HOT : pas un reflet
function gcMeasure(o,C,cc,opt={}){
  const w=cgWarp(o,C,GC_W,GC_H);if(!w)return{err:'cut'};
  const q=cgQuality(w,GC_K);
  if(q.glare>GC_GLARE&&!opt.photo&&!(opt.hot<=GC_HOT))return{err:'glare',q};
  if(q.sharp<GC_SHARP)return{err:'blur',q};
  const auto=gcAutoLines(w),D=auto.nb?{curve:0,dist:false}:gcDistort(o,C,auto);
  const u0=gcUncert(auto,q,gcTilt(C,o.w,o.h)),u1=D.dist?u0+GC_DIST.k*(D.curve-GC_DIST.curve):u0,c=gcContourU(C,cc),g=gcGlareSides(w,auto);
  const uc=c.u+GC_GSIDE.u*g.length,why=[...c.why,...g.map(s=>({k:'glare',s}))];
  return{w,q,auto,corners:C,u:gcUcap(u1+uc),uc,why,dist:D.dist,curve:D.curve};
}
// marge d'incertitude d'une face, en points (13 déc., étape 3) : dispersion des lignes du cadre intérieur (écart interquartile, px),
// manque de netteté, inclinaison au-delà de la zone verte. Réglée sur le banc (tests/gradation_t.py --only precision) : la plus
// petite formule qui contient toutes les erreurs du banc (photos nettes ≈ ± 0,85, entrée de gamme ≈ ± 1,3, vendeur ≈ ± 1,5).
const GC_UF={a:0.7,iqr:0.3,sharp:3,s0:0.3,tilt:0.05,min:0.5};
function gcUncert(auto,q,tilt){
  if(auto.nb)return GC_U;
  const i=Math.max(...['l','r','t','b'].map(k=>auto.bc[k].iqr)),F=GC_UF;
  return Math.round(10*Math.max(F.min,F.a+F.iqr*i+F.sharp*Math.max(0,F.s0-q.sharp)+F.tilt*Math.max(0,tilt-GC_GUIDE.tilt)))/10;
}
// marge due au contour (RETEX 2, A6, 21 déc. 2026) : elle dépend de ce qui est mesuré sur la photo, jamais de l'étui lui-même.
// - côté déduit des proportions (le bas d'une carte en toploader, bordure sombre sur la paroi sombre : invisible) : + GC_CU.ded par
//   côté ; banc des étuis : erreur due au contour jusqu'à 5,9 points sur un axe quand le bas est déduit, 1,1 au plus quand les
//   4 côtés sont vus ; + GC_CU.pen × la pénalité du contour retenu (candidats moins nets que le premier) ;
// - image trop petite : 1 px d'erreur sur le contour vaut ≈ GC_RES.k / hauteur de la carte (px) points avec des bordures de 3 mm ;
//   au-delà de ce qu'il vaut sur une carte de GC_RES.h0 px de haut (600 px de large, brief C6), ajouté à la marge.
// Rend {u (points ajoutés), why ([{k:'ded', s:'b'}, {k:'res', h}])}.
const GC_CU={ded:5,pen:0.5},GC_RES={k:733,h0:840},GC_SIDES=['l','r','t','b'];
function gcContourU(C,cc){
  const why=[],h=(Math.hypot(C[3][0]-C[0][0],C[3][1]-C[0][1])+Math.hypot(C[2][0]-C[1][0],C[2][1]-C[1][1]))/2;
  let u=0;
  for(const s of cc?.ded||[]){u+=GC_CU.ded;why.push({k:'ded',s})}
  u+=GC_CU.pen*(cc?.pen||0);
  if(h<GC_RES.h0){u+=GC_RES.k*(1/h-1/GC_RES.h0);why.push({k:'res',h:Math.round(h)})}
  return{u,why};
}
// reflet sur une bordure (RETEX 2, A6, 21 déc. 2026) : part des pixels éblouis (≥ 250 sur les 3 couleurs) dans la bande de chaque côté
// (de 0,3 mm du bord à 0,3 mm avant le cadre intérieur trouvé, sinon 6 mm ; 10 à 90 % de sa longueur) ; un côté est touché au-delà de
// GC_GSIDE.min de plus que le moins touché des quatre. Bordure claire (au-delà de GC_WLIGHT, comme pour le blanchiment) : un reflet ne
// s'y distingue pas de la bordure, rien n'est signalé. Rend les côtés touchés ['l', …].
const GC_GSIDE={min:0.02,u:0.5};
function gcGlareSides(w,auto){
  const lum=c=>0.299*c[0]+0.587*c[1]+0.114*c[2];
  if(GC_SIDES.some(k=>auto?.bc?.[k]&&lum(auto.bc[k].bc)>GC_WLIGHT))return[];
  const K=GC_K,W=w.w,H=w.h,sat=(x0,y0,x1,y1)=>{let n=0,c=0;for(let y=Math.round(y0);y<y1;y+=2)for(let x=Math.round(x0);x<x1;x+=2){c++;const k=(y*W+x)*4;
    if(w.d[k]>=250&&w.d[k+1]>=250&&w.d[k+2]>=250)n++}return n/Math.max(1,c)};
  const a=0.3*K,e=k=>Math.max(a+2,auto?.bc?.[k]?auto.bc[k].p-a:6*K);
  const f={l:sat(a,0.1*H,e('l'),0.9*H),r:sat(W-e('r'),0.1*H,W-a,0.9*H),t:sat(0.1*W,a,0.9*W,e('t')),b:sat(0.1*W,H-e('b'),0.9*W,H-a)};
  const lo=Math.min(...GC_SIDES.map(k=>f[k]));
  return GC_SIDES.filter(k=>f[k]-lo>GC_GSIDE.min);
}
// marge arrondie au dixième, au plus GC_UMAX (enregistrée en dixièmes de 1 à 99, js/etat.js)
const GC_UMAX=9.9,gcUcap=u=>Math.round(10*Math.min(GC_UMAX,u))/10;
// tout automatique (tests et mesures) : coins trouvés puis mesure ; carte introuvable → 'nocard'
const GC_PRAT=0.02;   // écart toléré aux proportions 63/88 d'un contour au bord, en mode photo fournie (étui rigide 76/101 : 0,04)
function gcAnalyze(o,opt){
  const f=gcFind(o,opt);if(f.err)return f;if(f.nocard)return{err:'nocard'};
  return gcMeasure(o,f.C,f.cc,opt);
}
// photo prise de biais : un angle du quadrilatère hors de 90° ± GC_ANG, ou deux côtés opposés dans un rapport au-delà de GC_SIDE.
// Le redressement corrige la perspective, mais le côté éloigné perd du détail : la mesure devient moins sûre (face marquée sk).
const GC_ANG=12,GC_SIDE=1.15;   // réglés sur tests/gradation_t.py (--only biais) : perspective moyenne acceptée, forte signalée
function gcSkew(C){
  const L=i=>Math.hypot(C[(i+1)%4][0]-C[i][0],C[(i+1)%4][1]-C[i][1]);
  let ang=0;
  for(let i=0;i<4;i++){const p=C[i],a=C[(i+3)%4],b=C[(i+1)%4],u=[a[0]-p[0],a[1]-p[1]],v=[b[0]-p[0],b[1]-p[1]];
    const c=(u[0]*v[0]+u[1]*v[1])/Math.max(1e-9,Math.hypot(...u)*Math.hypot(...v));ang=Math.max(ang,Math.abs(Math.acos(Math.max(-1,Math.min(1,c)))*180/Math.PI-90))}
  const side=Math.max(L(0)/Math.max(1e-9,L(2)),L(2)/Math.max(1e-9,L(0)),L(1)/Math.max(1e-9,L(3)),L(3)/Math.max(1e-9,L(1)));
  return{ang,side,bad:ang>GC_ANG||side>GC_SIDE};
}
// inclinaison du téléphone par rapport à la carte, en degrés, d'après ses 4 coins sur une photo w × h : points de fuite des deux
// paires de côtés → normale au plan de la carte (caméra supposée de champ GC_FOV degrés sur le grand côté, centre optique au milieu)
const GC_FOV=66;
function gcTilt(C,w,h){
  const P=C.map(([x,y])=>[x,y,1]),X=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const f=Math.max(w,h)/2/Math.tan(GC_FOV*Math.PI/360),d=v=>[v[0]-w/2*v[2],v[1]-h/2*v[2],f*v[2]];
  const n=X(d(X(X(P[0],P[1]),X(P[3],P[2]))),d(X(X(P[1],P[2]),X(P[0],P[3])))),m=Math.hypot(...n);
  return m?Math.acos(Math.min(1,Math.abs(n[2])/m))*180/Math.PI:0;
}
// guidage de la prise (13 déc. 2026, brief gradation-deux-modes, étape 1) : contour C trouvé sur l'aperçu w × h → premier conseil
// non satisfait, dans l'ordre centrer, incliner moins, reculer / approcher (carte à ≈ 70 % de la photo) ; '' = bien placée.
// Zone verte de l'inclinaison (étape 2) : GC_GUIDE.tilt degrés, réglé sur le banc le 13 déc. : la mesure se dégrade au-delà de 10°
// (entrée de gamme, distorsion) et l'estimation varie de ± 20 % selon le champ du téléphone (55 à 78°) : 8° lus ≈ 10° au pire.
// L'alerte de biais (gcSkew, GC_ANG) reste inchangée et s'applique aussi.
const GC_GUIDE={ctr:0.08,fill:[0.5,0.85],tilt:8};
function gcGuide(C,w,h){
  const cx=C.reduce((a,p)=>a+p[0],0)/4,cy=C.reduce((a,p)=>a+p[1],0)/4;
  if(Math.abs(cx/w-0.5)>GC_GUIDE.ctr||Math.abs(cy/h-0.5)>GC_GUIDE.ctr)return 'gc_guide_center';
  if(gcTilt(C,w,h)>GC_GUIDE.tilt||gcSkew(C).bad)return 'gc_guide_tilt';
  const L=i=>Math.hypot(C[(i+1)%4][0]-C[i][0],C[(i+1)%4][1]-C[i][1]),a=(L(0)+L(2))/2,b=(L(1)+L(3))/2;
  const fill=Math.max(Math.min(a,b)/Math.min(w,h),Math.max(a,b)/Math.max(w,h));
  return fill>GC_GUIDE.fill[1]?'gc_guide_back':fill<GC_GUIDE.fill[0]?'gc_guide_closer':'';
}

// une carte entière à l'intérieur du contour : proportions 63/88 à 2 % près, loin du bord de la photo
function gcInner(d,outer,near){
  if(!d?.cands)return false;const A=cgArea(outer);
  return d.cands.some(c=>{const Q=c.Q.map(([x,y])=>[x*d.G.s,y*d.G.s]),a=cgArea(Q)/A;
    return a>0.5&&a<0.95&&!near(Q)&&Q.every(p=>cgInside(p,outer))&&Math.abs(cgRatioOf(Q)-63/88)<0.02})}

/* ---------- nouveau moteur (lot 14c, 23 déc. 2026, brief moteur-dans-app.md) ----------
   Carte trouvée par son illustration (js/trouver.js), vrai bord et centrage (js/bord.js) : aucun coin ni ligne à placer. null dès que
   quelque chose manque (OpenCV ou image pas chargés, carte non trouvée, bord non visible, sans cadre imprimé) : l'ancien parcours prend
   le relais, sans message d'erreur. Pokémon seulement : aucune photo Magic au banc, images One Piece illisibles par le navigateur. */
const GC_DOS='icons/dos-pokemon.webp',GC_WAIT={cv:30000,img:8000};
// images officielles à essayer pour une face ; dos japonais : différent, pas d'image
const gcRefs=(e,f)=>!e||gameOf(e)!=='pk'?[]:f==='b'?e.lang==='ja'?[]:[GC_DOS]:imgCandidates(e.image,e.setId,e.localId,'high',e.lang);
const gcLate=(p,ms)=>{let h;return Promise.race([p,new Promise((_,ko)=>{h=setTimeout(()=>ko(new Error('trop long')),ms)})]).finally(()=>clearTimeout(h))};
// OpenCV ; pf_gc_cv : déjà téléchargé sur cet appareil (l'écran ne prévient que la première fois)
const gcCv=()=>lfLoad().then(()=>LS.set('pf_gc_cv',1));
const gcFirst=(e,f)=>!LS.get('pf_gc_cv',0)&&gcRefs(e,f).length>0;
// coins de la carte : croisement des 4 vrais bords (droite moyenne de chacun, ils peuvent être un peu courbes)
function gcNeoCorners(c){
  const mid=L=>[0,1].map(i=>L.reduce((s,p)=>s+p[i],0)/L.length),D=k=>{const b=c[k].bord,n=b.length/3|0;return[mid(b.slice(0,n)),mid(b.slice(-n))]};
  const X=([a,b],[p,q])=>{const u=[b[0]-a[0],b[1]-a[1]],v=[q[0]-p[0],q[1]-p[1]],z=u[0]*v[1]-u[1]*v[0],s=((p[0]-a[0])*v[1]-(p[1]-a[1])*v[0])/z;
    return[a[0]+s*u[0],a[1]+s*u[1]]};
  const l=D('l'),r=D('r'),t=D('t'),b=D('b');return[X(l,t),X(r,t),X(r,b),X(l,b)];
}
// part (0 à 1) de la carte en blanc éclatant sur la photo là où l'image officielle n'est pas blanche (à 0,6 mm près) : un vrai reflet.
// Le blanc imprimé (Pokéball du dos) était pris pour un reflet. Banc du 23 déc. : 0 % sur les 36 photos ; reflet ajouté (4,6 % de la
// carte) : au moins 0,64 %, même posé sur un cadre de texte blanc.
const GC_HOT=0.004,GC_PRINT=230;
function gcHot(o,H,img){
  const at=(p,x,y)=>{const k=(Math.max(0,Math.min(p.h-1,Math.round(y)))*p.w+Math.max(0,Math.min(p.w-1,Math.round(x))))*4;return Math.min(p.d[k],p.d[k+1],p.d[k+2])};
  const D=[-0.6,0,0.6],white=(x,y)=>D.some(a=>D.some(b=>at(img,(x+a)/63*img.w,(y+b)/88*img.h)>=GC_PRINT));
  let n=0,hot=0;
  for(let y=6;y<82;y+=0.25)for(let x=6;x<57;x+=0.25){n++;const p=lfApply(H,x/63*LF.W,y/88*LF.H);if(at(o,p[0],p[1])>=250&&!white(x,y))hot++}
  return hot/n;
}
// même règle sur l'aperçu de la caméra (lot 14d) : le blanc de la Pokéball bloquait la photo automatique du verso. Image officielle chargée
// à part ; tant qu'elle manque : null (règles du scan). Carte à l'endroit ou tournée d'un demi-tour : le moins de blanc inexpliqué des deux.
function gcLiveHot(e,f){
  let img=null;(async()=>{for(const u of gcRefs(e,f))try{img=await gcLate(lfPix(u),GC_WAIT.img);return}catch(_){}})();
  return w=>{if(!img)return null;const a=w.w/LF.W,b=w.h/LF.H;
    return Math.min(gcHot(w,[a,0,0,0,b,0,0,0,1],img),gcHot(w,[-a,0,w.w,0,-b,w.h,0,0,1],img))>GC_HOT};
}
// caméra (lot 14g) : la carte cherchée par son dessin, sans attendre son contour. look : '' = photo bonne à garder (carte entière, bien placée,
// nette, sans reflet, mêmes règles que le contour), sinon le conseil à donner ; null = carte pas trouvée. null si aucune image officielle
function gcLiveFind(e,f){
  const L=gcRefs(e,f);if(!L.length)return null;
  let R=null,done=false;
  (async()=>{await gcCv();for(const u of L)try{const r=await gcLate(lfRefFrom(u),GC_WAIT.img);if(done)lfFree(r);else R=r;return}catch(_){}})().catch(()=>{});
  return{ready:()=>!!R,end:()=>{done=true;if(R)lfFree(R);R=null},look:o=>{
    try{
      const x=lfFind(o,R);if(x.err)return null;
      const C=[[0,0],[LF.W,0],[LF.W,LF.H],[0,LF.H]].map(p=>lfApply(x.H,p[0],p[1]));
      if(C.some(p=>p[0]<0||p[1]<0||p[0]>o.w||p[1]>o.h))return 'scan_live_cut';
      const g=gcGuide(C,o.w,o.h);if(g)return g;
      if(gcHot(o,x.H,R.img)>GC_HOT)return 'gc_live_glare';
      const w=cgWarp(o,C,GC_W,GC_H);return w&&cgQuality(w,GC_K).sharp>=GC_SHARP?'':'scan_live_still';
    }catch(_){return null}
  }};
}
async function gcNeo(e,f,o){
  const L=gcRefs(e,f);if(!L.length)return null;
  let R=null;
  try{
    await gcLate(gcCv(),GC_WAIT.cv);
    for(const u of L)try{R=await gcLate(lfRefFrom(u),GC_WAIT.img);break}catch(_){}
    const x=R?lfFind(o,R):{err:'image'};if(x.err)return null;
    const b=lfEdges(o,x.H,R.bord);if(b.lr==null||b.tb==null)return null;
    const C=gcNeoCorners(b.cotes);return C.flat().every(isFinite)?{C,H:x.H,cotes:b.cotes,u:Math.max(b.u.lr,b.u.tb),hot:gcHot(o,x.H,R.img)}:null;
  }catch(_){return null}finally{if(R)lfFree(R)}
}
// carte redressée d'après son dessin, avec GC_VW.m mm autour, et traits trouvés dans ce repère (le vrai bord reste courbe s'il l'est)
const GC_VW={k:8,m:4};
function gcNeoView(o,N){
  const{k,m}=GC_VW,[a,b,c,d,e,f,g,h,i]=N.H,I=[e*i-f*h,c*h-b*i,b*f-c*e,f*g-d*i,a*i-c*g,c*d-a*f,d*h-e*g,b*g-a*h,a*e-b*d];   // photo → image
  const w=cgWarp(o,[[-m,-m],[63+m,-m],[63+m,88+m],[-m,88+m]].map(([x,y])=>lfApply(N.H,x/63*LF.W,y/88*LF.H)),(63+2*m)*k,(88+2*m)*k);
  const to=L=>L.map(([x,y])=>{const p=lfApply(I,x,y);return[(p[0]/LF.W*63+m)*k,(p[1]/LF.H*88+m)*k]});
  return{w,L:LE_S.flatMap(s=>[{p:to(N.cotes[s].bord),dash:false},{p:to(N.cotes[s].cadre),dash:true}])};
}
function gcFoundDraw(cv,V){
  cv.width=V.w.w;cv.height=V.w.h;const x=cv.getContext('2d');x.putImageData(new ImageData(V.w.d,V.w.w,V.w.h),0,0);
  for(const{p,dash}of V.L){x.beginPath();p.forEach((q,i)=>i?x.lineTo(q[0],q[1]):x.moveTo(q[0],q[1]));
    x.setLineDash([]);x.strokeStyle='rgba(0,0,0,.6)';x.lineWidth=6;x.stroke();
    x.setLineDash(dash?[14,9]:[]);x.strokeStyle=dash?'#ff4fa3':'#2ee6c8';x.lineWidth=3;x.stroke()}
}
// carte trouvée et mesurée : rien à placer, seulement à vérifier d'un coup d'œil
function gcFoundStep(f){
  const F=GC[f];
  return `<p class="small"><b class="gc-ok">✓ ${t('gc_found')}</b> — ${t('gc_found_d')}</p>
    <canvas class="gc-fd" id="gcFd" role="img" aria-label="${esc(t('gc_found_cv'))}"></canvas>
    <p class="gc-live" id="gcLive" role="status">${gcLiveHtml(gcRatio(F.L),f)}</p>
    <p class="small muted gc-key"><span><i class="ed"></i>${t('gc_key_edge')}</span> <span><i class="fr"></i>${t('gc_key_frame')}</span></p>
    ${F.sk?`<p class="small gc-warn">⚠ ${t('gc_sk_mark')}</p>`:''}${gcWhy(F)}
    <div class="gc-btns"><button type="button" class="btn primary" data-gcnext>${t('gc_next')}</button><button type="button" class="btn" data-gcfix>${
      t('gc_fix')}</button><button type="button" class="linkbtn" data-gcretake>${gcAgainLbl()}</button></div>`;
}

/* ---------- parcours dans l'app ---------- */
// Par face (6 déc.) : photo → les 4 coins (outil des coins du scan, cgCornerEditor) → alerte si la photo est prise de biais →
// 4 lignes du cadre intérieur sur la carte redressée (les bords extérieurs sont ceux de la carte redressée) → résultat.
let GC=null;   // vérification en cours : photos et cartes redressées en mémoire seulement le temps de la fenêtre (oubliées à la fermeture)
const GC_LINES=['il','ir','it','ib'];   // x : il ir ; y : it ib
const gcVert=k=>k==='il'||k==='ir';
// pastille d'un exemplaire vérifié (Collection, fiche) : aucune somme, visible aussi en Mode Safe
// le statut est toujours recalculé (barème du code, pas celui d'une ancienne version ou d'un fichier)
const gcSt=e=>e?.gc&&!e.grade?.co&&e.status!=='wish'?gcStatus(e.gc):null;
function gcBadge(g,withText){
  if(!g)return '';
  const st=gcStatus(g),lab=t('gc_st_'+st);
  return withText?`<span class="gcpill ${st}">${st==='cand'?'★':'?'} ${t('gc_badge_'+st)}</span>`
    :`<span class="gcbadge ${st}" role="img" aria-label="${esc(lab)}" title="${esc(lab)}">${st==='cand'?'★':'?'}<b>${t('gc_badge_'+st)}</b></span>`;
}
// résumé en une ligne : note PSA maximale permise par le centrage (la face la plus faible décide)
function gcSummary(g){
  const r=gcGrades(g).find(x=>x.co==='psa');if(!r)return '';
  if(r.need)return t(r.need==='b'?'gc_sum_need_b':'gc_sum_need_f');
  const S=GRADE_CENTER.psa;
  if(r.fna&&r.g)return t('gc_fna',{g:`PSA ${r.g}`})+(r.st==='lim'?` (${t('gc_lim')})`:'');
  return t('gc_sum',{g:r.g?`PSA ${r.g}`:t('gc_below',{g:`PSA ${S.grades[S.grades.length-1].g}`})})+(r.st==='lim'?` (${t('gc_lim')})`:'');
}
// Étape 9 (14 déc., brief gradation-deux-modes) : carte mesurée avant l'envoi puis gradée ; la sous-note de centrage reçue (grade.cs)
// est comparée à la note maximale que permettait la mesure, sur le barème de la société (PSA, CGC, BGS ; les autres n'en publient pas)
// → {co, cs, pred (note prévue, null si en dessous du barème), d (reçue − prévue), scale (barème connu), need (face manquante)}
function gcVsGrade(e){
  const co=e?.grade?.co,cs=e?.grade?.cs;if(!e?.gc||!co||e.status==='wish')return null;
  const k=String(co).toLowerCase(),S=GRADE_CENTER[k],r=S?.ok?gcGrades(e.gc).find(x=>x.co===k):null;
  if(!r)return{co,cs,scale:false};
  if(r.need)return{co,cs,scale:true,need:r.need};
  return{co,cs,scale:true,pred:r.g,lim:r.st==='lim',d:cs&&r.g!=null?Math.round((+cs-gcGn(r.g))*10)/10:null};
}
const GC_CMP_MIN=3;   // écart moyen affiché à partir de 3 cartes comparées (brief, étape 9)
function gcCmpStats(){
  const ds=collection.map(gcVsGrade).filter(x=>x&&x.d!=null).map(x=>x.d),n=ds.length;
  return{n,abs:n?ds.reduce((a,d)=>a+Math.abs(d),0)/n:0,mean:n?ds.reduce((a,d)=>a+d,0)/n:0};
}
const gcNum=x=>String(Math.round(x*10)/10).replace('.',settings.lang==='fr'?',':'.');
const gcGn=g=>+String(g).match(/\d+(\.\d+)?$/)[0];   // « Gem Mint 10 » (CGC) → 10
const gcGt=g=>String(g).replace(/(\d)\.(\d)/,settings.lang==='fr'?'$1,$2':'$1.$2');
// fiche d'une carte gradée mesurée avant l'envoi : prévision de l'app, sous-note reçue, écart, écart moyen
function gcGradedBlock(c){
  const v=gcVsGrade(c);if(!v)return '';
  const S=GRADE_CENTER[String(v.co).toLowerCase()],last=S?.grades?.[S.grades.length-1]?.g;
  const pred=!v.scale?t('gc_cmp_noscale',{co:esc(v.co)}):v.need?t(v.need==='b'?'gc_sum_need_b':'gc_sum_need_f'):t('gc_cmp_pred',{g:v.pred!=null?
    `${S.name} ${gcGt(v.pred)}`:t('gc_below',{g:`${S.name} ${gcGt(last)}`})})+(v.lim?` (${t('gc_lim')})`:'');
  const got=v.cs?t('gc_cmp_got',{g:gcNum(+v.cs)}):t('gc_cmp_add',{e:t('edit'),o:t('gc_cs')});
  const gap=v.d==null?'':v.d===0?t('gc_cmp_d0'):t(v.d>0?'gc_cmp_up':'gc_cmp_dn',{n:gcNum(Math.abs(v.d))});
  const st=gcCmpStats(),avg=st.n>=GC_CMP_MIN?t('gc_cmp_avg',{n:st.n,a:gcNum(st.abs),s:t(st.mean>0.05?'gc_cmp_s_up':st.mean<-0.05?'gc_cmp_s_dn':'gc_cmp_s_0')})
    :v.d!=null?t('gc_cmp_few',{n:st.n,m:GC_CMP_MIN}):'';
  return `<div class="gc-top gc-cmp" role="group" aria-label="${esc(t('gc_cmp_t'))}"><b>📐 ${t('gc_cmp_t')}</b><span class="small">${
    t('gc_checked_on',{d:fmtDate(c.gc.d)})} · ${pred}</span><span class="small">${got}${gap?` <b class="${v.d===0?'gc-ok':'gc-lim'}">${gap}</b>`:''}</span>${
    avg?`<span class="small muted">${avg}</span>`:''}</div>`;
}
// en haut de la fiche (6 déc.) : un bouton bien visible par exemplaire possédé et non gradé ; résumé s'il est déjà vérifié
function gcTopBlock(cs){
  const el=cs.filter(c=>!c.grade?.co&&c.status!=='wish');if(!el.length)return '';
  const many=el.length>1;
  return `<div class="gc-top" role="group" aria-label="${esc(t('gc_title'))}">${el.map(c=>{
    const g=c.gc,who=many?`<span class="gc-who">${t('v_'+c.variant)} · ${esc(c.cond||'NM')}</span>`:'';
    return `<div class="gc-trow">${g?`<div class="gc-tsum">${who}${gcBadge(g,true)} <b>${esc(gcSummary(g))}</b> <span class="muted small">${
      t('gc_checked_on',{d:fmtDate(g.d)})}${g.f?.sk||g.b?.sk?' · '+t('gc_sk_short'):''}</span></div><button type="button" class="btn btn-sm" data-gcgo="${
      esc(c.uid)}">🔍 ${t('gc_redo')}</button>`:`${who?`<div class="gc-tsum">${who}</div>`:''}<button type="button" class="btn gc-go" data-gcgo="${
      esc(c.uid)}">🔍 ${t('gc_go')}</button>${many?'':`<p class="small muted gc-intro">${t('gc_intro')}</p>`}`}${rentLine(c)}</div>`}).join('')}</div>`;
}
/* ---------- rentabilité (lot 11a, 22 déc. 2026, brief tri-gradation.md) ----------
   Tous les prix sont saisis par l'utilisateur (aucune source fiable de prix gradés) ; seule la valeur brute est proposée par l'app.
   Gain pour une note = valeur à cette note − valeur brute − frais. Le calcul seul ne dit pas si la carte peut avoir cette note : c'est le verdict (gcVerdict). */
const RENT_SP={ccc:{gold:'10 Gold Label',black:'10 Black Label'},bgs:{gold:'10 Pristine (Gold)',black:'10 Black Label'},cgc:{pristine:'Pristine 10'}};
const rentLbl=(co,k)=>RENT_SP[co]?.[k]||gcGt(k);
// co, v {note : valeur}, brute, frais (null = non saisi) → {miss:['raw','fee',note…]} | {bad:true} (une note vaut moins qu'une note plus
// basse) | {k:'low' (dès la 1re note), 'top' (2e note seulement), 'sp' (note spéciale seulement), 'no', g : note en cause, rows:[{g,gain}]}
function rentCalc(co,v,raw,fee){
  const N=RENT_NOTES[co],all=[...N.b,...N.s].filter(k=>v?.[k]>0);
  const miss=[...raw==null?['raw']:[],...N.b.filter(k=>!(v?.[k]>0)),...fee==null?['fee']:[]];
  if(all.some((k,i)=>i&&v[k]<v[all[i-1]]))return{bad:true};
  if(miss.length)return{miss};
  const rows=all.map(g=>({g,gain:Math.round((v[g]-raw-fee)*100)/100})),w=rows.find(r=>r.gain>0);
  if(!w)return{k:'no',g:all[all.length-1],rows};
  return{k:w.g===N.b[0]?'low':w.g===N.b[1]?'top':'sp',g:w.g,rows};
}
const rentFee=co=>{const f=settings.gradFees?.[co];return typeof f==='number'&&f>=0?money(f):null};
const rentRaw=e=>{const v=e.rent?.raw??entryValue(e);return v>0?v:null};
const rentTxt=(co,r)=>r.bad?t('rt_bad'):r.miss?t('rt_miss',{l:r.miss.map(k=>k==='raw'?t('rt_m_raw'):k==='fee'?t('rt_m_fee'):rentLbl(co,k)).join(', ')})
  :t('rt_'+r.k,{g:rentLbl(co,r.g)});
/* ---------- verdict (lot 11b, 22 déc. 2026, brief tri-gradation.md) : Non / À vérifier / Ça se tente ----------
   Mesure du centrage + contrôle à l'œil + rentabilité, pour une société. Jamais « Ça se tente » avec une seule face mesurée, des photos
   du vendeur, une photo de biais, une société sans seuil publié (CCC), ou un gain qui ne tient qu'à une note spéciale. */
// une note visée (clé de RENT_NOTES) face aux mesures g → {v:'no' (exclue par une face mesurée), 'check' ou 'ok', why:[raisons, clés vd_w_…]}
function gcNote(g,co,k){
  if(!g)return{v:'check',why:['gc']};
  const S=GRADE_CENTER[co],G=S?.grades||[],faces=[['f',g.f],['b',g.b]],st=(R,s,m)=>gcFaceState(gcWorst(m),R[s],gcU(m));
  const i=G.findIndex(x=>gcGn(x.g)===+k);
  let R=G[i]||S?.elite?.find(x=>x.k===co+'_'+k);
  // CGC ne chiffre rien sous 10 : une carte compatible Gem Mint 10 l'est aussi avec un 9
  if(!R&&G[0]&&faces.every(([s,m])=>m&&st(G[0],s,m)==='ok'))R=G[0];
  // BGS : le seuil est celui de la sous-note, et la note finale tolère une sous-note un peu plus basse → exclue seulement si
  // le seuil de la note d'en dessous est dépassé aussi
  const low=S?.sub&&i>=0?G[i+1]:null,ko=[],why=R?[]:['ns'];
  for(const [s,m] of faces){
    if(!m){why.push(s);continue}
    const x=R?st(R,s,m):'ok';
    if(m.sk)why.push('sk');
    else if(x==='ko'&&(!low||st(low,s,m)==='ko'))ko.push('ko_'+s);
    else if(x==='ko')why.push('sub');
    else if(x==='lim')why.push('lim');
  }
  if(ko.length)return{v:'no',why:ko};
  if(g.p)why.push('p');
  if(g.edges?.b?.length||g.edges?.f?.length)why.push('white');
  if(!(g.chk?.length===GC_CHK.length&&g.chk.every(x=>x===true)))why.push('chk');
  return{v:why.length?'check':'ok',why:[...new Set(why)]};
}
// r = rentCalc (null : Wishlist, aucun prix saisi, la note maximale est jugée sur la mesure seule) → {v:'no'|'check'|'go', g : note jugée, why}
function gcVerdict(g,co,r){
  const [a,z]=RENT_NOTES[co].b;
  if(r?.k==='no')return{v:'no',g:r.g,why:[]};
  if(r?.k){const n=gcNote(g,co,r.g);return{v:n.v==='ok'?r.k==='sp'?'check':'go':n.v,g:r.g,why:n.why}}
  const lo=gcNote(g,co,a),hi=gcNote(g,co,z);
  if(r&&lo.v==='no')return{...lo,g:a};
  return{v:!r&&hi.v==='no'?'no':'check',g:z,why:hi.why};
}
const vdCls=v=>({no:'gc-ko',check:'gc-lim',go:'gc-ok'})[v];
// photos du vendeur : seulement « À éviter » ou « À creuser »
const vdLbl=(v,seller)=>t('vd_'+v+(seller?'_p':''));
const vdWhy=(co,d)=>d.why.map(w=>t('vd_w_'+w,{g:`${RENT_NOTES[co].n} ${rentLbl(co,d.g)}`}));
// résultat de la vérification : une ligne par société, avec les prix déjà saisis pour cette carte
function vdList(e,g){
  const wish=e.status==='wish';let photo=false;
  const li=Object.entries(RENT_NOTES).map(([co,N])=>{
    const r=wish?null:rentCalc(co,e.rent?.v?.[co],rentRaw(e),rentFee(co)),d=gcVerdict(g,co,r);
    if(d.why.some(w=>w==='lim'||w==='sk'))photo=true;
    const why=[r?r.miss?t('vd_price'):rentTxt(co,r):'',...vdWhy(co,d)].filter(Boolean).join(' · ');
    return `<li class="gc-g"><span class="gc-co">${N.n}</span><b class="${vdCls(d.v)}">${vdLbl(d.v,g.p)}</b>${why?`<span class="small gc-why">${esc(why)}</span>`:''}</li>`}).join('');
  return `<h3 class="gc-sh">${t('vd_t')}</h3><ul class="vd-l">${li}</ul>${photo&&!g.p?`<p class="small gc-warn">📷 ${t('vd_photo')}</p>`:''}${
    g.p?'':`<p class="small muted">${t('vd_note')}</p>`}`;
}
const rentCls=r=>r.bad?'gc-ko':r.miss?'muted':{low:'gc-ok',top:'gc-lim',sp:'gc-lim',no:'gc-ko'}[r.k];
// ligne de la fiche : conclusion enregistrée et accès au calcul ; cachée en Mode Safe (classe money)
function rentLine(e){
  const co=e.rent?.co,r=co?rentCalc(co,e.rent.v[co],rentRaw(e),rentFee(co)):null,d=r?.k?gcVerdict(e.gc,co,r):null;
  return `<div class="rt-line money">${d?`<span class="small">${RENT_NOTES[co].n} : <b class="${vdCls(d.v)}">${vdLbl(d.v,e.gc?.p)}</b> · ${
    esc([rentTxt(co,r),...vdWhy(co,d)].join(' · '))}</span>`:''}<button type="button" class="linkbtn" data-rent="${esc(e.uid)}">💶 ${t('rt_go')}</button></div>`;
}
function rentOpen(uid){
  const e=collection.find(x=>x.uid===uid);if(!e||e.grade?.co||e.status==='wish'||settings.hidePrices)return;
  // saisie en cours, enregistrée seulement avec le bouton ; changer de société garde ce qui est déjà tapé
  let co=e.rent?.co||'psa';const app=entryValue(e),vals={},fees={};let raw=e.rent?.raw??null;
  for(const c of Object.keys(RENT_NOTES)){vals[c]={...e.rent?.v?.[c]};fees[c]=rentFee(c)}
  const m=openModal('<div class="mpad" id="rtBox"></div>','sm'),box=m.querySelector('#rtBox');
  const back=()=>{closeModal();openEntry(uid)};
  const inp=(k,lab,v,ph)=>`<label>${lab}<input type="number" name="${k}" min="0" max="10000000" step="0.01" inputmode="decimal" value="${
    v??''}" placeholder="${esc(ph||'')}"></label>`;
  const live=()=>{
    const r=rentCalc(co,vals[co],raw??(app>0?app:null),fees[co]);
    const d=gcVerdict(e.gc,co,r),why=vdWhy(co,d).join(' · ');
    box.querySelector('#rtOut').innerHTML=`<p class="rt-vd">${t('vd_t')} : <b class="${vdCls(d.v)}">${vdLbl(d.v,e.gc?.p)}</b>${
      why?`<span class="small muted"> · ${esc(why)}</span>`:''}</p><b class="${rentCls(r)}">${esc(rentTxt(co,r))}</b>${r.rows?`<ul class="rt-rows">${r.rows.map(x=>
      `<li><span>${esc(rentLbl(co,x.g))}${
        gcNote(e.gc,co,x.g).v==='no'?` <span class="small gc-ko">· ${t('gc_ex')}</span>`:''}</span><b class="${x.gain>0?'gc-ok':'gc-ko'}">${x.gain>0?'+':''}${fmtEur(x.gain)}</b></li>`).join('')}</ul>`:''}`;
  };
  function draw(){
    const N=RENT_NOTES[co],val=k=>inp('v_'+k,t('rt_val',{g:esc(`${N.n} ${rentLbl(co,k)}`)})+(N.s.includes(k)?' '+t('af_opt'):''),vals[co][k]);
    box.innerHTML=`<h2 class="gc-h">💶 ${t('rt_title')}</h2><p class="muted small rt-card">${esc(e.name)} · ${esc(e.setName||'')}</p>
      <div class="gc-lines" role="group" aria-label="${esc(t('af_co'))}">${Object.entries(RENT_NOTES).map(([k,x])=>`<button type="button" class="chip ${
        k===co?'on':''}" data-rtco="${k}" aria-pressed="${k===co}">${x.n}</button>`).join('')}</div>
      <form class="form rt-form" id="rtForm" novalidate>
        ${inp('raw',t('rt_raw'),raw,app>0?t('rt_raw_ph',{v:nf(settings.lang,'EUR').format(app)}):'')}${inp('fee',t('rt_fee',{co:N.n}),fees[co])}
        ${N.b.map(val).join('')}${N.s.map(val).join('')}
        <div class="full rt-out" id="rtOut" role="status"></div>
        <p class="full small muted rt-note">${t('rt_note')} ${t('vd_note')}</p>
        <div class="full gc-btns gc-save"><button type="submit" class="btn primary">${t('gc_save')}</button></div>
      </form>`;
    box.querySelectorAll('[data-rtco]').forEach(b=>b.onclick=()=>{co=b.dataset.rtco;draw();box.querySelector(`[data-rtco="${co}"]`).focus()});
    const f=box.querySelector('#rtForm');
    // champ vide ou illisible : non saisi ; 0 € n'est une réponse que pour les frais
    f.oninput=ev=>{const i=ev.target,x=i.value===''||!isFinite(+i.value)||+i.value<0?null:money(i.value);
      if(i.name==='raw')raw=x>0?x:null;else if(i.name==='fee')fees[co]=x;else if(x>0)vals[co][i.name.slice(2)]=x;else delete vals[co][i.name.slice(2)];
      live()};
    f.onsubmit=ev=>{ev.preventDefault();
      settings.gradFees=Object.fromEntries(Object.entries(fees).filter(([,x])=>x!=null));saveSettings();
      const n=cleanRent({co,raw,v:vals});if(n)e.rent=n;else delete e.rent;
      e.upd=Date.now();saveCollection();back();toast(t('rt_saved'))};
    live();
  }
  draw();m.querySelector('#mclose').onclick=back;
}
function gcOpen(uid){
  const e=collection.find(x=>x.uid===uid);if(!e||e.grade?.co)return;
  // carte de la Wishlist (14 déc., étape 10) : mode photo fournie, photos de l'annonce importées, résultat indicatif
  GC={uid,mode:e.status==='wish'?'photo':'main',step:'f',p:{},f:null,b:null,err:null,busy:false,ask:false,chk:GC_CHK.map((_,i)=>e.gc?.chk?.[i]===true),sel:'il'};
  openModal('<div class="mpad gc" id="gcBox"></div>','gcm');
  const root=document.getElementById('modalRoot');
  root.querySelector('#mclose').onclick=()=>{GC=null;closeModal();openEntry(uid)};
  // fermée d'une autre façon (retour arrière, clic à côté) : les photos sont oubliées aussi
  const mo=new MutationObserver(()=>{if(!document.getElementById('gcBox')){GC=null;mo.disconnect()}});mo.observe(root,{childList:true});
  gcDraw();
}
function gcSteps(){
  const cur=GC.step[0];
  return `<ol class="gc-steps">${['f','b','r'].map((k,i)=>`<li class="${k===cur?'on':''}" ${k===cur?'aria-current="step"':''}>${i+1}. ${t('gc_step_'+k)}</li>`).join('')}</ol>`;
}
function gcDraw(){
  const box=document.getElementById('gcBox');if(!box||!GC)return;
  const e=collection.find(x=>x.uid===GC.uid);if(!e){closeModal();return}
  const head=`<h2 class="gc-h">🔍 ${t('gc_title')}</h2><p class="muted small gc-card">${esc(e.name)} · ${esc(e.setName||'')}</p>${gcSteps()}`;
  const s=GC.step;
  // l'outil des coins mesure la place libre de la fenêtre : on vide d'abord l'étape précédente
  box.innerHTML='';
  if(s==='f'||s==='b')box.innerHTML=head+gcPhotoStep(s);
  else if(s==='fc'||s==='bc')box.innerHTML=head+gcCornerStep(s[0]);
  else if(s==='fk'||s==='bk')box.innerHTML=head+gcSkewStep();
  else if(s==='fn'||s==='bn')box.innerHTML=head+gcFoundStep(s[0]);
  else if(s==='fa'||s==='ba')box.innerHTML=head+gcAdjustStep(s[0]);
  else box.innerHTML=head+gcResult();
  if(GC.shown!==s){GC.shown=s;const ov=document.getElementById('ov');if(ov)ov.scrollTop=0}   // nouvelle étape : affichée depuis le haut
  gcBind(box);
}
// Étape 10 (14 déc.) : photos fournies par le vendeur (Wishlist). Import seulement (pas d'appareil photo), liste de ce qu'il faut
// demander au vendeur (copiable), même analyse avec l'option photo de gcFind, résultat « indicatif », jamais « Candidate »
const GC_SELLER=['gc_seller_1','gc_seller_2','gc_seller_3','gc_seller_4'];
const gcSellerText=()=>[t('gc_seller_t'),...GC_SELLER.map(k=>'- '+t(k))].join('\n');
// refus d'une photo (RETEX 2, A4, 20 déc. 2026) : jamais d'impasse. Message adapté aux photos du vendeur (on ne peut pas reculer ni
// sortir la carte de l'étui : « demande au vendeur… ») ; photo gardée (GC.raw) → « Placer les coins à la main », ou pour un étui
// « Continuer quand même » (mesure à marge élargie, face marquée « carte en étui ») ; et toujours « Passer » la face
const gcErrK=err=>GC.mode==='photo'&&t('gc_err_'+err+'_p')!=='gc_err_'+err+'_p'?'gc_err_'+err+'_p':'gc_err_'+err;
function gcErrHtml(f,err){
  if(!err)return '';const raw=GC.raw?.step===f?GC.raw:null;
  const hand=raw?`<button type="button" class="btn" data-gchand>${t(err==='etui'?'gc_skew_go':'gc_hand')}</button>`:'';
  const skip=f==='f'&&GC.second!==f?`<button type="button" class="linkbtn" data-gcskipf>${t('gc_skip_f')}</button>`:'';
  return `<div class="gc-err" role="alert"><b>⚠ ${t(gcErrK(err))}</b>${hand||skip?`<div class="gc-btns">${hand}${skip}</div>`:''}</div>`;
}
function gcSellerStep(f,err){
  const one=gcFirst(collection.find(x=>x.uid===GC.uid),f);
  return `${gcErrHtml(f,err)}<p class="small">${t(f==='f'?'gc_pf_f':'gc_pf_b')}</p>
    ${f==='f'?`<div class="gc-seller"><b>${t('gc_seller_t')}</b><ul class="small">${GC_SELLER.map(k=>`<li>${t(k)}</li>`).join('')}</ul>
      <button type="button" class="btn btn-sm" data-gccopy>📋 ${t('gc_copy')}</button></div>`:''}
    <p class="small muted gc-priv">🔒 ${t('gc_private')}</p>${one&&!GC.busy?`<p class="small muted gc-priv">⬇ ${t('gc_dl')}</p>`:''}
    ${GC.busy?`<p class="gc-busy" role="status"><span class="spin"></span> ${t(one?'gc_dl_busy':'gc_busy')}</p>`:`<input type="file" accept="image/*" id="gcGal" hidden>
    <div class="gc-btns"><button type="button" class="btn primary" data-gcgal>🖼️ ${t(f==='f'?'gc_imp_f':'gc_imp_b')}</button>${
      f==='b'?`<button type="button" class="linkbtn" data-gcskip>${t('gc_skip_b')}</button>`:''}</div>`}`;
}
// fiche d'une carte de la Wishlist : « Vérifier avec les photos du vendeur », ou le résumé indicatif s'il est déjà fait
function gcWishBlock(w){
  if(!w||w.status!=='wish'||w.grade?.co)return '';const g=w.gc,vd=g&&gcVerdict(g,'psa',null);
  return `<div class="gc-top" role="group" aria-label="${esc(t('gc_title'))}"><div class="gc-trow">${g?`<div class="gc-tsum"><span class="gcpill ind">${
    t('gc_ind')}</span> <b class="${vdCls(vd.v)}">PSA 10 : ${vdLbl(vd.v,true)}</b> <b>${
    ''}${esc(gcSummary(g))}</b> <span class="muted small">${t('gc_checked_on',{d:fmtDate(g.d)})}</span></div><button type="button" class="btn btn-sm" data-gcgo="${
    esc(w.uid)}">🔍 ${t('gc_redo')}</button>`:`<button type="button" class="btn gc-go" data-gcgo="${esc(w.uid)}">🔍 ${t('gc_wish_go')}</button><p class="small muted gc-intro">${
    t('gc_wish_intro')}</p>`}</div></div>`;
}
function gcPhotoStep(f){
  const err=GC.err;
  if(GC.mode==='photo')return gcSellerStep(f,err);
  // caméra guidée du scan, dans cette fenêtre : contour en direct, conseils, photo automatique quand la carte est stable et nette
  if(GC.cam)return `<div id="gcCam" class="gc-cam"></div>`;
  const one=gcFirst(collection.find(x=>x.uid===GC.uid),f);
  return `${gcErrHtml(f,err)}
    ${GC.second===f?`<p class="small gc-warn" role="status">🔄 ${t('gc_2nd_tip')}</p>`:''}<p class="small">${t(f==='f'?'gc_tips_f':'gc_tips_b')}</p>${scanTipsHtml()}
    <p class="small muted gc-priv">🔒 ${t('gc_private')}</p>${one&&!GC.busy?`<p class="small muted gc-priv">⬇ ${t('gc_dl')}</p>`:''}
    ${GC.busy?`<p class="gc-busy" role="status"><span class="spin"></span> ${t(one?'gc_dl_busy':'gc_busy')}</p>`:`<input type="file" accept="image/*" capture="environment" id="gcFile" hidden><input type="file" accept="image/*" id="gcGal" hidden>
    <div class="gc-btns"><button type="button" class="btn primary" data-gcphoto>📷 ${t(err?'gc_retake':f==='f'?'gc_photo_f':'gc_photo_b')}</button>${''
      /* photo déjà prise (galerie) : même analyse que l'appareil photo */}<button type="button" class="btn" data-gcgal>🖼️ ${t('scan_live_import')}</button>${
      GC.second===f?`<button type="button" class="linkbtn" data-gc2ndno>${t('cancel')}</button>`:f==='b'?`<button type="button" class="linkbtn" data-gcskip>${
      t('gc_skip_b')}</button>`:''}</div>`}`;
}
// temps 1 : les 4 coins de la carte, avec l'outil du scan (détection automatique, loupe, coins, zoom −/+, Recentrer, Valider)
function gcCornerStep(f){
  const P=GC.p[f];
  return `${P.nocard?`<div class="gc-err" role="alert"><b>${t('scan_nocard')}</b></div>`:''}<p class="small"><b>${t('gc_corners')}</b> — ${t('cg_adjust_d')}</p>
    <div id="gcCorners" class="gc-corners"></div>
    <div class="gc-btns"><button type="button" class="linkbtn" data-gcretake>${gcAgainLbl()}</button></div>`;
}
// photo prise trop de biais : reprendre, ou continuer (face marquée « de biais », jamais « Candidate »)
function gcSkewStep(){
  return `<div class="gc-err" role="alert"><b>⚠ ${t('gc_skew_q')}</b><div class="gc-btns"><button type="button" class="btn primary" data-gcretake>${
    gcAgainLbl()}</button><button type="button" class="btn" data-gcskewgo>${t('gc_skew_go')}</button></div></div>
    <div class="gc-btns"><button type="button" class="linkbtn" data-gccorners>${t('gc_back_corners')}</button></div>`;
}
// raisons d'une marge élargie par la photo (A6) : côté de la carte déduit, reflet sur une bordure, image trop petite
const gcWhy=F=>(F?.why||[]).map(w=>`<p class="small gc-warn">⚠ ${w.k==='neo'?t('gc_why_neo'):w.k==='res'?t('gc_why_res',{h:w.h}):t(`gc_why_${w.k}_${w.s}`)}</p>`).join('');
// temps 2 : les 4 lignes du cadre intérieur, mêmes commandes que l'outil des coins (loupe, boutons, −/+ d'un pixel)
function gcAdjustStep(f){
  const F=GC[f],m=F.show?gcRatio(F.L):null;
  const nbMsg=F.nb?`<div class="gc-err gc-nb" role="status"><b>${t(f==='b'?'gc_nb_b':F.manual?'gc_nb_lines':'gc_nb_f')}</b></div>`:'';
  const back=`<button type="button" class="btn" data-gccorners>${t('gc_back_corners')}</button>`;
  if(f==='f'&&F.nb&&!F.manual)return `${nbMsg}<div class="gc-btns"><button type="button" class="btn primary" data-gcnbskip>${t('gc_nb_skip')}</button>${''
    }<button type="button" class="btn" data-gcmanual>${t('gc_manual')}</button>${back}</div>`;
  return `${nbMsg}${F.sk?`<p class="small gc-warn">⚠ ${t('gc_sk_mark')}</p>`:''}${
    F.etui?`<p class="small gc-warn">⚠ ${t('gc_etui_mark')}</p>`:''}${gcWhy(F)}${
    F.dist?`<p class="small gc-warn">⚠ ${t(gcDistK())}</p>`:''}<p class="small"><b>${t('gc_adjust')}</b> — ${t('gc_adjust_d')}</p>
    <p class="small gc-bd"><svg width="26" height="36" viewBox="0 0 26 36" aria-hidden="true">${
      ''}<rect class="bd" x="1" y="1" width="24" height="34" rx="2"/><rect class="im" x="5" y="5" width="16" height="26"/></svg><span>${
      t('gc_border_d')}</span></p>
    <div class="gc-ed"><canvas class="gc-cv" id="gcCv" tabindex="0" role="img" aria-label="${esc(t('gc_canvas'))}"></canvas><canvas class="gc-loupe" id="gcLoupe" hidden></canvas></div>
    <div class="cg-bar"><div class="gc-lines" role="group" aria-label="${esc(t('gc_lines'))}">${GC_LINES.map(k=>`<button type="button" class="chip ${
      GC.sel===k?'on':''}" data-gcline="${k}" aria-pressed="${GC.sel===k}">${t('gc_ln_'+k)}</button>`).join('')}</div>
    <div class="cg-zoom"><button type="button" class="chip" data-gcstep="-1" aria-label="${esc(t('gc_px_minus'))}">−</button><button type="button" class="chip" data-gcstep="1" aria-label="${
      esc(t('gc_px_plus'))}">+</button></div></div>
    <p class="gc-live" id="gcLive" aria-live="polite">${gcLiveHtml(m,f)}</p><p class="small muted gc-leg">${t('gc_live_leg')}</p>
    <div class="gc-btns"><button type="button" class="btn" data-gcreset>${t('gc_reset')}</button>${back}<button type="button" class="btn primary" data-gcnext>${t('gc_next')}</button></div>`;
}
// marge d'une face en cours, en points. Lignes placées à la main (lot 11b, RETEX 2 B3) : au moins ce que valent GC_HAND mm d'erreur sur
// la bordure (0,1 mm : écart constaté au 10d entre deux lectures) ; ≈ ± 1,7 avec des bordures de 3 mm, ± 3 avec 1,7 mm (Méga-Dracolosse)
const GC_HAND=0.1,gcByHand=F=>!!(F.hand||F.manual&&F.nb);
function gcFaceU(F){
  if(F?.avg)return F.avg.u;
  if(!F||!gcByHand(F))return F?.u??GC_U;
  const L=F.L,w=Math.min(L.il-L.ol+L.or-L.ir,L.it-L.ot+L.ob-L.ib),h=100*GC_HAND*GC_K/Math.max(1,w)+(F.uc||0);
  return gcUcap(Math.max(F.nb?GC_U:F.u??GC_U,h));
}
const gcHandMark=F=>F&&!F.avg&&gcByHand(F)?`<p class="small gc-warn">⚠ ${t('gc_hand_mark')}</p>`:'';
// ratios en direct, colorés comme la zone du barème PSA 10 de la face (vert : compatible, orange : limite, rouge : au-delà)
function gcLiveHtml(m,f){
  if(!m)return '—';
  const u=gcFaceU(GC[f]),P=GRADE_CENTER.psa.grades[0],one=(v,part)=>{const s=gcFaceState(v/10,f==='f'?P.f:P.b,u);
    return `<b class="gc-${s}" title="${esc(t('gc_live_'+s))}">${gcPct(part)} ${s==='ok'?'✓':s==='lim'?'≈':'✗'}</b>`};
  return `${t('gc_lr')} ${one(m.lr,m.s[0])} · ${t('gc_tb')} ${one(m.tb,m.s[1])} <span class="gc-pm">${gcPm(u)}</span>`;
}
// 2ᵉ photo d'une face « en limite », carte tournée d'un demi-tour (13 déc., étape 7 du brief gradation-deux-modes) : A = 1ʳᵉ mesure,
// B = 2ᵉ (sa gauche est la droite de la carte ; sauf avec le nouveau moteur, B.neo, qui lit toujours la carte à l'endroit) ; parts signées remises dans l'ordre, moyenne → {lr, tb, u} (u en points), ou null si
// les deux fourchettes ne se recouvrent pas (« mesure instable »). Marge : 75 % de la marge moyenne (sur le banc, l'erreur de la
// moyenne reste sous 60 % de celle-ci), jamais moins de la moitié de l'écart entre les deux photos.
function gcCombine(A,B){
  const sh=L=>{const l=L.il-L.ol,r=L.or-L.ir,t=L.it-L.ot,b=L.ob-L.ib;return[100*l/(l+r),100*t/(t+b)]};
  const a=sh(A.L),b=sh(B.L).map(x=>B.neo?x:100-x),uA=gcFaceU(A),uB=gcFaceU(B),d=Math.max(Math.abs(a[0]-b[0]),Math.abs(a[1]-b[1]));
  if(!(d<=uA+uB))return null;
  const m=[0,1].map(i=>(a[i]+b[i])/2),one=x=>Math.round(10*Math.max(x,100-x));
  return{lr:one(m[0]),tb:one(m[1]),s:m.map(x=>Math.round(10*x)),u:Math.round(10*Math.max(GC_UF.min,d/2,0.75*(uA+uB)/2))/10};
}
// fin de la 2ᵉ photo (moyenne faite, instable ou annulée) : la 1ʳᵉ mesure et sa photo reprennent leur place
function gc2ndEnd(){const f=GC.second;if(GC.first)GC[f]=GC.first;if(GC.p0)GC.p[f]=GC.p0;GC.first=GC.p0=GC.second=null}
// la mesure enregistrable de l'état en cours ; sk : face mesurée de biais
function gcCurrent(){
  const f=GC.f,b=GC.b,face=F=>{const m=F.avg?{lr:F.avg.lr,tb:F.avg.tb}:gcRatio(F.L);
    return m&&{lr:m.lr,tb:m.tb,u:Math.round(gcFaceU(F)*10),...F.sk?{sk:true}:{}}};
  const g={d:today(),f:f&&(!f.nb||f.manual)?face(f):null,b:b?face(b):null,edges:{b:b?.white||[],...f?.white?.length?{f:f.white}:{}},chk:GC.chk.slice(),nb:!!f?.nb,...GC.mode==='photo'?{p:true}:{}};
  g.st=gcStatus(g);return g;
}
// sous une face mesurée : « Affiner avec une 2ᵉ photo » seulement si elle est « en limite » (PSA 10), « moyenne de 2 photos » une fois
// faite, « mesure instable » si les deux photos ne concordent pas (la 1ʳᵉ mesure est gardée)
function gc2nd(k,m,st){
  const F=GC[k];if(!m||!F||(F.nb&&F.manual)||GC.mode==='photo')return '';   // photos du vendeur : pas de 2ᵉ photo possible
  const bad=GC.err2===k?`<p class="small gc-ko" role="alert">⚠ ${t('gc_2nd_unstable')}</p>`:'';
  if(F.avg)return `<p class="small gc-ok">✓ ${t('gc_2nd_done')}</p>`;
  return st==='lim'?`${bad}<p class="small">${t('gc_2nd_d')}</p><div class="gc-btns"><button type="button" class="btn" data-gc2nd="${k}">🔄 ${
    t('gc_2nd')}</button></div>`:bad;
}
// bords courbés : en main « recule et zoome », photos du vendeur « demande une photo prise de plus loin » (14 déc.)
const gcDistK=()=>GC?.mode==='photo'?'gc_dist_pf':'gc_dist';
// verso demandé depuis le résultat : photo en main, import en photo fournie
const gcGobLbl=()=>GC.mode==='photo'?`🖼️ ${t('gc_imp_b')}`:`📷 ${t('gc_photo_b')}`;
const gcAgainLbl=()=>GC.mode==='photo'?`🖼️ ${t('gc_reimp')}`:`📷 ${t('gc_retake')}`;
// sociétés en mesure seule (13 déc., étape 11 du brief gradation-deux-modes) : CCC note le centrage de 8 à 10 sans aucun ratio publié
// (page « grading-scale » de cccgrading.com) : centrage mesuré affiché au-dessus, aucune note estimée, jamais « Candidate »
const GC_MEASURE_ONLY=['CCC'];
const gcMeasureOnly=()=>GC_MEASURE_ONLY.map(n=>`<li class="gc-g na"><span class="gc-co">${n}</span><span class="small muted">${t('gc_ccc')}</span></li>`).join('');
function gcResult(){
  const g=gcCurrent(),fv=gcWorst(g.f),bv=gcWorst(g.b),P=GRADE_CENTER.psa.grades[0],sh=(k,m)=>(GC[k].avg||gcRatio(GC[k].L)).s||[m.lr,m.tb];
  const face=(k,m,v,extra)=>{const st=v==null?'na':gcFaceState(v,k==='f'?P.f:P.b,gcU(m));
    return `<div class="gc-face"><div class="gc-fh"><b>${t('gc_face_'+k)}</b><span>${
      m?`${t('gc_lr')} ${gcPct(sh(k,m)[0])} · ${t('gc_tb')} ${gcPct(sh(k,m)[1])} <span class="gc-pm">${gcPm(gcU(m))}</span>`:extra}</span></div>${
      m?.sk?`<p class="small gc-warn">⚠ ${t('gc_sk_mark')}</p>`:''}${m&&GC[k]?.etui?`<p class="small gc-warn">⚠ ${t('gc_etui_mark')}</p>`:''}${m?gcWhy(GC[k])+gcHandMark(GC[k]):''}${
      m&&GC[k]?.dist?`<p class="small gc-warn">⚠ ${t(gcDistK())}</p>`:''}${gc2nd(k,m,st)}${
      v!=null?`<div class="gc-bar ${st}" role="img" aria-label="${esc(t('gc_face_'+k)+' '+gcPct(v*10))}"><i style="width:${Math.max(4,Math.min(100,(v-50)*2))}%"></i><b class="gc-mark" style="left:${
      ((k==='f'?P.f[0]:P.b)-50)*2}%" title="PSA 10"></b></div>`:''}</div>`};
  const grades=gcGrades(g).map(r=>{const S=GRADE_CENTER[r.co];
    if(r.need)return `<li class="gc-g"><span class="gc-co">${S.name}</span><span class="muted">${t(r.need==='b'?'gc_need_b':'gc_need_f')}</span></li>`;
    const lbl=r.g?r.fna?t('gc_fna',{g:`${S.name} ${r.g}`}):`${S.name} ${r.g}`:t('gc_below',{g:`${S.name} ${S.grades[S.grades.length-1].g}`});
    const why=[r.st==='lim'?t('gc_lim'):'',r.by?t('gc_by_'+r.by):'',S.sub?t('gc_bgs_sub'):''].filter(Boolean).join(' · ');
    // vert : seulement la note maximale de la société, recto et verso mesurés (lot 11b, RETEX 2 C1 et C2)
    const cls=!r.g?'ko':r.fna?'na':r.g===S.grades[0].g?r.st:'lim';
    return `<li class="gc-g ${cls}"><span class="gc-co">${S.name}</span><b class="gc-gr">${esc(lbl)}</b>${why?`<span class="small gc-why">${why}</span>`:''}</li>`}).join('');
  const elite=gcElite(g).map(x=>{const one=v=>v==='yes'?`<span class="gc-ok">${t('gc_yes')}</span>`:v==='na'?`<span class="muted">${t('gc_na')}</span>`:v==='?'?`<span class="muted">${
      t('gc_unk')}</span>`:`<span class="gc-ko">${t('gc_miss',{n:v})}</span>`;
    return `<li><b>${t('gc_'+x.k)}</b> : <b class="${x.st==='ex'?'gc-ko':'muted'}">${
      t(x.st==='ex'?'gc_ex':x.st==='nex'?'gc_nex':'gc_unk')}</b>${t('gc_'+x.k+'_n')!=='gc_'+x.k+'_n'?`<span class="small muted"> · ${t('gc_'+x.k+'_n')}</span>`:''}<div class="small">${
      t('gc_face_f')} : ${one(x.f)} · ${t('gc_face_b')} : ${one(x.b)}</div></li>`}).join('');
  // blanchiment, recto (13 déc., étape 8) puis verso : repéré, rien, ou non vérifiable (bordure claire, sans bordure)
  const wline=k=>{const F=GC[k],z=F?.white;if(!F)return k==='b'?`<p class="small muted">${t('gc_white_na')}</p>`:'';
    return !z?`<p class="small muted">${t('gc_white_nv',{f:t('gc_face_'+k)})}</p>`:z.length?`<p class="small gc-ko" role="status">⚠ ${t('gc_face_'+k)} · ${
      t('gc_white_ko',{z:z.map(x=>t('gc_z_'+x)).join(', ')})}</p>`:`<p class="small gc-ok">✓ ${t(k==='f'?'gc_white_ok_f':'gc_white_ok')}</p>`};
  const white=wline('f')+wline('b');
  const views=k=>GC[k]?`<div class="gc-zh">${t('gc_face_'+k)}</div><div class="gc-zoom">${GC_ZONES.map(z=>`<canvas class="gc-z" data-gcz="${k}${z}" width="96" height="96" role="img" aria-label="${
      esc(t('gc_face_'+k)+' · '+t('gc_z_'+z))}"></canvas>`).join('')}</div>`:'';
  return `${GC.mode==='photo'?`<p class="gc-ind" role="note"><b>${t('gc_ind')}</b> · ${t('gc_ind_d')}</p>`:''}${
    GC.ask?`<div class="gc-err" role="alert"><b>${t('gc_noback_q')}</b><div class="gc-btns"><button type="button" class="btn primary" data-gcgob>${
      gcGobLbl()}</button><button type="button" class="btn" data-gcforce>${t('gc_save_anyway')}</button></div></div>`:''}
    ${face('f',g.f,fv,g.nb?t('gc_nb_short'):t('gc_not_measured'))}${face('b',g.b,bv,t('gc_not_measured'))}
    ${!g.b?`<p class="small gc-warn">${t('gc_remind_b')} — <button type="button" class="linkbtn" data-gcgob>${gcGobLbl()}</button></p>`:''}
    <div id="gcVd" class="money" aria-live="polite">${vdList(collection.find(x=>x.uid===GC.uid),g)}</div>
    <h3 class="gc-sh">${t('gc_max')}</h3><ul class="gc-grades">${grades}${gcMeasureOnly()}</ul>
    <p class="small muted">${t('gc_approx')}</p>
    <details class="gc-elite"><summary>${t('gc_elite')}</summary><ul>${elite}</ul></details>
    <h3 class="gc-sh">${t('gc_edges')}</h3><p class="small muted">${t('gc_edges_d')}</p>${views('f')}${views('b')}${white}
    <h3 class="gc-sh">${t('gc_chk')}</h3><div class="gc-chk">${GC_CHK.map((k,i)=>`<label class="gc-ck"><input type="checkbox" data-gcchk="${i}" ${
      GC.chk[i]?'checked':''}> ${t('gc_chk_'+k)}</label>`).join('')}</div>
    <p class="small muted">${t('gc_source',{d:fmtDate(GRADE_CENTER.d)})}</p>
    <div class="gc-btns gc-save"><button type="button" class="btn primary" data-gcsave>${t('gc_save')}</button></div>`;
}
function gcBind(box){
  const q=s=>box.querySelector(s),f=GC.step[0];
  const inp=q('#gcFile'),ph=q('[data-gcphoto]');
  // sans caméra utilisable par la page (vieux navigateur) : l'appareil photo du téléphone, comme avant
  // OpenCV se télécharge pendant que la photo est prise ou choisie
  const pre=()=>{if(gcRefs(collection.find(x=>x.uid===GC.uid),f).length)gcCv().catch(()=>{})};
  if(ph&&inp){ph.onclick=()=>{pre();if(!navigator.mediaDevices?.getUserMedia)return inp.click();GC.cam=true;GC.err=null;gcDraw()};
    inp.onchange=()=>{const fl=inp.files?.[0];if(fl)gcPhoto(GC.step,fl)}}
  const cam=q('#gcCam');
  if(cam&&!cam.firstChild){const step=GC.step;scanLive(null,src=>{if(!GC)return;GC.cam=false;gcPhoto(step,null,src.pixels)},{host:cam,game:'pk',mode:'gradation',max:GC_MAXPX,
    anyGlare:true,hot:gcLiveHot(collection.find(x=>x.uid===GC.uid),f),guide:gcGuide,
    find:gcLiveFind(collection.find(x=>x.uid===GC.uid),f),
    title:step==='f'?'gc_photo_f':'gc_photo_b',onImport:()=>{GC.cam=false;gcDraw();document.getElementById('gcGal')?.click()},onCancel:()=>{GC.cam=false;gcDraw()}})}
  const gal=q('#gcGal'),gb=q('[data-gcgal]');
  if(gb&&gal){gb.onclick=()=>{pre();gal.click()};gal.onchange=()=>{const fl=gal.files?.[0];if(fl)gcPhoto(GC.step,fl)}}
  const cp=q('[data-gccopy]');if(cp)cp.onclick=async()=>{try{await navigator.clipboard.writeText(gcSellerText());toast(t('gc_copied'))}catch(_){toast(t('gc_copy_ko'))}};
  const sk=q('[data-gcskip]');if(sk)sk.onclick=()=>{GC.err=null;GC.raw=null;GC.step='r';gcDraw()};
  const sf=q('[data-gcskipf]');if(sf)sf.onclick=()=>{GC.err=null;GC.raw=null;GC.step=GC.b?'r':'b';gcDraw()};
  const hd=q('[data-gchand]');if(hd)hd.onclick=()=>{const R=GC.raw;GC.raw=null;GC.err=null;
    GC.p[R.step]={o:R.o,C:R.C||cgDefault(R.o.w,R.o.h),nocard:!R.C,etui:R.err==='etui'};GC.step=R.step+'c';gcDraw()};
  box.querySelectorAll('[data-gc2nd]').forEach(b=>b.onclick=()=>{const k=b.dataset.gc2nd;GC.second=k;GC.first=null;GC.p0=GC.p[k];
    GC.err2=null;GC.err=null;delete GC.p[k];GC.step=k;gcDraw()});
  const no2=q('[data-gc2ndno]');if(no2)no2.onclick=()=>{gc2ndEnd();GC.err=null;GC.step='r';gcDraw()};
  // temps 1 : l'outil des coins partagé avec le scan (js/cardgeom.js), tel quel
  const co=q('#gcCorners');
  if(co){const P=GC.p[f];cgCornerEditor(co,P.o,P.C,C=>gcCornersOk(f,C),{big:true});co.querySelector('.cg-cv')?.focus({preventScroll:true})}
  box.querySelectorAll('[data-gcretake]').forEach(b=>b.onclick=()=>{delete GC.p[f];GC.err=null;GC.step=f;gcDraw()});
  const sg=q('[data-gcskewgo]');if(sg)sg.onclick=()=>gcMeasureStep(f,true);
  box.querySelectorAll('[data-gccorners]').forEach(b=>b.onclick=()=>{GC.step=f+'c';gcDraw()});
  const ns=q('[data-gcnbskip]');if(ns)ns.onclick=()=>{GC.step=GC.b?'r':'b';gcDraw()};
  const mn=q('[data-gcmanual]');if(mn)mn.onclick=()=>{GC.f.manual=true;GC.f.show=true;gcDraw()};
  box.querySelectorAll('[data-gcgob]').forEach(b=>b.onclick=()=>{GC.ask=false;GC.err=null;GC.step='b';gcDraw()});
  const fo=q('[data-gcforce]');if(fo)fo.onclick=()=>gcSave(true);
  const sv=q('[data-gcsave]');if(sv)sv.onclick=()=>gcSave(false);
  box.querySelectorAll('[data-gcchk]').forEach(c=>c.onchange=()=>{GC.chk[+c.dataset.gcchk]=c.checked;
    q('#gcVd').innerHTML=vdList(collection.find(x=>x.uid===GC.uid),gcCurrent())});
  const cv=q('#gcCv');if(cv)gcEditorBind(box,cv);
  const fd=q('#gcFd');if(fd){gcFoundDraw(fd,GC[f].view);q('[data-gcnext]').onclick=()=>gcNextFace(f);q('[data-gcfix]').onclick=()=>{GC.step=f+'a';gcDraw()}}
  box.querySelectorAll('[data-gcz]').forEach(c=>gcZoomDraw(c,c.dataset.gcz[0],c.dataset.gcz.slice(1)));
}
// photo choisie (file) ou de la caméra guidée (px, déjà en pixels) → nouveau moteur (gcNeo), sinon coins proposés → temps 1
async function gcPhoto(step,file,px){
  GC.busy=true;GC.err=null;GC.raw=null;gcDraw();
  await new Promise(r=>setTimeout(r,40));   // le message « Mesure en cours » s'affiche avant le calcul
  let o=px||null,r,N=null;const mine=GC;
  try{if(!o){const url=URL.createObjectURL(file);
    try{const img=await new Promise((ok,ko)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=ko;i.src=url});o=cgPixels(img,GC_MAXPX)}finally{URL.revokeObjectURL(url)}}
    N=await gcNeo(collection.find(x=>x.uid===mine.uid),step,o);if(GC!==mine)return;   // fenêtre fermée pendant le téléchargement
    r=N||gcFind(o,{photo:GC.mode==='photo'})}
  catch(_){r={err:/hei[cf]/i.test((file&&file.type||'')+' '+(file&&file.name||''))?'heic':'read'}}   // HEIC que ce navigateur ne lit pas : le dire
  if(GC!==mine)return;
  GC.busy=false;
  if(r.err){GC.err=r.err;if(o)GC.raw={step,o,C:r.C||null,err:r.err};gcDraw();return}
  GC.p[step]={o,C:r.C,nocard:!!r.nocard,cc:r.cc||null,neo:N,hot:N?.hot};
  if(N){gcSkewOr(step);return}
  GC.step=step+'c';gcDraw();
}
// coins validés : alerte si la photo est prise de biais, sinon redressement et mesure
function gcCornersOk(f,C){
  if(!GC)return;const P=GC.p[f];P.C=C;P.nocard=false;P.neo=null;   // coins placés à la main : ce sont eux qui comptent
  gcSkewOr(f);
}
function gcSkewOr(f){
  if(gcSkew(GC.p[f].C).bad){GC.step=f+'k';gcDraw();return}
  gcMeasureStep(f,false);
}
const GC_WIDE=4;   // marge du nouveau moteur (points) au-delà de laquelle l'écran dit pourquoi
function gcMeasureStep(f,sk){
  const P=GC.p[f],r=gcMeasure(P.o,P.C,P.cc,{photo:GC.mode==='photo',hot:P.hot});
  if(r.err){delete GC.p[f];GC.err=r.err;GC.step=f;gcDraw();return}   // floue, reflet : « Reprendre une photo » avec la raison
  const F={w:r.w,auto:r.auto.L,L:{...r.auto.L},nb:r.auto.nb,manual:false,show:!r.auto.nb,sk,u:r.u,uc:r.uc,why:r.why,dist:!!r.dist};
  // nouveau moteur : ses bordures (mm) deviennent les 4 lignes, donc le même chiffre partout ; sa marge, plus les reflets sur un bord
  if(P.neo){const N=P.neo,c=N.cotes,A=r.auto.L,g=r.why.filter(x=>x.k==='glare');
    F.auto={...A,il:A.ol+c.l.w*GC_K,ir:A.or-c.r.w*GC_K,it:A.ot+c.t.w*GC_K,ib:A.ob-c.b.w*GC_K};
    Object.assign(F,{L:{...F.auto},nb:false,show:true,neo:true,dist:false,u:gcUcap(N.u+GC_GSIDE.u*g.length),view:gcNeoView(P.o,N)});
    if(N.u>GC_WIDE)F.why=[...r.why,{k:'neo'}]}
  // « Continuer quand même » sur une carte en étui (A4) : face marquée ; marge selon la photo, pas élargie d'office (A6, 21 déc.)
  if(P.etui)F.etui=true;
  F.white=r.auto.nb?null:gcWhitening(r.w,r.auto);   // recto aussi depuis le 13 déc. (étape 8) ; null : non vérifiable
  if(f==='b'&&F.nb){F.manual=true;F.show=true}
  if(GC.second===f&&!GC.first)GC.first=GC[f];   // 2ᵉ photo : la 1ʳᵉ mesure attend, les lignes de la 2ᵉ s'ajustent comme d'habitude
  GC[f]=F;GC.step=f+(F.neo?'n':'a');gcDraw();
}
function gcSave(force){
  const e=collection.find(x=>x.uid===GC.uid);if(!e)return;
  const g=gcCurrent();
  if(!g.b&&!force){GC.ask=true;gcDraw();document.querySelector('#gcBox .gc-err')?.scrollIntoView({block:'nearest'});return}
  e.gc=g;e.upd=Date.now();saveCollection();
  const uid=GC.uid;GC=null;closeModal();render();toast(t('gc_saved'));openEntry(uid);
}
// ligne aimantée (lot 11b, RETEX 2 B2) : position v de la ligne k (px) → passage le plus net à moins de GC_SNAP.r px, médiane de 41 profils
// en travers de la ligne ; v inchangée si aucun passage ne se détache (contraste min, et k fois celui des alentours). Jamais à moins de
// 0,8 mm du bord de la carte (comme gcFrameSide) : c'est la découpe, pas le cadre.
const GC_SNAP={r:7,min:30,k:1.5};
function gcSnap(w,k,v){
  const vert=gcVert(k),len=vert?w.w:w.h,span=vert?w.h:w.w,a=[0,0,0],b=[0,0,0],at=(p,j,o)=>vert?cgAt(w,p,j,o):cgAt(w,j,p,o),pts=[];
  for(let p=v-GC_SNAP.r;p<=v+GC_SNAP.r;p+=0.5){
    if(Math.min(p,len-p)<0.8*GC_K)continue;
    const d=[];for(let n=0;n<41;n++){const j=span*(0.2+0.6*n/40);d.push(cgDist(at(p-1,j,a),at(p+1,j,b))+cgDist(at(p-2,j,a),at(p+2,j,b)))}
    pts.push([p,cgMedian(d)/2]);
  }
  if(!pts.length)return v;
  const best=pts.reduce((x,y)=>y[1]>x[1]?y:x);
  if(best===pts[0]||best===pts[pts.length-1])return v;   // le plus net est plus loin : pas un bord d'ici
  return best[1]>=GC_SNAP.min&&best[1]>=GC_SNAP.k*cgMedian(pts.map(x=>x[1]))?best[0]:v;
}
// face validée : verso, résultat, ou moyenne avec la 1ʳᵉ photo
function gcNextFace(f){
  const F=GC[f];
  if(GC.second===f&&GC.first){const A=GC.first,m=gcCombine(A,F);gc2ndEnd();GC.err2=m?null:f;
    if(m){A.avg=m;if(F.sk)A.sk=true}GC.step='r';GC.err=null;gcDraw();return}
  if(f==='f'){F.show=true;GC.step=GC.b?'r':'b'}else GC.step='r';GC.err=null;gcDraw();
}
// éditeur : la carte redressée, 4 lignes déplaçables au doigt (loupe), aux boutons −/+ (1 pixel) ou au clavier (flèches, Maj = ×10)
function gcEditorBind(box,cv){
  const f=GC.step[0],F=GC[f],W=GC_W,H=GC_H;
  const src=document.createElement('canvas');src.width=W;src.height=H;src.getContext('2d').putImageData(new ImageData(F.w.d,W,H),0,0);
  // carte entière à l'écran avec les boutons dessous (petit téléphone : au plus 60 % de la hauteur)
  // largeur utile = cadre sans ses marges intérieures (retour du 6 déc. : image rétrécie par le style, ligne de droite inatteignable)
  const bs=getComputedStyle(box),inW=(box.clientWidth||320)-(parseFloat(bs.paddingLeft)||0)-(parseFloat(bs.paddingRight)||0);
  const cssW=Math.min(inW,Math.max(260,(window.innerHeight||700)*0.72)*W/H),cssH=cssW*H/W,dpr=Math.min(2,window.devicePixelRatio||1),sc=cssW/W;
  cv.style.width=cssW+'px';cv.style.height=cssH+'px';cv.width=Math.round(cssW*dpr);cv.height=Math.round(cssH*dpr);
  const x=cv.getContext('2d'),live=box.querySelector('#gcLive'),loupe=box.querySelector('#gcLoupe');
  const lim=k=>{const L=F.L,g=2;return k==='il'?[g,L.ir-g]:k==='ir'?[L.il+g,W-g]:k==='it'?[g,L.ib-g]:[L.it+g,H-g]};
  const set=(k,v)=>{const[a,b]=lim(k);F.L[k]=Math.max(a,Math.min(b,v));F.show=F.hand=true};
  const line=(c,k,v,len,on,w)=>{c.beginPath();if(gcVert(k)){c.moveTo(v,0);c.lineTo(v,len)}else{c.moveTo(0,v);c.lineTo(len,v)}
    c.strokeStyle='rgba(0,0,0,.6)';c.lineWidth=w+2;c.stroke();c.strokeStyle=on?'#2ee6c8':'#ff4fa3';c.lineWidth=w;c.stroke()};
  function paint(){
    x.setTransform(dpr,0,0,dpr,0,0);x.drawImage(src,0,0,cssW,cssH);
    for(const k of GC_LINES){const on=k===GC.sel;line(x,k,F.L[k]*sc,gcVert(k)?cssH:cssW,on,on?2.5:1.5)}
    if(F.show)live.innerHTML=gcLiveHtml(gcRatio(F.L),f);
  }
  function showLoupe(px,py){
    const Z=4,S=110,lx=loupe.getContext('2d');loupe.hidden=false;loupe.width=S*dpr;loupe.height=S*dpr;loupe.style.width=S+'px';loupe.style.height=S+'px';
    loupe.style.left=Math.max(0,Math.min(cssW-S,px*sc-S/2))+'px';loupe.style.top=Math.max(0,py*sc-S-28)+'px';
    lx.setTransform(dpr,0,0,dpr,0,0);lx.imageSmoothingEnabled=false;const r=S/(Z*sc);lx.fillStyle='#000';lx.fillRect(0,0,S,S);   // hors de la carte : noir, pas transparent
   
    lx.drawImage(src,px-r/2,py-r/2,r,r,0,0,S,S);
    const k=GC.sel;line(lx,k,(F.L[k]-(gcVert(k)?px:py)+r/2)*S/r,S,true,2);
  }
  // loupe au clavier ou aux boutons : centrée sur le milieu de la ligne choisie
  const loupeOn=()=>{const k=GC.sel;showLoupe(gcVert(k)?F.L[k]:W/2,gcVert(k)?H/2:F.L[k])};
  // position lue sur la taille réellement affichée
  const pos=ev=>{const r=cv.getBoundingClientRect(),k=W/(r.width||cssW);return[(ev.clientX-r.left)*k,(ev.clientY-r.top)*k]};
  // doigt près d'une ligne : elle est choisie ; ailleurs : la ligne choisie suit le doigt (déplacement relatif, le doigt ne la cache pas)
  let drag=null,d0=0,moved=false;
  cv.onpointerdown=ev=>{const[px,py]=pos(ev);let best=null,bd=22/sc;
    for(const k of GC_LINES){const d=Math.abs((gcVert(k)?px:py)-F.L[k]);if(d<bd){bd=d;best=k}}
    best=best||GC.sel;ev.preventDefault();GC.sel=best;drag=best;moved=false;d0=F.L[best]-(gcVert(best)?px:py);cv.setPointerCapture?.(ev.pointerId);selBtns();paint();loupeOn()};
  cv.onpointermove=ev=>{if(!drag)return;const[px,py]=pos(ev);moved=true;set(drag,(gcVert(drag)?px:py)+d0);paint();loupeOn()};
  // doigt levé : la ligne se colle au passage le plus net tout proche (les boutons −/+ et le clavier, eux, restent libres)
  cv.onpointerup=()=>{if(drag&&moved){set(drag,gcSnap(F.w,drag,F.L[drag]));paint()}drag=null;loupe.hidden=true};
  cv.onpointercancel=()=>{drag=null;loupe.hidden=true};
  cv.onkeydown=ev=>{const k=GC.sel,st=ev.shiftKey?10:1,d={ArrowLeft:-st,ArrowRight:st,ArrowUp:-st,ArrowDown:st}[ev.key];
    if(d==null||gcVert(k)!==(ev.key==='ArrowLeft'||ev.key==='ArrowRight'))return;ev.preventDefault();set(k,F.L[k]+d);paint()};
  cv.onblur=()=>{if(!drag)loupe.hidden=true};
  const selBtns=()=>box.querySelectorAll('[data-gcline]').forEach(b=>{const on=b.dataset.gcline===GC.sel;b.classList.toggle('on',on);b.setAttribute('aria-pressed',on)});
  box.querySelectorAll('[data-gcline]').forEach(b=>b.onclick=()=>{GC.sel=b.dataset.gcline;selBtns();paint();cv.focus({preventScroll:true})});
  box.querySelectorAll('[data-gcstep]').forEach(b=>b.onclick=()=>{set(GC.sel,F.L[GC.sel]+(+b.dataset.gcstep));paint();loupeOn()});
  box.querySelector('[data-gcreset]').onclick=()=>{F.L={...F.auto};F.hand=false;paint()};
  box.querySelector('[data-gcnext]').onclick=()=>gcNextFace(f);
  paint();
}
// vues agrandies des coins (12 × 12 mm) et des bords (milieu, 12 mm de long) ; zone de blanchiment entourée au verso
function gcZoomDraw(c,f,z){
  const F=GC?.[f];if(!F)return;
  const src=document.createElement('canvas');src.width=GC_W;src.height=GC_H;src.getContext('2d').putImageData(new ImageData(F.w.d,GC_W,GC_H),0,0);
  const s=12*GC_K,W=GC_W,H=GC_H;
  const r={tl:[0,0],tr:[W-s,0],bl:[0,H-s],br:[W-s,H-s],t:[(W-s)/2,0],b:[(W-s)/2,H-s],l:[0,(H-s)/2],r:[W-s,(H-s)/2]}[z];
  const x=c.getContext('2d');x.drawImage(src,r[0],r[1],s,s,0,0,c.width,c.height);
  if(F.white?.includes(z)){x.strokeStyle='#ff3b3b';x.lineWidth=3;x.beginPath();
    const cx=z.includes('l')?14:z.includes('r')?c.width-14:c.width/2,cy=z.includes('t')?14:z.includes('b')?c.height-14:c.height/2;
    x.arc(cx,cy,24,0,Math.PI*2);x.stroke();c.classList.add('hit')}
}
// juste après l'ajout d'une carte par scan (6 déc.) : proposition discrète, à la place du message « ajoutée » ; « Plus tard »
// GC_LATER fois de suite → plus proposée (le réglage la remet) ; « Ne plus proposer » → réglage coupé
const GC_LATER=3;
function gcAskAfterScan(uid,msg){
  const e=collection.find(x=>x.uid===uid);
  if(!e||e.grade?.co||e.status==='wish'||settings.gcAsk===false||(+LS.get('pf_gc_later',0)||0)>=GC_LATER)return false;
  document.querySelectorAll('.toast').forEach(x=>x.remove());
  const d=document.createElement('div');d.className='toast gc-ask';d.setAttribute('role','region');d.setAttribute('aria-label',t('gc_ask_t'));
  d.innerHTML=`<p class="gc-ask-t"><span>${esc(msg)}</span> <b>🔍 ${t('gc_ask_t')}</b></p><div class="gc-ask-b"><button type="button" class="btn primary btn-sm" data-gcyes>${
    t('gc_ask_yes')}</button><button type="button" class="btn btn-sm" data-gclater>${t('gc_ask_later')}</button><button type="button" class="linkbtn small" data-gcnever>${
    t('gc_ask_never')}</button></div>`;
  document.body.appendChild(d);
  const tm=setTimeout(()=>d.remove(),15000);   // sans réponse : rien n'est compté
  const done=()=>{clearTimeout(tm);d.remove()};
  d.querySelector('[data-gcyes]').onclick=()=>{done();LS.set('pf_gc_later',0);gcOpen(uid)};
  d.querySelector('[data-gclater]').onclick=()=>{done();const n=(+LS.get('pf_gc_later',0)||0)+1;LS.set('pf_gc_later',n);if(n>=GC_LATER)toast(t('gc_ask_paused'))};
  d.querySelector('[data-gcnever]').onclick=()=>{done();settings.gcAsk=false;saveSettings();toast(t('gc_ask_off'))};
  return true;
}
