import type { Page } from "@playwright/test"

const attached = new WeakSet<Page>()

/** Nominal tests still fetch the real approved provider and original bytes.
 * Retry only transport resets (at most twice), not HTTP failure statuses.
 * Deliberately blocked-basemap tests do not install this transport. */
export async function liveBasemap(page: Page) {
  if (attached.has(page)) return
  attached.add(page)
  let closed = false
  page.on("close", () => { closed = true })
  await page.route("https://tiles.openfreemap.org/**", async route => {
    try {
      const response = await route.fetch({ maxRetries: 2, maxRedirects: 0, timeout: 12000 })
      await route.fulfill({ response })
    } catch {
      // Retain genuine failure/fallback behavior after bounded retries.
      if (!closed) await route.abort("failed").catch(error => { if (!closed) throw error })
    }
  })
}
