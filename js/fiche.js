'use strict';
/* ============ card modal (from search) ============ */
function pricesBlock(d,variant){
  if(settings.hidePrices)return `<p class="muted small">🛡 ${t('safe_prices')}</p>`;
  const cm=d.pricing?.cardmarket,tp=d.pricing?.tcgplayer;
  const p=pickPrice(d.pricing,variant,d.variants?.normal);
  const r=priceRange(p);
  if(!cm&&!tp)return `<p class="muted">${t('no_price')}</p>`;
  const box=(l,v,f=fmtEur)=>`<div class="pbox"><div class="l">${l}</div><div class="v">${v?f(v):'—'}</div></div>`;
  let html='';
  if(r)html+=`<div class="range"><div class="small muted">${t('range')} · ${t('v_'+(variant||'normal'))}</div><b>${r.min===r.max?fmtEur(r.min):fmtEur(r.min)+' – '+fmtEur(r.max)}</b><div class="small muted">${t('range_note')}</div></div>`;
  if(cm){
    const h=k=>cm[k+'-holo']||null;
    html+=`<b class="small">${t('cm_title')}</b><div class="prices">${box(t('trend'),cm.trend)}${box(t('low'),cm.low)}${box(t('avg7'),cm.avg7)}${box(t('avg30'),cm.avg30)}</div>`;
    if(h('trend')||h('avg7'))html+=`<div class="small muted">${t('reverse_holo')}</div><div class="prices">${box(t('trend'),h('trend'))}${box(t('low'),h('low'))}${box(t('avg7'),h('avg7'))}${box(t('avg30'),h('avg30'))}</div>`;
  }
  if(tp){
    const vs=Object.entries(tp).filter(([k,v])=>typeof v==='object'&&v);
    if(vs.length)html+=`<b class="small">${t('tcp_title')}</b><div class="prices">${vs.slice(0,4).map(([k,v])=>box(k.replace(/-/g,' '),v.marketPrice??v.midPrice,fmtUsd)).join('')}</div>`;
  }
  const upd=cm?.updated||tp?.updated;
  if(upd)html+=`<div class="small muted">${t('price_upd',{d:fmtDate(upd)})}</div>`;
  return html;
}
async function openCard(lang,id){
  {try{const r=(LS.get('pf_recent',[])).filter(x=>obj(x)&&!(x.l===lang&&x.id===id));r.unshift({l:lang,id});LS.set('pf_recent',r.slice(0,24))}catch(_){}}
  openSheet(lang,id);
}
function openEntry(uid){
  const e=collection.find(x=>x.uid===uid);if(!e)return;
  if(isSealed(e))return openSealedSheet(e);   // fiche simplifiée du scellé (js/scelle.js)
  openSheet(e.lang,e.cardId,{focus:uid});
}

/* ============ card sheet: one sheet for every card (search result, owned or wishlist) ============ */
const COND_D={
  fr:{MT:'parfaite, comme sortie du booster',NM:'quasi neuve, aucun défaut visible',EX:'très légères traces, à peine visibles',GD:'petites traces d’usure sur les bords ou les coins',LP:'usure légère mais nette',PL:'bien jouée, défauts visibles',PO:'abîmée : pli, déchirure ou tache'},
  en:{MT:'perfect, straight out of the pack',NM:'almost new, no visible flaw',EX:'very light marks, barely visible',GD:'minor wear on edges or corners',LP:'light but clear wear',PL:'well played, visible flaws',PO:'damaged: crease, tear or stain'}};
const condDesc=c=>`${c} · ${t('c_'+c)} : ${(COND_D[settings.lang]||COND_D.fr)[c]||''}`;
/* ---- price history panel (card sheet): the card's own daily points, completed by the prices the server records every
   morning (table card_prices, read once per card and session: one small request when the panel opens) ---- */
let histPer='all';const histCache={};
const histKey=e=>`${e.lang}:${e.cardId}:${e.variant||'normal'}`;
function histPanel(e,variant){
  return `<div class="sh-hist"><div class="ev-seg sh-hseg">${[['30',t('hist_30')],['365',t('hist_365')],['all',t('hist_all')]].map(([v,l])=>`<button type="button" data-hper="${v}" class="${v===histPer?'on':''}">${l}</button>`).join('')}</div>
    <div class="sh-hbody"><div class="sh-hload muted small">${t('hist_loading')}</div></div></div>`;
}
async function histPoints(e){
  const own=histClean(e).filter(h=>typeof h.d==='string').map(h=>({d:h.d.slice(0,10),v:h.v}));
  let srv=[];const k=histKey(e);
  if(sb&&user&&navigator.onLine!==false){
    const c=histCache[k];
    if(c&&Date.now()-c.ts<30*60e3)srv=c.pts;
    else{try{const{data,error}=await sb.from('card_prices').select('d,v').eq('k',k).order('d').limit(1200);if(!error&&Array.isArray(data)){srv=data.filter(r=>r&&typeof r.d==='string'&&+r.v>0).map(r=>({d:r.d.slice(0,10),v:+r.v}));histCache[k]={ts:Date.now(),pts:srv}}}catch(_){}}
  }
  const byDay=new Map(srv.map(x=>[x.d,x.v]));for(const x of own)byDay.set(x.d,x.v);   // the card's own point wins on the same day
  return [...byDay].map(([d,v])=>({d,v})).sort((a,b)=>a.d.localeCompare(b.d));
}
async function bindHistPanel(box,e,variant){
  box.querySelectorAll('[data-hper]').forEach(b=>b.onclick=()=>{histPer=b.dataset.hper;box.querySelectorAll('[data-hper]').forEach(x=>x.classList.toggle('on',x===b));draw()});
  const all=await histPoints(e);if(!box.isConnected)return;
  const body=box.querySelector('.sh-hbody');
  function draw(){
    const from=histPer==='all'?'':new Date(Date.now()-(+histPer)*864e5).toISOString().slice(0,10);
    const pts=all.filter(x=>x.d>=from);
    if(pts.length<2){body.innerHTML=`<p class="muted small sh-hempty">${t(all.length<2?'hist_none':'hist_none_per')}</p>`;return}
    const vals=pts.map(x=>x.v),mn=Math.min(...vals),mx=Math.max(...vals),chg=(vals[vals.length-1]-vals[0])/vals[0]*100,up=chg>=0;
    body.innerHTML=`<div class="sh-hchart"><canvas aria-label="${esc(t('history'))}" role="img"></canvas></div>
      <div class="sh-hstats"><span>${t('hist_low')}<b>${fmtEur(mn)}</b></span><span>${t('hist_high')}<b>${fmtEur(mx)}</b></span><span>${t('hist_chg')}<b class="${up?'pos':'neg'}">${up?'+':''}${fmtPct(chg).replace(/^\+/,'')}</b></span></div>
      <p class="muted small sh-hnote">${t('hist_note',{n:pts.length,d:fmtDate(pts[0].d)})}</p>`;
    const cv=body.querySelector('canvas');
    const go=()=>{if(!cv.isConnected)return;const ctx=cv.getContext('2d'),col=up?getCss('--ok'):getCss('--ko'),grad=ctx.createLinearGradient(0,0,0,150);
      grad.addColorStop(0,up?'rgba(62,207,142,.30)':'rgba(255,93,93,.26)');grad.addColorStop(1,'rgba(0,0,0,0)');
      charts.push(new Chart(cv,{type:'line',data:{labels:pts.map(x=>fmtDate(x.d)),datasets:[{data:vals,borderColor:col,backgroundColor:grad,fill:true,tension:.3,pointRadius:pts.length>40?0:2,pointHoverRadius:5,borderWidth:2.2}]},
        options:{responsive:true,maintainAspectRatio:false,animation:false,interaction:{mode:'index',intersect:false},plugins:{legend:{display:false},tooltip:{displayColors:false,callbacks:{label:x=>fmtEur(x.parsed.y)}}},
          scales:{x:{display:false},y:{position:'right',grid:{color:getCss('--line'),drawTicks:false},border:{display:false},ticks:{color:getCss('--muted'),maxTicksLimit:4,padding:6,callback:v=>fmtEur(v).replace(/,00/,'')}}}}}))};
    if(window.Chart)go();else loadChart().then(go).catch(()=>{const c=body.querySelector('.sh-hchart');if(c)c.outerHTML=`<p class="muted small">${t('hist_nochart')}</p>`});
  }
  draw();
}
function sparkSvg(vals){
  vals=vals.filter(v=>v>0);if(vals.length<2)return '';
  const W=120,H=44,mn=Math.min(...vals),mx=Math.max(...vals),r=mx-mn||1;
  const pts=vals.map((v,i)=>[2+i*(W-4)/(vals.length-1),H-6-(v-mn)/r*(H-14)]);
  const line=pts.map((p,i)=>(i?'L':'M')+p[0].toFixed(1)+' '+p[1].toFixed(1)).join(' ');
  const up=vals[vals.length-1]>=vals[0],c=up?'var(--ok)':'var(--ko)',gid='sg'+Math.random().toString(36).slice(2,7);
  return `<svg class="spark" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" aria-hidden="true"><defs><linearGradient id="${
      gid}" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="${up?'#3ecf8e':'#ff5d5d'}" stop-opacity=".32"/><stop offset="1" stop-color="${
      up?'#3ecf8e':'#ff5d5d'}" stop-opacity="0"/></linearGradient></defs><path d="${line} L${pts[pts.length-1][0].toFixed(1)} ${H} L2 ${H}Z" fill="url(#${
      gid})"/><path d="${line}" fill="none" stroke="${c}" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"/></svg>`;
}
const pickSeg=(name,opts,val)=>`<input type="hidden" name="${name}" value="${esc(val)}"><div class="sh-seg" role="radiogroup">${opts.map(([v,l])=>`<button type="button" data-pick="${name}" data-val="${esc(v)}" class="${v===val?'on':''}" role="radio" aria-checked="${v===val}">${l}</button>`).join('')}</div>`;
const pickPills=(name,val)=>`<input type="hidden" name="${name}" value="${esc(val)}"><div class="sh-pills" role="radiogroup">${CONDITIONS.map(c=>`<button type="button" data-pick="${name}" data-val="${c}" class="${c===val?'on':''}" role="radio" aria-checked="${c===val}" title="${esc(t('c_'+c))}">${c}</button>`).join('')}</div><div class="sh-cdesc">${esc(condDesc(val))}</div>`;
// pastilles en grille (lot 3) : société (couleur de la société), note, sous-note ; même champ caché que pickSeg
const pickChips=(name,opts,val,cls,lbl)=>`<input type="hidden" name="${name}" value="${esc(val)}"><div class="af-chips ${cls}" role="radiogroup" aria-label="${esc(lbl)}">${
  opts.map(([v,l,co])=>`<button type="button" data-pick="${name}" data-val="${esc(v)}" class="${v===val?'on':''}"${co?` data-co="${esc(co)}"`:''} role="radio" aria-checked="${v===val}">${l}</button>`).join('')}</div>`;
const pickQty=(val)=>`<div class="sh-step"><button type="button" data-step="-1" aria-label="−">−</button><input max="9999" type="number" name="qty" min="1" value="${val}" inputmode="numeric"><button type="button" data-step="1" aria-label="+">+</button></div>`;
function bindPickers(f){
  f.querySelectorAll('[data-pick]').forEach(b=>b.onclick=()=>{
    const n=b.dataset.pick;f.querySelector(`input[name="${n}"]`).value=b.dataset.val;
    b.parentElement.querySelectorAll('button').forEach(x=>{const on=x===b;x.classList.toggle('on',on);x.setAttribute('aria-checked',on)});
    if(n==='cond'){const d=f.querySelector('.sh-cdesc');if(d)d.textContent=condDesc(b.dataset.val)}
    f.dispatchEvent(new CustomEvent('pick',{detail:{name:n,val:b.dataset.val}}));
  });
  f.querySelectorAll('[data-step]').forEach(b=>b.onclick=()=>{const q=f.querySelector('input[name="qty"]');q.value=Math.max(1,(parseInt(q.value)||1)+parseInt(b.dataset.step))});
}
function openImageFull(html){
  document.querySelector('.imgfs')?.remove();
  const o=document.createElement('div');o.className='imgfs';
  o.innerHTML=`<button class="iconbtn imgfs-x" aria-label="close">✕</button><div class="imgfs-sc">${html}</div><p class="imgfs-hint">${t('fs_hint')}</p>`;
  document.body.appendChild(o);
  const sc=o.querySelector('.imgfs-sc'),close=()=>o.remove();
  o.querySelector('.imgfs-x').onclick=close;
  sc.onclick=ev=>{
    const z=!o.classList.contains('zoomed');const r=sc.getBoundingClientRect();const fx=(ev.clientX-r.left)/r.width,fy=(ev.clientY-r.top)/r.height;
    o.classList.toggle('zoomed',z);
    if(z)requestAnimationFrame(()=>{sc.scrollLeft=fx*sc.scrollWidth-sc.clientWidth/2;sc.scrollTop=fy*sc.scrollHeight-sc.clientHeight/2});
  };
  let y0=null,dy=0;
  o.addEventListener('touchstart',e=>{if(o.classList.contains('zoomed')||e.touches.length>1){y0=null;return}y0=e.touches[0].clientY;dy=0},{passive:true});
  o.addEventListener('touchmove',e=>{if(y0==null)return;dy=Math.max(0,e.touches[0].clientY-y0);sc.style.transform=`translateY(${dy}px)`;o.style.background=`rgba(5,7,11,${Math.max(.35,.97-dy/400)})`},{passive:true});
  o.addEventListener('touchend',()=>{if(y0==null)return;if(dy>90)close();else{sc.style.transform='';o.style.background=''}y0=null});
  const esc_=e=>{if(e.key==='Escape'){close();document.removeEventListener('keydown',esc_)}};document.addEventListener('keydown',esc_);
}
async function openSheet(lang,id,opts={}){
  const t0=Date.now();   // fiche ouverte par le scan : sa fenêtre s'est fermée juste avant (scanPickAt, js/scan.js)
  const m=openModal(`<div class="mpad" style="text-align:center;padding:60px 0"><span class="spin"></span></div>`);
  let d=null;try{d=await getDetail(lang,id)}catch(_){}
  if(d&&!d.name)d=null; // unusable answer: fall back on the saved entry
  if(!m.isConnected)return;
  const any=collection.find(x=>x.cardId===id&&x.lang===lang);
  if(!d&&!any){m.querySelector('.mpad').textContent=t('err_net');return}
  const card=d?{name:d.name,setId:d.set?.id,setName:setNameFor(lang,d.set),localId:String(d.localId),off:d.set?.cardCount?.official||idx[lang]?.sets[d.set?.id]?.off||null,rarity:d.rarity||'',illu:d.illustrator||'',image:d.image||'',nameEn:d.nameEn||''}
    :{name:any.name,setId:any.setId,setName:any.setName,localId:any.localId,off:any.official,rarity:any.rarity||'',illu:'',image:any.image};
  const num=numLabel(card.localId,card.off);
  const variants=d?VARIANTS.filter(v=>d.variants?.[v]):[];if(!variants.length)variants.push(any?.variant||'normal');
  const copies=()=>collection.filter(x=>x.cardId===id&&x.lang===lang&&x.status!=='wish').sort(pileCmp);   // dans l'ordre du paquet
  const wishE=()=>collection.find(x=>x.cardId===id&&x.lang===lang&&x.status==='wish');
  // opened from Collection / Wishlist: same layout, card image sized to the screen height so the sheet fits without scrolling
  const compact=!!opts.focus;
  const st={variant:variants[0],editing:null,addOpen:!copies().length,focus:opts.focus||null,fromScan:!opts.focus&&Math.abs(scanPickAt-t0)<1500};
  const priceFor=v=>d?pickPrice(d.pricing,v,d.variants?.normal):(collection.find(x=>x.cardId===id&&x.lang===lang&&x.variant===v)||any)?.price||null;
  const plainRarity=/^(commune|peu commune|common|uncommon|aucune|none)$/i;

  // "my price": a price the user observed (eBay sold, Vinted…), applied to the copies of the selected version
  const MY_SRC=['ebay','vinted','cm','shop','other'];
  const myTargets=()=>[...copies().filter(x=>x.variant===st.variant&&!x.grade?.co),...(wishE()?[wishE()]:[])];
  const myOf=()=>myTargets().find(x=>x.myPrice?.v>0)?.myPrice||(st.pendingMy?.variant===st.variant?st.pendingMy:null);
  function setMy(v,src){
    // a suspicious Cardmarket price (detector) is never kept as the reference: the price then stays as typed
    const p=priceFor(st.variant),bad=p&&priceCheck({uid:any?.uid,price:p,rarity:card.rarity,tcp:d?.pricing?.tcgplayer||any?.tcp,variant:st.variant});
    const est=bad?0:p?.value||0,mp={v,est,src,d:today()},tg=myTargets();
    if(tg.length){tg.forEach(x=>{x.myPrice=mp;x.upd=Date.now()});saveCollection();render()}else st.pendingMy={...mp,variant:st.variant};
  }
  function clearMy(){myTargets().forEach(x=>{if(x.myPrice){delete x.myPrice;x.upd=Date.now()}});st.pendingMy=null;saveCollection();render()}
  function priceHero(){
    const illu=card.illu?`<div class="sh-illu">${t('illustrator')} : ${esc(card.illu)}</div>`:'';   // « Plus de détails » (brief fiche-onglets.md)
    const illuDet=illu?`<details class="sh-pdet"><summary><span>${t('price_detail')}</span></summary><div class="sh-pdet-in">${illu}</div></details>`:'';
    if(settings.hidePrices)return `<div class="sh-price safe">🛡 ${t('safe_prices')}${illuDet}</div>`;
    const p=priceFor(st.variant),my=myOf();
    const pnum=printedNum(card.setId,card.localId,card.off,lang);
    const buying=!!wishE()&&!copies().length;
    const sold=buying?`<a class="sh-sold buy" target="_blank" rel="noopener" href="${
        esc(ebayUrl((lang==='en'&&card.nameEn)||card.name,pnum,card.setName,'',lang,card.setId,false,gameOf(id),id))}"><span class="sh-sold-ic"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 4h2l2.4 11.2a2 2 0 0 0 2 1.6h7.7a2 2 0 0 0 2-1.5L21 8H6"/><circle cx="10" cy="20" r="1.3"/><circle cx="17" cy="20" r="1.3"/></svg></span><span class="sh-sold-t"><b>${
        t('buy_t')}</b><small>${t('buy_d')}</small></span><em>${
        t('sold_see')} ↗</em></a><div class="sh-sold-alt buyalt"><a target="_blank" rel="noopener" href="${
        esc(ebayUrl((lang==='en'&&card.nameEn)||card.name,pnum,card.setName,'',lang,card.setId,true,gameOf(id),id))}">${
        t('buy_sold')} ↗</a> · <a target="_blank" rel="noopener" href="${
        esc(cmUrl(card.nameEn||card.name,card.setName,gameOf(id),d?.mgcm))}">Cardmarket ↗</a></div>`
    :`<a class="sh-sold" target="_blank" rel="noopener" href="${
        esc(ebayUrl((lang==='en'&&card.nameEn)||card.name,pnum,card.setName,'',lang,card.setId,true,gameOf(id),id))}"><span class="sh-sold-ic"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg></span><span class="sh-sold-t"><b>${
        t('sold_t')}</b><small>${t('sold_d')}</small></span><em>${t('sold_see')} ↗</em></a><div class="sh-sold-alt">${
        t('sold_login')} · <a target="_blank" rel="noopener" href="https://130point.com/sales/?q=${encodeURIComponent(lang==='ja'?['pokemon japanese',
        card.setId,num].join(' '):['pokemon',card.name,pnum].join(' '))}">${t('sold_alt')} ↗</a></div>`;
    const links=`<div class="sh-links"><a target="_blank" rel="noopener" href="${esc(ebayUrl((lang==='en'&&card.nameEn)||card.name,pnum,card.setName,'',lang,card.setId,true,gameOf(id),id))}">eBay ↗</a><a target="_blank" rel="noopener" href="${esc(cmUrl(card.nameEn||card.name,card.setName,gameOf(id),d?.mgcm))}">Cardmarket ↗</a></div>`;
    const own=copies().find(x=>x.variant===st.variant)||wishE();
    const det=`<details class="sh-pdet"${st.detOpen?' open':''}><summary><span>${t('price_detail')}</span>${links}</summary><div class="sh-pdet-in">${illu}${d?pricesBlock(d,st.variant):''}</div></details>`;
    if(st.myEdit){
      const cur=my?myValue(my,p?.value):(p?.value||'');
      return `<div class="sh-price"><div class="sh-plab">${p?`${t('est_price')} · ${t('v_'+st.variant)}`:t('est_price')}</div>${p?`<div class="sh-pval">${fmtEur(p.value)}</div>`:`<div class="muted" style="margin:6px 0 2px">${t('no_price')}</div>`}
        <form class="sh-myedit" id="myForm"><div class="sh-lbl" style="margin-top:0">${t('my_label')}</div>
        <div class="sh-myinp"><input max="10000000" type="number" name="v" min="0" step="0.01" inputmode="decimal" value="${cur?Math.round(cur*100)/100:''}" required><span>€</span></div>
        <div class="sh-lbl">${t('my_src')}</div><input type="hidden" name="src" value="${my?.src||'ebay'}"><div class="sh-srcs">${MY_SRC.map(k=>`<button type="button" data-src="${k}" class="${(my?.src||'ebay')===k?'on':''}">${t('src_'+k)}</button>`).join('')}</div>
        <div class="sh-edbtns"><span></span><button type="button" class="btn" id="myCancel">${t('cancel')}</button><button type="submit" class="btn primary">${t('my_use')}</button></div></form>
        ${det}</div>`;
    }
    if(my){
      const now=myValue(my,p?.value),cal=myCal(my,p?.value),gap=cal?(my.v-my.est)/my.est*100:(p?.value?(my.v-p.value)/p.value*100:null);
      return `<div class="sh-price">
        <div class="sh-plab"><span>${t('my_price')} · ${t('v_'+st.variant)} <span class="sh-srctag">${t('src_'+my.src)}</span></span><span>${my.d?fmtDate(my.d):''}</span></div>
        <div class="sh-pval">${fmtEur(now)}</div>
        ${cal?`<div class="sh-prange" style="display:block">${t('my_cal',{g:fmtPct(gap)})}</div><div class="sh-prange" style="display:block">${t('my_cal2',{v:fmtEur(my.v),d:fmtDate(my.d),e:fmtEur(p.value)})}</div>`
          :p?`<div class="sh-prange" style="display:block">${t('my_est',{v:fmtEur(p.value)})}${gap!=null&&isFinite(gap)?` (${fmtPct(gap)} ${t('my_gap')})`:''}</div>`:`<div class="sh-prange" style="display:block">${t('my_fixed')}</div>`}
        <div class="sh-myrow"><button type="button" class="linkbtn" id="myEdit">${t('edit')}</button><button type="button" class="linkbtn" id="myClear">${t('my_clear')}</button></div>
        ${det}</div>`;
    }
    const chk=p&&priceCheck({uid:any?.uid,price:p,rarity:card.rarity,tcp:d?.pricing?.tcgplayer||any?.tcp,variant:st.variant});
    if(chk)return `<div class="sh-price chk">
      <div class="sh-plab"><span>${chk.alt?t('chk_alt_lab'):t('est_price')} · ${t('v_'+st.variant)}</span><span>${chk.alt?'TCGplayer':''}</span></div>
      <div class="sh-pval">${chk.alt?fmtEur(chk.alt):`<span class="pchk big">⚠ ${t('chk_short')}</span>`}<button type="button" class="info-i" id="chkInfo" aria-expanded="${!!st.chkInfo}" aria-label="${esc(t('chk_why'))}" title="${esc(t('chk_why'))}">i</button></div>
      <div class="sh-chkmsg" ${st.chkInfo?'':'hidden'}>${t(chk.alt?'chk_msg_alt':'chk_msg',{v:fmtEur(chk.cm),r:esc(card.rarity||'?')})}</div>
      ${sold}
      <div class="sh-myrow"><span class="muted small">${t('my_q')}</span><button type="button" class="linkbtn acc" id="myEdit">${t('my_cta')}</button></div>
      ${det}</div>`;
    const tpo=!p&&tcpOnly({price:null,tcp:d?.pricing?.tcgplayer||any?.tcp,variant:st.variant});
    if(tpo)return `<div class="sh-price chk">
      <div class="sh-plab"><span>${t('tcp_only_lab')}${gameOf(id)==='op'?'':' · '+t('v_'+st.variant)}</span><span>TCGplayer</span></div>
      <div class="sh-pval">${fmtEur(tpo)}<button type="button" class="info-i" id="chkInfo" aria-expanded="${!!st.chkInfo}" aria-label="${esc(t('chk_why'))}" title="${esc(t('chk_why'))}">i</button></div>
      <div class="sh-chkmsg" ${st.chkInfo?'':'hidden'}>${t(gameOf(id)==='op'?'tcp_only_msg_op':'tcp_only_msg')}</div>
      ${sold}
      <div class="sh-myrow"><span class="muted small">${t('my_q')}</span><button type="button" class="linkbtn acc" id="myEdit">${t('my_cta')}</button></div>
      ${det}</div>`;
    if(!p)return `<div class="sh-price"><div class="sh-plab">${t('est_price')}</div><div class="muted" style="margin:6px 0 2px">${t('no_price')}</div>${sold}<div class="sh-myrow"><span class="muted small">${t('my_q')}</span><button type="button" class="linkbtn acc" id="myEdit">${t('my_cta')}</button></div>${illuDet}</div>`;
    const oh=own?histClean(own):[],hist=oh.length>=3?oh.map(h=>h.v):null;
    const series=hist||[p.avg30,p.avg7,p.avg1,p.trend];
    const sv=series.filter(v=>v>0);const chg=sv.length>=2?(sv[sv.length-1]-sv[0])/sv[0]*100:null;
    const r=priceRange(p);
    return `<div class="sh-price">
      <div class="sh-plab"><span>${t('est_price')} · ${t('v_'+st.variant)}</span><span>Cardmarket</span></div>
      <div class="sh-prow"><div><div class="sh-pval">${fmtEur(p.value)}</div>${chg!=null&&isFinite(chg)?`<div class="sh-pchg ${chg>=0?'pos':'neg'}">${chg>=0?'▲':'▼'} ${fmtPct(chg)} ${hist?t('since_track'):t('over_30d')}</div>`:''}</div>${own?`<button type="button" class="sh-sparkbtn${st.histOpen?' on':''}" id="shHist" aria-expanded="${!!st.histOpen}">${sparkSvg(series)}<span>${t('hist_open')} ${st.histOpen?'▴':'›'}</span></button>`:sparkSvg(series)}</div>
      ${own&&st.histOpen?histPanel(own,st.variant):''}
      ${r&&r.min!==r.max?`<div class="sh-prange">${t('range_short')} ${fmtEur(r.min)} – ${fmtEur(r.max)} · Cardmarket</div>`:''}
      ${sold}
      <div class="sh-myrow"><span class="muted small">${t('my_q')}</span><button type="button" class="linkbtn acc" id="myEdit">${t('my_cta')}</button></div>
      ${det}
    </div>`;
  }
  // onglet « Cet exemplaire » (brief fiche-onglets.md) : l'exemplaire du dessus du paquet
  function copyRow(c){
    const q=c.qty||1,v=entryValue(c),gain=c.buy>0&&v!=null?(v-c.buy)*q:null;
    const fact=(k,val,cls='')=>`<div class="sh-fact money"><dt>${k}</dt><dd class="${cls}">${val}</dd></div>`;
    const sub=[c.manual>0?`<span class="money">${t('manual_short')}</span>`:c.myPrice?.v>0?`<span class="money my-tag">${t('my_price_l')}</span>`:'',c.grade?.cert?`cert. ${esc(c.grade.cert)}`:'',
      c.alert?`🔔 <span class="money">${c.alert.dir==='below'?'≤':'≥'} ${fmtEur(c.alert.price)}</span>`:'',c.notes?esc(c.notes):''].filter(Boolean).join(' · ');
    return `<div class="sh-copy" data-copy="${c.uid}">
      <div class="sh-ex-top"><div class="sh-ex-what">${c.grade?.co?`<span class="gbadge" data-co="${esc(c.grade.co)}">${esc(gradeStr(c))}</span>`:`<span class="sh-ex-cond">${esc(c.cond||'NM')}</span>`}${
        ''}<span>${t('v_'+c.variant)}${q>1?` · ×${q}`:''}</span></div>
      <button type="button" class="btn btn-sm sh-ex-edit" data-edit="${c.uid}" aria-expanded="${st.editing===c.uid}"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20h4L19 9l-4-4L4 16z"/><path d="M14 6l4 4"/></svg> ${t('edit')}</button>
      <button type="button" class="sh-edit sh-del" data-qdel="${c.uid}" aria-label="${esc(t((c.qty||1)>1?'del_one':'delete'))}" title="${esc(t((c.qty||1)>1?'del_one':'delete'))}"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7h16M10 7V4h4v3M6 7l1 13h10l1-13M10 11v6M14 11v6"/></svg></button></div>
      ${c.date?`<div class="sh-ex-date">${t('bought_on',{d:fmtDate(c.date)})}</div>`:''}
      <dl class="sh-facts">${fact(t('ex_value'),v!=null?fmtEur(v*q):'—')}${c.buy>0?fact(t('ex_paid'),fmtEur(c.buy*q)):''}${
        gain!=null?fact(t('ex_gain'),`${gain>=0?'+':'−'}${fmtEur(Math.abs(gain))} <small>${fmtPct(gain/(c.buy*q)*100)}</small>`,gain>=0?'pos':'neg'):''}</dl>
      ${sub?`<div class="sh-ex-sub">${sub}</div>`:''}
    </div>${c.grade?.co?gcGradedBlock(c):gcTopBlock([c])}${st.editing===c.uid?editor(c):''}`;
  }
  function editor(c){
    const vs=[...new Set([...variants,c.variant])];
    return `<form class="sh-form sh-editor" data-ed="${c.uid}">
      ${copyForm(c,vs,c.variant)}
      <div class="sh-edbtns"><button type="button" class="btn danger" data-del="${c.uid}" aria-label="${esc(t('delete'))}">🗑<span class="ed-dl"> ${t('delete')}</span></button><span></span><button type="button" class="btn" data-cancel>${t('cancel')}</button><button type="submit" class="btn primary">${t('save')}</button></div>
    </form>`;
  }
  // formulaire d'un exemplaire, ajout et modification (lot 3, maquette validée le 9 déc. : https://claude.ai/artifact/HozisELmttFNkLSwengWzd)
  // Brute / Gradée en tête, aperçu dans son boîtier, société et note en pastilles, achat sur une ligne ; les données gardent leur forme
  function copyForm(c,vs,variant){
    const g=c.grade||{},gr=!!g.co,num=x=>[x,esc(x)];
    const kind=pickSeg('gkind',[['raw',t('af_raw')],['graded',t('af_graded')]],gr?'graded':'raw')
      .replace('class="sh-seg" role="radiogroup"',`class="sh-seg af-kind" role="radiogroup" aria-label="${esc(t('af_kind'))}"`);
    return `<div class="af-prev" role="img" aria-label="${esc(t('af_preview'))}">${afPrev(gr?'graded':'raw',g.co||'PSA',g.g||'10',c.cond||'NM')}</div>
      ${kind}
      <div class="sh-lbl">${t('variant')}</div>${pickSeg('variant',vs.map(v=>[v,t('v_'+v)]),variant)}
      <div class="af-raw"${gr?' hidden':''}><div class="sh-lbl">${t('condition')}</div>${pickPills('cond',c.cond||'NM')}</div>
      <div class="af-gr"${gr?'':' hidden'}>
        <div class="sh-lbl">${t('af_co')}</div>${pickChips('gco',GRADERS.map(x=>[x,esc(x),x]),g.co||'PSA','af-co',t('af_co'))}
        <div class="sh-lbl">${t('grade')}</div>${pickChips('gg',GRADES.map(num),g.g||'10','af-grades',t('grade'))}
        <button type="button" class="linkbtn af-more" data-afopen="af-cs"${g.cs?' hidden':''}>${t('af_cs_add')}</button>
        <div class="af-cs"${g.cs?'':' hidden'}><div class="sh-lbl">${t('gc_cs')}</div>${
          pickChips('gcs',[['',esc(t('gc_cs_none'))],...GRADES.map(num)],g.cs||'','af-grades af-csg',t('gc_cs'))}</div>
      </div>
      <div class="af-two">
        <label class="af-g"${gr?'':' hidden'}>${t('cert')}<input maxlength="40" type="text" name="gcert" value="${esc(g.cert||'')}"></label>
        <label class="af-man money"${gr||c.manual>0?'':' hidden'}${c.manual>0?' data-keep':''}>${t('af_val')}<input max="10000000" type="number" name="manual" min="0" step="0.01" inputmode="decimal" value="${
          c.manual||''}" placeholder="${esc(t('auto'))}"></label>
      </div>
      <p class="sh-hint af-g"${gr?'':' hidden'}>${t('af_val_hint')}</p>
      <div class="af-qty"><span>${t('qty')}</span>${pickQty(c.qty||1)}</div>
      <div class="sh-lbl">${t('af_buy')} <span class="af-opt">${t('af_opt')}</span></div>
      <div class="af-two">
        <label class="money">${t('af_paid')}<input max="10000000" type="number" name="buy" min="0" step="0.01" inputmode="decimal" placeholder="0,00" value="${c.buy||''}"></label>
        <label>${t('af_date')}<input type="date" name="date" value="${esc(c.uid?c.date||'':today())}"></label>
      </div>
      <button type="button" class="linkbtn af-more" data-afopen="af-note"${c.notes?' hidden':''}>${t('af_note_add')}</button>
      <label class="af-note"${c.notes?'':' hidden'}>${t('notes')}<input maxlength="2000" type="text" name="notes" value="${esc(c.notes||'')}"></label>`;
  }
  // aperçu de l'exemplaire : carte seule (avec son état) ou dans le boîtier de sa société
  function afPrev(kind,co,g,cond){
    const img=`<div class="img">${imgTag(card.image,card.setId,card.localId,card.name,'low','cimg af-img',lang)}</div>`;
    return kind==='graded'?`<div class="slab-f" data-co="${esc(co)}"><div class="slab-l"><span class="lflag">${FLAGS[lang]}</span><span class="slab-g">${
      esc(co+' '+g)}</span></div>${img}</div>`:`<div class="af-card">${img}<span class="af-cond">${esc(cond)}</span></div>`;
  }
  function bindCopyForm(f){
    bindPickers(f);
    const val=n=>f.querySelector(`input[name="${n}"]`).value;
    f.addEventListener('pick',e=>{
      const n=e.detail.name;if(!['gkind','gco','gg','cond'].includes(n))return;
      const gr=val('gkind')==='graded';
      f.querySelector('.af-prev').innerHTML=afPrev(gr?'graded':'raw',val('gco'),val('gg'),val('cond'));
      if(n!=='gkind')return;
      f.querySelector('.af-raw').hidden=gr;f.querySelector('.af-gr').hidden=!gr;
      f.querySelectorAll('.af-g').forEach(x=>x.hidden=!gr);
      const man=f.querySelector('.af-man');man.hidden=!gr&&!man.hasAttribute('data-keep');
    });
    f.querySelectorAll('[data-afopen]').forEach(b=>b.onclick=()=>{
      const x=f.querySelector('.'+b.dataset.afopen);x.hidden=false;b.hidden=true;(x.querySelector('input:not([type=hidden]),button')||x).focus()});
  }
  function addForm(){
    return `<form class="sh-form" id="shAdd">${copyForm({},variants,st.variant)}</form>`;
  }
  // paquet des exemplaires (briefs fiche-roue-gradees.md puis roue-pile-boucle.md) : un exemplaire gradé dans son boîtier ; un seul exemplaire non gradé → image seule
  function hero(cs){
    const img=()=>imgTag(card.image,card.setId,card.localId,card.name,'high','cimg sh-img',lang);
    const zoom=`<button type="button" class="sh-zoom" aria-label="${esc(t('fs_open'))}" title="${esc(t('fs_open'))}"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M15 4h5v5M9 20H4v-5M20 4l-6 6M4 20l6-6"/></svg></button>`;
    if(!(cs.length>1||cs.some(c=>c.grade?.co)))return `<div class="sh-imgw">${img()}${zoom}</div>`;
    const slides=cs.map(c=>`<div class="sh-slide" data-slide="${c.uid}" data-lbl="${esc(c.grade?.co?gradeStr(c):c.cond||'NM')}">${c.grade?.co?`<div class="slab-f" data-co="${esc(c.grade.co)}"><div class="slab-l"><span class="lflag">${
      FLAGS[lang]}</span><span class="slab-g">${esc(gradeStr(c))}</span></div><div class="img">${img()}</div></div>`:img()}</div>`).join('');
    // sous le paquet, comme la maquette choisie : ‹ points · note et compteur › (capture du 8 déc. : flèches sur les côtés, carte petite)
    const nav=cs.length>1?`<div class="sh-pnav"><button type="button" class="sh-nav sh-prev" data-roue="-1" aria-label="${esc(t('prev_copy'))}" title="${esc(t('prev_copy'))}"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg></button>${
      ''}<div class="sh-pmid">${cs.length<=10?`<div class="sh-dots" aria-hidden="true">${cs.map(()=>'<i></i>').join('')}</div>`:''}<button type="button" class="sh-pline sh-ensbtn" aria-haspopup="dialog" aria-describedby="shHint" title="${esc(t('ens_open'))}">${
      ''}<span aria-live="polite"><b class="sh-plbl"></b> · <span class="sh-cnt"></span></span><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" ${
      ''}stroke-width="2.2" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="4" width="6.5" height="6.5" rx="1.5"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1.5"/>${
      ''}<rect x="4" y="13.5" width="6.5" height="6.5" rx="1.5"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.5"/></svg></button></div>${
      ''}<button type="button" class="sh-nav sh-next" data-roue="1" aria-label="${esc(t('next_copy'))}" title="${esc(t('next_copy'))}"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg></button></div><p class="sh-hint sh-phint" id="shHint">${t('order_hint')}</p>`:'';
    return `<div class="sh-imgw"><div class="sh-roue" tabindex="0" role="group" aria-label="${esc(t('copies_wheel'))}">${slides}</div>${zoom}</div>${nav}`;
  }
  const curCopy=cs=>cs.find(c=>c.uid===(st.slide||st.focus))||cs[0];   // l'exemplaire du dessus du paquet
  // vue d'ensemble (brief fiche-onglets.md, étape 2) : tous les exemplaires en grille, glisser pour ranger, toucher pour afficher
  function ensView(cs,nOwn,tot){
    const cur=curCopy(cs).uid;
    const it=c=>{const v=entryValue(c),on=c.uid===cur;
      return `<button type="button" class="sh-ens-it${on?' on':''}" data-ens="${c.uid}"${on?' aria-current="true"':''} aria-describedby="shEnsHint" ${
        ''}aria-keyshortcuts="Alt+ArrowLeft Alt+ArrowRight Alt+ArrowUp Alt+ArrowDown"><span class="sh-ens-img"${c.grade?.co?` data-co="${esc(c.grade.co)}"`:''}>${
        imgTag(card.image,card.setId,card.localId,card.name,'low','cimg',lang)}</span>${
        c.grade?.co?`<span class="gbadge" data-co="${esc(c.grade.co)}">${esc(gradeStr(c))}</span>`:`<span>${esc(c.cond||'NM')}${(c.qty||1)>1?` ×${c.qty}`:''}</span>`}${
        ''}<span class="sh-ens-v money">${v!=null?fmtEur(v*(c.qty||1)):'—'}</span></button>`};
    return `<div class="sh-ens" role="dialog" aria-modal="true" aria-labelledby="shEnsT"><div class="sh-ens-box">
      <div class="sh-ens-head"><div><h2 id="shEnsT">${t('my_copies')} (${nOwn})</h2>${tot?`<div class="sh-ens-tot money">${t('own_tot',{v:fmtEur(tot)})}</div>`:''}</div>${
        ''}<button type="button" class="btn primary sh-ens-ok">${t('ens_ok')}</button></div>
      <p class="sh-hint" id="shEnsHint">${t('ens_hint')}</p>
      <div class="sh-ens-grid">${cs.map(it).join('')}</div>
    </div></div>`;
  }
  function draw(){
    const cs=copies(),w=wishE(),nOwn=cs.reduce((a,x)=>a+(x.qty||1),0);
    const tot=cs.reduce((a,x)=>{const v=entryValue(x);return v!=null?a+v*(x.qty||1):a},0);
    const scroller=document.getElementById('ov'),keep=scroller?scroller.scrollTop:0;
    const tabbed=cs.length>0;st.tab=st.tab||'copy';   // carte non possédée : pas d'onglet « Cet exemplaire », le marché directement
    // alerte de prix d'une carte possédée (lot 3b, choix du 17 déc.) : dans « Marché », enregistrée sur l'exemplaire du dessus du paquet ;
    // une alerte déjà posée sur un autre exemplaire est montrée et modifiée là où elle est
    const al=cs.find(x=>x.alert)?.alert;
    const mkt=`${priceHero()}
        ${tabbed?`<div class="sh-alrow"><span>🔔 ${t('alert_cfg')}</span><button type="button" class="linkbtn" id="shAlertOwn">${
          al?(settings.hidePrices?t('al_active'):`${al.dir==='below'?'≤':'≥'} ${fmtEur(al.price)}`):t('al_set')}</button></div>`:''}
        ${w?gcWishBlock(w):''}
        ${w?`<div class="sh-wish"><span>${HEART}${t('in_wish')}</span><button type="button" class="linkbtn sh-prio ${w.prio?'on':''}" id="shPrio">${w.prio?'★':'☆'} ${t('prio')}</button><button type="button" class="linkbtn" id="shAlert">🔔 ${w.alert?(settings.hidePrices?t('al_active'):`${w.alert.dir==='below'?'≤':'≥'} ${fmtEur(w.alert.price)}`):t('al_short')}</button></div>`:''}`;
    m.setAttribute('aria-labelledby','shName');   // the window is announced by the card name
    m.innerHTML=`<button class="iconbtn mclose" id="mclose" aria-label="${t('close')}">✕</button>
    <div class="sh ${compact?'compact':''}">
      <div class="sh-head">
        <h1 class="sh-name" id="shName">${esc(card.name)} <span class="sh-flag">${FLAGS[lang]}</span></h1>
        <div class="sh-meta">${[esc(card.setName),esc(num),card.rarity?(plainRarity.test(card.rarity)?'':'★ ')+esc(card.rarity):''].filter(Boolean).join(' · ')}${
          isReprintSet(card.setId)?` <span class="sh-chip r">♻ ${t('reprint_short')}</span>`:''}${any?.manualCard?` <span class="sh-chip man">✎ ${t('man_tag')}</span>`:''}</div>
        ${nOwn?`<div class="sh-own">${t('own_n',{n:nOwn})}${tot?`<span class="money"> · ${t('own_tot',{v:fmtEur(tot)})}</span>`:''}</div>`:''}
      </div>
      <div class="sh-hero">${hero(cs)}</div>
      <div class="sh-main">
        ${tabbed?`<div class="sh-tabs" role="tablist" aria-label="${esc(t('sh_tabs'))}">${[['copy','tab_copy','shPanC'],['mkt','tab_mkt','shPanM']].map(([k,l,pn])=>
          `<button type="button" role="tab" class="sh-tab" id="shTab_${k}" data-tab="${k}" aria-controls="${pn}" aria-selected="${st.tab===k}" tabindex="${st.tab===k?0:-1}">${t(l)}</button>`).join('')}</div>
        <div class="sh-tabp sh-cur" role="tabpanel" id="shPanC" aria-labelledby="shTab_copy"${st.tab==='mkt'?' hidden':''}>${copyRow(curCopy(cs))}</div>
        <div class="sh-tabp" role="tabpanel" id="shPanM" aria-labelledby="shTab_mkt"${st.tab==='mkt'?'':' hidden'}>${mkt}</div>`:mkt}
        ${st.addOpen?`<div class="sh-sec" id="shAddSec">${cs.length?t('add_copy'):t('add_btn')}</div>${addForm()}`:''}
      </div>
    </div>
    <div class="sheet-cta" ${st.editing?'hidden':''}>
      <button type="button" class="btn cta-wish ${w?'on':''}" id="shWish" ${!d&&!w?'disabled':''} aria-label="${esc(t(w?'wish_remove':'add_wish_btn'))}" title="${esc(t(w?'wish_remove':'add_wish_btn'))}">${HEART}<span class="cta-lbl">${t(w?'in_wish':'cta_wish')}</span></button>
      <button type="button" class="btn primary cta-add" id="shCta">＋ ${t(st.addOpen?'add_btn':'add_copy')}</button>
    </div>${st.ens&&cs.length>1?ensView(cs,nOwn,tot):''}`;
    if(scroller)scroller.scrollTop=keep;
    bind();
  }
  function bind(){bindTop();bindRest()}
  function bindTop(){
    m.querySelector('#mclose').onclick=closeModal;
    const full=()=>openImageFull(imgTag(card.image,card.setId,card.localId,card.name,'high','fsimg',lang));
    m.querySelector('.sh-zoom').onclick=full;m.querySelectorAll('.sh-img').forEach(i=>i.addEventListener('click',full));
    const roue=m.querySelector('.sh-roue');
    if(roue)bindPile(roue);
    bindEns();
    const tl=m.querySelector('.sh-tabs');
    if(tl){const tb=[...tl.querySelectorAll('[role=tab]')];
      const sel=b=>{st.tab=b.dataset.tab;tb.forEach(x=>{const on=x===b;x.setAttribute('aria-selected',on);x.tabIndex=on?0:-1;document.getElementById(x.getAttribute('aria-controls')).hidden=!on});fixCopyH()};
      tb.forEach(b=>b.onclick=()=>sel(b));fixCopyH();
      tl.addEventListener('keydown',e=>{if(e.key==='ArrowLeft'||e.key==='ArrowRight'||e.key==='Home'||e.key==='End'){e.preventDefault();
        const n=tb.length,i=tb.indexOf(document.activeElement),j=e.key==='Home'?0:e.key==='End'?n-1:(i+(e.key==='ArrowRight'?1:-1)+n)%n;sel(tb[j]);tb[j].focus()}})}
    bindPrice();
    const al=m.querySelector('#shAlert');if(al)al.onclick=()=>openAlertSheet(wishE().uid);
    const ao=m.querySelector('#shAlertOwn');if(ao)ao.onclick=()=>{const cs=copies();openAlertSheet((cs.find(x=>x.alert)||curCopy(cs)).uid)};
    const pr=m.querySelector('#shPrio');if(pr)pr.onclick=()=>{const w=wishE();w.prio=!w.prio;w.upd=Date.now();saveCollection();render();draw()};
  }
  // paquet qui boucle (brief roue-pile-boucle.md) : la carte du dessus suit le doigt ; jetée, elle repasse sous le paquet.
  // pos = rang de la carte du dessus (réel pendant le geste) ; d = place d'une carte dans le paquet : 0 dessus … n-1 fond,
  // entre n-1 et n : carte jetée sur le côté (1re moitié) puis glissée sous le paquet (2de moitié).
  function bindPile(roue){
    const sl=[...roue.children],n=sl.length,imgw=roue.parentElement,mod=x=>((x%n)+n)%n,R=Math.min(n-1,3);   // 3 cartes au plus derrière
    const reduce=()=>window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    let pos=Math.max(0,sl.findIndex(x=>x.dataset.slide===(st.slide||st.focus))),raf=0,shown=-1,g=null;
    const W=()=>roue.offsetWidth||250;
    const pose=(r,w)=>({x:r*w*0.065,y:r*w*0.055,s:1-0.07*r,rot:0,b:1-0.2*r});   // rang r derrière la carte du dessus
    const paint=()=>{
      const w=W(),top=mod(Math.round(pos));
      sl.forEach((el,i)=>{
        const d=n>1?mod(i-pos):0;let p,z,op=1;
        if(d<=n-1){p=pose(Math.min(d,R),w);z=Math.round((n-d)*10)+10;op=d>R?Math.max(0,R+1-d):1}
        else{const s=n-d,out={x:-w*1.25,y:-w*0.08,s:1,rot:-18,b:1};
          if(s<0.5){const u=1-Math.pow(1-s/0.5,2);p={x:out.x*u,y:out.y*u,s:1,rot:out.rot*u,b:1};z=n*10+30}
          else{const u=(s-0.5)/0.5,e=u*u*(3-2*u),bk=pose(R,w),L=k=>out[k]+(bk[k]-out[k])*e;p={x:L('x'),y:L('y'),s:L('s'),rot:L('rot'),b:L('b')};z=0;op=n-1>R?1-e:1}}
        el.style.transform=d===0?'none':`translate(${p.x.toFixed(1)}px,${p.y.toFixed(1)}px) rotate(${p.rot.toFixed(2)}deg) scale(${p.s.toFixed(4)})`;
        el.style.zIndex=z;el.style.opacity=op<1?op.toFixed(3):'';el.style.filter=p.b<0.999?`brightness(${p.b.toFixed(3)})`:'';
        const on=i===top;el.classList.toggle('top',on);on?el.removeAttribute('aria-hidden'):el.setAttribute('aria-hidden','true');
      });
      if(top!==shown){shown=top;const c=m.querySelector('.sh-cnt'),lb=m.querySelector('.sh-plbl');if(c)c.textContent=`${top+1} / ${n}`;if(lb)lb.textContent=sl[top].dataset.lbl;
        m.querySelectorAll('.sh-dots i').forEach((x,k)=>x.classList.toggle('on',k===top));
        const cur=m.querySelector('.sh-cur'),u=sl[top].dataset.slide,cp=copies().find(x=>x.uid===u);
        if(cur&&!st.editing&&cur.firstElementChild?.dataset.copy!==u)if(cp){cur.innerHTML=copyRow(cp);bindRow()}
        const sf=sl[top].querySelector('.slab-f');imgw.style.setProperty('--glow',sf?getComputedStyle(sf).getPropertyValue('--gf').trim()||'var(--accent)':'var(--accent)')}
    };
    const settle=()=>{pos=Math.round(pos);paint();st.slide=sl[mod(pos)].dataset.slide};
    const go=t=>{cancelAnimationFrame(raf);if(reduce()){pos=t;settle();return}
      const p0=pos,t0=performance.now(),tick=now=>{const k=Math.min(1,(now-t0)/320);pos=p0+(t-p0)*(1-Math.pow(1-k,3));paint();
        if(k<1)raf=requestAnimationFrame(tick);else{pos=t;settle()}};raf=requestAnimationFrame(tick)};
    paint();
    if(n<2)return;
    let hold=0;
    m.querySelector('.sh-ensbtn')?.addEventListener('click',openEns);
    roue.addEventListener('contextmenu',e=>e.preventDefault());   // pas de menu d'appui long du navigateur
    roue.addEventListener('click',e=>{if(Date.now()-(st.holdAt||0)<800){e.stopPropagation();e.preventDefault()}},true);   // pas d'image en grand après un appui long
    m.querySelectorAll('[data-roue]').forEach(b=>b.onclick=()=>go(Math.round(pos)+ +b.dataset.roue));
    roue.addEventListener('keydown',e=>{if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();go(Math.round(pos)+(e.key==='ArrowRight'?1:-1))}});
    roue.addEventListener('dragstart',e=>e.preventDefault());   // image glissée par la souris
    // geste horizontal seulement : un glissé vertical laisse défiler la fiche (touch-action: pan-y)
    roue.addEventListener('pointerdown',e=>{if(e.button>0)return;cancelAnimationFrame(raf);
      g={x:e.clientX,y:e.clientY,p:pos,lx:e.clientX,lt:e.timeStamp,vx:0,on:false,id:e.pointerId};
      clearTimeout(hold);hold=setTimeout(()=>{hold=0;if(!g||g.on)return;g=null;settle();st.holdAt=Date.now();try{navigator.vibrate?.(12)}catch(_){}openEns()},400)});
    roue.addEventListener('pointermove',e=>{if(!g)return;const dx=e.clientX-g.x,dy=e.clientY-g.y;
      if(!g.on){if(Math.abs(dx)<8&&Math.abs(dy)<8)return;clearTimeout(hold);if(Math.abs(dy)>Math.abs(dx)){g=null;settle();return}
        g.on=true;try{roue.setPointerCapture(g.id)}catch(_){}}   // doigt capturé : le toucher de l'image (agrandir) n'est pas déclenché
      const dt=e.timeStamp-g.lt;if(dt>0)g.vx=(e.clientX-g.lx)/dt;g.lx=e.clientX;g.lt=e.timeStamp;pos=g.p-dx/W();paint()});
    const end=()=>{clearTimeout(hold);const was=g;g=null;if(!was)return;if(!was.on){if(pos!==Math.round(pos))settle();return}
      const b=Math.round(was.p),proj=Math.round(pos-was.vx*160/W());go(Math.max(b-1,Math.min(b+1,proj)))};   // élan : un geste vif suffit, une carte à la fois
    roue.addEventListener('pointerup',end);roue.addEventListener('pointercancel',end);
  }
  // ranger les exemplaires (brief roue-pile-boucle.md) : maintien de 0,4 s sur une ligne, puis glisser ; Alt + ↑ ↓ au clavier
  function moveCopy(from,to){
    const cs=copies();to=Math.max(0,Math.min(cs.length-1,to));
    if(from!==to&&cs[from]){const now=Date.now();cs.splice(to,0,cs.splice(from,1)[0]);cs.forEach((c,i)=>{if(c.ord!==i){c.ord=i;c.upd=now}});saveCollection();render()}
    draw();
  }
  function openEns(){st.ens=true;st.ensTop=0;draw()}
  function closeEns(){st.ens=false;draw();m.querySelector('.sh-ensbtn')?.focus()}
  function markEns(){m.querySelectorAll('[data-ens]').forEach(x=>{const on=x.dataset.ens===st.slide;x.classList.toggle('on',on);on?x.setAttribute('aria-current','true'):x.removeAttribute('aria-current')})}
  function bindEns(){
    const v=m.querySelector('.sh-ens');if(!v)return;
    const grid=v.querySelector('.sh-ens-grid'),items=()=>[...grid.children];let g=null;
    grid.scrollTop=st.ensTop||0;grid.addEventListener('scroll',()=>{st.ensTop=grid.scrollTop});
    (v.querySelector('.sh-ens-it.on')||items()[0])?.focus({preventScroll:true});
    v.querySelector('.sh-ens-ok').onclick=closeEns;
    v.addEventListener('keydown',e=>{
      if(e.key==='Escape'){e.preventDefault();e.stopPropagation();closeEns();return}
      if(e.key==='Tab'){const f=[...v.querySelectorAll('button')],i=f.indexOf(document.activeElement);   // le focus reste dans la fenêtre
        if(e.shiftKey&&i<=0){e.preventDefault();f[f.length-1].focus()}else if(!e.shiftKey&&i===f.length-1){e.preventDefault();f[0].focus()}return}
      const it=e.target.closest('[data-ens]'),dk={ArrowLeft:-1,ArrowRight:1,ArrowUp:-3,ArrowDown:3}[e.key];if(!it||dk==null)return;
      e.preventDefault();const all=items(),i=all.indexOf(it),u=it.dataset.ens;
      if(e.altKey){moveCopy(i,i+Math.sign(dk));m.querySelector(`[data-ens="${u}"]`)?.focus();return}
      all[Math.max(0,Math.min(all.length-1,i+dk))].focus()});
    grid.addEventListener('click',e=>{const it=e.target.closest('[data-ens]');if(!it||Date.now()-(st.ensDrop||0)<400)return;st.slide=it.dataset.ens;markEns()});
    grid.addEventListener('contextmenu',e=>e.preventDefault());grid.addEventListener('dragstart',e=>e.preventDefault());
    // glisser pour ranger ; au doigt, si la grille défile, un court maintien (0,25 s) d'abord pour ne pas gêner le défilement
    grid.addEventListener('pointerdown',e=>{const it=e.target.closest('[data-ens]');if(!it||e.button>0)return;
      g={it,x:e.clientX,y:e.clientY,id:e.pointerId,t:e.timeStamp,on:false,hold:e.pointerType==='touch'&&grid.scrollHeight>grid.clientHeight+1}});
    grid.addEventListener('pointermove',e=>{if(!g||e.pointerId!==g.id)return;
      if(!g.on){if(Math.hypot(e.clientX-g.x,e.clientY-g.y)<8)return;if(g.hold&&e.timeStamp-g.t<250){g=null;return}
        g.on=true;g.from=items().indexOf(g.it);const r=g.it.getBoundingClientRect();g.ox=g.x-r.left;g.oy=g.y-r.top;g.it.classList.add('lift');
        try{grid.setPointerCapture(g.id)}catch(_){}try{navigator.vibrate?.(12)}catch(_){}}
      g.it.style.transform='';const all=items();let k=all.indexOf(g.it),bd=1e9;
      all.forEach((x,j)=>{const r=x.getBoundingClientRect(),d=Math.hypot(r.left+r.width/2-e.clientX,r.top+r.height/2-e.clientY);if(d<bd){bd=d;k=j}});
      const cur=all.indexOf(g.it);if(k!==cur)grid.insertBefore(g.it,k>cur?all[k].nextSibling:all[k]);   // la carte prend la place visée, les autres s'écartent
      const r=g.it.getBoundingClientRect();g.it.style.transform=`translate(${e.clientX-g.ox-r.left}px,${e.clientY-g.oy-r.top}px) scale(1.05)`});
    const end=()=>{const was=g;g=null;if(!was||!was.on)return;st.ensDrop=Date.now();moveCopy(was.from,items().indexOf(was.it))};
    grid.addEventListener('pointerup',end);grid.addEventListener('pointercancel',end);
    grid.addEventListener('touchmove',e=>{if(g&&g.on)e.preventDefault()},{passive:false});   // carte soulevée : la grille ne défile pas
  }
  function bindPrice(){
    const re=()=>{const ph=m.querySelector('.sh-price');if(ph){ph.outerHTML=priceHero();bindPrice()}};
    const ci=m.querySelector('#chkInfo');if(ci)ci.onclick=()=>{st.chkInfo=!st.chkInfo;const box=m.querySelector('.sh-chkmsg');box.hidden=!st.chkInfo;ci.setAttribute('aria-expanded',st.chkInfo)};
    const me=m.querySelector('#myEdit');if(me)me.onclick=()=>{st.myEdit=true;re();m.querySelector('#myForm input[name=v]')?.focus()};
    const mc=m.querySelector('#myClear');if(mc)mc.onclick=()=>{clearMy();draw();toast(t('my_cleared'))};
    const mf=m.querySelector('#myForm');
    if(mf){mf.querySelectorAll('[data-src]').forEach(b=>b.onclick=()=>{mf.src.value=b.dataset.src;mf.querySelectorAll('[data-src]').forEach(x=>x.classList.toggle('on',x===b))});
      mf.querySelector('#myCancel').onclick=()=>{st.myEdit=false;re()};
      mf.onsubmit=ev=>{ev.preventDefault();const v=parseFloat(String(mf.v.value).replace(',','.'));if(!(v>0))return;setMy(Math.round(v*100)/100,mf.src.value);st.myEdit=false;draw();toast(t('my_saved'))}}
    const det=m.querySelector('.sh-pdet');
    det?.querySelectorAll('.sh-links a').forEach(a=>a.addEventListener('click',e=>e.stopPropagation()));
    if(det)det.addEventListener('toggle',()=>{st.detOpen=det.open});
    const hb=m.querySelector('#shHist');if(hb)hb.onclick=()=>{st.histOpen=!st.histOpen;re()};
    const hp=m.querySelector('.sh-hist');if(hp)bindHistPanel(hp,copies().find(x=>x.variant===st.variant)||wishE(),st.variant);
  }
  // « Cet exemplaire » garde la hauteur du plus grand exemplaire : la fiche ne bouge pas quand le paquet tourne (retour du 9 déc., v-180)
  function fixCopyH(){
    const pc=m.querySelector('#shPanC'),cs=copies();if(!pc||pc.hidden||cs.length<2)return;
    const ms=document.createElement('div'),ed=st.editing;ms.className='sh-measure';ms.setAttribute('aria-hidden','true');pc.appendChild(ms);st.editing=null;
    let h=0;cs.forEach(c=>{ms.innerHTML=copyRow(c);h=Math.max(h,ms.offsetHeight)});st.editing=ed;ms.remove();
    pc.style.minHeight=h+'px';
  }
  // l'exemplaire affiché sous le paquet : modifier, retirer 1 (redessiné quand le paquet tourne)
  function bindRow(){
    m.querySelectorAll('.sh-cur [data-edit]').forEach(b=>b.onclick=ev=>{ev.stopPropagation();st.editing=st.editing===b.dataset.edit?null:b.dataset.edit;st.slide=b.dataset.edit;draw();
      m.querySelector('.sh-editor')?.scrollIntoView({block:'nearest',behavior:'smooth'})});
    m.querySelectorAll('.sh-cur [data-gcgo]').forEach(b=>b.onclick=()=>gcOpen(b.dataset.gcgo));
    m.querySelectorAll('.sh-cur [data-rent]').forEach(b=>b.onclick=()=>rentOpen(b.dataset.rent));
    m.querySelectorAll('.sh-cur [data-qdel]').forEach(b=>b.onclick=ev=>{ev.stopPropagation();delCopy(b.dataset.qdel,true)});
  }
  function bindRest(){
    // « Vérifier pour la gradation », en haut de la fiche (6 déc.)
    m.querySelectorAll('[data-gcgo]').forEach(b=>b.onclick=()=>gcOpen(b.dataset.gcgo));
    m.querySelectorAll('[data-rent]').forEach(b=>b.onclick=()=>rentOpen(b.dataset.rent));
    // copies: edit inline
    bindRow();
    const ed=m.querySelector('.sh-editor');
    if(ed){
      bindCopyForm(ed);
      ed.querySelector('[data-cancel]').onclick=()=>{st.editing=null;draw()};
      ed.querySelector('[data-del]').onclick=()=>delCopy(ed.dataset.ed);
      ed.onsubmit=async ev=>{
        ev.preventDefault();
        const c=collection.find(x=>x.uid===ed.dataset.ed);if(!c)return;
        const variantChanged=ed.variant.value!==c.variant;
        Object.assign(c,{variant:ed.variant.value,cond:ed.cond.value,qty:Math.max(1,parseInt(ed.qty.value)||1),buy:parseFloat(String(ed.buy.value).replace(',','.'))||0,date:ed.date.value,notes:ed.notes.value.trim(),upd:Date.now(),...readExtra(ed,c)});
        if(variantChanged){c.hist=[];const p=priceFor(c.variant);if(p){c.price=p;pushHistory(c)}}   // nouvelle version : nouvelle série
        saveCollection();render();st.editing=null;draw();
        const hits=checkAlerts(false);toast(hits.length?'🔔 '+t('alert_toast',{n:hits.length}):t('saved'));
      };
    }
    // add form
    const f=m.querySelector('#shAdd');
    if(f){bindCopyForm(f);f.addEventListener('pick',e=>{if(e.detail.name==='variant'){st.variant=e.detail.val;const ph=m.querySelector('.sh-price');if(ph){ph.outerHTML=priceHero();bindPrice()}}});f.onsubmit=ev=>{ev.preventDefault();addNow()}}
    m.querySelector('#shCta').onclick=()=>{
      if(!st.addOpen){st.addOpen=true;st.editing=null;draw();const sec=m.querySelector('#shAddSec');sec?.scrollIntoView({block:'start',behavior:'smooth'});return}
      addNow();
    };
    m.querySelector('#shWish').onclick=()=>{
      const w=wishE();
      if(w){deleted[w.uid]=Date.now();LS.set('pf_deleted',deleted);collection=collection.filter(x=>x!==w);saveCollection();render();draw();
        toast(t('wish_removed',{n:card.name}),{label:t('undo'),fn:()=>{delete deleted[w.uid];LS.set('pf_deleted',deleted);w.upd=Date.now();collection.push(w);saveCollection();render();if(m.isConnected)draw()}});return}
      if(!d)return;
      collection.push(entryFromDetail(d,lang,{status:'wish',variant:st.variant}));saveCollection();render();draw();toast(t('wish_added',{n:card.name}));
    };
  }
  function delCopy(cid,one){
    const c=collection.find(x=>x.uid===cid);if(!c)return;
    // trash icon on a ×2+ line removes a single copy; the editor's Delete button removes the whole line
    if(one&&(c.qty||1)>1){c.qty--;c.upd=Date.now();saveCollection();render();draw();
      toast(t('deleted_one',{n:card.name}),{label:t('undo'),fn:()=>{c.qty++;c.upd=Date.now();saveCollection();render();if(m.isConnected)draw()}});return}
    deleted[c.uid]=Date.now();LS.set('pf_deleted',deleted);collection=collection.filter(x=>x!==c);saveCollection();render();
    st.editing=null;if(!copies().length)st.addOpen=true;draw();
    toast(t('deleted_n',{n:card.name}),{label:t('undo'),fn:()=>{delete deleted[c.uid];LS.set('pf_deleted',deleted);c.upd=Date.now();collection.push(c);saveCollection();render();if(m.isConnected){st.addOpen=false;draw()}}});
  }
  function addNow(){
    const f=m.querySelector('#shAdd');if(!f)return;
    const variant=f.variant.value;
    const e={uid:uid(),cardId:id,lang,name:card.name,setId:card.setId,setName:card.setName,localId:card.localId,official:card.off||null,
      rarity:card.rarity,image:card.image,variant,cond:f.cond.value,qty:Math.max(1,parseInt(f.qty.value)||1),
      buy:parseFloat(String(f.buy.value).replace(',','.'))||0,date:f.date.value,status:'owned',notes:f.notes.value.trim(),added:Date.now(),
      price:priceFor(variant),tcp:d?.pricing?.tcgplayer||null,hist:[],upd:Date.now(),...readExtra(f)};
    if(st.pendingMy?.variant===variant)e.myPrice={v:st.pendingMy.v,est:st.pendingMy.est,src:st.pendingMy.src,d:st.pendingMy.d};
    pushHistory(e);
    const plain=x=>!x.buy&&!x.grade&&!x.manual&&!x.alert&&!x.notes;
    const same=plain(e)&&collection.find(x=>x.cardId===e.cardId&&x.lang===e.lang&&x.variant===e.variant&&x.cond===e.cond&&x.status==='owned'&&plain(x));
    if(same){same.qty+=e.qty;same.price=e.price;same.upd=Date.now();pushHistory(same)}else collection.push(e);
    const added=same||e;
    // got it: the card leaves the wishlist
    const w=wishE();let msg=t('added',{n:card.name});
    if(w){deleted[w.uid]=Date.now();LS.set('pf_deleted',deleted);collection=collection.filter(x=>x!==w);msg=t('added_from_wish',{n:card.name})}
    saveCollection();closeModal();render();
    // ajoutée après un scan : « Vérifier son centrage ? » à la place du message (6 déc.)
    if(!(st.fromScan&&gcAskAfterScan(added.uid,msg)))toast(msg);
    const hits=checkAlerts(false);if(hits.length)toast('🔔 '+t('alert_toast',{n:hits.length}));
  }
  draw();
}
const getCss=v=>getComputedStyle(document.documentElement).getPropertyValue(v).trim();

