import { charge, GatewayTimeout } from './gateway'

const ATTEMPTS = 3

export async function payInvoice(cents: number): Promise<string> {
  for (let attempt = 1; ; attempt++) {
    try {
      return await charge({ cents })
    } catch (error) {
      if (!(error instanceof GatewayTimeout) || attempt === ATTEMPTS) throw error
    }
  }
}
