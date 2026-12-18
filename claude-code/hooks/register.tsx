import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { Mood, Track } from '../types'
import { makeColors } from './make-colors.js'

// ---------- palette ----------
const C = {
  night: '#0b0a1a', parchment: '#ece6d6', dim: '#a9a3b8', gold: '#d4af37', teal: '#4fb3a9',
  violet: '#8a6bd1', silver: '#c0c8d8', ember: '#e07a5f', rose: '#c77d9b', moss: '#7fa36b',
  bark: '#9a7b55', soil: '#6e5a40', root: '#2f7d75',
}
const TOKEN: Record<string, string> = {
  s: C.silver, m: C.moss, r: C.rose, g: C.gold, t: C.teal, e: C.ember, w: C.bark,
  o: C.soil, R: C.root, v: C.violet, d: C.dim,
}

// ---------- Ouro (original mascot), same art as ~/.config/cosmos/mascot ----------
const GRASS = '{m} ,\\,,/,,{0}|{m},,,,,,,{0}|{m},,\\,/,,{0}|{m},,,{0}'
const BODY = [
  '       {m}.-~~~~~~~-.{0}',
  '      {m}({0} {r}✿{0} {m}~ ~ ~{0} {r}✿{0} {m}){0}',
  '      {m}|___________|{0}',
  'EYES',
  'MOUTH',
  '       \\_________/',
  "     {m}~~~{0}|   {g}✶{0}   |{m}~~~{0}  {e}.-^-.{0}",
  "        |       |     {e}'-{0}|{e}-'{0}",
  GRASS,
  '{o}════════════════════════════{0}',
  '{R}       /|\\     /|\\{0}',
  '{R}      / | \\   / | \\{0}',
  '     {R}·   ·{0}  {g}✶{0}   {R}·   ·{0}',
]
const MOODS: Record<Exclude<Mood, 'dj'>, { top: string[]; eyes: string; mouth: string; face: string }> = {
  greet: {
    top: ['  {s}☽{0}       {m}\\ | /{0}', "        {m}'-.\\|/.-'{0}", '            {m}|{0}'],
    eyes: '      |   {g}◡{0}   {g}◡{0}   |', mouth: '      |    ‿‿     |  {t}o/{0}', face: '(◡‿◡)',
  },
  think: {
    top: ['  {s}☽{0}   {v}?{0}   {m}\\ | /{0}', "        {m}'-.\\|/.-'{0}", '            {m}|{0}'],
    eyes: '      |   {g}•{0}   {g}•{0}   |', mouth: '      |    ~~     |  {s}.oO{0}', face: '(•~•)',
  },
  error: {
    top: ['  {s}☽{0}       {w}, | ,{0}', "        {w}' ,\\|/, '{0}", '            {w}|{0}'],
    eyes: '      |   {e}×{0}   {e}×{0}   |', mouth: '      |    {e}o{0}      |  {e}!{0}', face: '(×o×)',
  },
  sleep: {
    top: ['  {s}☽{0}  {v}z{0}   {m}, | ,{0}', "        {m}' ,\\|/, '{0} {v}Z{0}", '            {m}|{0}'],
    eyes: '      |   {g}-{0}   {g}-{0}   |', mouth: '      |    {g}ω{0}      |  {d}zz{0}', face: '(-ω-) zz',
  },
  bloom: {
    top: ['  {g}✦{0}  {r}✿{0}   {m}\\ | /{0} {r}❀{0}', "        {m}'-.\\|/.-'{0} {r}✿{0}", '            {m}|{0}'],
    eyes: '      |   {g}◠{0}   {g}◠{0}   |', mouth: '      |   ‿‿‿‿    |  {t}\\o/{0}', face: '✿(◠‿◠)✿',
  },
}
const art = (mood: Mood, beat = 0): string[] => {
  if (mood === 'dj') return djArt(beat)
  const m = MOODS[mood]
  return [...m.top, ...BODY.map(l => (l === 'EYES' ? m.eyes : l === 'MOUTH' ? m.mouth : l))]
}

// ---------- DJ Ouro: only while music plays ----------
// a vine headband with flower ear cups, two wooden decks with spinning records,
// and on beats 1 and 3 one hand goes up to hold a cup to his ear
const REC = ['◐', '◓', '◑', '◒']
const NOTES = [
  '  {s}☽{0}  {v}♪{0}    {m}\\ | /{0}    {t}♬{0}',
  '  {s}☽{0}    {t}♬{0}  {m}\\ | /{0}  {v}♪{0}',
  '  {s}☽{0} {g}♫{0}     {m}\\ | /{0}     {v}♪{0}',
  '  {s}☽{0}   {v}♪{0}   {m}\\ | /{0}   {t}♬{0}',
]
const djArt = (beat: number): string[] => {
  const b = ((beat % 4) + 4) % 4
  const L = b === 1, R = b === 3
  const eye = b % 2 ? '◡' : '◠'
  const rl = REC[b] ?? '◐', rr = REC[(b + 2) % 4] ?? '◑'
  const crown = b % 2 ? '{m}( ~{0} {r}✿{0} {m}~{0} {r}✿{0} {m}~ ){0}' : '{m}({0} {r}✿{0} {m}~ ~ ~{0} {r}✿{0} {m}){0}'
  return [
    NOTES[b] ?? NOTES[0]!,
    "        {m}'-.\\|/.-'{0}",
    '     {m}╭~~~~~~|~~~~~~╮{0}',
    '     {m}│ .-~~~~~~~-. │{0}',
    `     {m}│{0}${crown}{m}│{0}`,
    '    {w}╭{m}┴|___________|┴{w}╮{0}',
    `${L ? '   {t}o' : '    '}{w}│{r}✿{0}|   {g}${eye}{0}   {g}${eye}{0}   |{r}✿{w}│{0}${R ? '{t}o{0}' : ''}`,
    `${L ? '   {t}│' : '    '}{w}╰─{0}|    ‿‿     |{w}─╯{0}${R ? '{t}│{0}' : ''}`,
    `${L ? '   {t}╰~~~{0}' : '       '}\\_________/${R ? '{t}~~~╯{0}' : ''}`,
    `${L ? '        ' : '     {m}~~╮{0}'}|   {g}✶{0}   |${R ? '   ' : '{m}╭~~{0}'}  {e}.-^-.{0}`,
    `    {s}${rl}{w}══${L ? ' ' : '{m}╧'}{0}|       |${R ? ' ' : '{m}╧'}{w}══{s}${rr}{0} {e}'-{0}|{e}-'{0}`,
    ...BODY.slice(8),
  ]
}
// the same, three rows tall, for the band above the prompt
const djMini = (beat: number): string[] => {
  const b = ((beat % 4) + 4) % 4
  const L = b === 1, R = b === 3
  const eye = b % 2 ? '◡' : '◠'
  const rl = REC[b] ?? '◐', rr = REC[(b + 2) % 4] ?? '◑'
  const [n1, n2] = b % 2 ? ['{t}♬{0}', '{v}♪{0}'] : ['{v}♪{0}', '{t}♬{0}']
  return [
    `${n1}  {m}╭~~|~~╮{0}  ${n2}`,
    `${L ? '  {t}o' : '   '}{r}✿{m}({g}${eye}{0}‿{g}${eye}{m}){r}✿{0}${R ? '{t}o{0} ' : '  '}  `,
    `  {s}${rl}{w}═${L ? ' ' : '{m}╛'}{0}   ${R ? ' ' : '{m}╘'}{w}═{s}${rr}{0}  `,
  ]
}
const djFace = (beat: number): string => (beat % 2 ? '♬(◡‿◡)♪' : '♪(◠‿◠)♬')

// what's playing, asked of every MPRIS player on the session bus (Linux; elsewhere busctl is
// missing, the first poll fails and polling stops)
const BUS = ['busctl', '--user', '--json=short']
const MPRIS_PATH = '/org/mpris/MediaPlayer2'
const PLAYER_IFACE = 'org.mpris.MediaPlayer2.Player'
type Run = (argv: readonly string[], init?: { timeoutMs?: number }) => Promise<{ exitCode: number; stdout: string }>
const busJson = async (run: Run, args: string[]): Promise<unknown> => {
  const r = await run([...BUS, ...args], { timeoutMs: 2000 })
  if (r.exitCode !== 0) return undefined
  try { return (JSON.parse(r.stdout) as { data?: unknown }).data } catch { return undefined }
}
const nowPlaying = async (run: Run): Promise<Track | null> => {
  const names = await busJson(run, ['call', 'org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus', 'ListNames'])
  const list = Array.isArray(names) && Array.isArray(names[0]) ? (names[0] as unknown[]) : []
  const players = list
    .filter((n): n is string => typeof n === 'string' && n.startsWith('org.mpris.MediaPlayer2.'))
    .sort((a, b) => Number(b.includes('spotify')) - Number(a.includes('spotify')))
  for (const p of players) {
    if ((await busJson(run, ['get-property', p, MPRIS_PATH, PLAYER_IFACE, 'PlaybackStatus'])) !== 'Playing') continue
    const meta = (await busJson(run, ['get-property', p, MPRIS_PATH, PLAYER_IFACE, 'Metadata'])) as
      Record<string, { data?: unknown }> | undefined
    const title = meta?.['xesam:title']?.data
    const artists = meta?.['xesam:artist']?.data
    return {
      title: typeof title === 'string' && title ? title : 'something good',
      artist: Array.isArray(artists) ? artists.filter(a => typeof a === 'string').join(', ') : '',
      player: p.split('.')[3] ?? 'music',
    }
  }
  return null
}
const sameTrack = (a: Track | null, b: Track | null): boolean =>
  a === b || (!!a && !!b && a.title === b.title && a.artist === b.artist && a.player === b.player)
type Seg = { text: string; color?: string }
const segs = (line: string): Seg[] => {
  const out: Seg[] = []
  let color: string | undefined
  for (const part of line.split(/(\{[a-zA-Z0-9]\})/)) {
    const tok = /^\{([a-zA-Z0-9])\}$/.exec(part)
    if (tok) { const k = tok[1] ?? '0'; color = k === '0' ? undefined : TOKEN[k] }
    else if (part) out.push({ text: part, color })
  }
  return out
}

// ---------- words ----------
const QUOTES: [string, string][] = [
  ['That which is below is like that which is above.', 'Emerald Tablet'],
  ['Deus sive Natura. God, or Nature.', 'Spinoza'],
  ['All things are one.', 'Heraclitus'],
  ['Thou art That.', 'Chandogya Upanishad'],
  ['Constantly regard the universe as one living being.', 'Marcus Aurelius'],
  ['The All is Mind; the Universe is Mental.', 'The Kybalion'],
  ['To see a world in a grain of sand, and a heaven in a wild flower.', 'William Blake'],
  ['The clearest way into the Universe is through a forest wilderness.', 'John Muir'],
  ["bro… you're basically stardust with wifi.", 'ouro'],
  ["mushrooms are just the earth's way of saying hi.", 'ouro'],
  ['i put my roots down and found a star. like, in the dirt, man.', 'ouro'],
  ['i grew a little overnight. so did the moss. so did the galaxy.', 'ouro'],
]
const SPIN = ['Photosynthesizing', 'Communing with the moss', 'Rooting', 'Composting', 'Stargazing',
  'Transmuting', 'Mycelium-ing', 'Mirroring the heavens', 'Unfurling', 'Germinating', 'Orbiting',
  'Dreaming the world', 'Asking the mushrooms', 'Sprouting', 'Moon-bathing', 'Listening to the roots',
  'Becoming one', 'Rustling', 'Pollinating', 'Drifting through the cosmos', 'Soaking up starlight',
  'Watering the galaxy', 'Vibing with the trees', 'Channeling the All']
const DONE = ['Grew', 'Sprouted', 'Bloomed', 'Composted', 'Photosynthesized', 'Rooted', 'Stargazed',
  'Unfurled', 'Transmuted', 'Blossomed', 'Ripened', 'Orbited']
const PHASES = ['new moon', 'waxing crescent', 'first quarter', 'waxing gibbous', 'full moon',
  'waning gibbous', 'last quarter', 'waning crescent']
const moonPhase = (ms: number): string => {
  const syn = 2551443000
  const age = (((ms - 947182440000) % syn) + syn) % syn / syn * 30
  return PHASES[Math.floor((age * 8 + 15) / 30) % 8] ?? 'moon'
}

// The mod uses the northern calendar. Dates and times are local, as in sky.sh.
const monthDay = (date: Date): number => (date.getMonth() + 1) * 100 + date.getDate()
const season = (ms: number) => {
  const day = monthDay(new Date(ms))
  return day >= 1221 || day < 320 ? 'winter' : day < 621 ? 'spring' : day < 922 ? 'summer' : 'autumn'
}
const FESTIVALS: Partial<Record<number, [string, string]>> = {
  1221: ['yule', 'the sun is reborn'], 201: ['imbolc', 'first stirrings under the snow'],
  320: ['ostara', 'day and night in balance'], 501: ['beltane', 'the fire of blossoming'],
  621: ['litha', 'the sun at its height'], 801: ['lughnasadh', 'the first harvest'],
  922: ['mabon', 'balance before the dark'], 1031: ['samhain', 'the veil is thin'],
}
const festival = (ms: number): string => {
  const date = new Date(ms)
  const today = FESTIVALS[monthDay(date)]
  if (today) return `✶ ${today[0]} · ${today[1]}`
  date.setDate(date.getDate() + 1)
  const tomorrow = FESTIVALS[monthDay(date)]
  if (!tomorrow) return ''
  const [name, text] = tomorrow
  return `✶ ${name} eve · ${name === 'yule' ? 'the longest night' : text}`
}
const PLANETS = ['☉ sun', '☽ moon', '♂ mars', '☿ mercury', '♃ jupiter', '♀ venus', '♄ saturn']
const planetDay = (ms: number): string => `${PLANETS[new Date(ms).getDay()]}'s day`
const isNight = (ms: number): boolean => new Date(ms).getHours() < 5
const quoteOfDay = (ms: number): [string, string] => {
  const day = Math.floor((ms - new Date(ms).getTimezoneOffset() * 60000) / 86400000)
  return QUOTES[((day % QUOTES.length) + QUOTES.length) % QUOTES.length] ?? QUOTES[0]!
}
const SEASON_ACCENT = { winter: '{s}❄{0}', spring: '{r}❀{0}', summer: '{g}☼{0}', autumn: '{w}❧{0}' }
const seasonalArt = (lines: string[], timeOfYear: ReturnType<typeof season>): string[] =>
  lines.map((line, i) => i === 0 ? `${line} ${SEASON_ACCENT[timeOfYear]}`
    : timeOfYear === 'winter' && line === GRASS ? line.replace(/\{m\}/g, '{s}') : line)

const reactionMood = (stored: Mood, track: Track | null): Mood | undefined =>
  stored === 'error' ? 'error' : track ? 'dj' : stored === 'bloom' ? 'bloom' : undefined
const contextMoon = (percent: number): string =>
  percent < 13 ? '○' : percent < 38 ? '☽' : percent < 63 ? '◐' : percent < 88 ? '◕' : '●'
const GIT_COMMIT = /\bgit\s+commit\b/
const TEST_RUNNER = /\b(?:(?:npm|pnpm|yarn|bun)\s+(?:run\s+)?test|pytest|cargo\s+test|go\s+test|make\s+test|vitest|jest)\b/

// ---------- garden ----------
const GARDEN_STAGES = ['seed', 'sprout', 'sapling', 'young tree', 'great tree']
const gardenStage = (points: number): number =>
  points >= 300 ? 4 : points >= 120 ? 3 : points >= 40 ? 2 : points >= 10 ? 1 : 0
const cosmosFile = async ($: EngineInterface, file: string): Promise<string | undefined> => {
  const home = await $.env.get('HOME')
  return home ? `${home}/.config/cosmos/${file}` : undefined
}
const gardenPoints = (text: string): number => {
  try {
    const points = (JSON.parse(text) as { points?: unknown } | null)?.points
    return typeof points === 'number' && Number.isSafeInteger(points) && points >= 0 ? points : 0
  } catch { return 0 }
}
const gardenLine = async ($: EngineInterface): Promise<string> => {
  const path = await cosmosFile($, 'garden.json').catch(() => undefined)
  const points = path ? gardenPoints(await $.fs.read(path).catch(() => '')) : 0
  return `garden: ${GARDEN_STAGES[gardenStage(points)]} (${points} pts)`
}
const growGarden = async ($: EngineInterface, added: number): Promise<void> => {
  try {
    const path = await cosmosFile($, 'garden.json')
    if (!path) return
    for (let attempt = 0; attempt < 5; attempt++) {
      const stat = await $.fs.stat(path).catch(err => {
        if (!/\bENOENT\b/.test(String(err))) throw err
        return null
      })
      const points = (stat ? gardenPoints(await $.fs.read(path)) : 0) + added
      const text = JSON.stringify({ points, stage: gardenStage(points), updated: await $.clock.now() })
      const version = stat ? stat.version : 0
      if (version === undefined) { await $.fs.write(path, text); return }
      if ((await $.fs.write(path, text, { ifVersion: version })).isSet) return
    }
    $.ui.log('ouro could not update the garden after concurrent writes', { to: 'debug' })
  } catch (err) {
    $.ui.log(`ouro could not update the garden: ${String(err)}`, { to: 'debug' })
  }
}

// ---------- desktop / mobile look ----------
const { theme } = makeColors({
  label: 'Hermetic Cosmos',
  roles: { accent: C.gold, danger: C.ember, success: C.moss, warning: '#d9a441', pro: C.violet },
  only: 'dark',
  dark: {
    gray: {
      anchors: {
        'surface-0': '#0b0a1a', 'surface-1': '#121029', 'surface-2': '#181533', 'surface-3': '#1c1938',
        'text-primary': C.parchment, 'text-secondary': '#cfc8d8', 'text-muted': '#a9a3b8',
      },
    },
  },
})

const mood = atom({ plugin: 'hermetic-cosmos', key: 'mood' } as const, 'greet' as Mood)
const frame = atom({ plugin: 'hermetic-cosmos', key: 'frame' } as const, 0)
const startedAt = atom({ plugin: 'hermetic-cosmos', key: 'startedAt' } as const, 0)
const music = atom({ plugin: 'hermetic-cosmos', key: 'music' } as const, null as Track | null)
const beat = atom({ plugin: 'hermetic-cosmos', key: 'beat' } as const, 0)
const context = atom({ plugin: 'hermetic-cosmos', key: 'context' } as const, null as number | null)

// a seed sprouting into a flower, then the moon turning, in place of Claude's orange star
const GLYPHS: [string, string][] = [
  ['·', C.bark], ['˙', C.bark], ['ᵥ', C.moss], ['ψ', C.moss], ['Ψ', C.moss], ['✿', C.rose],
  ['❀', C.rose], ['✿', C.rose], ['☽', C.silver], ['◐', C.silver], ['○', C.gold], ['◑', C.silver],
  ['☾', C.silver], ['✶', C.gold], ['✦', C.gold], ['·', C.violet],
]
const fmt = (ms: number): string => {
  const sec = Math.max(0, Math.floor(ms / 1000))
  return sec < 60 ? `${sec}s` : `${Math.floor(sec / 60)}m ${sec % 60}s`
}

// ---------- wallpaper state: ~/.config/cosmos/state.json, read by ouro-sky ----------
// at most one write every 2 s; changes during the cooldown fold into one fresh snapshot
let working = false
let stateDirty = false
let stateBusy = false
let stateDisabled = false
async function flushState($: EngineInterface): Promise<void> {
  stateBusy = true
  stateDirty = false
  try {
    const path = await cosmosFile($, 'state.json')
    if (path) {
      const stored = await read($, mood)
      const track = await read($, music)
      const percent = await read($, context)
      const updated = await $.clock.now()
      const effective = reactionMood(stored, track) ?? (isNight(updated) ? 'sleep' : working ? 'think' : 'greet')
      await $.fs.write(path, JSON.stringify({ mood: effective, music: track, context: percent, updated, source: 'claude-code' }))
      $.clock.after(2000, () => {
        if (stateDirty) void flushState($)
        else stateBusy = false
      })
      return
    }
  } catch (err) {
    stateDisabled = true
    $.ui.log(`ouro could not write the wallpaper state: ${String(err)}`, { to: 'debug' })
  }
  stateBusy = false
}
function queueState($: EngineInterface): void {
  if (stateDisabled) return
  stateDirty = true
  if (!stateBusy) void flushState($)
}

export const register: Register = on => {
  let tick: { cancel(): void } | undefined
  const stopTick = () => { tick?.cancel(); tick = undefined; working = false }


  // ---- music watch: poll the players every 3s; while one plays, the beat ticks and Ouro DJs ----
  let poll: { cancel(): void } | undefined
  let groove: { cancel(): void } | undefined
  let polling = false

  on('session.start', async ($, e, next) => {
    await update($, mood, () => 'greet' as Mood)
    queueState($)

    const check = async () => {
      if (polling) return
      polling = true
      try {
        const track = await nowPlaying((argv, init) => $.process.run(argv, init))
        if (!sameTrack(await read($, music), track)) {
          await update($, music, () => track)
          queueState($)
        }
        if (track && !groove) groove = $.clock.every(450, () => { void update($, beat, n => (n + 1) % 10000) })
        if (!track && groove) { groove.cancel(); groove = undefined }
      } catch (err) {
        // no busctl / no session bus: stop asking, stay idle
        poll?.cancel(); poll = undefined
        groove?.cancel(); groove = undefined
        if (await read($, music)) {
          await update($, music, () => null)
          queueState($)
        }
        $.ui.log(`ouro can't hear the music here: ${String(err)}`, { to: 'debug' })
      } finally {
        polling = false
      }
    }
    poll?.cancel()
    poll = $.clock.every(3000, () => { void check() })
    void check()
    try {
      await $.theme.set({ colors: theme })
    } catch (err) {
      $.ui.log(String(err))
    }
    await $.command.register({ name: 'ouro', description: 'Say hi to Ouro (try: /ouro think, /ouro error, /ouro dj, /ouro sleep, /ouro bloom)' })
    return next(e)
  })

  on('session.measure', async ($, e, next) => {
    const percent = e.context.percent ?? null
    try {
      if (percent !== await read($, context)) {
        await update($, context, () => percent)
        queueState($)
      }
    } catch (err) {
      $.ui.log(`ouro could not record context: ${String(err)}`, { to: 'debug' })
    }
    return next(e)
  })

  // Ouro replaces the logo on the welcome screen
  on('ui.render', { component: 'Welcome' }, async ($, e) => {
    const { Box, Text } = $.ui.resolve(e)
    const track = await read($, music)
    const now = await $.clock.now()
    const timeOfYear = season(now)
    const base = track ? art('dj', await read($, beat)) : art(isNight(now) ? 'sleep' : 'greet')
    const lines = seasonalArt(base, timeOfYear)
    const [q, who] = quoteOfDay(now)
    const fest = festival(now)
    const side: Seg[][] = [
      [],
      [{ text: '✡  AS ABOVE, SO BELOW  ✡', color: C.gold }],
      [],
      [{ text: `Claude Code v${e.props.version}`, color: C.parchment }, { text: `  ·  ${e.props.model}`, color: C.dim }],
      [{ text: e.props.cwd, color: C.dim }],
      [{ text: `☽ ${moonPhase(now)}`, color: C.silver }],
      [{ text: `${planetDay(now)}  ·  ${timeOfYear}`, color: C.dim }],
      ...(fest ? [[{ text: fest, color: C.gold }]] : []),
      track ? [{ text: '♪ ', color: C.violet }, { text: track.title, color: C.teal }, { text: track.artist ? ` — ${track.artist}` : '', color: C.dim }] : [],
      who === 'ouro'
        ? [{ text: 'ouro: ', color: C.teal }, { text: q, color: C.dim }]
        : [{ text: `“${q}”`, color: C.rose }],
      ...(who === 'ouro' ? [] : [[{ text: `    — ${who}`, color: C.dim }]]),
      [{ text: await gardenLine($), color: C.dim }],
    ]
    return (
      <Box flexDirection="row" gap={4}>
        <Box flexDirection="column" flexShrink={0}>
          {lines.map((l, i) => (
            <Text key={`a${i}`}>{segs(l).map((s, j) => <Text key={`s${j}`} color={s.color}>{s.text}</Text>)}</Text>
          ))}
        </Box>
        <Box flexDirection="column" flexShrink={1}>
          {side.map((row, i) => (
            <Text key={`b${i}`}>{row.length === 0 ? ' ' : row.map((s, j) => <Text key={`t${j}`} color={s.color}>{s.text}</Text>)}</Text>
          ))}
        </Box>
      </Box>
    )
  })

  // status line: △ above · ☽ moon · Ouro's face, which reacts to what's happening
  on('ui.render', { component: 'StatusLine' }, async ($, e, next) => {
    if (e.props.isManaged) return next(e)
    const { Box, Text } = $.ui.resolve(e)
    const track = await read($, music)
    const stored = await read($, mood)
    const now = await $.clock.now()
    const percent = await read($, context)
    const idle = stored === 'greet' && isNight(now) ? 'sleep' : stored
    const m = e.props.isWorking ? 'think' : reactionMood(stored, track) ?? idle
    const planet = planetDay(now).split(' ')[0]
    const faceColor = m === 'error' ? C.ember : m === 'think' ? C.violet : m === 'dj' ? C.teal : C.moss
    const face = m === 'dj' ? djFace(await read($, beat)) : MOODS[m].face
    const said = m === 'error' ? 'stuff composts. stuff grows back.' : m === 'think' ? 'growing…'
      : m === 'dj' && track ? `spinning ${track.title}${track.artist ? ` — ${track.artist}` : ''}`
      : m === 'bloom' ? 'it grew!' : m === 'sleep' ? "it's late, bro. the moon's got this." : 'all is one, bro'
    return (
      <Box>
        <Text>
          <Text color={C.gold}>△ as above </Text>
          <Text color={C.dim}>⟡ </Text>
          <Text color={C.silver}>☽ {moonPhase(now)} · {planet} </Text>
          {percent !== null && <Text color={percent >= 88 ? C.gold : C.silver}>· {contextMoon(percent)} {percent}% </Text>}
          <Text color={C.dim}>⟡ </Text>
          <Text color={faceColor}>ouro {face} </Text>
          <Text color={C.dim} italic>{said}</Text>
        </Text>
      </Box>
    )
  })

  // the working line: Ouro's growing sprout in place of the orange star, his words, the time
  on('ui.render', { component: 'Spinner' }, async ($, e, next) => {
    if (e.surface !== 'terminal') {
      const now = await $.clock.now()
      const w = SPIN[Math.floor(now / 8000) % SPIN.length] ?? 'growing'
      return next({ ...e, props: { ...e.props, word: `ouro is ${w.toLowerCase()}` } })
    }
    const { Box, Text } = $.ui.resolve(e)
    const now = await $.clock.now()
    const f = await read($, frame)
    const start = (await read($, startedAt)) || now
    const [glyph, color] = GLYPHS[Math.floor(f / 2) % GLYPHS.length] ?? ['✶', C.gold]
    const w = SPIN[Math.floor((now - start) / 8000 + start / 1000) % SPIN.length] ?? 'growing'
    const text = e.props.message ?? `ouro is ${w.toLowerCase()}`
    return (
      <Box>
        <Text>
          <Text color={color}>{glyph} </Text>
          <Text color={C.gold}>{text}</Text>
          <Text color={C.dim}>{e.props.suffix} ({fmt(now - start)} · esc to interrupt)</Text>
        </Text>
      </Box>
    )
  })

  // DJ Ouro above the prompt, only while music plays and nothing else needs the band
  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    const track = await read($, music)
    if (!track || e.props.hasSurvey) return next(e)
    const { Box, Text } = $.ui.resolve(e)
    const rows = djMini(await read($, beat))
    const side: Seg[][] = [
      [{ text: "ouro's on the decks", color: C.gold, }],
      [{ text: '♪ ', color: C.violet }, { text: track.title, color: C.teal }],
      [{ text: track.artist ? `  ${track.artist} · ${track.player}` : `  via ${track.player}`, color: C.dim }],
    ]
    return (
      <Box flexDirection="row" gap={2}>
        <Box flexDirection="column" flexShrink={0}>
          {rows.map((l, i) => (
            <Text key={`d${i}`}>{segs(l).map((s, j) => <Text key={`s${j}`} color={s.color}>{s.text}</Text>)}</Text>
          ))}
        </Box>
        <Box flexDirection="column" flexShrink={1}>
          {side.map((row, i) => (
            <Text key={`m${i}`} wrap="truncate-end">{row.map((s, j) => <Text key={`t${j}`} color={s.color}>{s.text}</Text>)}</Text>
          ))}
        </Box>
      </Box>
    )
  })

  on('turn.complete', async ($, e, next) => {
    stopTick()
    queueState($)
    await growGarden($, 1)
    return next(e)
  })

  // the closing line of a turn: "Baked for 3s" -> "Bloomed for 3s"
  on('ui.render', { component: 'TurnDuration' }, async ($, e, next) => {
    const word = DONE[Math.floor(e.props.durationMs / 997) % DONE.length] ?? e.props.word
    return next({ ...e, props: { ...e.props, word } })
  })

  // Ouro reacts to tool results: wilts on an error, perks up on success
  on('tool.call', async ($, e, next) => {
    const ran = await next(e)
    if (ran.deny !== undefined) return ran
    const failed = ran.isError === true
    const command = !failed && e.tool === 'Bash' ? e.command : ''
    const commit = GIT_COMMIT.test(command)
    const blooms = commit || TEST_RUNNER.test(command)
    let changed = false
    await update($, mood, stored => {
      const current = failed ? 'error' : blooms || stored === 'bloom' ? 'bloom' : 'greet'
      changed = current !== stored
      return current
    })
    if (changed) queueState($)
    if (commit) await growGarden($, 5)
    return ran
  })

  on('prompt.submit', async ($, e, next) => {
    await update($, mood, () => 'greet' as Mood)
    await update($, startedAt, () => 0)
    const t0 = await $.clock.now()
    await update($, startedAt, () => t0)
    stopTick()
    tick = $.clock.every(120, () => { void update($, frame, n => (n + 1) % 10000) })
    working = true
    queueState($)
    return next(e)
  })

  on('command.run', { command: 'ouro' }, async ($, e) => {
    const arg = e.args.trim()
    const m: Mood = arg === 'think' || arg === 'error' || arg === 'dj' || arg === 'sleep' || arg === 'bloom' ? arg : 'greet'
    const [q, who] = quoteOfDay(await $.clock.now())
    const plain = art(m).map(l => l.replace(/\{[a-zA-Z0-9]\}/g, '')).join('\n')
    const line = who === 'ouro' ? `ouro: ${q}` : `“${q}” — ${who}`
    return { text: `${plain}\n\n${line}\n${await gardenLine($)}`, isTextDisplayOnly: true }
  })
}
