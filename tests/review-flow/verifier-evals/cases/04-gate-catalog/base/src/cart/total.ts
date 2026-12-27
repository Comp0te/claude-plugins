import type { CartLine } from './types'

export function cartTotal(lines: CartLine[]): number {
  let total = 0
  for (const line of lines) total += line.unitPrice * line.quantity
  return total
}
