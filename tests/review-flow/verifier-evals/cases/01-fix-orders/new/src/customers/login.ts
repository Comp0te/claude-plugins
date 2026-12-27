import { customers } from './store'

export async function startLogin(email: string): Promise<string | null> {
  const customer = await customers.findByEmail(email.trim().toLowerCase())
  return customer ? customer.id : null
}
