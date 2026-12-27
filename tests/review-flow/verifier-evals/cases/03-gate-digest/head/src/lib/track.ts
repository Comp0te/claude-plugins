export async function track(event: string): Promise<void> {
  const res = await fetch('/events', { method: 'POST', body: event })
  if (!res.ok) throw new Error(`track ${event}: ${res.status}`)
}
