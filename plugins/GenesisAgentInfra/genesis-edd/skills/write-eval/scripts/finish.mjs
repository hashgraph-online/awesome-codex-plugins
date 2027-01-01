import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { setTimeout as delay } from 'node:timers/promises';
import { parseArgs } from 'node:util';
import { fileURLToPath } from 'node:url';

const { positionals, values } = parseArgs({ allowPositionals: true, options: {
  repo: { type: 'string' }, env: { type: 'string' }, 'authorize-upload': { type: 'boolean' }, 'approved-plan': { type: 'string' }, 'seed-repairs': { type: 'string' }, 'repair-of': { type: 'string' },
} });
const [change] = positionals;
if (positionals.length !== 1 || !/^[a-zA-Z0-9][a-zA-Z0-9_-]*$/.test(change) || !values.repo
    || (values.env !== undefined && !['docker', 'instabox', 'cloud'].includes(values.env))) {
  throw new Error('Usage: node finish.mjs <change> --repo <project> [--env docker|instabox|cloud] [--authorize-upload] [--approved-plan SHA256]');
}
const repo = path.resolve(values.repo);
const proofFlags = [...['seed-repairs', 'repair-of'].flatMap(k => values[k] === undefined ? [] : ['--'+k, values[k]]), ...(values.env ? ['--env', values.env] : []), ...(values['authorize-upload'] ? ['--authorize-upload'] : []),
  ...(values['approved-plan'] !== undefined ? ['--approved-plan', values['approved-plan']] : [])];
const run = fileURLToPath(new URL('./run.mjs', import.meta.url));
const root = path.join(repo, '.genesis/edd', change);
const review = path.join(root, 'review/1.json');

function conflicts(data) {
  return (data.merged ?? []).flatMap((item) => item.rule_problems ?? []).filter((problem) => problem.code === 'stable_count_conflict');
}

function command(output, args, accepted) {
  const result = spawnSync(process.execPath, [run, 'eval', ...args, '--repo', repo], {
    cwd: repo, encoding: 'utf8', maxBuffer: 16 * 1024 * 1024,
  });
  if (result.error) throw result.error;
  const text = result.stdout.trim() || result.stderr.trim();
  const file = path.join(root, output + '.out');
  const temp = `${file}.${process.pid}.tmp`;
  writeFileSync(temp, text + '\n', { flag: 'wx', mode: 0o600 });
  renameSync(temp, file);
  let data;
  try { data = JSON.parse(text); } catch { throw new Error(`${output} returned no JSON. See ${file}`); }
  if (result.status !== 0 || !accepted(data)) {
    const reason = data.status === 'paused' ? { reason: data.reason, next: data.next, quota: data.quota } : data.error ?? (data.problems?.length ? data.problems : null) ?? data.gaps ?? data.failed
      ?? (output === 'sync' && conflicts(data).length ? conflicts(data) : null) ?? data.generated ?? data;
    throw new Error(`${output}: ${JSON.stringify(reason)}. See ${file}`);
  }
  return data;
}

function prove() {
  command('sync', ['sync', change], (r) => !r.problems?.length && !conflicts(r).length && !(r.generated ?? []).some(
    (fixture) => fixture.unverified || fixture.unsatisfied?.length || fixture.waiting?.length));
  command('validate', ['validate', change], (r) => r.valid === true);
  return command('check', ['check', change, ...proofFlags], (r) => r.passed === true);
}

function decisions() {
  if (!existsSync(review)) return null;
  const answer = JSON.parse(readFileSync(review, 'utf8'));
  return answer.review?.origin === 'review' && answer.lines?.length
    && answer.lines.every((line) => line.verdict) ? answer : null;
}

async function finish() {
  // Local proof can overlap review. Cloud proof must not spend an upload
  // approval on a version the reviewer is still revising.
  const cloud = values['authorize-upload'] || values['approved-plan'] || ['cloud', 'instabox'].includes(values.env);
  if (cloud && !decisions()) throw new Error('Complete independent review and combine it before Cloud preview and authorization.');
  const names = ['1.json', 'world.json'];
  const parts = names.map((name) => path.join(root, 'evals/journey/parts', name));
  const deadline = Date.now() + 180_000;
  while (!parts.every((file) => existsSync(file))) {
    if (decisions() || Date.now() >= deadline) throw new Error('The shared journey needs both assertions and an initial world.');
    await delay(200);
  }
  const snapshot = () => parts.map((file) => 'sha256:' + createHash('sha256').update(readFileSync(file)).digest('hex'));
  const [initial, world] = snapshot();
  let revision;
  function currentPart() {
    const [part, currentWorld] = snapshot();
    if (currentWorld !== world || (revision && part !== revision)) {
      throw new Error('The assertions changed twice or the world changed during proof. Review the current parts again.');
    }
    if (part !== initial) revision = part;
    return part;
  }
  let proof;
  if (!cloud) try {
    proof = prove();
  } catch (error) {
    // Retry only failures on superseded assertions, after the reviewer
    // publishes decisions bound to that exact revision.
    if (currentPart() === initial) throw error;
  }
  currentPart();
  let answer;
  while (!(answer = decisions())) {
    if (Date.now() >= deadline) throw new Error('The independent reviewer has not submitted complete decisions for the shared journey.');
    await delay(200);
  }
  const inputs = answer.review.inputs;
  const reviewed = () => {
    const part = currentPart();
    if (!inputs || Object.keys(inputs).length !== names.length
        || inputs['1.json'] !== part || inputs['world.json'] !== world) {
      throw new Error('The assertions or world changed during proof or do not match review. Review the current parts again.');
    }
    return part;
  };
  const reproved = reviewed() !== initial;
  if (cloud || reproved) {
    if (cloud && reproved) throw new Error('The reviewed assertions changed. Obtain fresh upload authorization before proving them.');
    proof = prove();
    reviewed();
  }
  const combined = command('combine', ['review', change, '--combine'], (r) => r.origin === 'review' && r.lines > 0 && r.lines === r.answered);
  reviewed();
  const verdicts = path.relative(repo, path.join(root, 'review.json'));
  const handoff = { proved: proof.proved, already_proved: proof.already_proved, reviewed: combined.answered,
    ...(reproved ? { reproved: true } : {}), confirmed: null };
  if (combined.repair?.length) {
    console.error(JSON.stringify({ ...handoff, status: 'needs_repair', repair: combined.repair,
      report: combined.file ?? verdicts, proof_report: path.relative(repo, path.join(root, 'check.out')) }));
    process.exitCode = 1;
    return;
  }
  // A standalone author can hand over a proved package but cannot confirm
  // for the user. The evaluator role is only available after parallel start.
  if (!combined.parallel) {
    console.log(JSON.stringify({ ...handoff, must_decide: combined.must_decide, next_run: combined.next_run }));
    return;
  }
  const confirmed = command('confirm', ['confirm', change, '--evaluator', '--verdicts', verdicts, '--by', 'B', '--ref', verdicts], () => true);
  console.log(JSON.stringify({ ...handoff, must_decide: combined.must_decide, next_run: confirmed.next_run, confirmed }));
}

try { await finish(); } catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
