#!/usr/bin/env node
// scripts/install-cursor.mjs — deploy spec-superflow for Cursor Agent
//
// Copies the full plugin tree (skills + scripts + docs + templates + dist + hooks)
// to .cursor/spec-superflow/ so that skill instructions referencing
// ${CLAUDE_PLUGIN_ROOT}/scripts/... and ${CLAUDE_PLUGIN_ROOT}/templates/... resolve
// correctly. Also copies skills to .cursor/skills/ (where Cursor reads them).
//
// Defaults to the latest GitHub release; use --local <path> to deploy from a local repo.
import { existsSync, mkdirSync, readdirSync, statSync, rmSync } from 'node:fs';
import { cp, writeFile } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';
import { parseArgs } from 'node:util';
import { copySkillsWithRoot } from './lib/install.mjs';
import { cloneRelease } from './lib/release-source.mjs';
import { createPhaseGuardContent } from './lib/phase-guard-content.mjs';

const __dirname = dirname(fileURLToPath(import.meta.url));
const defaultPluginRoot = dirname(__dirname); // repository root when running from clone
const targetRoot = process.cwd();

const GITHUB_REPO = 'MageByte-Zero/spec-superflow';
const GITHUB_API_URL = `https://api.github.com/repos/${GITHUB_REPO}/releases/latest`;

// Directories needed by local installer-rewritten runtime commands.
const RUNTIME_DIRS = ['scripts', 'templates', 'dist', 'hooks'];

function ensureDir(dir) {
  if (!existsSync(dir)) mkdirSync(dir, { recursive: true });
}

async function fetchLatestTag() {
  const res = await fetch(GITHUB_API_URL);
  if (!res.ok) {
    throw new Error(`GitHub API failed: ${res.status} ${res.statusText}`);
  }
  const data = await res.json();
  if (!data.tag_name) {
    throw new Error('GitHub API response missing tag_name');
  }
  return data.tag_name;
}

/**
 * Recursively copy a directory.
 */
async function copyDir(src, dst) {
  if (!existsSync(src)) return 0;
  ensureDir(dst);
  const entries = readdirSync(src);
  for (const name of entries) {
    const srcPath = join(src, name);
    const dstPath = join(dst, name);
    const st = statSync(srcPath);
    if (st.isDirectory()) {
      await copyDir(srcPath, dstPath);
    } else {
      await cp(srcPath, dstPath, { force: true });
    }
  }
  return entries.length;
}

async function writePhaseGuard(targetRules) {
  ensureDir(targetRules);
  const content = createPhaseGuardContent({ platformId: 'cursor', format: 'mdc', alwaysApply: true });
  await writeFile(join(targetRules, 'phase-guard.mdc'), content, 'utf-8');
}

async function writeCursorHooks(hooksDir) {
  ensureDir(join(targetRoot, '.cursor'));
  const hooksJson = {
    hooks: [
      {
        event: 'sessionStart',
        command: `bash ${join(hooksDir, 'session-start')}`,
      },
    ],
  };
  await writeFile(
    join(targetRoot, '.cursor', 'hooks.json'),
    JSON.stringify(hooksJson, null, 2) + '\n',
    'utf-8',
  );
}

async function main() {
  const { values } = parseArgs({
    options: {
      local: { type: 'string' },
      tag: { type: 'string' },
    },
  });

  let pluginRoot = defaultPluginRoot;
  let stagingDir = null;
  let installedTag = null;

  if (values.local) {
    pluginRoot = resolve(values.local);
    console.log(`📁 Using local repo: ${pluginRoot}`);
  } else {
    installedTag = values.tag || await fetchLatestTag();
    console.log(`⬆️  Installing spec-superflow ${installedTag} ...`);
    ({ pluginRoot, stagingDir } = await cloneRelease(installedTag));
  }

  const sourceSkills = join(pluginRoot, 'skills');
  if (!existsSync(sourceSkills)) {
    console.error(`❌ skills/ directory not found at ${pluginRoot}`);
    if (stagingDir) rmSync(stagingDir, { recursive: true, force: true });
    process.exit(1);
  }

  // Target paths
  const targetPluginDir = join(targetRoot, '.cursor', 'spec-superflow');
  const targetSkills = join(targetRoot, '.cursor', 'skills');
  const targetRules = join(targetRoot, '.cursor', 'rules');
  const pluginRootAbs = resolve(targetPluginDir);

  try {
    // 1. Copy runtime dependencies to .cursor/spec-superflow/
    console.log('📋 Copying runtime dependencies...');
    for (const dir of RUNTIME_DIRS) {
      const src = join(pluginRoot, dir);
      const dst = join(targetPluginDir, dir);
      if (existsSync(src)) {
        const count = await copyDir(src, dst);
        console.log(`   ${dir}/ → ${dst} (${count} entries)`);
      } else {
        console.log(`   ${dir}/ — skipped (not found)`);
      }
    }
    await cp(join(pluginRoot, 'package.json'), join(targetPluginDir, 'package.json'), { force: true });

    // 2. Copy skills to .cursor/skills/ with CLAUDE_PLUGIN_ROOT replaced
    const count = await copySkillsWithRoot(sourceSkills, targetSkills, pluginRootAbs);
    console.log(`   skills/ → ${targetSkills} (${count} skills, paths rewritten)`);

    // 3. Write phase guard rule
    await writePhaseGuard(targetRules);
    console.log(`   phase guard → ${join(targetRules, 'phase-guard.mdc')}`);

    // 4. Write .cursor/hooks.json for session-start
    await writeCursorHooks(join(targetPluginDir, 'hooks'));
    console.log(`   hooks.json → ${join(targetRoot, '.cursor', 'hooks.json')}`);

    console.log(`\n✅ Cursor install complete:`);
    console.log(`   Plugin root: ${pluginRootAbs}`);
    if (installedTag) {
      console.log(`   Version:     ${installedTag}`);
    }
    console.log(`\nNext: open Cursor Agent and try "/workflow-start".`);
  } finally {
    if (stagingDir) {
      rmSync(stagingDir, { recursive: true, force: true });
    }
  }
}

main().catch(err => {
  console.error(`❌ ${err.message}`);
  process.exit(1);
});
