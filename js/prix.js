'use strict';
/* ============ pricing ============ */
function pickPrice(pricing,variant,hasNormal){
  const cm=pricing?.cardmarket;
  if(!cm)return null;
  const useHolo=(variant==='reverse'||((variant==='holo'||variant==='foil')&&hasNormal))&&(cm['trend-holo']>0||cm['avg7-holo']>0);
  const f=k=>{const v=cm[useHolo?k+'-holo':k];return v==null||v===0?null:v};
  const p={trend:f('trend'),low:f('low'),avg1:f('avg1'),avg7:f('avg7'),avg30:f('avg30'),updated:cm.updated};
  // robust estimate: median of trend + sales averages (Cardmarket's trend alone can be erratic on cheap/reverse cards)
  const vals=[p.trend,p.avg1,p.avg7,p.avg30].filter(v=>v>0).sort((a,b)=>a-b);
  p.value=vals.length?(vals.length%2?vals[(vals.length-1)/2]:(vals[vals.length/2-1]+vals[vals.length/2])/2):p.low;
  if(p.value!=null)p.value=Math.round(p.value*100)/100;
  return p.value==null?null:p;
}
function priceRange(p){
  if(!p)return null;
  const vals=[p.avg1,p.avg7,p.avg30,p.trend].filter(v=>v>0);
  if(!vals.length)return null;
  return {min:Math.min(...vals),max:Math.max(...vals)};
}
// value: manual value (graded) > price the user saw (myPrice) > Cardmarket estimate.
// myPrice is "calibrated": it keeps the user's gap to Cardmarket (v/est) and follows the market from there; fixed only when there is no estimate.
// The gap is followed only while it stays believable (at most 5× either way): a reference saved while Cardmarket was wrong
// (0.43 € for a card seen at 160 €) gave × 372, so 29 674 € once Cardmarket came back to 79 €. Beyond that, the price as typed.
const myCal=(mp,est)=>mp.est>0&&est>0&&mp.v/mp.est<=5&&mp.v/mp.est>=0.2;
const myValue=(mp,est)=>myCal(mp,est)?Math.round(est*mp.v/mp.est*100)/100:mp.v;
// suspicious-price detector: TCGdex sometimes maps a card to the wrong Cardmarket product (often on brand-new sets),
// e.g. a Special Illustration Rare at 0.43 €. Checks: a floor by rarity, and a cross-check with TCGplayer (USD).
let USD_EUR=(r=>r>0.3&&r<3?r:0.9)(+(LS.get('pf_fx',{}).r));   // dollar → euro, ECB rate of the day (Frankfurter), last known rate kept offline
async function refreshFx(){const fx=LS.get('pf_fx',{});if(fx.ts&&Date.now()-fx.ts<20*3600e3)return;
  try{const j=await (await fetch('https://api.frankfurter.app/latest?from=USD&to=EUR')).json();const r=+j?.rates?.EUR;if(r>0.3&&r<3){const ch=Math.abs(r-USD_EUR)>0.0005;USD_EUR=r;LS.set('pf_fx',{r,d:j.date,ts:Date.now()});if(ch&&typeof render==='function'&&!document.getElementById('ov'))render()}}catch(_){}}
const RAR_FLOORS=[[/special|spéciale|hyper|gold|dorée|mega.?hyper|ace spec/i,3],[/illustration|ultra|secret|shiny|chromatique|full ?art|rainbow|arc-en-ciel/i,0.8]];
function rarityFloor(r){for(const[re,f]of RAR_FLOORS)if(re.test(r||''))return f;return 0}
function tcpMarket(tcp,variant){
  if(!tcp)return null;
  const order={holo:['holofoil','holo'],foil:['holofoil','foil'],reverse:['reverse-holofoil','reverseHolofoil','reverse'],normal:['normal']}[variant]||['normal'];
  const pick=k=>{const v=tcp[k];return v&&typeof v==='object'?(v.marketPrice||v.midPrice||null):null};
  for(const k of order){const v=pick(k);if(v)return v}
  for(const k of Object.keys(tcp)){const v=pick(k);if(v)return v}
  return null;
}
function openSuspectList(){
  const list=priceSuspects();
  const m=openModal(`<div class="mpad"><h2 style="margin:0 40px 4px 0">⚠ ${t('chk_list')}</h2><p class="muted small" style="margin:0 0 10px">${t('chk_list_d')}</p>
    ${list.map(e=>{const c=priceCheck(e);return `<button class="chk-row" data-open="${e.uid}"><span class="ev-th">${imgTag(e.image,e.setId,e.localId,'','low','',e.lang)}</span><span class="t"><b>${esc(e.name)}</b><span>${esc(e.setName)} · ${esc(numLabel(e.localId,e.official))} · ${esc(e.rarity||'')}</span></span><span class="r">${c.alt?`${fmtEur(c.alt)}<small>TCGplayer</small>`:`<s>${fmtEur(c.cm)}</s><small>${t('chk_excluded')}</small>`}</span></button>`}).join('')}</div>`,'sm');
  m.querySelectorAll('[data-open]').forEach(b=>b.onclick=()=>{closeModal();setTimeout(()=>openEntry(b.dataset.open),50)});
}
function priceCheck(e){
  const cm=e.price?.value;if(!(cm>0))return null;
  const floor=gameOf(e)==='mg'?(new RegExp(t('mgv_serial'),'i').test(e.rarity||'')||/numérotée|serialized/i.test(e.rarity||'')?20:0):rarityFloor(e.rarity),usd=tcpMarket(e.tcp,e.variant),tp=usd?Math.round(usd*USD_EUR*100)/100:null;
  const low=floor&&cm<floor, far=tp&&tp>=2&&cm<tp/5;
  if(!low&&!far)return null;
  // TCGplayer is used instead only when it is itself plausible for the rarity
  return {cm,floor,alt:tp&&tp>=Math.max(floor,cm*5,1)?tp:null};
}
// no Cardmarket price at all (very recent cards, often Magic): TCGplayer converted to euros, shown with a « TCGP » badge
// where a card's value comes from (for the refresh journal)
const valSrc=e=>e.manual>0?'man':e.myPrice?.v>0?'my':priceCheck(e)?(priceCheck(e).alt?'chk_tcp':'chk_out'):e.price?.value>0?'cm':tcpOnly(e)?'tcp':'none';
const tcpOnly=e=>{if(e.price?.value>0)return null;const u=tcpMarket(e.tcp,e.variant);return u>0?Math.round(u*USD_EUR*100)/100:null};
const entryValue=e=>{
  if(e.manual>0)return e.manual;
  if(e.myPrice?.v>0)return myValue(e.myPrice,e.price?.value);
  const chk=priceCheck(e);if(chk)return chk.alt;   // suspicious Cardmarket price: TCGplayer if plausible, otherwise left out of totals
  return e.price?.value??tcpOnly(e);
};
const priceSuspects=(list=collection.filter(e=>e.status!=='wish'))=>list.filter(e=>!(e.manual>0)&&!(e.myPrice?.v>0)&&priceCheck(e));

/* ============ grading & alerts ============ */
const GRADERS=['PSA','CGC','BGS','CCC','PCA','Collect Aura'];
const GRADES=['10','9.5','9','8.5','8','7.5','7','6','5','4','3','2','1'];
function extraFields(e={}){
  const g=e.grade||{},a=e.alert||{};
  return `<details class="full extra" ${g.co||e.manual?'open':''}><summary>🏅 ${t('more_opts')}</summary><div class="form" style="margin-top:4px">
    <label>${t('grader')}<select name="gco"><option value="">${t('raw')}</option>${GRADERS.map(x=>`<option ${g.co===x?'selected':''}>${x}</option>`).join('')}</select></label>
    <label>${t('grade')}<select name="gg">${GRADES.map(x=>`<option ${(g.g||'10')===x?'selected':''}>${x}</option>`).join('')}</select></label>
    <label>${t('gc_cs')}<select name="gcs"><option value="">${t('gc_cs_none')}</option>${GRADES.map(x=>`<option ${g.cs===x?'selected':''}>${x}</option>`).join('')}</select></label>
    <label>${t('cert')}<input maxlength="40" type="text" name="gcert" value="${esc(g.cert||'')}"></label>
    <label>${t('manual_value')}<input max="10000000" type="number" name="manual" min="0" step="0.01" value="${e.manual||''}" placeholder="${t('auto')}"></label>
    <p class="full small muted" style="margin:0">${t('extra_hint')}</p>
  </div></details>
  <details class="full extra" ${a.dir?'open':''}><summary>🔔 ${t('alert_section')}</summary><div class="form" style="margin-top:4px">
    <label>${t('alert')}<select name="adir"><option value="">${t('alert_none')}</option><option value="below" ${a.dir==='below'?'selected':''}>${t('alert_below')}</option><option value="above" ${a.dir==='above'?'selected':''}>${t('alert_above')}</option></select></label>
    <label>${t('alert_price')}<input max="10000000" type="number" name="aprice" min="0" step="0.01" value="${a.price||''}"></label>
    <p class="full small muted" style="margin:0">${t('alert_hint')}</p>
  </div></details>`;
}
function readExtra(f,prev){
  const num=v=>parseFloat(String(v).replace(',','.'))||0;
  const co=f.gco.value,ap=num(f.aprice.value),dir=f.adir.value;
  const keepHit=prev?.alert&&prev.alert.dir===dir&&prev.alert.price===ap?prev.alert.hit:null;
  // cs (14 déc.) : sous-note de centrage indiquée par la société, facultative ; comparée à la mesure de « Vérifier pour la gradation »
  return{grade:co?{co,g:f.gg.value,cert:f.gcert.value.trim(),...f.gcs.value?{cs:f.gcs.value}:{}}:null,manual:num(f.manual.value),alert:dir&&ap?{dir,price:ap,hit:keepHit}:null};
}
// local notification: through the service worker when there is one (Chrome on Android refuses new Notification())
function notifyLocal(title,body,url){
  try{if(!('Notification' in window)||Notification.permission!=='granted'||settings.notif===false)return;
    const opt={body,icon:'icons/icon-192.png',badge:'icons/badge-96.png',tag:'gv-local',data:{url:url||'./#collection'}};
    if(navigator.serviceWorker?.controller)navigator.serviceWorker.ready.then(r=>r.showNotification(title,opt)).catch(()=>{try{new Notification(title,opt)}catch(_){}});
    else new Notification(title,opt)}catch(_){}
}
function checkAlerts(notify){
  const hits=[];
  for(const e of collection){
    if(!e.alert)continue;const v=entryValue(e);if(v==null)continue;
    const ok=e.alert.dir==='below'?v<=e.alert.price:v>=e.alert.price;
    if(ok){if(!e.alert.hit){e.alert.hit=Date.now();hits.push(e)}}else e.alert.hit=null;
  }
  persistColl();
  if(hits.length&&notify){
    toast('🔔 '+t('alert_toast',{n:hits.length}));
    hits.forEach(e=>notifyLocal('Gleamvault',t('alert_msg',{n:e.name,v:fmtEur(entryValue(e))}),`./?open=${encodeURIComponent(e.uid)}#${e.status==='wish'?'wishlist':'collection'}`));
  }
  return hits;
}
function alertsBanner(statusFilter){
  const list=collection.filter(e=>e.alert?.hit&&statusFilter(e));
  if(!list.length)return '';
  return `<div class="notice alerts"><div style="display:flex;justify-content:space-between;align-items:center;gap:10px"><b>🔔 ${t('alerts_title',{n:list.length})}</b><button class="btn" data-clear-alerts>${t('clear_alerts')}</button></div>
    ${list.map(e=>`<div class="li" data-open="${e.uid}" style="cursor:pointer;padding:6px 0">${esc(e.name)} <span class="muted small">(${esc(e.setName)})</span> — <b>${fmtEur(entryValue(e))}</b> <span class="muted small">${e.alert.dir==='below'?'≤':'≥'} ${fmtEur(e.alert.price)}</span></div>`).join('')}</div>`;
}
function bindAlerts(m,statusFilter){
  const b=m.querySelector('[data-clear-alerts]');
  if(b)b.onclick=()=>{collection.forEach(e=>{if(e.alert?.hit&&statusFilter(e)){e.alert=null;e.upd=Date.now()}});saveCollection();render()};
}

/* ============ snapshots ============ */
function totals(list=collection.filter(e=>e.status!=='wish')){
  let value=0,count=0,cost=0,costBase=0,valueWithCost=0,withCost=0;
  for(const e of list){
    const v=entryValue(e)||0;value+=v*e.qty;count+=e.qty;
    if(e.buy>0){cost+=e.buy*e.qty;valueWithCost+=v*e.qty;withCost++}
  }
  return{value,count,cost,gain:valueWithCost-cost,gainPct:cost?((valueWithCost-cost)/cost*100):null,withCost,unique:list.length};
}
function takeSnapshot(){
  const tt=totals();const d=today();
  const s={d,value:+tt.value.toFixed(2),cost:+tt.cost.toFixed(2),count:tt.count};
  if(gamesUsed().size>1){const g={};for(const e of collection.filter(x=>x.status!=='wish')){const k=gameOf(e);g[k]=(g[k]||0)+(entryValue(e)||0)*(e.qty||1)}for(const k in g)g[k]=+g[k].toFixed(2);s.g=g}
  const i=snapshots.findIndex(x=>x.d===d);
  if(i>=0)snapshots[i]=s;else snapshots.push(s);
  snapshots.sort((a,b)=>a.d.localeCompare(b.d));
  LS.set('pf_snapshots',snapshots);
}
// historique des prix (lot 1, règles du 9 déc.) : prix Cardmarket du jour, jamais un prix jugé suspect ; au plus un point
// par jour, gardé 1 an ; une série par version (remise à zéro quand la version change : fiche, synchro)
const histOk=(e,v)=>v>0&&!priceCheck({...e,price:{value:v}});
const histClean=e=>(Array.isArray(e.hist)?e.hist:[]).filter(h=>h&&histOk(e,h.v));
const EVO_MIN_EUR=0.5;   // écart minimal pour entrer dans les Hausses / Baisses (choix du 14 déc.)
function pushHistory(e){
  if(!histOk(e,e.price?.value))return;
  e.hist=e.hist||[];const d=today();
  const i=e.hist.findIndex(h=>h.d===d);
  if(i>=0)e.hist[i].v=e.price.value;else e.hist.push({d,v:e.price.value});
  const old=new Date(Date.now()-365*864e5).toISOString().slice(0,10);
  e.hist=e.hist.filter(h=>h.d>=old);
}
// variation sur 7 jours de la valeur affichée : la même règle que entryValue (mon prix calé ou non), appliquée au prix
// d'il y a 7 jours ; points suspects ignorés ; rien si la valeur ne suit pas Cardmarket (valeur manuelle, prix suspect)
// d : écart en euros d'un exemplaire ; chk : hausse au-delà de × 5, à vérifier
function move7(e){
  const v=entryValue(e);
  if(!(v>0)||!(e.price?.value>0)||e.manual>0||priceCheck(e))return null;
  const h=histClean(e);if(h.length<2)return null;
  const target=Date.now()-7*864e5;let ref=null;
  for(const x of h){if(new Date(x.d).getTime()<=target)ref=x}
  if(!ref)ref=h[0];
  if(ref.d===today())return null;
  const v0=e.myPrice?.v>0?myValue(e.myPrice,ref.v):ref.v;
  if(!(v0>0))return null;
  return {c:(v-v0)/v0*100,d:v-v0,chk:v/v0>5};
}
const change7=e=>move7(e)?.c??null;

let refreshing=false;
async function refreshPrices(silent){
  if(refreshing||!collection.length)return;
  if(navigator.onLine===false){if(!silent)toast(t('offline_refresh'));return}
  refreshing=true;
  await Promise.all([...new Set(collection.filter(e=>gameOf(e)==='pk').map(e=>e.lang))].map(l=>loadIndex(l).catch(()=>{})));syncEntrySetNames();
  if(collection.some(e=>gameOf(e)==='op'))await loadOpIndex(!opIdx||Date.now()-(opIdx.ts||0)>12*3600e3).catch(()=>{});   // whole list (~3 MB): at most twice a day
  // produits scellés : prix du fichier de la nuit (data/scelle-pk.json), jamais de TCGdex
  if(collection.some(isSealed))await loadSealed().then(sealedPrices).catch(()=>{});
  const keys=[...new Set(collection.filter(e=>!e.manualCard&&!isSealed(e)).map(e=>e.lang+':'+e.cardId))];
  let done=0;const btn=document.getElementById('refreshBtn');
  const upd=()=>{if(btn){btn.disabled=true;btn.innerHTML=`<span class="spin"></span> ${t('refreshing',{p:done,t:keys.length})}`}};
  upd();
  const owned=()=>collection.filter(e=>e.status!=='wish');
  const before=new Map(owned().map(e=>[e.uid,[entryValue(e),valSrc(e)]])),total0=totals(owned()).value;
  const queue=[...keys];let failed=0;
  async function worker(){
    while(queue.length){
      const k=queue.shift();const[lang,...rest]=k.split(':');const id=rest.join(':');
      try{
        delete detailCache[k];
        const d=await getDetail(lang,id);
        for(const e of collection.filter(x=>x.lang===lang&&x.cardId===id)){
          const p=pickPrice(d.pricing,e.variant,d.variants?.normal),tcp=d.pricing?.tcgplayer||null,tcpOk=!!tcp&&Object.values(tcp).some(v=>v);
          // a source that answers without a price this time keeps the last known one (up to 14 days), so totals don't jump back and forth
          // never step back: a copy of the data older than the one already stored (a lagging server) is ignored
          const older=p&&p.updated&&e.price?.updated&&String(p.updated)<String(e.price.updated);
          if(older){}else if(p){e.price=p;delete e.keptSince}else if(e.price?.value>0&&Date.now()-(e.keptSince||(e.keptSince=Date.now()))<14*864e5){}else{e.price=p;delete e.keptSince}
          const tOlder=tcpOk&&tcp.updated&&e.tcp?.updated&&String(tcp.updated)<String(e.tcp.updated);
          if((tcpOk&&!tOlder)||!e.tcp)e.tcp=tcp;
          pushHistory(e);
          if(id.startsWith('mg:')||id.startsWith('op:')){e.setName=d.set.name;e.rarity=d.rarity;if(id.startsWith('op:'))e.name=d.name} // Magic / One Piece: set name and rarity (and One Piece names) follow the source
        }
      }catch(err){failed++}
      done++;upd();
    }
  }
  await Promise.all(Array.from({length:6},worker));
  settings.lastRefresh=Date.now();if(keys.length>failed)settings.pricesAt=Date.now();saveSettings();saveCollection();
  try{const moves=owned().map(e=>{const[a,sa]=before.get(e.uid)||[null,''],b=entryValue(e);return{n:e.name,s:(e.setName||'')+' · '+(e.localId||''),a,b,sa,sb:valSrc(e),d:((b||0)-(a||0))*(e.qty||1)}}).filter(x=>Math.abs(x.d)>=0.01).sort((x,y)=>Math.abs(y.d)-Math.abs(x.d)).slice(0,8);
    const log=LS.get('pf_rlog',[]);log.unshift({ts:Date.now(),a:total0,b:totals(owned()).value,n:keys.length,f:failed,m:moves});LS.set('pf_rlog',log.slice(0,10))}catch(_){}
  refreshing=false;
  const hits=checkAlerts(false);
  if(hits.length){toast('🔔 '+t('alert_toast',{n:hits.length}));hits.forEach(e=>notifyLocal('Gleamvault',t('alert_msg',{n:e.name,v:fmtEur(entryValue(e))}),`./?open=${encodeURIComponent(e.uid)}#${e.status==='wish'?'wishlist':'collection'}`))}
  else if(!silent||failed)toast(failed?t('err_net'):t('saved'));
  render();
}

