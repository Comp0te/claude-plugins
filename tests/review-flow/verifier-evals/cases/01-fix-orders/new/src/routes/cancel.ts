import { writeAudit } from '../orders/audit'
import { orders } from '../orders/store'

export async function cancelOrder(orderId: string): Promise<{ ok: true }> {
  const order = await orders.get(orderId)
  order.status = 'cancelled'
  await orders.save(order)
  await writeAudit({ orderId, action: 'cancel' })
  return { ok: true }
}
