import { refundOrder } from '../orders/refund'
import { orders } from '../orders/store'

export async function postRefund(orderId: string, amount: number): Promise<{ status: number }> {
  const order = await orders.get(orderId)
  if (amount <= 0 || amount > order.total - order.refunded) return { status: 422 }
  await refundOrder(orderId, amount)
  return { status: 204 }
}
