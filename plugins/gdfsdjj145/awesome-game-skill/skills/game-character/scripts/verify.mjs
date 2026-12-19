#!/usr/bin/env node
// Execute only on trusted local exports. Optional runtimes are never installed here.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { parseArgs, stripVTControlCharacters } from 'node:util';

function verifyObservedAnatomy(expected, observed) {
  const isCount = (n) => Number.isSafeInteger(n) && n >= 0 && n <= 64;
  const isRec = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
  const errors = [];
  const pending = [];
  function checkUnit(label, n, val) {
    if (val === 'unclear') {
      errors.push(`${label}: unreadable`);
      return;
    }
    let actual = val;
    if (isRec(val)) {
      if (isCount(val.visible) && val.visible > n) {
        errors.push(`${label}: expected ${n}, saw ${val.visible}`);
        return;
      }
      if (
        !isCount(val.visible) ||
        !isCount(val.hidden) ||
        val.hidden === 0 ||
        typeof val.reason !== 'string' ||
        val.reason.trim().length < 4
      ) {
        pending.push(label);
        return;
      }
      actual = val.visible + val.hidden;
    }
    if (!isCount(actual)) {
      pending.push(label);
      return;
    }
    if (actual !== n)
      errors.push(`${label}: expected ${n}, observed ${actual}`);
  }
  for (const [part, n] of Object.entries(expected)) {
    const v = observed?.[part];
    if (Array.isArray(n)) {
      if (!Array.isArray(v)) {
        if (v === 'unclear') errors.push(`${part}: unreadable`);
        else pending.push(part);
        continue;
      }
      if (v.length !== n.length)
        errors.push(
          `${part}: expected ${n.length} groups, observed ${v.length}`
        );
      for (const [i, total] of n.entries())
        checkUnit(`${part}[${i}]`, total, v[i]);
    } else {
      checkUnit(part, n, v);
    }
  }
  return { errors, pending };
}

const { values } = parseArgs({
  options: {
    out: { type: 'string' },
    godot: { type: 'string' },
    engine: { type: 'string' },
  },
});
if (!values.out)
  throw new Error(
    'Usage: node scripts/verify.mjs --out character-demo [--engine both|godot|web] [--godot /path/to/Godot]'
  );
const dir = resolve(values.out);
const read = (file) => JSON.parse(readFileSync(file, 'utf8'));

function godotCheck(folder) {
  const cmd = values.godot || process.env.GODOT || 'godot';
  function run(args) {
    const r = spawnSync(cmd, ['--headless', '--path', folder, ...args], {
      encoding: 'utf8',
      timeout: 90000,
    });
    if (r.error) throw r.error;
    const detail = stripVTControlCharacters(r.stdout + '\n' + r.stderr);
    if (r.status !== 0 || /SCRIPT ERROR:|\bERROR:/i.test(detail)) {
      const phase = args.includes('--import')
        ? 'resource import'
        : 'runtime tests';
      const result = r.signal ?? 'exit ' + r.status;
      const lines = detail.trim().split('\n');
      const errors = lines.filter((s) =>
        /ERROR:|Program crashed|Engine version:/i.test(s)
      );
      const context = errors.length ? errors.slice(0, 6) : lines.slice(-8);
      throw new Error(`Godot ${phase} (${result})\n${context.join('\n')}`);
    }
    return detail;
  }
  run(['--import']);
  const result = run(['--script', 'res://tests/verify.gd']);
  assert.ok(result.includes('GAME_CHARACTER_OK'), result.slice(-1200));
  return result
    .split('\n')
    .filter((s) =>
      /GAME_CHARACTER_OK|Godot Engine|Character checks:|max anchor error/.test(
        s
      )
    );
}

async function checkCasting(page, manifest) {
  // Use real controls. Advance simulation time explicitly so slow machines
  // and custom charge/recovery durations exercise the same input sequence.
  const chargeMs = manifest.cast?.chargeMs ?? 1200;
  const advance = (ms) =>
    page.evaluate((ms) => {
      for (let left = ms; left > 0; left -= 500)
        globalThis.duel.step(Math.min(500, left) / 1000);
    }, ms);
  const state = () =>
    page.evaluate(() => {
      const { duel } = globalThis;
      return {
        action: duel.state,
        charging: duel.charging,
        charge: duel.charge,
        hits: duel.hits,
        range: duel.inRange,
        distance: duel.distance,
      };
    });
  const spot = await page.evaluate(() => {
    const { duel, CHARACTER_MANIFEST: m } = globalThis;
    duel.play('reset');
    // About 0.05 heights beyond base reach, inside the minimum full bonus.
    duel.step(0.17, -m.facing);
    duel.play('attack');
    return duel.distance;
  });
  await advance(manifest.timing.attackMs + 50);
  const miss = await state();
  assert.equal(miss.range, false);
  assert.equal(miss.hits, 0, 'Uncharged spell connected out of range');
  await page.keyboard.down('j');
  await page.keyboard.press('Space');
  await advance(chargeMs + manifest.timing.attackMs);
  const full = await state();
  assert.ok(
    full.charging && full.charge === 1 && full.hits === 0,
    'Hold fired early or did not charge'
  );
  assert.ok(
    full.range && full.distance === spot,
    'Full charge did not extend reach in place'
  );
  await page.keyboard.up('j');
  await advance(manifest.timing.attackMs + 50);
  const cast = await state();
  assert.ok(
    cast.hits === 1 &&
      cast.action === 'idle' &&
      !cast.charging &&
      cast.charge === 0 &&
      !cast.range,
    'Release must land once and restore base reach'
  );

  await page.keyboard.press('r');
  const button = page.locator('[data-action="attack"]:enabled');
  await button.hover({ timeout: 3000 });
  await page.mouse.down();
  await advance(chargeMs);
  assert.ok((await state()).charging, 'Pointer did not charge');
  await page.mouse.up();
  await advance(manifest.timing.attackMs + 50);
  assert.equal((await state()).hits, 1, 'Pointer release did not cast');
  for (const [key, action] of [
    ['k', 'hurt'],
    ['l', 'death'],
    [null, 'idle'],
  ]) {
    await page.keyboard.press('r');
    await page.keyboard.down('Space');
    await advance(chargeMs / 2);
    assert.ok((await state()).charging, 'Expected charge before interrupt');
    if (key) await page.keyboard.press(key);
    else await page.evaluate(() => window.dispatchEvent(new Event('blur')));
    await page.keyboard.up('Space');
    assert.equal((await state()).action, action, 'Charge interruption failed');
    await advance(
      Math.max(manifest.timing.attackMs, manifest.timing.hurtMs) + 50
    );
    const stopped = await state();
    assert.ok(
      !stopped.charging && stopped.charge === 0 && stopped.hits === 0,
      'Interrupted spell fired'
    );
  }
  await page.keyboard.press('r');
  assert.equal((await state()).action, 'idle');
  return {
    chargeMs,
    heldWithoutFiring: true,
    extendedHit: true,
    pointer: true,
    interrupted: true,
    blur: true,
  };
}

async function browserCheck(folder, manifest) {
  const req = createRequire(join(process.cwd(), 'package.json'));
  let pw;
  for (const name of ['playwright', '@playwright/test']) {
    try {
      pw = req(name);
      break;
    } catch (e) {
      if (e.code !== 'MODULE_NOT_FOUND') throw e;
    }
  }
  if (!pw)
    throw new Error(
      'Playwright not installed in current project. Run from a project with Playwright and Chromium.'
    );
  const browser = await pw.chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({
      viewport: { width: 1080, height: 760 },
    });
    const errors = [];
    page.on('pageerror', (e) => errors.push(e.message));
    await page.route(/^https?:/, (r) => r.abort());
    await page.goto(pathToFileURL(join(folder, 'index.html')).href);
    await page.waitForFunction(() => globalThis.actor?.state === 'idle', null, {
      timeout: 8000,
    });
    assert.deepEqual(
      await page.evaluate(() => globalThis.CHARACTER_MANIFEST),
      manifest
    );
    // file:// textures can be drawn but not read back by Chromium. Use the
    // same validated PNG bytes in memory for the separate pixel assertions.
    const data = Object.fromEntries(
      Object.entries(manifest.poses).map(([key, pose]) => [
        key,
        'data:image/png;base64,' +
          readFileSync(join(folder, pose.file)).toString('base64'),
      ])
    );
    const checks = await page.evaluate(async (data) => {
      const m = globalThis.CHARACTER_MANIFEST;
      const events = [];
      const images = {};
      for (const [key, src] of Object.entries(data)) {
        const img = new Image();
        img.src = src;
        await img.decode();
        images[key] = img;
      }
      const a = await globalThis.GameCharacter.create({
        images,
        manifest: m,
        onHit: (v) => events.push(v),
      });
      const assert = (ok, label) => {
        if (!ok) throw new Error(label);
      };
      assert(
        a.profile === (m.tier === 'free' ? 'basic' : 'spring'),
        'Wrong runtime'
      );
      const c = document.createElement('canvas');
      c.width = 640;
      c.height = 300;
      const ctx = c.getContext('2d', { willReadFrequently: true });
      function render() {
        ctx.clearRect(0, 0, 640, 300);
        a.draw(ctx, 290, 245, 180);
        return c.toDataURL();
      }
      const blank = c.toDataURL(),
        idle = render();
      assert(idle !== blank, 'Empty character');
      a.step(0.05, -1);
      assert(a.facing === -1, 'Left movement');
      a.play('reset');
      a.play('attack');
      a.step(m.timing.impactMs / 2000);
      a.play('hurt');
      a.step(m.timing.hurtMs / 1000 + 0.02);
      assert(
        a.state === 'idle' && events.length === 0,
        'Interrupted attack fired'
      );
      for (const rate of [30, 60, 120]) {
        assert(a.play('attack') && !a.play('attack'), 'Attack reentry');
        const before = events.length;
        for (
          let i = 0;
          i < Math.ceil((m.timing.attackMs * rate) / 1000) + 2;
          i++
        ) {
          a.step(1 / rate);
          if (events.length > before && a.state === 'attack') {
            assert(render() !== idle, 'Attack did not change the sprite');
            assert(
              a.pose === (m.poses.attack ? 'attack' : 'idle'),
              'Wrong contact texture'
            );
            assert(
              Math.abs(a.elapsedMs - m.timing.impactMs) <= 1000 / rate + 0.01,
              'Late contact'
            );
            break;
          }
        }
        for (let i = 0; i < Math.ceil(m.timing.attackMs / 1000) + 1; i++)
          a.step(1);
        assert(
          a.state === 'idle' && events.length === before + 1,
          'Attack recovery or contact count'
        );
      }
      a.play('death');
      a.step(1);
      assert(!a.play('attack') && a.state === 'death', 'Death lock');
      a.play('reset');
      assert(a.state === 'idle' && a.hits === 0, 'Reset');
      const duel = globalThis.duel;
      assert(duel?.inRange, 'Expected training target at spawn');
      duel.play('reset');
      duel.step(0.8, -m.facing);
      assert(!duel.inRange, 'Retreat failed');
      duel.play('attack');
      for (let i = 0; i < Math.ceil(m.timing.attackMs / 1000) + 1; i++)
        duel.step(1);
      assert(
        duel.hits === 0 && !duel.connected,
        'A miss should not hit the dummy'
      );
      duel.step(0.8, m.facing);
      assert(duel.inRange, 'Move closer to connect');
      duel.play('attack');
      const seen = new Set([globalThis.actor.pose]);
      for (let i = 0; i < Math.ceil(m.timing.attackMs * 0.12) + 1; i++) {
        duel.step(1 / 120);
        seen.add(globalThis.actor.pose);
      }
      assert(
        duel.hits === 1 && duel.connected,
        'Target must recoil exactly once'
      );
      duel.play('reset');
      const voice = await Promise.all(
        ['swing', 'impact', 'hurt', 'reset'].map(async (key) => {
          const sound = new Audio('sfx/' + key + '.wav');
          return new Promise((resolve, reject) => {
            sound.addEventListener(
              'loadedmetadata',
              () => resolve(sound.duration),
              { once: true }
            );
            sound.addEventListener(
              'error',
              () => reject(new Error('Bad sound: ' + key)),
              { once: true }
            );
            sound.load();
          });
        })
      );
      assert(
        voice.every((v) => v > 0 && Number.isFinite(v)),
        'Empty audio'
      );
      return {
        profile: a.profile,
        contacts: events.length,
        contactPoses: [...seen],
        missAndHit: true,
        soundFiles: voice.length,
        fps: [30, 60, 120],
        interrupt: true,
        deathReset: true,
      };
    }, data);
    if (manifest.preset === 'mage')
      checks.cast = await checkCasting(page, manifest);
    await page.keyboard.press('l');
    await page.waitForFunction(() => globalThis.actor.state === 'death', null, {
      timeout: 2000,
    });
    await page.keyboard.press('r');
    await page.waitForFunction(() => globalThis.actor.state === 'idle', null, {
      timeout: 2000,
    });
    assert.deepEqual(errors, []);
    return { chromium: browser.version(), ...checks };
  } finally {
    await browser.close();
  }
}
const engines =
  values.engine === 'both'
    ? ['web', 'godot']
    : values.engine
      ? [values.engine]
      : ['web', 'godot'].filter((e) => existsSync(join(dir, e)));
if (!engines.length || engines.some((e) => !['web', 'godot'].includes(e)))
  throw new Error('No matching Web or Godot project');
const report = { checkedAt: new Date().toISOString(), engines: {} };
let previous;
for (const engine of engines) {
  const folder = join(dir, engine);
  try {
    const manifest = read(join(folder, 'character.json'));
    if (previous) assert.deepEqual(manifest, previous);
    previous = manifest;
    assert.equal(manifest.schema, 'gameskill.character.v1');
    assert.ok(manifest.poses.idle);
    if (manifest.poseCompletion) {
      const proof = read(join(dir, 'pose-report.json'));
      const actions = ['windup', 'attack', 'recover', 'hurt', 'death'];
      assert.equal(proof.schema, 'gameskill.pose-review.v1');
      assert.equal(proof.reference, manifest.poseCompletion.reference);
      assert.deepEqual(
        proof.anatomy,
        manifest.poseCompletion.anatomy,
        'Reference counts do not match the export'
      );
      assert.equal(proof.exported.idle, manifest.poses.idle.sha256);
      assert.deepEqual(
        manifest.poseCompletion.generated,
        actions.filter((k) => proof.frames[k].source === 'generated')
      );
      for (const key of actions) {
        const item = proof.frames[key];
        if (manifest.poseCompletion.anatomy) {
          const anatomy = verifyObservedAnatomy(
            manifest.poseCompletion.anatomy,
            item.observed
          );
          assert.deepEqual(
            anatomy.errors,
            [],
            'Anatomy mismatch: ' + key + ' ' + anatomy.errors.join(' ')
          );
          assert.deepEqual(
            anatomy.pending,
            [],
            'Missing anatomy review: ' + key
          );
        }
        assert.equal(item.decision, 'accept', 'Unreviewed pose: ' + key);
        assert.equal(
          proof.checks[key].errors.length,
          0,
          'Rejected artwork: ' + key
        );
        assert.equal(
          proof.exported[key],
          manifest.poses[key]?.sha256,
          'Changed pose: ' + key
        );
        assert.equal(item.scale, manifest.poses[key].scale);
        assert.deepEqual(item.anchor, manifest.poses[key].anchor);
      }
    }
    for (const [key, pose] of Object.entries(manifest.poses)) {
      assert.ok(
        ['idle', 'windup', 'attack', 'recover', 'hurt', 'death'].includes(key)
      );
      assert.equal(pose.file, 'assets/' + key + '.png');
      assert.equal(
        createHash('sha256')
          .update(readFileSync(join(folder, pose.file)))
          .digest('hex'),
        pose.sha256,
        'Texture mismatch: ' + key
      );
    }
    const checks =
      engine === 'web'
        ? await browserCheck(folder, manifest)
        : godotCheck(folder);
    if (manifest.poseCompletion && engine === 'web') {
      for (const key of ['windup', 'attack', 'recover'])
        assert.ok(
          checks.contactPoses.includes(key),
          'Pose did not play: ' + key
        );
    }
    report.engines[engine] = { status: 'passed', checks };
  } catch (e) {
    const missing =
      e.code === 'ENOENT' ||
      /Playwright not installed|Executable doesn't exist/.test(e.message);
    report.engines[engine] = {
      status: missing ? 'unverified' : 'failed',
      reason: e.message.slice(0, 1800),
    };
    process.exitCode = 1;
  }
}
const json = JSON.stringify(report, null, 2) + '\n';
writeFileSync(join(dir, 'validation-report.json'), json);
console.log(json);
