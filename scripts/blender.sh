#!/bin/sh
# Finds Blender and runs it without a window. Usage: sh blender.sh -P script.py -- arguments
# Set BLENDER to the program's full path if it is somewhere else.
if [ -z "$BLENDER" ]; then
  for b in "$(command -v blender)" /Applications/Blender.app/Contents/MacOS/Blender "$HOME/Applications/Blender.app/Contents/MacOS/Blender" \
    /snap/bin/blender "/c/Program Files/Blender Foundation"/*/blender.exe; do
    [ -x "$b" ] && BLENDER="$b"  # the last one found wins
  done
fi
[ -x "$BLENDER" ] || { echo "Blender not found. Install it from blender.org, or set BLENDER to its full path." >&2; exit 127; }
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
MODEL_KIT="$(cd "$(dirname "$0")" && pwd)"
export MODEL_KIT
exec "$BLENDER" -b --factory-startup --python-exit-code 1 --python-expr "import os, sys; sys.path.insert(0, os.environ['MODEL_KIT'])" "$@"
