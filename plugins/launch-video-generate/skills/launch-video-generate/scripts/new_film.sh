#!/bin/sh
# Create a new film project from the starter. usage: new_film.sh <target dir>   (created; must not exist)
HERE="$(cd "$(dirname "$0")" && pwd)"; DST="$1"
[ -n "$DST" ] && [ ! -e "$DST" ] || { echo "usage: new_film.sh <new dir that does not exist yet>"; exit 1; }
mkdir -p "$DST" && cp -R "$HERE/../assets/starter/." "$DST/" && mkdir -p "$DST/renders" "$DST/assets/vo" "$DST/assets/music"
printf '{"id":"film","name":"film"}\n' > "$DST/meta.json"
cp "$HERE/../assets/HANDOFF.template.md" "$DST/HANDOFF.md"
python3 "$HERE/build.py" "$DST" && echo "next: cd $DST && npx --yes hyperframes@0.10.41 check && npx --yes hyperframes@0.10.41 snapshot --at 1,5 --no-end -o snaps"
