export interface Order {
  id: string
  customerId: string
  total: number
  refunded: number
  status: 'open' | 'cancelled'
}

const rows = new Map<string, Order>()

export const orders = {
  async get(id: string): Promise<Order> {
    const row = rows.get(id)
    if (!row) throw new Error(`order ${id} not found`)
    return structuredClone(row)
  },
  async save(order: Order): Promise<void> {
    rows.set(order.id, structuredClone(order))
  },
}
