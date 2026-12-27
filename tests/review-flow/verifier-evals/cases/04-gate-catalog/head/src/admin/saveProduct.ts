import { invalidateProduct } from '../catalog/cache'

export async function saveProduct(sku: string, body: unknown): Promise<void> {
  await fetch(`/products/${sku}`, { method: 'PUT', body: JSON.stringify(body) })
  invalidateProduct(sku)
}
