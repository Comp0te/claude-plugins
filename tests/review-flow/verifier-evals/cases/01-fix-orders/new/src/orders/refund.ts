import { ledger } from './ledger'
import { orders } from './store'

export async function refundOrder(orderId: string, amount: number): Promise<void> {
  const order = await orders.get(orderId)
  await ledger.credit(order.customerId, amount)
  order.refunded += amount
  await orders.save(order)
}
