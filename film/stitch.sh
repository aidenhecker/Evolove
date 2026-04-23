#!/usr/bin/env bash
#
# EVOLOVE · stitch.sh
# Takes the Luma-generated clips from ./clips/ + the title cards from
# ./titles-png/ + the piano soundtrack from ./audio/piano.wav, and
# assembles a single 1920×1080 MP4 at 30fps.
#
# Expected directory layout:
#   film/
#   ├── stitch.sh          (this file)
#   ├── FILM.md
#   ├── titles.html
#   ├── panels/
#   │   ├── 01.jpg    … 14.jpg      ← scanned drawings (input to Luma)
#   ├── clips/
#   │   ├── t01-02.mp4                ← Luma Keyframes output, panels 1→2
#   │   ├── t02-03.mp4
#   │   │   …
#   │   └── t13-14.mp4                ← 13 clips, 5s each = 65s
#   ├── titles-png/
#   │   ├── slate.png
#   │   ├── m1.png   m2.png   …       ← screenshot each card at 1920×1080
#   │   ├── end.png
#   │   └── dedication.png
#   ├── audio/
#   │   └── piano.wav                 ← 65s solo-piano soundtrack
#   └── out/
#       └── evolove.mp4                ← the film
#
# Prereqs: ffmpeg installed (brew install ffmpeg).
# Run:     bash stitch.sh
#
# Philosophy: soft crossfades between clips, longer holds on title cards
# than feels natural, piano carries the through-line. No narration.

set -euo pipefail

cd "$(dirname "$0")"
mkdir -p out work

CLIPS=(clips/t01-02.mp4 clips/t02-03.mp4 clips/t03-04.mp4 clips/t04-05.mp4
       clips/t05-06.mp4 clips/t06-07.mp4 clips/t07-08.mp4 clips/t08-09.mp4
       clips/t09-10.mp4 clips/t10-11.mp4 clips/t11-12.mp4 clips/t12-13.mp4
       clips/t13-14.mp4)

# -----------------------------------------------------------------------------
# 1. Verify every input exists before we start.
# -----------------------------------------------------------------------------
for f in "${CLIPS[@]}"; do
  if [[ ! -f "$f" ]]; then
    echo "missing clip: $f" >&2
    echo "run Luma on panel pair ${f##*/t} first." >&2
    exit 1
  fi
done
for f in titles-png/slate.png titles-png/m1.png titles-png/m2.png \
         titles-png/m3.png titles-png/m4.png titles-png/m5.png \
         titles-png/m6.png titles-png/m7.png titles-png/end.png \
         titles-png/dedication.png; do
  [[ -f "$f" ]] || { echo "missing card: $f" >&2; exit 1; }
done
[[ -f audio/piano.wav ]] || { echo "missing audio/piano.wav" >&2; exit 1; }

# -----------------------------------------------------------------------------
# 2. Build title-card video segments at the same 1920×1080 / 30fps spec.
#    Hold each card for its chosen duration.
# -----------------------------------------------------------------------------
make_card () {
  local src=$1 dur=$2 out=$3
  ffmpeg -y -loop 1 -t "$dur" -i "$src" \
    -vf "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=0xF3EEE5,fps=30" \
    -c:v libx264 -pix_fmt yuv420p -profile:v high -preset slow -crf 17 \
    "$out" 2> /dev/null
}

echo "→ rendering title cards…"
make_card titles-png/slate.png       3.5 work/card-slate.mp4
make_card titles-png/m1.png          2.5 work/card-m1.mp4
make_card titles-png/m2.png          2.5 work/card-m2.mp4
make_card titles-png/m3.png          2.5 work/card-m3.mp4
make_card titles-png/m4.png          2.0 work/card-m4.mp4
make_card titles-png/m5.png          2.5 work/card-m5.mp4
make_card titles-png/m6.png          2.5 work/card-m6.mp4
make_card titles-png/m7.png          2.5 work/card-m7.mp4
make_card titles-png/end.png         5.5 work/card-end.mp4
make_card titles-png/dedication.png  4.0 work/card-dedication.mp4

# -----------------------------------------------------------------------------
# 3. Normalise every input clip to 1920×1080 / 30fps / yuv420p so concat is clean.
# -----------------------------------------------------------------------------
echo "→ normalising clips…"
normalise () {
  local src=$1 dst=$2
  ffmpeg -y -i "$src" \
    -vf "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=0xF3EEE5,fps=30" \
    -c:v libx264 -pix_fmt yuv420p -profile:v high -preset slow -crf 17 \
    -an "$dst" 2> /dev/null
}
for i in "${!CLIPS[@]}"; do
  normalise "${CLIPS[$i]}" "work/clip-$(printf '%02d' "$i").mp4"
done

# -----------------------------------------------------------------------------
# 4. Build the full sequence as a concat list.
#    Sequence interleaves cards between clips to time-align the narrative:
#
#    slate → (1→2) → M1 → (2→3) → (3→4) → M2 → (4→5) → (5→6) →
#    M3 → (6→7) → (7→8) → M4 → (8→9) → M5 → (9→10) → (10→11) →
#    M6 → (11→12) → (12→13) → M7 → (13→14) → END → DEDICATION
#
#    Each M card is a movement beat landing just after its key clip.
# -----------------------------------------------------------------------------
echo "→ concatenating…"
cat > work/concat.txt <<EOF
file 'card-slate.mp4'
file 'clip-00.mp4'
file 'card-m1.mp4'
file 'clip-01.mp4'
file 'clip-02.mp4'
file 'card-m2.mp4'
file 'clip-03.mp4'
file 'clip-04.mp4'
file 'card-m3.mp4'
file 'clip-05.mp4'
file 'clip-06.mp4'
file 'card-m4.mp4'
file 'clip-07.mp4'
file 'card-m5.mp4'
file 'clip-08.mp4'
file 'clip-09.mp4'
file 'card-m6.mp4'
file 'clip-10.mp4'
file 'clip-11.mp4'
file 'card-m7.mp4'
file 'clip-12.mp4'
file 'card-end.mp4'
file 'card-dedication.mp4'
EOF

( cd work && ffmpeg -y -f concat -safe 0 -i concat.txt -c copy video-only.mp4 2> /dev/null )

# -----------------------------------------------------------------------------
# 5. Mix in the piano audio. Fade in 2s, fade out 3s.  If the audio is
#    shorter/longer than the video we trim to video length.
# -----------------------------------------------------------------------------
echo "→ mixing audio…"
VIDEO_SECS=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 work/video-only.mp4)
ffmpeg -y -i work/video-only.mp4 -i audio/piano.wav \
  -filter_complex "[1:a]afade=t=in:st=0:d=2,afade=t=out:st=$(awk "BEGIN{print $VIDEO_SECS - 3}"):d=3,atrim=end=$VIDEO_SECS[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 256k -shortest \
  out/evolove.mp4 2> /dev/null

echo
echo "✓ out/evolove.mp4  ($(du -h out/evolove.mp4 | cut -f1), ${VIDEO_SECS%%.*}s)"
echo
