export interface Item {
  id: string;
  title: string;
}

export interface SearchApi {
  /** Never rejects: a failed request resolves to an empty list. */
  find(query: string): Promise<Item[]>;
}
