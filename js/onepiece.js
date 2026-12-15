'use strict';
/* ============ One Piece (OPTCG API: English data, TCGplayer prices; every version — parallel, alternate art, manga — is its own card) ============ */
const OPAPI='https://optcgapi.com/api';
const OP_RAR={L:['Leader','Leader'],C:['Commune','Common'],UC:['Peu commune','Uncommon'],R:['Rare','Rare'],SR:['Super rare','Super rare'],SEC:['Secrète','Secret rare'],SP:['Spéciale','Special'],TR:['Trésor','Treasure rare'],P:['Promo','Promo']};
const opRar=r=>(OP_RAR[r]||[r,r])[settings.lang==='fr'?0:1];
const opVer=c=>{const n=c.n||'';return /\(Manga\)/i.test(n)?'manga':/\(Alternate Art\)/i.test(n)?'alt':/\(Parallel\)/i.test(n)?'par':/\((?:SP|Special)\)/i.test(n)?'sp':/_p\d/.test(c.i||'')&&c.s!=='PROMO'?'par':''};   // promo versions (_p1…) are stamps / events, not parallels
const opName=n=>String(n||'').replace(/\s*\((?:\d{3}|(?:OP|EB|ST|PRB)\d{2}-\d{3}|P-\d{3}|Parallel|Alternate Art|Manga|SP|Special)\)/gi,'').replace(/\s+/g,' ').trim();
// nicknames (French and English) → the name printed on the cards, so « Barbe Blanche » finds Edward Newgate
const OP_ALIAS=[[['barbe blanche','whitebeard','shirohige'],'edward newgate'],[['barbe noire','blackbeard','kurohige'],'marshall d teach'],[['big mom'],'charlotte linlin'],
  [['chapeau de paille','straw hat','mugiwara','nika','gear 5','gear five'],'monkey d luffy'],[['roux','red haired','red-haired','akagami'],'shanks'],[['poings ardents','fire fist','hiken'],'portgas d ace'],
  [['roi des pirates','pirate king'],'gol d roger'],[['oeil de faucon','œil de faucon','hawk eyes','hawkeyes'],'dracule mihawk'],[['chasseur de pirates','pirate hunter'],'roronoa zoro'],
  [['jambe noire','black leg'],'sanji'],[['chatte voleuse','cat burglar'],'nami'],[['roi des ames','roi des âmes','soul king'],'brook'],[['enfant du demon','enfant du démon','devil child'],'nico robin'],
  [['joker','dofla'],'donquixote doflamingo'],[['mr 0','mr. 0'],'crocodile'],[['chirurgien de la mort','surgeon of death'],'trafalgar law'],[['phenix','phénix','phoenix'],'marco'],
  [['akainu'],'sakazuki'],[['aokiji'],'kuzan'],[['kizaru'],'borsalino'],[['fujitora'],'issho'],[['ryokugyu'],'aramaki'],[['le heros','le héros','the hero'],'monkey d garp'],[['revolutionnaire','révolutionnaire','revolutionary'],'monkey d dragon'],
  [['sogeking','god usopp'],'usopp'],[['kaidou'],'kaido'],[['tony tony','chopper'],'tony tony chopper']];
const opAliasTargets=q=>q.length<3?[]:OP_ALIAS.filter(([ks])=>ks.some(k=>{const kn=norm(k);return kn.includes(q)||q.includes(kn)})).map(([,v])=>v);
let opIdx=null,opLoading=null;
const opVerOfId=id=>{const c=opIdx&&String(id).startsWith('op:')?opIdx.cards.find(x=>x.i===String(id).slice(3)):null;return c?opVer(c):''};
async function loadOpIndex(force){
  if(opIdx&&!force)return opIdx;
  if(opLoading)return opLoading;
  opLoading=(async()=>{
    const cached=await idb.get('op_index');
    if(!force&&cached&&cached.v===2&&Date.now()-cached.ts<INDEX_TTL){opIdx=cached;return cached}
    try{
      const get=u=>fetch(OPAPI+u).then(r=>{if(!r.ok)throw new Error(r.status);return r.json()});
      // promos are a bonus: if the source doesn't serve them (it didn't on 22 Nov.), the sets still load
      const promo=Promise.race([get('/allPromoCards/'),new Promise((_,j)=>setTimeout(()=>j(new Error('timeout')),9000))]).catch(()=>null);
      const [sets,cards,promos]=await Promise.all([get('/allSets/'),get('/allSetCards/'),promo]);
      if(Array.isArray(promos)&&promos.length){sets.push({set_id:'PROMO',set_name:t('op_promos')});cards.push(...promos.map(c=>({...c,set_id:'PROMO',set_name:t('op_promos')})))}
      const order={};sets.forEach((s,i)=>order[s.set_id]=i);
      const list=cards.filter(c=>c&&c.card_image_id).map(c=>({i:c.card_image_id,n:c.card_name||'',s:c.set_id,sn:c.set_name||c.set_id,l:c.card_set_id||c.card_image_id,r:c.rarity||'',p:c.market_price!=null?+c.market_price:null,im:c.card_image||'',t:c.card_type||'',c:c.card_color||''}));
      const data={v:2,ts:Date.now(),cards:list,sets:sets.map((s,i)=>({id:s.set_id,n:s.set_name,o:s.set_id==='PROMO'?-1:i,count:list.filter(c=>c.s===s.set_id).length})).filter(s=>s.count)};
      idb.set('op_index',data);opIdx=data;return data;
    }catch(e){if(cached&&cached.v>=1){opIdx=cached;return cached}throw e}
    finally{opLoading=null}
  })();
  return opLoading;
}
function opToDetail(c){const v=opVer(c);return{id:'op:'+c.i,localId:c.l,name:opName(c.n),nameEn:opName(c.n),image:c.im,rarity:opRar(c.r)+(v?' · '+t('opv_'+v):''),illustrator:'',
  set:{id:c.s,name:c.sn,cardCount:{official:null}},variants:{normal:true},pricing:{tcgplayer:{normal:c.p>0?{marketPrice:c.p}:null}}}}
async function opDetail(id){const d=await loadOpIndex();const c=d.cards.find(x=>x.i===id.slice(3));if(!c)throw new Error('404');return opToDetail(c)}
// card number printed at the bottom right (OP09-118, ST01-012, EB01-061, PRB01-001, P-001)
const OP_NUM=/\b((?:OP|EB|ST|PRB)\s?\d{2}|P)\s?[-–—]\s?(\d{3})\b/i;
function parseOpNum(texts){for(const tx of texts){const m=String(tx).toUpperCase().replace(/[O](?=\d)/g,'0').replace(/0P/g,'OP').match(OP_NUM);if(m)return m[1].replace(/\s/g,'')+'-'+m[2]}return ''}
let opSearch={q:'',set:'',rar:'',special:false,sort:'num',page:1};let opOpen=false;
function viewAddOp(m){
  const lang=GAMES.op.langs.includes(settings.opLang)?settings.opLang:(settings.lang==='fr'?'fr':'en');
  const S=opSearch;
  const SRCH='<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>';
  const CAM='<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 8h3l2-3h6l2 3h3a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z"/><circle cx="12" cy="13" r="3.5"/></svg>';
  m.innerHTML=`<h1 class="hide-m">${t('add_title')}</h1>
  <div class="add-top">${gamePicker()}<div class="seg langseg" role="group" aria-label="${esc(t('card_lang'))}">${GAMES.op.langs.map(l=>`<button data-ol="${l}" class="${l===lang?'on':''}">${FLAGS[l]} ${LANG_NAMES[l]}</button>`).join('')}</div></div>
  <div class="cfilters afilters">
    <div class="cf-row">
      <div class="searchbox scanbox">${SRCH}<input maxlength="100" type="text" class="bigsearch" id="oq" placeholder="${esc(t('op_ph'))}" value="${
          esc(S.q)}" autocomplete="off" enterkeyhint="search"><button type="button" class="sclear" aria-label="${esc(t('clear_search'))}" title="${
          esc(t('clear_search'))}" hidden><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><path d="M6 6l12 12M18 6L6 18"/></svg></button><label class="scanic" title="${
          esc(t('scan_title'))}" aria-label="${esc(t('scan_title'))}">${
          CAM}<input type="file" accept="image/*" id="oScan" hidden></label></div>
      <button type="button" class="btn cf-toggle ${opOpen?'on':''}" id="ofToggle" aria-expanded="${opOpen}"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/></svg><span class="cf-count" id="ofCount"></span></button>
    </div>
    <div class="cf-panel ${opOpen?'open':''}" id="ofPanel">
      <select id="oset" aria-label="${t('set')}"><option value="">${t('all_sets')}</option></select>
      <select id="osort" aria-label="${t('sort_label')}">${[['num',t('ss_num_asc')],['price',t('ss_price')],['new',t('ss_newest')]].map(([k,l])=>`<option value="${k}" ${S.sort===k?'selected':''}>${l}</option>`).join('')}</select>
      <select id="orar" aria-label="${t('rarity')}"><option value="">${t('mg_rar_all')}</option>${['SEC','SR','L','R','UC','C','SP','TR','P'].map(r=>`<option value="${r}" ${S.rar===r?'selected':''}>${opRar(r)}</option>`).join('')}</select>
      <button type="button" class="chip ${S.special?'on':''}" id="ospec" aria-pressed="${S.special}" title="${esc(t('op_special_hint'))}">★ ${t('mg_special')}</button>
      <button type="button" class="linkbtn af-reset" id="ofReset">↺ ${t('f_reset')}</button>
    </div>
  </div>
  <div id="ores"></div>`;
  bindGamePicker(m);
  const res=m.querySelector('#ores'),oq=m.querySelector('#oq'),oset=m.querySelector('#oset');
  const nF=()=>(S.set?1:0)+(S.rar?1:0)+(S.special?1:0)+(S.sort!=='num'?1:0);
  const updCount=()=>{const n=nF(),c=m.querySelector('#ofCount');c.textContent=n||'';c.style.display=n?'':'none';m.querySelector('#ofReset').style.display=n?'':'none'};updCount();
  m.querySelectorAll('[data-ol]').forEach(b=>b.onclick=()=>{if(b.dataset.ol===lang)return;settings.opLang=b.dataset.ol;saveSettings();render()});
  m.querySelector('#ofToggle').onclick=e=>{opOpen=!opOpen;m.querySelector('#ofPanel').classList.toggle('open',opOpen);e.currentTarget.classList.toggle('on',opOpen);e.currentTarget.setAttribute('aria-expanded',opOpen)};
  if(matchMedia('(hover: hover) and (pointer: fine)').matches)setTimeout(()=>oq.focus(),30);
  const tileOf=c=>({c:{id:'op:'+c.i,n:opName(c.n),l:c.l,s:c.s,i:c.im,tag:opVer(c)?t('opv_'+opVer(c)):''},st:{n:c.sn,off:null}});
  const ready=()=>S.q.trim().length>=2||S.set||S.rar||S.special;
  const filter=d=>{
    const q=norm(S.q.trim()),num=S.q.toUpperCase().replace(/\s/g,'').match(/^((?:OP|EB|ST|PRB)\d{2}|P)?-?(\d{1,3})$/);
    const al=opAliasTargets(q);
    let list=d.cards.filter(c=>(!S.set||c.s===S.set)&&(!S.rar||c.r===S.rar)&&(!S.special||opVer(c)));
    if(q.length>=2){list=list.filter(c=>{if(num){const [a,b]=String(c.l).split('-');return (!num[1]||a===num[1])&&(b||'').endsWith(num[2].padStart(3,'0'))}
      const nn=norm(opName(c.n));return nn.includes(q)||al.some(a=>nn.includes(a))||norm(c.sn).includes(q)||norm(c.l).includes(q)})}
    const ord=Object.fromEntries(d.sets.map(s=>[s.id,s.o]));
    if(S.sort==='price')list.sort((a,b)=>(b.p||0)-(a.p||0));
    else if(S.sort==='new')list.sort((a,b)=>(ord[b.s]??0)-(ord[a.s]??0)||String(a.l).localeCompare(String(b.l))||String(a.i).localeCompare(String(b.i)));
    else list.sort((a,b)=>String(a.l).localeCompare(String(b.l))||String(a.i).localeCompare(String(b.i)));
    return list;
  };
  const draw=async()=>{
    let d;try{d=await loadOpIndex()}catch(_){res.innerHTML=`<div class="empty small"><p>${t('err_net')}</p></div>`;return}
    // rarity list: only the rarities that really exist in the data (no empty « Promo » / « Trésor » choice)
    const orar=m.querySelector('#orar');if(orar&&!orar.dataset.f){orar.dataset.f=1;const have=new Set(d.cards.map(c=>c.r));if(S.rar&&!have.has(S.rar))S.rar='';
      orar.innerHTML=`<option value="">${t('mg_rar_all')}</option>`+['SEC','SR','L','R','UC','C','SP','TR','P'].filter(r=>have.has(r)).map(r=>`<option value="${r}" ${S.rar===r?'selected':''}>${opRar(r)}</option>`).join('');updCount()}
    if(!oset.dataset.f){oset.dataset.f=1;oset.innerHTML=`<option value="">${t('all_sets')}</option>`+[...d.sets].sort((a,b)=>b.o-a.o).map(s=>`<option value="${esc(s.id)}" ${S.set===s.id?'selected':''}>${esc(s.n)} (${esc(s.id)})</option>`).join('')}
    if(!ready()){
      const pr=d.sets.find(s=>s.id==='PROMO'),sets=[...d.sets].filter(s=>s!==pr).sort((a,b)=>b.o-a.o).slice(0,pr?7:8);if(pr)sets.push(pr);   // promos always reachable from the home screen
      res.innerHTML=`<p class="muted small" style="margin:2px 0 14px">${t('op_hint')}</p><h3 class="ah-t">${t('ah_sets')}</h3><div class="ah-sets">${sets.map(s=>`<button class="ah-set" data-oset="${esc(s.id)}"><span>${esc(s.n)}</span><small class="muted">${esc(s.id)} · ${s.count} ${t('ah_cards')}</small></button>`).join('')}</div><p class="muted small" style="margin-top:14px">${t('op_src')}</p>`;
      res.querySelectorAll('[data-oset]').forEach(b=>b.onclick=()=>{S.set=b.dataset.oset;oset.value=S.set;S.page=1;updCount();draw()});return}
    const list=filter(d),shown=list.slice(0,S.page*60);
    if(!list.length){res.innerHTML=`<div class="empty small"><p>${t('op_none')}</p>${nF()?`<button class="btn" id="oNoF">${t('nr_clear')}</button>`:''}</div>`;const nf=res.querySelector('#oNoF');if(nf)nf.onclick=()=>{S.set='';S.rar='';S.special=false;S.sort='num';render()};return}
    res.innerHTML=`${lang!=='en'?`<p class="muted small" style="margin:0 0 6px">${t('op_lang_note')}</p>`:''}<p class="muted small">${t('results',{n:list.length})}</p><div class="grid" id="sgrid">${shown.map(c=>resultTile(tileOf(c),lang)).join('')}</div>${list.length>shown.length?`<button class="btn" id="oMore" style="display:block;margin:14px auto">${t('mg_more')}</button>`:''}`;
    bindTiles(res.querySelector('#sgrid'),lang);
    const mo=res.querySelector('#oMore');if(mo)mo.onclick=()=>{S.page++;draw()};
  };
  let timer;
  const go=()=>{S.q=oq.value;S.page=1;updCount();draw()};
  oq.oninput=()=>{clearTimeout(timer);timer=setTimeout(go,250)};
  searchEase(oq,()=>{clearTimeout(timer);go()});
  oq.onkeydown=ev=>{if(ev.key==='Enter'){ev.preventDefault();clearTimeout(timer);go();oq.blur()}};
  const oDone=q=>{oq.value=q;S.set='';oset.value='';go()};
  m.querySelector('#oScan').onchange=ev=>{const f=ev.target.files[0];ev.target.value='';if(f)scanOp(f,lang,oDone)};
  scanFirstHelp(m.querySelector('#oScan'),'scan_op_tips',src=>scanOp(src,lang,oDone));
  oset.onchange=()=>{S.set=oset.value;go()};
  m.querySelector('#osort').onchange=e=>{S.sort=e.target.value;go()};
  m.querySelector('#orar').onchange=e=>{S.rar=e.target.value;go()};
  m.querySelector('#ospec').onclick=e=>{S.special=!S.special;e.currentTarget.classList.toggle('on',S.special);e.currentTarget.setAttribute('aria-pressed',S.special);go()};
  m.querySelector('#ofReset').onclick=()=>{S.set='';S.rar='';S.special=false;S.sort='num';render()};
  res.innerHTML=`<p class="muted"><span class="spin"></span> ${t('op_loading')}</p>`;
  draw();
}
// One Piece: the card number at the bottom right (OP01-001…); the picture picks the version (normal, parallel, manga…)
function scanOp(src,lang,apply){return scanStart(src,{inputId:'oScan',read:(img,ui,last,prev)=>scanReadOp(img,ui,last,prev,lang,apply)})}
async function scanReadOp(img,ui,last,prev,lang,apply){
  const {st,outEl}=ui;
  const rec=recognize(img,'op',lang).catch(()=>null).then(r=>last?mergeRec(prev&&prev.r,r):r);
  const opInfo=id=>{const c=opIdx?.cards.find(x=>x.i===id);return c&&{n:opName(c.n)+(opVer(c)?' · '+t('opv_'+opVer(c)):''),i:c.im,l:c.l,st:c.s,sn:c.sn,lang}};
  const pick=id=>{closeModal();openCard(lang,'op:'+id)};
  await loadOpIndex().catch(()=>{});
  try{
    const w=await getOcr('en');
    await w.setParameters({tessedit_char_whitelist:'0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ- '});
    const texts=[];let num='';
    for(const flt of['grayscale(1) contrast(1.7)','grayscale(1) invert(1) contrast(2.2)','grayscale(1) contrast(3) brightness(1.2)']){
      for(const z of SCAN_ZONES.op.num){texts.push((await w.recognize(scanZone(img,z,4,flt))).data.text);num=parseOpNum(texts);if(num)break}
      if(num)break;st.innerHTML=`<span class="spin"></span> ${t('scan_retry')}`;
    }
    await w.setParameters({tessedit_char_whitelist:''});
    const r=await rec;
    // number read: the picture picks the version (normal, parallel, manga…) when it clearly matches one of them
    if(num){const v=r&&r.find(x=>(opIdx?.cards.find(c=>c.i===x.id)?.l)===num);if(v&&v.s<=36){closeModal();apply(num);openCard(lang,'op:'+v.id);return}
      closeModal();apply(num);toast(t('scan_op_num',{n:num}));return}
    if(recSure(r)){pick(r[0].id);return}
    if(!last)return{retry:true,r};
    st.innerHTML=`<b>${t(r&&r.length?'scan_rec_only':'scan_fail')}</b>`;
    outEl.innerHTML='';
    scanHelp(outEl,showRec(outEl,r,opInfo,pick)?null:'scan_op_tips','oScan',ui.adjust);
  }catch(e){
    const r=await rec;
    if(recSure(r)){pick(r[0].id);return}
    if(!last)return{retry:true,r};
    st.innerHTML=`<b>${t(r&&r.length?'scan_rec_only':'scan_fail')}</b>`;
    if(!showRec(outEl,r,opInfo,pick))outEl.textContent=t('err_net');
  }
}
function viewAdd(m){
  if(gameOn()&&addGame()==='mg')return viewAddMagic(m);
  if(gameOn()&&addGame()==='op')return viewAddOp(m);
  if(settings.addKind==='sealed')return viewAddSealed(m);   // produits scellés (Pokémon seulement)
  const lang=settings.cardLang;
  const SRCH='<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>';
  const CAM='<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 8h3l2-3h6l2 3h3a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z"/><circle cx="12" cy="13" r="3.5"/></svg>';
  m.innerHTML=`
  <h1 class="hide-m">${t('add_title')}</h1>
  <div class="add-top">${gamePicker()}${kindSeg()}<div class="seg langseg" id="langSeg" role="group" aria-label="${esc(t('card_lang'))}">${['fr','en','ja'].map(l=>`<button data-l="${l}" class="${l===lang?'on':''}">${FLAGS[l]} ${LANG_NAMES[l]}</button>`).join('')}</div></div>
  <div class="cfilters afilters">
    <div class="cf-row">
      <div class="searchbox scanbox">${SRCH}<input maxlength="100" type="text" class="bigsearch" id="sq" aria-label="${
          t('search_ph')}" placeholder="${t('search_ph')}" value="${
          esc(search.q)}" autocomplete="off" enterkeyhint="search"><button type="button" class="sclear" aria-label="${esc(t('clear_search'))}" title="${
          esc(t('clear_search'))}" hidden><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><path d="M6 6l12 12M18 6L6 18"/></svg></button><label class="scanic" id="scanLbl" title="${
          esc(t('scan_btn'))}" aria-label="${esc(t('scan_btn'))}">${CAM}<input type="file" id="scanInput" accept="image/*" hidden></label></div>
      <button type="button" class="btn cf-toggle ${afOpen?'on':''}" id="afToggle" aria-expanded="${afOpen}" aria-label="${t('filters')}"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/></svg><span class="cf-lbl">${t('filters')}</span><span class="cf-count" id="afCount"></span></button>
    </div>
    <div class="cf-panel ${afOpen?'open':''}" id="afPanel">
      <select id="sset" aria-label="${t('set')}"><option value="">${t('all_sets')}</option></select>
      <select id="ssort" aria-label="${t('sort_label')}">${['relevance','num_desc','num_asc','newest','oldest'].map(k=>`<option value="${k}" ${(settings.searchSort||'relevance')===k?'selected':''}>${t('ss_'+k)}</option>`).join('')}</select>
      <button type="button" class="chip ${settings.secretOnly?'on':''}" id="secretOnly" aria-pressed="${!!settings.secretOnly}" title="${esc(t('secret_hint'))}">★ ${t('secret_only')}</button>
      <button type="button" class="linkbtn af-reset" id="afReset">↺ ${t('f_reset')}</button>
    </div>
  </div>
  <p class="muted small" id="idxInfo" style="margin:0 0 10px"></p>
  <div id="sres"></div>`;
  const updCount=()=>{const n=(search.set?1:0)+((settings.searchSort||'relevance')!=='relevance'?1:0)+(settings.secretOnly?1:0);const c=m.querySelector('#afCount');c.textContent=n||'';c.style.display=n?'':'none';m.querySelector('#afReset').style.display=n?'':'none'};updCount();
  m.querySelector('#afReset').onclick=()=>{search.set='';search.parked='';settings.searchSort='relevance';settings.secretOnly=false;saveSettings();search.page=1;render()};
  bindGamePicker(m);bindKindSeg(m);
  m.querySelector('#afToggle').onclick=e=>{afOpen=!afOpen;m.querySelector('#afPanel').classList.toggle('open',afOpen);e.currentTarget.classList.toggle('on',afOpen);e.currentTarget.setAttribute('aria-expanded',afOpen)};
  // switching card language keeps the query, sort, filter and (when it exists in that language) the chosen set
  m.querySelectorAll('#langSeg button').forEach(b=>b.onclick=()=>{if(b.dataset.l===settings.cardLang)return;settings.cardLang=b.dataset.l;saveSettings();search.page=1;render()});
  const info=m.querySelector('#idxInfo'),res=m.querySelector('#sres'),sq=m.querySelector('#sq'),sset=m.querySelector('#sset');
  info.innerHTML=`<span class="spin"></span> ${t('loading_index',{l:t('lang_'+lang)})}`;
  // auto-focus only with a mouse/trackpad (computer); on touch screens the user taps the field when ready, so the keyboard doesn't pop up uninvited
  if(matchMedia('(hover: hover) and (pointer: fine)').matches)setTimeout(()=>sq.focus(),30);
  loadIndex(lang).then(data=>{
    if(settings.cardLang!==lang||view!=='add')return;
    const sets=Object.values(data.sets).sort((a,b)=>b.o-a.o);
    info.textContent='';info.style.display='none';
    // a set that doesn't exist in this language (e.g. FR set while browsing Japanese cards) is parked and restored when coming back
    if(search.set&&!data.sets[search.set]){search.parked=search.set;search.set=''}
    else if(!search.set&&search.parked&&data.sets[search.parked]){search.set=search.parked;search.parked=''}
    sset.innerHTML=`<option value="">${t('all_sets')}</option>`+sets.map(s=>`<option value="${esc(s.id)}" ${search.set===s.id?'selected':''}>${esc(s.n)}${s.off?` (${s.off})`:''}</option>`).join('');
    let timer;
    const go=()=>{search.q=sq.value;search.set=sset.value;updCount();runSearch(data,res,lang)};
    sq.oninput=()=>{clearTimeout(timer);search.page=1;timer=setTimeout(go,180)};
    searchEase(sq,()=>{clearTimeout(timer);search.page=1;go()});
    sq.onkeydown=ev=>{if(ev.key==='Enter'){ev.preventDefault();clearTimeout(timer);go();sq.blur()}};
    sset.onchange=()=>{search.parked='';search.page=1;go()};
    m.querySelector('#ssort').onchange=e=>{settings.searchSort=e.target.value;saveSettings();search.page=1;go()};
    m.querySelector('#secretOnly').onclick=e=>{settings.secretOnly=!settings.secretOnly;saveSettings();e.currentTarget.classList.toggle('on',settings.secretOnly);e.currentTarget.setAttribute('aria-pressed',settings.secretOnly);search.page=1;go()};
    const pDone=q=>{sq.value=q;sset.value='';search.page=1;go()};
    m.querySelector('#scanInput').onchange=ev=>{const f=ev.target.files[0];ev.target.value='';if(f)scanCard(f,data,lang,pDone)};
    scanFirstHelp(m.querySelector('#scanInput'),'scan_tips',src=>scanCard(src,data,lang,pDone));
    go();
  }).catch(()=>{info.textContent=t('err_net')});
}

// Phone: hide the keyboard when tapping outside a text field or when scrolling the page
const isField=el=>el&&(el.tagName==='INPUT'&&!['checkbox','radio','button','submit','file','range'].includes(el.type)||el.tagName==='TEXTAREA'||el.isContentEditable);
document.addEventListener('pointerdown',ev=>{const a=document.activeElement;if(isField(a)&&!isField(ev.target)&&!ev.target.closest('label'))a.blur()},true);
document.getElementById('main').addEventListener('touchmove',()=>{const a=document.activeElement;if(isField(a)&&view==='add')a.blur()},{passive:true});

/* ============ pull to refresh (touch screens: Collection, Wishlist, Value: prices; Ajouter: search) ============ */
// Ajouter: the card list is downloaded again only if it changed online (new sets: the small list of sets says so), then the
// search in progress (or the home of Ajouter) is shown again. No prices here. Magic searches Scryfall live: shown again only.
async function refreshAdd(){
  if(navigator.onLine===false){toast(t('err_net'));return}
  const g=gameOn()?addGame():'pk';let fresh=false;
  try{
    if(g==='pk'){const lang=settings.cardLang,cur=await loadIndex(lang);
      const sets=await getJSON(`${API}/${lang}/sets`);
      if(!cur?.sig||idxSig(sets)!==cur.sig){await loadIndex(lang,true);fresh=true}}
    else if(g==='op'){const cur=await loadOpIndex(),r=await fetch(OPAPI+'/allSets/');if(!r.ok)throw new Error(r.status);
      const sets=await r.json(),known=new Set(cur.sets.map(s=>s.id));
      if(Array.isArray(sets)&&sets.some(s=>s&&s.set_id&&!known.has(s.set_id))){await loadOpIndex(true);fresh=true}}
  }catch(e){toast(t('err_net'));return}
  if(view==='add'&&!document.querySelector('.ov'))render();
  toast(t(fresh?'ptr_add_new':'ptr_add_ok'));
}
(function(){
  const main=document.getElementById('main'),ptr=document.getElementById('ptr');
  const TH=70;let y0=null,dy=0,busy=false;
  const tx=ptr.querySelector('.ptr-tx'),ic=ptr.querySelector('.ptr-ic');
  const show=d=>{ptr.style.transform=`translate(-50%,${Math.min(d,TH+30)-50}px)`;ptr.style.opacity=Math.min(1,d/TH);ic.style.transform=`rotate(${d>TH?180:0}deg)`;
    tx.textContent=t(d>TH?'ptr_release':view==='add'?'ptr_pull_add':'ptr_pull')};
  const reset=()=>{ptr.classList.remove('busy');ptr.style.transform='';ptr.style.opacity='';dy=0;y0=null};
  // never while a list is scrolled, a window (scan, card…) is open or the guided tour runs; Ajouter works with an empty collection
  main.addEventListener('touchstart',e=>{if(busy||refreshing||!['collection','wishlist','evolution','add'].includes(view)||document.querySelector('.ov')||document.querySelector('.tour')||main.scrollTop>0
    ||!collection.length&&view!=='add'){y0=null;return}y0=e.touches[0].clientY;dy=0},{passive:true});
  main.addEventListener('touchmove',e=>{if(y0==null)return;dy=(e.touches[0].clientY-y0)*0.55;if(dy<=0||main.scrollTop>0){if(dy<=0)reset();return}if(e.cancelable)e.preventDefault();show(dy)},{passive:false});
  main.addEventListener('touchend',async()=>{if(y0==null)return;if(dy>TH){busy=true;ptr.classList.add('busy');ptr.style.transform='translate(-50%,24px)';tx.textContent=t(view==='add'?'ptr_busy_add':'ptr_busy');try{await(view==='add'?refreshAdd():refreshPrices())}catch(_){}busy=false}reset()});
})();

