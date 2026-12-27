#!/usr/bin/env node
/**
 * GameBrain 60 — Zero-Dependency Static Code Craft Auditor CLI
 *
 * Scans Web/TS, Godot 4 (.gd), Unity (.cs), C++, or Lua game codebases against
 * the 60 AAA Invisible Game Design & Engineering Tricks using lexical comment &
 * string stripping, computes a 0-100 static heuristic Craft Score with file:line
 * evidence, flags anti-patterns, and routes agents to exact reference modules.
 *
 * NOTE: Static code heuristics cannot verify runtime feel. Pair with in-engine
 * behavioral verification cases (coyote timing, jump buffer, hitstop restore,
 * i-frame overlap) before shipping.
 *
 * Usage:
 *   node audit-game.mjs --path ./src --genre auto
 *   node audit-game.mjs --path ./my-godot-game --genre platformer --json
 */

import fs from 'node:fs';
import path from 'node:path';

const CODE_EXTS = new Set([
  '.ts',
  '.tsx',
  '.js',
  '.jsx',
  '.mjs',
  '.cjs',
  '.gd',
  '.cs',
  '.cpp',
  '.hpp',
  '.h',
  '.lua',
]);

const IGNORED_DIRS = new Set([
  'node_modules',
  '.git',
  'dist',
  'build',
  '.next',
  '.output',
  '.godot',
  'Library',
  'Temp',
  'obj',
  'bin',
  'coverage',
  '.wrangler',
  'skills',
]);

const CATALOG_PATH_RE =
  /(?:^|[\\/])(config|catalog|constants|i18n|messages|locale|locales|docs|fixtures|__mocks__)[\\/]/i;

const RUNTIME_LOOP_RE =
  /\b(_physics_process|_process|FixedUpdate|LateUpdate|Update|requestAnimationFrame|step\w*|tick\w*|simulate\w*|move_and_slide|CharacterBody2D|CharacterBody3D|Rigidbody|Rigidbody2D)\b/;

const IMPORT_EXPORT_ONLY_RE =
  /^\s*(?:import\b|export\s+(?:\*|\{[^}]*\})\s+from\b|from\s+["'])/;

const EXECUTABLE_TOKEN_RE =
  /[=<>+\-*/%?!]|(?:\b(?:var|let|const|func|function|def|float|double|int|bool|return|if|elif|else|while|for|match|switch|@export)\b)|(?:\.[A-Za-z_]\w*)|(?:\([A-Za-z0-9_.\s,*-]*\))/;

const TRICK_DETECTORS = [
  {
    num: '01',
    name: 'Favor the Shooter',
    module: 'references/02-combat-shooter-duel.md',
    genres: ['shooter'],
    patterns: [
      /\b(lagComp\w*|lag_comp\w*|rewind\w*|hurtboxHistory|hurtbox_history|snapshotHistory|snapshot_history|favorShooter|favor_shooter)\b/i,
    ],
  },
  {
    num: '02',
    name: 'Bullet Magnetism',
    module: 'references/02-combat-shooter-duel.md',
    genres: ['shooter'],
    patterns: [
      /\b(magnetism|aimAssist\w*|aim_assist\w*|bulletBend\w*|bullet_bend\w*|assistCone|assist_cone)\b/i,
    ],
  },
  {
    num: '03',
    name: 'Hit Confirmation',
    module: 'references/02-combat-shooter-duel.md',
    genres: ['shooter', 'action', 'roguelike'],
    patterns: [
      /\b(hitConfirm\w*|hit_confirm\w*|hitMarker\w*|hit_marker\w*|hitFlash\w*|hit_flash\w*|flashFrames|flash_frames|critSound|crit_sound|killConfirm\w*|kill_confirm\w*)\b/i,
    ],
  },
  {
    num: '04',
    name: 'Sound Occlusion',
    module: 'references/04-audio-ui-physics.md',
    genres: ['shooter', 'openworld'],
    patterns: [
      /\b(soundOcclusion|sound_occlusion|audioOcclusion|audio_occlusion|BiquadFilter|LowPassFilter|AudioEffectLowPassFilter)\b/i,
    ],
  },
  {
    num: '05',
    name: 'Audio Prioritization',
    module: 'references/04-audio-ui-physics.md',
    genres: ['shooter', 'action', 'roguelike'],
    patterns: [
      /\b(maxVoices|max_voices|audioPriority|audio_priority|voicePool|voice_pool|minIntervalMs|min_interval_ms|soundCooldown|sound_cooldown)\b/i,
    ],
  },
  {
    num: '06',
    name: 'Silhouette Readability',
    module: 'references/03-level-world-guidance.md',
    genres: ['platformer', 'action', 'shooter', 'openworld'],
    patterns: [
      /\b(rimLight\w*|rim_light\w*|outlineWidth|outline_width|silhouette\w*)\b/i,
    ],
  },
  {
    num: '07',
    name: 'Air Strafing',
    module: 'references/01-feel-movement-camera.md',
    genres: ['platformer', 'shooter'],
    patterns: [
      /\b(airAccel\w*|air_accel\w*|airControl\w*|air_control\w*|airStrafe\w*|air_strafe\w*|airDrag\w*|air_drag\w*)\b/i,
    ],
  },
  {
    num: '08',
    name: 'Momentum Preservation',
    module: 'references/01-feel-movement-camera.md',
    genres: ['platformer', 'racing', 'action'],
    patterns: [
      /\b(momentum\w*|excessFriction|excess_friction|platformVel\w*|platform_vel\w*|carrySpeed|carry_speed|preserveVel\w*|preserve_vel\w*)\b/i,
    ],
  },
  {
    num: '09',
    name: 'Coyote Time',
    module: 'references/01-feel-movement-camera.md',
    genres: ['platformer'],
    patterns: [/\b_?coyote\w*\b/i],
  },
  {
    num: '10',
    name: 'Input Buffering',
    module: 'references/01-feel-movement-camera.md',
    genres: ['platformer', 'action'],
    patterns: [
      /\b_?(jumpBuffer\w*|jump_buffer\w*|inputBuffer\w*|input_buffer\w*|actionBuffer\w*|action_buffer\w*|bufferTimer\w*|buffer_timer\w*)\b/i,
    ],
  },
  {
    num: '11',
    name: '40 Second Rule',
    module: 'references/03-level-world-guidance.md',
    genres: ['openworld'],
    patterns: [
      /\b(poiSpacing|poi_spacing|pointOfInterest|point_of_interest|landmarkDist\w*|landmark_dist\w*)\b/i,
    ],
  },
  {
    num: '12',
    name: 'Visual Weenies',
    module: 'references/03-level-world-guidance.md',
    genres: ['openworld', 'platformer'],
    patterns: [
      /\b(landmark\w*|weenie\w*|horizonBeacon|horizon_beacon|macroLandmark|macro_landmark)\b/i,
    ],
  },
  {
    num: '14',
    name: 'Weight Transfer',
    module: 'references/04-audio-ui-physics.md',
    genres: ['racing'],
    patterns: [
      /\b(weightTransfer|weight_transfer|frontLoad|front_load|rearLoad|rear_load|axleLoad|axle_load|chassisPitch|chassis_pitch)\b/i,
    ],
  },
  {
    num: '15',
    name: 'Drift Forgiveness',
    module: 'references/04-audio-ui-physics.md',
    genres: ['racing'],
    patterns: [
      /\b(driftCharge|drift_charge|slipAngle|slip_angle|driftForgive\w*|drift_forgive\w*|miniTurbo|mini_turbo|counterSteer|counter_steer)\b/i,
    ],
  },
  {
    num: '17',
    name: 'Systemic Interactions',
    module: 'references/03-level-world-guidance.md',
    genres: ['openworld', 'roguelike'],
    patterns: [
      /\b(elementReaction|element_reaction|systemic\w*|ignite\w*|conduct\w*|statusTag\w*|status_tag\w*)\b/i,
    ],
  },
  {
    num: '18',
    name: 'Diegetic UI',
    module: 'references/04-audio-ui-physics.md',
    genres: ['action', 'shooter', 'openworld', 'racing'],
    patterns: [
      /\b(diegetic\w*|worldSpaceHud|world_space_hud|chargeGlow|charge_glow|visorCrack|visor_crack)\b/i,
    ],
  },
  {
    num: '19',
    name: 'Audio Ducking',
    module: 'references/04-audio-ui-physics.md',
    genres: ['action', 'shooter', 'roguelike', 'racing'],
    patterns: [
      /\b(duckBus|duck_bus|audioDuck\w*|audio_duck\w*|sidechain\w*|bgmBus|bgm_bus)\b/i,
    ],
  },
  {
    num: '20',
    name: 'Loot Gradient',
    module: 'references/05-economy-loop-director.md',
    genres: ['roguelike', 'openworld'],
    patterns: [
      /\b(lootGradient|loot_gradient|dangerTier|danger_tier|zoneDropTable|zone_drop_table|rarityWeight\w*|rarity_weight\w*)\b/i,
    ],
  },
  {
    num: '22',
    name: 'Pity Timer',
    module: 'references/05-economy-loop-director.md',
    genres: ['roguelike'],
    patterns: [
      /\b(pity\w*|missStreak|miss_streak|hardCap|hard_cap|pseudoRandom|pseudo_random|prdConstant|prd_constant)\b/i,
    ],
  },
  {
    num: '23',
    name: 'Economy Sink',
    module: 'references/05-economy-loop-director.md',
    genres: ['roguelike', 'openworld'],
    patterns: [
      /\b(sinkCost|sink_cost|rerollCost|reroll_cost|removeCardCost|remove_card_cost|escalatingCost|escalating_cost|repairCost|repair_cost)\b/i,
    ],
  },
  {
    num: '25',
    name: 'Rubber Banding',
    module: 'references/05-economy-loop-director.md',
    genres: ['racing'],
    patterns: [
      /\b(rubberBand\w*|rubber_band\w*|catchUpMult|catch_up_mult|rankItemTable|rank_item_table)\b/i,
    ],
  },
  {
    num: '26',
    name: 'Oneshot Protection',
    module: 'references/02-combat-shooter-duel.md',
    genres: ['action', 'roguelike'],
    patterns: [
      /\b(oneshotProtection|oneshot_protection|ospArmed|osp_armed|clutchHp|clutch_hp|surviveAtOne|survive_at_one|mercyHp|mercy_hp)\b/i,
    ],
  },
  {
    num: '27',
    name: 'AI Director',
    module: 'references/05-economy-loop-director.md',
    genres: ['roguelike', 'shooter', 'openworld'],
    patterns: [
      /\b(aiDirector|ai_director|directorPhase|director_phase|playerStress|player_stress|sustainPeak|sustain_peak|relaxPhase|relax_phase)\b/i,
    ],
  },
  {
    num: '29',
    name: 'Hitstop',
    module: 'references/01-feel-movement-camera.md',
    genres: ['action', 'platformer', 'roguelike'],
    patterns: [
      /\b_?(hitstop\w*|hitStop\w*|hit_stop\w*|freezeTimer\w*|freeze_timer\w*|freezeFrames|freeze_frames)\b/i,
    ],
  },
  {
    num: '30',
    name: 'Screen Shake',
    module: 'references/01-feel-movement-camera.md',
    genres: ['action', 'platformer', 'shooter', 'roguelike', 'racing'],
    patterns: [
      /\b_?(trauma\w*|screenShake\w*|screen_shake\w*|cameraShake\w*|camera_shake\w*|shakeIntensity|shake_intensity)\b/i,
    ],
  },
  {
    num: '31',
    name: 'Juice (Multi-Channel Feedback)',
    module: 'references/01-feel-movement-camera.md',
    genres: ['action', 'platformer', 'shooter', 'roguelike', 'racing'],
    patterns: [
      /\b(ghostHp|ghost_hp|pitchJitter|pitch_jitter|playbackRate|pitch_scale|damagePopup|damage_popup|particleBurst|particle_burst)\b/i,
    ],
  },
  {
    num: '32',
    name: 'Squash and Stretch',
    module: 'references/01-feel-movement-camera.md',
    genres: ['platformer', 'action'],
    patterns: [
      /\b(squash\w*|stretch\w*|triggerLandSquash|trigger_land_squash)\b/i,
    ],
  },
  {
    num: '33',
    name: 'Variable Jump Height',
    module: 'references/01-feel-movement-camera.md',
    genres: ['platformer'],
    patterns: [
      /\b_?(fallGravity|fall_gravity|lowJumpGravity|low_jump_gravity|jumpCut\w*|jump_cut\w*|variableJump\w*|variable_jump\w*|jumpReleased|jump_released)\b/i,
    ],
  },
  {
    num: '34',
    name: 'Apex Hang',
    module: 'references/01-feel-movement-camera.md',
    genres: ['platformer'],
    patterns: [
      /\b_?(apexHang\w*|apex_hang\w*|apexThreshold|apex_threshold|inApex|in_apex|apexGravity\w*|apex_gravity\w*)\b/i,
    ],
  },
  {
    num: '35',
    name: 'Corner Correction',
    module: 'references/01-feel-movement-camera.md',
    genres: ['platformer'],
    patterns: [
      /\b_?(cornerCorrect\w*|corner_correct\w*|cornerNudge\w*|corner_nudge\w*|headBonk\w*|head_bonk\w*|ceilingNudge\w*|ceiling_nudge\w*)\b/i,
    ],
  },
  {
    num: '36',
    name: 'Camera Lookahead',
    module: 'references/01-feel-movement-camera.md',
    genres: ['platformer', 'shooter', 'racing'],
    patterns: [
      /\b_?(lookahead\w*|lookAhead\w*|look_ahead\w*|aimOffset|aim_offset|cameraLead|camera_lead)\b/i,
    ],
  },
  {
    num: '37',
    name: 'Camera Damping (dt-independent)',
    module: 'references/01-feel-movement-camera.md',
    genres: ['platformer', 'action', 'shooter', 'racing', 'openworld'],
    patterns: [
      /Math\.exp\s*\(\s*-|exp\s*\(\s*-.*(?:dt|delta)|smoothDamp|smooth_damp|cameraDamp\w*|camera_damp\w*/i,
    ],
  },
  {
    num: '41',
    name: 'Telegraphing',
    module: 'references/02-combat-shooter-duel.md',
    genres: ['action', 'roguelike', 'shooter'],
    patterns: [
      /\b_?(windup\w*|wind_up\w*|telegraph\w*|glintLead|glint_lead|attackPhase|attack_phase|intentWarning|intent_warning)\b/i,
    ],
  },
  {
    num: '42',
    name: 'Invincibility Frames',
    module: 'references/02-combat-shooter-duel.md',
    genres: ['action', 'platformer', 'roguelike'],
    patterns: [
      /\b_?(iframe\w*|iFrame\w*|i_frame\w*|invuln\w*|invincible\w*|mercyTimer|mercy_timer)\b/i,
    ],
  },
  {
    num: '43',
    name: 'Animation Cancelling',
    module: 'references/02-combat-shooter-duel.md',
    genres: ['action'],
    patterns: [
      /\b_?(cancelWindow|cancel_window|canCancel|can_cancel|dodgeCancel|dodge_cancel|hitCancel|hit_cancel)\b/i,
    ],
  },
  {
    num: '44',
    name: 'Dedicated Hitbox & Hit Dedup',
    module: 'references/02-combat-shooter-duel.md',
    genres: ['action', 'shooter'],
    patterns: [
      /\b_?(hitbox\w*|hitBox\w*|hit_box\w*|hitTargets|hit_targets|hitEntityIds|hit_entity_ids)\b/i,
    ],
  },
  {
    num: '45',
    name: 'Separate Hurtbox',
    module: 'references/02-combat-shooter-duel.md',
    genres: ['action', 'platformer', 'shooter'],
    patterns: [
      /\b_?(hurtbox\w*|hurtBox\w*|hurt_box\w*|isHurtboxActive|is_hurtbox_active)\b/i,
    ],
  },
  {
    num: '46',
    name: 'Hitstun & Anti-Stunlock',
    module: 'references/02-combat-shooter-duel.md',
    genres: ['action'],
    patterns: [
      /\b_?(hitstun\w*|hitStun\w*|hit_stun\w*|staggerTimer|stagger_timer|consecutiveStuns|consecutive_stuns)\b/i,
    ],
  },
  {
    num: '47',
    name: 'Super Armor & Poise',
    module: 'references/02-combat-shooter-duel.md',
    genres: ['action', 'roguelike'],
    patterns: [
      /\b_?(superArmor\w*|super_armor\w*|poise\w*|hyperArmor\w*|hyper_armor\w*|poiseBreak|poise_break)\b/i,
    ],
  },
  {
    num: '52',
    name: 'Gating & Softlock Safety',
    module: 'references/03-level-world-guidance.md',
    genres: ['openworld', 'platformer'],
    patterns: [
      /\b(verifyNoSoftlock|verify_no_softlock|gateRequirement|gate_requirement|unlockAbility|unlock_ability|abilityGate|ability_gate)\b/i,
    ],
  },
  {
    num: '55',
    name: 'Explicit Core Loop State',
    module: 'references/05-economy-loop-director.md',
    genres: [
      'roguelike',
      'action',
      'platformer',
      'shooter',
      'racing',
      'openworld',
    ],
    patterns: [
      /\b(coreLoop|core_loop|gameState|game_state|RUN_STATE|REWARD_CHOICE|ENCOUNTER)\b/i,
    ],
  },
  {
    num: '56',
    name: 'Persistent Meta Loop',
    module: 'references/05-economy-loop-director.md',
    genres: ['roguelike', 'openworld'],
    patterns: [
      /\b(metaUnlock\w*|meta_unlock\w*|metaProfile|meta_profile|persistentSave|persistent_save|unlockTree|unlock_tree)\b/i,
    ],
  },
];

const ANTI_PATTERNS = [
  {
    id: 'UNCLAMPED_DT_OR_FRAME_LERP',
    severity: 'HIGH',
    trick: '#37 Camera Damping / Universal Iron Law #1',
    pattern: /\+=\s*\([^)]+\)\s*\*\s*0?\.\d+\s*;/,
    message:
      'Detected possible frame-rate dependent lerp (`+= (target - cur) * 0.1`). Use `1 - Math.exp(-lambda * dt)` instead.',
  },
  {
    id: 'RAW_AUDIO_SPAM',
    severity: 'MEDIUM',
    trick: '#05 Audio Prioritization',
    pattern: /new\s+Audio\s*\([^)]*\)\s*\.play\s*\(/,
    message:
      'Detected unthrottled `new Audio(...).play()`. Use a voice-capped PriorityAudioPool with 45ms cooldown to prevent AoE clipping.',
  },
  {
    id: 'RANDOM_NO_PITY_CRIT',
    severity: 'LOW',
    trick: '#22 Pity Timer',
    pattern: /isCrit\s*=\s*Math\.random\s*\(\s*\)\s*</,
    message:
      'Detected raw memoryless `Math.random()` crit roll. Consider Pseudo-Random Distribution (PRD) or Pity Timer to eliminate dry streaks.',
  },
];

/**
 * Line-preserving lexical stripper: removes comments and string/prose contents
 * while preserving exact line numbers (`\n`) and executable `${...}` template
 * expressions so TODO comments, docs, and catalog copy cannot inflate scores.
 */
export function stripCommentsAndStrings(source, ext) {
  const lowerExt = (ext || '').toLowerCase();
  const hasSlashComments = lowerExt !== '.gd' && lowerExt !== '.lua';
  const hasHashComments = lowerExt === '.gd';
  const hasLuaComments = lowerExt === '.lua';
  const hasBackticks =
    lowerExt === '.ts' ||
    lowerExt === '.tsx' ||
    lowerExt === '.js' ||
    lowerExt === '.jsx' ||
    lowerExt === '.mjs' ||
    lowerExt === '.cjs';

  const out = [];
  const len = source.length;
  let i = 0;
  // Stack tracks template literal `${ ... }` nesting: each entry is open brace depth inside `${...}`
  const templateBraceStack = [];

  const pushSpace = (ch) => {
    out.push(ch === '\n' ? '\n' : ' ');
  };

  while (i < len) {
    const ch = source[i];
    const next = source[i + 1] ?? '';

    // 1. Slash comments: // and /* ... */
    if (hasSlashComments && ch === '/' && next === '/') {
      while (i < len && source[i] !== '\n') {
        out.push(' ');
        i++;
      }
      continue;
    }
    if (hasSlashComments && ch === '/' && next === '*') {
      out.push(' ', ' ');
      i += 2;
      while (i < len) {
        if (source[i] === '*' && source[i + 1] === '/') {
          out.push(' ', ' ');
          i += 2;
          break;
        }
        pushSpace(source[i]);
        i++;
      }
      continue;
    }

    // 2. Hash comments (#) & triple-quoted docstrings in GDScript (.gd)
    if (hasHashComments && ch === '#') {
      while (i < len && source[i] !== '\n') {
        out.push(' ');
        i++;
      }
      continue;
    }
    if (
      hasHashComments &&
      ((ch === '"' && source[i + 1] === '"' && source[i + 2] === '"') ||
        (ch === "'" && source[i + 1] === "'" && source[i + 2] === "'"))
    ) {
      const q = ch;
      out.push(' ', ' ', ' ');
      i += 3;
      while (i < len) {
        if (source[i] === q && source[i + 1] === q && source[i + 2] === q) {
          out.push(' ', ' ', ' ');
          i += 3;
          break;
        }
        pushSpace(source[i]);
        i++;
      }
      continue;
    }

    // 3. Lua comments: --[[ ... ]] and --
    if (hasLuaComments && ch === '-' && next === '-') {
      if (source[i + 2] === '[' && source[i + 3] === '[') {
        out.push(' ', ' ', ' ', ' ');
        i += 4;
        while (i < len) {
          if (source[i] === ']' && source[i + 1] === ']') {
            out.push(' ', ' ');
            i += 2;
            break;
          }
          pushSpace(source[i]);
          i++;
        }
      } else {
        while (i < len && source[i] !== '\n') {
          out.push(' ');
          i++;
        }
      }
      continue;
    }

    // 4. Quoted strings: "..." or '...'
    if (ch === '"' || ch === "'") {
      const quote = ch;
      out.push(quote);
      i++;
      while (i < len) {
        const c = source[i];
        if (c === '\\' && i + 1 < len) {
          pushSpace(c);
          pushSpace(source[i + 1]);
          i += 2;
          continue;
        }
        if (c === quote) {
          out.push(quote);
          i++;
          break;
        }
        if (c === '\n') {
          // Unterminated single-line string guard
          out.push('\n');
          i++;
          break;
        }
        out.push(' ');
        i++;
      }
      continue;
    }

    // 5. JS/TS template literals `...${expr}...`
    if (hasBackticks && ch === '`') {
      out.push('"');
      i++;
      while (i < len) {
        const c = source[i];
        if (c === '\\' && i + 1 < len) {
          pushSpace(c);
          pushSpace(source[i + 1]);
          i += 2;
          continue;
        }
        if (c === '`') {
          out.push('"');
          i++;
          break;
        }
        if (c === '$' && source[i + 1] === '{') {
          out.push(' ', '(');
          i += 2;
          templateBraceStack.push(1);
          break;
        }
        pushSpace(c);
        i++;
      }
      continue;
    }

    // Track braces when inside template `${ ... }` expression
    if (templateBraceStack.length > 0) {
      if (ch === '{') {
        templateBraceStack[templateBraceStack.length - 1]++;
        out.push(ch);
        i++;
        continue;
      }
      if (ch === '}') {
        const remaining = --templateBraceStack[templateBraceStack.length - 1];
        if (remaining === 0) {
          templateBraceStack.pop();
          out.push(')');
          i++;
          // Resume scanning the outer template literal prose
          while (i < len) {
            const c = source[i];
            if (c === '\\' && i + 1 < len) {
              pushSpace(c);
              pushSpace(source[i + 1]);
              i += 2;
              continue;
            }
            if (c === '`') {
              out.push('"');
              i++;
              break;
            }
            if (c === '$' && source[i + 1] === '{') {
              out.push(' ', '(');
              i += 2;
              templateBraceStack.push(1);
              break;
            }
            pushSpace(c);
            i++;
          }
          continue;
        }
      }
    }

    out.push(ch);
    i++;
  }

  return out.join('');
}

function isNonRuntimeCatalogFile(fullPath, strippedText) {
  if (!CATALOG_PATH_RE.test(fullPath)) return false;
  return !RUNTIME_LOOP_RE.test(strippedText);
}

function findCodeMatches(patterns, strippedLines, rawLines) {
  const matches = [];
  for (let idx = 0; idx < strippedLines.length; idx++) {
    const line = strippedLines[idx];
    if (!line || IMPORT_EXPORT_ONLY_RE.test(line)) continue;
    if (!EXECUTABLE_TOKEN_RE.test(line)) continue;
    if (patterns.some((re) => re.test(line))) {
      matches.push({
        line: idx + 1,
        snippet: (rawLines[idx] || '').trim().slice(0, 100),
      });
      if (matches.length >= 2) break;
    }
  }
  return matches;
}

function parseArgs(argv) {
  const args = { path: '.', genre: 'auto', json: false };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--path' && argv[i + 1]) args.path = argv[++i];
    else if (argv[i] === '--genre' && argv[i + 1])
      args.genre = argv[++i].toLowerCase();
    else if (argv[i] === '--json') args.json = true;
  }
  return args;
}

function collectFiles(rootDir) {
  const results = [];
  if (!fs.existsSync(rootDir)) return results;
  const stat = fs.statSync(rootDir);
  if (stat.isFile()) return [rootDir];

  function walk(dir) {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      if (IGNORED_DIRS.has(entry.name)) continue;
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) walk(full);
      else if (CODE_EXTS.has(path.extname(entry.name).toLowerCase())) {
        results.push(full);
      }
    }
  }
  walk(rootDir);
  return results;
}

function detectGenre(corpus) {
  const scores = {
    platformer: (
      corpus.match(
        /\b(jump|gravity|isGrounded|is_on_floor|platform|coyote|wallJump|wall_jump)\b/gi
      ) || []
    ).length,
    shooter: (
      corpus.match(
        /\b(bullet|projectile|ammo|muzzle|raycast|recoil|reload)\b/gi
      ) || []
    ).length,
    roguelike: (
      corpus.match(
        /\b(deck|relic|roguelike|pity|loot|shop|reroll|dungeon)\b/gi
      ) || []
    ).length,
    racing: (
      corpus.match(/\b(drift|steer|throttle|brake|lap|wheel|axle)\b/gi) || []
    ).length,
    action: (
      corpus.match(
        /\b(attack|boss|dodge|parry|hitstop|hitbox|combo|melee)\b/gi
      ) || []
    ).length,
    openworld: (
      corpus.match(
        /\b(biome|quest|landmark|npc|inventory|encumbrance|craft)\b/gi
      ) || []
    ).length,
  };
  let best = 'action';
  let bestScore = 0;
  for (const [g, sc] of Object.entries(scores)) {
    if (sc > bestScore) {
      best = g;
      bestScore = sc;
    }
  }
  return { genre: best, scores };
}

export function auditGameRepo(targetPath, requestedGenre = 'auto') {
  const resolvedRoot = path.resolve(targetPath);
  const files = collectFiles(resolvedRoot);
  const contents = [];
  let filesSkipped = 0;

  for (const f of files) {
    const raw = fs.readFileSync(f, 'utf8');
    const ext = path.extname(f).toLowerCase();
    const stripped = stripCommentsAndStrings(raw, ext);
    if (isNonRuntimeCatalogFile(f, stripped)) {
      filesSkipped++;
      continue;
    }
    contents.push({
      file: path.relative(resolvedRoot, f) || path.basename(f),
      raw,
      stripped,
      rawLines: raw.split(/\r?\n/),
      strippedLines: stripped.split(/\r?\n/),
    });
  }

  const fullCorpus = contents.map((c) => c.stripped).join('\n');
  const autoInfo = detectGenre(fullCorpus);
  const genre = requestedGenre === 'auto' ? autoInfo.genre : requestedGenre;

  const applicable = TRICK_DETECTORS.filter((d) => d.genres.includes(genre));
  const detected = [];
  const missing = [];

  for (const d of applicable) {
    const matchedFiles = [];
    const evidence = [];
    for (const c of contents) {
      const hits = findCodeMatches(d.patterns, c.strippedLines, c.rawLines);
      if (hits.length > 0) {
        matchedFiles.push(c.file);
        for (const h of hits) {
          if (evidence.length < 3) {
            evidence.push({
              file: c.file,
              line: h.line,
              snippet: h.snippet,
            });
          }
        }
      }
    }
    if (matchedFiles.length > 0) {
      detected.push({
        num: d.num,
        name: d.name,
        module: d.module,
        files: matchedFiles.slice(0, 3),
        evidence,
        verification: 'static-match-unverified-runtime',
      });
    } else {
      missing.push({
        num: d.num,
        name: d.name,
        module: d.module,
      });
    }
  }

  const warnings = [];
  for (const ap of ANTI_PATTERNS) {
    for (const c of contents) {
      const hits = findCodeMatches([ap.pattern], c.strippedLines, c.rawLines);
      if (hits.length > 0) {
        warnings.push({
          id: ap.id,
          severity: ap.severity,
          trick: ap.trick,
          file: c.file,
          line: hits[0].line,
          message: ap.message,
        });
        break;
      }
    }
  }

  const rawScore =
    applicable.length === 0
      ? 0
      : Math.round((detected.length / applicable.length) * 100);
  const penalty = warnings.reduce(
    (sum, w) =>
      sum + (w.severity === 'HIGH' ? 8 : w.severity === 'MEDIUM' ? 4 : 2),
    0
  );
  const score = Math.max(0, Math.min(100, rawScore - penalty));

  return {
    auditMode: 'static-heuristic',
    runtimeVerified: false,
    verificationNote:
      'Static code heuristic only (comments, docstrings, string literals & non-runtime catalogs excluded). Run in-engine behavioral verification tests to confirm actual feel.',
    targetPath: resolvedRoot,
    filesScanned: contents.length,
    filesSkipped,
    genre,
    genreDetectionScores: autoInfo.scores,
    score,
    detectedCount: detected.length,
    applicableCount: applicable.length,
    detected,
    missing,
    warnings,
  };
}

// CLI execution entry point
const isMain =
  process.argv[1] &&
  path.resolve(process.argv[1]) ===
    path.resolve(new URL(import.meta.url).pathname);

if (isMain) {
  const args = parseArgs(process.argv.slice(2));
  const report = auditGameRepo(args.path, args.genre);

  if (args.json) {
    console.log(JSON.stringify(report, null, 2));
  } else {
    console.log(
      '\n=== GameBrain 60 — Static Code Craft Audit (Runtime Unverified) ==='
    );
    console.log(`Target:  ${report.targetPath}`);
    console.log(
      `Files:   ${report.filesScanned} runtime code files scanned${report.filesSkipped > 0 ? ` (${report.filesSkipped} static config/catalog files skipped)` : ''}`
    );
    console.log(`Genre:   ${report.genre}`);
    console.log(
      `Score:   ${report.score}/100 (${report.detectedCount}/${report.applicableCount} applicable tricks found in executable code)`
    );

    if (report.detected.length > 0) {
      console.log('\n[STATIC CODE EVIDENCE — VERIFY IN ENGINE PLAYTEST]');
      for (const t of report.detected) {
        const loc = t.evidence?.[0]
          ? `${t.evidence[0].file}:${t.evidence[0].line}`
          : t.files.join(', ');
        console.log(`  ✓ #${t.num} ${t.name}  (${loc})`);
      }
    }

    if (report.missing.length > 0) {
      console.log(
        '\n[MISSING HIGH-IMPACT TRICKS — Load these GameBrain 60 references]'
      );
      for (const m of report.missing) {
        console.log(`  ✗ #${m.num} ${m.name}  -> ${m.module}`);
      }
    }

    if (report.warnings.length > 0) {
      console.log('\n[ANTI-PATTERN WARNINGS]');
      for (const w of report.warnings) {
        const loc = w.line ? `${w.file}:${w.line}` : w.file;
        console.log(`  ! [${w.severity}] ${loc} (${w.trick}): ${w.message}`);
      }
    }

    console.log(
      '\n[HONESTY NOTICE] Static code audit only (comments & string prose stripped).'
    );
    console.log(
      'Confirm actual game feel with behavioral checks (e.g. +65ms off-cliff coyote jump, -75ms jump buffer, hitstop restore).\n'
    );
  }
}
