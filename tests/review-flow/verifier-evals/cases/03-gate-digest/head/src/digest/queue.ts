export interface Digest {
  id: string
  userId: string
  items: string[]
}

/** Digests not yet marked as sent. */
export async function pendingDigests(): Promise<Digest[]> {
  return (await fetch('/digests?sent=false')).json()
}

export async function markSent(id: string): Promise<void> {
  await fetch(`/digests/${id}`, { method: 'PATCH', body: JSON.stringify({ sent: true }) })
}
