import assert from "node:assert/strict";
import { test } from "node:test";
import { Cache } from "../src/cache.ts";
import { forgetRate, rateFor, rememberRate } from "../src/rates.ts";
import { startSession, userFor } from "../src/session.ts";

test("keeps an entry for the given number of seconds", (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: 0 });
  const cache = new Cache<string>();
  cache.set("a", "one", 2);
  t.mock.timers.setTime(1_999);
  assert.equal(cache.get("a"), "one");
  t.mock.timers.setTime(2_000);
  assert.equal(cache.get("a"), undefined);
});

test("drops an expired entry when it is read", (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: 0 });
  const cache = new Cache<string>();
  cache.set("a", "one", 1);
  t.mock.timers.setTime(1_000);
  assert.equal(cache.size, 1);
  cache.get("a");
  assert.equal(cache.size, 0);
});

test("a rate lasts 15 seconds", (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: 0 });
  rememberRate("A/B", 2);
  t.mock.timers.setTime(14_999);
  assert.equal(rateFor("A/B"), 2);
  t.mock.timers.setTime(15_000);
  assert.equal(rateFor("A/B"), undefined);
});

test("a rate can be forgotten", () => {
  rememberRate("C/D", 3);
  forgetRate("C/D");
  assert.equal(rateFor("C/D"), undefined);
});

test("a deleted entry is gone", () => {
  const cache = new Cache<string>();
  cache.set("a", "one", 60);
  cache.delete("a");
  assert.equal(cache.get("a"), undefined);
});

test("an unknown token has no user", () => {
  assert.equal(userFor("missing"), undefined);
});

test("a session is still open after 29 minutes", (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: 0 });
  startSession("token", "user-1");
  t.mock.timers.setTime(29 * 60_000);
  assert.equal(userFor("token"), "user-1");
});
