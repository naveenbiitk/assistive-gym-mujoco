#!/bin/bash
# The checks of section 6 of Paper-1-Next-Experiments that need the simulation, on people who were used before. Nothing of the plan's people.
#
#   bash tools/paper1/checks.sh <python> <workers> <folder> "<part>" <kind> ...
#
# kind: old (the frozen version of the final test, FROZEN=its folder), new, plain, stops, eyes, resumed; who and which methods: second.py, CHECK and WANT.
# It ends with 0 only if every command ended with 0 and every run of the list has its row, of this commit. A folder whose command ended well gets the file "fine" with the commit; only that is not run again. What an earlier try of plain, stops, eyes or resumed left is moved into <folder>/aside first, because these begin anew; new and old go on with the rows that are there. Afterwards: second.py same.
# The compiled model holds how long the paths of its files are, so its checksum depends on the length of the checkout's path: this one's and the frozen one's must be equally long, or no checksum would agree.
# ONLY=612040-612055 before it: only these people, when two machines share a part. A person's runs of all kinds belong on one machine.
# resumed: the new runs again, but cut off once after CUT seconds and then gone on with; the rows must be those of the batch that was never cut off. It counts only if the time was up with some runs done and some not.
set -u
PY=$1 W=$2 O=$3 PART=$4; shift 4
HERE=$(cd "$(dirname "$0")/../.." && pwd); FROZEN=${FROZEN:-$HOME/research/wt/card531-final}
export PYTHONDONTWRITEBYTECODE=1
mkdir -p "$O" || exit 1
wrong=0; did=0
say() { echo "$(date '+%H:%M:%S') $*"; }
[ ${#HERE} = ${#FROZEN} ] || { say "FAILED: $HERE and $FROZEN are not equally long, so the models' checksums cannot agree"; exit 1; }
NOW=$(git -C "$HERE" rev-parse HEAD) && THEN=$(git -C "$FROZEN" rev-parse HEAD) || { say "FAILED: a checkout without a commit"; exit 1; }
orders() { (cd "$HERE" && PYTHONPATH=. "$PY" -m tools.paper1.second orders --kind "$1" --part "$PART"); }      # lines: letters, people
for kind in "$@"; do
  from=$kind; [ "$kind" = resumed ] && from=new
  list=$(orders "$from") || { say "FAILED: no list for $kind"; exit 1; }
  [ -n "$list" ] || { say "$PART has no runs of the kind $kind"; continue; }
  while read -r letters people <&3; do
    [ -z "${ONLY:-}" ] || { [ "${people%-*}" -ge "${ONLY%-*}" ] && [ "${people#*-}" -le "${ONLY#*-}" ]; } || continue
    did=$((did+1))
    out=$O/${kind}_$people
    commit=$NOW; [ "$kind" = old ] && commit=$THEN
    all() { (cd "$HERE" && PYTHONPATH=. "$PY" -m tools.paper1.second count --part "$PART" --methods "$letters" --people "$people" --out "$out" --commit "$commit"); }
    [ "$(cat "$out/fine" 2>/dev/null)" = "$commit" ] && all > /dev/null && { say "there already: $kind $PART $people $letters"; continue; }
    cut='^exit 124, [1-9][0-9]* here, [1-9][0-9]* missing, 0 too many, 0 of another commit$'
    case $kind in
      plain|stops|eyes) anew=1 ;;
      resumed) grep -Eqs "$cut" "$out/cut" && anew=0 || anew=1 ;;            # cut off in the middle as it should be: that one is gone on with
      *) anew=0 ;;
    esac
    if [ $anew = 1 ] && [ -e "$out" ]; then
      mkdir -p "$O/aside" && d=$(mktemp -d "$O/aside/$(date '+%d_%H%M%S')_XXXX") && mv "$out" "$d/" || { say "FAILED: $out could not be put aside"; exit 1; }
      say "an unfinished try is now in $d"
    fi
    case $kind in
      old) cd "$FROZEN" && "$PY" -W ignore -m tools.paper1.run --stage check --part "$PART" --methods "$letters" --people "$people" --workers "$W" --out "$out" ;;
      new) cd "$HERE" && "$PY" -W ignore -m tools.paper1.run --stage check --part "$PART" --methods "$letters" --people "$people" --workers "$W" --out "$out" ;;
      resumed) cd "$HERE" && if [ ! -e "$out/cut" ]; then
          mkdir -p "$out"; timeout -k 20 "${CUT:-180}" "$PY" -W ignore -m tools.paper1.run --stage check --part "$PART" --methods "$letters" --people "$people" --workers "$W" --out "$out"
          e=$?; echo "exit $e, $(all)" > "$out/cut"; say "cut off: $(cat "$out/cut")"; fi
          grep -Eq "$cut" "$out/cut" || { say "the time was not up in the middle: $(cat "$out/cut")"; false; } &&
          "$PY" -W ignore -m tools.paper1.run --stage check --part "$PART" --methods "$letters" --people "$people" --workers "$W" --out "$out" ;;
      plain|stops|eyes) cd "$HERE" && "$PY" -W ignore -m tools.paper1.second run --how "$kind" --part "$PART" --methods "$letters" --people "$people" --workers "$W" --out "$out" ;;
      *) say "FAILED: no kind $kind"; exit 1 ;;
    esac
    e=$?
    all || e=99
    [ $e = 0 ] && echo "$commit" > "$out/fine" && say "fine: $kind $PART $people $letters" || { say "FAILED: $kind $PART $people $letters, exit $e"; wrong=1; }
  done 3<<< "$list"
done
[ $did -gt 0 ] || { say "FAILED: nobody of ${ONLY:-this part} is in the list"; wrong=1; }
[ $wrong = 0 ] && say "CHECKS FINE: $PART, $*" || say "CHECKS NOT FINE: $PART, $*"
exit $wrong
