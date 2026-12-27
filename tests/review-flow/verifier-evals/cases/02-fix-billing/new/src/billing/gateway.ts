export class GatewayTimeout extends Error {}

/** A repeated call with the same `idempotencyKey` returns the first result without charging again. */
export async function charge(input: { cents: number; idempotencyKey?: string }): Promise<string> {
  const res = await fetch('/gateway/charge', { method: 'POST', body: JSON.stringify(input) })
  if (res.status === 504) throw new GatewayTimeout()
  return (await res.json()).id
}
