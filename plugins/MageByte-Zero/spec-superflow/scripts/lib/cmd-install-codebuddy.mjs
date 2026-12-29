// ssf install-codebuddy — deploy spec-superflow for CodeBuddy Code CLI.
//
// CodeBuddy Code CLI reads skills directly from ~/.codebuddy/skills/, rules
// from ~/.codebuddy/rules/ (auto-loaded, but frontmatter controls application),
// and session hooks from ~/.codebuddy/settings.json (the hooks field, NOT
// ~/.codebuddy/hooks/hooks.json — the user-level hooks.json file is not
// auto-loaded by CodeBuddy). Unlike WorkBuddy, CodeBuddy CLI does NOT use the
// marketplace plugin model — skills are placed directly in the shared skills/
// directory and coexist with unrelated skills. Runtime dependencies live under
// a dedicated spec-superflow/ directory that serves as ${CLAUDE_PLUGIN_ROOT}.
//
// Deploy layout:
//   ~/.codebuddy/
//   ├── spec-superflow/              ← pluginRoot (runtime deps; ${CLAUDE_PLUGIN_ROOT} target)
//   │   ├── scripts/  templates/  dist/  hooks/
//   │   │   └── session-start
//   │   ├── commands/ssf/{resume,save,switch}.md
//   │   └── package.json
//   ├── skills/                      ← deployed skills (paths rewritten; other skills preserved)
//   │   ├── workflow-start/
//   │   └── ... (6 skills)
//   ├── commands/ssf/                ← canonical recovery command adapters
//   │   ├── resume.md                (npx→node <pluginRoot>/scripts/spec-superflow.mjs rewritten)
//   │   ├── save.md                  (allowed-tools: Bash(node:*))
//   │   └── switch.md
//   ├── rules/
//   │   └── phase-guard.md           ← phase-guard rule (alwaysApply:false; other rules preserved)
//   └── settings.json                ← SessionStart hook merged here (preserves other fields)
//
// Re-running the installer upgrades in place: it replaces the spec-superflow/
// runtime dir, refreshes only the source-named skill directories, rewrites the
// recovery command adapters, and merges SessionStart into settings.json.

import { existsSync, lstatSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { cp, writeFile } from 'node:fs/promises';
import { homedir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { parseArgs } from 'node:util';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';
import { rewriteRuntime } from './runtime-rewrite.mjs';
import { cloneRelease } from './release-source.mjs';
import { createPhaseGuardContent } from './phase-guard-content.mjs';
import { writeShims, applyPathEntry } from './path-shim.mjs';

const __dirname = dirname(fileURLToPath(import.meta.url));
const defaultPluginRoot = resolve(__dirname, '..', '..'); // repo root when run from clone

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

/**
 * Resolve the CodeBuddy config root. Defaults to ~/.codebuddy; override with
 * the --config-dir option when the CLI uses a non-standard data directory.
 */
function getCodebuddyRoot(configDir) {
  if (configDir) return resolve(configDir);
  return join(homedir(), '.codebuddy');
}

/** The shim file set generated for a platform (see codebuddy-ssf-path spec). */
function shimNamesForPlatform(platform = process.platform) {
  return platform === 'win32' ? ['ssf.cmd', 'ssf.ps1'] : ['ssf'];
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
    // Rewrite either supported source command to the deployed local runtime,
    // so --local installs neither fetch a pinned package nor depend on a
    // caller's globally linked `ssf` executable.
    const content = rewriteRuntime(asset.content, pluginRootAbs).replace(
      /^allowed-tools:\s*Bash\((?:npx|ssf):\*\)\s*$/m,
      'allowed-tools: Bash(node:*)',
    );
    await writeFile(targetPath, content, 'utf-8');
  }
  return commandAssets.length;
}

/** Recursively copy a directory. Returns the file count. */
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
 * Copy source skills into the shared ~/.codebuddy/skills/ directory, rewriting
 * ${CLAUDE_PLUGIN_ROOT} to the absolute plugin root. Only skill directories
 * whose names appear in sourceSkillNames are removed before copying — other
 * skills in the shared directory are preserved.
 */
async function copySkillsWithRoot(sourceSkills, targetSkills, pluginRootAbs, sourceSkillNames) {
  // Clean only the source-named skill directories (preserve unrelated skills).
  if (existsSync(targetSkills)) {
    for (const name of sourceSkillNames) {
      const dir = join(targetSkills, name);
      if (existsSync(dir)) {
        rmSync(dir, { recursive: true, force: true });
      }
    }
  }
  ensureDir(targetSkills);

  function rewriteRoot(filePath) {
    if (!existsSync(filePath)) return;
    let content = readFileSync(filePath, 'utf-8');
    if (content.includes('${CLAUDE_PLUGIN_ROOT}')) {
      content = content.replace(/\$\{CLAUDE_PLUGIN_ROOT\}/g, pluginRootAbs);
    }
    content = rewriteRuntime(content, pluginRootAbs);
    writeFileSync(filePath, content, 'utf-8');
  }

  for (const name of sourceSkillNames) {
    const src = join(sourceSkills, name);
    const dst = join(targetSkills, name);
    await cp(src, dst, { recursive: true, force: true });
    rewriteRoot(join(dst, 'SKILL.md'));
    // Also fix sub-prompt / reference markdown files in the skill dir.
    for (const sub of readdirSync(dst).filter(f => f.endsWith('.md') && f !== 'SKILL.md')) {
      rewriteRoot(join(dst, sub));
    }
  }
  return sourceSkillNames.length;
}

/** Phase-guard rule content for CodeBuddy CLI (md format). */
function phaseGuardContent() {
  return createPhaseGuardContent({ platformId: 'codebuddy', alwaysApply: false });
}

/**
 * Build the SessionStart hook command for CodeBuddy Code CLI.
 *
 * CodeBuddy loads hooks from ~/.codebuddy/settings.json (NOT hooks.json — the
 * user-level hooks.json file is not auto-loaded). The session-start script
 * path points into the deployed spec-superflow runtime directory so the hook
 * stays valid across upgrades. Windows forces Git Bash for hook execution,
 * so double-quoted forward-slash paths work cross-platform.
 */
function buildSessionStartCommand(sessionStartScript) {
  const normalized = String(sessionStartScript).replace(/\\/g, '/');
  return `bash "${normalized}"`;
}

/**
 * Build the hooks object to merge into ~/.codebuddy/settings.json.
 */
function buildSettingsHooks(sessionStartScript) {
  return {
    SessionStart: [
      {
        hooks: [{ type: 'command', command: buildSessionStartCommand(sessionStartScript) }],
      },
    ],
  };
}

/**
 * Merge the spec-superflow SessionStart hook into ~/.codebuddy/settings.json.
 * Preserves other event types (PreToolUse, PostToolUse, ...) and any
 * SessionStart hook entries that do not reference spec-superflow, plus all
 * non-hook top-level fields (permissions, enabledPlugins, ...).
 */
function mergeSettingsJson(existingPath, newHooks) {
  const existing = readJsonIfExists(existingPath);
  if (!existing || typeof existing !== 'object' || Array.isArray(existing)) {
    return { hooks: newHooks };
  }
  const merged = { ...existing };
  const existingHooks = existing.hooks && typeof existing.hooks === 'object' && !Array.isArray(existing.hooks)
    ? { ...existing.hooks }
    : {};
  merged.hooks = existingHooks;

  // Other event types are already preserved via the shallow copy above.

  // SessionStart: keep non-spec-superflow entries, replace ssf entry.
  const preservedEntries = [];
  for (const entry of existingHooks.SessionStart || []) {
    if (!entry || !Array.isArray(entry.hooks)) continue;
    const nonSsf = entry.hooks.filter(
      h => !h || typeof h !== 'object' || !h.command || !h.command.includes('spec-superflow'),
    );
    if (nonSsf.length) {
      preservedEntries.push({ ...entry, hooks: nonSsf });
    }
  }
  merged.hooks.SessionStart = [...newHooks.SessionStart, ...preservedEntries];

  return merged;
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

function planInstall({ pluginRoot = defaultPluginRoot, configDir } = {}) {
  const root = resolve(pluginRoot);
  const skillsDir = join(root, 'skills');
  const skillNames = listSkillNames(skillsDir);
  const commandsDir = join(root, 'commands');
  const commandAssets = snapshotCommandAssets(commandsDir);
  const commandNames = commandAssets.map(asset => asset.relativePath.replace(/\.md$/, '').replace('/', ':'));
  assertCanonicalCommands(commandNames);

  const codebuddyRoot = getCodebuddyRoot(configDir);
  const targetPluginDir = join(codebuddyRoot, PLUGIN_NAME);
  const targetSkills = join(codebuddyRoot, 'skills');
  const targetCommands = join(codebuddyRoot, 'commands');
  const targetRules = join(codebuddyRoot, 'rules');
  const targetHooks = join(codebuddyRoot, 'hooks');
  const settingsPath = join(codebuddyRoot, 'settings.json');
  const version = readVersion(root);
  const pluginRootAbs = resolve(targetPluginDir);
  const sessionStartScript = join(pluginRootAbs, 'hooks', 'session-start');
  const targetBinDir = join(targetPluginDir, 'bin');

  return {
    pluginRoot: root,
    skillsDir,
    skillNames,
    commandsDir,
    commandNames,
    commandAssets,
    codebuddyRoot,
    targetPluginDir,
    targetSkills,
    targetCommands,
    targetRules,
    targetHooks,
    settingsPath,
    version,
    pluginRootAbs,
    sessionStartScript,
    targetBinDir,
    shimNames: shimNamesForPlatform(),
  };
}

// ─── install ──────────────────────────────────────────────

async function installCodeBuddy({ pluginRoot, configDir, noPath = false, applyPath = applyPathEntry, plan: providedPlan, logger = console } = {}) {
  const installPlan = providedPlan || planInstall({ pluginRoot, configDir });
  const {
    skillNames,
    commandNames,
    commandAssets,
    codebuddyRoot,
    targetPluginDir,
    targetSkills,
    targetCommands,
    targetRules,
    targetHooks,
    settingsPath,
    version,
    pluginRootAbs,
    sessionStartScript,
    targetBinDir,
  } = installPlan;

  // 0. Clean old plugin runtime dir (runtime deps only; skills are managed separately).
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
      logger.log(`   ${dir}/ → ${dst} (${count} files)`);
    } else {
      logger.log(`   ${dir}/ — skipped (not found)`);
    }
  }

  // Also copy package.json for version identification.
  const pkgSrc = join(installPlan.pluginRoot, 'package.json');
  if (existsSync(pkgSrc)) {
    await cp(pkgSrc, join(targetPluginDir, 'package.json'), { force: true });
  }

  // 2. Copy canonical recovery commands as complete Markdown assets.
  //    Rewrite npx → node <local runtime> so --local installs do not pin a
  //    fixed npm package version (P1: --local recovery commands must use the
  //    deployed runtime).
  const commandCount = await copyValidatedCommands(commandAssets, targetCommands, pluginRootAbs);
  logger.log(`   commands/ → ${targetCommands} (${commandCount} files, ${commandNames.length} commands, npx→node rewritten)`);

  // 3. Copy skills with ${CLAUDE_PLUGIN_ROOT} rewriting (preserves unrelated skills).
  const count = await copySkillsWithRoot(installPlan.skillsDir, targetSkills, pluginRootAbs, skillNames);
  logger.log(`   skills/ → ${targetSkills} (${count} skills, paths rewritten, unrelated skills preserved)`);

  // 4. Write phase-guard rule (other rules in the directory are left untouched).
  ensureDir(targetRules);
  await writeFile(join(targetRules, 'phase-guard.md'), phaseGuardContent(), 'utf-8');
  logger.log(`   phase-guard → ${join(targetRules, 'phase-guard.md')}`);

  // 5. Write/merge SessionStart hook into ~/.codebuddy/settings.json.
  //    CodeBuddy loads hooks from settings.json; user-level hooks.json is not
  //    auto-loaded, so we target settings.json and merge to preserve other
  //    fields (permissions, enabledPlugins, other event hooks, ...).
  ensureDir(codebuddyRoot);
  const settingsHooks = buildSettingsHooks(sessionStartScript);
  const mergedSettings = mergeSettingsJson(settingsPath, settingsHooks);
  await writeFile(settingsPath, JSON.stringify(mergedSettings, null, 2) + '\n', 'utf-8');
  logger.log(`   settings.json → ${settingsPath} (SessionStart hook merged)`);

  // 6. Generate the `ssf` command shims and register the bin dir on the user
  //    PATH. This mirrors the npm global-install experience: after install,
  //    `ssf` is available in any new shell. `--no-path` skips the PATH change
  //    but still writes the shims so the command works with a manual PATH.
  const binDir = await writeShims(pluginRootAbs);
  logger.log(`   bin/ → ${binDir} (${installPlan.shimNames.join(', ')})`);
  if (!noPath) {
    const { applied, detail } = await applyPath({ binDir, action: 'add' });
    logger.log(`   PATH → ${detail}${applied ? '' : ' (already registered)'}`);
    logger.log(`   Next: open a new terminal for the PATH change to take effect; use --no-path to skip.`);
  } else {
    logger.log(`   PATH → skipped (--no-path); shims remain at ${targetBinDir}`);
  }

  return installPlan;
}

// ─── CLI entry ────────────────────────────────────────────

export async function run(args) {
  const { values } = parseArgs({
    args,
    options: {
      local: { type: 'string' },
      'config-dir': { type: 'string' },
      tag: { type: 'string' },
      'dry-run': { type: 'boolean' },
      'no-path': { type: 'boolean' },
    },
  });

  // Dry-run: show plan and exit.
  if (values['dry-run']) {
    const plan = planInstall({
      pluginRoot: values.local || defaultPluginRoot,
      configDir: values['config-dir'],
    });
    console.log('CodeBuddy install plan:');
    console.log(`  Plugin:      ${PLUGIN_NAME} v${plan.version}`);
    console.log(`  Skills:      ${plan.skillNames.length} (${plan.skillNames.join(', ')})`);
    console.log(`  Commands:    ${plan.commandNames.length} (${plan.commandNames.join(', ')})`);
    console.log(`  Config dir:  ${plan.codebuddyRoot}`);
    console.log(`  Plugin root: ${plan.targetPluginDir}`);
    console.log(`  Skills dir:  ${plan.targetSkills}`);
    console.log(`  Rules:       ${plan.targetRules}/phase-guard.md`);
    console.log(`  Commands:    ${plan.targetCommands}`);
    console.log(`  Settings:    ${plan.settingsPath} (SessionStart hook, merged)`);
    console.log(`  Bin dir:     ${plan.targetBinDir} (${plan.shimNames.join(', ')})`);
    console.log(`  PATH:        ${values['no-path'] ? 'skip (--no-path)' : 'register bin dir on user PATH'}`);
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
    console.log(`⬆️  Installing spec-superflow ${installedTag} for CodeBuddy ...`);
    ({ pluginRoot, stagingDir } = await cloneRelease(installedTag));
  }

  try {
    const plan = await installCodeBuddy({
      pluginRoot,
      configDir: values['config-dir'],
      noPath: values['no-path'],
    });

    console.log(`\n✅ CodeBuddy install complete:`);
    console.log(`   Plugin:      ${PLUGIN_NAME} v${plan.version}`);
    console.log(`   Skills:      ${plan.skillNames.length}`);
    console.log(`   Commands:    ${plan.commandNames.length}`);
    console.log(`   Config dir:  ${plan.codebuddyRoot}`);
    console.log(`   Plugin root: ${plan.targetPluginDir}`);
    console.log(`   Skills dir:  ${plan.targetSkills}`);
    console.log(`   Rules:       ${plan.targetRules}/phase-guard.md`);
    console.log(`   Settings:    ${plan.settingsPath} (SessionStart hook merged)`);
    console.log(`   Bin dir:     ${plan.targetBinDir} (${plan.shimNames.join(', ')})`);
    console.log(`   PATH:        ${values['no-path'] ? 'skipped (--no-path)' : 'registered on user PATH'}`);
    if (installedTag) {
      console.log(`   Version:     ${installedTag}`);
    }
    console.log(`\nNext: restart CodeBuddy Code CLI and try "用 workflow-start 开始".`);
  } finally {
    if (stagingDir) {
      rmSync(stagingDir, { recursive: true, force: true });
    }
  }
}

export { listCommandNames, planInstall, installCodeBuddy, PLUGIN_NAME };
