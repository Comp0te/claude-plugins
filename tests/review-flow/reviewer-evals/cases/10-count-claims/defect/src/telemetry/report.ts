/** Log a failed operation with the original error, so its type, stack and cause are kept. */
export function reportError(operation: string, err: unknown): void {
  console.error(`[app] ${operation} failed`, err);
}
