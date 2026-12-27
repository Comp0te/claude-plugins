/** Runs `task` every `ms` until the returned function is called. */
export function poll(task: () => void, ms: number): () => void {
  const timer = setInterval(task, ms)
  return () => clearInterval(timer)
}
