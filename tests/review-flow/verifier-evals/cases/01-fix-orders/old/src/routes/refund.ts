import { refundOrder } from '../orders/refund'

export async function postRefund(orderId: string, amount: number): Promise<{ status: number }> {
  await refundOrder(orderId, amount)
  return { status: 204 }
}
