import React, { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Activity, Plus, Search } from 'lucide-react'
import { apiRequest } from '../lib/api'
import { formatDate, humanize, statusBadgeTone } from '../lib/format'
import type { Activity as ActivityItem, ClientListResponse } from '../types'
import { Badge, Card, LoadingState, Modal, PageHeader, Toast } from '../components/ui'

export function ActivitiesPage() {
  const [items, setItems] = useState<ActivityItem[]>([])
  const [clients, setClients] = useState<{ id: number; company_name: string }[]>([])
  const [typeFilter, setTypeFilter] = useState('')
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [toast, setToast] = useState<string | null>(null)
  const [form, setForm] = useState({
    client_id: '',
    activity_type: 'call',
    subject: '',
    summary: '',
    outcome: 'Aligned',
    sentiment_hint: 'positive',
    duration_minutes: 30,
    create_follow_up_task: true,
    follow_up_title: '',
    follow_up_due_date: new Date(Date.now() + 5 * 86_400_000).toISOString().slice(0, 10),
    follow_up_priority: 'medium',
  })

  const load = useCallback(async () => {
    setLoading(true)
    const p = new URLSearchParams({ limit: '100' })
    if (typeFilter) p.set('activity_type', typeFilter)
    if (search.trim()) p.set('search', search.trim())
    const data = await apiRequest<ActivityItem[]>(`/activities?${p.toString()}`)
    setItems(data)
    setLoading(false)
  }, [typeFilter, search])

  useEffect(() => {
    load()
  }, [load])

  useEffect(() => {
    apiRequest<ClientListResponse>('/clients?page_size=200').then((r) => {
      setClients(r.items.map((c) => ({ id: c.id, company_name: c.company_name })))
      if (r.items.length > 0) setForm((f) => ({ ...f, client_id: f.client_id || String(r.items[0].id) }))
    })
  }, [])

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    await apiRequest('/activities', {
      method: 'POST',
      body: JSON.stringify({
        ...form,
        client_id: Number(form.client_id),
        duration_minutes: Number(form.duration_minutes),
        follow_up_title: form.follow_up_title || undefined,
      }),
    })
    setModalOpen(false)
    setForm((f) => ({ ...f, subject: '', summary: '', follow_up_title: '' }))
    setToast('Interaction logged & linked health score refreshed.')
    setTimeout(() => setToast(null), 3200)
    load()
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Interactions & Activity Timeline"
        description="Track calls, emails, meetings, QBRs, feedback follow-ups, and escalations across every client."
        actions={
          <button type="button" onClick={() => setModalOpen(true)} className="ciq-btn-primary">
            <Plus className="h-4 w-4" /> Log Interaction
          </button>
        }
      />

      <Card className="p-4">
        <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
          <div className="relative md:col-span-2">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input className="ciq-input pl-9" placeholder="Search subject, summary, or client..." value={search} onChange={(e) => setSearch(e.target.value)} />
          </div>
          <select className="ciq-input" value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)}>
            <option value="">All Activity Types</option>
            {['call', 'email', 'meeting', 'qbr', 'feedback', 'note', 'escalation'].map((t) => <option key={t} value={t}>{humanize(t)}</option>)}
          </select>
        </div>
      </Card>

      <Card className="p-5">
        {loading ? <LoadingState label="Loading activity timeline..." /> : (
          <div className="space-y-4 border-l-2 border-teal-500/25 pl-5">
            {items.map((a) => (
              <div key={a.id} className="relative rounded-xl border border-warm-100 bg-warm-50/40 p-4 dark:border-charcoal-700 dark:bg-charcoal-850">
                <span className="absolute -left-[27px] top-5 flex h-3 w-3 items-center justify-center rounded-full bg-teal-500 ring-4 ring-white dark:ring-charcoal-800" />
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge tone={a.activity_type === 'escalation' ? 'rose' : 'teal'}>{humanize(a.activity_type)}</Badge>
                    <span className="text-sm font-semibold">{a.subject}</span>
                    <Link to={`/clients/${a.client_id}`} className="text-xs font-semibold text-teal-600 hover:underline dark:text-teal-400">
                      @ {a.client_name}
                    </Link>
                  </div>
                  <span className="text-xs text-slate-400">{formatDate(a.occurred_at)} · {a.user_name || 'System'}</span>
                </div>
                <p className="mt-2 text-xs leading-relaxed text-slate-600 dark:text-slate-300">{a.summary}</p>
                <div className="mt-2.5 flex flex-wrap items-center gap-3 text-[11px] text-slate-500">
                  {a.outcome && <span>Outcome: <strong>{a.outcome}</strong></span>}
                  {a.duration_minutes ? <span>Duration: <strong>{a.duration_minutes}m</strong></span> : null}
                  {a.sentiment_hint && <Badge tone={statusBadgeTone(a.sentiment_hint)}>{a.sentiment_hint}</Badge>}
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Log Client Interaction" subtitle="Optionally create a linked follow-up task in the same step.">
        <form onSubmit={submit} className="space-y-4">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="ciq-label">Client *</label>
              <select className="ciq-input" value={form.client_id} onChange={(e) => setForm({ ...form, client_id: e.target.value })} required>
                {clients.map((c) => <option key={c.id} value={c.id}>{c.company_name}</option>)}
              </select>
            </div>
            <div>
              <label className="ciq-label">Type</label>
              <select className="ciq-input" value={form.activity_type} onChange={(e) => setForm({ ...form, activity_type: e.target.value })}>
                {['call', 'email', 'meeting', 'qbr', 'feedback', 'note', 'escalation'].map((t) => <option key={t} value={t}>{humanize(t)}</option>)}
              </select>
            </div>
          </div>
          <div>
            <label className="ciq-label">Subject *</label>
            <input className="ciq-input" value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} required />
          </div>
          <div>
            <label className="ciq-label">Summary *</label>
            <textarea rows={3} className="ciq-input" value={form.summary} onChange={(e) => setForm({ ...form, summary: e.target.value })} required />
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="ciq-label">Outcome</label>
              <input className="ciq-input" value={form.outcome} onChange={(e) => setForm({ ...form, outcome: e.target.value })} />
            </div>
            <div>
              <label className="ciq-label">Sentiment</label>
              <select className="ciq-input" value={form.sentiment_hint} onChange={(e) => setForm({ ...form, sentiment_hint: e.target.value })}>
                <option value="positive">Positive</option>
                <option value="neutral">Neutral</option>
                <option value="negative">Negative</option>
              </select>
            </div>
            <div>
              <label className="ciq-label">Minutes</label>
              <input type="number" min={0} className="ciq-input" value={form.duration_minutes} onChange={(e) => setForm({ ...form, duration_minutes: Number(e.target.value) })} />
            </div>
          </div>
          <div className="rounded-xl border border-warm-200 bg-warm-50/70 p-3 dark:border-charcoal-700 dark:bg-charcoal-850">
            <label className="flex items-center gap-2 text-xs font-semibold">
              <input type="checkbox" checked={form.create_follow_up_task} onChange={(e) => setForm({ ...form, create_follow_up_task: e.target.checked })} />
              Create follow-up task
            </label>
            {form.create_follow_up_task && (
              <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-2">
                <input className="ciq-input" placeholder="Custom follow-up title (optional)" value={form.follow_up_title} onChange={(e) => setForm({ ...form, follow_up_title: e.target.value })} />
                <input type="date" className="ciq-input" value={form.follow_up_due_date} onChange={(e) => setForm({ ...form, follow_up_due_date: e.target.value })} />
              </div>
            )}
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setModalOpen(false)} className="ciq-btn-secondary">Cancel</button>
            <button type="submit" className="ciq-btn-primary"><Activity className="h-4 w-4" /> Save Interaction</button>
          </div>
        </form>
      </Modal>
      <Toast message={toast} onClose={() => setToast(null)} />
    </div>
  )
}
