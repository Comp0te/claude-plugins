import { BASIS_POINTS, TIERS } from "./tiers.ts";

/** Fee in cents for a withdrawal, rounded up to a whole cent. */
export function withdrawalFee(amountCents: number): number {
  let scaled = 0;
  let from = 0;
  for (const tier of TIERS) {
    if (amountCents <= from) break;
    scaled += (Math.min(amountCents, tier.upToCents) - from) * tier.basisPoints;
    from = tier.upToCents;
  }
  return Math.ceil(scaled / BASIS_POINTS);
}
