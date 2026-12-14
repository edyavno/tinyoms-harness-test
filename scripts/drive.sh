#!/usr/bin/env bash
# drive.sh MODEL PROVIDER CAP_USD [REPS] : run every bug x harness x rep for one model, with a spend cap.
#   Anthropic models: cc, fhm, oc3.  OpenAI models: cx, fhm, oc3.
#   Example: OPENROUTER_API_KEY=... scripts/drive.sh openai/gpt-6.3-astra openai 20
# Stops before a run if the key's usage would pass the cap, if the key has too little limit left for OpenRouter's
# per-request hold, or after the same error twice. Existing run folders are skipped, so it can be resumed.
set -uo pipefail
cd "$(dirname "$0")"; source ./common.sh
MODEL=$1; PROVIDER=$2; CAP=$3; REPS=${4:-2}
: "${OPENROUTER_API_KEY:?set OPENROUTER_API_KEY}"
RUNS_DIR=${RUNS_DIR:-$ROOT/runs}
keyj() { curl -s -H "Authorization: Bearer $OPENROUTER_API_KEY" https://openrouter.ai/api/v1/key; }
key() { keyj | python3 -c "import json,sys; print(json.load(sys.stdin)['data']['usage'])"; }
rem() { keyj | python3 -c "import json,sys; d=json.load(sys.stdin)['data']; r=d.get('limit_remaining'); print(r if r is not None else 1e9)"; }
BASE=$(key); echo "baseline key usage $BASE, cap \$$CAP"
export HARD_STOP_USAGE=$(python3 -c "print($BASE + $CAP)")
NEXT=${NEXT_RUN_MAX:-1.00}; MIN_LEFT=${MIN_KEY_LEFT:-2.70}
case "$PROVIDER" in openai) NATIVE=cx;; *) NATIVE=cc;; esac
plan=(); for rep in $(seq 1 "$REPS"); do for b in $BUGS; do plan+=("$NATIVE $b $rep" "fhm $b $rep" "oc3 $b $rep"); done; done
lasterr=""
for spec in "${plan[@]}"; do
  set -- $spec
  [ -d "$RUNS_DIR/${MODEL##*/}/$1-$2-r$3" ] && { echo "skip $spec"; continue; }
  used=$(key); left=$(rem)
  if python3 -c "import sys; sys.exit(0 if $used + $NEXT > $BASE + $CAP else 1)"; then echo "STOP budget used=$used"; break; fi
  if python3 -c "import sys; sys.exit(0 if $left < $MIN_LEFT else 1)"; then echo "STOP key limit: remaining=$left"; break; fi
  echo "== $spec (key usage before: $used, remaining: $left) $(date '+%F %T %Z')"
  out=$(python3 run.py "$1" "$MODEL" "$PROVIDER" "$2" "$3" 2>&1 | tail -1); echo "$out" | cut -c1-400
  err=$(echo "$out" | python3 -c "import json,sys
try:
  m=json.loads(sys.stdin.read()); print('' if (m['exit_code']==0 and not m['killed']) else 'exit=%s killed=%s'%(m['exit_code'],m['killed']))
except Exception: print('runner-error')")
  if [ -n "$err" ]; then echo "ERROR: $err"; [ "$err" = "$lasterr" ] && { echo "STOP same error twice"; break; }; lasterr="$err"; else lasterr=""; fi
done
echo DRIVE_DONE
