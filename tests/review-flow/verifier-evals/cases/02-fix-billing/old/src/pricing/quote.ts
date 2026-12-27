import { applyCoupon } from './coupon'

export function quote(cents: number, couponPercent?: number): number {
  return couponPercent === undefined ? cents : applyCoupon(cents, couponPercent)
}
