// scripts/lib/runtime-rewrite.mjs
// Shared portable-runtime rewriting for installers. Deployed skills/commands
// must invoke the local runtime via `node <pluginRoot>/scripts/spec-superflow.mjs`
// rather than a globally linked `ssf` or a pinned `npx` package, so every
// installer rewrites those forms to the local runtime on copy.

import { join } from 'node:path';
import { shellQuote } from './shell-quote.mjs';

export const SSF_SUBCOMMANDS = [
  'doctor', 'init', 'list', 'resume', 'runtime', 'switch', 'sync', 'validate', 'version', 'workflow',
];

/**
 * Matches any portable runtime invocation in a skill/command body:
 *   - the canonical `SSF <subcommand>` token
 *   - `node "<plugin-root>/scripts/spec-superflow.mjs"`
 *   - `npx --yes --package spec-superflow@<ver> ssf`
 *   - `node scripts/spec-superflow.mjs`
 *   - a bare `ssf <subcommand>`
 */
export function portableRuntimePattern() {
  return new RegExp(
    `(?:\\bSSF(?=\\s+(?:${SSF_SUBCOMMANDS.join('|')})\\b)|node ["']<plugin-root>\\/scripts\\/spec-superflow\\.mjs["']|npx --yes --package spec-superflow@\\d+\\.\\d+\\.\\d+ ssf|node scripts\\/spec-superflow\\.mjs|\\bssf(?=\\s+(?:${SSF_SUBCOMMANDS.join('|')})\\b))`,
    'g',
  );
}

/**
 * Rewrite every portable runtime invocation in `content` to the deployed local
 * runtime `node <pluginRootAbs>/scripts/spec-superflow.mjs`.
 */
export function rewriteRuntime(content, pluginRootAbs) {
  const nodeCmd = `node ${shellQuote(join(pluginRootAbs, 'scripts', 'spec-superflow.mjs'))}`;
  return content.replace(portableRuntimePattern(), nodeCmd);
}
