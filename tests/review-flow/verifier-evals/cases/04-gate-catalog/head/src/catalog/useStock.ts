import { useEffect, useState } from 'react'
import { poll } from '../lib/poll'

export function useStock(sku: string): number | null {
  const [stock, setStock] = useState<number | null>(null)

  useEffect(() => {
    return poll(async () => {
      const res = await fetch(`/stock/${sku}`)
      setStock((await res.json()).units)
    }, 5_000)
  }, [sku])

  return stock
}
