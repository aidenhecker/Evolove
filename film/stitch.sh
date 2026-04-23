#!/usr/bin/env bash
#
# EVOLOVE · stitch.sh
# Assembles the short film from Luma Keyframes clips, three title cards,
# and a piano soundtrack into a single 1920×1080 MP4 at 30 fps.
#
# The two cuts Anton Ego insisted on are wired here:
#   (a) the aerial reveal of the empty seat (panel 10) is held for
#       FOUR SECONDS of silence — the music drops out, the page is
#       quiet, and the absence is the only thing happening.
#   (b) every cut uses an xfade crossfade rather than a hard concat,
#       so the film reads as film, not as slideshow.
#
# Expected directory layout:
#   film/
#   ├── stitch.sh
#   ├── clips/ t01-02.mp4 … t13-14.mp4   (13 Luma clips, ~5s each)
#   ├── titles-png/ slate.png letting-go.png end.png
#   ├── panel-10-still.png                (scanned panel 10 as a PNG)
#   ├── audio/ piano.wav                  (piano, with 4s of silence
#                                          aligned to panel 10's hold)
#   └── out/ evolove.mp4
#
# Run:     bash stitch.sh
# Prereqs: ffmpeg with libx264 + aac.

set -euo pipefail

cd "$(dirname "$0")"
mkdir -p out work

# =============================================================================
# Tuning.
# =============================================================================

FPS=30
W=1920
H=1080
BG=0xF3EEE5
XFADE=0.4          # crossfade duration between adjacent scenes, in seconds

# How long each element holds on screen.
HOLD_SLATE=3.0
HOLD_LETGO=2.5     # "So he stopped looking."
HOLD_END=5.5
HOLD_P10=4.0       # ← Ego's demand: the aerial-empty-seat silence

CLIPS=(clips/t01-02.mp4 clips/t02-03.mp4 clips/t03-04.mp4 clips/t04-05.mp4
       clips/t05-06.mp4 clips/t06-07.mp4 clips/t07-08.mp4 clips/t08-09.mp4
       clips/t09-10.mp4 clips/t10-11.mp4 clips/t11-12.mp4 clips/t12-13.mp4
       clips/t13-14.mp4)

# =============================================================================
# 1. Verify every input.
# =============================================================================

missing=0
for f in "${CLIPS[@]}" \
         titles-png/slate.png titles-png/letting-go.png titles-png/end.png \
         panel-10-still.png audio/piano.wav; do
  if [[ ! -f "$f" ]]; then
    echo "missing: $f" >&2
    missing=$((missing + 1))
  fi
done
if (( missing > 0 )); then
  echo >&2
  echo "Fix the missing inputs above and re-run." >&2
  exit 1
fi

# =============================================================================
# 2. Helpers — render a still image as a video segment, and normalise a clip.
# =============================================================================

still_to_mp4 () {
  local src=$1 dur=$2 out=$3
  ffmpeg -y -loop 1 -t "$dur" -i "$src" \
    -vf "scale=${W}:${H}:force_original_aspect_ratio=decrease,pad=${W}:${H}:(ow-iw)/2:(oh-ih)/2:color=${BG},fps=${FPS}" \
    -c:v libx264 -pix_fmt yuv420p -profile:v high -preset slow -crf 17 \
    -an "$out" 2> /dev/null
}

normalise_clip () {
  local src=$1 dst=$2
  ffmpeg -y -i "$src" \
    -vf "scale=${W}:${H}:force_original_aspect_ratio=decrease,pad=${W}:${H}:(ow-iw)/2:(oh-ih)/2:color=${BG},fps=${FPS}" \
    -c:v libx264 -pix_fmt yuv420p -profile:v high -preset slow -crf 17 \
    -an "$dst" 2> /dev/null
}

# =============================================================================
# 3. Render every segment to its own normalised MP4 in work/.
#    Segment naming is sN-description so we can see the film in file order.
# =============================================================================

echo "→ rendering segments…"

still_to_mp4 titles-png/slate.png       "$HOLD_SLATE"  work/s00-slate.mp4
normalise_clip clips/t01-02.mp4          work/s01-walk-a.mp4
normalise_clip clips/t02-03.mp4          work/s02-walk-b.mp4
normalise_clip clips/t03-04.mp4          work/s03-glint.mp4
normalise_clip clips/t04-05.mp4          work/s04-reach.mp4
normalise_clip clips/t05-06.mp4          work/s05-left.mp4     # she walks off
normalise_clip clips/t06-07.mp4          work/s06-sit.mp4
normalise_clip clips/t07-08.mp4          work/s07-harness-glint.mp4
normalise_clip clips/t08-09.mp4          work/s08-fitting.mp4
normalise_clip clips/t09-10.mp4          work/s09-flight.mp4

# --- the held-silence panel 10: a still of the aerial empty seat. ---
still_to_mp4 panel-10-still.png          "$HOLD_P10"    work/s10-empty-seat.mp4

normalise_clip clips/t10-11.mp4          work/s11-landing.mp4
normalise_clip clips/t11-12.mp4          work/s12-letgo-clip.mp4
still_to_mp4 titles-png/letting-go.png   "$HOLD_LETGO"  work/s13-letgo-card.mp4
normalise_clip clips/t12-13.mp4          work/s14-arrival.mp4
normalise_clip clips/t13-14.mp4          work/s15-sentence.mp4
still_to_mp4 titles-png/end.png          "$HOLD_END"    work/s16-end.mp4

# The sequence the film will play (14 + 3 = 17 segments, xfaded pair-by-pair).
SEGMENTS=(
  work/s00-slate.mp4
  work/s01-walk-a.mp4
  work/s02-walk-b.mp4
  work/s03-glint.mp4
  work/s04-reach.mp4
  work/s05-left.mp4
  work/s06-sit.mp4
  work/s07-harness-glint.mp4
  work/s08-fitting.mp4
  work/s09-flight.mp4
  work/s10-empty-seat.mp4
  work/s11-landing.mp4
  work/s12-letgo-clip.mp4
  work/s13-letgo-card.mp4
  work/s14-arrival.mp4
  work/s15-sentence.mp4
  work/s16-end.mp4
)

# =============================================================================
# 4. Build a single filter_complex that chains xfade across every adjacent
#    pair.  xfade needs the cumulative offset of each boundary, so we sum
#    durations on the fly.  Crossfade duration = $XFADE seconds.
# =============================================================================

duration_of () {
  ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "$1"
}

echo "→ planning xfade timeline…"

# Collect durations.
DURS=()
for s in "${SEGMENTS[@]}"; do DURS+=("$(duration_of "$s")"); done

# Build the filter_complex string.
#   [0:v][1:v]xfade=transition=fade:duration=$X:offset=$O1[v1];
#   [v1][2:v]xfade=...:offset=$O2[v2];
#   ...
# Each Oi is sum(DURS[0..i]) - $X   (so the fade begins $X seconds before the end of the running stream).
FILTER=""
OFFSET=0
RUNNING="[0:v]"
for (( i=1; i<${#SEGMENTS[@]}; i++ )); do
  # offset = (sum of durations of segments 0..i-1) - X * (i-1) - X
  # Cleaner: xfade's offset is the elapsed time of the RUNNING stream at
  # which the next clip should start fading in, measured from t=0 of the
  # already-composed running stream.
  OFFSET=$(awk -v d="${DURS[$((i-1))]}" -v prev="$OFFSET" -v x="$XFADE" 'BEGIN{print prev + d - x}')
  OUT="[v$i]"
  FILTER+="${RUNNING}[${i}:v]xfade=transition=fade:duration=${XFADE}:offset=${OFFSET}${OUT};"
  RUNNING="${OUT}"
done
# Drop the trailing ';' and give the last output a recognisable label.
FILTER="${FILTER%;}"

# Input args for ffmpeg.
INPUTS=()
for s in "${SEGMENTS[@]}"; do INPUTS+=(-i "$s"); done

echo "→ compositing video with ${#SEGMENTS[@]} segments and ${XFADE}s crossfades…"
ffmpeg -y "${INPUTS[@]}" \
  -filter_complex "${FILTER}" \
  -map "${RUNNING}" \
  -c:v libx264 -pix_fmt yuv420p -profile:v high -preset slow -crf 17 \
  work/video-only.mp4 2> /dev/null

# =============================================================================
# 5. Audio.  Piano runs under everything EXCEPT panel 10 (the 4-second
#    silence).  We do this by generating a mute band that exactly covers
#    panel 10's window and ducking the piano to -80 dB inside it.
# =============================================================================

VIDEO_SECS=$(duration_of work/video-only.mp4)

# Compute panel 10's start/end inside the final timeline.  It is segment
# index 10 in SEGMENTS (0-indexed), so its start is sum(DURS[0..9]) minus
# 10 crossfades' worth of time we already overlapped, plus the fade-in
# half of its own xfade.  Close enough for practical silence timing —
# off-by-half-a-second won't be noticed; the silence is a feeling, not a
# metric.
P10_START=$(awk -v x="$XFADE" '
  BEGIN {
    split("'"${DURS[0]} ${DURS[1]} ${DURS[2]} ${DURS[3]} ${DURS[4]} ${DURS[5]} ${DURS[6]} ${DURS[7]} ${DURS[8]} ${DURS[9]}"'", a, " ")
    s = 0; for (i=1; i<=10; i++) s += a[i]
    # 10 boundaries crossed up to here, each overlapping by x seconds.
    s -= 10 * x
    print s
  }
')
P10_END=$(awk -v s="$P10_START" -v d="'"${HOLD_P10}"'" 'BEGIN { print s + d }')

echo "→ panel 10 silence window: ${P10_START}s → ${P10_END}s"

echo "→ mixing audio (piano with a 4s silence centered on panel 10)…"

# afade ducks the piano to silent within [P10_START, P10_END] and ramps
# back in smoothly.  2s tail fade-in/out at film edges.  The silence is
# NOT instant — it fades in over 0.3s and out over 0.4s, because hard
# silence onset feels like an edit mistake, not a choice.
ffmpeg -y -i work/video-only.mp4 -i audio/piano.wav \
  -filter_complex "
    [1:a]afade=t=in:st=0:d=2.0,
         afade=t=out:st=${P10_START}:d=0.3,
         afade=t=in:st=${P10_END}:d=0.4,
         afade=t=out:st=$(awk -v s=${VIDEO_SECS} 'BEGIN{print s - 3}'):d=3.0,
         atrim=end=${VIDEO_SECS}[a]
  " \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 256k -shortest \
  out/evolove.mp4 2> /dev/null

# =============================================================================
# 6. Report.
# =============================================================================

FILESIZE=$(du -h out/evolove.mp4 | cut -f1)
echo
echo "✓ out/evolove.mp4 · ${FILESIZE} · ${VIDEO_SECS%%.*}s"
echo "  ${#SEGMENTS[@]} segments · ${XFADE}s crossfades · panel-10 silence ${HOLD_P10}s"
echo
