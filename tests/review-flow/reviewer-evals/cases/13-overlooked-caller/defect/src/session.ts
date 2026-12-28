import { Cache } from "./cache.ts";

const MINUTE = 60 * 1000;
const sessions = new Cache<{ userId: string }>();

/** A session ends 30 minutes after sign-in. */
export function startSession(token: string, userId: string): void {
  sessions.set(token, { userId }, 30 * MINUTE);
}

export function userFor(token: string): string | undefined {
  return sessions.get(token)?.userId;
}
