'use strict';
/* ============ Labo : choix de la carte, recherche et résultat depuis une ligne du labo (lots 10a et 10b) ============
   Le calcul est celui de l'app (js/trouver.js, js/bord.js, chargés par labo/labo.js) : aucune copie ici. */

const LE_NOM={l:'gauche',r:'droite',t:'haut',b:'bas'};
const LF_API='https://api.tcgdex.net/v2/fr/cards',LF_DOS={id:'dos-pokemon',name:'Dos Pokémon',url:'icons/dos-pokemon.webp'};
// carte sans image sur TCGdex (promos MEP…) : image de secours de l'app, même règle que scrydexId (js/interface.js) sans ses exceptions
function lfScrydex(id){
  const m=/^(.+)-([^-]+)$/.exec(id);if(!m||/^30th/.test(m[1]))return null;
  const x=/^([a-z]+)0*(\d+)(\.5)?([a-z]*)$/i.exec(m[1]),s=x?x[1]+x[2]+(x[3]?(x[1]==='sm'?'5':'pt5'):'')+x[4]:m[1];
  return `https://images.scrydex.com/pokemon/${encodeURIComponent(s+'-'+(/^\d+$/.test(m[2])?+m[2]:m[2]))}`;
}
const LF_ERR={points:'photo trop floue ou unie',forme:'carte introuvable sur la photo',autre:'ce n\'est pas cette carte (ou photo trop mauvaise)',inconnue:'carte non reconnue : cherche-la à la main'};

// carte de TCGdex → de quoi l'afficher et la chercher ; sid : identifiant Scrydex quand il ne se déduit pas (labo/empreintes.json)
function lfCard(c,sid){
  const u=c.image||(sid?'https://images.scrydex.com/pokemon/'+encodeURIComponent(sid):lfScrydex(c.id));
  return{id:c.id,name:c.name,low:u&&u+(c.image?'/low.webp':'/medium'),url:u&&u+(c.image?'/high.webp':'/large')};
}
// « dracolosse 290 » → nom + numéro
async function lfSearch(q){
  const m=/^(.*?)(?:\s+0*(\d+))?$/.exec(q.trim()),r=await fetch(LF_API+'?name='+encodeURIComponent(m[1]));
  if(!r.ok)throw new Error('recherche impossible ('+r.status+')');
  return(await r.json()).filter(c=>!m[2]||String(c.localId).replace(/^0+/,'')===m[2]).reverse().map(c=>lfCard(c));
}
async function lfRun(i,card){
  const R=LB.rows[i];
  try{
    await lfLoad();const p=await lbPixels(R.file);if(p.err)throw new Error('photo illisible');
    const ref=await lfRefFrom(card.url);
    try{R.find={card:{id:card.id,name:card.name},...lfFind(p.o,ref)};if(!R.find.err)R.find.bord=lfEdges(p.o,R.find.H,ref.bord)}
    finally{lfFree(ref)}
  }catch(e){R.find={card:{id:card.id,name:card.name},err:'panne',msg:typeof e==='number'?'erreur OpenCV':e.message}}
  if(LB.rows[i]===R){lbRow(i);lbSum()}
}
const lfText=F=>F.err?`<b class="gc-ko">${esc(F.msg||LF_ERR[F.err])}</b>`:`<b class="lb-fok">trouvée</b>`;
const lfHtml=R=>R.find?`<p class="small lb-ref">🎯 ${R.find.card?`${esc(R.find.card.name)} <span class="muted">(${esc(R.find.card.id)})</span> : `:''}${lfText(R.find)}${
  R.find.ms!=null?` <span class="muted">· ${R.find.ms} ms · ${R.find.n2||0} points · ressemblance ${R.find.like??'—'}</span>`:''}</p>${lqHtml(R)}${lfBordHtml(R.find.bord)}`:'';
// centrage mesuré sur le vrai bord ; un bord non visible : aucun chiffre dans ce sens, et lequel
function lfBordHtml(b){
  if(!b)return'';const pm=k=>b[k]==null?'':` <span class="gc-pm">${gcPm(b.u[k])}</span>`,no=LE_S.filter(k=>!b.cotes[k].vu).map(k=>LE_NOM[k]),nf=LE_S.some(k=>b.cotes[k].vu&&b.cotes[k].w==null);
  return `<p class="small lb-ref">📐 Vrai bord : G/D <b>${lbPct(b.lr)}</b>${pm('lr')} · H/B <b>${lbPct(b.tb)}</b>${pm('tb')} <span class="muted">(essai · ${b.ms} ms)</span>${
    no.length?`<br><b class="gc-ko">Bord non visible : ${no.join(', ')}</b> <span class="muted">(à placer à la main, aucun chiffre)</span>`:''}${
    nf?'<br><span class="muted">Pas de cadre imprimé sur cette carte : centrage non mesurable</span>':''}</p>`;
}

function lfPick(i){
  const R=LB.rows[i],ed=document.getElementById('lbEd'),box=document.getElementById('lbEdBox');
  ed.hidden=false;document.body.classList.add('lb-noscroll');
  box.innerHTML=`<div class="lb-edh"><b>${esc(R.name)}</b><button type="button" class="linkbtn" data-lbcancel>Fermer</button></div>
    <form class="lf-form"><input type="search" class="lf-q" aria-label="Nom de la carte" placeholder="Nom, et numéro si besoin : Dracolosse 290" autocomplete="off">
    <button type="submit" class="btn primary">Chercher</button></form>
    <button type="button" class="btn" data-lfdos>Dos Pokémon (verso)</button><p class="small" role="status" data-lfst></p><div class="lf-res"></div>`;
  const st=box.querySelector('[data-lfst]'),res=box.querySelector('.lf-res'),inp=box.querySelector('.lf-q');
  const close=()=>{ed.hidden=true;box.innerHTML='';document.body.classList.remove('lb-noscroll')};
  let busy=false;
  const go=async card=>{if(busy)return;busy=true;st.textContent=LF_CV?'Recherche…':'Chargement d\'OpenCV (environ 4 Mo, une seule fois)…';
    await new Promise(r=>setTimeout(r,30));await lfRun(i,card);close()};
  box.querySelector('[data-lbcancel]').onclick=()=>{if(!busy)close()};
  box.querySelector('[data-lfdos]').onclick=()=>go(LF_DOS);
  box.querySelector('form').onsubmit=async e=>{
    e.preventDefault();if(busy||!inp.value.trim())return;inp.blur();st.textContent='Recherche des cartes…';res.innerHTML='';
    let L;try{L=await lfSearch(inp.value)}catch(x){st.textContent=x.message;return}
    const ok=L.filter(c=>c.url),no=L.length-ok.length;
    st.textContent=`${ok.length} carte${ok.length>1?'s':''} avec image officielle${no?`, ${no} sans image (non utilisable${no>1?'s':''})`:''}${ok.length>60?' : 60 affichées, ajoute le numéro':''}`;
    ok.slice(0,60).forEach(c=>{const b=document.createElement('button');b.type='button';b.className='lf-card';b.dataset.lfcard=c.id;
      b.innerHTML=`<img loading="lazy" alt="" src="${esc(c.low)}"><span class="small">${esc(c.name)}<br>${esc(c.id)}</span>`;
      b.onclick=()=>go(c);res.appendChild(b)});
  };
  inp.focus();
}
