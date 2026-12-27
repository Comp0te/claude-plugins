import { customers } from './store'

export async function signUp(email: string): Promise<void> {
  await customers.insert({ id: crypto.randomUUID(), email: email.trim().toLowerCase() })
}
