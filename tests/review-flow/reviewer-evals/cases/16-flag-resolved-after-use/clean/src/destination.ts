import type { Parcel } from "./depots.ts";

export type LabelKind = "home" | "pickup";

export interface Destination {
  kind: LabelKind;
  /** Street address for a home label, null for a pickup label. */
  address: string | null;
  /** Set for a pickup label only. */
  depotId: string | null;
}

/** A parcel sent to a depot falls back to the home address while the depot is closed. */
export function destinationFor(parcel: Parcel, { depotIsOpen = false } = {}): Destination {
  if (parcel.depotId !== null && depotIsOpen) {
    return { kind: "pickup", address: null, depotId: parcel.depotId };
  }
  return { kind: "home", address: parcel.homeAddress, depotId: null };
}
