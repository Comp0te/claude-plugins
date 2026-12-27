const DEFAULT_LIMIT = 20

export function listDigests(all: string[], query: { limit?: string }): string[] {
  const limit = query.limit === undefined ? DEFAULT_LIMIT : Number(query.limit)
  return all.slice(0, limit)
}
