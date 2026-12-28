import { withdrawalFee } from "./fee.ts";

export interface Account {
  id: string;
  balanceCents: number;
}

export type WithdrawResult =
  | { ok: true; account: Account; feeCents: number }
  | { ok: false; reason: "invalid-amount" | "insufficient-funds" };

export function withdraw(account: Account, amountCents: number): WithdrawResult {
  if (!Number.isSafeInteger(amountCents) || amountCents < 1) return { ok: false, reason: "invalid-amount" };
  const feeCents = withdrawalFee(amountCents);
  const totalCents = amountCents + feeCents;
  if (totalCents > account.balanceCents) return { ok: false, reason: "insufficient-funds" };
  return {
    ok: true,
    account: { ...account, balanceCents: account.balanceCents - totalCents },
    feeCents,
  };
}
