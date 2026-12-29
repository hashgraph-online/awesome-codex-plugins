import { validatedSnapshot } from './v3.mjs';

export async function run(args) {
  if (args.length !== 1) throw new Error('Usage: ssf validate <dir>');
  const { materials, approval, blockers } = await validatedSnapshot(args[0]);
  const errors = blockers.filter(message => !message.startsWith('Approval '));
  if (errors.length) throw new Error(errors.join('; '));
  console.log('Valid structure: ' + materials.join(', ') + ' (approval: ' + approval + ')');
}
