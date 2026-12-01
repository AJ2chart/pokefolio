'use strict';
/* ============ view: add / search ============ */
const search={q:'',set:'',page:1};
let afOpen=false;
const addGame=()=>GAMES[settings.game]?settings.game:'pk';
const gamePicker=()=>gameOn()?`<button type="button" class="gsel" id="gSel" title="${esc(t('game_pick'))}" aria-haspopup="menu" aria-expanded="false">${gdot(addGame())}<span>${GAMES[addGame()].n}</span><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg></button>`:'';
function bindGamePicker(m){
  const b=m.querySelector('#gSel');if(!b)return;
  b.onclick=()=>{if(document.querySelector('.gv-pop')){closeMenu();return}
    const cur=addGame();
    openMenuAt(b,Object.keys(GAMES).map(g=>`<button type="button" class="g-opt ${g===cur?'on':''}" data-game="${g}" role="menuitemradio" aria-checked="${g===cur}">${gdot(g)}<span>${GAMES[g].n}</span><small>${t('n_cards',{n:collection.filter(e=>gameOf(e)===g&&e.status!=='wish').reduce((a,e)=>a+(e.qty||1),0)})}</small></button>`).join(''),
      x=>{if(x.dataset.game!==cur){settings.game=x.dataset.game;saveSettings();render()}})};
}
// small menu anchored under (or above) a button, closed by a tap outside, Escape, scrolling or changing tab
function openMenuAt(anchor,html,onPick,minW){
  closeMenu();
  const r=anchor.getBoundingClientRect(),pop=document.createElement('div');
  pop.className='gv-pop';pop.setAttribute('role','menu');pop.innerHTML=html;document.body.appendChild(pop);
  const w=Math.min(Math.max(minW||0,280),innerWidth-24);pop.style.width=w+'px';pop.style.left=Math.max(12,Math.min(r.left,innerWidth-w-12))+'px';
  const room=Math.max(innerHeight-r.bottom,r.top)-24;pop.style.maxHeight=Math.min(room,innerHeight*.6)+'px';
  const below=innerHeight-r.bottom>=Math.min(pop.offsetHeight,innerHeight*.6)+16||innerHeight-r.bottom>=r.top;pop.style.top=(below?r.bottom+6:Math.max(12,r.top-pop.offsetHeight-6))+'px';
  anchor.setAttribute('aria-expanded','true');menuAnchor=anchor;
  pop.querySelectorAll('.g-opt').forEach(x=>x.onclick=()=>{closeMenu();onPick(x)});
  setTimeout(()=>{document.addEventListener('pointerdown',menuOut,true);document.getElementById('main').addEventListener('scroll',closeMenu,{once:true,passive:true});addEventListener('scroll',closeMenu,{once:true,passive:true});addEventListener('resize',closeMenu,{once:true});addEventListener('hashchange',closeMenu,{once:true});document.addEventListener('keydown',menuKey)},0);
  const on=pop.querySelector('.g-opt.on');if(on){on.focus({preventScroll:true});if(on.offsetTop>pop.clientHeight-40)pop.scrollTop=on.offsetTop-pop.clientHeight/2}
}
let menuAnchor=null;
document.addEventListener('mousedown',ev=>{
  const sel=ev.target.closest?.('select');if(!sel||sel.disabled||ev.button!==0||!matchMedia('(pointer:fine)').matches)return;
  ev.preventDefault();
  if(menuAnchor===sel){closeMenu();return}
  sel.focus({preventScroll:true});
  const opts=[...sel.options].map((o,i)=>o.disabled||o.hidden?'':`<button type="button" class="g-opt dd-opt ${o.selected?'on':''}" data-i="${i}" role="menuitemradio" aria-checked="${o.selected}"><span>${esc(o.textContent)}</span></button>`).join('');
  openMenuAt(sel,opts,x=>{const i=+x.dataset.i;if(sel.selectedIndex!==i){sel.selectedIndex=i;sel.dispatchEvent(new Event('input',{bubbles:true}));sel.dispatchEvent(new Event('change',{bubbles:true}))}sel.focus({preventScroll:true})},sel.getBoundingClientRect().width);
},true);
function menuOut(e){if(!e.target.closest('.gv-pop')&&!(menuAnchor&&menuAnchor.contains(e.target)))closeMenu()}
function menuKey(e){if(e.key==='Escape')closeMenu()}
function closeMenu(){const p=document.querySelector('.gv-pop');if(!p)return;p.remove();document.removeEventListener('pointerdown',menuOut,true);document.removeEventListener('keydown',menuKey);menuAnchor?.setAttribute('aria-expanded','false');menuAnchor=null}
function searchEase(inp,onClear){
  const box=inp.closest('.searchbox'),clr=box?.querySelector('.sclear');
  const upd=()=>{if(clr)clr.hidden=!inp.value};upd();
  inp.addEventListener('input',upd);
  inp.addEventListener('focus',()=>{if(inp.value)setTimeout(()=>{try{inp.setSelectionRange(0,inp.value.length)}catch(_){inp.select()}},0)});
  if(clr)clr.onclick=ev=>{ev.preventDefault();inp.value='';upd();onClear();inp.focus()};
}
let mgSearch={q:'',set:'',rar:'',special:false,sort:'new',res:null,next:null,total:0};let mgOpen=false;
// Scryfall sets (paper only), cached on the device for a day
let mgSets=null;
async function loadMgSets(){
  if(mgSets)return mgSets;
  const c=LS.get('pf_mgsets',null);if(obj(c)&&Array.isArray(c.sets)&&Date.now()-c.ts<864e5){mgSets=c.sets.filter(obj);return mgSets}
  const j=await scryJSON(`${SCRY}/sets`);
  const KEEP=new Set(['core','expansion','masters','draft_innovation','commander','funny','starter','box','from_the_vault','spellbook','premium_deck','duel_deck','arsenal','promo']);
  mgSets=(j.data||[]).filter(x=>!x.digital&&KEEP.has(x.set_type)&&(x.card_count||0)>0).map(x=>({c:x.code,n:x.name,d:x.released_at||'',t:x.set_type,k:x.card_count,i:x.icon_svg_uri||''}))
    .sort((a,b)=>b.d.localeCompare(a.d));
  LS.set('pf_mgsets',{ts:Date.now(),sets:mgSets});return mgSets;
}
const MG_SPECIAL='(border:borderless OR frame:showcase OR frame:extendedart OR (is:full -t:basic))';   // documented Scryfall keywords (docs/syntax); numbered cards are almost always borderless or showcase
const MG_LANG={EN:'en',FR:'fr',DE:'de',IT:'it',ES:'es',SP:'es',PT:'pt',JA:'ja',JP:'ja',KO:'ko',KR:'ko',RU:'ru',CS:'zhs',CT:'zht'};
function parseMgFoot(texts){
  let set=null,lng=null,num=null;
  for(const tx of texts){
    const T=tx.toUpperCase().replace(/[|]/g,'I');
    const m=/\b([A-Z0-9]{3,5})\s*[•·.*\-]?\s*(EN|FR|DE|IT|ES|SP|PT|JA|JP|KO|KR|RU|CS|CT)\b/.exec(T);
    if(m&&!set&&/[A-Z]/.test(m[1])){set=m[1];lng=MG_LANG[m[2]]}
    const n=/\b0*(\d{1,4})(?:\s*\/\s*\d{2,4})?\s+[CURMSLT]\b|\b[CURMSLT]\s+0*(\d{1,4})\b|\b0*(\d{1,4})\s*\/\s*\d{2,4}\b/.exec(T);
    if(n&&!num)num=n[1]||n[2]||n[3];
  }
  return{set,lng,num};
}
async function scanMagic(file,lang,apply){
  const m=openModal(`<div class="mpad"><h2 style="margin:0 40px 12px 0">📷 ${t('scan_title')}</h2>
    <div style="display:flex;gap:16px;flex-wrap:wrap;align-items:flex-start"><img id="scanPrev" alt="" style="width:150px;border-radius:10px;background:var(--card2)">
    <div style="flex:1;min-width:180px"><p id="scanStatus"><span class="spin"></span> ${t('scan_loading')}</p><div id="scanOut" class="small"></div></div></div></div>`,'sm');
  const st=m.querySelector('#scanStatus'),outEl=m.querySelector('#scanOut');
  let img;try{img=await fileToImage(file);m.querySelector('#scanPrev').src=img.src}catch(e){st.textContent=t('import_bad');return}
  const rec=recognize(img,'mg').catch(()=>null);   // one fingerprint per artwork (Scryfall « unique artwork »)
  try{
    const w=await getOcr(lang);
    st.innerHTML=`<span class="spin"></span> ${t('scan_reading')}`;
    await w.setParameters({tessedit_char_whitelist:'0123456789/ABCDEFGHIJKLMNOPQRSTUVWXYZ•.- '});
    const texts=[];let foot={};
    for(const flt of['grayscale(1) contrast(1.7)','grayscale(1) invert(1) contrast(2.2)','grayscale(1) contrast(3) brightness(1.2)']){
      for(const[y0,y1]of[[0.9,0.985],[0.86,0.95]]){texts.push((await w.recognize(cropCanvas(img,0,0.55,y0,y1,4,flt))).data.text);foot=parseMgFoot(texts);if(foot.set&&foot.num)break}
      if(foot.set&&foot.num)break;
      st.innerHTML=`<span class="spin"></span> ${t('scan_retry')}`;
    }
    await w.setParameters({tessedit_char_whitelist:''});
    // 1) set + number (+ language): exact printing
    if(foot.set&&foot.num){
      const code=foot.set.toLowerCase(),L=foot.lng||lang;
      let c=null;
      for(const u of[`${SCRY}/cards/${code}/${foot.num}/${L}`,`${SCRY}/cards/${code}/${foot.num}`]){try{c=await getJSON(u);break}catch(_){}}
      if(c&&c.lang!==L&&L!=='en'){try{const r=await scryJSON(`${SCRY}/cards/search?q=${encodeURIComponent(`e:${code} cn:${foot.num} lang:${L}`)}&unique=prints`);if(r.data?.[0])c=r.data[0]}catch(_){}}
      if(c){closeModal();const cl=GAMES.mg.langs.includes(c.lang)?c.lang:lang;openCard(cl,'mg:'+c.id);return}
    }
    // 2) the picture: artwork recognised → its printings (set code / number read on the card decide, else the user picks)
    const top=(await w.recognize(cropCanvas(img,0.04,0.75,0.03,0.115,2))).data.text.replace(/[^\p{L}' ,\-]/gu,' ').replace(/\s+/g,' ').trim();
    const r=await rec;
    if(r&&r.length&&await mgRecognised(m,st,outEl,r,foot,lang,top,apply))return;
    // 3) the name at the top of the card: put it in the search
    // only a real word (3 letters in a row): reader noise like « a , xq » must not end up in the search
    if(/\p{L}{3,}/u.test(top)){closeModal();apply(top);toast(t('scan_mg_name',{q:top}));return}
    st.innerHTML=`<b>${t('scan_fail')}</b>`;
    outEl.innerHTML='';scanHelp(outEl,'scan_mg_tips','mScan');
  }catch(e){
    // text reading unavailable (offline engine, error): the picture alone can still find the card
    const r=await rec;if(r&&r.length&&await mgRecognised(m,st,outEl,r,{},lang,'',apply))return;
    st.innerHTML=`<b>${t('scan_fail')}</b>`;outEl.textContent=t('err_net')}
}
// Magic picture recognition: candidates are artworks (one Scryfall card each); a sure match goes straight to its printings
async function mgCards(ids){
  try{const r=await fetch(`${SCRY}/cards/collection`,{method:'POST',headers:{'Content-Type':'application/json',Accept:'application/json'},body:JSON.stringify({identifiers:ids.map(id=>({id}))})});
    if(!r.ok)throw 0;return (await r.json()).data||[]}catch(_){return[]}
}
async function mgArtPrints(c){   // every paper printing sharing this artwork, newest first
  try{const j=await scryJSON(c.prints_search_uri);return (j.data||[]).filter(x=>x.illustration_id===c.illustration_id&&(x.games||[]).includes('paper')).sort((a,b)=>String(b.released_at).localeCompare(String(a.released_at)))}catch(_){return[c]}
}
async function mgOpenPrint(c,lang){   // the printing in the language of the cards when it exists (else English, as the search does)
  if(lang&&lang!=='en'&&c.lang!==lang){try{const x=await scryJSON(`${SCRY}/cards/${c.set}/${encodeURIComponent(c.collector_number)}/${lang}`);if(x&&x.id)c=x}catch(_){}}
  closeModal();openCard(GAMES.mg.langs.includes(c.lang)?c.lang:'en','mg:'+c.id);
}
async function mgRecognised(m,st,outEl,r,foot,lang,top,apply){
  const cards=await mgCards(r.map(x=>x.id));if(!cards.length)return false;
  const byId=Object.fromEntries(cards.map(c=>[c.id,c]));
  const choosePrint=async c=>{
    st.innerHTML=`<span class="spin"></span> ${t('scan_reading')}`;
    let pr=await mgArtPrints(c);
    // what was read at the bottom of the card narrows it down (set code, number)
    const code=(foot.set||'').toLowerCase();
    const hit=pr.filter(x=>(code&&x.set===code)||(foot.num&&x.collector_number===String(foot.num)));
    if(hit.length===1||pr.length===1)return mgOpenPrint(hit[0]||pr[0],lang);
    if(hit.length>1)pr=hit;
    st.innerHTML=`<b>${t('scan_mg_prints')}</b>`;outEl.innerHTML='';
    showRec(outEl,pr.slice(0,12).map(x=>({id:x.id,s:null})),id=>{const x=pr.find(p=>p.id===id);return x&&{n:x.printed_name||x.name,i:mgImg(x,'normal'),sn:mgSetName(x.set,x.set_name),l:x.collector_number,st:'',lang:''}},id=>mgOpenPrint(pr.find(p=>p.id===id),lang));
    outEl.querySelector('.rec b')?.remove();outEl.querySelector('.rec .muted')?.remove();   // the status line above already says what to do
  };
  if(recSure(r)&&byId[r[0].id]){await choosePrint(byId[r[0].id]);return true}
  st.innerHTML=`<b>${t('scan_fail')}</b>`;outEl.innerHTML='';
  const ok=showRec(outEl,r,id=>{const c=byId[id];return c&&{n:c.printed_name||c.name,i:mgImg(c,'normal'),sn:mgSetName(c.set,c.set_name),l:c.collector_number,st:'',lang:''}},id=>byId[id]&&choosePrint(byId[id]));
  if(ok&&top.length>=3){outEl.insertAdjacentHTML('beforeend',`<p style="margin-top:10px"><button type="button" class="btn ghost small" id="mgByName">${t('scan_mg_byname',{q:esc(top)})}</button></p>`);outEl.querySelector('#mgByName').onclick=()=>{closeModal();apply(top)}}
  return ok;
}
function viewAddMagic(m){
  const lang=GAMES.mg.langs.includes(settings.mgLang)?settings.mgLang:(settings.lang==='fr'?'fr':'en');
  const S=mgSearch;
  const SRCH='<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>';
  m.innerHTML=`<h1 class="hide-m">${t('add_title')}</h1>
  <div class="add-top">${gamePicker()}<div class="seg langseg" role="group" aria-label="${esc(t('card_lang'))}">${GAMES.mg.langs.map(l=>`<button data-ml="${l}" class="${l===lang?'on':''}">${FLAGS[l]} ${LANG_NAMES[l]}</button>`).join('')}</div></div>
  <div class="cfilters afilters">
    <div class="cf-row">
      <div class="searchbox scanbox">${SRCH}<input maxlength="100" type="text" class="bigsearch" id="mq" placeholder="${esc(t('mg_ph'))}" value="${
          esc(S.q)}" autocomplete="off" enterkeyhint="search"><button type="button" class="sclear" aria-label="${esc(t('clear_search'))}" title="${
          esc(t('clear_search'))}" hidden><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><path d="M6 6l12 12M18 6L6 18"/></svg></button><label class="scanic" title="${
          esc(t('scan_btn'))}" aria-label="${
          esc(t('scan_btn'))}"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 8h3l2-3h6l2 3h3a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z"/><circle cx="12" cy="13" r="3.5"/></svg><input type="file" id="mScan" accept="image/*" hidden></label></div>
      <button type="button" class="btn cf-toggle ${mgOpen?'on':''}" id="mfToggle" aria-expanded="${mgOpen}"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/></svg><span class="cf-count" id="mfCount"></span></button>
    </div>
    <div class="cf-panel ${mgOpen?'open':''}" id="mfPanel">
      <select id="mset" aria-label="${t('set')}"><option value="">${t('all_sets')}</option></select>
      <select id="msort" aria-label="${t('sort_label')}">${[['new',t('ss_newest')],['old',t('ss_oldest')],['num_asc',t('ss_num_asc')],['num_desc',t('ss_num_desc')]].map(([k,l])=>`<option value="${k}" ${S.sort===k?'selected':''}>${l}</option>`).join('')}</select>
      <select id="mrar" aria-label="${t('rarity')}"><option value="">${t('mg_rar_all')}</option>${['mythic','rare','uncommon','common'].map(r=>`<option value="${r}" ${S.rar===r?'selected':''}>${MG_RAR[r][settings.lang==='fr'?0:1]}</option>`).join('')}</select>
      <button type="button" class="chip ${S.special?'on':''}" id="mspec" aria-pressed="${S.special}" title="${esc(t('mg_special_hint'))}">★ ${t('mg_special')}</button>
      <button type="button" class="linkbtn af-reset" id="mfReset">↺ ${t('f_reset')}</button>
    </div>
  </div>
  <div id="mres"></div>`;
  bindGamePicker(m);
  const res=m.querySelector('#mres'),mq=m.querySelector('#mq'),mset=m.querySelector('#mset');
  const nF=()=>(S.set?1:0)+(S.rar?1:0)+(S.special?1:0)+(S.sort!=='new'?1:0);
  const updCount=()=>{const n=nF(),c=m.querySelector('#mfCount');c.textContent=n||'';c.style.display=n?'':'none';m.querySelector('#mfReset').style.display=n?'':'none'};updCount();
  m.querySelectorAll('[data-ml]').forEach(b=>b.onclick=()=>{if(b.dataset.ml===lang)return;settings.mgLang=b.dataset.ml;saveSettings();S.res=null;render()});
  m.querySelector('#mfToggle').onclick=e=>{mgOpen=!mgOpen;m.querySelector('#mfPanel').classList.toggle('open',mgOpen);e.currentTarget.classList.toggle('on',mgOpen);e.currentTarget.setAttribute('aria-expanded',mgOpen)};
  if(matchMedia('(hover: hover) and (pointer: fine)').matches)setTimeout(()=>mq.focus(),30);
  const tileOf=x=>({c:{id:'mg:'+x.id,n:x.printed_name||x.card_faces?.[0]?.printed_name||x.name,l:x.collector_number,s:x.set,i:mgImg(x,'normal'),tag:mgTags(x).join(' · ')},st:{n:mgSetName(x.set,x.set_name),off:null}});
  const ready=()=>S.q.trim().length>=2||S.set;
  const home=async()=>{
    res.innerHTML=`<p class="muted small" style="margin:2px 0 14px">${t('mg_hint')}</p><div id="mhome"><span class="spin"></span></div><p class="muted small">${t('mg_src')}</p>`;
    try{const sets=(await loadMgSets()).filter(x=>['core','expansion','masters','draft_innovation','commander'].includes(x.t)&&x.d<=today()).slice(0,8);
      const h=res.querySelector('#mhome');if(!h)return;
      h.innerHTML=`<h3 class="ah-t">${t('ah_sets')}</h3><div class="ah-sets">${sets.map(x=>`<button class="ah-set" data-mset="${esc(x.c)}">${x.i?`<span class="ah-logo mg"><img src="${esc(x.i)}" alt="" loading="lazy" class="mg-sym" data-err="rmp"></span><img src="${esc(x.i)}" alt="" loading="lazy" class="mg-sym ah-sym" data-err="rm">`:''}<span>${esc(mgSetName(x.c,x.n))}</span><small class="muted">${t('n_cards',{n:x.k})}</small></button>`).join('')}</div>`;
      h.querySelectorAll('[data-mset]').forEach(b=>b.onclick=()=>{S.set=b.dataset.mset;mset.value=S.set;updCount();go()});
    }catch(_){const h=res.querySelector('#mhome');if(h)h.innerHTML=''}
  };
  const draw=()=>{
    if(!ready()){home();return}
    if(!S.res){res.innerHTML=`<p class="muted"><span class="spin"></span></p>`;return}
    if(!S.res.length){res.innerHTML=`<div class="empty small"><p>${t('mg_none')}</p>${nF()?`<button class="btn" id="mNoF">${t('nr_clear')}</button>`:''}</div>`;const nf=res.querySelector('#mNoF');if(nf)nf.onclick=()=>{S.set='';S.rar='';S.special=false;S.sort='new';render()};return}
    const rl=S.rlang||lang;
    res.innerHTML=`${rl!==lang?`<div class="man-ban"><span><span class="lflag">${FLAGS[rl]}</span>${
        t('mg_fallback')}</span></div>`:S.via?`<p class="muted small" style="margin:0 0 6px">${
        S.via.length===1?t('mg_via',{n:esc(S.via[0])}):t('mg_via_n',{q:esc(S.q.trim()),
        n:esc(S.via.slice(0,3).join(', '))+(S.via.length>3?' '+t('mg_via_more',{n:S.via.length-3}):'')})}</p>`:''}<p class="muted small">${
        t('results',{n:S.total||S.res.length})}</p><div class="grid" id="sgrid">${S.res.map(x=>resultTile(tileOf(x),rl)).join('')}</div>${
        S.next?`<div style="text-align:center;margin:14px 0"><button class="btn" id="mMore">${t('mg_more')}</button></div>`:''}`;
    bindTiles(res.querySelector('#sgrid'),rl);
    const mm=res.querySelector('#mMore');if(mm)mm.onclick=async()=>{mm.disabled=true;mm.innerHTML='<span class="spin"></span>';try{const r=await scryJSON(S.next);S.res.push(...r.data);S.next=r.has_more?r.next_page:null}catch(_){toast(t('err_net'))}draw()};
  };
  let timer,seq=0;
  const go=async()=>{
    S.q=mq.value;S.res=null;S.next=null;updCount();
    if(!ready()){draw();return}
    draw();const my=++seq;
    const [order,dir]={new:['released','desc'],old:['released','asc'],num_asc:['set','asc'],num_desc:['set','desc']}[S.sort]||['released','desc'];
    const ask=(L,name=S.q.trim())=>scryFetch(`${SCRY}/cards/search?q=${encodeURIComponent([name,S.set?`e:${S.set}`:'',S.rar?`r:${S.rar}`:'',S.special?MG_SPECIAL:'','game:paper',`lang:${L}`].filter(Boolean).join(' '))}&unique=prints&order=${order}&dir=${dir}`,()=>my!==seq);
    try{
      let r=await ask(lang);S.rlang=lang;S.via='';S.viaExact='';
      // a name typed in another language: find it among the cards of the other languages, then search the English (Oracle) name
      if(r.status===404&&/\p{L}/u.test(S.q)&&S.q.trim().length>=3){
        if(my===seq)res.innerHTML=`<p class="muted small mg-wait"><span class="spin"></span> ${t('mg_other_langs')}</p>`;   // Scryfall allows 2 searches/second: say what is taking time
        for(const L of GAMES.mg.langs.filter(x=>x!==lang)){
          try{const f=await scryFetch(`${SCRY}/cards/search?q=${encodeURIComponent([S.q.trim(),S.set?`e:${S.set}`:'',S.rar?`r:${S.rar}`:'',S.special?MG_SPECIAL:'','lang:'+L].filter(Boolean).join(' '))}&unique=cards`,()=>my!==seq);   // same filters as the search, so the names found are the right ones
            if(!f.ok)continue;
            // closest names first: printed name equal to what was typed (« Colère » → Anger), then starting with it, then containing it
            const qn=norm(S.q),rank=x=>{const pn=norm(x.printed_name||x.name);return pn===qn?0:pn.startsWith(qn)?1:2};
            const found=((await f.json()).data||[]).map(x=>({n:x.name,k:rank(x)})).sort((a,b)=>a.k-b.k);
            const names=[...new Set(found.map(x=>x.n))].slice(0,12);
            if(names.length){const r2=await ask(lang,'('+names.map(n=>`!"${n.replace(/"/g,'')}"`).join(' OR ')+')');if(r2.ok){r=r2;S.via=names;S.viaExact=found[0].k===0?found[0].n:''}break}
          }catch(_){}
        }
      }
      // many sets (and very recent ones) have no French printing listed on Scryfall: fall back on the English cards, with a note
      if(r.status===404&&lang!=='en'){r=await ask('en');S.rlang='en'}
      if(my!==seq||view!=='add')return;
      if(r.status===404){S.res=[];draw();return}
      if(!r.ok)throw new Error(r.status);
      const j=await r.json();S.res=j.data||[];if(S.viaExact)S.res.sort((a,b)=>(b.name===S.viaExact)-(a.name===S.viaExact));   // the card whose translated name is exactly what was typed comes first
      S.total=j.total_cards;S.next=j.has_more?j.next_page:null;
    }catch(_){if(my!==seq)return;res.innerHTML=`<div class="empty small"><p>${t('err_net')}</p></div>`;return}
    draw();
  };
  mq.oninput=()=>{clearTimeout(timer);timer=setTimeout(go,380)};
  searchEase(mq,()=>{clearTimeout(timer);go()});
  mq.onkeydown=ev=>{if(ev.key==='Enter'){ev.preventDefault();clearTimeout(timer);go();mq.blur()}};
  m.querySelector('#mScan').onchange=ev=>{const f=ev.target.files[0];ev.target.value='';if(f)scanMagic(f,lang,q=>{mq.value=q;S.set='';mset.value='';go()})};
  scanFirstHelp(m.querySelector('#mScan'),'scan_mg_tips');
  mset.onchange=()=>{S.set=mset.value;go()};
  m.querySelector('#msort').onchange=e=>{S.sort=e.target.value;go()};
  m.querySelector('#mrar').onchange=e=>{S.rar=e.target.value;go()};
  m.querySelector('#mspec').onclick=e=>{S.special=!S.special;e.currentTarget.classList.toggle('on',S.special);e.currentTarget.setAttribute('aria-pressed',S.special);go()};
  m.querySelector('#mfReset').onclick=()=>{S.set='';S.rar='';S.special=false;S.sort='new';render()};
  loadMgSets().then(sets=>{if(!mset.isConnected)return;mset.innerHTML=`<option value="">${t('all_sets')}</option>`+sets.map(x=>`<option value="${esc(x.c)}" ${S.set===x.c?'selected':''}>${esc(mgSetName(x.c,x.n))} (${x.d.slice(0,4)})</option>`).join('')}).catch(()=>{});
  if(S.res&&S.q===mq.value)draw();else if(ready())go();else draw();
}
