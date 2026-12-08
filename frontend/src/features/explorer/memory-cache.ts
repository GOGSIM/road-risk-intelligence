/** Session-local, bounded raw-detail/history cache. Hits are revalidated by
 * useResource; errors and readiness refreshes invalidate them. No persistence. */
export class MemoryCache<T> {
  private readonly entries = new Map<string, { value: T; expires: number }>()
  constructor(private readonly capacity = 64, private readonly ttlMs = 30000) {}
  get(key: string): T | undefined {
    const entry = this.entries.get(key)
    if (!entry) return undefined
    this.entries.delete(key)
    if (Date.now() >= entry.expires) return undefined
    this.entries.set(key, entry)
    return entry.value
  }
  set(key: string, value: T) {
    freeze(value)
    this.entries.delete(key); this.entries.set(key, { value, expires: Date.now() + this.ttlMs })
    while (this.entries.size > this.capacity) { const oldest = this.entries.keys().next().value; if (oldest !== undefined) this.entries.delete(oldest) }
  }
  delete(key: string) { this.entries.delete(key) }
  clear() { this.entries.clear() }
  get size() { return this.entries.size }
}
function freeze(value: unknown): void {
  if (value && typeof value === "object" && !Object.isFrozen(value)) { Object.values(value).forEach(freeze); Object.freeze(value) }
}
