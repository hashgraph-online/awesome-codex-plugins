import { Validator } from '../../dist/index.js';
import { chmodSync, existsSync, linkSync, lstatSync, mkdirSync, mkdtempSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import path, { join } from 'node:path';
import { activeNames, baselineFile, digest, inspectV3, readDecision, readRecord, rejectLink, settings, withChangeLock, withLock, writeRecord } from './v3.mjs';
import { applyDeltaToBaselineDetailed, resolvePublicationContext } from './spec-publication.mjs';

export async function run(args, {
  stdout = process.stdout,
} = {}) {
  const preview = args.length === 2 && args[1] === '--preview';
  const apply = args.length === 3 && args[1] === '--apply';
  if (!preview && !apply) throw new Error('Use sync <dir> --preview or --apply <digest>');
  const context = resolvePublicationContext(args[0]);
  if (preview) return sync(context, stdout);
  settings(context.changeDir);
  return withLock(join(context.projectRoot, 'changes', '.ssf-publish.lock'), () => sync(context, stdout, args[2]));
}

function sync({ changeDir, projectRoot, baselineSpecsDir }, stdout, expected) {
  const info = inspectV3(changeDir);
  const { config, deltas, source, blockers } = info;
  if (!deltas.length) throw new Error('No canonical spec files found');
  const receiptFile = join(changeDir, '.ssf-publication.json');
  rejectLink(receiptFile);
  const previous = existsSync(receiptFile) ? readRecord(receiptFile) : null;
  if (previous && previous.id !== config.id) throw new Error('Publication receipt belongs to a different change');
  const validator = new Validator();
  const name = path.basename(changeDir);
  const allDeltas = deltas.map(delta => ({ changeName: name, ...delta }));
  const capabilities = new Set(deltas.map(d => d.capability));
  for (const other of activeNames(projectRoot)) {
    if (other === name) continue;
    const dir = join(projectRoot, 'changes', other);
    const specs = join(dir, 'specs');
    rejectLink(specs);
    let published;
    for (const capability of capabilities) {
      const file = join(specs, capability, 'spec.md');
      rejectLink(path.dirname(file));
      rejectLink(file);
      if (!existsSync(file)) continue;
      const content = readFileSync(file, 'utf8');
      const receipt = join(dir, '.ssf-publication.json');
      if (!published && existsSync(receipt)) {
        published = readRecord(receipt);
        if (published.id !== settings(dir).id) throw new Error('Invalid publication receipt: ' + receipt);
      }
      if (published?.applied[capability] === digest(content)) continue;
      allDeltas.push({ changeName: other, capability, content });
    }
  }

  const conflicts = validator.detectSyncConflicts(allDeltas).conflicts.filter(c => c.changes.includes(name));
  if (conflicts.length) throw new Error('Sync conflicts: ' + JSON.stringify(conflicts));

  const publications = deltas.map(({ capability: capabilityDir, content: delta }) => {
    const targetDir = join(baselineSpecsDir, capabilityDir);
    const targetFile = baselineFile(changeDir, capabilityDir);
    const original = existsSync(targetFile) ? readFileSync(targetFile, 'utf8') : null;
    const mode = original === null ? 0o600 : lstatSync(targetFile).mode & 0o777;
    const current = digest(original);
    const origin = Object.hasOwn(config.base, capabilityDir)
      ? previous?.targets[capabilityDir] ?? config.base[capabilityDir] : null;
    if (!origin) blockers.push('Unknown starting baseline for ' + capabilityDir);
    else if (origin !== current) blockers.push('Starting baseline changed for ' + capabilityDir);
    const publication = applyDeltaToBaselineDetailed(original ?? '', delta, capabilityDir);
    const { issues: candidateIssues } = validator.validateSpecContent(capabilityDir, publication.content);
    if (candidateIssues.some(issue => issue.level === 'ERROR')) {
      throw new Error(
        `Invalid canonical spec specs/${capabilityDir}/spec.md: ${candidateIssues.map(issue => issue.message).join('; ')}`,
      );
    }
    return {
      capabilityDir,
      targetDir,
      targetFile,
      published: publication.content,
      changed: publication.changed,
      operations: publication.operations,
      warnings: publication.warnings,
      original, mode,
    };
  });
  const hash = digest([changeDir, source, info.artifacts_hash, publications]);
  if (expected === undefined) {
    stdout.write(JSON.stringify({ digest: hash, publications, approval: info.approval, blockers }) + '\n');
    return { exitCode: 0 };
  }
  if (hash !== expected) throw new Error('Preview changed. Review the baseline and requirements again.');
  if (blockers.length) throw new Error(blockers.join('; '));
  const targets = Object.fromEntries(publications.map(p => [p.capabilityDir, digest(p.changed ? p.published : p.original)]));
  const applied = Object.fromEntries(deltas.map(d => [d.capability, digest(d.content)]));
  const decision = digest(info.record);
  function checkInputs(full) {
    // Between files check withdrawal without reparsing every Delta.
    if (!full) {
      if (digest(readDecision(changeDir)) !== decision) throw new Error('Authorization changed');
      return;
    }
    const current = inspectV3(changeDir);
    if (current.blockers.length || current.artifacts_hash !== info.artifacts_hash ||
        current.source !== source || digest(current.record) !== decision) {
      throw new Error('Authorization or publication inputs changed');
    }
  }
  publish(publications.filter(p => p.changed), checkInputs, () => withChangeLock(changeDir, () => {
    for (const p of publications) {
      if (digest(currentBaseline(p)) !== targets[p.capabilityDir]) throw new Error('Publication drift: ' + p.targetFile);
    }
    checkInputs(true);
    if (previous?.source !== source) writeRecord(receiptFile, { id: config.id, source, applied, targets, preview: hash });
  }));

  for (const publication of publications) {
    if (publication.changed) {
      stdout.write(`  📋 Published canonical baseline: specs/${publication.capabilityDir}/spec.md\n`);
    } else {
      stdout.write(`  📋 Canonical baseline already synchronized: specs/${publication.capabilityDir}/spec.md\n`);
    }
    for (const warning of publication.warnings) stdout.write(`  ⚠️  ${warning}\n`);
  }

  return { exitCode: 0 };
}

function currentBaseline({ targetDir, targetFile }) {
  rejectLink(path.dirname(targetDir));
  rejectLink(targetDir);
  rejectLink(targetFile);
  return existsSync(targetFile) ? readFileSync(targetFile, 'utf8') : null;
}

// Move the actual original aside, verify it, then install without replacing a
// competing writer. Keep both versions if rollback cannot safely restore one.
function publish(publications, checkInputs, finish) {
  const staged = [];
  try {
    for (const p of publications) {
      mkdirSync(p.targetDir, { recursive: true });
      const dir = mkdtempSync(join(p.targetDir, '.ssf-'));
      const item = { ...p, dir, next: join(dir, 'next'), backup: join(dir, 'original') };
      staged.push(item);
      writeFileSync(item.next, p.published, { flag: 'wx', mode: 0o600 });
      chmodSync(item.next, p.mode);
      // Refuse unsupported filesystems before moving any existing baseline.
      if (p.original !== null) linkSync(item.next, join(dir, 'probe'));
    }
    for (const p of staged) {
      checkInputs(p === staged[0]);
      if (currentBaseline(p) !== p.original) throw new Error('Baseline changed: ' + p.targetFile);
      if (p.original !== null) {
        renameSync(p.targetFile, p.backup);
        p.moved = true;
        const old = lstatSync(p.backup);
        const next = lstatSync(p.next);
        if (!old.isFile() || old.uid !== next.uid || old.gid !== next.gid ||
            (old.mode & 0o7777) !== p.mode || readFileSync(p.backup, 'utf8') !== p.original) {
          throw new Error('Baseline or permissions changed: ' + p.targetFile);
        }
      }
      linkSync(p.next, p.targetFile);
      p.installed = true;
    }
    for (const p of staged) {
      if (p.moved && readFileSync(p.backup, 'utf8') !== p.original) throw new Error('Original changed: ' + p.targetFile);
    }
    finish();
  } catch (error) {
    const unresolved = [];
    for (const p of staged.reverse()) {
      try {
        if (p.installed) {
          const displaced = join(p.dir, 'rollback');
          renameSync(p.targetFile, displaced);
          const actual = lstatSync(displaced);
          if (actual.ino !== lstatSync(p.next).ino || !actual.isFile() ||
              (process.platform !== 'win32' && (actual.mode & 0o777) !== p.mode) ||
              readFileSync(displaced, 'utf8') !== p.published) {
            linkSync(displaced, p.targetFile);
            throw new Error('Concurrent edit');
          }
        }
        if (p.moved) linkSync(p.backup, p.targetFile);
      } catch {
        p.keep = true;
        unresolved.push(p.dir);
      }
    }
    if (unresolved.length) throw new Error(error.message + '. Manual recovery required: ' + unresolved.join(', '));
    throw error;
  } finally {
    for (const p of staged) if (!p.keep) rmSync(p.dir, { recursive: true });
  }
}
