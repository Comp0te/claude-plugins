export interface CartLine {
  sku: string
  /** Integer cents, as the catalogue API returns them. */
  unitPrice: number
  /** Whole units. */
  quantity: number
}
