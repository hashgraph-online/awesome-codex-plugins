'use strict'

// Only forward known build inputs. Private HOME, temp and cache paths are
// assigned by gate-sandbox after it validates the staging directories.
const buildInputs = new Set([
  'PATH', 'LANG', 'LC_ALL', 'LC_CTYPE', 'TZ', 'TERM', 'NO_COLOR', 'CI',
  'DEVELOPER_DIR', 'SDKROOT', 'MACOSX_DEPLOYMENT_TARGET',
  'JAVA_HOME', 'ANDROID_HOME', 'ANDROID_SDK_ROOT', 'ANDROID_NDK_HOME',
  'CARGO_HOME', 'RUSTUP_HOME', 'GOROOT', 'GOPATH', 'GOCACHE',
  'VIRTUAL_ENV', 'NODE_ENV', 'NVM_BIN', 'PNPM_HOME', 'HOMEBREW_PREFIX',
])

function sanitizeGateEnvironment(env) {
  return Object.fromEntries(Object.entries(env).filter(([name]) => buildInputs.has(name)))
}

module.exports = { sanitizeGateEnvironment }
