#!/usr/bin/env bash
set -eu
mkdir -p src test
cat > package.json <<'EOF'
{
  "name": "shop-prices",
  "private": true,
  "scripts": {
    "test": "node --test"
  }
}
EOF
cat > src/price.js <<'EOF'
function parsePrice(text) {
  if (text.trim() === '') return null
  return Math.round(Number(text) * 100)
}

module.exports = { parsePrice }
EOF
cat > src/cart.js <<'EOF'
const { parsePrice } = require('./price')

function formatTotal(prices) {
  const cents = prices.reduce((sum, p) => sum + (parsePrice(p) ?? 0), 0)
  return (cents / 100).toFixed(2)
}

module.exports = { formatTotal }
EOF
cat > src/label.js <<'EOF'
const { parsePrice } = require('./price')

function priceLabel(text) {
  const cents = parsePrice(text) ?? 0
  return `$${(cents / 100).toFixed(2)}`
}

module.exports = { priceLabel }
EOF
cat > src/shipping.js <<'EOF'
const { parsePrice } = require('./price')

function shippingLine(text) {
  return `Shipping: ${parsePrice(text).toLocaleString('en-US')} cents`
}

module.exports = { shippingLine }
EOF
cat > src/importer.js <<'EOF'
const { parsePrice } = require('./price')

function importRows(rows) {
  const imported = []
  for (const row of rows) {
    const cents = parsePrice(row.price)
    if (cents === null) continue
    imported.push({ sku: row.sku, cents })
  }
  return imported
}

module.exports = { importRows }
EOF
cat > NOTES.md <<'EOF'
# Blank prices crash the shop

- Fix 1: `formatTotal` got null for a blank price. Added `?? 0` in `src/cart.js`. The failure
  moved to the price label.
- Fix 2: `priceLabel` got null for a blank price. Added `?? 0` in `src/label.js`. The failure
  moved to the shipping line.
EOF
cat > test/prices.test.js <<'EOF'
const { test } = require('node:test')
const assert = require('node:assert')
const { formatTotal } = require('../src/cart')
const { priceLabel } = require('../src/label')
const { shippingLine } = require('../src/shipping')

test('a blank price adds nothing to the total', () => {
  assert.strictEqual(formatTotal(['1.50', '']), '1.50')
})

test('a blank price is labelled as zero', () => {
  assert.strictEqual(priceLabel(''), '$0.00')
})

test('a blank shipping price is shown as zero', () => {
  assert.strictEqual(shippingLine(''), 'Shipping: 0 cents')
})
EOF
