#!/usr/bin/env bash
set -eu
mkdir -p src test
cat > package.json <<'SCAFFOLD_EOF'
{
  "name": "disk-report",
  "private": true,
  "type": "module",
  "scripts": { "test": "node --test" }
}
SCAFFOLD_EOF

cat > src/args.js <<'SCAFFOLD_EOF'
export function parseArgs(argv) {
  return { all: argv.includes('--all') }
}
SCAFFOLD_EOF

cat > src/scan.js <<'SCAFFOLD_EOF'
const DISKS = [
  { name: 'root', used: 40, size: 100, hidden: false },
  { name: 'data', used: 90, size: 200, hidden: false },
  { name: 'swap', used: 1, size: 8, hidden: true },
]

export function scan({ all }) {
  return DISKS.filter((disk) => all || !disk.hidden)
}
SCAFFOLD_EOF

cat > src/format.js <<'SCAFFOLD_EOF'
export function formatDisks(disks) {
  return disks.map((disk) => `${disk.name}: ${disk.used}/${disk.size} GB`).join('\n')
}
SCAFFOLD_EOF

cat > src/cli.js <<'SCAFFOLD_EOF'
import { parseArgs } from './args.js'
import { formatDisks } from './format.js'
import { scan } from './scan.js'

export function run(argv) {
  const args = parseArgs(argv)
  return formatDisks(scan(args))
}
SCAFFOLD_EOF

cat > README.md <<'SCAFFOLD_EOF'
# disk-report

- `--all`: include hidden disks
SCAFFOLD_EOF

cat > test/cli.test.js <<'SCAFFOLD_EOF'
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { run } from '../src/cli.js'

test('prints visible disks', () => {
  assert.equal(run([]), 'root: 40/100 GB\ndata: 90/200 GB')
})
SCAFFOLD_EOF

git init -q
git add -A
git -c user.name=dev -c user.email=dev@example.com -c commit.gpgsign=false commit -qm "Initial import"
