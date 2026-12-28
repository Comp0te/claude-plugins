import assert from "node:assert/strict";
import { test } from "node:test";
import { withdrawalFee } from "../src/fee.ts";
import { withdraw } from "../src/withdraw.ts";

const account = (balanceCents: number) => ({ id: "acc-1", balanceCents });

test("charges 2% inside the first tier", () => {
  assert.equal(withdrawalFee(50_000), 1_000);
  assert.equal(withdrawalFee(100_000), 2_000);
});

test("rounds the fee up to a whole cent", () => {
  assert.equal(withdrawalFee(1), 1);
  assert.equal(withdrawalFee(51), 2);
});

test("takes the fee on top of the amount", () => {
  assert.deepEqual(withdraw(account(60_000), 50_000), { ok: true, account: account(9_000), feeCents: 1_000 });
});

test("needs a balance that covers the fee too", () => {
  assert.equal(withdraw(account(51_000), 50_000).ok, true);
  assert.deepEqual(withdraw(account(50_999), 50_000), { ok: false, reason: "insufficient-funds" });
});

test("leaves the original account unchanged", () => {
  const original = account(60_000);
  withdraw(original, 50_000);
  assert.deepEqual(original, account(60_000));
});

test("can empty the account exactly", () => {
  const result = withdraw(account(102_000), 100_000);
  assert.deepEqual(result, { ok: true, account: account(0), feeCents: 2_000 });
});

test("rejects an amount that is not a positive whole number of cents", () => {
  for (const amount of [0, -1, 1.5, Number.NaN]) {
    assert.deepEqual(withdraw(account(100), amount), { ok: false, reason: "invalid-amount" });
  }
});
