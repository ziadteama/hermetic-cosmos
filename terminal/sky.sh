# shellcheck shell=bash
# shellcheck disable=SC2034
# Shared local sky and calendar for the terminal greeting and live view.
sky_init() {
  local now stamp year ordinal month day weekday season_month calendar festival text eve=''
  local -a names=("new moon" "waxing crescent" "first quarter" "waxing gibbous" "full moon" "waning gibbous" "last quarter" "waning crescent")
  local -a planets=('☉ sun' '☽ moon' '♂ mars' '☿ mercury' '♃ jupiter' '♀ venus' '♄ saturn')
  local age
  if [[ ${COSMOS_NOW+x} ]]; then now=$COSMOS_NOW; else printf -v now '%(%s)T' -1; fi
  printf -v stamp '%(%Y %j %m %d %w %H)T' "$now"
  read -r year ordinal month day weekday SKY_HOUR <<<"$stamp"
  printf -v SKY_DATE '%(%a %d %b %Y)T' "$now"

  # Count local calendar days from 1970-01-01, after 477 Gregorian leap days.
  year=$(( 10#$year - 1 ))
  SKY_DAY=$(( 365 * (year - 1969) + year / 4 - year / 100 + year / 400 - 477 + 10#$ordinal - 1 ))
  SKY_HOUR=$(( 10#$SKY_HOUR ))
  SKY_NIGHT=$(( SKY_HOUR < 5 ))
  SKY_PLANET="${planets[weekday]}'s day"

  age=$(( ( now - 947182440 ) % 2551443 * 30 / 2551443 ))
  SKY_PHASE=${names[$(( (age * 8 + 15) / 30 % 8 ))]}

  season_month=$(( 10#$month ))
  if [[ ${COSMOS_HEMISPHERE:-} == south ]]; then
    season_month=$(( (season_month + 5) % 12 + 1 ))
  fi
  calendar=$(( season_month * 100 + 10#$day ))
  if (( calendar >= 1221 || calendar < 320 )); then SKY_SEASON=winter
  elif (( calendar < 621 )); then SKY_SEASON=spring
  elif (( calendar < 922 )); then SKY_SEASON=summer
  else SKY_SEASON=autumn
  fi

  # Moving a festival across a short month can also move its eve.
  if [[ ${COSMOS_HEMISPHERE:-} == south ]]; then
    case $calendar in
      430) calendar=0 ;;
      431) calendar=430 ;;
      1029|1030) (( calendar += 1 )) ;;
    esac
  fi

  SKY_FEST=''
  case $calendar in
    1220|1221) festival=yule; text='the sun is reborn' ;;
    131|201) festival=imbolc; text='first stirrings under the snow' ;;
    319|320) festival=ostara; text='day and night in balance' ;;
    430|501) festival=beltane; text='the fire of blossoming' ;;
    620|621) festival=litha; text='the sun at its height' ;;
    731|801) festival=lughnasadh; text='the first harvest' ;;
    921|922) festival=mabon; text='balance before the dark' ;;
    1030|1031) festival=samhain; text='the veil is thin' ;;
    *) return 0 ;;
  esac
  case $calendar in
    1220|131|319|430|620|731|921|1030) eve=' eve' ;;
  esac
  if [[ $festival == yule && -n $eve ]]; then text='the longest night'; fi
  SKY_FEST="✶ $festival$eve · $text"
}

sky_accent() {
  case $SKY_SEASON in
    winter) SKY_ACCENT='{s}❄{0}' ;;
    spring) SKY_ACCENT='{r}❀{0}' ;;
    summer) SKY_ACCENT='{g}☼{0}' ;;
    autumn) SKY_ACCENT='{w}❧{0}' ;;
  esac
}
