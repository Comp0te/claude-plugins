export interface Line {
  cents: number;
  quantity: number;
}

export function subtotal(lines: Line[]): number {
  return lines.reduce((sum, line) => sum + line.cents * line.quantity, 0);
}

/** What the customer pays once a fixed-amount coupon is applied. */
export function totalWithCoupon(lines: Line[], couponCents: number): number {
  return subtotal(lines) - couponCents;
}
