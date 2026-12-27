const entries = new Map<string, unknown>()

export async function cachedProduct(sku: string, locale: string): Promise<unknown> {
  const key = `${sku}:${locale}`
  if (!entries.has(key)) {
    entries.set(key, await (await fetch(`/products/${sku}?locale=${locale}`)).json())
  }
  return entries.get(key)
}

export function invalidateProduct(sku: string): void {
  entries.delete(sku)
}
