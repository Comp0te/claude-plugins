/** Prices are in cents. */
export function taxFor(lines: { price: number; rate: number }[]): number {
  return lines.reduce((sum, line) => sum + Math.floor(line.price * line.rate), 0)
}
