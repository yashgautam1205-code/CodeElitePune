import type { Analysis } from '../types'

export async function analyseRequest(requestText: string): Promise<Analysis> {
  const configuredBase = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, '')
  const url = configuredBase ? `${configuredBase}/api/analyse` : '/api/analyse'
  const response = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ request_text: requestText, locale: 'en' }),
  })

  if (!response.ok) {
    let detail = 'The analysis request could not be completed.'
    try {
      const data = await response.json()
      detail = data.detail || detail
    } catch {
      // Keep the generic error when the response is not valid JSON.
    }
    throw new Error(detail)
  }
  return response.json()
}
