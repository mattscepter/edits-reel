#!/bin/bash
# Usage: download_reel.sh [-o folder] [--cookies-from-browser chrome|safari|firefox] <reel link>
# Saves <folder>/<account>_<id>/<account>_<id>.mp4 plus caption.txt, then checks the saved video.
set -uo pipefail
die() { echo "FAILED: $*" >&2; exit 1; }

OUT="./downloaded-reels"; BROWSER=""; URL=""
while [ $# -gt 0 ]; do
  case "$1" in
    -o) [ $# -ge 2 ] || die "-o needs a folder"; OUT="$2"; shift 2 ;;
    --cookies-from-browser) [ $# -ge 2 ] || die "$1 needs a browser name"; BROWSER="$2"; shift 2 ;;
    -*) die "unknown option $1" ;;
    *) [ -z "$URL" ] || die "give one link at a time"; URL="$1"; shift ;;
  esac
done
[ -n "$URL" ] || die "no link given"
for t in uvx ffmpeg ffprobe; do
  command -v $t >/dev/null || die "$t is missing (install with: brew install uv ffmpeg)"
done

case "$URL" in http://*|https://*) ;; *) URL="https://$URL" ;; esac
LINK_RE='^https?://(www\.|m\.)?instagram\.com/'
[[ "$URL" =~ $LINK_RE ]] || die "not an Instagram link: $URL"
# The app's share button can give a /share/ link, which redirects to the real one.
if [[ "$URL" == *instagram.com/share/* ]]; then
  URL=$(curl -sL -m 20 -o /dev/null -w '%{url_effective}' "$URL") || die "could not open the share link"
fi
URL="${URL%%[?#]*}"   # drop tracking such as ?igsh=
case "$URL" in
  */share/*|*/accounts/login*) die "could not open the share link. Open it in a browser and copy the address it lands on." ;;
esac
POST_RE='^https?://(www\.|m\.)?instagram\.com/([^/]+/)?(reel|reels|p|tv)/[A-Za-z0-9_-]+/?$'
[[ "$URL" =~ $POST_RE ]] || die "not a link to a single reel or post: $URL"

WORK=$(mktemp -d) || die "no temp folder"
trap 'rm -rf "$WORK"' EXIT
NAME='%(channel,uploader_id,uploader|instagram)s_%(id)s'
set -- --ignore-config --no-warnings --no-progress --restrict-filenames --no-overwrites \
  -f 'bv*+ba/b' -S 'res,vcodec:h264' --merge-output-format mp4 \
  -o "$OUT/$NAME/$NAME.%(ext)s" \
  --print-to-file 'after_move:%(id)s/%(filepath)s' "$WORK/files" \
  --print-to-file 'after_move:%(webpage_url)s
%(channel,uploader)s, %(upload_date>%Y-%m-%d|date unknown)s

%(description|)s' "$WORK/caption_%(id)s"
[ -z "$BROWSER" ] || set -- "$@" --cookies-from-browser "$BROWSER"

# --refresh-package: Instagram changes often, and an old cached yt-dlp is the usual cause of breakage.
if ! uvx -q --refresh-package yt-dlp --from 'yt-dlp[default,curl-cffi]' yt-dlp "$@" -- "$URL" >"$WORK/log" 2>&1; then
  grep ERROR "$WORK/log" | cut -c1-300 >&2 || tail -5 "$WORK/log" >&2
  if grep -qiE 'empty media response|login|rate.?limit|not available' "$WORK/log"; then
    die "Instagram did not hand over the video. It may be private, deleted, login-only, or Instagram may be limiting requests; it does not say which."
  fi
  die "download failed"
fi
[ -s "$WORK/files" ] || die "nothing was saved (the post may have no video)"

BAD=0
while IFS= read -r LINE; do
  ID="${LINE%%/*}"; F="${LINE#*/}"
  [ -s "$F" ] || { echo "FAILED: missing or empty: $F" >&2; BAD=1; continue; }
  cp "$WORK/caption_$ID" "$(dirname "$F")/caption.txt"
  V=$(ffprobe -v error -select_streams v:0 -show_entries stream=codec_name -of default=nk=1:nw=1 "$F" | head -1)
  [ -n "$V" ] || { echo "FAILED: no readable video in $F" >&2; BAD=1; continue; }
  # QuickTime and most editors cannot open VP9 or AV1.
  if [ "$V" != h264 ] && [ "$V" != hevc ]; then
    echo "Converting $V to h264 so it opens in QuickTime and editors"
    T="${F%.*}.h264.mp4"
    if ffmpeg -nostdin -v error -y -i "$F" -map 0:v:0 -map '0:a?' -c:v libx264 -crf 16 -preset fast \
        -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart "$T"; then
      N="${F%.*}.mp4"; rm -f "$F"; mv "$T" "$N"; F="$N"
    else rm -f "$T"; echo "WARNING: conversion failed, kept the $V file"; fi
  fi
  SIZE=$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0:s=x "$F" | head -1)
  SECS=$(ffprobe -v error -show_entries format=duration -of default=nk=1:nw=1 "$F")
  AUDIO=$(ffprobe -v error -select_streams a:0 -show_entries stream=codec_name -of default=nk=1:nw=1 "$F" | head -1)
  echo "SAVED: $(cd "$(dirname "$F")" && pwd)/$(basename "$F")"
  echo "  $SIZE, ${SECS%.*}s, sound: ${AUDIO:-NONE}"
  [ -n "$AUDIO" ] || echo "WARNING: this file has no sound. The reel may be silent, or Instagram withheld the audio."
done < "$WORK/files"
exit $BAD
