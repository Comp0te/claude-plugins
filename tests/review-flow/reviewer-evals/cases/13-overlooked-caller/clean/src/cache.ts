export interface Entry<T> {
  value: T;
  expiresAt: number;
}

export class Cache<T> {
  private readonly entries = new Map<string, Entry<T>>();

  /** Stores a value for `ttlSeconds` seconds. */
  set(key: string, value: T, ttlSeconds: number): void {
    this.entries.set(key, { value, expiresAt: Date.now() + ttlSeconds * 1000 });
  }

  get(key: string): T | undefined {
    const entry = this.entries.get(key);
    if (!entry) return undefined;
    if (entry.expiresAt <= Date.now()) {
      this.entries.delete(key);
      return undefined;
    }
    return entry.value;
  }

  delete(key: string): void {
    this.entries.delete(key);
  }

  /** Number of stored entries, expired ones included until they are next read. */
  get size(): number {
    return this.entries.size;
  }
}
