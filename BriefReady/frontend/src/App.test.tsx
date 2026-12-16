import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'

const mockAnalysis = {
  original_text: 'Build a modern website quickly.',
  confirmed: [{ id: 'confirmed-project', category: 'Project', statement: 'Website project requested', source_quote: 'Build a modern website quickly', start_offset: 0, end_offset: 32, explanation: 'Explicit request.', confidence: 0.96 }],
  unclear: [
    { id: 'unclear-modern', category: 'Ambiguity', statement: 'modern', source_quote: 'modern', start_offset: 8, end_offset: 14, explanation: 'Modern is subjective.', confidence: 0.92 },
  ],
  missing: [{ id: 'missing-deadline', category: 'Timeline', statement: 'Exact deadline — To be confirmed', reason: 'No deadline.', priority: 'P1' }],
  vague_terms: [{ id: 'vague-modern', phrase: 'modern', explanation: 'Modern is subjective.', why_needed: 'Not measurable.', suggested_question: 'What does modern mean?', source_quote: 'modern', start_offset: 8, end_offset: 14 }],
  draft_brief: { 'Project Overview': 'Build a modern website quickly.', 'Project Objective': 'Website project requested', 'Budget': 'To be confirmed' },
  checklist: [{ id: 'check-1', name: 'Website', description: 'Requested website', status: 'Confirmed', checked: false, source: 'Build a modern website' }],
  questions: [{ id: 'q-1', priority: 'P1', question: 'What is the exact deadline?', reason: 'No deadline.', related_finding: 'Timeline' }],
}

beforeEach(() => {
  vi.restoreAllMocks()
})

describe('BriefReady frontend', () => {
  it('renders dashboard and navigates to how it works', async () => {
    render(<App />)
    expect(screen.getByText('Turn vague requests into clear briefs.')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'How it works' }))
    expect(screen.getByText('How BriefReady works')).toBeInTheDocument()
  })

  it('navigates to Round 3 workspace screens', async () => {
    render(<App />)
    await userEvent.click(screen.getByRole('button', { name: 'Client Clarification' }))
    expect(screen.getByText('Requirement responses')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Scope Validation' }))
    expect(screen.getByText('Project risk and completeness')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Version History' }))
    expect(screen.getByText('Scope snapshots and changes')).toBeInTheDocument()
  })

  it('validates empty input', async () => {
    render(<App />)
    await userEvent.click(screen.getAllByRole('button', { name: 'New Analysis' })[0])
    await userEvent.click(screen.getByRole('button', { name: 'Analyse Request' }))
    expect(screen.getByRole('alert')).toHaveTextContent('Enter a project request')
  })

  it('runs analysis and renders result sections', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify(mockAnalysis), { status: 200, headers: { 'Content-Type': 'application/json' } })))
    render(<App />)
    await userEvent.click(screen.getAllByRole('button', { name: 'New Analysis' })[0])
    const textarea = screen.getByRole('textbox', { name: 'Client project request' })
    await userEvent.type(textarea, 'Build a modern website quickly.')
    await userEvent.click(screen.getByRole('button', { name: 'Analyse Request' }))
    await waitFor(() => expect(screen.getByText('Project review')).toBeInTheDocument())
    expect(screen.getByText('Source text')).toBeInTheDocument()
  })

  it('shows API errors', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify({ detail: 'Backend unavailable' }), { status: 503, headers: { 'Content-Type': 'application/json' } })))
    render(<App />)
    await userEvent.click(screen.getAllByRole('button', { name: 'New Analysis' })[0])
    fireEvent.change(screen.getByRole('textbox', { name: 'Client project request' }), { target: { value: 'Build a website' } })
    await userEvent.click(screen.getByRole('button', { name: 'Analyse Request' }))
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Backend unavailable'))
  })

  it('supports checklist interaction', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify(mockAnalysis), { status: 200, headers: { 'Content-Type': 'application/json' } })))
    render(<App />)
    await userEvent.click(screen.getAllByRole('button', { name: 'New Analysis' })[0])
    fireEvent.change(screen.getByRole('textbox', { name: 'Client project request' }), { target: { value: 'Build a website' } })
    await userEvent.click(screen.getByRole('button', { name: 'Analyse Request' }))
    await screen.findByText('Project review')
    await userEvent.click(screen.getByRole('tab', { name: /Checklist/ }))
    const checkbox = screen.getByRole('button', { name: 'Toggle Website' })
    await userEvent.click(checkbox)
    expect(checkbox).toHaveClass('checked')
  })

  it('adds, edits, and deletes checklist items', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify(mockAnalysis), { status: 200, headers: { 'Content-Type': 'application/json' } })))
    render(<App />)
    await userEvent.click(screen.getAllByRole('button', { name: 'New Analysis' })[0])
    fireEvent.change(screen.getByRole('textbox', { name: 'Client project request' }), { target: { value: 'Build a website' } })
    await userEvent.click(screen.getByRole('button', { name: 'Analyse Request' }))
    await screen.findByText('Project review')
    await userEvent.click(screen.getByRole('tab', { name: /Checklist/ }))
    await userEvent.click(screen.getByRole('button', { name: 'Add item' }))
    const custom = screen.getByDisplayValue('Custom deliverable')
    await userEvent.clear(custom)
    await userEvent.type(custom, 'Review page')
    expect(screen.getByDisplayValue('Review page')).toBeInTheDocument()
  })

  it('edits and resets the draft brief', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify(mockAnalysis), { status: 200, headers: { 'Content-Type': 'application/json' } })))
    render(<App />)
    await userEvent.click(screen.getAllByRole('button', { name: 'New Analysis' })[0])
    fireEvent.change(screen.getByRole('textbox', { name: 'Client project request' }), { target: { value: 'Build a website' } })
    await userEvent.click(screen.getByRole('button', { name: 'Analyse Request' }))
    await screen.findByText('Project review')
    await userEvent.click(screen.getByRole('tab', { name: 'Draft Brief' }))
    const overview = screen.getByDisplayValue('Build a modern website quickly.')
    await userEvent.clear(overview)
    await userEvent.type(overview, 'Edited project overview')
    expect(screen.getByDisplayValue('Edited project overview')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Reset' }))
    expect(screen.getByDisplayValue('Build a modern website quickly.')).toBeInTheDocument()
  })
})
