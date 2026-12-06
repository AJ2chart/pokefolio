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
    grades:[{g:'10',f:[50,50],b:55},{g:'9.5',f:[55,55],b:60},{g:'9',f:[55,55],b:70},{g:'8',f:[60,60],b:80},{g:'7',f:[65,65],b:90},
      {g:'6',f:[70,70],b:95}],
    elite:[{k:'bgs_gold',f:50,b:55},{k:'bgs_black',f:50,b:55}]},
};
const GC_U=1;                     // incertitude de la mesure, en points
const GC_K=12;                    // carte redressée : 12 pixels par millimètre (63 × 88 mm → 756 × 1056)
const GC_W=63*GC_K,GC_H=88*GC_K;
const GC_ZONES=['tl','tr','bl','br','t','r','b','l'];   // 4 coins puis 4 bords
const GC_CHK=['corners','edges','surface','crease'];

/* ---------- barème : état d'une face, note maximale, statut ---------- */
// % du côté le plus large de la face (le pire des deux sens), à partir des dixièmes enregistrés ({lr:552,tb:518} → 55.2)
const gcWorst=m=>m?Math.max(m.lr,m.tb)/10:null;
// face pour une règle [compatible, limite] (ou un seuil seul) : 'ok', 'lim' (zone « à … » du texte officiel, ou à moins de
// 1 point du seuil quand il n'y a qu'un chiffre), 'ko' ; 'na' : la société ne précise rien pour cette face
function gcFaceState(v,rule){
  if(rule==null)return 'na';
  const [a,b]=Array.isArray(rule)?rule:[rule,rule];
  return v<=a?'ok':v<=Math.max(b,a+GC_U)?'lim':'ko';
}
// note maximale permise par le centrage, par société affichée : {co, g (null = sous la plus basse), st 'ok'|'lim', by 'f'|'b'|'fb'|'', fna}
// Chaque note exige les deux faces : sans verso, pas de note (need:'b'). Recto non mesurable (sans bordure) : verso seul (fna).
function gcGrades(gc){
  const out=[],fv=gcWorst(gc?.f),bv=gcWorst(gc?.b);
  for(const co of ['psa','cgc','bgs']){
    const S=GRADE_CENTER[co];if(!S.ok)continue;
    if(bv==null||(fv==null&&!gc?.nb)){out.push({co,need:bv==null?'b':'f'});continue}
    const top=S.grades[0],sf0=fv==null?'na':gcFaceState(fv,top.f),sb0=gcFaceState(bv,top.b);
    const by=(sf0==='ko'||sf0==='lim'?'f':'')+(sb0==='ko'||sb0==='lim'?'b':'');
    let r={co,g:null,st:'ko',by,fna:fv==null};
    for(const gr of S.grades){
      const sf=fv==null?'na':gcFaceState(fv,gr.f),sb=gcFaceState(bv,gr.b);
      if(sf!=='ko'&&sb!=='ko'){r={co,g:gr.g,st:sf==='lim'||sb==='lim'?'lim':'ok',by,fna:fv==null};break}
    }
    out.push(r);
  }
  return out;
}
// cibles exigeantes (Pristine, Black Label…) : par face, 'yes' (atteint, à la précision de la mesure près), 'na' (non précisé)
// ou le nombre de points qui manquent
function gcElite(gc){
  const out=[],fv=gcWorst(gc?.f),bv=gcWorst(gc?.b);
  const one=(v,thr)=>thr==null?'na':v==null?'?':v<=thr+GC_U/2?'yes':Math.ceil(v-thr-GC_U/2);
  for(const co of ['cgc','bgs']){const S=GRADE_CENTER[co];if(!S.ok)continue;
    for(const el of S.elite)out.push({co,k:el.k,f:one(fv,el.f),b:one(bv,el.b)})}
  return out;
}
// « Candidate » : PSA 10 et CGC Gem Mint 10 compatibles au recto ET au verso (recto sans bordure : verso seul), aucun blanchiment
// signalé, liste entièrement cochée. Tout le reste : « À vérifier ». Appelé aussi par cleanEntry (données venues d'ailleurs).
function gcStatus(g){
  if(!g||!g.b)return 'check';
  const p=GRADE_CENTER.psa.grades[0],c=GRADE_CENTER.cgc.grades[0],fv=gcWorst(g.f),bv=gcWorst(g.b);
  const okF=fv==null?!!g.nb:gcFaceState(fv,p.f)==='ok'&&gcFaceState(fv,c.f)==='ok';
  const okB=gcFaceState(bv,p.b)==='ok'&&gcFaceState(bv,c.b)==='ok';
  const clean=!(g.edges?.b?.length),list=Array.isArray(g.chk)&&g.chk.length===GC_CHK.length&&g.chk.every(x=>x===true);
  return okF&&okB&&clean&&list?'cand':'check';
}
// marges (px de la carte redressée) → {lr, tb} en dixièmes du côté le plus large
function gcRatio(L){
  const l=L.il-L.ol,r=L.or-L.ir,tp=L.it-L.ot,bt=L.ob-L.ib;
  if(!(l>0&&r>0&&tp>0&&bt>0))return null;
  return{lr:Math.round(Math.max(l,r)/(l+r)*1000),tb:Math.round(Math.max(tp,bt)/(tp+bt)*1000)};
}
const gcPct=v=>{const a=Math.round(v)/10;return `${String(a).replace('.',settings.lang==='fr'?',':'.')}/${String(Math.round((100-a)*10)/10).replace('.',settings.lang==='fr'?',':'.')}`};

/* ---------- analyse d'image : détection des coins, homographie, redressement et qualité dans js/cardgeom.js (commun avec le scan) ---------- */
const GC_EDGE=0.02;   // contour à moins de 2 % du bord de la photo : étui qui la remplit, ou carte trop près du bord (point C1 du 3 déc.)
const GC_SHARP=0.11,GC_GLARE=0.012;   // réglés sur les images de tests/gradation_t.py : flou de 0,4 mm accepté (± 1 point tenu), 0,6 mm refusé
// cadre intérieur de chaque côté, en px depuis le bord de la carte redressée : couleur de la bordure (bande de 0,5 à 1 mm), puis
// premier passage net vers une autre couleur sur 41 lignes, au dixième de pixel ; médiane. null = pas de bordure unie de ce côté.
function gcFrameSide(w,side){
  const horiz=side==='l'||side==='r',len=horiz?w.w:w.h,span=horiz?w.h:w.w,far=side==='r'||side==='b',px=[0,0,0];
  const at=(i,j)=>{const a=far?len-i:i;return horiz?cgAt(w,a,j,px):cgAt(w,j,a,px)};
  const b0=0.5*GC_K,b1=1.0*GC_K,max=Math.round(18*GC_K),pos=[],band=[[],[],[]];
  for(let k=0;k<41;k++){
    const j=span*(0.2+0.6*k/40),bc=[0,0,0];let nb=0;
    for(let i=b0;i<=b1;i+=0.5){const c=at(i,j);bc[0]+=c[0];bc[1]+=c[1];bc[2]+=c[2];nb++}
    for(let c=0;c<3;c++){bc[c]/=nb;band[c].push(bc[c])}
    const d=new Float32Array(max);for(let i=0;i<max;i++)d[i]=cgDist(at(i+0.5,j),bc);
    const sm=d.map((v,i)=>i&&i<max-1?(d[i-1]+2*v+d[i+1])/4:v);
    let nz=0,nn=0;for(let i=Math.floor(b0);i<=b1;i++){nz+=sm[i];nn++}
    const tau=Math.min(70,Math.max(35,3*nz/nn+25));   // seuil : au-dessus du grain de la bordure elle-même
    for(let i=Math.ceil(b1);i<max-1;i++)if(sm[i]>=tau&&sm[i+1]>=tau){const f=(tau-sm[i-1])/Math.max(1e-6,sm[i]-sm[i-1]);pos.push(i-1+Math.max(0,Math.min(1,f))+0.5);break}
  }
  const sd=band.map(a=>{const m=a.reduce((x,y)=>x+y,0)/a.length;return Math.sqrt(a.reduce((x,y)=>x+(y-m)**2,0)/a.length)});
  if(pos.length<25||Math.max(...sd)>22)return null;
  pos.sort((a,b)=>a-b);const med=pos[pos.length>>1],iqr=pos[Math.floor(pos.length*0.75)]-pos[Math.floor(pos.length*0.25)];
  if(med<0.8*GC_K||iqr>1.2*GC_K)return null;
  return{p:med,bc:band.map(cgMedian)};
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
// photo → {err} ou {w (carte redressée), auto (lignes), q (qualité)} ; err : 'cut' (carte coupée ou introuvable), 'small', 'blur', 'glare',
// 'etui' (carte dans un étui : mesure incertaine), 'recule' (contour au bord de la photo, sans carte entière à l'intérieur)
// Principe (3 déc.) : mieux vaut aucune mesure qu'une mesure fausse.
function gcAnalyze(o){
  let f=cgFindCard(o),d=null;
  // fond en bois ou à motifs (retour du 3 déc. : « Carte coupée ou introuvable ») : la tache de couleur touche le bord de la photo ; la
  // détection par les bords du scan prend alors le relais, précisée sur la photo entière. Carte dans un étui transparent : le plastique
  // et la pochette faussent les bordures (la tache englobait l'étui : centrage faux, sans alerte) ; on demande de sortir la carte
  // (seulement pour l'étui sur fond coloré : la règle de l'étui clair se trompe parfois sur un verso bleu sur fond sombre)
  if(f.err!=='small'){d=cgDetect(o,{max:560,blob:false});if(d.corners&&!d.why){if(d.etui==='colore')return{err:'etui'};
    if(f.err==='cut')f={corners:cgRefineEdges(o,d.corners)||d.corners}}else d=null}
  // étui au rebord clair (C2) : signature sûre (double contour, bande claire étroite), pas l'ancienne règle « clair » qui se trompe
  // parfois sur un verso bleu posé sur un fond sombre
  if(f.corners&&cgRim(o,f.corners))return{err:'etui'};
  // contour qui touche ou frôle le bord de la photo (C1) : ce n'est pas la carte ; une carte entière à l'intérieur (proportions 63/88)
  // → elle est dans un étui ; sinon → reculer
  const near=C=>!!C&&C.some(([x,y])=>Math.min(x,y,o.w-x,o.h-y)<Math.min(o.w,o.h)*GC_EDGE);
  const outer=near(d?.corners)?d.corners:near(f.corners)?f.corners:null;
  if(outer)return{err:gcInner(d,outer,near)?'etui':'recule'};
  if(f.err)return{err:f.err};
  const w=cgWarp(o,f.corners,GC_W,GC_H);if(!w)return{err:'cut'};
  const q=cgQuality(w,GC_K);
  if(q.glare>GC_GLARE)return{err:'glare',q};
  if(q.sharp<GC_SHARP)return{err:'blur',q};
  return{w,q,auto:gcAutoLines(w),corners:f.corners};
}

// une carte entière à l'intérieur du contour : proportions 63/88 à 2 % près, loin du bord de la photo
function gcInner(d,outer,near){
  if(!d?.cands)return false;const A=cgArea(outer);
  return d.cands.some(c=>{const Q=c.Q.map(([x,y])=>[x*d.G.s,y*d.G.s]),a=cgArea(Q)/A;
    return a>0.5&&a<0.95&&!near(Q)&&Q.every(p=>cgInside(p,outer))&&Math.abs(cgRatioOf(Q)-63/88)<0.02})}

/* ---------- parcours dans l'app ---------- */
let GC=null;   // vérification en cours : photos redressées en mémoire seulement le temps de la fenêtre (oubliées à la fermeture)
const GC_LINES=['ol','il','ir','or','ot','it','ib','ob'];   // x : ol il ir or ; y : ot it ib ob
const gcVert=k=>k==='ol'||k==='il'||k==='ir'||k==='or';
// pastille d'un exemplaire vérifié (Collection, fiche) : aucune somme, visible aussi en Mode Safe
// le statut est toujours recalculé (barème du code, pas celui d'une ancienne version ou d'un fichier)
const gcSt=e=>e?.gc&&!e.grade?.co&&e.status!=='wish'?gcStatus(e.gc):null;
function gcBadge(g,withText){
  if(!g)return '';
  const st=gcStatus(g),lab=t('gc_st_'+st);
  return withText?`<span class="gcpill ${st}">${st==='cand'?'★':'?'} ${t('gc_badge_'+st)}</span>`
    :`<span class="gcbadge ${st}" role="img" aria-label="${esc(lab)}" title="${esc(lab)}">${st==='cand'?'★':'?'}</span>`;
}
// bloc replié dans l'éditeur d'un exemplaire (près de la gradation) ; rien pour une carte déjà gradée
function gcFicheBlock(c){
  if(!c||c.grade?.co||c.status==='wish')return '';
  const g=c.gc,fv=gcWorst(g?.f),bv=gcWorst(g?.b);
  return `<details class="full extra gc-fold"><summary>🔍 ${t('gc_title')}</summary><div class="gc-fold-in">${g?`<p class="small" style="margin:0">${
      gcBadge(g,true)} <span class="muted">${t('gc_checked_on',{d:fmtDate(g.d)})}</span></p><p class="small muted" style="margin:0">${
      t('gc_face_f')} : ${fv!=null?gcPct(fv*10):g.nb?t('gc_nb_short'):t('gc_not_measured')} · ${t('gc_face_b')} : ${bv!=null?gcPct(bv*10):t('gc_not_measured')}</p>`
    :`<p class="small muted" style="margin:0">${t('gc_intro')}</p>`}<button type="button" class="btn" data-gcgo="${esc(c.uid)}">🔍 ${
      t(g?'gc_redo':'gc_go')}</button></div></details>`;
}
function gcOpen(uid){
  const e=collection.find(x=>x.uid===uid);if(!e||e.grade?.co||e.status==='wish')return;
  GC={uid,step:'f',f:null,b:null,err:null,busy:false,ask:false,chk:GC_CHK.map((_,i)=>e.gc?.chk?.[i]===true),sel:'il'};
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
  if(s==='f'||s==='b')box.innerHTML=head+gcPhotoStep(s);
  else if(s==='fa'||s==='ba')box.innerHTML=head+gcAdjustStep(s[0]);
  else box.innerHTML=head+gcResult();
  if(GC.shown!==s){GC.shown=s;const ov=document.getElementById('ov');if(ov)ov.scrollTop=0}   // nouvelle étape : affichée depuis le haut
  gcBind(box);
}
function gcPhotoStep(f){
  const err=GC.err;
  // caméra guidée du scan, dans cette fenêtre : contour en direct, conseils, photo automatique quand la carte est stable et nette
  if(GC.cam)return `<div id="gcCam" class="gc-cam"></div>`;
  return `${err?`<div class="gc-err" role="alert"><b>⚠ ${t('gc_err_'+err)}</b></div>`:''}
    <p class="small">${t(f==='f'?'gc_tips_f':'gc_tips_b')}</p>${scanTipsHtml()}
    <p class="small muted gc-priv">🔒 ${t('gc_private')}</p>
    ${GC.busy?`<p class="gc-busy" role="status"><span class="spin"></span> ${t('gc_busy')}</p>`:`<input type="file" accept="image/*" capture="environment" id="gcFile" hidden><input type="file" accept="image/*" id="gcGal" hidden>
    <div class="gc-btns"><button type="button" class="btn primary" data-gcphoto>📷 ${t(err?'gc_retake':f==='f'?'gc_photo_f':'gc_photo_b')}</button>${''
      /* photo déjà prise (galerie) : même analyse que l'appareil photo */}<button type="button" class="btn" data-gcgal>🖼️ ${t('scan_live_import')}</button>${
      f==='b'?`<button type="button" class="linkbtn" data-gcskip>${t('gc_skip_b')}</button>`:''}</div>`}`;
}
function gcAdjustStep(f){
  const F=GC[f],m=F.show?gcRatio(F.L):null;
  const nbMsg=F.nb&&(f==='b'||!F.manual)?`<div class="gc-err gc-nb" role="status"><b>${t(f==='f'?'gc_nb_f':'gc_nb_b')}</b></div>`:'';
  if(f==='f'&&F.nb&&!F.manual)return `${nbMsg}<div class="gc-btns"><button type="button" class="btn primary" data-gcnbskip>${t('gc_nb_skip')}</button>${''
    }<button type="button" class="btn" data-gcmanual>${t('gc_manual')}</button></div>`;
  return `${nbMsg}<p class="small"><b>${t('gc_adjust')}</b> — ${t('gc_adjust_d')}</p>
    <div class="gc-ed"><canvas class="gc-cv" id="gcCv" tabindex="0" role="img" aria-label="${esc(t('gc_canvas'))}"></canvas><canvas class="gc-loupe" id="gcLoupe" hidden></canvas></div>
    <div class="gc-lines" role="group" aria-label="${esc(t('gc_lines'))}">${GC_LINES.map(k=>`<button type="button" class="chip ${GC.sel===k?'on':''}" data-gcline="${k}" aria-pressed="${
      GC.sel===k}">${t('gc_line_'+k)}</button>`).join('')}</div>
    <p class="gc-live" id="gcLive" aria-live="polite">${gcLiveText(m)}</p>
    <div class="gc-btns"><button type="button" class="btn" data-gcreset>${t('gc_reset')}</button><button type="button" class="btn primary" data-gcnext>${t('gc_next')}</button></div>`;
}
const gcLiveText=m=>m?`${t('gc_lr')} ${gcPct(m.lr)} · ${t('gc_tb')} ${gcPct(m.tb)}`:'—';
// la mesure enregistrable de l'état en cours
function gcCurrent(){
  const f=GC.f,b=GC.b;
  const g={d:today(),f:f&&(!f.nb||f.manual)?gcRatio(f.L):null,b:b?gcRatio(b.L):null,edges:{b:b?b.white:[]},chk:GC.chk.slice(),nb:!!f?.nb};
  g.st=gcStatus(g);return g;
}
function gcResult(){
  const g=gcCurrent(),fv=gcWorst(g.f),bv=gcWorst(g.b),P=GRADE_CENTER.psa.grades[0];
  const face=(k,m,v,extra)=>{const st=v==null?'na':gcFaceState(v,k==='f'?P.f:P.b);
    return `<div class="gc-face"><div class="gc-fh"><b>${t('gc_face_'+k)}</b><span>${m?`${t('gc_lr')} ${gcPct(m.lr)} · ${t('gc_tb')} ${gcPct(m.tb)}`:extra}</span></div>${
      v!=null?`<div class="gc-bar ${st}" role="img" aria-label="${esc(t('gc_face_'+k)+' '+gcPct(v*10))}"><i style="width:${Math.max(4,Math.min(100,(v-50)*2))}%"></i><b class="gc-mark" style="left:${
      ((k==='f'?P.f[0]:P.b)-50)*2}%" title="PSA 10"></b></div>`:''}</div>`};
  const grades=gcGrades(g).map(r=>{const S=GRADE_CENTER[r.co];
    if(r.need)return `<li class="gc-g"><span class="gc-co">${S.name}</span><span class="muted">${t(r.need==='b'?'gc_need_b':'gc_need_f')}</span></li>`;
    const lbl=r.g?`${S.name} ${r.g}`:t('gc_below',{g:`${S.name} ${S.grades[S.grades.length-1].g}`});
    const why=[r.st==='lim'?t('gc_lim'):'',r.by?t('gc_by_'+r.by):'',r.fna?t('gc_fna'):'',S.sub?t('gc_bgs_sub'):''].filter(Boolean).join(' · ');
    return `<li class="gc-g ${r.st}"><span class="gc-co">${S.name}</span><b class="gc-gr">${esc(lbl)}</b>${why?`<span class="small gc-why">${why}</span>`:''}</li>`}).join('');
  const elite=gcElite(g).map(x=>{const one=v=>v==='yes'?`<span class="gc-ok">${t('gc_yes')}</span>`:v==='na'?`<span class="muted">${t('gc_na')}</span>`:v==='?'?`<span class="muted">${
      t('gc_unk')}</span>`:`<span class="gc-ko">${t('gc_miss',{n:v})}</span>`;
    return `<li><b>${t('gc_'+x.k)}</b>${t('gc_'+x.k+'_n')!=='gc_'+x.k+'_n'?`<span class="small muted"> · ${t('gc_'+x.k+'_n')}</span>`:''}<div class="small">${
      t('gc_face_f')} : ${one(x.f)} · ${t('gc_face_b')} : ${one(x.b)}</div></li>`}).join('');
  const wz=g.edges.b;
  const white=!GC.b?`<p class="small muted">${t('gc_white_na')}</p>`:wz.length?`<p class="small gc-ko" role="status">⚠ ${t('gc_white_ko',{z:wz.map(z=>t('gc_z_'+z)).join(', ')})}</p>`
    :`<p class="small gc-ok">✓ ${t('gc_white_ok')}</p>`;
  const views=k=>GC[k]?`<div class="gc-zh">${t('gc_face_'+k)}</div><div class="gc-zoom">${GC_ZONES.map(z=>`<canvas class="gc-z" data-gcz="${k}${z}" width="96" height="96" role="img" aria-label="${
      esc(t('gc_face_'+k)+' · '+t('gc_z_'+z))}"></canvas>`).join('')}</div>`:'';
  return `${GC.ask?`<div class="gc-err" role="alert"><b>${t('gc_noback_q')}</b><div class="gc-btns"><button type="button" class="btn primary" data-gcgob>📷 ${
      t('gc_photo_b')}</button><button type="button" class="btn" data-gcforce>${t('gc_save_anyway')}</button></div></div>`:''}
    ${face('f',g.f,fv,g.nb?t('gc_nb_short'):t('gc_not_measured'))}${face('b',g.b,bv,t('gc_not_measured'))}
    ${!g.b?`<p class="small gc-warn">${t('gc_remind_b')} — <button type="button" class="linkbtn" data-gcgob>📷 ${t('gc_photo_b')}</button></p>`:''}
    <h3 class="gc-sh">${t('gc_max')}</h3><ul class="gc-grades">${grades}</ul>
    <p class="small muted">${t('gc_approx')}</p>
    <details class="gc-elite"><summary>${t('gc_elite')}</summary><ul>${elite}</ul></details>
    <h3 class="gc-sh">${t('gc_edges')}</h3><p class="small muted">${t('gc_edges_d')}</p>${views('f')}${views('b')}${white}
    <h3 class="gc-sh">${t('gc_chk')}</h3><div class="gc-chk">${GC_CHK.map((k,i)=>`<label class="gc-ck"><input type="checkbox" data-gcchk="${i}" ${
      GC.chk[i]?'checked':''}> ${t('gc_chk_'+k)}</label>`).join('')}</div>
    <p class="small muted">${t('gc_source',{d:fmtDate(GRADE_CENTER.d)})}</p>
    <div class="gc-btns gc-save"><button type="button" class="btn primary" data-gcsave>${t('gc_save')}</button></div>`;
}
function gcBind(box){
  const q=s=>box.querySelector(s);
  const inp=q('#gcFile'),ph=q('[data-gcphoto]');
  // sans caméra utilisable par la page (vieux navigateur) : l'appareil photo du téléphone, comme avant
  if(ph&&inp){ph.onclick=()=>{if(!navigator.mediaDevices?.getUserMedia)return inp.click();GC.cam=true;GC.err=null;gcDraw()};
    inp.onchange=()=>{const f=inp.files?.[0];if(f)gcPhoto(GC.step,f)}}
  const cam=q('#gcCam');
  if(cam&&!cam.firstChild){const step=GC.step;scanLive(null,src=>{if(!GC)return;GC.cam=false;gcPhoto(step,null,src.pixels)},{host:cam,game:'pk',mode:'gradation',max:2000,
    anyGlare:true,title:step==='f'?'gc_photo_f':'gc_photo_b',onImport:()=>{GC.cam=false;gcDraw();document.getElementById('gcGal')?.click()},onCancel:()=>{GC.cam=false;gcDraw()}})}
  const gal=q('#gcGal'),gb=q('[data-gcgal]');
  if(gb&&gal){gb.onclick=()=>gal.click();gal.onchange=()=>{const f=gal.files?.[0];if(f)gcPhoto(GC.step,f)}}
  const sk=q('[data-gcskip]');if(sk)sk.onclick=()=>{GC.err=null;GC.step='r';gcDraw()};
  const ns=q('[data-gcnbskip]');if(ns)ns.onclick=()=>{GC.step='b';gcDraw()};
  const mn=q('[data-gcmanual]');if(mn)mn.onclick=()=>{GC.f.manual=true;GC.f.show=true;gcDraw()};
  box.querySelectorAll('[data-gcgob]').forEach(b=>b.onclick=()=>{GC.ask=false;GC.err=null;GC.step='b';gcDraw()});
  const fo=q('[data-gcforce]');if(fo)fo.onclick=()=>gcSave(true);
  const sv=q('[data-gcsave]');if(sv)sv.onclick=()=>gcSave(false);
  box.querySelectorAll('[data-gcchk]').forEach(c=>c.onchange=()=>{GC.chk[+c.dataset.gcchk]=c.checked});
  const cv=q('#gcCv');if(cv)gcEditorBind(box,cv);
  box.querySelectorAll('[data-gcz]').forEach(c=>gcZoomDraw(c,c.dataset.gcz[0],c.dataset.gcz.slice(1)));
}
async function gcPhoto(step,file,px){   // file : photo choisie ; px : photo de la caméra guidée (déjà en pixels)
  GC.busy=true;GC.err=null;gcDraw();
  await new Promise(r=>setTimeout(r,40));   // le message « Mesure en cours » s'affiche avant le calcul
  let r;
  try{if(px)r=gcAnalyze(px);else{const url=URL.createObjectURL(file);
    try{const img=await new Promise((ok,ko)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=ko;i.src=url});r=gcAnalyze(cgPixels(img))}finally{URL.revokeObjectURL(url)}}}
  catch(_){r={err:/hei[cf]/i.test((file&&file.type||'')+' '+(file&&file.name||''))?'heic':'read'}}   // HEIC que ce navigateur ne lit pas : le dire
  if(!GC)return;
  GC.busy=false;
  if(r.err){GC.err=r.err;gcDraw();return}
  const F={w:r.w,auto:r.auto.L,L:{...r.auto.L},nb:r.auto.nb,manual:false,show:!r.auto.nb};
  if(step==='b'){F.white=r.auto.nb?[]:gcWhitening(r.w,r.auto);if(F.nb){F.manual=true;F.show=true}}
  GC[step]=F;GC.step=step+'a';gcDraw();
}
function gcSave(force){
  const e=collection.find(x=>x.uid===GC.uid);if(!e)return;
  const g=gcCurrent();
  if(!g.b&&!force){GC.ask=true;gcDraw();document.querySelector('#gcBox .gc-err')?.scrollIntoView({block:'nearest'});return}
  e.gc=g;e.upd=Date.now();saveCollection();
  const uid=GC.uid;GC=null;closeModal();render();toast(t('gc_saved'));openEntry(uid);
}
// éditeur : la carte redressée, 8 lignes déplaçables au doigt (loupe) ou au clavier (flèches, Maj = ×10)
function gcEditorBind(box,cv){
  const f=GC.step[0],F=GC[f],W=GC_W,H=GC_H;
  const src=document.createElement('canvas');src.width=W;src.height=H;src.getContext('2d').putImageData(new ImageData(F.w.d,W,H),0,0);
  const cssW=Math.min(box.clientWidth||320,360),cssH=cssW*H/W,dpr=Math.min(2,window.devicePixelRatio||1),sc=cssW/W;
  cv.style.width=cssW+'px';cv.style.height=cssH+'px';cv.width=Math.round(cssW*dpr);cv.height=Math.round(cssH*dpr);
  const x=cv.getContext('2d'),live=box.querySelector('#gcLive'),loupe=box.querySelector('#gcLoupe');
  const lim=k=>{const L=F.L,g=2;return k==='ol'?[0,L.il-g]:k==='il'?[L.ol+g,L.ir-g]:k==='ir'?[L.il+g,L.or-g]:k==='or'?[L.ir+g,W]:
    k==='ot'?[0,L.it-g]:k==='it'?[L.ot+g,L.ib-g]:k==='ib'?[L.it+g,L.ob-g]:[L.ib+g,H]};
  const set=(k,v)=>{const[a,b]=lim(k);F.L[k]=Math.max(a,Math.min(b,v));F.show=true};
  function paint(){
    x.setTransform(dpr,0,0,dpr,0,0);x.drawImage(src,0,0,cssW,cssH);
    for(const k of GC_LINES){const v=F.L[k]*sc,on=k===GC.sel;x.save();x.strokeStyle=k[0]==='o'?'#ff4fa3':'#2ee6c8';x.lineWidth=on?2.5:1.5;
      if(k[0]==='o')x.setLineDash([5,4]);x.beginPath();if(gcVert(k)){x.moveTo(v,0);x.lineTo(v,cssH)}else{x.moveTo(0,v);x.lineTo(cssW,v)}x.stroke();x.restore()}
    if(F.show)live.textContent=gcLiveText(gcRatio(F.L));
  }
  function showLoupe(px,py){
    const Z=4,S=110,lx=loupe.getContext('2d');loupe.hidden=false;loupe.width=S*dpr;loupe.height=S*dpr;loupe.style.width=S+'px';loupe.style.height=S+'px';
    loupe.style.left=Math.max(0,Math.min(cssW-S,px*sc-S/2))+'px';loupe.style.top=Math.max(0,py*sc-S-28)+'px';
    lx.setTransform(dpr,0,0,dpr,0,0);lx.imageSmoothingEnabled=false;const r=S/(Z*sc);
    lx.drawImage(src,px-r/2,py-r/2,r,r,0,0,S,S);
    const k=GC.sel,v=(F.L[k]-(gcVert(k)?px:py)+r/2)*S/r;lx.strokeStyle=k[0]==='o'?'#ff4fa3':'#2ee6c8';lx.lineWidth=2;lx.beginPath();
    if(gcVert(k)){lx.moveTo(v,0);lx.lineTo(v,S)}else{lx.moveTo(0,v);lx.lineTo(S,v)}lx.stroke();
  }
  const pos=ev=>{const r=cv.getBoundingClientRect();return[(ev.clientX-r.left)/sc,(ev.clientY-r.top)/sc]};
  let drag=null;
  cv.onpointerdown=ev=>{const[px,py]=pos(ev);let best=null,bd=22/sc;
    for(const k of GC_LINES){const d=Math.abs((gcVert(k)?px:py)-F.L[k]);if(d<bd){bd=d;best=k}}
    if(!best)return;ev.preventDefault();GC.sel=best;drag=best;cv.setPointerCapture?.(ev.pointerId);selBtns();paint();showLoupe(px,py)};
  cv.onpointermove=ev=>{if(!drag)return;const[px,py]=pos(ev);set(drag,gcVert(drag)?px:py);paint();showLoupe(px,py)};
  cv.onpointerup=cv.onpointercancel=()=>{drag=null;loupe.hidden=true};
  cv.onkeydown=ev=>{const k=GC.sel,st=ev.shiftKey?10:1,d={ArrowLeft:-st,ArrowRight:st,ArrowUp:-st,ArrowDown:st}[ev.key];
    if(d==null||gcVert(k)!==(ev.key==='ArrowLeft'||ev.key==='ArrowRight'))return;ev.preventDefault();set(k,F.L[k]+d);paint()};
  const selBtns=()=>box.querySelectorAll('[data-gcline]').forEach(b=>{const on=b.dataset.gcline===GC.sel;b.classList.toggle('on',on);b.setAttribute('aria-pressed',on)});
  box.querySelectorAll('[data-gcline]').forEach(b=>b.onclick=()=>{GC.sel=b.dataset.gcline;selBtns();paint();cv.focus({preventScroll:true})});
  box.querySelector('[data-gcreset]').onclick=()=>{F.L={...F.auto};paint()};
  box.querySelector('[data-gcnext]').onclick=()=>{if(f==='f'){F.show=true;GC.step=GC.b?'r':'b'}else GC.step='r';GC.err=null;gcDraw()};
  paint();
}
// vues agrandies des coins (12 × 12 mm) et des bords (milieu, 12 mm de long) ; zone de blanchiment entourée au verso
function gcZoomDraw(c,f,z){
  const F=GC?.[f];if(!F)return;
  const src=document.createElement('canvas');src.width=GC_W;src.height=GC_H;src.getContext('2d').putImageData(new ImageData(F.w.d,GC_W,GC_H),0,0);
  const s=12*GC_K,W=GC_W,H=GC_H;
  const r={tl:[0,0],tr:[W-s,0],bl:[0,H-s],br:[W-s,H-s],t:[(W-s)/2,0],b:[(W-s)/2,H-s],l:[0,(H-s)/2],r:[W-s,(H-s)/2]}[z];
  const x=c.getContext('2d');x.drawImage(src,r[0],r[1],s,s,0,0,c.width,c.height);
  if(f==='b'&&F.white?.includes(z)){x.strokeStyle='#ff3b3b';x.lineWidth=3;x.beginPath();
    const cx=z.includes('l')?14:z.includes('r')?c.width-14:c.width/2,cy=z.includes('t')?14:z.includes('b')?c.height-14:c.height/2;
    x.arc(cx,cy,24,0,Math.PI*2);x.stroke();c.classList.add('hit')}
}
