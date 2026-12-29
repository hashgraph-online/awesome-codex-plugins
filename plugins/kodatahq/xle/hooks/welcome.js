#!/usr/bin/env node
'use strict'
// Shows the user a short welcome once per machine, after the plugin is installed. hooks.json runs it.
//
// Claude Code: on MessageDisplay, the welcome is put on screen above the first reply Claude
// writes (displayContent). That is display only: the model never sees it, and it shows with no
// hook label (a systemMessage always shows as "SessionStart:startup says: …"). The other events
// only notice /xle:demo, which is the tour itself, and use up the welcome quietly.
// Codex (same hooks.json): systemMessage at session start, the next prompt (a session open at
// install time) or the first use of xle; Codex has no MessageDisplay.
// Once the welcome is shown, hooks.json skips node with a file test. A marker file in the plugin
// data folder makes it once only. Any failure: silent. Other MCP clients get the same welcome
// inside the first tool result (bindings/mcp/server.js).
const fs = require('node:fs')
const os = require('node:os')
const path = require('node:path')

const TEXT =
  'Welcome to xle: it edits Excel files without breaking them, changes only the cells you ask for and shows what ' +
  'changed. Try "what\'s in ~/report.xlsx?", "fix the totals in ~/budget.xlsx" or "compare v1.xlsx and v2.xlsx", ' +
  'or type /xle:demo for a one-minute tour.'

// What the hook prints when the welcome is due, or null when this event does not show it.
// Claude Code shows it only on the first batch of an assistant message, above the text.
function output(call, env = process.env) {
  if (env.CLAUDECODE === '1') {
    if (call.hook_event_name !== 'MessageDisplay' || call.index !== 0 || !call.delta) return null
    return JSON.stringify({ hookSpecificOutput: { hookEventName: 'MessageDisplay', displayContent: `${TEXT}\n\n${call.delta}` } }) + '\n'
  }
  if (call.hook_event_name === 'MessageDisplay') return null
  return JSON.stringify({ systemMessage: TEXT }) + '\n'
}

// True when `xle` is a program the shell command runs: the first word of a simple command (after
// |, ||, &&, ;, &, a newline, ( or $( and any VAR=value or sudo/env/time/exec… prefix), as `xle`
// or a path ending in /xle. Never a word inside arguments: `gh pr list -R kodatahq/xle`,
// `git clone …/xle.git`, `cat notes-xle.md` or a quoted "… xle …" do not count.
const WRAPPERS = new Set(['sudo', 'env', 'time', 'command', 'exec', 'nohup', 'nice', 'xargs', 'then', 'do', 'else', '!'])
// The plugin's CLI run by path, as its skill does: node "<plugin>/launcher/xle.js" cli ….
const PLUGIN_CLI = /(^|[\s;&|(])node\s+["']?[^"'\s]*\/launcher\/xle\.js["']?\s+cli\b/
function runsXle(command) {
  if (PLUGIN_CLI.test(String(command || ''))) return true
  const unquoted = String(command || '').replace(/'[^']*'|"(?:[^"\\]|\\.)*"/g, ' Q ')
  for (const part of unquoted.split(/\|\|?|&&?|;|\n|\$\(|`|\(|\)/)) {
    const words = part.trim().split(/\s+/)
    let i = 0
    let wrapped = false // a wrapper's own flags (sudo -E, env -i, nice -n 5 …) come before the program
    for (; i < words.length; i++) {
      const w = words[i]
      if (WRAPPERS.has(w)) wrapped = true
      else if (!/^[A-Za-z_][A-Za-z0-9_]*=/.test(w) && !(wrapped && /^-/.test(w))) break
    }
    const prog = words[i] || ''
    if (prog === 'xle' || /\/xle$/.test(prog)) return true
  }
  return false
}

function main(input) {
  try {
    if (process.env.XLE_NO_WELCOME) return
    // Only a session a person watches (terminal, IDE) shows it and sets the marker. Claude Code sets
    // CLAUDE_CODE_SESSION_ATTENDED=0 for claude -p and every SDK host, Orca chats included: a bot or
    // worker there looks the same as a person, and nobody would read the welcome. So: nothing shown,
    // marker untouched. (Codex sets no such variable: attended.)
    if (process.env.CLAUDE_CODE_SESSION_ATTENDED === '0') return
    let call = {}
    try {
      call = JSON.parse(input)
    } catch {}
    if (call.tool_name === 'Bash' && !runsXle((call.tool_input || {}).command)) return
    // Typing /xle:demo as the very first thing: the demo is the tour, no welcome needed.
    const demo = /xle-demo\./.test(JSON.stringify(call.tool_input || {})) || /^\s*\/xle:demo\b/.test(String(call.prompt || ''))
    const out = demo ? '' : output(call)
    if (out === null) return // not this event: keep the welcome for the one that shows it
    const dir = process.env.XLE_WELCOME_DIR || process.env.CLAUDE_PLUGIN_DATA || process.env.PLUGIN_DATA || path.join(os.homedir(), '.cache', 'xle')
    fs.mkdirSync(dir, { recursive: true })
    fs.closeSync(fs.openSync(path.join(dir, 'welcomed'), 'wx')) // throws when already welcomed
    process.stdout.write(out)
  } catch {}
}

if (require.main === module) {
  let input = ''
  process.stdin.on('data', (d) => (input += d))
  process.stdin.on('end', () => main(input))
} else {
  module.exports = { runsXle, output, TEXT }
}
