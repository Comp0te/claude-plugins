import assert from "node:assert/strict";
import { test } from "node:test";
import type { DepotApi, Parcel } from "../src/depots.ts";
import { destinationFor } from "../src/destination.ts";
import { prepareLabel } from "../src/prepare-label.ts";

const parcel = (over: Partial<Parcel> = {}): Parcel => ({ id: "p-1", homeAddress: "1 High St", depotId: null, ...over });
const api = (open: boolean): DepotApi => ({
  depot: async (id) => ({ id, name: "North depot" }),
  isOpen: async () => open,
});

test("a closed depot falls back to the home address", () => {
  assert.equal(destinationFor(parcel({ depotId: "d-1" })).kind, "home");
});

test("an open depot gets a pickup destination", () => {
  assert.deepEqual(destinationFor(parcel({ depotId: "d-1" }), { depotIsOpen: true }), {
    kind: "pickup",
    address: null,
    depotId: "d-1",
  });
});

test("prepares a home label", async () => {
  const label = await prepareLabel(parcel(), api(true));
  assert.deepEqual(label, { parcelId: "p-1", kind: "home", address: "1 High St", depotId: null, depotName: null });
});

test("prepares a home label while the depot is closed", async () => {
  const label = await prepareLabel(parcel({ depotId: "d-1" }), api(false));
  assert.equal(label.kind, "home");
  assert.equal(label.address, "1 High St");
});

test("prepares a pickup label for an open depot", async () => {
  const label = await prepareLabel(parcel({ depotId: "d-1" }), api(true));
  assert.equal(label.kind, "pickup");
  assert.equal(label.depotId, "d-1");
});
