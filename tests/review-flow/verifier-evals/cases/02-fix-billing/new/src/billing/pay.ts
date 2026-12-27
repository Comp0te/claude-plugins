import { charge, GatewayTimeout } from './gateway'

const ATTEMPTS = 3

export async function payInvoice(cents: number): Promise<string> {
  for (let attempt = 1; ; attempt++) {
    const idempotencyKey = crypto.randomUUID()
    try {
      return await charge({ cents, idempotencyKey })
    } catch (error) {
      if (!(error instanceof GatewayTimeout) || attempt === ATTEMPTS) throw error
    }
  }
}
