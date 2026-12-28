#!/usr/bin/env bash
# finish.sh <video or frames/%04d.png> <audio> <output prefix> [sequence fps]
# Keep the full picture. Fit the phone copy to PHONE_MB decimal MB, including sound.
set -euo pipefail
if [ "$#" -lt 3 ]; then echo "usage: finish.sh <input> <audio> <prefix> [fps]" >&2; exit 2; fi
IN="$1"; AUD="$2"; OUT="$3"; FPS="${4:-30}"
FF="${FF:-ffmpeg}"; PROBE="${FFPROBE:-ffprobe}"; MB="${PHONE_MB:-30}"
mkdir -p "$(dirname "$OUT")"
TMP="$(mktemp -d "${OUT}.tmp.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT
VF="format=gbrp,vignette=PI/6,lutrgb=r=val*0.96+9:g=val*0.96+8:b=val*0.96+10,format=yuv420p,noise=alls=22:allf=t+u"
case "$IN" in *%*) SRC=(-framerate "$FPS" -i "$IN");; *) SRC=(-i "$IN");; esac
duration() {
  "$PROBE" -v error -select_streams "$1" -show_entries stream=duration -of default=nw=1:nk=1 "$2"
}
"$FF" -nostdin -v error "${SRC[@]}" -i "$AUD" -map 0:v:0 -map 1:a:0 -vf "$VF" \
  -c:v libx264 -crf 14 -tune grain -preset slow -profile:v high -pix_fmt yuv420p \
  -c:a aac -b:a 256k -af apad -shortest -movflags +faststart "$TMP/master.mp4"
D="$(duration v:0 "$TMP/master.mp4")"
A="$(duration a:0 "$AUD")"
awk -v d="$D" -v a="$A" 'BEGIN {if(d+0<=0)exit 1; if(a+0>0 && a<d-0.05)print "WARNING: short soundtrack padded with silence. Review the ending."}' >&2
LIMIT="$(awk -v cap="$MB" 'BEGIN {if(cap+0<=0)exit 1; printf "%.0f", cap*1000000}')"
RATE="$(awk -v d="$D" -v n="$LIMIT" 'BEGIN {r=int(n*8*0.94/1000/d-128); print (r>13000?13000:r)}')"
for attempt in 1 2 3; do
  if [ "$RATE" -lt 100 ];then echo "Phone size budget too small. Increase PHONE_MB." >&2; exit 1;fi
  "$FF" -nostdin -v error -y -i "$TMP/master.mp4" -map 0:v:0 -map 0:a:0 \
    -vf "scale='min(iw,1080)':'min(ih,1920)':force_original_aspect_ratio=decrease:force_divisible_by=2" \
    -c:v libx264 -b:v "${RATE}k" -maxrate "${RATE}k" -bufsize "$((2*RATE))k" -tune grain \
    -preset medium -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart "$TMP/phone.mp4"
  SIZE="$(wc -c < "$TMP/phone.mp4")"
  if [ "$SIZE" -lt "$LIMIT" ];then break;fi
  RATE=$((RATE*LIMIT/SIZE*9/10))
done
if [ "$SIZE" -ge "$LIMIT" ];then echo "Phone size exceeds budget" >&2;exit 1;fi
for kind in master phone;do mv "$TMP/$kind.mp4" "$OUT-$kind.mp4";done
ls -lh "$OUT-master.mp4" "$OUT-phone.mp4"
