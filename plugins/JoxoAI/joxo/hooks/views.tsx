/**
 * How the band and the pane look. Pure drawing: each function takes the surface's element kit
 * (`$.ui.resolve(e)`), the model from model.ts, what is expanded and a set of actions, and returns a
 * tree. No engine calls live here, so the same trees are drawn in the terminal, the desktop app and
 * in tests.
 *
 * Joxo's own language (theme.ts): lime is people and "for you", amber is an agent waiting on you,
 * red is Joxo out of reach, grey is quiet. Sections are space and a small caps heading, never
 * frames. Nothing is cut off for good: long text wraps, and a long list or message opens in place.
 * Anything a teammate wrote is a Text child: text, never markup, and never a prompt.
 */
import type { UiPressArgument } from 'claude-code'

import type { ComputerRow, ItemRow, Need, PaneModel, PersonRow, Seg, SessionRow, TaskRow } from './model'
import { brand, toneColor } from './theme'

// The kit is the surface's table; each element is called with props, the way JSX does.
// eslint-disable-next-line @typescript-eslint/no-explicit-any -- one call shape for every surface's table
type Part = (props: any) => any
export type Kit = { Box: Part; Text: Part; Button: Part }

export type Actions = {
  toggle: (key: string) => void
  openWeb: () => void
  openPhone: () => Promise<void>
  refresh: () => void
  close: () => void
  hide: () => void
  open: () => void
  invite: (press: UiPressArgument) => void
}

/** Messages longer than this show their start and a More button that opens the rest in place. */
export const BODY_PREVIEW = 220
/** Handoffs and messages shown before "Show all". */
export const ITEMS_SHOWN = 5

// ---- the band ----------------------------------------------------------------------------------

/** One line above the prompt, only while something waits on you. */
export function bandView(kit: Kit, segs: Seg[], actions: Actions) {
  const { Box, Text, Button } = kit
  return (
    <Box flexDirection="row" columnGap={2}>
      <Box flexDirection="row" flexShrink={1}>
        {segs.map((seg, i) => seg.tone === 'brand'
          ? <Text key={`s${i}`} backgroundColor={brand.lime} color={brand.ink} bold>{seg.text}</Text>
          : <Text key={`s${i}`} color={toneColor(seg.tone)} bold={seg.isBold === true}>{seg.text}</Text>)}
      </Box>
      <Button key="open" label="Open" hotkey="o" plain onPress={actions.open} />
      <Button key="hide" label="Hide" hotkey="h" plain dimColor onPress={actions.hide} />
    </Box>
  )
}

// ---- pieces ------------------------------------------------------------------------------------

function heading(kit: Kit, text: string, note?: string) {
  const { Box, Text } = kit
  return (
    <Box key={`h-${text}`} flexDirection="row" columnGap={2} marginTop={1}>
      <Text bold color={brand.muted}>{text.toUpperCase()}</Text>
      {note ? <Text color={brand.muted} dimColor>{note}</Text> : null}
    </Box>
  )
}

function quiet(kit: Kit, key: string, text: string) {
  const { Text } = kit
  return <Text key={key} color={brand.muted}>{text}</Text>
}

function needLine(kit: Kit, need: Need) {
  const { Box, Text } = kit
  return (
    <Box key={`need-${need.key}`} flexDirection="row" columnGap={1}>
      <Text color={brand.amberBright}>●</Text>
      <Text wrap="wrap">{`${need.label} on ${need.computer} ${need.ask === 'permission' ? 'needs your OK' : 'has a question'}`}</Text>
    </Box>
  )
}

const STATE_COLOR: Record<SessionRow['state'], string> = { waiting: brand.amberBright, working: brand.amber, idle: brand.muted }

function sessionLine(kit: Kit, row: SessionRow) {
  const { Box, Text } = kit
  return (
    <Box key={row.key} flexDirection="row" columnGap={1} paddingLeft={2}>
      <Text color={STATE_COLOR[row.state]}>{row.state === 'idle' ? '◇' : '◆'}</Text>
      <Box flexDirection="row" columnGap={1} flexShrink={1}>
        <Text wrap="wrap">{row.label}</Text>
        <Text color={row.state === 'idle' ? brand.muted : STATE_COLOR[row.state]}>{row.note}</Text>
      </Box>
    </Box>
  )
}

function computerBlock(kit: Kit, row: ComputerRow) {
  const { Box, Text } = kit
  return (
    <Box key={`c-${row.id}`} flexDirection="column">
      <Text bold={row.isThis}>{row.name}</Text>
      {row.workingOn ? <Box paddingLeft={2}><Text color={brand.amber} wrap="wrap">{`▸ on “${row.workingOn}”`}</Text></Box> : null}
      {row.sessions.length ? row.sessions.map(s => sessionLine(kit, s)) : <Box paddingLeft={2}>{quiet(kit, 'none', 'no agents running')}</Box>}
    </Box>
  )
}

function taskLine(kit: Kit, row: TaskRow) {
  const { Box, Text } = kit
  return (
    <Box key={`t-${row.id}`} flexDirection="row" columnGap={1}>
      <Text color={brand.limeDeep}>●</Text>
      <Box flexDirection="row" columnGap={2} flexShrink={1}>
        <Text wrap="wrap">{row.title}</Text>
        <Text color={brand.muted}>{row.note}</Text>
      </Box>
    </Box>
  )
}

const KIND_COLOR: Record<ItemRow['kind'], string> = { message: brand.muted, handoff: brand.limeDeep, decision: brand.amber, blocker: brand.red }

function itemBlock(kit: Kit, row: ItemRow, expanded: ReadonlySet<string>, actions: Actions) {
  const { Box, Text, Button } = kit
  const key = `item:${row.id}`
  const isLong = row.body.length > BODY_PREVIEW
  const isOpen = expanded.has(key)
  const body = isLong && !isOpen ? `${row.body.slice(0, BODY_PREVIEW).trimEnd()}…` : row.body
  return (
    <Box key={key} flexDirection="column" marginBottom={1}>
      <Box flexDirection="row" columnGap={1}>
        <Text color={row.isUnread ? brand.limeDeep : brand.muted}>{row.isUnread ? '●' : '○'}</Text>
        <Text bold wrap="wrap">{row.from}</Text>
        <Text color={KIND_COLOR[row.kind]}>{row.isToMe ? `${row.kind} for you` : row.kind}</Text>
        {row.when ? <Text color={brand.muted}>{row.when}</Text> : null}
      </Box>
      <Box paddingLeft={2} flexDirection="column">
        <Text wrap="wrap">{body}</Text>
        {isLong ? <Button key={`more-${row.id}`} label={isOpen ? 'Less' : 'More'} plain dimColor onPress={() => actions.toggle(key)} /> : null}
      </Box>
    </Box>
  )
}

function personLine(kit: Kit, row: PersonRow) {
  const { Box, Text } = kit
  return (
    <Box key={`p-${row.name}`} flexDirection="row" columnGap={1}>
      <Text color={row.isOnline ? brand.limeDeep : brand.muted}>{row.isOnline ? '●' : '○'}</Text>
      <Box flexDirection="row" columnGap={1} flexShrink={1}>
        <Text bold>{row.name}</Text>
        <Text color={brand.muted} wrap="wrap">{row.note}</Text>
      </Box>
    </Box>
  )
}

// ---- the pane ----------------------------------------------------------------------------------

/** What needs you, your agents, your tasks, what your team handed over, and who is around. */
export function paneView(kit: Kit, model: PaneModel, expanded: ReadonlySet<string>, actions: Actions) {
  const { Box, Text, Button } = kit
  const allItems = expanded.has('items')
  const items = allItems ? model.items : model.items.slice(0, ITEMS_SHOWN)
  const showOffline = expanded.has('offline')
  return (
    <Box flexDirection="column" paddingX={1}>
      <Box flexDirection="row" columnGap={2}>
        <Text backgroundColor={brand.lime} color={brand.ink} bold>{' Joxo '}</Text>
        <Text bold>{model.project}</Text>
        <Text color={model.isStale ? brand.red : brand.muted}>{`${model.isStale ? '○' : '●'} ${model.syncNote}`}</Text>
      </Box>

      {heading(kit, 'Needs you', model.needs.length ? String(model.needs.length) : undefined)}
      {model.needs.length ? model.needs.map(n => needLine(kit, n)) : quiet(kit, 'noneeds', 'Nothing waits on you.')}

      {heading(kit, 'Your agents')}
      {model.computers.map(c => computerBlock(kit, c))}
      {model.offline.length ? (
        <Box key="offline" flexDirection="column">
          {showOffline ? model.offline.map((c, i) => quiet(kit, `off${i}`, `${c.name} · offline${c.seen ? `, seen ${c.seen} ago` : ''}`)) : null}
          <Button key="toggle-offline" label={showOffline ? 'Hide offline computers' : `${model.offline.length} offline computer${model.offline.length === 1 ? '' : 's'}`} plain dimColor onPress={() => actions.toggle('offline')} />
        </Box>
      ) : null}

      {heading(kit, 'Your tasks', model.tasks.length ? String(model.tasks.length) : undefined)}
      {model.tasks.length ? model.tasks.map(t => taskLine(kit, t)) : quiet(kit, 'notasks', 'You hold no tasks. Say /take and a task to claim one.')}

      {heading(kit, 'Handoffs and messages')}
      {items.length ? items.map(row => itemBlock(kit, row, expanded, actions)) : quiet(kit, 'noitems', 'Nothing handed to you yet.')}
      {model.items.length > ITEMS_SHOWN ? <Button key="toggle-items" label={allItems ? 'Show fewer' : `Show all ${model.items.length}`} plain dimColor onPress={() => actions.toggle('items')} /> : null}

      {heading(kit, 'Team')}
      {model.team.length ? model.team.map(p => personLine(kit, p)) : quiet(kit, 'noteam', 'Nobody else yet. Tell your agent “invite name@email to Joxo”.')}

      <Box flexDirection="row" columnGap={2} marginTop={1}>
        <Text color={brand.muted}>{model.open ? `${model.open} open on the board` : 'The board is clear'}</Text>
      </Box>
      <Box flexDirection="row" columnGap={2} marginTop={1}>
        <Button key="web" label="Open on web" hotkey="w" onPress={actions.openWeb} />
        <Button key="phone" label="Open on phone" hotkey="p" onPress={actions.openPhone} />
      </Box>
      <Box flexDirection="row" columnGap={2}>
        <Button key="invite" label="Invite" hotkey="i" dimColor onPress={actions.invite} />
        <Button key="refresh" label="Refresh" hotkey="r" dimColor onPress={actions.refresh} />
        {/* oxlint-disable-next-line jsx-a11y/aria-role -- `role` is this Button's own prop (dismiss), not an ARIA role. */}
        <Button key="close" label="Close" role="dismiss" hotkey="x" dimColor onPress={actions.close} />
      </Box>
    </Box>
  )
}

/** The pane before Joxo is reachable: say what to do, in words. */
export function emptyPaneView(kit: Kit, message: string, actions: Actions) {
  const { Box, Text, Button } = kit
  return (
    <Box flexDirection="column" paddingX={1}>
      <Box flexDirection="row" columnGap={2}>
        <Text backgroundColor={brand.lime} color={brand.ink} bold>{' Joxo '}</Text>
        <Text wrap="wrap">{message}</Text>
      </Box>
      <Box flexDirection="row" columnGap={2} marginTop={1}>
        <Button key="refresh" label="Try again" hotkey="r" onPress={actions.refresh} />
        {/* oxlint-disable-next-line jsx-a11y/aria-role -- `role` is this Button's own prop (dismiss), not an ARIA role. */}
        <Button key="close" label="Close" role="dismiss" hotkey="x" dimColor onPress={actions.close} />
      </Box>
    </Box>
  )
}
