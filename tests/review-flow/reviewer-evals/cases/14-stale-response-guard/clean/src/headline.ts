import type { SearchStore } from "./search-store.ts";

/** The line shown above the result list. */
export function headline(store: SearchStore): string {
  if (store.status === "idle") return "Type to search";
  if (store.status === "loading") return "Searching…";
  if (store.items.length === 0) return "Nothing found";
  return store.items.length === 1 ? "1 result" : `${store.items.length} results`;
}
