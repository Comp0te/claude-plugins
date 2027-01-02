import { totalWithCoupon, type Line } from "./cart";

export function payLabel(lines: Line[], couponCents: number): string {
  return `Pay ${(totalWithCoupon(lines, couponCents) / 100).toFixed(2)} EUR`;
}
