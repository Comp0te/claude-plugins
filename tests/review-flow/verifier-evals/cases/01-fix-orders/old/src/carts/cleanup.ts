import { sleep } from '../lib/sleep'
import { carts } from './store'

const GRACE_MS = 30_000

export async function removeEmptyCarts(): Promise<void> {
  const empty = (await carts.list()).filter((cart) => cart.items.length === 0)
  await sleep(GRACE_MS)
  for (const cart of empty) await carts.remove(cart.id)
}
