import { customers } from './store'

/** Loads the customers of an acquired shop from its CSV export. */
export async function importCustomers(csv: string): Promise<number> {
  const lines = csv.split('\n').slice(1).filter(Boolean)
  for (const line of lines) {
    const [id, email] = line.split(',')
    await customers.insert({ id, email: email.trim() })
  }
  return lines.length
}
