/**
 * Joxo's live view for Claude Code: a pane (`/team`) with what needs you, your agents, your tasks
 * and what your team handed over; a band above the prompt only while something waits on you; a
 * status entry; toasts for needs-you and handoffs to you; and `/take` to claim a task.
 *
 * What this mod does, all of it:
 *  - asks the plugin's own MCP server (the entry in .mcp.json) for the read it draws, and, only when a
 *    person asks for it, to claim a task, open the project in the browser, or send the session to
 *    their phone. It does that with
 *    $.mcp.call and starts no program itself: no command, no process, no shell.
 *  - reads again when Joxo's channel delivers news, when a turn ends, and while the pane is open. It
 *    keeps no timer of its own when the pane is closed.
 *  - draws and toasts what it read, as text, and remembers what it toasted in its own $.store.
 *
 *  - when the person types /report, hands their words to the agent as their prompt, so the plugin's own
 *    /joxo:report starts. Claude Code gives a plugin's command no short name of its own.
 *
 * What it never does: read a credential, token, keychain item or environment variable; touch the
 * network; write a file outside its own store; add anything else to the model's prompt or to a tool call;
 * hold back or change a channel delivery. validate lists every call it makes (see README.md).
 */
import type { EngineInterface, Register, UiPressArgument } from 'claude-code'

import { PANE_REFRESH_MS, bandSegs, findTasks, paneModel, parsePulse, pickToasts, plain, reportAsk, signature, statusText, summaryLines } from './model'
import type { Reading } from './model'
import { bandView, emptyPaneView, paneView } from './views'
import type { Actions } from './views'

const PANE = 'joxo'
/** The plugin's own MCP server (the entry in .mcp.json): the one thing the mod talks to. */
const SERVER = 'plugin:joxo:joxo'
const SAFE_ID = /^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$/

// Module state. A reload starts it over, and the next read refills it.
let reading: Reading | null = null
let hiddenAt: string | null = null
let expanded: ReadonlySet<string> = new Set()
let lastLookAt = 0
let failures = 0
let inFlight: Promise<void> | null = null
let toastLog: number[] = []
let paneDrawnAt = 0
/** Whether /report is this mod's here. A project or a person with a /report of their own keeps it. */
let ownsReport = false
let paneTimer: { cancel: () => void } | null = null
let newsTimer: { cancel: () => void } | null = null

/** Ask the plugin's server; one that is not running, or does not know the call, answers null. */
async function askServer($: EngineInterface, tool: string, args: Readonly<Record<string, unknown>>): Promise<{ ok: boolean; text: string } | null> {
  const answer = await $.mcp.call(SERVER, tool, args).catch(() => null)
  if (answer === null) return null
  const text = answer.content.map(block => (block.type === 'text' ? block.text : '')).join('\n')
  return { ok: !answer.isError, text }
}

/** Hold the last good picture when a read fails, marked stale rather than dropped. */
function afterFailure(previous: Reading | null, reason: string): Reading {
  if (previous?.kind === 'ok') return { kind: 'ok', pulse: { ...previous.pulse, isStale: true } }
  return { kind: 'error', reason }
}

/** One read at a time: a caller that arrives during one gets that one's promise. */
function look($: EngineInterface): Promise<void> {
  if (inFlight !== null) return inFlight
  const running = lookOnce($).finally(() => { if (inFlight === running) inFlight = null })
  inFlight = running
  return running
}

async function lookOnce($: EngineInterface): Promise<void> {
  const previous = reading
  const ran = await askServer($, 'team_view', { dir: await $.session.cwd() })
  lastLookAt = await $.clock.now()
  let next: Reading
  if (ran === null) next = previous?.kind === 'ok' ? afterFailure(previous, '') : { kind: 'error', reason: 'Joxo is not connected in this session yet' }
  else if (!ran.ok) next = afterFailure(previous, 'Joxo could not read the project')
  else next = parsePulse(ran.text)
  if (next.kind === 'error') failures += 1
  else failures = 0
  if (next.kind === 'error' && previous?.kind === 'ok') next = afterFailure(previous, next.reason)
  reading = next
  if (next.kind === 'ok' && !next.pulse.isStale) await toast($, next)
  // Quiet where Joxo is not in use: no status entry for an unpaired folder or a missing server.
  $.ui.status(statusText(next))
  $.ui.invalidate('ui.render')
}

async function toast($: EngineInterface, reading: Extract<Reading, { kind: 'ok' }>): Promise<void> {
  const key = `seen:${reading.pulse.project}`
  const stored = await $.store.get(key)
  const known = Array.isArray(stored) ? stored.filter((id): id is string => typeof id === 'string') : []
  const picked = pickToasts(reading.pulse, known, { isFirst: stored === undefined, now: lastLookAt, recent: toastLog })
  toastLog = picked.log
  if (stored === undefined || picked.seen.join('\n') !== known.join('\n')) await $.store.set(key, picked.seen)
  for (const line of picked.toasts) $.ui.toast(line, { timeoutMs: 8000 })
}

/** Read soon, once: several deliveries in a burst make one read. */
function lookSoon($: EngineInterface, delayMs = 400): void {
  newsTimer?.cancel()
  newsTimer = $.clock.after(delayMs, () => { newsTimer = null; void look($) })
}

/** While the pane is drawn it reads once a minute; when it has not been drawn for two minutes, it stops. */
function keepPaneLive($: EngineInterface): void {
  if (paneTimer !== null) return
  const tick = async () => {
    const now = await $.clock.now()
    if (now - paneDrawnAt > 2 * PANE_REFRESH_MS) { paneTimer = null; return }
    await look($)
    paneTimer = $.clock.after(PANE_REFRESH_MS * 2 ** Math.min(failures, 3), () => { void tick() })
  }
  paneTimer = $.clock.after(PANE_REFRESH_MS, () => { void tick() })
}

async function take($: EngineInterface, query: string): Promise<string> {
  if (reading?.kind !== 'ok') await look($)
  if (reading?.kind !== 'ok') return reading?.kind === 'unpaired' ? 'This folder is not connected to a Joxo project.' : 'Joxo is not reachable from here right now.'
  if (!plain(query, 200)) return 'Say which task: /take and its id or a few words of its title.'
  const found = findTasks(reading.pulse, query)
  if (found.length === 0) return `No open task matches “${plain(query, 80)}”.`
  if (found.length > 1) return [`${found.length} open tasks match. Say more of the title, or use the id:`, ...found.slice(0, 8).map(t => `  ${t.id.slice(0, 8)}  ${t.title}`), ...(found.length > 8 ? [`  and ${found.length - 8} more`] : [])].join('\n')
  const task = found[0]!
  if (!SAFE_ID.test(task.id)) return 'That task id is not valid.'
  const folder = reading.pulse.folder
  const ran = await askServer($, 'team_take', { id: task.id, ...(folder === null ? {} : { dir: folder }) })
  lookSoon($, 50)
  if (ran?.ok) return `Taken: ${task.title}. It is yours now.`
  return plain(ran?.text, 300) || 'Could not take it right now.'
}

async function openOnWeb($: EngineInterface): Promise<void> {
  const folder = reading?.kind === 'ok' ? reading.pulse.folder : null
  const ran = await askServer($, 'team_open', folder === null ? { dir: await $.session.cwd() } : { dir: folder })
  $.ui.toast(ran?.ok ? 'Opening Joxo in your browser.' : 'Could not open Joxo in the browser.')
}

async function openOnPhone($: EngineInterface): Promise<string> {
  const ran = await askServer($, 'team_phone', {})
  return plain(ran?.text, 300) || 'Could not send this session to your phone.'
}

function openPane($: EngineInterface) {
  return $.ui.open({ id: PANE, title: 'Joxo', focus: true, closeOnEscape: true })
}

function makeActions($: EngineInterface): Actions {
  return {
    toggle: key => {
      expanded = expanded.has(key) ? new Set([...expanded].filter(k => k !== key)) : new Set([...expanded, key])
      $.ui.invalidate('ui.render')
    },
    openWeb: () => { void openOnWeb($) },
    openPhone: async () => { $.ui.toast(await openOnPhone($)) },
    refresh: () => { void look($) },
    close: () => { void $.ui.close({ id: PANE }) },
    hide: () => {
      hiddenAt = reading?.kind === 'ok' ? signature(reading.pulse) : null
      $.ui.invalidate('ui.render')
    },
    open: () => { void openPane($); lookSoon($, 50) },
    invite: (press: UiPressArgument) => {
      void $.ui.copy({ text: 'joxo invite --email ', surface: press.surface })
      $.ui.toast('Copied. Add their email, or tell your agent who to invite.')
    },
  }
}

function emptyMessage(): string {
  if (reading === null) return 'Reading your project…'
  if (reading.kind === 'unpaired') return 'This folder is not connected to a Joxo project. Ask your agent to “set up Joxo”.'
  if (reading.kind === 'error') return `${reading.reason}.`
  return ''
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    // Not `joxo`: that name is the plugin's own (/joxo:joxo, the setup skill) and Claude Code refuses it.
    await $.command.register({ name: 'team', description: 'Joxo: what needs you, your agents, your tasks and handoffs', immediate: true })
    await $.command.register({ name: 'take', description: 'Joxo: claim a task from the board', argumentHint: 'task id or title words', immediate: true })
    await $.command.register({ name: 'phone', description: 'Joxo: open this session on your phone', immediate: true })
    // Last, and caught: a name that is taken is refused, and must not take the rest of the start with it.
    try {
      await $.command.register({ name: 'report', description: 'Joxo: report a problem. You see it first; nothing is sent until you say yes', argumentHint: 'what went wrong' })
      ownsReport = true
    } catch { ownsReport = false }
    lookSoon($, 50)
    return next(e)
  })

  // News from Joxo's channel (a teammate's message, a handoff, a wake): read again. The delivery
  // itself passes on untouched, and a typed prompt only counts as activity.
  on('prompt.submit', async ($, e, next) => {
    try {
      if (e.origin.kind === 'channel' && e.origin.server.includes('joxo')) lookSoon($)
    } catch { /* never stand in the way of a prompt */ }
    return next(e)
  })

  // The plugin's server joins a moment after the session starts: read as soon as it is there, so the
  // first read does not find "not running" and wait for the next turn.
  on('mcp.connect', async ($, e, next) => {
    const joined = await next(e)
    if (joined.value?.isConnected === true && joined.value.server === SERVER) lookSoon($, 50)
    return joined
  })

  on('turn.complete', async ($, e, next) => {
    const now = await $.clock.now()
    // Where Joxo is not in use, a turn only checks once in ten minutes, to notice a pairing.
    if (now - lastLookAt > (reading?.kind === 'ok' ? 20_000 : 10 * 60_000)) lookSoon($, 50)
    return next(e)
  })

  on('command.run', { command: 'team' }, async $ => {
    const surfaces = await $.session.surfaces()
    if (surfaces.some(s => s === 'terminal' || s === 'desktop')) {
      const opened = await openPane($)
      lookSoon($, 50)
      if (opened.isPlaced) return {}
    }
    await look($)
    return { text: summaryLines(reading ?? { kind: 'error', reason: 'nothing read yet' }, await $.clock.now()).join('\n') }
  })

  on('command.run', { command: 'take' }, async ($, e) => ({ text: await take($, e.args) }))
  on('command.run', { command: 'phone' }, async $ => ({ text: await openOnPhone($) }))
  on('command.run', { command: 'report' }, async ($, e, next) => {
    if (!ownsReport) return next(e)
    if ((await $.session.surfaces()).length === 0) return { text: 'Run /joxo:report here.' }
    // From a timer: Claude Code refuses a prompt from inside the command, which holds the turn it would wait for.
    $.clock.after(20, () => {
      $.prompt.submit({ text: reportAsk(e.args), asUser: true }).catch(() => $.ui.toast('Could not start the report. Type /joxo:report.'))
    })
    return {}
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    if (e.props.hasSurvey || e.props.isCollapsed === true || reading?.kind !== 'ok') return next(e)
    const segs = bandSegs(reading.pulse)
    if (segs === null || signature(reading.pulse) === hiddenAt) return next(e)
    return bandView($.ui.resolve(e), segs, makeActions($))
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const kit = $.ui.resolve(e)
    const actions = makeActions($)
    paneDrawnAt = await $.clock.now()
    keepPaneLive($)
    if (reading?.kind !== 'ok') return emptyPaneView(kit, emptyMessage(), actions)
    return paneView(kit, paneModel(reading.pulse, paneDrawnAt, lastLookAt ? paneDrawnAt - lastLookAt + (reading.pulse.syncAgeMs ?? 0) : null), expanded, actions)
  })
}
