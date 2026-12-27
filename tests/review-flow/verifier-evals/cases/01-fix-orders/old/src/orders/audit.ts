export async function writeAudit(entry: { orderId: string; action: string }): Promise<void> {
  const res = await fetch('/audit', { method: 'POST', body: JSON.stringify(entry) })
  if (!res.ok) throw new Error(`audit write failed: ${res.status}`)
}
