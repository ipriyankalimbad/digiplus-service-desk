import React, { useEffect, useState } from 'react'
import { api } from './api'
import { Incident, KnowledgeResult } from './types'

type View = 'dashboard' | 'create' | { detail: number }

export default function App() {
  const [view, setView] = useState<View>('dashboard')
  const [incidents, setIncidents] = useState<Incident[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => { loadIncidents() }, [])

  async function loadIncidents() {
    setLoading(true); setError(null)
    try {
      const data = await api.listIncidents()
      setIncidents(data)
    } catch (e: any) { setError(e.message || 'Failed to load') }
    setLoading(false)
  }

  function openCreate() { setView('create') }
  function openDetail(id: number) { setView({ detail: id }) }
  function backToList() { setView('dashboard') }

  return (
    <div className="app">
      <header className="header">
        <h1>🎫 DigiPlus Service Desk</h1>
        <div className="controls">
          <button onClick={openCreate} className="primary">+ Create Incident</button>
        </div>
      </header>

      <main className="main">
        {typeof view === 'string' && view === 'dashboard' && (
          <Dashboard incidents={incidents} loading={loading} error={error} onRefresh={loadIncidents} onOpen={openDetail} />
        )}
        {typeof view === 'string' && view === 'create' && (
          <CreateIncident onCreated={(inc) => { setIncidents(prev => [inc, ...prev]); setView({ detail: inc.id }) }} onCancel={backToList} />
        )}
        {typeof view !== 'string' && 'detail' in view && (
          <IncidentDetails id={view.detail} onBack={backToList} onUpdated={() => loadIncidents()} />
        )}
      </main>
    </div>
  )
}

function Dashboard({ incidents, loading, error, onRefresh, onOpen }: { incidents: Incident[], loading: boolean, error: string | null, onRefresh: () => void, onOpen: (id: number) => void }) {
  const total = incidents.length
  const open = incidents.filter(i => i.status === 'OPEN').length
  const inprogress = incidents.filter(i => i.status === 'IN_PROGRESS').length
  const resolved = incidents.filter(i => i.status === 'RESOLVED').length

  return (
    <div>
      <section className="cards">
        <div className="card">Total<br/><strong>{total}</strong></div>
        <div className="card">Open<br/><strong>{open}</strong></div>
        <div className="card">In Progress<br/><strong>{inprogress}</strong></div>
        <div className="card">Resolved<br/><strong>{resolved}</strong></div>
      </section>

      <section>
        <h2>Recent incidents</h2>
        <div className="list-actions"><button onClick={onRefresh}>Refresh</button></div>
        {loading && <div>Loading...</div>}
        {error && <div className="error">{error}</div>}
        {!loading && incidents.length === 0 && <div className="empty">No incidents yet.</div>}
        <div className="list">
          {incidents.map(i => (
            <div key={i.id} className="list-item" onClick={() => onOpen(i.id)}>
              <div className="left"><strong>{i.incident_number}</strong><div className="muted">{i.title}</div></div>
              <div className="right"><span className={`badge status ${i.status.toLowerCase()}`}>{i.status}</span> <span className={`badge priority ${i.priority.toLowerCase()}`}>{i.priority}</span></div>
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}

function CreateIncident({ onCreated, onCancel }: { onCreated: (inc: Incident) => void, onCancel: () => void }){
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [priority, setPriority] = useState('MEDIUM')
  const [category, setCategory] = useState('OTHER')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function submit(e?: any){
    e?.preventDefault(); setError(null)
    if (!title.trim() || !description.trim()) { setError('Title and description are required'); return }
    setLoading(true)
    try{
      const payload = { title: title.trim(), description: description.trim(), priority, category }
      const inc = await api.createIncident(payload)
      onCreated(inc)
    }catch(e:any){ setError(e.message || 'Failed to create') }
    setLoading(false)
  }

  return (
    <div className="card form">
      <h2>Create Incident</h2>
      {error && <div className="error">{error}</div>}
      <form onSubmit={submit}>
        <label>Title<input value={title} onChange={e=>setTitle(e.target.value)} /></label>
        <label>Description<textarea value={description} onChange={e=>setDescription(e.target.value)} /></label>
        <label>Priority<select value={priority} onChange={e=>setPriority(e.target.value)}><option>LOW</option><option>MEDIUM</option><option>HIGH</option></select></label>
        <label>Category<select value={category} onChange={e=>setCategory(e.target.value)}><option>NETWORK</option><option>SOFTWARE</option><option>HARDWARE</option><option>DATABASE</option><option>SECURITY</option><option>ACCESS</option><option>EMAIL</option><option>OTHER</option></select></label>
        <div className="form-actions">
          <button type="button" onClick={onCancel}>Cancel</button>
          <button type="submit" className="primary" disabled={loading}>{loading? 'Creating...' : 'Create'}</button>
        </div>
      </form>
    </div>
  )
}

function IncidentDetails({ id, onBack, onUpdated }: { id: number, onBack: () => void, onUpdated: () => void }){
  const [incident, setIncident] = useState<Incident | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [aiLoading, setAiLoading] = useState(false)
  const [resolveText, setResolveText] = useState('')

  useEffect(()=>{ load() }, [id])
  async function load(){ setLoading(true); setError(null)
    try{
      const data = await api.getIncident(id)
      // Preserve any existing relevant_knowledge produced by a recent analyze() call
      try {
        const currentRelevant = incident?.ai_analysis?.relevant_knowledge
        if (currentRelevant && currentRelevant.length > 0) {
          if (!data.ai_analysis) data.ai_analysis = {}
          if (!data.ai_analysis.relevant_knowledge || data.ai_analysis.relevant_knowledge.length === 0) {
            data.ai_analysis.relevant_knowledge = currentRelevant
          }
        }
      } catch (_) {
        // ignore merging errors — fall back to fetched data
      }
      setIncident(data);
    } catch(e:any){ setError(e.message || 'Failed'); }
    setLoading(false)
  }

  async function analyze(){ if(!incident) return; setAiLoading(true); setError(null)
    try{
      const res = await api.analyzeIncident(id) // returns analysis + relevant_knowledge
      // response shape may be { analysis, relevant_knowledge } or similar — normalize
      const analysis = res.analysis ?? res.ai_analysis ?? res
      const relevant = res.relevant_knowledge ?? res.relevantKnowledge ?? analysis?.relevant_knowledge ?? analysis?.relevantKnowledge ?? null

      // merge into current incident state so UI immediately reflects returned data
      setIncident(prev => {
        if (!prev) return prev
        const newAi = { ...(prev.ai_analysis ?? {}), ...(analysis || {}) }
        if (relevant) newAi.relevant_knowledge = relevant
        return { ...prev, ai_analysis: newAi }
      })

      // still call onUpdated to refresh list counts elsewhere
      onUpdated()
    }catch(e:any){ setError(e.message || 'AI failed') }
    setAiLoading(false)
  }

  async function startProgress(){ if(!incident) return; setError(null)
    try{ await api.updateIncident(id, { status: 'IN_PROGRESS' }); await load(); onUpdated(); } catch(e:any){ setError(e.message || 'Failed') }
  }

  async function resolve(){ if(!incident) return; if(!resolveText.trim()){ setError('Resolution is required'); return }
    try{ await api.updateIncident(id, { status: 'RESOLVED', resolution: resolveText.trim() }); await load(); onUpdated(); } catch(e:any){ setError(e.message || 'Failed to resolve') }
  }

  if (loading) return <div>Loading...</div>
  if (error) return <div className="error">{error}</div>
  if (!incident) return <div className="empty">Incident not found</div>

  const ai = incident.ai_analysis

  return (
    <div>
      <button onClick={onBack} className="link">← Back</button>
      <div className="card">
        <h2>{incident.incident_number} — {incident.title}</h2>
        <div className="meta">
          <span className={`badge status ${incident.status.toLowerCase()}`}>{incident.status}</span>
          <span className={`badge priority ${incident.priority.toLowerCase()}`}>{incident.priority}</span>
          <span className="muted">{incident.category}</span>
        </div>
        <p>{incident.description}</p>
        <div className="actions">
          <button onClick={analyze} disabled={aiLoading}>🤖 Analyze with AI</button>
          {incident.status === 'OPEN' && <button onClick={startProgress}>Move to IN_PROGRESS</button>}
        </div>
      </div>

      <div className="card">
        <h3>🤖 AI Analysis</h3>
        {!ai && <div>No AI analysis yet. Click "Analyze with AI".</div>}
        {ai && (
          <div>
            <p><strong>Summary:</strong> {ai.summary}</p>
            <p><strong>Likely cause:</strong> {ai.likely_cause}</p>
            <p><strong>Confidence:</strong> {ai.confidence}</p>
            <p><strong>Investigation steps:</strong></p>
            <ol>{(ai.investigation_steps||[]).map((s:string,i:number)=>(<li key={i}>{s}</li>))}</ol>
            <p><strong>Suggested resolution:</strong> {ai.suggested_resolution}</p>
          </div>
        )}
      </div>

      <div className="card">
        <h3>📚 Relevant Knowledge</h3>
        {/* knowledge retrieval shown via ai response; we fetch incident again after analysis */}
        {ai && ai.relevant_knowledge && ai.relevant_knowledge.length>0 ? (
          <ul>
            {ai.relevant_knowledge.map((k:KnowledgeResult)=> (
              <li key={k.id}>{k.title} — <span className="muted">{k.category}</span> — {Math.round(k.similarity_score*100)}%</li>
            ))}
          </ul>
        ) : <div>No relevant articles found.</div>}
      </div>

      <div className="card">
        <h3>📝 Resolution</h3>
        <textarea value={resolveText} onChange={e=>setResolveText(e.target.value)} placeholder="Describe the resolution..." />
        <div className="form-actions">
          <button onClick={resolve} className="primary">Resolve incident</button>
        </div>
      </div>
    </div>
  )
}
