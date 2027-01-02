#!/bin/bash
# Like shot.sh, but renders from a copy of this checkout, so that merging and editing can go on while a picture is being drawn.
#   tools/common/snap_shot.sh shots.json [WIDTHxHEIGHT]
# Only changed files are copied. One copy per running picture (SNAP=name, default "a").
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
COPY="/home/user/.pf_snap/$(basename "$ROOT")_${SNAP:-a}"
mkdir -p "$COPY"
exec 8>"$COPY.lock"
flock 8
rsync -a --delete --exclude .git --exclude .worktrees --exclude .scratch --exclude builds "$ROOT/" "$COPY/"
"$COPY/tools/common/shot.sh" "$@"
