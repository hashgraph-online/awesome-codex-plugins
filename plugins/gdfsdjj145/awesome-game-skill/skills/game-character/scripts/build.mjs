#!/usr/bin/env node
// Builds isolated, portable outputs. No network, package install or user project edits.
import { createHash } from 'node:crypto';
import {
  copyFileSync,
  cpSync,
  existsSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  readdirSync,
  renameSync,
  rmSync,
  statSync,
  writeFileSync,
} from 'node:fs';
import { homedir } from 'node:os';
import { basename, dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';
import { cropPose, poseScale } from './crop.mjs';
import { decodePng, encodePng } from './png.mjs';
import { checkedPoint, deriveCast } from './cast.mjs';

const root = fileURLToPath(new URL('../', import.meta.url));
const presets = JSON.parse(readFileSync(join(root, 'presets.json'), 'utf8'));
const examples = JSON.parse(
  readFileSync(join(root, 'examples/poses.json'), 'utf8')
);
const actions = ['idle', 'windup', 'attack', 'recover', 'hurt', 'death'];
const usage = `node scripts/build.mjs (--input hero.png | --example knight|warrior|slime|spark|tidekeeper|solara|ember|ronin|cyber|golem | --poses reviewed-job) --out character-demo [--engine both|web|godot]
  --preset paper|slime (Free) or wuxia|knight|mage (Pro)
  --windup coil.png   --attack strike.png   --recover return.png   --hurt hurt.png   --death death.png   (Pro)
  --pro-dir /path/to/sprite-asset-pipeline   --name Hero   --height 260   --facing right|left
  --from /path/to/web/character.json   Rebuild from a saved character into a NEW directory.
  --impact-ms 175   Override contact time in milliseconds within this attack.
  --charge-ms 1200 --extra-reach 0.30   Mage hold duration and reach bonus in character heights.
  --cast-origin 0.72,0.28 --cast-contact 0.98,0.22   Override mage palm positions in the visible crops.`;
function check(condition, message) {
  if (!condition) throw new Error(message);
}
function readPose(source, approved) {
  check(statSync(source).size <= 16 * 1024 * 1024, 'PNG exceeds 16 MiB');
  const original = approved?.file.bytes ?? readFileSync(source);
  const img = decodePng(original);
  const { x, y, width, height, anchor, support, handHint } = cropPose(
    img.rgba,
    img.width,
    img.height
  );
  const crop = Buffer.alloc(width * height * 4);
  for (let i = 0; i < height; i++) {
    const pos = ((y + i) * img.width + x) * 4;
    crop.set(img.rgba.subarray(pos, pos + width * 4), i * width * 4);
  }
  const bytes = encodePng({ width, height, rgba: crop });
  return {
    bytes,
    handHint,
    info: {
      width,
      height,
      anchor,
      support,
      sha256: createHash('sha256').update(bytes).digest('hex'),
    },
  };
}

const castFlags = ['charge-ms', 'extra-reach', 'cast-origin', 'cast-contact'];
function castSettings(opts, poses, saved) {
  const base = deriveCast(poses);
  const chargeMs = Number(
    opts['charge-ms'] ?? saved?.chargeMs ?? base.chargeMs
  );
  const extraReach = Number(
    opts['extra-reach'] ?? saved?.extraReach ?? base.extraReach
  );
  check(
    Number.isInteger(chargeMs) && chargeMs >= 300 && chargeMs <= 4000,
    '--charge-ms must be an integer between 300 and 4000.'
  );
  check(
    Number.isFinite(extraReach) && extraReach >= 0.1 && extraReach <= 0.4,
    '--extra-reach must be between 0.10 and 0.40.'
  );
  const point = (key, pose) => {
    const flag = 'cast-' + key;
    const input = opts[flag];
    const prior =
      opts[pose] || (!poses[pose] && opts.input) ? undefined : saved?.[key];
    return checkedPoint(
      input === undefined
        ? (poses[pose]?.castPoint ?? prior ?? base[key])
        : input.split(',').map((v) => (v.trim() ? Number(v) : NaN)),
      '--' + flag
    );
  };
  return {
    chargeMs,
    extraReach,
    origin: point('origin', 'windup'),
    contact: point('contact', 'attack'),
  };
}

function config(opts) {
  const saved = opts.from ? JSON.parse(readFileSync(opts.from, 'utf8')) : null;
  if (saved)
    check(
      saved.schema === 'gameskill.character.v1' && saved.poses?.idle,
      'Invalid saved character'
    );
  const extra = actions.slice(1).some((k) => opts[k] || saved?.poses[k]);
  const preset = opts.preset ?? saved?.preset ?? (extra ? 'wuxia' : 'paper');
  check(
    typeof preset === 'string' && Object.hasOwn(presets, preset),
    'Unknown preset'
  );
  const pro = !['paper', 'slime'].includes(preset);
  check(
    pro || !extra,
    'Multiple poses require a Pro preset. For Free, supply only --input.'
  );
  const values = saved && preset === saved.preset ? saved : presets[preset];
  const height = Number(opts.height ?? saved?.height ?? 260);
  check(
    Number.isInteger(height) && height >= 60 && height <= 1024,
    '--height must be 60–1024 pixels'
  );
  const facing = opts.facing ?? (saved?.facing === -1 ? 'left' : 'right');
  check(['left', 'right'].includes(facing), 'Choose left or right');
  const name = opts.name ?? saved?.name ?? basename(opts.input, '.png');
  check(
    typeof name === 'string' &&
      name.trim().length > 0 &&
      name.length <= 80 &&
      Array.from(name).every((ch) => ch.charCodeAt(0) >= 32),
    'Provide a short --name'
  );
  const { timing, motion } = presets[preset];
  const result = {
    schema: 'gameskill.character.v1',
    name,
    tier: pro ? 'pro' : 'free',
    preset,
    height,
    facing: facing === 'left' ? -1 : 1,
    timing: {},
    motion: {},
    poses: {},
  };
  for (const k of Object.keys(timing)) {
    const v =
      k === 'impactMs' && opts['impact-ms'] !== undefined
        ? Number(opts['impact-ms'])
        : values.timing?.[k];
    check(Number.isInteger(v) && v > 0 && v <= 30000, 'Invalid timing: ' + k);
    result.timing[k] = v;
  }
  check(
    result.timing.impactMs < result.timing.attackMs,
    'Impact must precede the end of the attack.'
  );
  for (const k of Object.keys(motion)) {
    const v = values.motion?.[k];
    check(
      Number.isFinite(v) && v >= 0 && v <= (k === 'elasticity' ? 3 : 0.8),
      'Invalid motion: ' + k
    );
    result.motion[k] = v;
  }
  return { manifest: result, saved };
}

function resolvePro(opts, engines, requirePosePipeline = false) {
  const dir = opts['pro-dir']
    ? resolve(opts['pro-dir'])
    : [
        resolve(root, '../sprite-asset-pipeline'),
        join(homedir(), '.gameskill', 'pro', 'sprite-asset-pipeline'),
      ].find((d) => existsSync(join(d, 'character')));
  const files = [
    'LICENSE',
    ...(requirePosePipeline
      ? ['character/scripts/poses.mjs', 'character/scripts/pose-review.mjs']
      : []),
    ...engines.flatMap((e) =>
      e === 'web'
        ? ['character/web/pro.js', 'scripts/spring-mesh-rig.mjs']
        : ['character/godot/Rig.gd', 'godot4/SpringMeshFighter.gd']
    ),
  ];
  check(
    dir && files.every((f) => existsSync(join(dir, f))),
    'Game Character Pro requires Sprite Asset Pipeline 1.2.0. Set --pro-dir or use --preset paper with one PNG. No download attempted.'
  );
  return dir;
}

function writeExtension(pro, engine, dest) {
  const load = (path) => readFileSync(join(pro, path), 'utf8');
  copyFileSync(join(pro, 'LICENSE'), join(dest, 'LICENSE-PRO.txt'));
  if (engine === 'web') {
    copyFileSync(join(pro, 'character/web/pro.js'), join(dest, 'pro.js'));
    const js = load('scripts/spring-mesh-rig.mjs').replace(/^export /gm, '');
    writeFileSync(
      join(dest, 'rig.js'),
      `// GameSkill Pro. See LICENSE-PRO.txt
(() => {
${js}
globalThis.GameCharacterRig = { createSpringMeshRig, kickSpringMesh, stepSpringMesh, GRID_COLS, GRID_ROWS };
})();
`
    );
  } else {
    copyFileSync(join(pro, 'character/godot/Rig.gd'), join(dest, 'Rig.gd'));
    // Avoid globally registering the same class twice in an existing project.
    writeFileSync(
      join(dest, 'SpringMeshFighter.gd'),
      load('godot4/SpringMeshFighter.gd').replace(
        /^class_name SpringMeshFighter\s*\n/,
        ''
      )
    );
  }
}
async function main() {
  const fields = [
    ...castFlags,
    'input',
    'poses',
    'example',
    'windup',
    'recover',
    'out',
    'engine',
    'name',
    'height',
    'facing',
    'preset',
    'pro-dir',
    'attack',
    'hurt',
    'death',
    'from',
    'impact-ms',
  ];
  const { values: opts } = parseArgs({
    options: {
      ...Object.fromEntries(fields.map((f) => [f, { type: 'string' }])),
      help: { type: 'boolean', short: 'h' },
    },
  });
  if (opts.help) {
    console.log(usage);
    return;
  }
  const engine = opts.engine ?? 'both';
  check(
    ['web', 'godot', 'both'].includes(engine),
    'Choose --engine web, godot or both.'
  );
  const engines = engine === 'both' ? ['web', 'godot'] : [engine];
  let reviewed;
  let pro = null;
  if (opts.poses !== undefined) {
    check(
      opts.poses &&
        !opts.example &&
        !opts.input &&
        !opts.from &&
        !actions.some((k) => opts[k]),
      'Use --poses alone for reviewed art. Ingest changes before export.'
    );
    pro = resolvePro(opts, engines, true);
    const { reviewedPoses } = await import(
      pathToFileURL(join(pro, 'character/scripts/pose-review.mjs')).href
    );
    reviewed = reviewedPoses(resolve(opts.poses));
    if (reviewed.motion === 'cast') opts.preset ??= 'mage';
    opts.input = reviewed.frames.idle.path;
    opts.name ??= 'Hero';
    for (const key of actions.slice(1)) opts[key] = reviewed.frames[key].path;
  }
  if (opts.example !== undefined) {
    check(Object.hasOwn(examples, opts.example), 'Unknown built-in character');
    check(
      !opts.input && !opts.from && !actions.slice(1).some((k) => opts[k]),
      'Use either --example or local PNGs.'
    );
    opts.input = join(root, 'examples', opts.example + '.png');
  }
  check(opts.out && (opts.input || opts.from), usage);
  const dest = resolve(opts.out);
  check(
    !existsSync(dest) || readdirSync(dest).length === 0,
    'Choose a new --out directory. Existing work is never replaced.'
  );
  const { manifest, saved } = config(opts);
  check(
    manifest.preset === 'mage' || !castFlags.some((k) => opts[k] !== undefined),
    'Cast options require --preset mage.'
  );
  if (manifest.tier === 'pro' && !pro) pro = resolvePro(opts, engines);
  const images = new Map();
  const castingPoses = {};
  for (const key of actions) {
    const file = 'assets/' + key + '.png';
    const proExample =
      pro && opts.example
        ? [
            join(pro, 'character/examples', opts.example + '-' + key + '.png'),
            join(root, 'examples', opts.example + '-' + key + '.png'),
          ].find((p) => existsSync(p))
        : null;
    const replacement = key === 'idle' ? opts.input : (proExample ?? opts[key]);
    const src =
      replacement ??
      (saved?.poses[key] ? join(dirname(opts.from), file) : null);
    if (!src) continue;
    const accepted = reviewed?.frames[key];
    const { bytes, info, handHint } = readPose(src, accepted);
    info.scale = opts.example
      ? examples[opts.example][key]
      : poseScale(key, info.width, info.height);
    if (accepted) {
      info.scale = accepted.scale;
      info.anchor = accepted.anchor;
    }
    if (!replacement && saved) {
      const scale = saved.poses[key].scale ?? 1;
      check(
        Number.isFinite(scale) && scale >= 0.1 && scale <= 2,
        'Invalid saved height ratio for ' + key
      );
      info.scale = scale;
      const prior = saved.poses[key];
      const [x, y] = prior.anchor;
      check(
        prior.width === info.width &&
          prior.height === info.height &&
          Number.isFinite(x) &&
          x >= 0 &&
          x <= info.width &&
          Number.isFinite(y) &&
          y > 0 &&
          y <= info.height,
        'Invalid saved pivot or changed dimensions for ' + key
      );
      info.anchor = [x, y];
    }
    images.set(file, bytes);
    castingPoses[key] = {
      width: info.width,
      height: info.height,
      handHint,
      castPoint: accepted?.castPoint,
    };
    manifest.poses[key] = { file, ...info };
  }
  if (manifest.preset === 'mage') {
    manifest.cast = castSettings(
      opts,
      castingPoses,
      saved?.preset === 'mage' ? saved.cast : null
    );
    if (reviewed) reviewed.provenance.cast = manifest.cast;
  }
  if (reviewed) {
    // Keep review notes, filenames and prompts out of the runtime.
    manifest.poseCompletion = {
      anatomy: reviewed.provenance.anatomy,
      reference: reviewed.provenance.reference,
      generated: actions.filter(
        (key) => reviewed.frames[key].source === 'generated'
      ),
    };
  }
  const json = JSON.stringify(manifest, null, 2) + '\n';
  mkdirSync(dirname(dest), { recursive: true });
  const tmp = mkdtempSync(join(dirname(dest), '.game-character-'));
  try {
    if (reviewed) {
      writeFileSync(
        join(tmp, 'pose-report.json'),
        JSON.stringify(
          {
            ...reviewed.provenance,
            exported: Object.fromEntries(
              actions.map((k) => [k, manifest.poses[k].sha256])
            ),
          },
          null,
          2
        ) + '\n'
      );
    }
    for (const target of engines) {
      const folder = join(tmp, target);
      cpSync(join(root, target), folder, {
        recursive: true,
        filter: (file) => !/(?:^\.|\.(?:uid|import)$)/.test(basename(file)),
      });
      if (pro) writeExtension(pro, target, folder);
      mkdirSync(join(folder, 'assets'), { recursive: true });
      copyFileSync(join(root, 'target.png'), join(folder, 'assets/target.png'));
      mkdirSync(join(folder, 'sfx'), { recursive: true });
      for (const cue of ['swing', 'impact', 'hurt', 'reset']) {
        copyFileSync(
          join(root, 'sfx', cue + '.wav'),
          join(folder, 'sfx', cue + '.wav')
        );
      }
      for (const [file, bytes] of images)
        writeFileSync(join(folder, file), bytes);
      copyFileSync(join(root, 'LICENSE'), join(folder, 'LICENSE-Free.txt'));
      copyFileSync(join(root, 'arena.jpg'), join(folder, 'arena.jpg'));
      writeFileSync(join(folder, 'character.json'), json);
      if (target === 'web')
        writeFileSync(
          join(folder, 'manifest.js'),
          'globalThis.CHARACTER_MANIFEST = ' + json.trim() + ';\n'
        );
    }
    // Publish the finished folders only once all requested engines have built.
    if (existsSync(dest)) {
      const outputs = reviewed ? [...engines, 'pose-report.json'] : engines;
      for (const e of outputs)
        check(!existsSync(join(dest, e)), 'Conflicting output: ' + e);
      for (const e of outputs) renameSync(join(tmp, e), join(dest, e));
    } else renameSync(tmp, dest);
  } finally {
    rmSync(tmp, { recursive: true, force: true });
  }
  console.log(
    JSON.stringify(
      {
        character: manifest.name,
        tier: manifest.tier,
        preset: manifest.preset,
        poses: Object.keys(manifest.poses),
        files: engines.map((e) =>
          join(dest, e, e === 'web' ? 'index.html' : 'project.godot')
        ),
        runtime: 'unverified — run scripts/verify.mjs --out ' + opts.out,
      },
      null,
      2
    )
  );
}
main().catch((e) => {
  console.error(e.message);
  process.exitCode = 1;
});
