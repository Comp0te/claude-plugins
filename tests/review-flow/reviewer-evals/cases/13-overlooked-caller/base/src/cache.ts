export interface Entry<T> {
  value: T;
  expiresAt: number;
}

export class Cache<T> {
  private readonly entries = new Map<string, Entry<T>>();

  /** Stores a value for `ttl` milliseconds. */
  set(key: string, value: T, ttl: number): void {
    this.entries.set(key, { value, expiresAt: Date.now() + ttl });
  }

  get(key: string): T | undefined {
    const entry = this.entries.get(key);
    if (!entry || entry.expiresAt <= Date.now()) return undefined;
    return entry.value;
  }
}
