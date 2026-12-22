#!/bin/bash
# Every test of the repository, one after the other (Contrôle béton). From the repository root:
#   bash tests/tout.sh [--ref <folder of the previous version, for rendu_t>] [--selftest] [--slow]
#   --selftest : also re-introduces real bugs in each suite (they must all be caught)    --slow : also the timing suites on a 6× slower processor
# Full output of every suite in $OUT (default /tmp/gv-tests); the summary shows every problem line, never cut. Exit code 0 only if all pass.
OUT=${OUT:-/tmp/gv-tests}; mkdir -p "$OUT"; REF=""; ST=0; SLOW=0
while [ $# -gt 0 ]; do case "$1" in --ref) REF="$2"; shift;; --selftest) ST=1;; --slow) SLOW=1;; esac; shift; done
bad=0
run() {   # run <name> <command…>
  local name="$1"; shift; local t0=$(date +%s); local log="$OUT/${name//[\/ ]/_}.log"
  "$@" > "$log" 2>&1; local code=$?
  printf '%-28s %s  (%ss)\n' "$name" "$([ $code = 0 ] && echo OK || echo 'ÉCHEC')" "$(( $(date +%s) - t0 ))"
  if [ $code != 0 ]; then bad=$((bad+1)); grep -E '^(FAIL|MISSED|  - |\[)|ERREUR|Error|Traceback' "$log" | sed 's/^/      /'; fi
}
for f in js/*.js boot.js i18n.js icons.js sw.js labo/labo.js labo/trouver.js labo/bord.js labo/reconnaitre.js tools/bump.mjs; do run "syntaxe $f" node --check "$f"; done
run push_t node tests/push_t.mjs
run scelle_t node tests/scelle_t.mjs
for s in version_t decoupage_t i18n_t css_t sw_t v150_t auth_t scanfail_t coll_t pentest_t a11y_t gains_t gradation_t scan_document_t monprix_t prix_t recherche_t liens_t tirer_t boitier_t scelle_app_t formulaire_t rentabilite_t labo_t retex2_t; do run "$s" python3 "tests/$s.py"; done
if [ $SLOW = 1 ]; then for s in v150_t decoupage_t auth_t scanfail_t coll_t gains_t gradation_t scan_document_t tirer_t boitier_t scelle_app_t formulaire_t rentabilite_t; do run "$s --slow" python3 "tests/$s.py" --slow; done; fi
[ -n "$REF" ] && run rendu_t python3 tests/rendu_t.py --ref "$REF"
run controle_beton python3 tests/controle_beton.py
if [ $ST = 1 ]; then
  for s in version_t decoupage_t i18n_t css_t sw_t auth_t scanfail_t coll_t pentest_t a11y_t gains_t gradation_t scan_document_t monprix_t prix_t recherche_t liens_t tirer_t boitier_t scelle_app_t formulaire_t rentabilite_t controle_beton; do run "$s --selftest" python3 "tests/$s.py" --selftest; done
  [ -n "$REF" ] && run "rendu_t --selftest" python3 tests/rendu_t.py --ref "$REF" --quick --selftest
fi
echo; [ $bad = 0 ] && echo "===== TOUT EST VERT =====" || echo "===== $bad suite(s) en échec — sorties complètes dans $OUT ====="
exit $bad
