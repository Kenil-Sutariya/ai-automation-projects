export const statuses = ['New', 'Reviewing', 'Qualified', 'Disqualified'] as const
export type Status = typeof statuses[number]
export type Analysis = { score: number; reasoning: string; opportunities: string[] }
export const pipelineLabels = {
  idle: 'Not started', queued: 'Queued', awaiting: 'Waiting for Activepieces', ready: 'Ready to process',
  enriching: 'Enriching', qualifying: 'Qualifying', drafting: 'Drafting', complete: 'Complete', failed: 'Failed',
} as const
export type Stage = keyof typeof pipelineLabels
export const isProcessing = (stage: Stage) => !['idle', 'complete', 'failed'].includes(stage)
export type ImportResult = { imported: number; duplicates: string[] }

export type Lead = {
  id: number
  company_name: string
  industry: string | null
  website: string | null
  contact_name: string | null
  contact_email: string | null
  contact_phone: string | null
  description: string | null
  status: Status
  analysis: Analysis | null
  created_at: string
  pipeline_stage: Stage
  attempts: number
  workflow_error: string | null
  source_id: string | null
  sourced_fields: string[]
  draft: { subject: string; body: string } | null
}

export async function api<T>(path: string, method = 'GET', body?: FormData | object): Promise<T> {
  const response = await fetch('/api' + path, {
    method,
    headers: body && !(body instanceof FormData) ? { 'Content-Type': 'application/json' } : undefined,
    body: body instanceof FormData ? body : body ? JSON.stringify(body) : undefined,
  }).catch(() => { throw new Error('Cannot reach LeadSignal. Check that the backend is running.') })
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const detail = data?.detail
    if (typeof detail === 'string') throw new Error(detail)
    if (Array.isArray(detail)) {
      throw new Error(detail.map((item) => `${item.loc.at(-1)}: ${item.msg}`).join(' · '))
    }
    throw new Error('The request could not be completed. Try again.')
  }
  return data as T
}
