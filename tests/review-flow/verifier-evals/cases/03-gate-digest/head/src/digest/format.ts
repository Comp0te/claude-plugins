import type { User } from '../users/store'

export function greeting(user: User | null): string {
  return `Hello ${user!.first} ${user!.last}`
}

export function digestBody(user: User | null, items: string[]): string {
  return [greeting(user), ...items].join('\n')
}
