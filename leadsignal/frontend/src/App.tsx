import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import {
  Activity, ArrowDown, Building2, CheckCircle2, ChevronDown, ChevronRight, CircleHelp,
  Compass, Copy, Database, Gauge, LayoutDashboard, Plus, Search, Sparkles, Workflow, Upload, Users, X,
} from 'lucide-react'
import { api, isProcessing, pipelineLabels, statuses, type ImportResult, type Lead, type Status } from './api'
import Discovery from './Discovery'
import { Button } from './components/ui/button'

type Panel = 'create' | 'import' | 'discover' | 'details' | 'help' | null
const fields = [
  { key: 'company_name', label: 'Company name', required: true, limit: 160 },
  { key: 'industry', label: 'Industry', limit: 160 },
  { key: 'website', label: 'Website', type: 'url', limit: 2083 },
  { key: 'contact_name', label: 'Contact name', limit: 160 },
  { key: 'contact_email', label: 'Contact email', type: 'email', limit: 254 },
  { key: 'contact_phone', label: 'Contact phone', type: 'tel', limit: 40 },
]
const csvExample = 'company_name,industry,website,contact_name,contact_email,contact_phone,description,status\nExample Company,Logistics,https://example.com,,,,"Tracks delivery confirmations by email.",New\n'

function Select({ label, value, onChange, children }: {
  label: string; value: string; onChange: (value: string) => void; children: ReactNode
}) {
  return <div className="select"><select aria-label={label} value={value} onChange={(event) => onChange(event.target.value)}>{children}</select><ChevronDown size={15} /></div>
}

function Modal({ title, onClose, children, drawer, busy }: {
  title: string; onClose: () => void; children: ReactNode; drawer: boolean; busy: boolean
}) {
  const dialog = useRef<HTMLDialogElement>(null)
  useEffect(() => { dialog.current?.showModal() }, [])
  return <dialog ref={dialog} className={drawer ? 'dialog drawer' : 'dialog'} aria-labelledby="dialog-title"
    onCancel={(event) => { event.preventDefault(); if (!busy) onClose() }}>
    <div className="dialog-heading">
      <h2 id="dialog-title">{title}</h2>
      <Button variant="ghost" aria-label="Close dialog" disabled={busy} onClick={onClose}><X size={20} /></Button>
    </div>
    <div className="dialog-body">{children}</div>
  </dialog>
}

export default function App() {
  const [leads, setLeads] = useState<Lead[]>([])
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState('')
  const [notice, setNotice] = useState('')
  const [copied, setCopied] = useState(false)
  const [query, setQuery] = useState('')
  const [status, setStatus] = useState('')
  const [industry, setIndustry] = useState('')
  const [stage, setStage] = useState('')
  const [pollError, setPollError] = useState('')
  const [sort, setSort] = useState<'newest' | 'score' | 'company'>('newest')
  const [panel, setPanel] = useState<Panel>(null)
  const [selected, setSelected] = useState<number>()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function load() {
    setLoading(true)
    setLoadError('')
    try { setLeads(await api<Lead[]>('/leads')) }
    catch (failure) { setLoadError((failure as Error).message) }
    finally { setLoading(false) }
  }
  useEffect(() => { void load() }, [])

  const processing = leads.some((lead) => isProcessing(lead.pipeline_stage))
  useEffect(() => {
    if (!processing) return
    let current = true
    let timer: ReturnType<typeof setTimeout>
    async function refresh() {
      try {
        const updated = await api<Lead[]>('/leads')
        if (current) { setLeads(updated); setPollError('') }
      } catch {
        if (current) setPollError('Workflow status could not refresh. Reconnecting…')
      } finally {
        if (current) timer = setTimeout(refresh, 2000)
      }
    }
    timer = setTimeout(refresh, 2000)
    return () => { current = false; clearTimeout(timer) }
  }, [processing])

  const active = leads.find((lead) => lead.id === selected)
  const industries = [...new Set(leads.flatMap((lead) => lead.industry ? [lead.industry] : []))].sort()
  const scored = leads.flatMap((lead) => lead.analysis ? [lead.analysis.score] : [])
  const qualified = leads.filter((lead) => lead.status === 'Qualified').length
  const average = scored.length ? Math.round(scored.reduce((sum, score) => sum + score, 0) / scored.length) : '—'
  const metrics = [
    { label: 'Total leads', value: leads.length, hint: 'Companies in your workspace', icon: Users, tone: 'violet' },
    { label: 'Qualified leads', value: qualified, hint: 'Marked qualified', icon: CheckCircle2, tone: 'green' },
    { label: 'Average score', value: average, hint: 'Across analyzed leads', icon: Gauge, tone: 'blue' },
    { label: 'Analyzed leads', value: scored.length, hint: 'With an automation assessment', icon: Sparkles, tone: 'orange' },
  ]
  const visible = leads.filter((lead) => {
    const searchable = [lead.company_name, lead.industry, lead.website, lead.contact_name, lead.contact_email, lead.contact_phone, lead.description]
    return (!status || lead.status === status) && (!industry || lead.industry === industry)
      && (!stage || lead.pipeline_stage === stage) && searchable.some((value) => value?.toLowerCase().includes(query.trim().toLowerCase()))
  }).sort((a, b) => {
    if (sort === 'score') return (b.analysis?.score ?? -1) - (a.analysis?.score ?? -1) || b.id - a.id
    if (sort === 'company') return a.company_name.localeCompare(b.company_name)
    return b.id - a.id
  })

  function open(next: Panel, id?: number) {
    setSelected(id)
    setCopied(false)
    setError('')
    setPanel(next)
  }

  async function run(action: () => Promise<void>) {
    setBusy(true)
    setError('')
    setNotice('')
    try { await action() }
    catch (failure) { setError((failure as Error).message) }
    finally { setBusy(false) }
  }

  function submitLead(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const values = Object.fromEntries([...new FormData(event.currentTarget)].filter(([, value]) => String(value).trim()))
    void run(async () => {
      const lead = await api<Lead>('/leads', 'POST', values)
      setLeads((current) => [lead, ...current])
      setNotice('Lead added.')
      open('details', lead.id)
    })
  }

  function imported(result: ImportResult) {
    open(null)
    const skipped = result.duplicates.length
    setNotice(`${result.imported} ${result.imported === 1 ? 'lead' : 'leads'} imported${skipped ? ` · ${skipped} duplicate${skipped === 1 ? '' : 's'} skipped` : ''}.`)
    void load()
  }

  function submitImport(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const payload = new FormData(event.currentTarget)
    void run(async () => {
      imported(await api<ImportResult>('/leads/import', 'POST', payload))
    })
  }

  function updateLead(path: string, method: string, body?: object) {
    void run(async () => {
      const updated = await api<Lead>(path, method, body)
      setLeads((current) => current.map((lead) => lead.id === updated.id ? updated : lead))
    })
  }

  return <div className="shell">
    <aside className="sidebar">
      <a className="brand" href="/" aria-label="LeadSignal home"><span className="brand-icon"><Activity size={21} /></span>LeadSignal</a>
      <div className="side-content">
        <p className="nav-label">WORKSPACE</p>
        <a href="#overview" className="nav-item"><LayoutDashboard size={18} /> Overview</a>
        <a href="#leads" className="nav-item"><Users size={18} /> Leads</a>
      </div>
      <div className="sidebar-footer">
        <button className="nav-item" onClick={() => open('help')}><CircleHelp size={18} /> Help &amp; info</button>
        <span className="local-label"><Database size={16} /> Local workspace</span>
      </div>
    </aside>

    <div className="workspace">
      <header className="topbar"><span>Workspace</span><ChevronRight size={14} /><strong>Overview</strong></header>
      <main id="overview">
        <div className="page-heading">
          <div><h1>Lead overview</h1><p>Manage leads and assess their fit for automation.</p></div>
          <div className="actions">
            <Button variant="outline" onClick={() => open('discover')}><Compass size={17} /> Discover</Button>
            <Button variant="outline" onClick={() => open('import')}><Upload size={16} /> Import CSV</Button>
            <Button onClick={() => open('create')}><Plus size={18} /> Add lead</Button>
          </div>
        </div>

        <section className="metrics" aria-label="Lead statistics">
          {metrics.map(({ icon: Icon, label, value, hint, tone }) => <article key={label} className="metric">
            <div className={`metric-icon ${tone}`}><Icon size={20} /></div><p>{label}</p>
            <strong>{loading || loadError ? '—' : value}</strong><small>{hint}</small>
          </article>)}
        </section>

        <section className="table-card" id="leads" aria-labelledby="leads-title">
          <div className="table-heading"><div><h2 id="leads-title">Leads</h2><p>Review company details, scores and qualification status.</p></div>
            <span className="count">{leads.length} total</span>
          </div>
          <div className="toolbar">
            <label className="search"><Search size={17} /><input type="search" aria-label="Search leads" placeholder="Search leads…" value={query} onChange={(event) => setQuery(event.target.value)} /></label>
            <Select label="Filter by status" value={status} onChange={setStatus}><option value="">All statuses</option>{statuses.map((value) => <option key={value}>{value}</option>)}</Select>
            <Select label="Filter by industry" value={industry} onChange={setIndustry}><option value="">All industries</option>{industries.map((value) => <option key={value}>{value}</option>)}</Select>
            <Select label="Filter by pipeline stage" value={stage} onChange={setStage}><option value="">All pipeline stages</option>{Object.entries(pipelineLabels).map(([key, label]) => <option key={key} value={key}>{label}</option>)}</Select>
          </div>
          {pollError && <p className="empty" role="status">{pollError}</p>}
          {loadError ? <div className="empty" role="alert">{loadError} <Button variant="outline" onClick={() => void load()}>Retry</Button></div> :
          loading ? <p className="empty" role="status">Loading leads…</p> :
          visible.length === 0 ? <p className="empty">{leads.length ? 'No leads match your search and filters.' : 'Add or import a lead to get started.'}</p> :
          <div className="table-scroll" tabIndex={0} role="region" aria-label="Lead table"><table>
            <thead><tr>
              <th aria-sort={sort === 'company' ? 'ascending' : 'none'}><button onClick={() => setSort(sort === 'company' ? 'newest' : 'company')}>Company {sort === 'company' && <ArrowDown size={13} className="rotate-180" />}</button></th>
              <th>Industry</th><th>Contact</th><th>Status</th><th>Pipeline</th>
              <th aria-sort={sort === 'score' ? 'descending' : 'none'}><button onClick={() => setSort(sort === 'score' ? 'newest' : 'score')}>AI score <ArrowDown size={13} /></button></th>
              <th><span className="sr-only">Details</span></th>
            </tr></thead>
            <tbody>{visible.map((lead) => <tr key={lead.id}>
              <td><div className="company"><span className={`company-icon tone-${lead.id % 5}`}><Building2 size={17} /></span><div>
                <button className="company-name" onClick={() => open('details', lead.id)}>{lead.company_name}</button>
                {lead.website && <small>{new URL(lead.website).hostname}</small>}
              </div></div></td>
              <td>{lead.industry ?? '—'}</td>
              <td>{lead.contact_name ?? lead.contact_email ?? '—'}{lead.contact_name && lead.contact_email && <small>{lead.contact_email}</small>}</td>
              <td><span className={`badge ${lead.status.toLowerCase()}`}>{lead.status}</span></td>
              <td><span className={`badge pipeline-${lead.pipeline_stage}`}>{pipelineLabels[lead.pipeline_stage]}</span></td>
              <td>{lead.analysis ? <span className="score">{lead.analysis.score}<small>/100</small></span> : <span className="muted">—</span>}</td>
              <td><Button variant="ghost" className="px-2" aria-label={`View ${lead.company_name}`} onClick={() => open('details', lead.id)}><ChevronRight size={17} /></Button></td>
            </tr>)}</tbody>
          </table></div>}
          {!loading && !loadError && <footer className="table-footer">Showing {visible.length} of {leads.length} leads</footer>}
        </section>
      </main>
    </div>

    {notice && <div className="notice" role="status"><CheckCircle2 size={18} />{notice}<button aria-label="Dismiss message" onClick={() => setNotice('')}><X size={17} /></button></div>}
    {panel && <Modal key={panel} title={panel === 'details' ? active?.company_name ?? 'Lead details' : { create: 'Add lead', import: 'Import CSV', discover: 'Discover leads', help: 'About LeadSignal' }[panel]} onClose={() => open(null)} busy={busy} drawer={panel === 'details'}>
      {error && <p className="error" role="alert">{error}</p>}
      {panel === 'create' && <form onSubmit={submitLead} className="form-grid">
        {fields.map((field) => <label key={field.key}>{field.label}{field.required && ' *'}
          <input name={field.key} type={field.type ?? 'text'} required={field.required} maxLength={field.limit} />
        </label>)}
        <label className="full">Business description<textarea name="description" rows={4} maxLength={4000} /></label>
        <label>Status<select name="status" defaultValue="New">{statuses.map((value) => <option key={value}>{value}</option>)}</select></label>
        <div className="dialog-actions full"><Button type="button" variant="outline" onClick={() => open(null)} disabled={busy}>Cancel</Button><Button disabled={busy}>{busy ? 'Saving…' : 'Save lead'}</Button></div>
      </form>}
      {panel === 'import' && <form onSubmit={submitImport} className="stack">
        <p>Upload a UTF-8 CSV with a <code>company_name</code> column. Other fields can be blank. The limit is 1 MB or 1,000 leads per import.</p>
        <a className="text-link" download="leadsignal-template.csv" href={`data:text/csv;charset=utf-8,${encodeURIComponent(csvExample)}`}>Download CSV template</a>
        <label>CSV file<input required name="file" type="file" accept=".csv,text/csv" /></label>
        <div className="dialog-actions"><Button type="button" variant="outline" onClick={() => open(null)} disabled={busy}>Cancel</Button><Button disabled={busy}>{busy ? 'Importing…' : 'Import leads'}</Button></div>
      </form>}
      {panel === 'discover' && <Discovery onImport={imported} />}
      {panel === 'details' && active && <div className="stack">
        <div className="detail-status"><label htmlFor="detail-status">Qualification status</label><select id="detail-status" value={active.status} disabled={busy} onChange={(event) => updateLead(`/leads/${active.id}`, 'PATCH', { status: event.target.value as Status })}>{statuses.map((value) => <option key={value}>{value}</option>)}</select></div>
        <section className="detail-section stack">
          <div className="analysis-heading"><h3 className="workflow-title"><Workflow size={18} /> Processing pipeline</h3><span role="status" className={`badge pipeline-${active.pipeline_stage}`}>{pipelineLabels[active.pipeline_stage]}</span></div>
          {active.workflow_error && <p role="alert" className="error">{active.workflow_error}</p>}
          <div className="workflow-meta">
            {active.attempts > 0 && <span>Attempt {active.attempts}</span>}
            {active.source_id && <a className="text-link" href={`https://www.wikidata.org/wiki/${active.source_id}`} target="_blank" rel="noreferrer">Wikidata source</a>}
          </div>
          <div><Button variant="outline" disabled={busy || isProcessing(active.pipeline_stage)}
            onClick={() => updateLead(`/leads/${active.id}/process`, 'POST')}>
            {active.pipeline_stage === 'failed' ? 'Retry processing' : active.pipeline_stage === 'complete' ? 'Run again' : 'Process lead'}
          </Button></div>
        </section>
        <dl className="detail-grid">
          {fields.slice(1).map(({ key, label }) => {
            const value = active[key as keyof Lead] as string | null
            return <div key={key}><dt>{label}{active.sourced_fields.includes(key) && <small className="source-marker">Wikidata</small>}</dt><dd>{key === 'website' && value ? <a href={value} target="_blank" rel="noreferrer">{value}</a> : value ?? '—'}</dd></div>
          })}
        </dl>
        <section className="detail-section"><h3>Business description {active.sourced_fields.includes('description') && <small className="source-marker">Wikidata</small>}</h3><p>{active.description ?? 'No description supplied.'}</p></section>
        <section className="analysis stack">
          <div className="analysis-heading"><h3><Sparkles size={18} /> Automation assessment</h3>{active.analysis && <span className="score">{active.analysis.score}<small>/100</small></span>}</div>
          {active.analysis ? <>
            <p><strong>{active.analysis.score >= 70 ? 'Strong automation fit' : active.analysis.score >= 40 ? 'Potential automation fit' : 'Limited automation evidence'}</strong></p>
            <p>{active.analysis.reasoning}</p>
            {active.analysis.opportunities.length > 0 && <div><h4>Potential opportunities</h4><ul>{active.analysis.opportunities.map((item, index) => <li key={index}>{item}</li>)}</ul></div>}
          </> : <p>Analyze the supplied company information to generate a score and identify potential opportunities.</p>}
          <div><Button disabled={busy || isProcessing(active.pipeline_stage)} onClick={() => updateLead(`/leads/${active.id}/analyze`, 'POST')}><Sparkles size={16} /> {busy ? 'Working…' : active.analysis ? 'Analyze again' : 'Analyze lead'}</Button></div>
        </section>
        {active.draft && <section className="detail-section stack">
          <div className="analysis-heading"><h3>Outreach draft</h3>
            <Button variant="outline" onClick={() => {
              const draft = active.draft
              if (draft) void navigator.clipboard.writeText(`Subject: ${draft.subject}\n\n${draft.body}`)
                .then(() => setCopied(true)).catch(() => setError('Clipboard is unavailable. Select and copy the draft text.'))
            }}><Copy size={15} /> {copied ? 'Copied' : 'Copy draft'}</Button>
          </div>
          <p><strong>{active.draft.subject}</strong></p><p className="draft-body">{active.draft.body}</p>
          <p className="muted">Review the draft and replace the sender placeholder before using it.</p>
        </section>}
      </div>}
      {panel === 'help' && <div className="stack"><p>LeadSignal stores leads in SQLite and uses local Ollama inference to assess automation opportunities from supplied company information.</p><p>Demo companies and their example assessments are synthetic. New leads start processing automatically. Open a lead to see its workflow progress, sources and outreach draft.</p></div>}
    </Modal>}
  </div>
}
