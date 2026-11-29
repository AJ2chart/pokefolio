# Styles in styles.css: never a page without its styles, loaded in <head> before boot.js, one rule per line, allowed by the CSP.
#   python3 tests/css_t.py [--selftest] [--root DIR]
# --selftest: link moved to the end of the page, rules glued on one line, a <style> block back, CSP without 'self': each must be caught.
import functools, http.server, re, sys, threading, time
from playwright.sync_api import sync_playwright

ARGS = sys.argv[1:]
ROOT = ARGS[ARGS.index('--root') + 1] if '--root' in ARGS else '.'

def static(html, css):
    f = []
    if '<style' in html: f.append('index.html still has a <style> block')
    link = re.search(r'<link rel="stylesheet" href="styles\.css\?v=[^"]+">', html)
    head_end, boot = html.find('</head>'), html.find('boot.js')
    if not link: f.append('styles.css is not loaded by a <link rel="stylesheet" href="styles.css?v=…">')
    elif not (link.start() < head_end and link.start() < boot): f.append('styles.css must be loaded in <head>, before boot.js')
    csp = re.search(r'Content-Security-Policy" content="([^"]+)"', html)
    if not csp or not re.search(r"style-src [^;]*'self'", csp.group(1)): f.append("the CSP does not allow the app's own styles (style-src 'self')")
    body = re.sub(r'/\*.*?\*/', '', css, flags=re.S); body = re.sub(r'"[^"]*"|\'[^\']*\'', '""', body)
    for n, line in enumerate(body.split('\n'), 1):
        if re.search(r'\}\s*[^\s}]', line): f.append(f'styles.css line {n}: two rules on the same line'); break
    return f

def first_paint(html, css):
    """With styles.css answering after 1.5 s, the first paint must come after it arrived (the page is never drawn without styles)."""
    class Q(http.server.SimpleHTTPRequestHandler):   # serves the page and styles under test; styles.css answers after 1.5 s
        def log_message(self, *a): pass
        def do_GET(self):
            path = self.path.split('?')[0]
            if path in ('/styles.css', '/index.html'):
                if path == '/styles.css': time.sleep(1.5)
                body = (css if path == '/styles.css' else html).encode()
                self.send_response(200); self.send_header('Content-Type', 'text/css' if path == '/styles.css' else 'text/html; charset=utf-8')
                self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body); return
            return super().do_GET()
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{srv.server_port}'
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox']); pg = b.new_page()
        pg.route('**/*', lambda r, req=None: r.continue_() if r.request.url.startswith(base) else r.abort())
        pg.add_init_script("window.__paint=[];new PerformanceObserver(l=>{for(const e of l.getEntries())window.__paint.push([e.name,e.startTime])}).observe({type:'paint',buffered:true})")
        pg.goto(base + '/index.html', wait_until='load'); pg.wait_for_timeout(600)
        r = pg.evaluate("({paint:window.__paint,css:(performance.getEntriesByType('resource').find(e=>e.name.includes('styles.css'))||{}).responseEnd||null})")
        b.close()
    srv.shutdown()
    fp = min([t for n, t in r['paint']], default=None)
    if r['css'] is None: return ['styles.css was not loaded']
    if fp is None: return []   # nothing painted at all before the check: nothing unstyled either
    return [] if fp >= r['css'] - 1 else [f'the page was painted at {fp:.0f} ms, before its styles arrived ({r["css"]:.0f} ms): shown without styles']

def check(html, css): return static(html, css) + first_paint(html, css)

html = open(f'{ROOT}/index.html', encoding='utf-8').read(); css = open(f'{ROOT}/styles.css', encoding='utf-8').read()
if '--selftest' in ARGS:
    link = re.search(r'<link rel="stylesheet" href="styles\.css\?v=[^"]+">\n', html).group(0)
    cases = {'link at the end': (html.replace(link, '').replace('</body>', link + '</body>'), css),
             'two rules on a line': (html, css.replace('}\n', '} .x{color:red}\n', 1)),
             '<style> back': (html.replace('</head>', '<style>.x{color:red}</style></head>'), css),
             "CSP without 'self'": (re.sub(r"style-src 'self' ", 'style-src ', html), css)}
    missed = 0
    for name, (h, c) in cases.items():
        f = check(h, c); print(('caught ' if f else 'MISSED ') + f'{name:22} ' + (f[0][:110] if f else '')); missed += not f
    print('\ncss selftest: ' + ('every sabotage was caught' if not missed else f'{missed} missed')); sys.exit(1 if missed else 0)
fails = check(html, css)
print(f'===== Styles (css_t): {len(fails)} problème(s) =====')
for f in fails: print('  - ' + f)
sys.exit(1 if fails else 0)
