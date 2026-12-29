import { parseArgs } from 'node:util';
import { existsSync } from 'node:fs';
import { resolve } from 'node:path';
import { activeNames, recover } from './v3.mjs';

export function runRecoveryCommand(command, args) {
  const { positionals, values } = parseArgs({ args, allowPositionals: true, options: { json: { type: 'boolean' } } });
  try {
    if (positionals.length > 1 || command === 'switch' && !positionals[0]) throw new Error('Expected one change target');
    let [target] = positionals;
    if (!target && existsSync('.ssf.json')) target = './';
    if (!target) {
      const names = activeNames(process.cwd());
      if (names.length !== 1) throw new Error(names.length ? 'Choose a change: ' + names.join(', ') : 'No active changes');
      [target] = names;
    }
    const dir = /[\\/]/.test(target) ? resolve(target) : resolve('changes', target);
    const result = recover(dir);
    console.log(JSON.stringify({ command, ...result }, null, values.json ? 0 : 2));
    return { exitCode: result.ok ? 0 : 1 };
  } catch (error) {
    if (!values.json) throw error;
    console.log(JSON.stringify({ command, ok: false, error: error.message }));
    return { exitCode: 1 };
  }
}
