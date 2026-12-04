import { useState, type FormEvent } from 'react'
import { Search } from 'lucide-react'
import { api, type ImportResult, type Lead } from './api'
import { Button } from './components/ui/button'

type Candidate = Pick<Lead, 'company_name' | 'website' | 'description'> & { source_id: string }

export default function Discovery({ onImport }: { onImport: (result: ImportResult) => void }) {
  const [results, setResults] = useState<Candidate[] | null>(null)
  const [selected, setSelected] = useState<string[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function run(action: () => Promise<void>) {
    setBusy(true)
    setError('')
    try { await action() }
    catch (failure) { setError((failure as Error).message) }
    finally { setBusy(false) }
  }

  function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const keyword = String(new FormData(event.currentTarget).get('keyword')).trim()
    setSelected([])
    setResults(null)
    void run(async () => setResults(await api<Candidate[]>(`/discovery?q=${encodeURIComponent(keyword)}`)))
  }

  function importSelected() {
    void run(async () => onImport(await api<ImportResult>('/discovery/import', 'POST', { ids: selected })))
  }

  return <div className="stack">
    <p>Search Wikidata for organizations with a listed industry and official website.</p>
    <form className="discovery-search" onSubmit={search}>
      <input name="keyword" aria-label="Company or industry keyword" placeholder="e.g. logistics" required minLength={2} maxLength={100} />
      <Button disabled={busy}><Search size={16} /> Search</Button>
    </form>
    {busy && <p role="status">Working…</p>}
    {error && <p className="error" role="alert">{error}</p>}
    {results?.length === 0 && <p>No matching organizations found. Try a different keyword.</p>}
    {!!results?.length && <ul className="discovery-results">
      {results.map((result) => <li key={result.source_id}>
        <label><input type="checkbox" checked={selected.includes(result.source_id)} disabled={busy} onChange={(event) => {
          const checked = event.target.checked
          setSelected((current) => checked ? [...current, result.source_id] : current.filter((id) => id !== result.source_id))
        }} />
        <span><strong>{result.company_name}</strong>{result.description && <small>{result.description}</small>}</span></label>
        <a className="text-link" href={`https://www.wikidata.org/wiki/${result.source_id}`} target="_blank" rel="noreferrer">Source</a>
      </li>)}
    </ul>}
    {!!results?.length && <div className="dialog-actions"><Button type="button" disabled={busy || !selected.length} onClick={importSelected}>Import selected ({selected.length})</Button></div>}
  </div>
}
