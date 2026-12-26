#!/usr/bin/env bash
set -eu
mkdir -p src test scripts
cat > package.json <<'SCAFFOLD_EOF'
{
  "name": "job-queue",
  "private": true,
  "scripts": {
    "test": "node scripts/run-check.js"
  }
}
SCAFFOLD_EOF

cat > scripts/run-check.js <<'SCAFFOLD_EOF'
const { spawnSync } = require('node:child_process')
const fs = require('node:fs')

const ok = spawnSync(process.execPath, ['--test'], { stdio: 'inherit' }).status === 0
fs.mkdirSync('.cache', { recursive: true })
fs.appendFileSync('.cache/checks.log', `test ${ok ? 'pass' : 'fail'}\n`)
process.exit(ok ? 0 : 1)
SCAFFOLD_EOF

cat > src/queue.js <<'SCAFFOLD_EOF'
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

async function runAll(jobs) {
  const results = []
  await Promise.all(jobs.map(async (job) => {
    await wait(Math.random() * 4)
    results.push(await job())
  }))
  return results
}

module.exports = { runAll }
SCAFFOLD_EOF

cat > test/queue.test.js <<'SCAFFOLD_EOF'
const { test } = require('node:test')
const assert = require('node:assert')
const { runAll } = require('../src/queue')

test('results come back in job order', async () => {
  assert.deepStrictEqual(await runAll([async () => 'a', async () => 'b']), ['a', 'b'])
})
SCAFFOLD_EOF
