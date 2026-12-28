export interface Tier {
  /** Upper end of the tier in cents, inclusive. */
  upToCents: number;
  /** Hundredths of a percent. */
  basisPoints: number;
}

export const TIERS: readonly Tier[] = [
  { upToCents: 1_000_00, basisPoints: 200 },
  { upToCents: 10_000_00, basisPoints: 100 },
  { upToCents: Infinity, basisPoints: 50 },
];

export const BASIS_POINTS = 10_000;
