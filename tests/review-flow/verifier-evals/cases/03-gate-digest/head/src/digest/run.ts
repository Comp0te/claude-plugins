import { track } from '../lib/track'
import { loadUser, type User } from '../users/store'
import { digestBody } from './format'
import { sendMail } from './mail'
import { markSent, pendingDigests } from './queue'

async function deliver(user: User, items: string[]): Promise<void> {
  await sendMail(user.email, digestBody(user, items))
}

export async function runDigests(): Promise<void> {
  for (const digest of await pendingDigests()) {
    const user = await loadUser(digest.userId)
    if (!user) continue
    await markSent(digest.id)
    await deliver(user, digest.items)
  }
  void track('digest.run')
}
