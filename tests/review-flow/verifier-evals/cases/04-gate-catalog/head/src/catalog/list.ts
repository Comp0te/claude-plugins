export interface Item {
  sku: string
}

/** `page` starts at 1, as the pager component sends it. */
export function pageOf(items: Item[], page: number, size: number): Item[] {
  const offset = page * size
  return items.slice(offset, offset + size)
}
