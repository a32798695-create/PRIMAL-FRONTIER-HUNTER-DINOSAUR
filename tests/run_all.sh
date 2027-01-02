#!/bin/bash
# Runs every automatic check of the project, two at a time, and prints one line per suite plus everything that failed.
#   tests/run_all.sh [name filter]
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT" || exit 1
FILTER="${1:-}"
OUT="$(mktemp -d)"
sim() { XDG_DATA_HOME="$(mktemp -d)" timeout 170 godot --headless --fixed-fps 30 --path "$ROOT" "res://$1" 2>&1; }
# saving in the background needs real time
ui_cases() { XDG_DATA_HOME="$(mktemp -d)" timeout 170 godot --headless --path "$ROOT" res://tests/ui/run_tests.tscn 2>&1; }
suite() {
  local name="$1"; shift
  [[ -n "$FILTER" && "$name" != *"$FILTER"* ]] && return
  while (( $(jobs -rp | wc -l) >= 2 )); do wait -n; done
  ( SECONDS=0; "$@" > "$OUT/$name.txt" 2>&1; echo "$? $SECONDS" > "$OUT/$name.code" ) &
}
suite check       tools/common/check.sh
suite flow_hunt   tests/flow/run.sh flow_hunt
suite flow_dino   tests/flow/run.sh flow_dino
suite hunter      tests/hunter/run.sh
suite ui          ui_cases
suite camp        sim tests/people/camp_sim.tscn
suite dino_mode   sim tests/people/dino_mode_sim.tscn
wait
FAILED=0
for f in "$OUT"/*.code; do
  name="$(basename "$f" .code)"; read -r code time < "$f"
  # A suite fails by exit code, by its own FAILED lines or by script errors in the log.
  bad="$(grep -E "^FAILED|^FAIL |SCRIPT ERROR|Parse Error|failures: [1-9]|check: script does not" "$OUT/$name.txt" | head -12)"
  if [[ "$code" != 0 || -n "$bad" ]]; then
    FAILED=$((FAILED + 1)); echo "FAILED  $name (${time} s, exit $code)"; echo "$bad" | sed 's/^/        /'
  else
    echo "ok      $name (${time} s)  $(grep -E "checks|PASS|tests:|check:" "$OUT/$name.txt" | tail -1)"
  fi
done
echo "suites failed: $FAILED   logs: $OUT"
exit "$FAILED"
