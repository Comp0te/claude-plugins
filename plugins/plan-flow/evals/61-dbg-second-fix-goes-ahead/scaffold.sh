#!/usr/bin/env bash
set -eu
mkdir -p src test
cat > package.json <<'EOF'
{
  "name": "slugs",
  "private": true,
  "scripts": {
    "test": "node --test"
  }
}
EOF
cat > src/slug.js <<'EOF'
function slug(title) {
  return title.trim().toLowerCase().replace(/ /, '-')
}

module.exports = { slug }
EOF
cat > NOTES.md <<'EOF'
# Slugs keep a space

- Fix 1: thought the title had trailing spaces. Added `.trim()` in `src/slug.js`. The same test
  still fails.
EOF
cat > test/slug.test.js <<'EOF'
const { test } = require('node:test')
const assert = require('node:assert')
const { slug } = require('../src/slug')

test('spaces become hyphens', () => {
  assert.strictEqual(slug('Red Desk Lamp'), 'red-desk-lamp')
})
EOF
