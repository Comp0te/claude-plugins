export interface Cart {
  id: string
  items: string[]
}

const rows = new Map<string, Cart>()

export const carts = {
  async list(): Promise<Cart[]> {
    return [...rows.values()].map((row) => structuredClone(row))
  },
  async remove(id: string): Promise<void> {
    rows.delete(id)
  },
  async add(id: string, item: string): Promise<void> {
    const row = rows.get(id) ?? { id, items: [] }
    row.items.push(item)
    rows.set(id, row)
  },
}
