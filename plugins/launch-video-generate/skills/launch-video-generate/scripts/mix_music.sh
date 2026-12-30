#!/bin/sh
# Mix the music bed under the narration: music ducks while the voice speaks, and the track's own ending lands on the end card.
# usage: mix_music.sh <voice-only.mp4> <music.mp3> <out.mp4> <END>
#   END is a time in the track, in seconds. The film gets the stretch of the track that finishes at END, placed so
#   END falls 0.3 s before the film's last frame. Use the value music_profile.sh suggests (inside the ring-out of the
#   track's final hit), so that hit lands a second or two before the end and rings out on the end card.
#   TARGET_LUFS (default -16) is the loudness of the finished mix; a second pass applies the gain to reach it.
#   MUSIC_DB (default -12) is the bed level before ducking; narration is at -18 LUFS, so -12 on a typical
#   -11 LUFS stock track puts the bed 11-13 dB under the voice and about 8 dB under it in the gaps.
IN="$1"; MUSIC="$2"; OUT="$3"; MEND="$4"; MUSIC_DB="${MUSIC_DB:--12}"; TARGET_LUFS="${TARGET_LUFS:--16}"
# Numbers go to python as arguments, never into its source, and are checked first.
num() { python3 -c 'import sys; float(sys.argv[1])' "$1" 2>/dev/null; }
[ -f "$IN" ] && [ -f "$MUSIC" ] || { echo "usage: mix_music.sh <voice-only.mp4> <music.mp3> <out.mp4> <END>  (input file not found)"; exit 1; }
num "$MEND" || { echo "END must be a number: the track time, in seconds, that should land on the end card (see music_profile.sh)"; exit 1; }
num "$MUSIC_DB" && num "$TARGET_LUFS" || { echo "MUSIC_DB and TARGET_LUFS must be numbers"; exit 1; }
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$IN")
num "$D" || { echo "mix failed: could not read the length of $IN"; exit 1; }
SS=$(python3 -c 'import sys; e, d = map(float, sys.argv[1:]); print(round(e - (d - 0.3), 3))' "$MEND" "$D")
case "$SS" in -*) echo "mix failed: the track has only $MEND s before END but the film is $D s long. Use a longer track or a later END."; exit 1;; esac
FADE=$(python3 -c 'import sys; print(round(float(sys.argv[1]) - 0.5, 3))' "$D")
TMPA="${OUT%.mp4}.mix.m4a"
ffmpeg -v error -y -i "$IN" -ss "$SS" -i "$MUSIC" -filter_complex "
[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[v1][v2];
[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=${MUSIC_DB}dB,afade=t=in:d=1.2,afade=t=out:st=$FADE:d=0.5[m];
[m][v2]sidechaincompress=threshold=0.05:ratio=3:attack=20:release=500:makeup=1[md];
[v1][md]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.89:level=disabled[a]" -map "[a]" -c:a aac -b:a 256k "$TMPA" || { echo "mix failed: could not mix $MUSIC under $IN"; exit 1; }
L=$(ffmpeg -hide_banner -nostats -i "$TMPA" -af ebur128 -f null - 2>&1 | awk '/^ +I:/{v=$2} END{print v}')
num "$L" || { echo "mix failed: could not measure the loudness of the mix"; exit 1; }
G=$(python3 -c 'import sys; t, l = map(float, sys.argv[1:]); print(round(min(t - l, 6), 2))' "$TARGET_LUFS" "$L")
ffmpeg -v error -y -i "$IN" -i "$TMPA" -map 0:v -map 1:a -c:v copy -af "volume=${G}dB,alimiter=limit=0.89:level=disabled" -c:a aac -b:a 192k -movflags +faststart "$OUT" || { echo "mix failed: could not write $OUT (mixed audio kept at $TMPA)"; exit 1; }
rm -f "$TMPA"
NOW=$(python3 -c 'import sys; l, g = map(float, sys.argv[1:]); print(round(l + g, 1))' "$L" "$G")
echo "mixed: was $L LUFS, applied ${G} dB, now about $NOW LUFS (target $TARGET_LUFS; the gain is capped at 6 dB)"
