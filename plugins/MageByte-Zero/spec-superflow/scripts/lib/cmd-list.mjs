import { activeNames, settings } from './v3.mjs';
import { join } from 'node:path';

export function run() {
  const names = activeNames(process.cwd());
  if (!names.length) console.log('No active changes.');
  for (const name of names) {
    try {
      settings(join('changes', name));
      console.log(name + ' [v3]');
    } catch (error) {
      console.log(name + ' [invalid] ' + error.message);
    }
  }
}
