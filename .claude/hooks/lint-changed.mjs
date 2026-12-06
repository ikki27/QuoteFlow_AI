// PostToolUse hook: po urejanju datoteke zažene linter samo za to datoteko.
// .py v backend/ -> ruff, .ts/.tsx/.js v frontend/ -> eslint. Ob napakah vrne kodo 2, da agent vidi izpis.
import { spawnSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import { join, relative, resolve } from 'node:path';

const root = resolve(process.env.CLAUDE_PROJECT_DIR || '.');
const input = JSON.parse(readFileSync(0, 'utf8') || '{}');
const file = input.tool_input?.file_path || input.tool_response?.filePath;
if (!file) process.exit(0);
const rel = relative(root, resolve(file)).replaceAll('\\', '/');

let cmd, args, cwd;
if (rel.startsWith('backend/') && rel.endsWith('.py')) {
  cwd = join(root, 'backend');
  const py = [join(cwd, '.venv', 'Scripts', 'python.exe'), join(cwd, '.venv', 'bin', 'python')].find(existsSync);
  [cmd, args] = py ? [py, ['-m', 'ruff', 'check', resolve(file)]] : ['ruff', ['check', resolve(file)]];
} else if (rel.startsWith('frontend/') && /\.(ts|tsx|js)$/.test(rel)) {
  cwd = join(root, 'frontend');
  const eslint = join(cwd, 'node_modules', 'eslint', 'bin', 'eslint.js');
  if (!existsSync(eslint)) process.exit(0);
  [cmd, args] = [process.execPath, [eslint, resolve(file)]];
} else process.exit(0);

const r = spawnSync(cmd, args, { cwd, encoding: 'utf8' });
if (r.status !== 0) {
  process.stderr.write(`Lint napake v ${rel}:\n${r.stdout || ''}${r.stderr || ''}`);
  process.exit(2);
}
