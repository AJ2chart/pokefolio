'use strict';
/* ============ « Vérifier pour la gradation » : barèmes, statut, pastille, bloc de la fiche, proposition après un scan ============
   Sorti de js/gradation.js le 8 déc. 2026 (déplacement pur) : ces parties servent dès l'affichage de la Collection et de la fiche ;
   l'écran de mesure (js/gradation.js) est chargé à la demande, par gcGo. */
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
// « Candidate » : PSA 10 et CGC Gem Mint 10 compatibles au recto ET au verso (recto sans bordure : verso seul), aucun blanchiment
// signalé, liste entièrement cochée. Tout le reste : « À vérifier ». Appelé aussi par cleanEntry (données venues d'ailleurs).
function gcStatus(g){
  if(!g||!g.b||g.f?.sk||g.b.sk)return 'check';   // face mesurée de biais (6 déc.) : jamais « Candidate »
  const p=GRADE_CENTER.psa.grades[0],c=GRADE_CENTER.cgc.grades[0],fv=gcWorst(g.f),bv=gcWorst(g.b);
  const okF=fv==null?!!g.nb:gcFaceState(fv,p.f)==='ok'&&gcFaceState(fv,c.f)==='ok';
  const okB=gcFaceState(bv,p.b)==='ok'&&gcFaceState(bv,c.b)==='ok';
  const clean=!(g.edges?.b?.length),list=Array.isArray(g.chk)&&g.chk.length===GC_CHK.length&&g.chk.every(x=>x===true);
  return okF&&okB&&clean&&list?'cand':'check';
}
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
  return t('gc_sum',{g:r.g?`PSA ${r.g}`:t('gc_below',{g:`PSA ${S.grades[S.grades.length-1].g}`})})+(r.st==='lim'?` (${t('gc_lim')})`:'');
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
      esc(c.uid)}">🔍 ${t('gc_go')}</button>${many?'':`<p class="small muted gc-intro">${t('gc_intro')}</p>`}`}</div>`}).join('')}</div>`;
}
// juste après l'ajout d'une carte par scan (6 déc.) : proposition discrète, à la place du message « ajoutée » ; « Plus tard »
// GC_LATER fois de suite → plus proposée (le réglage la remet) ; « Ne plus proposer » → réglage coupé
// ouvre l'écran de mesure, chargé à la première ouverture (lazyScan, js/resultats.js)
const gcGo=uid=>lazyScan().then(()=>gcOpen(uid),lazyFail);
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
  d.querySelector('[data-gcyes]').onclick=()=>{done();LS.set('pf_gc_later',0);gcGo(uid)};
  d.querySelector('[data-gclater]').onclick=()=>{done();const n=(+LS.get('pf_gc_later',0)||0)+1;LS.set('pf_gc_later',n);if(n>=GC_LATER)toast(t('gc_ask_paused'))};
  d.querySelector('[data-gcnever]').onclick=()=>{done();settings.gcAsk=false;saveSettings();toast(t('gc_ask_off'))};
  return true;
}
