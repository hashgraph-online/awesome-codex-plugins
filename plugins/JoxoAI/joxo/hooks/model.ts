/**
 * What the mod knows about the project, and every decision about what to say of it. Pure
 * functions, no engine calls: register.tsx fetches and draws, this file reads the server's
 * `team_view` answer (the same JSON as `joxo pulse --json`) and derives the pane, the band, the
 * status entry and the toasts. It is tested alone.
 *
 * The pane answers four questions, in this order: what needs me, what my agents are doing, which
 * tasks I hold, and what my team handed over. Everything a teammate wrote (names, task titles,
 * messages) is untrusted: `plain` cleans it, it is drawn as text, and it never reaches the model.
 */

import type { Tone } from './theme'

/**
 * Code points that never belong in a line of text: controls, zero-width and invisible fillers, Unicode
 * tag characters (they carry hidden text), variation selectors, and bidirectional overrides.
 */
const UNSAFE_RANGES: readonly (readonly [number, number])[] = [
  [0, 0x1f], [0x7f, 0x9f], [0xad, 0xad], [0x34f, 0x34f], [0x61c, 0x61c], [0x115f, 0x1160], [0x17b4, 0x17b5], [0x180b, 0x180f],
  [0x200b, 0x200f], [0x2028, 0x202e], [0x2060, 0x206f], [0x3164, 0x3164], [0xfe00, 0xfe0f], [0xfeff, 0xfeff], [0xffa0, 0xffa0],
  [0xfff9, 0xfffb], [0xe0000, 0xe007f], [0xe0100, 0xe01ef],
]
const isUnsafe = (code: number): boolean => UNSAFE_RANGES.some(([from, to]) => code >= from && code <= to)

/** One line of untrusted text, safe to draw: NFKC-folded (look-alike forms become plain ones), stripped, capped at `max`. */
export function plain(value: unknown, max: number): string {
  if (typeof value !== 'string') return ''
  let cleaned = ''
  for (const char of value.normalize('NFKC')) cleaned += isUnsafe(char.codePointAt(0) ?? 0) ? ' ' : char
  const text = cleaned.replace(/\s+/g, ' ').trim()
  return text.length > max ? `${text.slice(0, Math.max(1, max - 1)).trimEnd()}…` : text
}

/**
 * A sender's name as drawn: the name alone, never a label of its own. A name that could pass for Joxo
 * or Claude Code, or that carries a speaker label's colon, is shown as somebody's name.
 */
export function displayName(value: unknown, max = 60): string {
  const name = plain(value, max).replace(/[:∶：]+/g, ' ').replace(/\s+/g, ' ').trim()
  if (!name) return 'A teammate'
  return /^(joxo|claude|claude code|anthropic|system|assistant|you|me|owner)$/i.test(name) ? `${name} (a teammate)` : name
}

const ABSOLUTE = /^(\/|[A-Za-z]:[\\/])/
// oxlint-disable-next-line typescript/no-misused-spread -- Only code points below 32 are looked at; splitting is fine.
export const isAbsolute = (value: unknown): value is string => typeof value === 'string' && ABSOLUTE.test(value) && value.length < 1024 && ![...value].some(char => (char.codePointAt(0) ?? 0) < 32)

// ---- the reading -------------------------------------------------------------------------------

export type Attention = 'permission' | 'question' | 'finished'
export type Session = { agent: string; folder: string | null; name: string | null; isActive: boolean; attention: Attention | null; lastActiveAt: string | null }
export type Computer = {
  id: string
  name: string
  owner: string | null
  /** One of the person's own computers (this one included). */
  isMine: boolean
  isThis: boolean
  isOnline: boolean
  sessions: Session[] | 'hidden'
  workingOn: string | null
  lastSeen: string | null
}
export type Task = { id: string; title: string; status: string; ownerName: string | null; isHeld: boolean; isMine: boolean; isLapsed: boolean }
export type Item = { id: string; kind: 'message' | 'handoff' | 'decision' | 'blocker'; from: string; at: string | null; body: string; isUnread: boolean; isToMe: boolean }
export type Pulse = {
  project: string
  folder: string | null
  isStale: boolean
  isQuiet: boolean
  syncAgeMs: number | null
  unread: number
  /** This computer first, then the person's other computers, then teammates'. */
  computers: Computer[]
  tasks: Task[]
  tasksDone: number
  items: Item[]
}

export type Reading = { kind: 'ok'; pulse: Pulse } | { kind: 'unpaired' } | { kind: 'error'; reason: string }

type Json = Record<string, unknown>
const isObject = (value: unknown): value is Json => typeof value === 'object' && value !== null && !Array.isArray(value)
const list = (value: unknown): Json[] => (Array.isArray(value) ? value.filter(isObject) : [])
const ATTENTION: readonly string[] = ['permission', 'question', 'finished']
const KINDS: readonly string[] = ['message', 'handoff', 'decision', 'blocker']
/** Board states that mean nobody is on it: anyone may take it. */
const UNHELD = new Set(['open', 'todo', 'partial', 'paused', 'reopened'])

function readSession(raw: Json): Session {
  return {
    agent: plain(raw.agent, 30) || 'agent',
    folder: plain(raw.folder, 120) || null,
    name: plain(raw.name, 200) || null,
    isActive: raw.state === 'active',
    attention: typeof raw.attention === 'string' && ATTENTION.includes(raw.attention) ? (raw.attention as Attention) : null,
    lastActiveAt: typeof raw.last_active_at === 'string' ? raw.last_active_at : null,
  }
}

function readComputer(raw: Json, isThis: boolean): Computer {
  return {
    id: plain(raw.device_id, 128),
    name: plain(raw.name, 80) || (isThis ? 'This computer' : 'A computer'),
    owner: plain(raw.owner, 60) ? displayName(raw.owner) : null,
    isMine: isThis || raw.mine === true,
    isThis,
    isOnline: isThis || raw.online === true,
    sessions: raw.sessions === 'hidden' ? 'hidden' : list(raw.sessions).map(readSession),
    workingOn: plain(raw.working_on, 300) || null,
    lastSeen: typeof raw.last_seen === 'string' ? raw.last_seen : null,
  }
}

/** The server's answer, read defensively: a shape it does not know is an error, not a guess. */
export function parsePulse(text: string): Reading {
  let raw: unknown
  try { raw = JSON.parse(text) } catch { return { kind: 'error', reason: 'Joxo sent an answer this view cannot read' } }
  if (!isObject(raw)) return { kind: 'error', reason: 'Joxo sent an answer this view cannot read' }
  if (raw.paired === false) return { kind: 'unpaired' }
  if (raw.version !== 1 || raw.paired !== true) return { kind: 'error', reason: 'This Joxo is newer than this view; update the Joxo plugin' }
  const project = isObject(raw.project) ? plain(raw.project.name, 60) : ''
  const self = readComputer(isObject(raw.this_computer) ? raw.this_computer : {}, true)
  return {
    kind: 'ok',
    pulse: {
      project: project || 'Joxo',
      folder: isAbsolute(raw.folder) ? raw.folder : null,
      isStale: raw.stale === true,
      isQuiet: raw.quiet_hours === true,
      syncAgeMs: typeof raw.last_sync_age_ms === 'number' ? raw.last_sync_age_ms : null,
      unread: typeof raw.unread === 'number' && raw.unread > 0 ? Math.floor(raw.unread) : 0,
      computers: [self, ...list(raw.peers).map(peer => readComputer(peer, false)).filter(c => c.id && c.id !== self.id)],
      tasks: list(raw.tasks).map(task => {
        const status = plain(task.status, 24) || 'open'
        return {
          id: plain(task.id, 128),
          title: plain(task.title, 400) || '(untitled)',
          status,
          ownerName: plain(task.owner_name, 60) ? displayName(task.owner_name) : null,
          isHeld: !UNHELD.has(status) && Boolean(plain(task.owner_device_id, 128)),
          isMine: task.mine === true,
          isLapsed: task.lease_expired === true,
        }
      }).filter(task => task.id),
      tasksDone: typeof raw.tasks_done === 'number' ? raw.tasks_done : 0,
      items: list(raw.events).filter(event => typeof event.kind === 'string' && KINDS.includes(event.kind)).map(event => ({
        id: plain(event.id, 128),
        kind: event.kind as Item['kind'],
        from: displayName(event.from),
        at: typeof event.at === 'string' ? event.at : null,
        body: plain(event.body, 4000),
        isUnread: event.unread === true,
        isToMe: event.to_this_computer === true,
      })).filter(item => item.id),
    },
  }
}

// ---- words -------------------------------------------------------------------------------------

const AGENT_LABELS: Record<string, string> = {
  'claude-code': 'Claude Code', claude: 'Claude Code', codex: 'Codex', cursor: 'Grok Build', opencode: 'OpenCode', gemini: 'Gemini CLI',
  'gemini-cli': 'Gemini CLI', antigravity: 'Antigravity', zcode: 'ZCode', devin: 'Devin', copilot: 'Copilot', amp: 'Amp',
}
export function agentLabel(agent: string): string {
  return AGENT_LABELS[agent] ?? (agent.replace(/[-_]+/g, ' ').replace(/\b\w/g, c => c.toUpperCase()) || 'Agent')
}

export function ago(iso: string | null, now: number): string {
  const at = iso ? Date.parse(iso) : NaN
  if (!Number.isFinite(at)) return ''
  const seconds = Math.max(0, Math.round((now - at) / 1000))
  if (seconds < 45) return 'now'
  if (Math.round(seconds / 60) < 60) return `${Math.max(1, Math.round(seconds / 60))}m`
  if (Math.round(seconds / 3600) < 24) return `${Math.round(seconds / 3600)}h`
  return `${Math.round(seconds / 86_400)}d`
}

const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? '' : 's'}`

// ---- what needs me -----------------------------------------------------------------------------

export type SessionState = 'waiting' | 'working' | 'idle'
export const stateOf = (s: Session): SessionState =>
  s.attention === 'permission' || s.attention === 'question' ? 'waiting' : s.isActive && s.attention !== 'finished' ? 'working' : 'idle'

export type Need = { key: string; computer: string; label: string; ask: 'permission' | 'question' }

const sessionLabel = (s: Session) => s.name ?? `${agentLabel(s.agent)}${s.folder ? ` in ${s.folder}` : ''}`

/** My own agents that wait on me: a permission ask or a question, on any of my computers. */
export function needsOf(pulse: Pulse): Need[] {
  return pulse.computers.filter(c => c.isMine && Array.isArray(c.sessions)).flatMap(c => (c.sessions as Session[])
    .filter(s => s.attention === 'permission' || s.attention === 'question')
    .map(s => ({ key: [c.id, s.agent, s.folder ?? '', s.name ?? '', s.attention].join('|'), computer: c.isThis ? 'this computer' : c.name, label: sessionLabel(s), ask: s.attention as Need['ask'] })))
}

/** What teammates handed over or wrote to me, newest first. */
export const forMe = (pulse: Pulse): Item[] => pulse.items.filter(item => item.isToMe || item.kind === 'handoff' || item.kind === 'blocker')
const unreadForMe = (pulse: Pulse) => pulse.items.filter(item => item.isToMe && item.isUnread).length

// ---- the band and the status entry ---------------------------------------------------------------

export type Seg = { text: string; tone: Tone; isBold?: boolean }

/** The band speaks only when something waits on me. No news, no band. */
export function bandSegs(pulse: Pulse): Seg[] | null {
  const needs = needsOf(pulse).length
  const unread = Math.max(pulse.unread, unreadForMe(pulse))
  if (!needs && !unread && !pulse.isStale) return null
  const segs: Seg[] = [{ text: ' Joxo ', tone: 'brand', isBold: true }, { text: ` ${pulse.project}`, tone: 'name', isBold: true }]
  if (needs) segs.push({ text: ` · ● ${needs} need${needs === 1 ? 's' : ''} you`, tone: 'amber', isBold: true })
  if (unread) segs.push({ text: ` · ${unread} new for you`, tone: 'lime', isBold: true })
  if (pulse.isStale) segs.push({ text: ' · ○ offline, showing the last it saw', tone: 'red' })
  return segs
}

/** What would bring a hidden band back: a change someone would care about. */
export function signature(pulse: Pulse): string {
  return JSON.stringify([needsOf(pulse).map(n => n.key), pulse.unread, unreadForMe(pulse), pulse.isStale])
}

/** The status entry: project, what waits, and what is new. */
export function statusText(reading: Reading | null): string | undefined {
  if (!reading || reading.kind !== 'ok') return undefined
  const { pulse } = reading
  if (pulse.isStale) return `Joxo · ${pulse.project} · offline`
  const needs = needsOf(pulse).length
  const unread = Math.max(pulse.unread, unreadForMe(pulse))
  return [`Joxo · ${pulse.project}`, needs ? `${needs} need${needs === 1 ? 's' : ''} you` : '', unread ? `${unread} new` : ''].filter(Boolean).join(' · ')
}

// ---- toasts ------------------------------------------------------------------------------------

export const SEEN_KEEP = 300
const FRESH_MS = 30 * 60_000
export const TOAST_WINDOW_MS = 5 * 60_000
export const TOAST_MAX = 3

/**
 * Toasts are only for what waits on me: an agent of mine that needs me, and a handoff addressed to
 * this computer. Each once. The first reading only learns what is there; quiet hours learn without
 * speaking. At most three in five minutes; the rest is one line.
 */
export function pickToasts(pulse: Pulse, seen: readonly string[], opts: { isFirst: boolean; now: number; recent?: readonly number[] }): { toasts: string[]; seen: string[]; log: number[] } {
  const known = new Set(seen)
  const needs = needsOf(pulse).filter(n => !known.has(`need:${n.key}`))
  const handoffs = pulse.items.filter(item => item.kind === 'handoff' && item.isToMe && !known.has(item.id)).filter(item => {
    const at = item.at ? Date.parse(item.at) : NaN
    return !Number.isFinite(at) || opts.now - at <= FRESH_MS
  })
  // A need that ended is forgotten, so the same agent asking again is news again.
  const live = new Set(needsOf(pulse).map(n => `need:${n.key}`))
  const kept = seen.filter(id => !id.startsWith('need:') || live.has(id))
  const nextSeen = [...kept, ...needs.map(n => `need:${n.key}`), ...handoffs.map(h => h.id)].slice(-SEEN_KEEP)
  const log = (opts.recent ?? []).filter(at => opts.now - at < TOAST_WINDOW_MS)
  if (opts.isFirst || pulse.isQuiet) return { toasts: [], seen: nextSeen, log }
  const lines = [
    ...needs.map(n => `${n.label} on ${n.computer} needs you: ${n.ask === 'permission' ? 'a permission ask' : 'a question'}`),
    ...handoffs.map(h => `${h.from} handed you: ${plain(h.body, 100)}`),
  ]
  const room = Math.max(0, TOAST_MAX - log.length)
  const shown = lines.slice(0, room)
  if (lines.length > shown.length && shown.length) shown.push(`and ${lines.length - shown.length} more waiting in /team`)
  return { toasts: shown, seen: nextSeen, log: [...log, ...shown.map(() => opts.now)] }
}

// ---- the pane ----------------------------------------------------------------------------------

export type SessionRow = { key: string; label: string; state: SessionState; note: string }
export type ComputerRow = { id: string; name: string; isThis: boolean; sessions: SessionRow[]; workingOn: string | null }
export type TaskRow = { id: string; title: string; note: string }
export type ItemRow = { id: string; kind: Item['kind']; from: string; when: string; body: string; isUnread: boolean; isToMe: boolean }
export type PersonRow = { name: string; isOnline: boolean; note: string }
export type PaneModel = {
  project: string
  syncNote: string
  isStale: boolean
  needs: Need[]
  computers: ComputerRow[]
  offline: { name: string; seen: string }[]
  tasks: TaskRow[]
  items: ItemRow[]
  team: PersonRow[]
  open: number
}

const RANK: Record<SessionState, number> = { waiting: 0, working: 1, idle: 2 }

function sessionRows(computer: Computer, now: number): SessionRow[] {
  if (!Array.isArray(computer.sessions)) return []
  return computer.sessions.map((s, i) => {
    const state = stateOf(s)
    const note = state === 'waiting' ? (s.attention === 'permission' ? 'needs your OK' : 'has a question') : state === 'working' ? 'working' : `idle ${ago(s.lastActiveAt, now)}`.trim()
    return { key: `${computer.id}:${i}`, label: sessionLabel(s), state, note }
  }).sort((a, b) => RANK[a.state] - RANK[b.state])
}

/** The team: teammates' computers grouped under their owner, one line each. */
function teamRows(pulse: Pulse, now: number): PersonRow[] {
  const byName = new Map<string, Computer[]>()
  for (const c of pulse.computers.filter(c => !c.isMine)) byName.set(c.owner ?? c.name, [...(byName.get(c.owner ?? c.name) ?? []), c])
  return [...byName.entries()].map(([name, computers]) => {
    const online = computers.filter(c => c.isOnline)
    const busy = online.find(c => c.workingOn)
    const hidden = online.some(c => c.sessions === 'hidden')
    const working = online.flatMap(c => (Array.isArray(c.sessions) ? c.sessions : [])).filter(s => stateOf(s) === 'working').length
    const note = !online.length
      ? `offline, seen ${ago(computers.map(c => c.lastSeen).sort().at(-1) ?? null, now)} ago`
      : busy ? `on “${busy.workingOn}”` : working ? `${plural(working, 'agent')} working` : hidden ? 'online, agents private' : 'online'
    return { name, isOnline: online.length > 0, note }
  }).sort((a, b) => Number(b.isOnline) - Number(a.isOnline) || a.name.localeCompare(b.name))
}

export function paneModel(pulse: Pulse, now: number, syncAgeMs: number | null): PaneModel {
  const mine = pulse.computers.filter(c => c.isMine)
  const shown = mine.filter(c => c.isThis || c.isOnline || (Array.isArray(c.sessions) && c.sessions.length))
  return {
    project: pulse.project,
    isStale: pulse.isStale,
    syncNote: pulse.isStale ? 'offline, showing the last it saw' : syncAgeMs === null || syncAgeMs < 45_000 ? 'live' : `updated ${ago(new Date(now - syncAgeMs).toISOString(), now)} ago`,
    needs: needsOf(pulse),
    computers: shown.map(c => ({ id: c.id, name: c.isThis ? `${c.name} (this one)` : c.name, isThis: c.isThis, sessions: sessionRows(c, now), workingOn: c.workingOn })),
    offline: mine.filter(c => !shown.includes(c)).map(c => ({ name: c.name, seen: ago(c.lastSeen, now) })),
    tasks: pulse.tasks.filter(t => t.isMine).map(t => ({ id: t.id, title: t.title, note: t.isLapsed ? 'lease lapsed' : t.status.replace(/_/g, ' ') })),
    items: forMe(pulse).map(item => ({ id: item.id, kind: item.kind, from: item.from, when: ago(item.at, now), body: item.body, isUnread: item.isUnread, isToMe: item.isToMe })),
    team: teamRows(pulse, now),
    open: pulse.tasks.filter(t => !t.isMine && !t.isHeld).length,
  }
}

/** The whole picture as plain lines, for a surface that draws nothing (`claude -p`, a phone). */
export function summaryLines(reading: Reading, now: number): string[] {
  if (reading.kind === 'unpaired') return ['This folder is not connected to a Joxo project. Say “set up Joxo” to your agent.']
  if (reading.kind === 'error') return [`Joxo could not be read (${reading.reason}).`]
  const model = paneModel(reading.pulse, now, null)
  const lines = [`Joxo · ${model.project}${model.isStale ? ' (offline, last known)' : ''}`]
  lines.push(model.needs.length ? `Needs you: ${model.needs.map(n => `${n.label} on ${n.computer}`).join('; ')}` : 'Nothing needs you.')
  for (const c of model.computers) lines.push(`${c.name}: ${c.sessions.length ? c.sessions.map(s => `${s.label} (${s.note})`).join(', ') : 'no agents running'}`)
  lines.push(model.tasks.length ? `Your tasks: ${model.tasks.map(t => t.title).join('; ')}` : 'You hold no tasks.')
  for (const item of model.items.slice(0, 5)) lines.push(`${item.from}, ${item.kind}${item.when ? ` ${item.when} ago` : ''}: ${item.body}`)
  for (const person of model.team) lines.push(`${person.name}: ${person.note}`)
  if (model.open) lines.push(`${plural(model.open, 'task')} open on the board.`)
  return lines
}

// ---- refreshing ----------------------------------------------------------------------------------

/** How a /take argument finds its task: an id or id prefix first, then words of the title. */
export function findTasks(pulse: Pulse, query: string): Task[] {
  const q = plain(query, 200).toLowerCase()
  if (!q) return []
  const free = pulse.tasks.filter(t => !t.isMine && (!t.isHeld || t.isLapsed))
  const byId = free.filter(t => t.id.toLowerCase().startsWith(q))
  if (byId.length) return byId
  const words = q.split(' ').filter(w => w.length > 1)
  return free.filter(t => words.every(w => t.title.toLowerCase().includes(w)))
}

/** While the pane is open it refreshes this often; closed, only news and turns refresh it. */
export const PANE_REFRESH_MS = 60_000

/** What /report asks the agent, in the person's own words: the plugin's own report command shows it and asks before sending. */
export const reportAsk = (words: string): string => {
  const said = words.trim()
  return `Use the joxo:report skill to report a problem with Joxo. ${said ? `What went wrong: ${said}` : 'Ask me what went wrong first.'}`
}
