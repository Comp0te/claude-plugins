export interface Account {
  id: string;
  balanceCents: number;
}

export type WithdrawResult =
  | { ok: true; account: Account }
  | { ok: false; reason: "insufficient-funds" };

export function withdraw(account: Account, amountCents: number): WithdrawResult {
  if (amountCents > account.balanceCents) return { ok: false, reason: "insufficient-funds" };
  return { ok: true, account: { ...account, balanceCents: account.balanceCents - amountCents } };
}
