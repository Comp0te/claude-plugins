export interface Customer {
  id: string
  email: string
}

const rows: Customer[] = []

export const customers = {
  async insert(customer: Customer): Promise<void> {
    rows.push(customer)
  },
  async findByEmail(email: string): Promise<Customer | undefined> {
    return rows.find((row) => row.email === email)
  },
}
