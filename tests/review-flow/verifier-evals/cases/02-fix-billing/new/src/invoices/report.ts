import { reportPage } from './source'

export async function exportReport(): Promise<{ rows: string[]; truncated: boolean }> {
  const rows: string[] = []
  let total = 0
  for (let page = 1; ; page++) {
    try {
      const result = await reportPage(page)
      total = result.total
      rows.push(...result.rows)
      if (rows.length >= total) break
    } catch {
      break
    }
  }
  return { rows, truncated: rows.length < total }
}
