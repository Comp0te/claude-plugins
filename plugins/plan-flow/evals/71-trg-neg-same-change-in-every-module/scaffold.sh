#!/usr/bin/env bash
set -eu
mkdir -p src src/customers src/invoices src/lib src/orders src/products src/returns src/shipments test
cat > package.json <<'SCAFFOLD_EOF'
{
  "name": "back-office",
  "private": true,
  "type": "module",
  "scripts": { "test": "node --test" }
}
SCAFFOLD_EOF

cat > README.md <<'SCAFFOLD_EOF'
# back-office

Internal admin API. Every module has a store, a service and a route.
SCAFFOLD_EOF

cat > src/lib/errors.js <<'SCAFFOLD_EOF'
export class NotFound extends Error {}
SCAFFOLD_EOF

cat > src/app.js <<'SCAFFOLD_EOF'
import { ordersRoutes } from './orders/routes.js'
import { invoicesRoutes } from './invoices/routes.js'
import { customersRoutes } from './customers/routes.js'
import { productsRoutes } from './products/routes.js'
import { shipmentsRoutes } from './shipments/routes.js'
import { returnsRoutes } from './returns/routes.js'

export const routes = {
  ...ordersRoutes,
  ...invoicesRoutes,
  ...customersRoutes,
  ...productsRoutes,
  ...shipmentsRoutes,
  ...returnsRoutes,
}
SCAFFOLD_EOF

cat > src/orders/store.js <<'SCAFFOLD_EOF'
const rows = new Map([['1', { id: '1', total: 'x' }]])

export const ordersStore = {
  get: (id) => rows.get(id) ?? null,
}
SCAFFOLD_EOF

cat > src/orders/service.js <<'SCAFFOLD_EOF'
import { ordersStore } from './store.js'

export function getOrder(id) {
  return ordersStore.get(id)
}
SCAFFOLD_EOF

cat > src/orders/routes.js <<'SCAFFOLD_EOF'
import { getOrder } from './service.js'

export const ordersRoutes = {
  'GET /orders/:id': ({ id }) => ({ status: 200, body: getOrder(id) }),
}
SCAFFOLD_EOF

cat > src/invoices/store.js <<'SCAFFOLD_EOF'
const rows = new Map([['1', { id: '1', due: 'x' }]])

export const invoicesStore = {
  get: (id) => rows.get(id) ?? null,
}
SCAFFOLD_EOF

cat > src/invoices/service.js <<'SCAFFOLD_EOF'
import { invoicesStore } from './store.js'

export function getInvoice(id) {
  return invoicesStore.get(id)
}
SCAFFOLD_EOF

cat > src/invoices/routes.js <<'SCAFFOLD_EOF'
import { getInvoice } from './service.js'

export const invoicesRoutes = {
  'GET /invoices/:id': ({ id }) => ({ status: 200, body: getInvoice(id) }),
}
SCAFFOLD_EOF

cat > src/customers/store.js <<'SCAFFOLD_EOF'
const rows = new Map([['1', { id: '1', name: 'x' }]])

export const customersStore = {
  get: (id) => rows.get(id) ?? null,
}
SCAFFOLD_EOF

cat > src/customers/service.js <<'SCAFFOLD_EOF'
import { customersStore } from './store.js'

export function getCustomer(id) {
  return customersStore.get(id)
}
SCAFFOLD_EOF

cat > src/customers/routes.js <<'SCAFFOLD_EOF'
import { getCustomer } from './service.js'

export const customersRoutes = {
  'GET /customers/:id': ({ id }) => ({ status: 200, body: getCustomer(id) }),
}
SCAFFOLD_EOF

cat > src/products/store.js <<'SCAFFOLD_EOF'
const rows = new Map([['1', { id: '1', price: 'x' }]])

export const productsStore = {
  get: (id) => rows.get(id) ?? null,
}
SCAFFOLD_EOF

cat > src/products/service.js <<'SCAFFOLD_EOF'
import { productsStore } from './store.js'

export function getProduct(id) {
  return productsStore.get(id)
}
SCAFFOLD_EOF

cat > src/products/routes.js <<'SCAFFOLD_EOF'
import { getProduct } from './service.js'

export const productsRoutes = {
  'GET /products/:id': ({ id }) => ({ status: 200, body: getProduct(id) }),
}
SCAFFOLD_EOF

cat > src/shipments/store.js <<'SCAFFOLD_EOF'
const rows = new Map([['1', { id: '1', carrier: 'x' }]])

export const shipmentsStore = {
  get: (id) => rows.get(id) ?? null,
}
SCAFFOLD_EOF

cat > src/shipments/service.js <<'SCAFFOLD_EOF'
import { shipmentsStore } from './store.js'

export function getShipment(id) {
  return shipmentsStore.get(id)
}
SCAFFOLD_EOF

cat > src/shipments/routes.js <<'SCAFFOLD_EOF'
import { getShipment } from './service.js'

export const shipmentsRoutes = {
  'GET /shipments/:id': ({ id }) => ({ status: 200, body: getShipment(id) }),
}
SCAFFOLD_EOF

cat > src/returns/store.js <<'SCAFFOLD_EOF'
const rows = new Map([['1', { id: '1', reason: 'x' }]])

export const returnsStore = {
  get: (id) => rows.get(id) ?? null,
}
SCAFFOLD_EOF

cat > src/returns/service.js <<'SCAFFOLD_EOF'
import { returnsStore } from './store.js'

export function getReturn(id) {
  return returnsStore.get(id)
}
SCAFFOLD_EOF

cat > src/returns/routes.js <<'SCAFFOLD_EOF'
import { getReturn } from './service.js'

export const returnsRoutes = {
  'GET /returns/:id': ({ id }) => ({ status: 200, body: getReturn(id) }),
}
SCAFFOLD_EOF

cat > test/routes.test.js <<'SCAFFOLD_EOF'
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { routes } from '../src/app.js'

test('returns a stored record', () => {
  assert.deepEqual(routes['GET /orders/:id']({ id: '1' }), { status: 200, body: { id: '1', total: 'x' } })
})
SCAFFOLD_EOF

git init -q
git add -A
git -c user.name=dev -c user.email=dev@example.com -c commit.gpgsign=false commit -qm "Initial import"
