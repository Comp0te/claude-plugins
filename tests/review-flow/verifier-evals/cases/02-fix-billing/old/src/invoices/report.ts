import { reportPage } from './source'

export async function exportReport(): Promise<{ rows: string[] }> {
  const rows: string[] = []
  for (let page = 1; ; page++) {
    try {
      const result = await reportPage(page)
      rows.push(...result.rows)
      if (rows.length >= result.total) break
    } catch {
      break
    }
  }
  return { rows }
}
