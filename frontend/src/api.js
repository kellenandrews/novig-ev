/**
 * Fetch JSON from the backend and throw a readable error on failure.
 *
 * @param {string} path - Path under the API origin, e.g. "/api/leagues".
 * @param {AbortSignal} [signal] - Signal used to cancel the request.
 * @returns {Promise<any>} Decoded JSON body.
 * @throws {Error} With the server's `detail` message for non-2xx responses.
 */
export async function fetchJson(path, signal) {
  const response = await fetch(path, { signal })
  if (!response.ok) {
    let detail = `HTTP ${response.status}`
    try {
      const body = await response.json()
      if (body && body.detail) {
        detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail)
      }
    } catch {
      detail = `HTTP ${response.status}`
    }
    throw new Error(detail)
  }
  return response.json()
}

/**
 * Format a probability or return as a percentage string.
 *
 * @param {number} value - Fraction, e.g. 0.583.
 * @param {boolean} [signed=false] - Prefix positive values with "+".
 * @returns {string} Such as "58.3%" or "+4.2%".
 */
export function formatPercent(value, signed = false) {
  if (typeof value !== 'number' || Number.isNaN(value)) {
    return '-'
  }
  const text = `${(value * 100).toFixed(1)}%`
  return signed && value > 0 ? `+${text}` : text
}

/**
 * Build a stable React key for an opportunity.
 *
 * @param {object} opportunity - Opportunity returned by /api/opportunities.
 * @returns {string} Key unique within one scan.
 */
export function opportunityKey(opportunity) {
  const { platform, player, stat, dfs_line: line, side } = opportunity
  return `${platform}|${player}|${stat}|${line}|${side}`
}
