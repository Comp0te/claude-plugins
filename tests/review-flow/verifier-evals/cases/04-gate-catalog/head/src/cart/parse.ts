import type { CartLine } from './types'

export function parseLine(raw: { sku: string; unit_price_cents: number; quantity: number }): CartLine {
  if (!Number.isInteger(raw.unit_price_cents) || !Number.isInteger(raw.quantity)) {
    throw new Error(`bad cart line ${raw.sku}`)
  }
  return { sku: raw.sku, unitPrice: raw.unit_price_cents, quantity: raw.quantity }
}
