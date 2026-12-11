#!/usr/bin/env bash
# 收尾：暗角 → 提黑 → 颗粒 22 → grain 编码，出桌面母版和手机版（<30 MB）。2026-11-07《The New Phone》实测通过 premium_check。
# usage: finish.sh <输入：视频或 frames/%04d.png> <音频> <输出前缀> [fps=30]
set -euo pipefail
IN="$1"; AUD="$2"; OUT="$3"; FPS="${4:-30}"
FF="${FF:-ffmpeg}"
VF="format=gbrp,vignette=PI/6,lutrgb=r=val*0.96+9:g=val*0.96+8:b=val*0.96+10,format=yuv420p,noise=alls=22:allf=t+u"
case "$IN" in *%*) SRC=(-framerate "$FPS" -i "$IN");; *) SRC=(-i "$IN");; esac
"$FF" -y "${SRC[@]}" -i "$AUD" -map 0:v -map 1:a -vf "$VF" -c:v libx264 -crf 14 -tune grain -preset slow -profile:v high -pix_fmt yuv420p -c:a aac -b:a 256k -shortest -movflags +faststart "${OUT}-master.mp4"
"$FF" -y -i "${OUT}-master.mp4" -c:v libx264 -b:v 13M -maxrate 15M -bufsize 26M -tune grain -preset slow -pix_fmt yuv420p -c:a copy -movflags +faststart "${OUT}-phone.mp4"
ls -lh "${OUT}-master.mp4" "${OUT}-phone.mp4"
echo "下一步：python3 $(cd "$(dirname "$0")/../core/scripts" && pwd)/premium_check.py ${OUT}-master.mp4"
