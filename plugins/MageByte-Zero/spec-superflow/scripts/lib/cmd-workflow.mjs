import { parseArgs } from 'node:util';
import { summary, v3Workflow, validatedSnapshot, withChangeLock } from './v3.mjs';

export async function run(args) {
  const { positionals, values } = parseArgs({ args, allowPositionals: true, options: {
    token: { type: 'string' }, 'artifacts-hash': { type: 'string' }, 'approval-quote': { type: 'string' },
    reason: { type: 'string' }, json: { type: 'boolean' },
  } });
  const [sub, dir] = positionals;
  if (positionals.length !== 2 || !['request', 'approve', 'revoke', 'check'].includes(sub)) {
    throw new Error('Use workflow request|approve|revoke|check <dir>');
  }
  const result = sub === 'check' ? summary(dir, await validatedSnapshot(dir), true) : withChangeLock(dir, () => v3Workflow(sub, dir, values));
  console.log(JSON.stringify(result, null, values.json ? 0 : 2));
  return { exitCode: result.ok === false ? 1 : 0 };
}
