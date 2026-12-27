import { refundOrder } from '../orders/refund'

interface Ticket {
  orderId: string
  amount: number
}

/** Nightly: pays out the goodwill tickets support approved during the day. */
export async function payGoodwill(tickets: Ticket[]): Promise<void> {
  for (const ticket of tickets) {
    await refundOrder(ticket.orderId, ticket.amount)
  }
}
