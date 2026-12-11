import { spawnSync } from 'node:child_process';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { setTimeout as delay } from 'node:timers/promises';
import { fileURLToPath } from 'node:url';

const [change, flag, directory] = process.argv.slice(2);
if (!/^[a-zA-Z0-9][a-zA-Z0-9_-]*$/.test(change ?? '') || flag !== '--repo' || !directory) {
  throw new Error('Usage: node finish.mjs <change> --repo <project>');
}
const repo = path.resolve(directory);
const run = fileURLToPath(new URL('./run.mjs', import.meta.url));
const root = path.join(repo, '.genesis/edd', change);
const review = path.join(root, 'review/1.json');

function command(output, args, accepted) {
  const result = spawnSync(process.execPath, [run, 'eval', ...args, '--repo', repo], {
    cwd: repo, encoding: 'utf8', maxBuffer: 16 * 1024 * 1024,
  });
  if (result.error) throw result.error;
  const text = result.stdout.trim() || result.stderr.trim();
  const file = path.join(repo, output + '.out');
  writeFileSync(file, text + '\n');
  let data;
  try { data = JSON.parse(text); } catch { throw new Error(`${output} returned no JSON. See ${file}`); }
  if (result.status !== 0 || !accepted(data)) {
    const reason = data.error ?? data.problems ?? data.gaps ?? data.failed ?? data;
    throw new Error(`${output}: ${JSON.stringify(reason)}. See ${file}`);
  }
  return data;
}

async function finish() {
  // The independent reviewer publishes all decisions in one atomic replace.
  // The CLI checks the digests again when combining the actual reviewed parts.
  const deadline = Date.now() + 180_000;
  for (;;) {
    const answer = existsSync(review) ? JSON.parse(readFileSync(review, 'utf8')) : null;
    if (answer?.review?.origin === 'review' && answer.review.inputs && answer.lines?.length
        && answer.lines.every((line) => line.verdict)) break;
    if (Date.now() >= deadline) throw new Error('The independent reviewer has not submitted complete decisions for the shared journey.');
    await delay(200);
  }
  command('sync', ['sync', change], (r) => !r.problems?.length);
  command('validate', ['validate', change], (r) => r.valid === true);
  const proof = command('check', ['check', change], (r) => r.passed === true);
  const combined = command('combine', ['review', change, '--combine'], (r) => r.origin === 'review' && r.lines > 0 && r.lines === r.answered);
  const verdicts = path.relative(repo, path.join(root, 'review.json'));
  const confirmed = command('confirm', ['confirm', change, '--evaluator', '--verdicts', verdicts, '--by', 'B', '--ref', verdicts], () => true);
  console.log(JSON.stringify({ proved: proof.proved, reviewed: combined.answered, must_decide: combined.must_decide, next_run: confirmed.next_run, confirmed }));
}

try { await finish(); } catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
