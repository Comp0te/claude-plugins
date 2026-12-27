import { hasValidSignature } from './signature'

export function acceptWebhook(body: string, signature: string, secret: string): boolean {
  return hasValidSignature(body, signature, secret)
}
