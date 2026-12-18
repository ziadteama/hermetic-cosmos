#!/usr/bin/env bash
# Hermetic Cosmos greeting. Usage: greet.sh [greet|think|error|dj|sleep|bloom|live|quote|sky [--dry-run]]
C="${COSMOS_DIR:-$HOME/.config/cosmos}"; M="$C/mascot"; mood="${1:-greet}"
[[ $mood == live ]] && exec "$C/live.sh"   # Ouro stays on screen and reacts to your music
[[ $mood == sky ]] && exec "$C/ouro-sky.sh" --once "${@:2}"

if [[ $mood == quote && $# -gt 1 ]]; then
  entry=${3:-}
  if [[ $# != 3 || $2 != add || $entry != ?*\|?* || ${entry#*|} == *\|* || $entry == *$'\n'* ]]; then
    printf '%s\n' 'Usage: ouro quote add "text|author" (one line with exactly one |)' >&2
    exit 1
  fi
  printf '%s\n' "$entry" >> "$C/quotes.txt" || exit 1
  printf '%s\n' 'Quote added.'
  exit 0
fi

if [[ -f "$C/sky.sh" ]]; then
  # shellcheck source=terminal/sky.sh
  source "$C/sky.sh"
  sky_init
  sky_accent
else
  # Preserve the original greeting when upgrading an older installation.
  printf -v now '%(%s)T' -1
  printf -v SKY_DATE '%(%a %d %b %Y)T' "$now"
  age=$(( ( now - 947182440 ) % 2551443 * 30 / 2551443 ))
  names=("new moon" "waxing crescent" "first quarter" "waxing gibbous" "full moon" "waning gibbous" "last quarter" "waning crescent")
  SKY_PHASE=${names[$(( (age * 8 + 15) / 30 % 8 ))]}
  SKY_NIGHT=0 SKY_SEASON='' SKY_FEST='' SKY_DAY=$RANDOM
fi

Q=()
if [[ -r "$C/quotes.txt" ]]; then
  while IFS= read -r line || [[ -n $line ]]; do
    [[ $line =~ [^[:space:]] ]] && Q+=("$line")
  done < "$C/quotes.txt"
fi
pick=''
if [[ ${Q[0]+x} ]]; then
  day=$SKY_DAY
  [[ ${COSMOS_QUOTE:-} == random ]] && day=$RANDOM
  pick=${Q[$(( (day % ${#Q[@]} + ${#Q[@]}) % ${#Q[@]} ))]}
fi
if [[ $mood == quote ]]; then
  [[ -n $pick ]] && printf '%s\n' "$pick"
  exit 0
fi

# with no mood given, Ouro is on the decks while any MPRIS player (Spotify, a browser, VLC…) plays
playing() {
  command -v busctl >/dev/null || return 1
  local n
  for n in $(busctl --user --acquired --no-legend --timeout=1 list 2>/dev/null | awk '$1 ~ /^org\.mpris\.MediaPlayer2\./ {print $1}'); do
    [[ $(busctl --user --timeout=1 get-property "$n" /org/mpris/MediaPlayer2 org.mpris.MediaPlayer2.Player PlaybackStatus 2>/dev/null) == 's "Playing"' ]] && return 0
  done
  return 1
}
if [[ -z ${1:-} ]]; then
  if [[ -f "$M/ouro-dj.txt" ]] && playing; then mood=dj
  elif (( SKY_NIGHT )); then mood=sleep
  fi
fi
case $mood in
  greet|think|error|dj|sleep|bloom) ;;
  *) mood=greet ;;
esac
rgb() { printf '\033[38;2;%d;%d;%dm' "0x${1:1:2}" "0x${1:3:2}" "0x${1:5:2}"; }
declare -A T=( [s]="$(rgb '#c0c8d8')" [m]="$(rgb '#7fa36b')" [r]="$(rgb '#c77d9b')" [g]="$(rgb '#d4af37')"
  [t]="$(rgb '#4fb3a9')" [e]="$(rgb '#e07a5f')" [w]="$(rgb '#9a7b55')" [o]="$(rgb '#6e5a40')"
  [R]="$(rgb '#2f7d75')" [v]="$(rgb '#8a6bd1')" [d]="$(rgb '#a9a3b8')" [0]=$'\033[0m' )
paint() { local l="$1" k; for k in "${!T[@]}"; do l="${l//\{$k\}/${T[$k]}}"; done; printf '%s' "$l"; }
width() { local l=${1//\{[a-zA-Z0-9]\}/}; REPLY=${#l}; }

A=()
art="$M/ouro-$mood.txt"
[[ -f $art ]] || art="$M/ouro-greet.txt"
if [[ -f "$M/custom.png" ]] && command -v chafa >/dev/null; then
  chafa --size=40x20 "$M/custom.png"
elif [[ -f "$M/custom.txt" ]]; then
  mapfile -t A < "$M/custom.txt"
else
  mapfile -t A < "$art"
  if [[ -n $SKY_SEASON && ${A[0]+x} ]]; then
    width "${A[0]}"
    (( REPLY + 2 < 32 )) && A[0]+=" $SKY_ACCENT"
    if [[ $SKY_SEASON == winter ]]; then
      for i in "${!A[@]}"; do
        [[ ${A[i]} == *',\,,/,,'* ]] && A[i]=${A[i]//\{m\}/\{s\}}
      done
    fi
  fi
fi

text="${pick%|*}"; who="${pick##*|}"
I=("" "{g}✡  AS ABOVE, SO BELOW  ✡{0}" "" "{d}$SKY_DATE  ·  {s}☽ $SKY_PHASE{0}")
if [[ -n $SKY_SEASON ]]; then
  I+=("{g}$SKY_PLANET{0}  ·  {m}$SKY_SEASON{0}")
  [[ -n $SKY_FEST ]] && I+=("{g}$SKY_FEST{0}")
fi
I+=("")
if [[ "$who" == ouro ]]; then f=1; while IFS= read -r l; do
    if ((f)); then I+=("{t}ouro:{0} {d}$l{0}"); f=0; else I+=("      {d}$l{0}"); fi
  done < <(fold -s -w 46 <<<"$text")
elif [[ -n $pick ]]; then
  while IFS= read -r l; do I+=("{r}$l{0}"); done < <(fold -s -w 52 <<<"“$text”")
  I+=("{d}            — $who{0}")
fi

n=${#I[@]}
if [[ ${A[0]+x} ]] && (( ${#A[@]} > n )); then n=${#A[@]}; fi
for ((i=0; i<n; i++)); do
  a="${A[i]:-}"; width "$a"; pad=$(( 34 - REPLY )); (( pad < 2 )) && pad=2
  paint "$a"; printf '%*s' "$pad" ''; paint "${I[i]:-}"; printf '\n'
done
