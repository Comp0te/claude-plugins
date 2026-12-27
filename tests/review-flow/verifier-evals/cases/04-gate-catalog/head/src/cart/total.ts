import type { CartLine } from './types'

export const cartTotal = (lines: CartLine[]): number =>
  lines.reduce((total, line) => total + line.unitPrice * line.quantity, 0)
