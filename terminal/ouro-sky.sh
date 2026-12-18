#!/usr/bin/env bash
# Refresh the live wallpaper when the sky or Ouro changes.
set -uo pipefail
C="${COSMOS_DIR:-$HOME/.config/cosmos}"

once=0
dry_run=0
for arg in "$@"; do
  case $arg in
    --once) once=1 ;;
    --dry-run) dry_run=1 ;;
    *) printf 'Usage: %s [--once] [--dry-run]\n' "${0##*/}" >&2; exit 2 ;;
  esac
done

if (( ! dry_run )); then
  if ! command -v python3 >/dev/null || ! command -v gsettings >/dev/null ||
     ! python3 -I -c 'import PIL' >/dev/null 2>&1; then
    printf '%s\n' 'ouro-sky needs python3, Pillow and gsettings.' >&2
    exit 0
  fi
fi

# shellcheck source=terminal/sky.sh
source "$C/sky.sh" || exit 1

playing() {
  command -v busctl >/dev/null || return 1
  local n
  for n in $(busctl --user --acquired --no-legend --timeout=1 list 2>/dev/null | awk '$1 ~ /^org\.mpris\.MediaPlayer2\./ {print $1}'); do
    [[ $(busctl --user --timeout=1 get-property "$n" /org/mpris/MediaPlayer2 org.mpris.MediaPlayer2.Player PlaybackStatus 2>/dev/null) == 's "Playing"' ]] && return 0
  done
  return 1
}

size=${COSMOS_WALL_SIZE:-3840x2400}
if [[ ! $size =~ ^([1-9][0-9]*)x([1-9][0-9]*)$ ]]; then
  printf '%s\n' 'COSMOS_WALL_SIZE must be WIDTHxHEIGHT with positive dimensions.' >&2
  exit 2
fi
W=${BASH_REMATCH[1]}
H=${BASH_REMATCH[2]}
cache="${XDG_CACHE_HOME:-$HOME/.cache}/cosmos/wallpaper"
state_file="$C/state.json"
garden_file="$C/garden.json"
mood_re='"mood"[[:space:]]*:[[:space:]]*"(greet|think|error|dj|sleep|bloom)"'
updated_re='"updated"[[:space:]]*:[[:space:]]*([0-9]{1,16})[[:space:]]*[,}]'
stage_re='"stage"[[:space:]]*:[[:space:]]*([0-4])[[:space:]]*[,}]'

wall_a="$C/wallpaper-live-a.png"
wall_b="$C/wallpaper-live-b.png"
out=$wall_a
# Start with the other file when the service restarts or Ouro is run manually.
[[ $wall_a -nt $wall_b ]] && out=$wall_b
last_signature=''
last_render=0

while :; do
  printf -v tick '%(%s)T' -1
  now=${COSMOS_NOW:-$tick}
  COSMOS_NOW=$now sky_init
  if (( SKY_HOUR < 5 || SKY_HOUR >= 20 )); then bucket=night
  elif (( SKY_HOUR < 8 )); then bucket=dawn
  elif (( SKY_HOUR < 17 )); then bucket=day
  else bucket=dusk
  fi
  festival=0
  [[ -n $SKY_FEST ]] && festival=1
  moon=$(( (now - 947182440) % 2551443 * 30 / 2551443 ))

  music=0
  mood=greet
  if playing; then music=1; mood=dj
  elif (( SKY_NIGHT )); then mood=sleep
  fi
  if [[ -r $state_file ]]; then
    state=$(< "$state_file")
    if [[ $state =~ $updated_re ]] &&
       (( now * 1000 - 10#${BASH_REMATCH[1]} <= 900000 )) &&
       [[ $state =~ $mood_re ]]; then
      mood=${BASH_REMATCH[1]}
      # 'think' only lasts while Claude works: not worth a redraw
      [[ $mood == think ]] && mood=greet
    fi
  fi
  stage=0
  if [[ -r $garden_file ]]; then
    garden=$(< "$garden_file")
    [[ $garden =~ $stage_re ]] && stage=${BASH_REMATCH[1]}
  fi

  signature="bucket=$bucket season=$SKY_SEASON festival=$festival moon=$moon mood=$mood music=$music stage=$stage"
  (( dry_run )) && printf '%s\n' "$signature"
  if (( once )) || { [[ $signature != "$last_signature" ]] && (( tick - last_render >= 60 )); }; then
    if (( dry_run )); then
      printf 'Would render %sx%s to %s and set both wallpaper URIs\n' "$W" "$H" "$out"
    else
      mkdir -p "$cache" || exit 1
      nice -n 19 python3 -I "$C/wallpaper.py" "$W" "$H" "$out" \
        --state "$state_file" --garden "$garden_file" --music "$music" --cache "$cache" || exit 1
      path=$out
      [[ $path == /* ]] || path="$PWD/$path"
      gsettings set org.gnome.desktop.background picture-uri "file://$path" || exit 1
      gsettings set org.gnome.desktop.background picture-uri-dark "file://$path" || exit 1
    fi
    last_signature=$signature
    printf -v last_render '%(%s)T' -1
    if [[ $out == "$wall_a" ]]; then out=$wall_b; else out=$wall_a; fi
  elif (( dry_run )); then
    printf '%s\n' 'Would leave wallpaper unchanged'
  fi
  (( once )) && exit 0
  sleep 30 || exit 1
done
