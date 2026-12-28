export interface Parcel {
  id: string;
  homeAddress: string;
  /** Depot the customer chose, null for home delivery. */
  depotId: string | null;
}
