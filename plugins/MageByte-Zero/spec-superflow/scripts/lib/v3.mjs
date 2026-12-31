import { lstatSync, mkdirSync, readFileSync, readdirSync, realpathSync, renameSync, rmdirSync, unlinkSync, writeFileSync } from 'node:fs';
import { basename, dirname, join, resolve, win32 } from 'node:path';
import { createHash, randomBytes } from 'node:crypto';
import { parseArgs } from 'node:util';
import { validateSpecPathLayout } from './spec-paths.mjs';

const receiptName = '.ssf-approval.json';
const metadata = '.ssf.json';
const stat = file => lstatSync(file, { throwIfNoEntry: false });
const read = file => readFileSync(file, 'utf8');
export const digest = data => 'sha256:' + createHash('sha256').update(JSON.stringify(data)).digest('hex');

export function rejectLink(file) {
  if (stat(file)?.isSymbolicLink()) throw new Error('Unsafe symbolic link: ' + file);
}

export function writeRecord(file, record) {
  rejectLink(file);
  const temp = file + '.tmp-' + randomBytes(12).toString('hex');
  writeFileSync(temp, JSON.stringify({ ...record, hash: digest(record) }) + '\n', { flag: 'wx', mode: 0o600 });
  try { renameSync(temp, file); }
  catch (error) { unlinkSync(temp); throw error; }
}

export function readRecord(file) {
  rejectLink(file);
  if (!stat(file)?.isFile()) throw new Error('Missing v3 record: ' + file);
  const { hash, ...record } = JSON.parse(read(file));
  if (hash !== digest(record)) throw new Error('Invalid v3 record: ' + file);
  return record;
}

function changePath(dir) {
  const path = resolve(dir);
  if (basename(dirname(path)) !== 'changes' || basename(dirname(dirname(path))) === 'archive') {
    throw new Error('Use an active changes/<name> directory');
  }
  rejectLink(dirname(path));
  rejectLink(path);
  return path;
}

export function activeNames(root) {
  const changes = join(root, 'changes');
  rejectLink(changes);
  if (!stat(changes)) return [];
  return readdirSync(changes, { withFileTypes: true })
    .filter(entry => entry.isDirectory() && stat(join(changes, entry.name, metadata)))
    .map(entry => entry.name).sort();
}

export function baselineFile(dir, capability) {
  if (!capability || /[\\/\x00-\x1f]/.test(capability) || ['.', '..'].includes(capability)) {
    throw new Error('Invalid capability name');
  }
  const root = join(dirname(dirname(resolve(dir))), 'specs');
  const file = join(root, capability, 'spec.md');
  rejectLink(root);
  rejectLink(dirname(file));
  rejectLink(file);
  return file;
}

export function withLock(lock, action) {
  try { mkdirSync(lock, { mode: 0o700 }); }
  catch (error) {
    if (error.code !== 'EEXIST') throw error;
    throw new Error('Busy or interrupted write. Inspect lock before retrying: ' + lock);
  }
  try { return action(); }
  finally { rmdirSync(lock); }
}

export function withChangeLock(dir, action) {
  return withLock(join(changePath(dir), '.ssf-write.lock'), action);
}

export function init(args) {
  const { positionals, values } = parseArgs({ args, allowPositionals: true, options: {
    extend: { type: 'boolean' }, tasks: { type: 'boolean' },
    approval: { type: 'string', multiple: true }, base: { type: 'string', multiple: true },
  } });
  if (positionals.length !== 1) throw new Error('Expected init changes/<name>');
  const dir = changePath(positionals[0]);
  const scopes = (values.approval ?? []).flatMap(s => s.split(','));
  if (scopes.some(name => !['spec', 'design', 'deltas'].includes(name))) throw new Error('Invalid approval scope');

  function merge(record) {
    record.tasks ||= !!values.tasks;
    record.approval = [...new Set([...record.approval, ...scopes])];
    for (const cap of values.base ?? []) {
      if (Object.hasOwn(record.base, cap)) continue;
      const file = baselineFile(dir, cap);
      if (values.extend && stat(join(dir, 'specs', cap))) {
        throw new Error('Cannot capture a starting baseline after drafting ' + cap);
      }
      record.base = { ...record.base, [cap]: digest(stat(file) ? read(file) : null) };
    }
    return record;
  }

  const file = join(dir, metadata);
  if (values.extend) {
    if (!values.tasks && !scopes.length && !values.base) throw new Error('Specify --tasks, --approval or --base to extend work');
    withChangeLock(dir, () => {
      const previous = settings(dir);
      const before = digest(previous);
      if (digest(merge(previous)) !== before) writeRecord(file, previous);
    });
  } else {
    if (stat(dir) && readdirSync(dir).length) throw new Error('Use --extend for registered work or a new empty change directory');
    const record = merge({ version: 3, id: randomBytes(16).toString('hex'), tasks: false, approval: [], base: {} });
    mkdirSync(dir, { recursive: true });
    writeFileSync(file, JSON.stringify({ ...record, hash: digest(record) }) + '\n', { flag: 'wx', mode: 0o600 });
  }
  console.log(dir);
}

export function settings(dir) {
  const path = changePath(dir);
  const file = join(path, metadata);
  if (!stat(file)) throw new Error('No v3 record. Restore missing evidence or use ssf init changes/<new-name> for new work.');
  const config = readRecord(file);
  if (config.version !== 3 || !config.id || typeof config.tasks !== 'boolean' ||
      !Array.isArray(config.approval) || !config.base) {
    throw new Error('Invalid change. Restore the v3 record or start in a new directory.');
  }

  return config;
}

// Keep line numbers stable, including across fenced examples.
function markdownLines(content, blockers, file) {
  let fence;
  const lines = content.split(/\r?\n/).map((line, i) => {
    const marker = line.match(/^ {0,3}(\x60{3,}|~{3,})(.*)$/);
    if (fence) {
      if (marker?.[1].startsWith(fence.marker) && !marker[2].trim()) fence = null;
      return '';
    }
    if (!marker) return line;
    fence = { marker: marker[1], line: i + 1 };
    return '';
  });
  if (fence) blockers.push('Unclosed fence at ' + file + ':' + fence.line);
  return lines;
}

function taskProgress(content, required, blockers, warnings) {
  const lines = markdownLines(content, blockers, 'tasks.md');
  const open = [];
  let done = 0;
  for (const [i, line] of lines.entries()) {
    const box = /^\s*(?:[-+*]|\d+[.)])\s*\[([^\]]*)\](.*)$/.exec(line);
    if (!box || box[1].trim() && /^\(/.test(box[2])) continue;
    if (!/^[ xX]$/.test(box[1]) || !/^\s+\S/.test(box[2])) {
      blockers.push('Invalid checkbox at tasks.md:' + (i + 1));
      continue;
    }
    const text = box[2].trim();
    for (const ref of text.matchAll(/\[([^\]\n]+)\](?!\()/g)) required.delete(ref[1]);
    for (const id of text.match(/\bR\d+\b/g) ?? []) required.delete(id);
    if (box[1] === ' ') open.push(text);
    else done++;
  }
  if (!done && !open.length) blockers.push('No valid tasks.md checkboxes');
  const sections = lines.join('\n').split(/^#{1,6}[ \t]+(?:Handoff|交接说明|接手说明)[ \t]*$/im).slice(1);
  if (sections.length > 1) warnings.push('Multiple handoffs. Reconcile all instructions before acting.');
  const handoff = sections.map(s => s.trim()).join('\n\n---\n\n');
  return { done, open, ...(handoff && { handoff }) };
}

export function capabilityOf(file) {
  return win32.basename(win32.dirname(file));
}

export function deltaFiles(dir) {
  const specs = join(dir, 'specs');
  rejectLink(specs);
  if (!stat(specs)) return [];
  for (const entry of readdirSync(specs, { withFileTypes: true })) {
    rejectLink(join(specs, entry.name));
    if (entry.isDirectory()) rejectLink(join(specs, entry.name, 'spec.md'));
  }
  const layout = validateSpecPathLayout(dir);
  if (!layout.pass) throw new Error(layout.failures.join('; '));
  return layout.specFiles.map(file => {
    const capability = capabilityOf(file);
    if (capability !== basename(dirname(file))) throw new Error('Invalid capability path');
    return { capability, content: read(file) };
  });
}

function snapshot(dir) {
  const config = settings(dir);
  const materials = [];
  const bound = [];
  const missing = [];
  const blockers = [];
  const warnings = [];
  const required = new Set();
  let tasks = null;
  let spec = null;
  for (const name of ['spec', 'design', 'tasks']) {
    const filename = name + '.md';
    const file = join(dir, filename);
    const entry = stat(file);
    if (!entry) {
      if (config.approval.includes(name)) missing.push('Missing ' + filename);
      continue;
    }
    if (!entry.isFile()) throw new Error('Expected regular file: ' + filename);
    const text = read(file);
    if (!text.trim() && name !== 'tasks') throw new Error('Empty ' + filename);
    materials.push(filename);
    if (name === 'tasks') tasks = taskProgress(text, required, blockers, warnings);
    if (name === 'spec') {
      spec = text;
      for (const line of markdownLines(text, blockers, filename)) {
        const ref = /^\s*(?:[-+*]|#{1,6})\s+(?:\[([^\]\s]+)\]|(R\d+))(?=\s|[:：]|$)/.exec(line);
        const id = ref?.[1] ?? ref?.[2];
        if (id && !/^x$/i.test(id)) required.add(id);
      }
    }
    if (config.approval.includes(name) || name === 'spec' && config.approval.length) bound.push([filename, text]);
  }
  const deltas = deltaFiles(dir);
  for (const { capability, content } of deltas) {
    const name = 'specs/' + capability + '/spec.md';
    materials.push(name);
    if (config.approval.includes('deltas')) bound.push([name, content]);
  }
  if (config.approval.includes('deltas') && !deltas.length) missing.push('Missing required Delta');
  const missingDeltas = Object.keys(config.base)
    .filter(cap => !materials.includes('specs/' + cap + '/spec.md'))
    .map(cap => 'Missing Delta for ' + cap);
  blockers.push(...missing, ...missingDeltas);
  const uncovered = tasks || config.tasks ? [...required] : [];
  if (uncovered.length) blockers.push('Missing task references: ' + uncovered.join(', '));
  if (tasks && !spec) warnings.push('Check the external scope and authority before continuing.');
  if (config.approval.includes('deltas')) missing.push(...missingDeltas);
  if (config.tasks && !tasks) blockers.push('Missing tasks.md');
  if (!materials.length) blockers.push('No documents found');
  const files = bound.map(([name]) => name);
  const change = basename(resolve(dir));
  const artifacts_hash = digest({ location: realpathSync(dir), id: config.id, approval: config.approval, bound });
  const source = deltas.length ? digest([config.id, spec, deltas]) : null;
  return { change, materials, tasks, blockers, warnings, uncovered, missing, files, artifacts_hash, source, config, deltas };
}

export function readDecision(dir) {
  const file = join(dir, receiptName);
  if (!stat(file)) return null;
  rejectLink(file);
  if (!stat(file).isFile()) throw new Error('Invalid v3 approval file');
  const record = readRecord(file);
  if (record?.schema !== 3 ||
      record.change !== basename(resolve(dir)) || !Array.isArray(record.history) ||
      !Array.isArray(record.files) || !record.files.length ||
      !/^sha256:[a-f0-9]{64}$/.test(record.artifacts_hash)) {
    throw new Error('Invalid v3 approval evidence. Recover before continuing.');
  }
  const valid = record.revoked_at ? record.history.at(-1)?.revocation
    : record.token ? /^[0-9a-f]{32}$/.test(record.token) && record.requested_at
    : record.source === 'session' && record.approved_at && typeof record.quote === 'string' && record.quote.trim();
  if (!valid) throw new Error('Invalid v3 decision');
  return record;
}

export function inspectV3(dir) {
  const info = snapshot(dir);
  const record = readDecision(dir);
  let approval = info.config.approval.length ? 'missing' : 'not-required';
  if (record) {
    if (record.revoked_at) approval = 'revoked';
    else if (record.artifacts_hash !== info.artifacts_hash) approval = 'stale';
    else approval = record.token ? 'pending' : 'valid';
  }
  if (!['not-required', 'valid'].includes(approval)) info.blockers.push('Approval ' + approval);
  return { ...info, approval, record };
}

export async function validatedSnapshot(dir) {
  const info = inspectV3(dir);
  if (!info.deltas.length) return info;
  const { Validator } = await import('../../dist/index.js');
  const validator = new Validator();
  for (const { capability, content } of info.deltas) {
    const report = validator.validateDeltaSpec(content);
    if (!report.valid) info.blockers.push('Invalid Delta for ' + capability + ': ' + report.issues.map(i => i.message).join('; '));
  }
  return info;
}

export function v3Workflow(sub, dir, options) {
  const file = join(dir, receiptName);
  // A broken or missing task list must never prevent withdrawal.
  if (sub === 'revoke') {
    const previous = readDecision(changePath(dir));
    if (!previous || !options.reason?.trim()) throw new Error('Revocation requires existing evidence and a reason');
    const { history, ...decision } = previous;
    const { schema, change, files, artifacts_hash } = decision;
    if (!decision.revoked_at) {
      const revoked_at = new Date().toISOString();
      history.push({ ...decision, revocation: options.reason, revoked_at });
      writeRecord(file, { schema, change, files, artifacts_hash, history, revoked_at });
    }
    return { change, approval: 'revoked' };
  }

  const { record, change, files, artifacts_hash, approval, missing } = inspectV3(dir);
  const scope = { schema: 3, change, files, artifacts_hash };
  const history = record?.history ?? [];

  if (sub === 'request') {
    if (!files.length || missing.length) throw new Error('Missing required approval materials');
    if (record?.files.some(name => !files.includes(name))) throw new Error('Missing previously bound approval materials');
    if (approval === 'valid') return { ...scope, approval };
    if (approval === 'pending') return { ...scope, token: record.token };
    if (record?.quote) {
      const { history: previous, ...decision } = record;
      history.push(decision);
    }
    const token = randomBytes(16).toString('hex');
    writeRecord(file, { ...scope, history, token, requested_at: new Date().toISOString() });
    return { ...scope, token };
  }
  if (sub === 'approve') {
    if (missing.length || approval !== 'pending' || record.token !== options.token || artifacts_hash !== options['artifacts-hash']) {
      throw new Error('Approval does not match current scope and pending token. Present the current request again.');
    }
    const quote = options['approval-quote'];
    if (!quote?.trim() || /[\p{Cc}\p{Zl}\p{Zp}]/u.test(quote)) throw new Error('Require exact single-line user approval');
    writeRecord(file, { ...scope, history, quote, source: 'session', approved_at: new Date().toISOString() });
    return { ...scope, approval:'valid' };
  }
  throw new Error('Unknown v3 command');
}

export function recover(dir) {
  try { return summary(dir, inspectV3(dir)); }
  catch (error) {
    settings(dir);
    const file = join(dir, 'tasks.md');
    if (!stat(file)?.isFile()) throw error;
    const blockers = [error.message];
    const warnings = ['Partial recovery. Verify evidence and authority before acting.'];
    const tasks = taskProgress(read(file), new Set(), blockers, warnings);
    return { ok: false, change: { name: basename(dir), path: resolve(dir) }, tasks,
      approval: 'unknown', blockers, warnings, outcome: null };
  }
}

export function summary(dir, info, check = false) {
  const { tasks, materials, approval, blockers, warnings, uncovered, deltas, config, source } = info;
  const receiptFile = join(dir, '.ssf-publication.json');
  let publication = null;
  if (deltas.length || Object.keys(config.base).length || stat(receiptFile)) {
    const receipt = stat(receiptFile) && readRecord(receiptFile);
    publication = receipt && receipt.id === config.id && receipt.source === source &&
      deltas.every(({ capability: name }) => {
        const target = baselineFile(dir, name);
        return stat(target)?.isFile() && receipt.targets[name] === digest(read(target));
      }) ? 'current' : 'pending';
  }
  if (check && publication === 'pending') blockers.push('Delta publication missing or stale');
  if (check && tasks?.open.length) blockers.push('Open tasks remain');
  if (check && tasks) delete tasks.handoff;
  return { ok: !blockers.length, path: 'v3', change: { name: basename(dir), path: resolve(dir) },
    materials, tasks, approval, publication, blockers, warnings, uncovered, outcome: null };
}
