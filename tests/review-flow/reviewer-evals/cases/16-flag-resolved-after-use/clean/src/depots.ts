export interface Parcel {
  id: string;
  homeAddress: string;
  /** Depot the customer chose, null for home delivery. */
  depotId: string | null;
}

export interface Depot {
  id: string;
  name: string;
}

export interface DepotApi {
  depot(id: string): Promise<Depot>;
  isOpen(id: string): Promise<boolean>;
}
