export async function invoiceLines(invoiceId: string): Promise<{ cents: number }[]> {
  return (await fetch(`/invoices/${invoiceId}/lines`)).json()
}

export async function reportPage(page: number): Promise<{ rows: string[]; total: number }> {
  const res = await fetch(`/report?page=${page}`)
  if (!res.ok) throw new Error(`report page ${page}: ${res.status}`)
  return res.json()
}
