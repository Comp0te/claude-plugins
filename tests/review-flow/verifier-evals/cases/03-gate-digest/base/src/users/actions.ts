import { track } from '../lib/track'

export function openProfile(): void {
  void track('profile.open')
}

export function closeProfile(): void {
  void track('profile.close')
}

export async function deleteAccount(id: string): Promise<void> {
  await fetch(`/users/${id}`, { method: 'DELETE' })
  await track('account.delete')
}
