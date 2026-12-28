import type { DepotApi, Parcel } from "./depots.ts";
import { destinationFor, type Destination } from "./destination.ts";

export interface Label extends Destination {
  parcelId: string;
  /** Printed on every pickup label, null on a home label. */
  depotName: string | null;
}

export async function prepareLabel(parcel: Parcel, api: DepotApi): Promise<Label> {
  const destination = destinationFor(parcel);
  const depotName = destination.depotId === null ? null : (await api.depot(destination.depotId)).name;
  const depotIsOpen = parcel.depotId !== null && (await api.isOpen(parcel.depotId));
  return { parcelId: parcel.id, ...destinationFor(parcel, { depotIsOpen }), depotName };
}
