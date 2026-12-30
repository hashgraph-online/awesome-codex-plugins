#!/usr/bin/env node
// spec-superflow CLI — zero-dependency CLI for spec management
// Usage: ssf <command> [options]

import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';
import { realpathSync } from 'node:fs';

const recover = command => async () => {
  const { runRecoveryCommand } = await import('./lib/recovery-command.mjs');
  return { run: args => runRecoveryCommand(command, args) };
};

const COMMANDS = {
  list:           () => import('./lib/cmd-list.mjs'),
  validate:       () => import('./lib/cmd-validate.mjs'),
  doctor:         () => import('./lib/cmd-doctor.mjs'),
  version:        () => import('./lib/cmd-version.mjs'),
  sync:           () => import('./lib/cmd-sync.mjs'),
  init:           async () => ({ run: (await import('./lib/v3.mjs')).init }),
  resume:         recover('resume'),
  switch:         recover('switch'),
  runtime:        () => import('./lib/cmd-runtime.mjs'),
  workflow:       () => import('./lib/cmd-workflow.mjs'),

  'install-cursor': () => import('./lib/cmd-install-cursor.mjs'),
  'install-workbuddy': () => import('./lib/cmd-install-workbuddy.mjs'),
  'install-cline':    () => import('./lib/cmd-install-cline.mjs'),
  'install-kiro':     () => import('./lib/cmd-install-kiro.mjs'),
  'install-windsurf': () => import('./lib/cmd-install-windsurf.mjs'),
  'install-qwen':     () => import('./lib/cmd-install-qwen.mjs'),
  'install-amazon-q': () => import('./lib/cmd-install-amazon-q.mjs'),
  'install-roocode':  () => import('./lib/cmd-install-roocode.mjs'),
  'install-continue': () => import('./lib/cmd-install-continue.mjs'),
  'install-pi':       () => import('./lib/cmd-install-pi.mjs'),
  'install-qoder':    () => import('./lib/cmd-install-qoder.mjs'),
  'install-zcode':     () => import('./lib/cmd-install-zcode.mjs'),
  'install-codebuddy': () => import('./lib/cmd-install-codebuddy.mjs'),
  'package-catpaw': () => import('./lib/cmd-package-catpaw.mjs'),
  'uninstall-codebuddy': () => import('./lib/cmd-uninstall-codebuddy.mjs'),
};

const HELP = `Spec Superflow 3.0 — use only on request. Bounded work needs no commands.
  init changes/<name> [--extend] [--tasks] [--approval spec,design,deltas] [--base <capability> ...]
  --extend adds obligations to existing v3 work without resetting progress or baselines
  list
  resume [name-or-dir] [--json]          Inspect tasks, handoff and missing evidence
  switch <name-or-dir> [--json]          Inspect a specific change
  validate <dir>                         Validate local materials and Delta structure
  workflow check <dir> [--json]          Includes validate plus task, approval and publication gaps
  workflow request <dir> --json          Present the selected scope before approval
  workflow approve <dir> --artifacts-hash <digest> --token <token> --approval-quote <words>
  workflow revoke <dir> --reason <decision>
  sync <dir> --preview                   Review baseline, proposed changes and blockers
  sync <dir> --apply <digest>            Apply only a verified, authorized preview
  runtime asset read templates/v3.md     Read the bundled guide
  doctor | --version | version <semver>
  install-<platform> | uninstall-codebuddy | package-catpaw <new-dir>
`;

export async function dispatchCli(args, {
  commands = COMMANDS,
  stdout = process.stdout,
  stderr = process.stderr,
} = {}) {
  const writeStdout = text => stdout.write(text);
  const writeStderr = text => stderr.write(text);

  if (args.length === 0 || args.includes('--help') || args.includes('-h')) {
    writeStdout(`${HELP}\n`);
    return { exitCode: 0 };
  }

  if (args.includes('--version') || args.includes('-v')) {
    const pkg = JSON.parse(
      (await import('node:fs')).readFileSync(
        new URL('../package.json', import.meta.url), 'utf-8'
      )
    );
    writeStdout(`${pkg.version}\n`);
    return { exitCode: 0 };
  }

  const command = args[0];
  const commandArgs = args.slice(1);

  if (!Object.hasOwn(commands, command)) {
    writeStderr(`Unknown command: ${command}\n`);
    writeStderr('Use 3.0 directly. Bounded work needs no commands. For persistent work use "ssf init changes/<new-name>". See "ssf --help".\n');
    return { exitCode: 2 };
  }

  const previousExitCode = process.exitCode;
  process.exitCode = undefined;
  try {
    const mod = await commands[command]();
    const result = await mod.run(commandArgs, { stdout, stderr });
    const exitCode = result?.exitCode ?? process.exitCode ?? 0;
    process.exitCode = previousExitCode;
    return { exitCode };
  } catch (err) {
    process.exitCode = previousExitCode;
    writeStderr(`Error: ${err.message}\n`);
    return { exitCode: 1 };
  }
}

async function main() {
  const result = await dispatchCli(process.argv.slice(2));
  process.exitCode = result.exitCode;
}

if (process.argv[1] && realpathSync(resolve(process.argv[1])) === fileURLToPath(import.meta.url)) {
  main().catch(err => {
    console.error(`Error: ${err.message}`);
    process.exitCode = 1;
  });
}
