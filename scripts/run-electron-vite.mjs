import { spawn } from 'node:child_process'
import { statSync } from 'node:fs'
import { join } from 'node:path'
import process from 'node:process'

const command = process.argv[2] ?? 'dev'
const extraArgs = process.argv.slice(3)

function isLinuxSandboxConfigured() {
  try {
    const helper = statSync(join('node_modules', 'electron', 'dist', 'chrome-sandbox'))
    return helper.uid === 0 && (helper.mode & 0o4000) !== 0
  } catch {
    return false
  }
}

// On Linux, Chromium aborts at startup if its SUID sandbox helper is present
// but not owned by root with mode 4755. npm-installed Electron binaries are
// user-owned, so development runs need --noSandbox unless the helper has been
// configured system-wide.
if (process.platform === 'linux' && !isLinuxSandboxConfigured()) {
  extraArgs.push('--noSandbox')
}

const binary = join(
  'node_modules',
  '.bin',
  process.platform === 'win32' ? 'electron-vite.cmd' : 'electron-vite',
)
const child = spawn(binary, [command, ...extraArgs], {
  stdio: 'inherit',
  shell: process.platform === 'win32',
})

child.on('exit', (code, signal) => {
  process.exit(code ?? (signal ? 1 : 0))
})
