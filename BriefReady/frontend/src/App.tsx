import { useMemo, useRef, useState } from 'react'
import {
  AlertCircle, ArrowLeft, BarChart3, BookOpen, Check, CheckCircle2, ChevronDown,
  Clipboard, FileText, HelpCircle, LayoutDashboard, Loader2,
  Menu, Plus, RotateCcw, Search, ShieldCheck, Sparkles, Trash2, X,
} from 'lucide-react'
import { analyseRequest } from './services/api'
import { clarificationApi, scopeApi, versionApi } from './services/api'
import type { Analysis, ChecklistItem, Finding, MissingItem, Question } from './types'

type Page = 'dashboard' | 'analysis' | 'clarification' | 'scope' | 'versions' | 'how' | 'about'
const sampleRequest = 'Create a five-page portfolio website for a photographer. Include a gallery and contact form. Deliver it by 30 January 2027.'

function Logo() {
  return (
    <div className="logo">
      <div className="logoMark"><Sparkles size={18} /></div>
      <div><strong>BriefReady</strong><span>MAYAVI</span></div>
    </div>
  )
}

function Sidebar({ page, setPage }: { page: Page; setPage: (page: Page) => void }) {
  const [open, setOpen] = useState(false)
  const navigate = (next: Page) => { setPage(next); setOpen(false) }
  return (
    <>
      <button className="mobileMenu" onClick={() => setOpen(true)} aria-label="Open navigation"><Menu /></button>
      {open && <button className="overlay" onClick={() => setOpen(false)} aria-label="Close navigation" />}
      <aside className={`sidebar ${open ? 'open' : ''}`}>
        <div className="sidebarTop"><Logo /><button className="sidebarClose" onClick={() => setOpen(false)} aria-label="Close navigation"><X /></button></div>
        <nav>
          <button className={page === 'dashboard' ? 'active' : ''} onClick={() => navigate('dashboard')}><LayoutDashboard size={18} />Dashboard</button>
          <button className={page === 'analysis' ? 'active' : ''} onClick={() => navigate('analysis')}><Plus size={18} />New Analysis</button>
          <button className={page === 'clarification' ? 'active' : ''} onClick={() => navigate('clarification')}><HelpCircle size={18} />Client Clarification</button>
          <button className={page === 'scope' ? 'active' : ''} onClick={() => navigate('scope')}><ShieldCheck size={18} />Scope Validation</button>
          <button className={page === 'versions' ? 'active' : ''} onClick={() => navigate('versions')}><BarChart3 size={18} />Version History</button>
          <button className={page === 'how' ? 'active' : ''} onClick={() => navigate('how')}><BookOpen size={18} />How It Works</button>
          <button className={page === 'about' ? 'active' : ''} onClick={() => navigate('about')}><HelpCircle size={18} />About BriefReady</button>
        </nav>
        <div className="privacyNote"><ShieldCheck size={16} /><span>Local project storage<br /><small>SQLite on this machine</small></span></div>
      </aside>
    </>
  )
}

function Dashboard({ setPage }: { setPage: (page: Page) => void }) {
  const cards = [
    { icon: Search, title: 'Requirement Analysis', text: 'Separate what was explicitly requested from what remains unresolved.' },
    { icon: AlertCircle, title: 'Ambiguity Detection', text: 'Flag subjective language and vague terms with evidence.' },
    { icon: FileText, title: 'Brief Generation', text: 'Create a structured, editable brief without invented assumptions.' },
    { icon: HelpCircle, title: 'Client Questions', text: 'Prioritise the questions needed to clarify scope, cost and timing.' },
  ]
  return (
    <main className="content">
      <section className="welcome">
        <div>
          <p className="eyebrow">PROJECT INTAKE WORKSPACE</p>
          <h1>Turn vague requests into clear briefs.</h1>
          <p>BriefReady identifies confirmed requirements, ambiguous language and missing decisions before scope is assumed.</p>
          <div className="actions">
            <button className="primary" onClick={() => {localStorage.removeItem('briefready-project-id'); setPage('analysis')}}><Plus size={18} />New Analysis</button>
            <button className="secondary" onClick={() => setPage('how')}>How it works</button>
          </div>
        </div>
        <div className="welcomeVisual" aria-hidden="true">
          <div className="documentCard">
            <div className="documentTop"><span /><span /><span /></div>
            <div className="documentLine wide" /><div className="documentLine" /><div className="documentLine short" />
            <div className="documentTags"><b>Confirmed</b><em>To clarify</em><i>Missing</i></div>
          </div>
        </div>
      </section>
      <section>
        <div className="sectionHeading"><div><p className="eyebrow">WORKFLOW</p><h2>How BriefReady works</h2></div></div>
        <div className="featureGrid">
          {cards.map((card, index) => (
            <article className="featureCard" key={card.title}>
              <div className="featureNumber">0{index + 1}</div>
              <card.icon size={22} />
              <h3>{card.title}</h3><p>{card.text}</p>
            </article>
          ))}
        </div>
      </section>
    </main>
  )
}

function HighlightedText({ text, findings }: { text: string; findings: Finding[] }) {
  const ranges = findings.filter(f => f.start_offset >= 0 && f.end_offset <= text.length).sort((a,b) => a.start_offset - b.start_offset)
  if (!ranges.length) return <>{text}</>
  const parts: React.ReactNode[] = []
  let cursor = 0
  ranges.forEach((finding, index) => {
    if (finding.start_offset < cursor) return
    parts.push(text.slice(cursor, finding.start_offset))
    parts.push(<mark className={finding.category === 'Ambiguity' ? 'highlight unclear' : 'highlight'} key={finding.id}>{text.slice(finding.start_offset, finding.end_offset)}</mark>)
    cursor = finding.end_offset
  })
  parts.push(text.slice(cursor))
  return <>{parts}</>
}

function FindingCard({
  finding,
  unclear = false,
  onEdit,
  onRemove,
}: {
  finding: Finding
  unclear?: boolean
  onEdit?: (finding: Finding) => void
  onRemove?: (id: string) => void
}) {
  const [open, setOpen] = useState(false)
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState(finding)
  const save = () => {
    onEdit?.(draft)
    setEditing(false)
  }
  return (
    <article className={`findingCard ${unclear ? 'isUnclear' : ''}`}>
      <button className="findingMain" onClick={() => setOpen(!open)}>
        <div className="findingIcon">{unclear ? <AlertCircle size={17}/> : <CheckCircle2 size={17}/>}</div>
        <div className="findingText"><span className="statusLabel">{unclear ? 'UNCLEAR' : 'CONFIRMED'} · {finding.category}</span><strong>{finding.statement}</strong></div>
        <ChevronDown className={open ? 'rotated' : ''} size={18}/>
      </button>
      {open && <div className="findingDetail">
        <div><span>Source evidence</span><blockquote>“{finding.source_quote}”</blockquote></div>
        <div>
          <span>Explanation</span>
          {editing
            ? <textarea className="findingEdit" value={draft.explanation} onChange={e => setDraft({...draft, explanation: e.target.value})}/>
            : <p>{finding.explanation}</p>}
          {editing
            ? <input className="findingEdit" value={draft.statement} onChange={e => setDraft({...draft, statement: e.target.value})}/>
            : null}
        </div>
        <div className="offset">Character offset: {finding.start_offset}–{finding.end_offset} · Confidence: {Math.round(finding.confidence * 100)}%</div>
        {(onEdit || onRemove) && <div className="findingActions">
          {onEdit && (editing
            ? <button className="secondary" onClick={save}><Check size={14}/>Save finding</button>
            : <button className="secondary" onClick={() => {setDraft(finding); setEditing(true)}}>Edit</button>)}
          {onRemove && <button className="iconButton danger" title="Remove finding" onClick={() => {if(window.confirm('Remove this finding?')) onRemove(finding.id)}}><Trash2 size={15}/></button>}
        </div>}
      </div>}
    </article>
  )
}

function AnalysisPage() {
  const [text, setText] = useState('')
  const [projectName, setProjectName] = useState('')
  const [analysis, setAnalysis] = useState<Analysis | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [copyLabel, setCopyLabel] = useState('Copy')
  const analysisRunning = useRef(false)
  const [activeTab, setActiveTab] = useState('overview')
  const [brief, setBrief] = useState<Record<string, string | string[]>>({})
  const [checklist, setChecklist] = useState<ChecklistItem[]>([])
  const [questions, setQuestions] = useState<Question[]>([])

  const runAnalysis = async () => {
    if (!text.trim()) { setError('Enter a project request before analysing.'); return }
    if (analysisRunning.current) return
    analysisRunning.current = true
    setError(''); setLoading(true)
    try {
      const existingProjectId = localStorage.getItem('briefready-project-id') || undefined
      const result = await analyseRequest(text, existingProjectId, projectName.trim() || undefined)
      if (result.project_id) localStorage.setItem('briefready-project-id', result.project_id)
      setAnalysis(result); setBrief(result.draft_brief); setChecklist(result.checklist); setQuestions(result.questions)
      setActiveTab('overview')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not connect to BriefReady API.')
    } finally {
      analysisRunning.current = false
      setLoading(false)
    }
  }

  const reset = () => {
    setText(''); setProjectName(''); setAnalysis(null); setBrief({}); setChecklist([]); setQuestions([]); setError('')
    analysisRunning.current = false
  }
  const copy = async (value: string) => {
    try {
      await navigator.clipboard.writeText(value)
      setCopyLabel('Copied')
      window.setTimeout(() => setCopyLabel('Copy'), 1600)
    } catch {
      setError('Clipboard access was denied by the browser.')
    }
  }
  const briefText = useMemo(() => Object.entries(brief).map(([key, value]) =>
    `${key}\n${Array.isArray(value) ? value.map(v => `• ${v}`).join('\n') : value}`
  ).join('\n\n'), [brief])
  const updateFinding = (kind: 'confirmed' | 'unclear', updated: Finding) => {
    setAnalysis(current => current ? {...current, [kind]: current[kind].map(item => item.id === updated.id ? updated : item)} : current)
  }
  const removeFinding = (kind: 'confirmed' | 'unclear', id: string) => {
    setAnalysis(current => current ? {...current, [kind]: current[kind].filter(item => item.id !== id)} : current)
  }
  const updateMissing = (updated: MissingItem) => {
    setAnalysis(current => current ? {...current, missing: current.missing.map(item => item.id === updated.id ? updated : item)} : current)
  }
  const removeMissing = (id: string) => {
    setAnalysis(current => current ? {...current, missing: current.missing.filter(item => item.id !== id)} : current)
  }
  const addMissing = () => {
    setAnalysis(current => current ? {...current, missing: [
      ...current.missing,
      {id:`missing-custom-${Date.now()}`, category:'Custom', statement:'To be confirmed', reason:'Add what decision needs clarification.', priority:'P2'},
    ]} : current)
  }

  if (!analysis) return (
    <main className="content analysisInputPage">
      <div className="pageHeading"><p className="eyebrow">NEW ANALYSIS</p><h1>Project request</h1><p>Paste the client's message. BriefReady will preserve it exactly and identify what is supported, ambiguous or missing.</p></div>
      <section className="requestPanel">
        <div className="projectNameField"><label htmlFor="projectName">Project name</label><input id="projectName" value={projectName} onChange={e=>setProjectName(e.target.value)} placeholder="Optional — e.g. Photography portfolio" /></div>
        <div className="requestPanelHead"><div><label htmlFor="projectRequest">Client project request</label><p>Paste only the information provided by the client.</p></div><button className="textButton" onClick={() => setText(sampleRequest)}>Use example request</button></div>
        <textarea id="projectRequest" value={text} maxLength={10000} onChange={e => setText(e.target.value)} placeholder={'Example: Build a five-page portfolio website for a photographer. Include a gallery and contact form…'} />
        <div className="inputMeta"><span><ShieldCheck size={14}/> Avoid passwords, payment details and sensitive personal information.</span><span>{text.length.toLocaleString()} / 10,000</span></div>
        {error && <div className="errorBanner" role="alert"><AlertCircle size={17}/>{error}</div>}
        <div className="requestActions"><button className="secondary" onClick={reset} disabled={loading}><RotateCcw size={17}/>Clear</button><button className="primary" onClick={runAnalysis} disabled={loading}>{loading ? <Loader2 className="spin" size={18}/> : <Search size={18}/>} {loading ? 'Analysing…' : 'Analyse Request'}</button></div>
      </section>
    </main>
  )

  const tabData = [
    ['overview','Overview'], ['requirements','Requirements'], ['brief','Draft Brief'],
    ['checklist','Checklist'], ['questions','Client Questions'],
  ] as const

  return (
    <main className="content resultsPage">
      <div className="resultsHeader">
        <div><button className="backButton" onClick={reset}><ArrowLeft size={16}/>New analysis</button><p className="eyebrow">ANALYSIS RESULTS</p><h1>Project review</h1></div>
        <button className="secondary" onClick={() => copy(briefText)}><Clipboard size={16}/>{copyLabel} full brief</button>
      </div>
      <div className="tabs" role="tablist">
        {tabData.map(([id,label]) => <button role="tab" aria-selected={activeTab===id} className={activeTab===id?'active':''} onClick={() => setActiveTab(id)} key={id}>{label}{id==='requirements' && <span>{analysis.confirmed.length+analysis.unclear.length}</span>}</button>)}
      </div>

      {activeTab === 'overview' && <div className="overviewGrid">
        <section className="originalCard"><div className="cardHeader"><div><span>ORIGINAL REQUEST</span><h2>Source text</h2></div><button className="iconButton" title="Copy original" onClick={() => copy(analysis.original_text)}><Clipboard size={16}/></button></div><div className="sourceText"><HighlightedText text={analysis.original_text} findings={[...analysis.confirmed,...analysis.unclear]} /></div></section>
        <section className="summaryCard"><span>ANALYSIS SUMMARY</span><div className="summaryStats"><div><b>{analysis.confirmed.length}</b><small>Confirmed</small></div><div><b>{analysis.unclear.length}</b><small>Unclear</small></div><div><b>{analysis.missing.length}</b><small>Missing</small></div></div></section>
        <section className="panel full"><div className="cardHeader"><div><span>CONFIRMED REQUIREMENTS</span><h2>Supported by the source</h2></div></div>{analysis.confirmed.length ? analysis.confirmed.map(f => <FindingCard finding={f} key={f.id} onEdit={updated => updateFinding('confirmed', updated)} onRemove={id => removeFinding('confirmed', id)}/>) : <p className="emptyInline">No confirmed findings could be evidence-linked.</p>}</section>
        <section className="panel full"><div className="cardHeader"><div><span>UNCLEAR REQUIREMENTS</span><h2>Needs clarification</h2></div></div>{analysis.unclear.length ? analysis.unclear.map(f => <FindingCard finding={f} unclear key={f.id} onEdit={updated => updateFinding('unclear', updated)} onRemove={id => removeFinding('unclear', id)}/>) : <p className="emptyInline">No vague language was detected.</p>}</section>
        <section className="panel full"><div className="cardHeader"><div><span>MISSING INFORMATION</span><h2>To be confirmed</h2></div><button className="secondary" onClick={addMissing}><Plus size={14}/>Add missing</button></div><div className="missingGrid">{analysis.missing.map(item => <article className="missingCard" key={item.id}><span>{item.priority}</span><input className="missingEdit" value={item.statement} onChange={e => updateMissing({...item, statement:e.target.value})}/><textarea className="missingReasonEdit" value={item.reason} onChange={e => updateMissing({...item, reason:e.target.value})}/>        <button className="iconButton danger" title="Remove missing item" onClick={() => {if(window.confirm('Remove this missing item?')) removeMissing(item.id)}}><Trash2 size={15}/></button></article>)}</div></section>
      </div>}

      {activeTab === 'requirements' && <div className="requirementsGrid">
        <section className="panel"><div className="cardHeader"><span>CONFIRMED · {analysis.confirmed.length}</span></div>{analysis.confirmed.map(f => <FindingCard finding={f} key={f.id} onEdit={updated => updateFinding('confirmed', updated)} onRemove={id => removeFinding('confirmed', id)}/>)}</section>
        <section className="panel"><div className="cardHeader"><span>UNCLEAR · {analysis.unclear.length}</span></div>{analysis.unclear.map(f => <FindingCard finding={f} unclear key={f.id} onEdit={updated => updateFinding('unclear', updated)} onRemove={id => removeFinding('unclear', id)}/>)}</section>
        <section className="panel full"><div className="cardHeader"><span>VAGUE TERMS DETECTED</span></div>{analysis.vague_terms.map(v => <article className="vagueCard" key={v.id}><strong>{v.phrase}</strong><p>{v.explanation}</p><small>Suggested question</small><blockquote>{v.suggested_question}</blockquote></article>)}</section>
      </div>}

      {activeTab === 'brief' && <section className="briefEditor">
        <div className="briefToolbar"><div><span className="draftBadge">DRAFT</span><p>Editable project brief · client review required</p></div><div><button className="secondary" onClick={() => setBrief({...analysis.draft_brief})}><RotateCcw size={16}/>Reset</button><button className="primary" onClick={() => copy(briefText)}><Clipboard size={16}/>Copy brief</button></div></div>
        <div className="briefSections">{Object.entries(brief).map(([section,value]) => <article key={section}><div className="briefSectionHeader"><h3>{section}</h3><button className="iconButton" title={`Copy ${section}`} onClick={() => copy(Array.isArray(value)?value.join('\n'):value)}><Clipboard size={15}/></button></div>{Array.isArray(value) ? <textarea value={value.join('\n')} onChange={e => setBrief(prev => ({...prev,[section]:e.target.value.split('\n')}))}/> : <textarea value={value} onChange={e => setBrief(prev => ({...prev,[section]:e.target.value}))}/>}</article>)}</div>
      </section>}

      {activeTab === 'checklist' && <section className="panel checklistPanel">
        <div className="cardHeader"><div><span>DELIVERABLES</span><h2>Scope checklist</h2></div><div className="inlineActions"><button className="secondary" onClick={() => setChecklist(analysis.checklist.map(item => ({...item})))}><RotateCcw size={16}/>Reset</button><button className="primary" onClick={() => setChecklist([...checklist,{id:`custom-${Date.now()}`,name:'Custom deliverable',description:'Add an editable description',status:'To be confirmed',checked:false,source:'Added manually'}])}><Plus size={16}/>Add item</button></div></div>
        {checklist.map((item,index) => <article className="checklistRow" key={item.id}><button className={`checkBox ${item.checked?'checked':''}`} onClick={() => setChecklist(list => list.map((row,i) => i===index ? {...row,checked:!row.checked}:row))} aria-label={`Toggle ${item.name}`}>{item.checked && <Check size={14}/>}</button><div className="checklistFields"><input value={item.name} onChange={e => setChecklist(list=>list.map((row,i)=>i===index?{...row,name:e.target.value}:row))}/><textarea value={item.description} onChange={e => setChecklist(list=>list.map((row,i)=>i===index?{...row,description:e.target.value}:row))}/><small>Source: {item.source}</small></div><span className={`statusChip ${item.status==='Confirmed'?'confirmed':item.status==='Needs clarification'?'unclear':'missing'}`}>{item.status}</span><button className="iconButton danger" title={`Delete ${item.name}`} onClick={() => {if(window.confirm(`Delete ${item.name}?`)) setChecklist(list=>list.filter((_,i)=>i!==index))}}><Trash2 size={16}/></button></article>)}
      </section>}

      {activeTab === 'questions' && <section className="questionsPanel">
        <div className="questionToolbar"><button className="secondary" onClick={() => setQuestions(analysis.questions.map(question => ({...question})))}><RotateCcw size={16}/>Reset questions</button></div>
        {(['P1','P2','P3'] as const).map(priority => {
          const group = questions.filter(q => q.priority===priority)
          if (!group.length) return null
          return <section className="panel" key={priority}><div className="cardHeader"><div><span className={`priority ${priority.toLowerCase()}`}>{priority}</span><h2>{priority==='P1'?'Blocking':priority==='P2'?'Scope detail':'Preference / later'}</h2></div></div>{group.map(q => <article className="questionRow" key={q.id}><div className="questionText"><textarea value={q.question} onChange={e => setQuestions(list=>list.map(row=>row.id===q.id?{...row,question:e.target.value}:row))}/><p>{q.reason}</p></div><button className="iconButton" onClick={() => copy(q.question)} title="Copy question"><Clipboard size={16}/></button><button className="iconButton danger" onClick={() => {if(window.confirm('Remove this question?')) setQuestions(list=>list.filter(row=>row.id!==q.id))}}><Trash2 size={16}/></button></article>)}</section>
        })}
      </section>}
    </main>
  )
}

function getProjectId() {
  return localStorage.getItem('briefready-project-id') || ''
}

function ClarificationPage() {
  const projectId = getProjectId()
  const [questions, setQuestions] = useState<any[]>([])
  const [history, setHistory] = useState<any[]>([])
  const [responseDrafts, setResponseDrafts] = useState<Record<string,string>>({})
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [editResponseId,setEditResponseId] = useState('')
  const [editResponseText,setEditResponseText] = useState('')
  const load = async () => {
    if (!projectId) { setError('Analyse a project request first.'); return }
    try {
      const data = await clarificationApi.list(projectId)
      setQuestions(data.questions || [])
      setHistory(data.history || [])
    } catch (err) { setError(err instanceof Error ? err.message : 'Unable to load clarifications.') }
  }
  useMemo(() => { void load() }, [])
  const respond = async (questionId: string, status: string) => {
    setLoading(true); setError('')
    try {
      const data = await clarificationApi.respond(projectId, questionId, responseDrafts[questionId] || '', status)
      setQuestions(data.questions || [])
    } catch (err) { setError(err instanceof Error ? err.message : 'Unable to save response.') }
    finally { setLoading(false) }
  }
  const reanalyse = async () => {
    setLoading(true); setError('')
    try { await clarificationApi.reanalyse(projectId); await load() }
    catch (err) { setError(err instanceof Error ? err.message : 'Unable to reanalyse.') }
    finally { setLoading(false) }
  }
  return (
    <main className="content">
      <div className="pageHeading"><p className="eyebrow">CLIENT CLARIFICATION</p><h1>Requirement responses</h1></div>
      {error && <div className="errorBanner" role="alert">{error}</div>}
      <div className="clarificationToolbar"><button className="primary" disabled={loading || !projectId} onClick={reanalyse}><RotateCcw size={16}/>Reanalyse with accepted responses</button></div>
      {(['P1','P2','P3'] as const).map(priority => {
        const group = questions.filter(q => q.priority === priority)
        if (!group.length) return null
        return <section className="panel clarificationGroup" key={priority}>
          <div className="cardHeader"><div><span className={`priority ${priority.toLowerCase()}`}>{priority}</span><h2>{priority==='P1'?'Critical':priority==='P2'?'Important':'Optional'}</h2></div></div>
          {group.map(q => <article className="clarificationCard" key={q.id}>
            <div className="clarificationHead"><strong>{q.question}</strong><span className="statusChip missing">{q.status}</span></div>
            <p>{q.reason}</p>
            <textarea aria-label={`Response for ${q.question}`} value={responseDrafts[q.id] || ''} onChange={e => setResponseDrafts({...responseDrafts,[q.id]:e.target.value})} placeholder="Enter the exact client response…" />
            <div className="clarificationActions">
              <button className="secondary" disabled={loading || !(responseDrafts[q.id] || '').trim()} onClick={() => respond(q.id,'Answered')}>Save response</button>
              <button className="primary" disabled={loading || !(responseDrafts[q.id] || '').trim()} onClick={() => respond(q.id,'Accepted')}>Accept response</button>
              <button className="secondary" onClick={() => clarificationApi.status(projectId,q.id,'Needs Follow-up').then(load).catch(e=>setError(e.message))}>Needs follow-up</button>
              <button className="iconButton danger" title="Reject response" onClick={() => clarificationApi.status(projectId,q.id,'Rejected').then(load).catch(e=>setError(e.message))}><X size={16}/></button>
            </div>
            {q.responses?.map((r:any) => <div className="responseHistory" key={r.id}>
              {editResponseId === r.id ? <>
                <input aria-label="Edit client response" value={editResponseText} onChange={e=>setEditResponseText(e.target.value)} />
                <button className="secondary" onClick={async()=>{try {const data=await clarificationApi.editResponse(projectId,r.id,editResponseText);setQuestions(data.questions||[]);setEditResponseId('')} catch(e:any){setError(e.message)}}}>Save edit</button>
              </> : <>
                <b>{r.status}</b><span>{r.response}</span>
                <button className="secondary" onClick={()=>{setEditResponseId(r.id);setEditResponseText(r.response)}}>Edit</button>
              </>}
              <small>{new Date(r.created_at).toLocaleString()}</small>
            </div>)}
          </article>)}
        </section>
      })}
      {history.length>0 && <section className="panel"><div className="cardHeader"><span>CLARIFICATION HISTORY</span></div>{history.map(h => <article className="historyRow" key={h.id}><b>{h.status}</b><p>{h.explanation}</p><small>{new Date(h.created_at).toLocaleString()}</small></article>)}</section>}
    </main>
  )
}

function ScopePage() {
  const projectId = getProjectId()
  const [issues,setIssues] = useState<any[]>([])
  const [error,setError] = useState('')
  const load = async () => {
    if (!projectId) { setError('Analyse a project request first.'); return }
    try { setIssues((await scopeApi.list(projectId)).issues || []) } catch (err) { setError(err instanceof Error?err.message:'Unable to load scope.') }
  }
  useMemo(() => { void load() }, [])
  const validate = async () => {
    try { setIssues((await scopeApi.validate(projectId)).issues || []) } catch (err) { setError(err instanceof Error?err.message:'Unable to validate scope.') }
  }
  const resolve = async (issueId:string,status:string) => {
    try { setIssues((await scopeApi.updateIssue(projectId,issueId,status)).issues || []) } catch (err) { setError(err instanceof Error?err.message:'Unable to update issue.') }
  }
  return <main className="content"><div className="pageHeading"><p className="eyebrow">SCOPE VALIDATION</p><h1>Project risk and completeness</h1></div>{error && <div className="errorBanner" role="alert">{error}</div>}<div className="clarificationToolbar"><button className="primary" disabled={!projectId} onClick={validate}><ShieldCheck size={16}/>Validate scope</button></div><div className="scopeSummary"><b>{issues.length}</b><span>Total issues</span><b>{issues.filter(i=>i.status==='Open').length}</b><span>Open</span></div>{issues.map(issue=><article className={`scopeIssue severity-${issue.severity.toLowerCase()}`} key={issue.id}><div><span>{issue.severity}</span><strong>{issue.issue_type}</strong></div><h3>{issue.description}</h3><p>{issue.explanation}</p><small>Suggested: {issue.suggested_clarification}</small><div className="clarificationActions"><button className="secondary" onClick={()=>resolve(issue.id,'Resolved')}>Resolve</button><button className="secondary" onClick={()=>resolve(issue.id,'Accepted Risk')}>Accept risk</button></div></article>)}</main>
}

function VersionsPage() {
  const projectId = getProjectId()
  const [versions,setVersions] = useState<any[]>([])
  const [previous,setPrevious] = useState('')
  const [current,setCurrent] = useState('')
  const [report,setReport] = useState<any>(null)
  const [error,setError] = useState('')
  const load = async () => {
    if (!projectId) { setError('Analyse a project request first.'); return }
    try { const data=await versionApi.list(projectId); setVersions(data.versions||[]) } catch (err) { setError(err instanceof Error?err.message:'Unable to load versions.') }
  }
  useMemo(() => { void load() }, [])
  const saveVersion = async () => {
    try { await versionApi.create(projectId, `Scope snapshot ${versions.length+1}`); await load() } catch (err) { setError(err instanceof Error?err.message:'Unable to save version.') }
  }
  const compare = async () => {
    if (!previous || !current) { setError('Select two versions to compare.'); return }
    try { setReport((await versionApi.compare(projectId,previous,current)).report) } catch (err) { setError(err instanceof Error?err.message:'Unable to compare versions.') }
  }
  return <main className="content"><div className="pageHeading"><p className="eyebrow">VERSION HISTORY</p><h1>Scope snapshots and changes</h1></div>{error && <div className="errorBanner" role="alert">{error}</div>}<div className="clarificationToolbar"><button className="primary" disabled={!projectId} onClick={saveVersion}><Plus size={16}/>Save project version</button></div><div className="versionControls"><label>Previous<select value={previous} onChange={e=>setPrevious(e.target.value)}><option value="">Select version</option>{versions.map(v=><option value={v.id} key={v.id}>Version {v.version_number} — {v.name}</option>)}</select></label><label>Current<select value={current} onChange={e=>setCurrent(e.target.value)}><option value="">Select version</option>{versions.map(v=><option value={v.id} key={v.id}>Version {v.version_number} — {v.name}</option>)}</select></label><button className="secondary" disabled={!previous||!current} onClick={compare}>Compare versions</button></div><div className="versionGrid">{versions.map(v=><article className="versionCard" key={v.id}><span>VERSION {v.version_number}</span><strong>{v.name}</strong><small>{new Date(v.created_at).toLocaleString()}</small></article>)}</div>  {report && <section className="panel comparisonReport"><div className="cardHeader"><span>CHANGE IMPACT REPORT</span><button className="secondary" onClick={async()=>{const text=JSON.stringify(report,null,2); try {await navigator.clipboard.writeText(text)} catch {setError('Clipboard access was denied by the browser.')}}}><Clipboard size={15}/>Copy report</button></div>{report.changes.map((change:any,index:number)=><article className={`changeRow change-${change.change_type.toLowerCase()}`} key={index}><b>{change.change_type}</b><p>{change.explanation}</p><small>Confidence: {Math.round(change.confidence*100)}%</small></article>)}</section>}</main>
}

function SimplePage({ type }: { type: 'how'|'about' }) {
  return <main className="content simplePage"><p className="eyebrow">{type==='how'?'PROCESS':'ABOUT'}</p><h1>{type==='how'?'How BriefReady works':'About BriefReady'}</h1>{type==='how' ? <div className="steps"><article><b>01</b><h3>Paste a request</h3><p>Keep the original client message unchanged.</p></article><article><b>02</b><h3>Review evidence</h3><p>Confirmed findings are linked to exact source text.</p></article><article><b>03</b><h3>Edit and clarify</h3><p>Review the brief, checklist and client questions before sharing.</p></article></div> : <p className="aboutText">BriefReady helps freelancers and small teams understand what a client asked for before turning assumptions into project scope. It is a private, local-first MVP built for careful review.</p>}</main>
}

export default function App() {
  const [page,setPage] = useState<Page>('dashboard')
  const main =
    page === 'dashboard' ? <Dashboard setPage={setPage}/> :
    page === 'analysis' ? <AnalysisPage/> :
    page === 'clarification' ? <ClarificationPage/> :
    page === 'scope' ? <ScopePage/> :
    page === 'versions' ? <VersionsPage/> :
    <SimplePage type={page === 'how' ? 'how' : 'about'} />
  return <div className="appShell"><Sidebar page={page} setPage={setPage}/>{main}</div>
}
