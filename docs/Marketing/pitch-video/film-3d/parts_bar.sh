#!/bin/sh
# usage: parts_bar.sh film.mp4 out.mp4 workdir font.ttf   (times come from timeline.json)
set -e
here=$(cd "$(dirname "$0")" && pwd); FF=${FFMPEG:-ffmpeg}
node "$here/parts_bar.js" "$3" "$4"
python3 - "$here/timeline.json" > "$3/filter.txt" <<'P'
import json, sys
at = json.load(open(sys.argv[1]))["at"]
spans = [(at["mangalya"], at["vyapar"]), (at["vyapar"], at["counsel"]), (at["counsel"], at["milavn"]), (at["milavn"], at["leaders"]), (at["samaj"] + 1.0, at["mangalya"])]
chain, last = [], "0:v"
for i, (a, b) in enumerate(spans):
    a, b = a + 0.15, b - 0.25
    chain.append(f"[{i+1}:v]format=rgba,fade=in:st={a}:d=0.3:alpha=1,fade=out:st={b-0.3}:d=0.3:alpha=1[o{i}]")
    chain.append(f"[{last}][o{i}]overlay=enable='between(t,{a},{b})':shortest=0:eof_action=pass[v{i}]")
    last = f"v{i}"
print(";".join(chain) + f";[{last}]format=yuv420p[out]")
P
inputs=""
for n in bar0 bar1 bar2 bar3 line; do inputs="$inputs -loop 1 -framerate 60 -t 100 -i $3/$n.png"; done
$FF -v error -y -i "$1" $inputs -filter_complex "$(cat "$3/filter.txt")" -map "[out]" -map 0:a -c:a copy -c:v libx264 -preset fast -crf 19 -movflags +faststart -shortest "$2"
