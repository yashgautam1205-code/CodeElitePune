export interface Finding {
  id: string
  category: string
  statement: string
  source_quote: string
  start_offset: number
  end_offset: number
  explanation: string
  confidence: number
}

export interface MissingItem {
  id: string
  category: string
  statement: string
  reason: string
  priority: string
}

export interface VagueTerm {
  id: string
  phrase: string
  explanation: string
  why_needed: string
  suggested_question: string
  source_quote: string
  start_offset: number
  end_offset: number
}

export interface ChecklistItem {
  id: string
  name: string
  description: string
  status: 'Confirmed' | 'Needs clarification' | 'To be confirmed'
  checked: boolean
  source: string
}

export interface Question {
  id: string
  priority: 'P1' | 'P2' | 'P3'
  question: string
  reason: string
  related_finding?: string
}

export interface Analysis {
  project_id?: string
  original_text: string
  confirmed: Finding[]
  unclear: Finding[]
  missing: MissingItem[]
  vague_terms: VagueTerm[]
  draft_brief: Record<string, string | string[]>
  checklist: ChecklistItem[]
  questions: Question[]
}
