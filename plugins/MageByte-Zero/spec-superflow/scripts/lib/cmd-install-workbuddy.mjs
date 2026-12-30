// ssf install-workbuddy — deploy spec-superflow as a WorkBuddy marketplace plugin.
//
// WorkBuddy's marketplace plugin model (verified from existing plugins like
// `finance` and `modern-webapp` in cb_teams_marketplace):
//
//   ~/.workbuddy/plugins/marketplaces/<marketplace>/plugins/<plugin-name>/
//   ├── .codebuddy-plugin/plugin.json   ← manifest (name, version, skills[])
//   ├── skills/<skill-name>/SKILL.md    ← skills with ${CLAUDE_PLUGIN_ROOT} rewritten
//   ├── rules/phase-guard.md            ← phase-guard rule (auto-included)
//   ├── scripts/  templates/     ← runtime deps (${CLAUDE_PLUGIN_ROOT})
//   ├── dist/  hooks/                   ← (continued)
//
// enabledPlugins key in ~/.workbuddy/settings.json: `<plugin-name>@<marketplace>`
//
// This installer mirrors the shared install.mjs logic (RUNTIME_DIRS copy,
// ${CLAUDE_PLUGIN_ROOT} rewrite, phase-guard rule) but targets the marketplace
// plugin structure instead of a project-local `.platform/` directory.

import { cpSync, existsSync, lstatSync, mkdirSync, readFileSync, readdirSync, renameSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { randomUUID } from 'node:crypto';
import { cp, writeFile } from 'node:fs/promises';
import { homedir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { parseArgs } from 'node:util';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';
import { rewriteRuntime } from './runtime-rewrite.mjs';
import { cloneRelease } from './release-source.mjs';
import { createPhaseGuardContent } from './phase-guard-content.mjs';

const __dirname = dirname(fileURLToPath(import.meta.url));
const defaultPluginRoot = resolve(__dirname, '..', '..'); // repo root when run from clone

const DEFAULT_MARKETPLACE = 'cb_teams_marketplace';
const PLUGIN_NAME = 'spec-superflow';
const GITHUB_REPO = 'MageByte-Zero/spec-superflow';
const GITHUB_API_URL = `https://api.github.com/repos/${GITHUB_REPO}/releases/latest`;
const RUNTIME_DIRS = ['scripts', 'templates', 'dist', 'hooks'];
const CANONICAL_COMMAND_NAMES = ['ssf:resume', 'ssf:save', 'ssf:switch'];
const CANONICAL_COMMAND_FILES = ['resume.md', 'save.md', 'switch.md'];

// ─── helpers ──────────────────────────────────────────────

function ensureDir(dir) {
  if (!existsSync(dir)) mkdirSync(dir, { recursive: true });
}

function readJsonIfExists(filePath) {
  if (!existsSync(filePath)) return {};
  return JSON.parse(readFileSync(filePath, 'utf-8'));
}

function listSkillNames(skillsDir) {
  if (!existsSync(skillsDir)) {
    throw new Error(`skills/ directory not found at ${skillsDir}`);
  }
  return readdirSync(skillsDir)
    .filter(name => {
      const dir = join(skillsDir, name);
      return statSync(dir).isDirectory() && existsSync(join(dir, 'SKILL.md'));
    })
    .sort();
}

function canonicalCommandTreeError(path) {
  return new Error(
    `canonical command tree must be exactly commands/ssf/{${CANONICAL_COMMAND_FILES.join(', ')}}: ${path}`,
  );
}

function listExactEntries(dir, expectedEntries) {
  const entries = readdirSync(dir).sort();
  for (const entry of entries) {
    const entryPath = join(dir, entry);
    if (lstatSync(entryPath).isSymbolicLink()) {
      throw new Error(`symbolic links are not allowed in command source: ${entryPath}`);
    }
  }
  if (
    entries.length !== expectedEntries.length
    || entries.some((entry, index) => entry !== expectedEntries[index])
  ) {
    throw canonicalCommandTreeError(dir);
  }
  return entries;
}

function listCommandNames(commandsDir) {
  let commandsStat;
  try {
    commandsStat = lstatSync(commandsDir);
  } catch {
    throw new Error(`commands/ directory not found at ${commandsDir}`);
  }
  if (commandsStat.isSymbolicLink()) {
    throw new Error(`symbolic links are not allowed in command source: ${commandsDir}`);
  }
  if (!commandsStat.isDirectory()) {
    throw new Error(`commands/ directory not found at ${commandsDir}`);
  }
  listExactEntries(commandsDir, ['ssf']);

  const ssfCommandsDir = join(commandsDir, 'ssf');
  const ssfCommandsStat = lstatSync(ssfCommandsDir);
  if (ssfCommandsStat.isSymbolicLink()) {
    throw new Error(`symbolic links are not allowed in command source: ${ssfCommandsDir}`);
  }
  if (!ssfCommandsStat.isDirectory()) {
    throw canonicalCommandTreeError(ssfCommandsDir);
  }
  listExactEntries(ssfCommandsDir, CANONICAL_COMMAND_FILES);
  for (const file of CANONICAL_COMMAND_FILES) {
    const filePath = join(ssfCommandsDir, file);
    const fileStat = lstatSync(filePath);
    if (fileStat.isSymbolicLink()) {
      throw new Error(`symbolic links are not allowed in command source: ${filePath}`);
    }
    if (!fileStat.isFile()) {
      throw canonicalCommandTreeError(filePath);
    }
  }
  return [...CANONICAL_COMMAND_NAMES];
}

function snapshotCommandAssets(commandsDir) {
  listCommandNames(commandsDir);
  const ssfCommandsDir = join(commandsDir, 'ssf');
  return Object.freeze(CANONICAL_COMMAND_FILES.map(file => {
    const filePath = join(ssfCommandsDir, file);
    const fileStat = lstatSync(filePath);
    if (fileStat.isSymbolicLink()) {
      throw new Error(`symbolic links are not allowed in command source: ${filePath}`);
    }
    if (!fileStat.isFile()) {
      throw canonicalCommandTreeError(filePath);
    }
    return Object.freeze({
      relativePath: `ssf/${file}`,
      content: readFileSync(filePath, 'utf-8'),
    });
  }));
}

function assertCanonicalCommands(commandNames) {
  if (
    commandNames.length !== CANONICAL_COMMAND_NAMES.length
    || commandNames.some((name, index) => name !== CANONICAL_COMMAND_NAMES[index])
  ) {
    throw new Error(
      `canonical recovery command set is required: ${CANONICAL_COMMAND_NAMES.join(', ')}; found: ${commandNames.join(', ') || '(none)'}`,
    );
  }
}

async function copyValidatedCommands(commandAssets, targetCommands, pluginRootAbs) {
  for (const asset of commandAssets) {
    const targetPath = join(targetCommands, ...asset.relativePath.split('/'));
    ensureDir(dirname(targetPath));
    const content = rewriteRuntime(asset.content, pluginRootAbs)
      .replace(/allowed-tools:\s*Bash\(ssf:\*\)/g, 'allowed-tools: Bash(node:*)');
    await writeFile(targetPath, content, 'utf-8');
  }
  return commandAssets.length;
}

/** Recursively copy a directory. */
async function copyDir(src, dst, { rejectSymlinks = false } = {}) {
  if (!existsSync(src)) return 0;
  ensureDir(dst);
  const entries = readdirSync(src);
  let fileCount = 0;
  for (const name of entries) {
    const srcPath = join(src, name);
    const dstPath = join(dst, name);
    const sourceStat = lstatSync(srcPath);
    if (sourceStat.isSymbolicLink() && rejectSymlinks) {
      throw new Error(`symbolic links are not allowed in command source: ${srcPath}`);
    }
    const st = sourceStat.isSymbolicLink() ? statSync(srcPath) : sourceStat;
    if (st.isDirectory()) {
      fileCount += await copyDir(srcPath, dstPath, { rejectSymlinks });
    } else {
      await cp(srcPath, dstPath, { force: true });
      fileCount += 1;
    }
  }
  return fileCount;
}

/**
 * Copy skills to <pluginRoot>/skills/, replacing ${CLAUDE_PLUGIN_ROOT}
 * with the absolute plugin root path so skill instructions resolve.
 */
async function copySkillsWithRoot(sourceSkills, targetSkills, pluginRootAbs) {
  // Clean old skill directories.
  if (existsSync(targetSkills)) {
    for (const name of readdirSync(targetSkills)) {
      rmSync(join(targetSkills, name), { recursive: true, force: true });
    }
  }
  ensureDir(targetSkills);
  const entries = readdirSync(sourceSkills).filter(name => {
    try { return statSync(join(sourceSkills, name)).isDirectory(); } catch { return false; }
  });

  function rewriteRoot(filePath) {
    if (!existsSync(filePath)) return;
    let content = readFileSync(filePath, 'utf-8');
    if (content.includes('${CLAUDE_PLUGIN_ROOT}')) {
      content = content.replace(/\$\{CLAUDE_PLUGIN_ROOT\}/g, pluginRootAbs);
    }
    content = rewriteRuntime(content, pluginRootAbs);
    writeFileSync(filePath, content, 'utf-8');
  }

  for (const name of entries) {
    const src = join(sourceSkills, name);
    const dst = join(targetSkills, name);
    await cp(src, dst, { recursive: true, force: true });
    rewriteRoot(join(dst, 'SKILL.md'));
    // Also fix sub-prompt / reference markdown files in the skill dir.
    for (const sub of readdirSync(dst).filter(f => f.endsWith('.md') && f !== 'SKILL.md')) {
      rewriteRoot(join(dst, sub));
    }
  }
  return entries.length;
}

/** Phase-guard rule content for WorkBuddy (md format). */
function phaseGuardContent() {
  return createPhaseGuardContent({ platformId: 'workbuddy' });
}

/** Plugin manifest for the marketplace. */
function pluginManifest(skillNames, version) {
  return {
    name: PLUGIN_NAME,
    version: version || '0.0.0',
    description: 'Spec-Superflow — OpenSpec 规划引擎 + Superpowers 执行纪律的任务工作流。',
    author: { name: 'MageByte-Zero' },
    homepage: { url: `https://github.com/${GITHUB_REPO}`, type: 'github' },
    license: 'MIT',
    skills: skillNames.map(name => `./skills/${name}`),
  };
}

// ─── release fetch / clone ────────────────────────────────

async function fetchLatestTag() {
  const res = await fetch(GITHUB_API_URL);
  if (!res.ok) throw new Error(`GitHub API failed: ${res.status} ${res.statusText}`);
  const data = await res.json();
  if (!data.tag_name) throw new Error('GitHub API response missing tag_name');
  return data.tag_name;
}

function readVersion(pluginRoot) {
  try {
    const pkg = JSON.parse(readFileSync(join(pluginRoot, 'package.json'), 'utf-8'));
    return pkg.version || '0.0.0';
  } catch {
    return '0.0.0';
  }
}

// ─── plan ─────────────────────────────────────────────────

function planInstall({ pluginRoot = defaultPluginRoot, homeDir = homedir(), marketplaceName = DEFAULT_MARKETPLACE } = {}) {
  const root = resolve(pluginRoot);
  const skillsDir = join(root, 'skills');
  const skillNames = listSkillNames(skillsDir);
  const commandsDir = join(root, 'commands');
  const commandAssets = snapshotCommandAssets(commandsDir);
  const commandNames = commandAssets.map(asset => asset.relativePath.replace(/\.md$/, '').replace('/', ':'));
  assertCanonicalCommands(commandNames);
  const workbuddyRoot = join(homeDir, '.workbuddy');
  const pluginsDir = join(workbuddyRoot, 'plugins', 'marketplaces', marketplaceName, 'plugins');
  const targetPluginDir = join(pluginsDir, PLUGIN_NAME);
  const targetSkills = join(targetPluginDir, 'skills');
  const targetCommands = join(targetPluginDir, 'commands');
  const targetRules = join(targetPluginDir, 'rules');
  const manifestDir = join(targetPluginDir, '.codebuddy-plugin');
  const settingsPath = join(workbuddyRoot, 'settings.json');
  const enabledPluginKey = `${PLUGIN_NAME}@${marketplaceName}`;
  const version = readVersion(root);
  const pluginRootAbs = resolve(targetPluginDir);

  return {
    pluginRoot: root,
    skillsDir,
    skillNames,
    commandsDir,
    commandNames,
    commandAssets,
    workbuddyRoot,
    pluginsDir,
    targetPluginDir,
    targetSkills,
    targetCommands,
    targetRules,
    manifestDir,
    settingsPath,
    marketplaceName,
    enabledPluginKey,
    version,
    pluginRootAbs,
  };
}

// ─── install ──────────────────────────────────────────────

async function installWorkBuddy({ pluginRoot, homeDir, marketplaceName, plan, logger = console } = {}) {
  const installPlan = plan || planInstall({ pluginRoot, homeDir, marketplaceName });
  const { skillNames, commandNames, commandAssets, targetPluginDir, targetSkills, targetCommands, targetRules, manifestDir, settingsPath, enabledPluginKey, version, pluginRootAbs } = installPlan;
  const settings = readJsonIfExists(settingsPath);
  if (!settings || typeof settings !== 'object' || Array.isArray(settings)) {
    throw new Error(`Invalid WorkBuddy settings; preserve and repair ${settingsPath} before installing`);
  }
  const registryPath = join(installPlan.workbuddyRoot, 'plugins', 'installed_plugins.json');
  const registry = existsSync(registryPath) ? readJsonIfExists(registryPath) : { version: 2, plugins: {} };
  if (!registry?.plugins || typeof registry.plugins !== 'object' || Array.isArray(registry.plugins)
    || (registry.plugins[enabledPluginKey] !== undefined && (!Array.isArray(registry.plugins[enabledPluginKey])
      || registry.plugins[enabledPluginKey].some(entry => !entry || typeof entry !== 'object' || Array.isArray(entry))))) {
    throw new Error(`Invalid WorkBuddy plugin registry; preserve and repair ${registryPath} before installing`);
  }

  // 0. Clean old plugin dir.
  if (existsSync(targetPluginDir)) {
    rmSync(targetPluginDir, { recursive: true, force: true });
  }
  ensureDir(targetPluginDir);

  // 1. Copy runtime dependencies (scripts/templates/dist/hooks).
  logger.log('📋 Copying runtime dependencies...');
  for (const dir of RUNTIME_DIRS) {
    const src = join(installPlan.pluginRoot, dir);
    const dst = join(targetPluginDir, dir);
    if (existsSync(src)) {
      const count = await copyDir(src, dst);
      logger.log(`   ${dir}/ → ${dst} (${count} entries)`);
    } else {
      logger.log(`   ${dir}/ — skipped (not found)`);
    }
  }
  const packageJson = join(installPlan.pluginRoot, 'package.json');
  if (existsSync(packageJson)) await cp(packageJson, join(targetPluginDir, 'package.json'));

  // 2. Copy canonical recovery commands as complete Markdown assets.
  const commandCount = await copyValidatedCommands(commandAssets, targetCommands, pluginRootAbs);
  logger.log(`   commands/ → ${targetCommands} (${commandCount} entries, ${commandNames.length} commands)`);

  // 3. Copy skills with ${CLAUDE_PLUGIN_ROOT} rewriting.
  const count = await copySkillsWithRoot(installPlan.skillsDir, targetSkills, pluginRootAbs);
  logger.log(`   skills/ → ${targetSkills} (${count} skills, paths rewritten)`);

  // 4. Write phase-guard rule.
  ensureDir(targetRules);
  await writeFile(join(targetRules, 'phase-guard.md'), phaseGuardContent(), 'utf-8');
  logger.log(`   phase-guard → ${join(targetRules, 'phase-guard.md')}`);

  // 5. Write plugin manifest.
  ensureDir(manifestDir);
  await writeFile(join(manifestDir, 'plugin.json'), JSON.stringify(pluginManifest(skillNames, version), null, 2) + '\n', 'utf-8');
  logger.log(`   manifest → ${join(manifestDir, 'plugin.json')}`);

  // The desktop client discovers installed plugins through this registry.
  const entries = registry.plugins[enabledPluginKey] ?? [];
  const previous = entries.find(entry => entry.scope === 'user');
  const now = new Date().toISOString();
  registry.plugins[enabledPluginKey] = [...entries.filter(entry => entry.scope !== 'user'), {
    ...previous, scope: 'user', installPath: pluginRootAbs, version,
    installedAt: previous?.installedAt ?? now, lastUpdated: now,
  }];
  const temporaryRegistry = `${registryPath}.${randomUUID()}.tmp`;
  try {
    writeFileSync(temporaryRegistry, JSON.stringify(registry, null, 2) + '\n');
    renameSync(temporaryRegistry, registryPath);
  } finally {
    rmSync(temporaryRegistry, { force: true });
  }
  logger.log(`   registry → ${enabledPluginKey} installed`);

  // 6. Enable plugin in settings.json.
  ensureDir(installPlan.workbuddyRoot);
  settings.enabledPlugins = settings.enabledPlugins && typeof settings.enabledPlugins === 'object'
    ? settings.enabledPlugins
    : {};
  // Remove old per-skill keys (migration from v0.8.13 and earlier).
  for (const name of skillNames) {
    delete settings.enabledPlugins[`${name}@${marketplaceName}`];
  }
  settings.enabledPlugins[enabledPluginKey] = true;
  writeFileSync(settingsPath, JSON.stringify(settings, null, 2) + '\n');
  logger.log(`   settings → ${enabledPluginKey} enabled`);

  return installPlan;
}

// ─── CLI entry ────────────────────────────────────────────

export async function run(args) {
  const { values } = parseArgs({
    args,
    options: {
      local: { type: 'string' },
      home: { type: 'string' },
      marketplace: { type: 'string' },
      tag: { type: 'string' },
      'dry-run': { type: 'boolean' },
    },
  });

  const marketplaceName = values.marketplace || DEFAULT_MARKETPLACE;

  // Dry-run: show plan and exit.
  if (values['dry-run']) {
    const plan = planInstall({
      pluginRoot: values.local || defaultPluginRoot,
      homeDir: values.home || homedir(),
      marketplaceName,
    });
    console.log('WorkBuddy install plan:');
    console.log(`  Plugin:      ${PLUGIN_NAME} v${plan.version}`);
    console.log(`  Skills:      ${plan.skillNames.length} (${plan.skillNames.join(', ')})`);
    console.log(`  Commands:    ${plan.commandNames.length} (${plan.commandNames.join(', ')})`);
    console.log(`  Marketplace: ${plan.marketplaceName}`);
    console.log(`  Target:      ${plan.targetPluginDir}`);
    console.log(`  Rules:       ${plan.targetRules}/phase-guard.md`);
    console.log(`  Command dir: ${plan.targetCommands}`);
    console.log(`  Settings:    ${plan.enabledPluginKey}`);
    return;
  }

  // Resolve source: --local <path> | --tag <tag> | latest release.
  let pluginRoot = defaultPluginRoot;
  let stagingDir = null;
  let installedTag = null;

  if (values.local) {
    pluginRoot = resolve(values.local);
    console.log(`📁 Using local repo: ${pluginRoot}`);
  } else {
    installedTag = values.tag || await fetchLatestTag();
    console.log(`⬆️  Installing spec-superflow ${installedTag} for WorkBuddy ...`);
    ({ pluginRoot, stagingDir } = await cloneRelease(installedTag));
  }

  try {
    const plan = await installWorkBuddy({
      pluginRoot,
      homeDir: values.home || homedir(),
      marketplaceName,
    });

    console.log(`\n✅ WorkBuddy install complete:`);
    console.log(`   Plugin:      ${PLUGIN_NAME} v${plan.version}`);
    console.log(`   Skills:      ${plan.skillNames.length}`);
    console.log(`   Marketplace: ${plan.marketplaceName}`);
    console.log(`   Target:      ${plan.targetPluginDir}`);
    console.log(`   Rules:       ${plan.targetRules}/phase-guard.md`);
    if (installedTag) {
      console.log(`   Version:     ${installedTag}`);
    }
    console.log(`\nNext: restart WorkBuddy and try "用 workflow-start 开始".`);
  } finally {
    if (stagingDir) {
      rmSync(stagingDir, { recursive: true, force: true });
    }
  }
}

export { listCommandNames, planInstall, installWorkBuddy, cloneRelease, PLUGIN_NAME };
