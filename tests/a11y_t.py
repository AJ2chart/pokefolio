# Accessibility audit (home-made, headless Chrome, offline).
#   python3 tests/a11y_t.py [--slow] [--selftest] [--quick]
# 10 screens × 390 / 1280 × dark / light × FR / EN. In each one:
#   NAME     every button, link and field has a name (text, aria-label, label, title, picture alt) — a placeholder is not a name
#   ALT      every picture has an alt attribute (empty is fine for a decorative one)
#   LANG     the page language follows the app language
#   DIALOG   windows are announced (role=dialog, aria-modal, title linked) and the focus is moved into them
#   CONTRAST WCAG AA: 4.5:1 (3:1 for large text), translucent backgrounds and opacity composed
#   TARGET   a control smaller than 24 px must not have another control within 12 px of its centre (touched around the centre)
#   DUPID    no identifier used twice
#   FLAGOUT  every flag stays inside the frame of its button / badge
import sys
from commun import Suite, main, entry, ARGS

QUICK = '--quick' in ARGS
COLL = [entry(i, image=f'https://assets.tcgdex.net/fr/sv/sv01/{i:03}', status='wish' if i % 4 == 0 else 'owned', prio=i % 8 == 0, lang=['fr', 'en', 'ja'][i % 3]) for i in range(16)]

AUDIT = r"""()=>{
 const out=[],W=innerWidth,H=innerHeight;
 const desc=el=>el.tagName.toLowerCase()+(el.id?'#'+el.id:'')+(typeof el.className==='string'&&el.className.trim()?'.'+el.className.trim().split(/\s+/).slice(0,2).join('.'):'')+' «'+(el.innerText||el.value||el.getAttribute('aria-label')||'').trim().replace(/\s+/g,' ').slice(0,30)+'»';
 const shown=el=>{for(let a=el;a&&a.nodeType===1;a=a.parentElement){const c=getComputedStyle(a);if(c.display==='none'||c.visibility==='hidden'||+c.opacity===0)return false}const r=el.getBoundingClientRect();return r.width>0&&r.height>0&&r.bottom>0&&r.top<H&&r.right>0&&r.left<W};
 const hidden=el=>!!el.closest('[aria-hidden=true],#splash,.tour,.tour-ov');
 // ---- LANG
 if(document.documentElement.lang!==settings.lang)out.push(['LANG','page language '+document.documentElement.lang+' ≠ app language '+settings.lang]);
 // ---- DUPID
 const ids={};for(const el of document.querySelectorAll('[id]'))ids[el.id]=(ids[el.id]||0)+1;
 for(const [k,n] of Object.entries(ids))if(n>1)out.push(['DUPID','identifier « '+k+' » used '+n+' times']);
 // ---- NAME
 const INTER='button,a[href],input:not([type=hidden]),select,textarea,summary,[role=button],[role=radio],[role=tab],[role=checkbox],[role=switch]';
 const nameOf=el=>{const lb=el.getAttribute('aria-labelledby');if(lb){const t=lb.split(/\s+/).map(i=>document.getElementById(i)?.textContent||'').join(' ').trim();if(t)return t}
   const al=(el.getAttribute('aria-label')||'').trim();if(al)return al;
   if(el.labels&&el.labels.length){const t=[...el.labels].map(l=>l.textContent).join(' ').trim();if(t)return t}
   if(!/^(INPUT|SELECT|TEXTAREA)$/.test(el.tagName)){const t=(el.innerText||'').trim();if(t)return t;const im=[...el.querySelectorAll('img[alt],svg[aria-label]')].map(i=>i.getAttribute('alt')||i.getAttribute('aria-label')).join(' ').trim();if(im)return im}
   if(el.type==='button'||el.type==='submit')if((el.value||'').trim())return el.value;
   return (el.getAttribute('title')||'').trim()};
 for(const el of document.querySelectorAll(INTER)){if(hidden(el)||!shown(el)&&!/^(INPUT|SELECT)$/.test(el.tagName))continue;if(el.type==='file')continue;
   if(/^(INPUT|SELECT|TEXTAREA)$/.test(el.tagName)&&!shown(el))continue;
   if(!nameOf(el))out.push(['NAME','no name: '+desc(el)])}
 // ---- ALT
 for(const im of document.querySelectorAll('img'))if(!hidden(im)&&shown(im)&&!im.hasAttribute('alt'))out.push(['ALT','picture without alt: '+desc(im)+' '+(im.getAttribute('src')||'').slice(-40)]);
 // ---- DIALOG
 const md=document.querySelector('#modalRoot .modal');
 if(md){if(md.getAttribute('role')!=='dialog'||md.getAttribute('aria-modal')!=='true')out.push(['DIALOG','window not announced as a dialog: '+desc(md)]);
   const h=md.querySelector('h1,h2,h3');if(h){const l=md.getAttribute('aria-labelledby');if(!l||!document.getElementById(l)||!document.getElementById(l).textContent.trim())out.push(['DIALOG','window title not linked (aria-labelledby): '+desc(md)])}
   if(!md.contains(document.activeElement))out.push(['DIALOG','focus left outside the window ('+desc(document.activeElement||document.body)+')'])}
 // ---- CONTRAST
 const rgba=s=>{const m=s.match(/rgba?\(([^)]+)\)/);if(!m)return null;const p=m[1].split(/[ ,/]+/).filter(Boolean).map(Number);return [p[0],p[1],p[2],p.length>3?p[3]:1]};
 const over=(top,bot)=>{const a=top[3]+bot[3]*(1-top[3]);if(!a)return [0,0,0,0];return [0,1,2].map(i=>(top[i]*top[3]+bot[i]*bot[3]*(1-top[3]))/a).concat(a)};
 const lum=c=>{const f=v=>{v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4)};return 0.2126*f(c[0])+0.7152*f(c[1])+0.0722*f(c[2])};
 const bgOf=el=>{let layers=[];for(let a=el;a;a=a.parentElement){const c=getComputedStyle(a);if(c.backgroundImage&&c.backgroundImage!=='none')return null;   // picture / gradient behind: not measurable
   const b=rgba(c.backgroundColor);if(b&&b[3]>0){layers.push(b);if(b[3]>=1)break}}
   let col=[255,255,255,1];const root=rgba(getComputedStyle(document.body).backgroundColor);if(root&&root[3]>0)col=over(root,col);
   for(let i=layers.length-1;i>=0;i--)col=over(layers[i],col);return col};
 const seen=new Set();
 for(const el of document.body.querySelectorAll('*')){
   if(/^(SCRIPT|STYLE|SVG|PATH|OPTION|IMG|CANVAS|INPUT|TEXTAREA|SELECT)$/i.test(el.tagName)||el.closest('svg')||hidden(el))continue;
   if(![...el.childNodes].some(n=>n.nodeType===3&&n.textContent.trim().replace(/[✕×•·…|/→←↻▾▴›‹+−\-]/g,'')))continue;
   if(!shown(el)||el.closest('[disabled],.disabled'))continue;
   const cs=getComputedStyle(el);let op=1;for(let a=el;a;a=a.parentElement)op*=+getComputedStyle(a).opacity;
   const bg=bgOf(el);if(!bg)continue;const fg0=rgba(cs.color);if(!fg0)continue;
   const fg=over([fg0[0],fg0[1],fg0[2],fg0[3]*op],bg);
   const L1=lum(fg),L2=lum(bg),ratio=(Math.max(L1,L2)+0.05)/(Math.min(L1,L2)+0.05);
   const fs=parseFloat(cs.fontSize),big=fs>=24||fs>=18.66&&+cs.fontWeight>=700,need=big?3:4.5;
   if(ratio<need-0.05){const k=desc(el);if(!seen.has(k)){seen.add(k);out.push(['CONTRAST',ratio.toFixed(2)+':1 < '+need+' — '+k+' ('+cs.color+' on rgb('+bg.slice(0,3).map(Math.round)+'))'])}}
 }
 // ---- TARGET
 const TGT='button,a[href],select,summary,[role=button],[role=radio],[role=tab],input[type=checkbox],input[type=radio]';
 for(const el of document.querySelectorAll(TGT)){if(hidden(el)||!shown(el))continue;if(md&&!md.contains(el))continue;   // behind an open window: not touchable
   const r=el.getBoundingClientRect();if(r.width>=24&&r.height>=24)continue;
   if(el.tagName==='A'&&[...el.parentElement.childNodes].some(n=>n!==el&&n.nodeType===3&&n.textContent.trim().length>2))continue;   // link inside a sentence (WCAG exception)
   const cx=r.left+r.width/2,cy=r.top+r.height/2;
   // touched 11 px around the centre (a 22-24 px zone): it must still reach the control itself (its zone may be enlarged by ::after)
   for(const [dx,dy] of [[-11,0],[11,0],[0,-11],[0,11]]){const x=cx+dx,y=cy+dy;if(x<0||y<0||x>=W||y>=H)continue;
     const hit=document.elementFromPoint(x,y);
     if(!hit||!(el===hit||el.contains(hit))){out.push(['TARGET',Math.round(r.width)+'×'+Math.round(r.height)+' px, a touch '+Math.abs(dx||dy)+' px from its centre lands on '+(hit?desc(hit):'nothing')+': '+desc(el)]);break}}}
 // ---- FLAGOUT
 for(const fl of document.querySelectorAll('.seg svg,.lbadge svg,.lflag svg,.sh-flag svg')){if(hidden(fl)||!shown(fl))continue;
   const box=fl.closest('button,.lbadge,.lflag,.sh-flag');if(!box)continue;const a=fl.getBoundingClientRect(),b=box.getBoundingClientRect();
   if(a.left<b.left-1||a.right>b.right+1||a.top<b.top-1||a.bottom>b.bottom+1)out.push(['FLAGOUT','flag outside its frame: '+desc(box)])}
 return out;
}"""

SCREENS = [('collection', "location.hash='#collection'"), ('add', "location.hash='#add'"), ('wishlist', "location.hash='#wishlist'"),
           ('value', "location.hash='#evolution'"), ('settings', "location.hash='#data'"), ('card sheet', "location.hash='#collection';setTimeout(()=>openEntry('u5'),50)"),
           ('login', 'openLogin()'), ('sign-up', 'openSignup()'), ('good deals', "location.hash='#wishlist';setTimeout(openDealSheet,50)"),
           ('game list', 'openGameView()')]

def body(s, only):
    sizes = [(390, 844, 'phone'), (1280, 800, 'PC')]
    variants = [('dark', 'fr'), ('light', 'en')] if QUICK else [(th, la) for th in ('dark', 'light') for la in ('fr', 'en')]
    found = {}
    for vw, vh, label in sizes:
        for theme, lang in variants:
            where = f'{label} {theme} {lang}'
            ctx, pg = s.page(vw, vh, settings={'lang': lang, 'theme': theme}, coll=COLL)
            for name, js in SCREENS:
                if only and name != only: continue
                pg.evaluate('closeModal()'); pg.wait_for_timeout(150)
                # windows are opened by the mouse on a PC (the focus goes into them), by touch on a phone
                pg.evaluate(js); pg.wait_for_timeout(700)
                for cat, msg in pg.evaluate(AUDIT):
                    found.setdefault((cat, msg), []).append(f'{where} | {name}')
            s.errors(pg, where)
            ctx.close()
    for (cat, msg), wh in sorted(found.items()):
        s.check(False, f'[{cat}] {msg}\n        in: ' + ' ; '.join(wh[:6]) + (f' … (+{len(wh) - 6})' if len(wh) > 6 else ''))
    s.check(True, f'audit done: {len(sizes) * len(variants) * len(SCREENS)} screens checked')

SABOTAGES = {
    'no-name': {'js': [('tabindex="-1"><button class="iconbtn mclose" id="mclose" aria-label="${t(\'close\')}">✕</button>', 'tabindex="-1"><button class="iconbtn mclose" id="mclose"></button>')], 'only': 'login'},
    'no-dialog': {'js': [('<div class="modal ${cls}" role="dialog" aria-modal="true" tabindex="-1">', '<div class="modal ${cls}" tabindex="-1">')], 'only': 'login'},
    'no-focus': {'js': [("if(h){h.id=h.id||'mtitle';md.setAttribute('aria-labelledby',h.id)}try{md.focus({preventScroll:true})}catch(_){}", "if(h){h.id=h.id||'mtitle';md.setAttribute('aria-labelledby',h.id)}")], 'only': 'login'},
    'contrast': {'css': ':root,[data-theme=light]{--muted:#9aa0ad!important}', 'only': 'settings'},
    'small-target': {'css': '.prio::after{inset:0!important}', 'only': 'wishlist'},
    'no-alt': {'js': [(' alt="${esc(alt)}" data-err="pf">`;', ' data-err="pf">`;')], 'only': 'card sheet'},
    'flag-out': {'css': '.seg svg{position:absolute!important;top:0!important;left:0!important}', 'only': 'add'},
    'dup-id': {'js': [('<p id="aMsg" class="small"', '<p id="aMsg" class="small"></p><p id="aMsg" class="small"')], 'only': 'login'},
    'cq-name': {'js': [('id="cq" aria-label="${t(\'filter_collection\')}" ', 'id="cq" ')], 'only': 'collection'},   # v-151 audit: field named by its placeholder only
    'sheet-title': {'js': [("m.setAttribute('aria-labelledby','shName');", '')], 'only': 'card sheet'},       # v-151 audit: loaded sheet lost its title
    'switch-name': {'js': [('aria-checked="${on}" aria-label="${esc(label)}"', 'aria-checked="${on}"')], 'only': 'settings'},
    'lang': {'js': [("document.documentElement.lang=settings.lang;", "document.documentElement.lang='fr';")], 'only': 'settings'},
}

if __name__ == '__main__':
    main('Accessibilité (a11y_t)', body, SABOTAGES)
