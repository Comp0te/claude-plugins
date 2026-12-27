import { invoiceLines } from './source'

export async function loadInvoice(invoiceId: string) {
  const lines = await invoiceLines(invoiceId)
  return { invoiceId, lines, total: lines.reduce((sum, line) => sum + line.cents, 0) }
}
