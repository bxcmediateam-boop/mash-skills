#!/bin/bash
# fetch_start.sh <youtube link> <project dir> [minutes=60]
# Downloads ONLY the first N minutes of a (long) YouTube stream in 1080p60 + original audio -> <project>/source.mp4.
# Section cuts (--download-sections / ffmpeg -t on the URL) return 2 s on long live VODs, so this downloads the
# DASH fragments from the start and stops once enough is saved, then joins video + audio and cuts to exactly N min.
set -e
URL="$1"; P="$2"; MIN="${3:-60}"
[ -z "$URL" ] || [ -z "$P" ] && { echo "usage: fetch_start.sh <link> <project dir> [minutes]"; exit 1; }
Y="$HOME/.claude/skills/mash-clipper/.venv/bin/python"; mkdir -p "$P"; cd "$P"
SEC=$((MIN*60))
VF=$("$Y" -m yt_dlp --js-runtimes node -F "$URL" 2>/dev/null | grep -E "^(299|137|298|136) " | head -1 | cut -d' ' -f1); VF=${VF:-299}
"$Y" -m yt_dlp --js-runtimes node --print "%(title)s" "$URL" 2>/dev/null > title.txt || true
grab() {  # format, outfile, bytes-per-second estimate
  local f=$1 o=$2 need=$(( $3 * (SEC + 120) ))
  rm -f "$o"*; ("$Y" -m yt_dlp --js-runtimes node -q -N 4 --fragment-retries 20 -f "$f" -o "$o" "$URL" >"$o.log" 2>&1 &)
  sleep 5
  until [ "$(stat -f%z "$o.part" 2>/dev/null || stat -f%z "$o" 2>/dev/null || echo 0)" -gt "$need" ] || ! pgrep -f "yt_dlp.*-f $f " >/dev/null; do sleep 3; done
  pkill -f "yt_dlp.*-f $f " || true; sleep 2
}
grab "$VF" v.mp4 700000    # ~5.1 Mbit/s 1080p60
grab 140 a.m4a 17000       # 128 kbit/s AAC
V=$(ls v.mp4.part v.mp4 2>/dev/null | head -1); A=$(ls a.m4a.part a.m4a 2>/dev/null | head -1)
ffmpeg -v error -nostdin -y -i "$V" -i "$A" -map 0:v -map 1:a -t "$SEC" -c copy -movflags +faststart source.mp4
rm -f v.mp4* a.m4a* *.ytdl
echo "OK $(ffprobe -v error -show_entries format=duration -of csv=p=0 source.mp4)s  $(ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate -of csv=p=0 source.mp4)  -> $P/source.mp4"
