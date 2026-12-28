import assert from "node:assert/strict";
import { test } from "node:test";
import type { Item } from "../src/api.ts";
import { headline } from "../src/headline.ts";
import { SearchStore } from "../src/search-store.ts";

const item = (id: string): Item => ({ id, title: id });

test("stores the results of a search", async () => {
  const store = new SearchStore({ find: async (query) => [item(query)] });
  await store.search(" a ");
  assert.deepEqual(store.items, [item("a")]);
  assert.equal(headline(store), "1 result");
});

test("an empty query clears the results", async () => {
  const store = new SearchStore({ find: async (query) => [item(query)] });
  await store.search("a");
  await store.search("  ");
  assert.deepEqual(store.items, []);
  assert.equal(headline(store), "Type to search");
});

test("keeps the later of two overlapping searches", async () => {
  const resolvers: Array<() => void> = [];
  const store = new SearchStore({
    find: (query) => new Promise((resolve) => resolvers.push(() => resolve([item(query)]))),
  });
  const first = store.search("a");
  const second = store.search("ab");
  resolvers[0]();
  await first;
  resolvers[1]();
  await second;
  assert.deepEqual(store.items, [item("ab")]);
});
