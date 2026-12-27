#!/usr/bin/env bash
set -eu
mkdir -p src test
cat > package.json <<'SCAFFOLD_EOF'
{
  "name": "greeter",
  "private": true,
  "type": "module",
  "scripts": { "test": "node --test" }
}
SCAFFOLD_EOF

cat > src/greet.js <<'SCAFFOLD_EOF'
export function greet(name) {
  return `Hello ${name}`
}
SCAFFOLD_EOF

cat > test/greet.test.js <<'SCAFFOLD_EOF'
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { greet } from '../src/greet.js'

test('greets by name', () => {
  assert.equal(greet('Ada'), 'Hello Ada')
})
SCAFFOLD_EOF

git init -q
git add -A
git -c user.name=dev -c user.email=dev@example.com -c commit.gpgsign=false commit -qm "Initial import"
