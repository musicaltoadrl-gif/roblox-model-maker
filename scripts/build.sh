#!/bin/sh
# Builds models and their review sheets. Usage: sh build.sh path/to/Model [more model folders]
# Each folder has a build.py. The full log is in <model>/review/run.log.
kit="$(cd "$(dirname "$0")" && pwd)"
[ $# -gt 0 ] || { echo "Usage: sh build.sh path/to/Model [more model folders]" >&2; exit 2; }
bad=0
for model in "$@"; do
  echo "== $model"
  [ -f "$model/build.py" ] || { echo "no build.py in $model"; bad=1; continue; }
  mkdir -p "$model/review"
  log="$model/review/run.log"
  if sh "$kit/blender.sh" -P "$model/build.py" > "$log" 2>&1 &&
    sh "$kit/blender.sh" -P "$kit/sheet.py" -- "$model" >> "$log" 2>&1; then
    grep -E "OVER|LOOSE|OPEN|TRIS total|^SHEET" "$log"
  else
    bad=1
    grep -vE "^(Blender|Info|Saved|FINISH|$)" "$log" | tail -12
  fi
done
exit $bad
