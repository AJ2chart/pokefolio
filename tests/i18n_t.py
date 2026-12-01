# Texts of the app (i18n.js): FR and EN complete and in step, nothing empty, one key per line, every key used in the code exists.
#   python3 tests/i18n_t.py [--selftest] [--root DIR]
# --selftest: removes an EN key, empties a value, puts two keys on one line, uses an unknown key: each must be caught.
import json, re, subprocess, sys

ARGS = sys.argv[1:]
ROOT = ARGS[ARGS.index('--root') + 1] if '--root' in ARGS else '.'
LOAD = "const fs=require('fs');const I=new Function(fs.readFileSync(0,'utf8')+';return I18N')();console.log(JSON.stringify({fr:Object.entries(I.fr),en:Object.entries(I.en)}))"

def check(i18n_src, code):
    fails = []
    r = subprocess.run(['node', '-e', LOAD], input=i18n_src, capture_output=True, text=True)
    if r.returncode: return ['i18n.js does not load: ' + r.stderr.strip().split('\n')[0]]
    d = json.loads(r.stdout); fr, en = dict(d['fr']), dict(d['en'])
    fails += [f'key « {k} » is in French but not in English' for k in fr if k not in en]
    fails += [f'key « {k} » is in English but not in French' for k in en if k not in fr]
    if [k for k, _ in d['fr'] if k in en] != [k for k, _ in d['en'] if k in fr]: fails.append('keys are not in the same order in French and English')
    fails += [f'{l}: key « {k} » is empty or not a text' for l, lst in d.items() for k, v in lst if not isinstance(v, str) or not v.strip()]
    for n, line in enumerate(i18n_src.split('\n'), 1):
        if len(re.findall(r"(?:^|,)\s*\w+:\s*['\"]", line)) > 1: fails.append(f'i18n.js line {n}: more than one key on the line')
    used = set(re.findall(r"\bt\(\s*'(\w+)'\s*[,)]", code)) | set(re.findall(r'\bt\(\s*"(\w+)"\s*[,)]', code))
    fails += [f'key « {k} » used by t() in the code but missing from i18n.js' for k in sorted(used) if k not in fr]
    return fails

def files(root):
    src = open(f'{root}/i18n.js', encoding='utf-8').read()
    code = ''.join(open(f'{root}/{f}', encoding='utf-8').read() for f in ['boot.js'] + sorted('js/' + f for f in __import__('os').listdir(f'{root}/js') if f.endswith('.js')))
    return src, code

src, code = files(ROOT)
if '--selftest' in ARGS:
    fr_part, en_part = src.split('\nen:{\n', 1)
    no_en_key = fr_part + '\nen:{\n' + en_part.replace(" nav_add:'Add',\n", '', 1)   # one key removed from the English part only
    cases = {'missing EN key': (no_en_key, code),
             'empty value': (src.replace(" nav_add:'Ajouter',", " nav_add:'',", 1), code),
             'two keys on a line': (src.replace(" nav_add:'Ajouter',\n", " nav_add:'Ajouter', nav_x:'x',\n", 1), code),
             'unknown key used': (src, code + "\nt('cle_qui_nexiste_pas')")}
    missed = 0
    for name, (s2, c2) in cases.items():
        f = check(s2, c2)
        print(('caught ' if f else 'MISSED ') + f'{name:20} ' + (f[0][:110] if f else '')); missed += not f
    print('\ni18n selftest: ' + ('every sabotage was caught' if not missed else f'{missed} missed'))
    sys.exit(1 if missed else 0)
fails = check(src, code)
n = len(re.findall(r'^ \w+:', src, re.M)) // 2
print(f'===== Textes FR/EN (i18n_t): {len(fails)} problème(s) — {n} clés par langue =====')
for f in fails: print('  - ' + f)
sys.exit(1 if fails else 0)
