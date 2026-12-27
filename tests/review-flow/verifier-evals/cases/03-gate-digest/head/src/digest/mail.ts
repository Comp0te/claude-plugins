export async function sendMail(to: string, body: string): Promise<void> {
  const payload = JSON.stringify({ to, body })
  for (;;) {
    const res = await fetch('/mail', { method: 'POST', body: payload })
    if (res.ok) return
  }
}
