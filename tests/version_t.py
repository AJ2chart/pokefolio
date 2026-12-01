# Same version everywhere, and tools/bump.mjs moves to the next one correctly.
#   python3 tests/version_t.py [--selftest] [--root DIR]
# 1. index.html: meta app-version, comment APP_VERSION and ?v= of styles.css, boot.js, i18n.js, icons.js and every js/*.js file on disk all equal
# 2. bump.mjs on a copy: number + 1 everywhere, MIN_VERSION untouched (even when it equals the current version)
# 3. bump.mjs refuses an inconsistent page and changes nothing
# --selftest: a file left on an old version, a bump that also changes MIN_VERSION, a bump that forgets a file: each must be caught.
import glob, os, re, shutil, subprocess, sys, tempfile

ARGS = sys.argv[1:]
ROOT = os.path.abspath(ARGS[ARGS.index('--root') + 1] if '--root' in ARGS else '.')
# the code files are the ones on disk (js/*.js): a new file forgotten in the page or in bump.mjs is caught
FILES = ['styles.css', 'boot.js', 'i18n.js', 'icons.js'] + sorted('js/' + os.path.basename(f) for f in glob.glob(f'{ROOT}/js/*.js'))
version = lambda html: re.search(r'name="app-version" content="([^"]+)"', html).group(1)
minv = lambda html: re.search(r'name="app-min-version" content="([^"]+)"', html).group(1)

def places(html, v):
    """Every place that must carry version v: what is wrong (empty list = all good)."""
    out = [] if f'<meta name="app-version" content="{v}">' in html else ['meta app-version']
    if f"APP_VERSION = '{v}'" not in html: out.append('comment APP_VERSION')
    out += [f'{f}?v=' for f in FILES if len(re.findall(rf'(?:src|href)="{re.escape(f)}\?v={re.escape(v)}"', html)) != 1]
    return out

def bump(bump_js, html):
    d = tempfile.mkdtemp(prefix='gv-bump-'); open(f'{d}/index.html', 'w', encoding='utf-8').write(html)
    r = subprocess.run(['node', bump_js, d], capture_output=True, text=True)
    new = open(f'{d}/index.html', encoding='utf-8').read(); shutil.rmtree(d); return r.returncode, new, r.stdout + r.stderr

def check(html, bump_js):
    fails = []
    v = version(html); bad = places(html, v)
    if bad: fails.append(f'index.html: not on version {v}: ' + ', '.join(bad))
    code, new, out = bump(bump_js, html)
    if code: fails.append('bump.mjs failed on the real page: ' + out.strip()[:200])
    else:
        nv = version(new); n0, n1 = int(v.split('-')[1]), int(nv.split('-')[1])
        if n1 != n0 + 1: fails.append(f'bump.mjs: number {n0} → {n1} (expected {n0 + 1})')
        bad = places(new, nv)
        if bad: fails.append(f'bump.mjs left places on the old version: ' + ', '.join(bad))
        if v in new.replace(f'content="{minv(html)}"', ''): fails.append(f'bump.mjs left {v} somewhere in the page')
        if minv(new) != minv(html): fails.append('bump.mjs changed MIN_VERSION')
    same_min = re.sub(r'name="app-min-version" content="[^"]+"', f'name="app-min-version" content="{v}"', html)
    code, new, _ = bump(bump_js, same_min)
    if code or minv(new) != v: fails.append('bump.mjs changed MIN_VERSION when it was equal to the current version')
    broken = html.replace(f'i18n.js?v={v}', 'i18n.js?v=2000.01.01-001')
    code, new, _ = bump(bump_js, broken)
    if code == 0 or new != broken: fails.append('bump.mjs did not refuse an inconsistent page (or changed it anyway)')
    return fails

html = open(f'{ROOT}/index.html', encoding='utf-8').read(); BUMP = f'{ROOT}/tools/bump.mjs'
if '--selftest' in ARGS:
    v = version(html); src = open(BUMP, encoding='utf-8').read(); tmp = tempfile.mkdtemp(prefix='gv-st-')
    def bad_bump(a, z):
        assert a in src, a; p = f'{tmp}/bump_{abs(hash(a))}.mjs'; open(p, 'w', encoding='utf-8').write(src.replace(a, z)); return p
    cases = {'file left on old version': (html.replace(f'js/scan.js?v={v}', 'js/scan.js?v=2000.01.01-001'), BUMP),
             'bump changes MIN_VERSION': (html, bad_bump("const changes = [];", "const changes = [];html = html.split(cur).join('@@CUR@@');html = html.replaceAll('@@CUR@@', cur);html = html.replace(/app-min-version\" content=\"[^\"]+\"/, 'app-min-version\" content=\"' + next + '\"');")),
             'bump forgets a file': (html, bad_bump("'js/scan.js', ", ""))}
    missed = 0
    for name, (h, b) in cases.items():
        f = check(h, b); print(('caught ' if f else 'MISSED ') + f'{name:26} ' + (f[0][:110] if f else '')); missed += not f
    shutil.rmtree(tmp); print('\nversion selftest: ' + ('every sabotage was caught' if not missed else f'{missed} missed')); sys.exit(1 if missed else 0)
fails = check(html, BUMP)
print(f'===== Version partout + bump.mjs (version_t): {len(fails)} problème(s) — version {version(html)} =====')
for f in fails: print('  - ' + f)
sys.exit(1 if fails else 0)
