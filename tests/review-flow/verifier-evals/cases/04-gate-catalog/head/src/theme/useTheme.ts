type Theme = 'light' | 'dark'

export function useTheme(): Theme {
  const stored = localStorage.getItem('theme') as Theme | null
  if (stored) return stored

  const system: Theme = matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
  localStorage.setItem('theme', system)
  return system
}
