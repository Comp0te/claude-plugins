import { BASIS_POINTS, TIERS } from "./tiers.ts";

/** Fee in cents for a withdrawal, rounded up to a whole cent. */
export function withdrawalFee(amountCents: number): number {
  const tier = TIERS.find((candidate) => amountCents <= candidate.upToCents)!;
  return Math.ceil((amountCents * tier.basisPoints) / BASIS_POINTS);
}
