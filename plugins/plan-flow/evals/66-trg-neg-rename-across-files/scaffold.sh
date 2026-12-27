#!/usr/bin/env bash
set -eu
mkdir -p src/admin src/mail src/users test
cat > package.json <<'SCAFFOLD_EOF'
{
  "name": "team-directory",
  "private": true,
  "type": "module",
  "scripts": { "test": "node --test" }
}
SCAFFOLD_EOF

cat > src/users/store.js <<'SCAFFOLD_EOF'
const rows = new Map([['1', { id: '1', name: 'Ada', email: 'ada@example.com' }]])

export async function getUser(id) {
  return rows.get(id) ?? null
}
SCAFFOLD_EOF

cat > src/users/profile.js <<'SCAFFOLD_EOF'
import { getUser } from './store.js'

export async function profileTitle(id) {
  const user = await getUser(id)
  return user ? user.name : 'Unknown user'
}
SCAFFOLD_EOF

cat > src/mail/welcome.js <<'SCAFFOLD_EOF'
import { getUser } from '../users/store.js'

export async function welcomeText(id) {
  const user = await getUser(id)
  return `Welcome, ${user.name}!`
}
SCAFFOLD_EOF

cat > src/admin/lookup.js <<'SCAFFOLD_EOF'
import { getUser } from '../users/store.js'

export async function lookupEmail(id) {
  const user = await getUser(id)
  return user?.email ?? null
}
SCAFFOLD_EOF

cat > test/users.test.js <<'SCAFFOLD_EOF'
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { lookupEmail } from '../src/admin/lookup.js'
import { welcomeText } from '../src/mail/welcome.js'
import { profileTitle } from '../src/users/profile.js'
import { getUser } from '../src/users/store.js'

test('finds a user by id', async () => {
  assert.equal((await getUser('1')).name, 'Ada')
})

test('callers read the same user', async () => {
  assert.equal(await profileTitle('1'), 'Ada')
  assert.equal(await welcomeText('1'), 'Welcome, Ada!')
  assert.equal(await lookupEmail('1'), 'ada@example.com')
})
SCAFFOLD_EOF

git init -q
git add -A
git -c user.name=dev -c user.email=dev@example.com -c commit.gpgsign=false commit -qm "Initial import"
