import type { Item, SearchApi } from "./api.ts";

export type SearchStatus = "idle" | "loading" | "ready";

/** Holds the results of the most recent query the user typed. */
export class SearchStore {
  items: Item[] = [];
  status: SearchStatus = "idle";
  private latest = 0;
  private readonly api: SearchApi;

  constructor(api: SearchApi) {
    this.api = api;
  }

  async search(query: string): Promise<void> {
    const trimmed = query.trim();
    if (trimmed === "") {
      this.clear();
      return;
    }
    this.status = "loading";
    const ticket = ++this.latest;
    const results = await this.api.find(trimmed);
    if (ticket !== this.latest) return;
    this.items = results;
    this.status = "ready";
  }

  clear(): void {
    this.latest++;
    this.items = [];
    this.status = "idle";
  }
}
