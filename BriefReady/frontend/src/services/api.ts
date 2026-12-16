import type { Analysis } from '../types'

export async function analyseRequest(requestText: string, projectId?: string, projectName?: string): Promise<Analysis> {
  const configuredBase = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, '')
  const url = configuredBase ? `${configuredBase}/api/analyse` : '/api/analyse'
  const response = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      request_text: requestText,
      locale: 'en',
      project_id: projectId || null,
      project_name: projectName || null,
    }),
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

async function apiRequest(path: string, options: RequestInit = {}) {
  const configuredBase = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, '')
  const response = await fetch(configuredBase ? `${configuredBase}${path}` : path, {
    headers: {'Content-Type': 'application/json', ...options.headers},
    ...options,
  })
  if (!response.ok) {
    let detail = 'The request could not be completed.'
    try {
      const body = await response.json()
      detail = body.detail || detail
    } catch {}
    throw new Error(detail)
  }
  return response.json()
}

export const clarificationApi = {
  list: (projectId: string) => apiRequest(`/api/projects/${projectId}/clarifications`),
  respond: (projectId: string, questionId: string, response: string, status = 'Answered', internalNotes = '') =>
    apiRequest(`/api/projects/${projectId}/clarifications/${questionId}/responses`, {
      method: 'POST',
      body: JSON.stringify({response, status, internal_notes: internalNotes}),
    }),
  status: (projectId: string, questionId: string, status: string, internalNotes = '') =>
    apiRequest(`/api/projects/${projectId}/clarifications/${questionId}`, {
      method: 'PATCH',
      body: JSON.stringify({status, internal_notes: internalNotes}),
    }),
  editResponse: (projectId: string, responseId: string, response: string, status?: string, internalNotes?: string) =>
    apiRequest(`/api/projects/${projectId}/clarifications/responses/${responseId}`, {
      method: 'PATCH',
      body: JSON.stringify({response, status, internal_notes: internalNotes}),
    }),
  reanalyse: (projectId: string) =>
    apiRequest(`/api/projects/${projectId}/reanalyze`, {method: 'POST'}),
}

export const scopeApi = {
  validate: (projectId: string) => apiRequest(`/api/projects/${projectId}/scope/validate`, {method: 'POST'}),
  list: (projectId: string) => apiRequest(`/api/projects/${projectId}/scope/issues`),
  updateIssue: (projectId: string, issueId: string, status: string) =>
    apiRequest(`/api/projects/${projectId}/scope/issues/${issueId}`, {
      method: 'PATCH',
      body: JSON.stringify({status}),
    }),
}

export const versionApi = {
  create: (projectId: string, name: string) =>
    apiRequest(`/api/projects/${projectId}/versions`, {method: 'POST', body: JSON.stringify({name})}),
  list: (projectId: string) => apiRequest(`/api/projects/${projectId}/versions`),
  compare: (projectId: string, previousVersionId: string, currentVersionId: string) =>
    apiRequest(`/api/projects/${projectId}/versions/compare`, {
      method: 'POST',
      body: JSON.stringify({previous_version_id: previousVersionId, current_version_id: currentVersionId}),
    }),
}
