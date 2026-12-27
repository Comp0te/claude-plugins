export async function sendMail(to: string, body: string): Promise<void> {
  for (;;) {
    const res = await fetch('/mail', { method: 'POST', body: JSON.stringify({ to, body }) })
    if (res.ok) return
  }
}
