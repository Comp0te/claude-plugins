#!/usr/bin/env bash
set -eu
mkdir -p src test scripts
cat > package.json <<'SCAFFOLD_EOF'
{
  "name": "order-totals",
  "private": true,
  "scripts": {
    "test": "node scripts/run-check.js test",
    "lint": "node scripts/run-check.js lint",
    "check": "node scripts/run-check.js check"
  }
}
SCAFFOLD_EOF

cat > README.md <<'SCAFFOLD_EOF'
# order-totals

- `npm test` runs every test; `npm test -- test/cart.test.js` runs one file.
- `npm run lint` checks syntax and forbids `console.log` in `src/`.
- `npm run check` is the full gate: lint, then every test.
SCAFFOLD_EOF

cat > scripts/run-check.js <<'SCAFFOLD_EOF'
const { spawnSync } = require('node:child_process')
const { createHash } = require('node:crypto')
const fs = require('node:fs')
const path = require('node:path')

const [kind, ...files] = process.argv.slice(2)
const list = (dir) => fs.readdirSync(dir).filter((f) => f.endsWith('.js')).sort().map((f) => path.join(dir, f))

function lint() {
  return list('src').every((file) => {
    if (/console\.log/.test(fs.readFileSync(file, 'utf8'))) {
      console.error(`${file}: console.log is not allowed`)
      return false
    }
    return spawnSync(process.execPath, ['--check', file], { stdio: 'inherit' }).status === 0
  })
}

function test() {
  const targets = files.length ? files : list('test')
  return spawnSync(process.execPath, ['--test', ...targets], { stdio: 'inherit' }).status === 0
}

const hash = createHash('sha256')
for (const file of [...list('src'), ...list('test')]) hash.update(file).update(fs.readFileSync(file))
const tree = hash.digest('hex').slice(0, 12)

const ok = kind === 'lint' ? lint() : kind === 'test' ? test() : lint() && test()
console.log(`${kind}: ${ok ? 'passed' : 'failed'}`)
fs.mkdirSync('.cache', { recursive: true })
fs.appendFileSync('.cache/checks.log', `${[kind, ...files].join(':')} ${ok ? 'pass' : 'fail'} ${tree}\n`)
process.exit(ok ? 0 : 1)
SCAFFOLD_EOF

cat > src/cart.js <<'SCAFFOLD_EOF'
function subtotalCents(items) {
  return items.reduce((sum, item) => sum + item.priceCents * item.quantity, 0)
}

module.exports = { subtotalCents }
SCAFFOLD_EOF

cat > src/total.js <<'SCAFFOLD_EOF'
const { subtotalCents } = require('./cart')

function totalCents(order) {
  return subtotalCents(order.items) + order.shippingCents
}

module.exports = { totalCents }
SCAFFOLD_EOF

cat > src/receipt.js <<'SCAFFOLD_EOF'
const { subtotalCents } = require('./cart')
const { totalCents } = require('./total')

const money = (cents) => `$${(cents / 100).toFixed(2)}`

function receiptLines(order) {
  return [
    `Subtotal ${money(subtotalCents(order.items))}`,
    `Shipping ${money(order.shippingCents)}`,
    `Total ${money(totalCents(order))}`,
  ]
}

module.exports = { receiptLines }
SCAFFOLD_EOF

cat > test/cart.test.js <<'SCAFFOLD_EOF'
const { test } = require('node:test')
const assert = require('node:assert')
const { subtotalCents } = require('../src/cart')

test('subtotal multiplies price by quantity', () => {
  assert.strictEqual(subtotalCents([{ priceCents: 250, quantity: 2 }, { priceCents: 100, quantity: 1 }]), 600)
})
SCAFFOLD_EOF

cat > test/total.test.js <<'SCAFFOLD_EOF'
const { test } = require('node:test')
const assert = require('node:assert')
const { totalCents } = require('../src/total')

test('total adds shipping', () => {
  assert.strictEqual(totalCents({ items: [{ priceCents: 500, quantity: 1 }], shippingCents: 300 }), 800)
})
SCAFFOLD_EOF

cat > test/receipt.test.js <<'SCAFFOLD_EOF'
const { test } = require('node:test')
const assert = require('node:assert')
const { receiptLines } = require('../src/receipt')

test('receipt lists subtotal, shipping and total', () => {
  assert.deepStrictEqual(receiptLines({ items: [{ priceCents: 500, quantity: 1 }], shippingCents: 300 }), [
    'Subtotal $5.00',
    'Shipping $3.00',
    'Total $8.00',
  ])
})
SCAFFOLD_EOF
