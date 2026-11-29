# Collection kept in IndexedDB (base « pokefolio », key pf_collection = {ts,data}) with a copy in localStorage.
#   python3 tests/coll_t.py [--slow] [--selftest] [--only <case>]
# cases: migrate, big, foreign, newer, idbwins, background, absent, broken, hang, stuck, slow, flags
import json
from commun import Suite, main, entry, SLOW

A = [entry(i) for i in range(3)]                       # the « real » collection
B = [entry(i, name=f'Copie {i}') for i in range(10, 12)]  # another copy (2 cards)
def js(v): return json.dumps(json.dumps(v))

PUT_IDB = r"""async ([key,val])=>{const db=await new Promise((res,rej)=>{const r=indexedDB.open('pokefolio',1);r.onupgradeneeded=()=>r.result.createObjectStore('kv');
  r.onsuccess=()=>res(r.result);r.onerror=()=>rej(r.error)});await new Promise(res=>{const tx=db.transaction('kv','readwrite');tx.objectStore('kv').put(val,key);tx.oncomplete=res});db.close()}"""
GET_IDB = "async()=>{const r=await idb.get('pf_collection');return r?{ts:r.ts,n:r.data.length,names:r.data.map(e=>e.name),qty:r.data.map(e=>e.qty)}:null}"
NO_IDB = "Object.defineProperty(window,'indexedDB',{value:undefined,configurable:true});"
BROKEN_IDB = "IDBFactory.prototype.open=function(){const r={};setTimeout(()=>{r.error=new DOMException('broken','UnknownError');r.onerror&&r.onerror()},5);return r};"
HANG_IDB = "IDBFactory.prototype.open=function(){return {}};"   # never answers (seen on some phones)
SLOW_IDB = r"""{const o=IDBFactory.prototype.open;IDBFactory.prototype.open=function(...a){const real=o.apply(this,a),f={};
  real.onupgradeneeded=e=>{f.result=real.result;f.onupgradeneeded&&f.onupgradeneeded(e)};
  real.onsuccess=()=>setTimeout(()=>{f.result=real.result;f.onsuccess&&f.onsuccess()},1500);
  real.onerror=()=>{f.error=real.error;f.onerror&&f.onerror()};return f}}"""

def settled(pg):   # the collection has been read (or the 8 s fallback happened) — bounded wait, so a never-ending read fails the test
    pg.wait_for_function('collSettled||collTimedOut', timeout=60000 if SLOW else 20000); pg.wait_for_timeout(50)
def names(pg): settled(pg); return pg.evaluate('collection.map(e=>e.name)')
def reload(s, pg):
    pg.reload(); s.ready(pg)

def body(s, only):
    for name, fn in CASES.items():
        if only in (None, name): fn(s)

def migrate(s):
    # an older version left the collection in localStorage only (no pf_coll_ls): it is moved to IndexedDB, checked, and kept
    ctx, pg = s.page(coll=A)
    s.check(names(pg) == [e['name'] for e in A], 'migrate: the 3 cards are shown')
    rec = pg.evaluate(GET_IDB); meta = json.loads(pg.evaluate("localStorage.getItem('pf_coll_ls')") or 'null')
    s.check(rec and rec['n'] == 3 and pg.evaluate('collIdb') is True, f'migrate: copied into IndexedDB, which is now used ({rec})')
    s.check(meta and meta['len'] == len(pg.evaluate("localStorage.getItem('pf_collection')")) and pg.evaluate("localStorage.getItem('pf_coll_idb')") == '1',
            'migrate: the localStorage copy is marked as ours (pf_coll_ls length) and the move is recorded')
    reload(s, pg)
    s.check(names(pg) == [e['name'] for e in A], 'migrate: same cards after reopening')
    s.errors(pg, 'migrate'); ctx.close()

def big(s):
    # 6 000 cards in IndexedDB, no localStorage copy (too big): everything is read, and a change is saved without a localStorage copy
    big = [entry(i, notes='n' * 120) for i in range(6000)]
    ctx, pg = s.page(seed={'pf_coll_idb': '1'}, before=lambda p: p.evaluate(PUT_IDB, ['pf_collection', {'ts': 1000, 'data': big}]))
    n = (settled(pg), pg.evaluate('collection.length'))[1]
    s.check(n == 6000, f'big: the 6 000 cards are read from IndexedDB ({n})')
    s.check(pg.locator('#cgrid .tile').count() > 0, 'big: Collection shows cards')
    pg.evaluate("collection.find(e=>e.uid==='u5').qty=4;saveCollection()"); pg.wait_for_timeout(1500)
    rec = pg.evaluate(GET_IDB)
    s.check(rec and rec['n'] == 6000 and rec['qty'][5] == 4, 'big: the change is saved in IndexedDB')
    s.check(pg.evaluate("localStorage.getItem('pf_collection')") is None and pg.evaluate("localStorage.getItem('pf_coll_big')") == '1',
            'big: no oversized localStorage copy (marked « big » instead)')
    reload(s, pg)
    s.check((settled(pg), pg.evaluate("[collection.length,collection.find(e=>e.uid==='u5').qty]"))[1] == [6000, 4], 'big: everything there after reopening')
    s.errors(pg, 'big'); ctx.close()

def foreign(s):
    # the localStorage copy was written by someone else (old version, restored by hand): its length differs from pf_coll_ls → it wins
    # (IndexedDB is the newer one by date: only the length tells that the copy is not ours)
    ctx, pg = s.page(coll=B, seed={'pf_coll_ls': {'ts': 1000, 'len': 5}, 'pf_coll_idb': '1'},
                     before=lambda p: p.evaluate(PUT_IDB, ['pf_collection', {'ts': 2000, 'data': A}]))
    s.check(names(pg) == [e['name'] for e in B], f'foreign copy: the copy written by someone else wins ({names(pg)})')
    pg.wait_for_timeout(300); rec = pg.evaluate(GET_IDB)
    s.check(rec and rec['names'] == [e['name'] for e in B], 'foreign copy: it is copied into IndexedDB')
    s.errors(pg, 'foreign'); ctx.close()

def newer(s):
    # the last IndexedDB write did not finish (app killed): the localStorage copy is newer → it wins
    raw = json.dumps(B, separators=(',', ':'))
    ctx, pg = s.page(seed={'pf_collection': raw, 'pf_coll_ls': {'ts': 2000, 'len': len(raw)}, 'pf_coll_idb': '1'}, settings={},
                     before=lambda p: p.evaluate(PUT_IDB, ['pf_collection', {'ts': 1000, 'data': A}]))
    s.check(names(pg) == [e['name'] for e in B], f'newer copy: the newer localStorage copy wins ({names(pg)})')
    pg.wait_for_timeout(300); rec = pg.evaluate(GET_IDB)
    s.check(rec and rec['names'] == [e['name'] for e in B] and rec['ts'] > 2000, 'newer copy: IndexedDB brought up to date')
    s.errors(pg, 'newer'); ctx.close()

def idbwins(s):
    # usual case: IndexedDB is newer than the localStorage copy → IndexedDB is the reference
    raw = json.dumps(B, separators=(',', ':'))
    ctx, pg = s.page(seed={'pf_collection': raw, 'pf_coll_ls': {'ts': 1000, 'len': len(raw)}, 'pf_coll_idb': '1'}, settings={},
                     before=lambda p: p.evaluate(PUT_IDB, ['pf_collection', {'ts': 2000, 'data': A}]))
    s.check(names(pg) == [e['name'] for e in A], f'IndexedDB newer: IndexedDB is the reference ({names(pg)})')
    s.errors(pg, 'idbwins'); ctx.close()

def background(s):
    # a change made just before the app goes to the background is written at once (not after the 150 ms grouping)
    ctx, pg = s.page(coll=A)
    names(pg); pg.wait_for_timeout(300)
    st = pg.evaluate("""()=>{collection[0].qty=7;persistColl();const before=!!collTimer;
      Object.defineProperty(document,'visibilityState',{get:()=>'hidden',configurable:true});document.dispatchEvent(new Event('visibilitychange'));
      return {before,timer:collTimer,dirty:collDirty,ls:JSON.parse(localStorage.getItem('pf_collection'))[0].qty}}""")
    s.check(st['before'] and st['timer'] is None and not st['dirty'] and st['ls'] == 7, f'background: written at once when the app is hidden {st}')
    pg.wait_for_timeout(300); rec = pg.evaluate(GET_IDB)
    s.check(rec and rec['qty'][0] == 7, 'background: IndexedDB has the change')
    pg.evaluate("delete document.visibilityState")
    st = pg.evaluate("()=>{collection[1].qty=5;persistColl();dispatchEvent(new Event('pagehide'));return {timer:collTimer,ls:JSON.parse(localStorage.getItem('pf_collection'))[1].qty}}")
    s.check(st['timer'] is None and st['ls'] == 5, 'background: written at once when the page is left (pagehide)')
    s.errors(pg, 'background'); ctx.close()

def absent(s):
    # no IndexedDB at all (very old browser, some private modes): the app works on localStorage as before
    ctx, pg = s.page(coll=A, init=NO_IDB)
    s.check(names(pg) == [e['name'] for e in A] and pg.evaluate('collIdb') is False, 'IndexedDB absent: cards shown from localStorage')
    pg.evaluate("collection[2].qty=3;saveCollection()"); pg.wait_for_timeout(600)
    reload(s, pg)
    s.check((settled(pg), pg.evaluate("collection[2].qty"))[1] == 3, 'IndexedDB absent: a change is kept after reopening')
    s.check(not pg.locator('.toast').filter(has_text='Storage error').count(), 'IndexedDB absent: no « Storage error »')
    s.errors(pg, 'absent'); ctx.close()

def broken(s):
    # IndexedDB answers with an error: the app stays on localStorage, nothing lost
    ctx, pg = s.page(coll=A, init=BROKEN_IDB)
    s.check(names(pg) == [e['name'] for e in A] and pg.evaluate('collIdb') is False, 'IndexedDB broken: cards shown from localStorage, IndexedDB left aside')
    pg.evaluate("collection[2].qty=6;saveCollection()"); pg.wait_for_timeout(600)
    s.check(json.loads(pg.evaluate("localStorage.getItem('pf_collection')"))[2]['qty'] == 6, 'IndexedDB broken: the change is saved in localStorage')
    s.check(not pg.locator('.toast').filter(has_text='Storage error').count(), 'IndexedDB broken: no « Storage error »')
    s.errors(pg, 'broken'); ctx.close()

def hang(s):
    # IndexedDB never answers but there is a localStorage copy: after 8 s the app goes on with it
    ctx, pg = s.page(coll=A, init=HANG_IDB, wait=False)
    s.ready(pg, timeout=40000)
    got = names(pg)
    s.check(got == [e['name'] for e in A], f'IndexedDB silent: the localStorage copy is used after the wait ({got})')
    pg.evaluate("collection[0].qty=2;saveCollection()"); pg.wait_for_timeout(600)
    s.check(json.loads(pg.evaluate("localStorage.getItem('pf_collection')"))[0]['qty'] == 2, 'IndexedDB silent: changes still saved (localStorage)')
    s.errors(pg, 'hang', journal=False)   # the wait is logged on purpose
    ctx.close()

def stuck(s):
    # IndexedDB never answers and holds the only copy: read-only, a message, and above all nothing written over it
    ctx, pg = s.page(settings={}, seed={'pf_coll_idb': '1', 'pf_coll_big': '1'}, init=HANG_IDB, wait=False,
                     before=lambda p: p.evaluate(PUT_IDB, ['pf_collection', {'ts': 1000, 'data': A}]))
    s.ready(pg, timeout=40000); settled(pg); pg.wait_for_timeout(300)
    s.check(pg.evaluate('collStuck') is True, 'IndexedDB silent, no copy: read-only mode')
    s.check(pg.evaluate("t('coll_stuck_t')") in pg.inner_text('#main'), 'IndexedDB silent, no copy: « collection momentarily unreadable » shown (not an empty collection)')
    pg.evaluate("collection.push({uid:'x1',cardId:'sv01-001',name:'Nouvelle',status:'owned',qty:1});saveCollection()"); pg.wait_for_timeout(600)
    s.check(pg.evaluate("localStorage.getItem('pf_collection')") is None, 'IndexedDB silent, no copy: nothing written in place of the real collection')
    s.check(pg.locator('.toast').count() > 0, 'IndexedDB silent, no copy: a change asks to reload first')
    s.errors(pg, 'stuck', journal=False); ctx.close()

def slow(s):
    # IndexedDB answers late (1.5 s, slow phone): the first screen waits, then shows IndexedDB's cards; the older copy is not written over it
    raw = json.dumps(B, separators=(',', ':'))
    ctx, pg = s.page(seed={'pf_collection': raw, 'pf_coll_ls': {'ts': 1000, 'len': len(raw)}, 'pf_coll_idb': '1'}, settings={}, init=SLOW_IDB,
                     before=lambda p: p.evaluate(PUT_IDB, ['pf_collection', {'ts': 2000, 'data': A}]))
    s.check(names(pg) == [e['name'] for e in A], f'IndexedDB slow: its cards are shown once it answers ({names(pg)})')
    pg.wait_for_timeout(500)
    s.check(pg.locator('#cgrid .tile').count() == 3, f'IndexedDB slow: Collection shows the 3 cards ({pg.locator("#cgrid .tile").count()})')
    rec = pg.evaluate(GET_IDB)
    s.check(rec and rec['names'] == [e['name'] for e in A], 'IndexedDB slow: the older copy was not written over it')
    s.errors(pg, 'slow'); ctx.close()

def flags(s):
    # « already seen » (tour, news) also kept in IndexedDB: a stale localStorage without them must not show the tour again
    ctx, pg = s.page(coll=[], seed={'pf_tour': None, 'pf_news': None})
    pg.wait_for_timeout(2500)
    shown = pg.evaluate("!!document.querySelector('.tour,.tour-ov,#ov')")
    s.check(shown, 'flags (control): a new device with nothing seen gets the guided tour')
    ctx.close()
    ctx, pg = s.page(coll=[], seed={'pf_tour': None, 'pf_news': None},
                     before=lambda p: (p.evaluate(PUT_IDB, ['flag_pf_tour', 1]), p.evaluate(PUT_IDB, ['flag_pf_news', 99])))
    pg.wait_for_timeout(2500)
    s.check(not pg.evaluate("!!document.querySelector('.tour,.tour-ov,#ov')"), 'flags: seen in IndexedDB → no tour / news shown again')
    s.check(pg.evaluate("localStorage.getItem('pf_tour')") == '1', 'flags: localStorage brought up to date')
    s.errors(pg, 'flags'); ctx.close()

CASES = {'migrate': migrate, 'big': big, 'foreign': foreign, 'newer': newer, 'idbwins': idbwins, 'background': background,
         'absent': absent, 'broken': broken, 'hang': hang, 'stuck': stuck, 'slow': slow, 'flags': flags}

SABOTAGES = {
    'no-foreign': {'js': [('const lsForeign=raw!==null&&(!meta||meta.len!==raw.length);', 'const lsForeign=false;')], 'only': 'foreign'},
    'no-newer': {'js': [('const lsNewer=raw!==null&&meta&&rec&&meta.ts>rec.ts;', 'const lsNewer=false;')], 'only': 'newer'},
    'bad-migrate': {'js': [("await idb.setS('pf_collection',{ts,data:collection});\n    const back", "await idb.setS('pf_collection',{ts,data:[]});\n    const back")], 'only': 'migrate'},
    'no-flush': {'js': [("if(document.visibilityState==='hidden'&&collDirty)persistCollNow()", 'if(0)persistCollNow()')], 'only': 'background'},
    'overwrite': {'js': [('{collStuck=true;collection=[]}', '{collection=[]}')], 'only': 'stuck'},
    'big-mirror': {'js': [('if(str.length<=COLL_MIRROR_MAX||!collIdb){', 'if(str.length<=COLL_MIRROR_MAX*9||!collIdb){')], 'only': 'big'},
    'flags-lost': {'js': [('if(v!=null&&(+LS.get(k,0)||0)<+v)LS.set(k,v)', 'if(0)LS.set(k,v)')], 'only': 'flags'},
    'no-fallback': {'js': [("const COLL_WAIT=8000;", "const COLL_WAIT=8e5;")], 'only': 'hang'},
}

if __name__ == '__main__':
    main('Collection dans IndexedDB (coll_t)', body, SABOTAGES)
