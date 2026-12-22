import React, { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { MessageSquareHeart, Plus, Smile, Sparkles, ThumbsDown, ThumbsUp } from 'lucide-react'
import { apiRequest } from '../lib/api'
import { useTheme } from '../context/ThemeContext'
import { formatDate, humanize, statusBadgeTone } from '../lib/format'
import type { ClientListResponse, FeedbackEntry } from '../types'
import { Badge, Card, LoadingState, Modal, PageHeader, StatCard, Toast } from '../components/ui'

export function FeedbackPage() {
  const { theme } = useTheme()
  const [data, setData] = useState<any>(null)
  const [clients, setClients] = useState<{ id: number; company_name: string }[]>([])
  const [sentimentFilter, setSentimentFilter] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('')
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [preview, setPreview] = useState<any>(null)
  const [toast, setToast] = useState<string | null>(null)
  const [form, setForm] = useState({
    client_id: '',
    channel: 'survey',
    csat_score: 4,
    nps_score: 8,
    comment: '',
  })

  const load = useCallback(async () => {
    setLoading(true)
    const p = new URLSearchParams()
    if (sentimentFilter) p.set('sentiment', sentimentFilter)
    if (categoryFilter) p.set('category', categoryFilter)
    const res = await apiRequest(`/feedback/overview?${p.toString()}`)
    setData(res)
    setLoading(false)
  }, [sentimentFilter, categoryFilter])

  useEffect(() => {
    load()
  }, [load])

  useEffect(() => {
    apiRequest<ClientListResponse>('/clients?page_size=200').then((r) => {
      setClients(r.items.map((c) => ({ id: c.id, company_name: c.company_name })))
      if (r.items.length > 0) setForm((f) => ({ ...f, client_id: f.client_id || String(r.items[0].id) }))
    })
  }, [])

  const runPreview = async () => {
    if (form.comment.trim().length < 3) return
    const res = await apiRequest('/feedback/analyze-preview', {
      method: 'POST',
      body: JSON.stringify({
        comment: form.comment,
        csat_score: Number(form.csat_score),
        nps_score: Number(form.nps_score),
      }),
    })
    setPreview(res)
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    await apiRequest('/feedback', {
      method: 'POST',
      body: JSON.stringify({
        client_id: Number(form.client_id),
        channel: form.channel,
        csat_score: Number(form.csat_score),
        nps_score: Number(form.nps_score),
        comment: form.comment,
      }),
    })
    setModalOpen(false)
    setPreview(null)
    setForm((f) => ({ ...f, comment: '' }))
    setToast('Feedback submitted, NLP analyzed & health score refreshed.')
    setTimeout(() => setToast(null), 3500)
    load()
  }

  const axisColor = theme === 'dark' ? '#94A3B8' : '#64748B'
  const gridColor = theme === 'dark' ? '#1E293B' : '#EAE7DF'
  const tooltipStyle = {
    backgroundColor: theme === 'dark' ? '#141B23' : '#FFFFFF',
    borderColor: theme === 'dark' ? '#2A3644' : '#E7E5DE',
    borderRadius: 12,
    fontSize: 12,
  }

  if (loading && !data) return <LoadingState label="Analyzing feedback & sentiment trends..." />
  const s = data?.summary

  return (
    <div className="space-y-6">
      <PageHeader
        title="Customer Satisfaction & NLP Feedback"
        description="Track CSAT, NPS, automated feedback categorization, and positive vs. negative sentiment trends."
        actions={
          <button type="button" onClick={() => setModalOpen(true)} className="ciq-btn-primary">
            <Plus className="h-4 w-4" /> Submit Feedback
          </button>
        }
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Average CSAT" value={`${s?.avg_csat ?? 0}/5`} subtext={`${s?.total_responses ?? 0} verified responses`} icon={Smile} accent="teal" />
        <StatCard label="Net Promoter Score" value={`${(s?.nps_score ?? 0) >= 0 ? '+' : ''}${s?.nps_score ?? 0}`} subtext={`Promoters ${s?.promoters ?? 0} · Detractors ${s?.detractors ?? 0}`} icon={MessageSquareHeart} accent="blue" />
        <StatCard label="Positive Feedback" value={s?.sentiment_counts?.positive ?? 0} subtext="NLP classified positive" icon={ThumbsUp} accent="emerald" />
        <StatCard label="Negative Feedback" value={s?.sentiment_counts?.negative ?? 0} subtext="Requires CSM follow-up" icon={ThumbsDown} accent="rose" />
      </div>

      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        <Card className="p-5 xl:col-span-7">
          <h2 className="mb-1 text-base font-bold">Monthly Sentiment Volume Trend</h2>
          <p className="mb-4 text-xs text-slate-500">Positive, neutral, and negative feedback counts over time</p>
          <div className="h-[260px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.sentiment_trend || []}>
                <CartesianGrid strokeDasharray="3 3" stroke={gridColor} vertical={false} />
                <XAxis dataKey="month" tick={{ fill: axisColor, fontSize: 10 }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fill: axisColor, fontSize: 10 }} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={tooltipStyle} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="positive" stackId="a" name="Positive" fill="#10B981" />
                <Bar dataKey="neutral" stackId="a" name="Neutral" fill="#F59E0B" />
                <Bar dataKey="negative" stackId="a" name="Negative" fill="#EF4444" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5 xl:col-span-5">
          <h2 className="mb-1 text-base font-bold">Feedback Categories</h2>
          <p className="mb-4 text-xs text-slate-500">Auto-classified themes across client comments</p>
          <div className="h-[260px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.categories || []} layout="vertical" margin={{ left: 10 }}>
                <CartesianGrid strokeDasharray="3 3" stroke={gridColor} horizontal={false} />
                <XAxis type="number" tick={{ fill: axisColor, fontSize: 10 }} axisLine={false} tickLine={false} />
                <YAxis type="category" dataKey="category" width={92} tick={{ fill: axisColor, fontSize: 11 }} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={tooltipStyle} />
                <Bar dataKey="count" radius={[0, 6, 6, 0]}>
                  {(data?.categories || []).map((c: any, idx: number) => (
                    <Cell key={c.category} fill={['#0D9488', '#059669', '#2563EB', '#F59E0B', '#64748B', '#8B5CF6'][idx % 6]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* Filters & Feed */}
      <Card className="p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-base font-bold">Feedback Feed</h2>
          <div className="flex flex-wrap gap-2">
            <select className="ciq-input w-auto py-1.5 text-xs" value={sentimentFilter} onChange={(e) => setSentimentFilter(e.target.value)}>
              <option value="">All Sentiments</option>
              <option value="positive">Positive</option>
              <option value="neutral">Neutral</option>
              <option value="negative">Negative</option>
            </select>
            <select className="ciq-input w-auto py-1.5 text-xs" value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)}>
              <option value="">All Categories</option>
              {['product', 'support', 'pricing', 'onboarding', 'value_roi', 'reliability', 'general'].map((c) => (
                <option key={c} value={c}>{humanize(c)}</option>
              ))}
            </select>
          </div>
        </div>
        <div className="space-y-3">
          {(data?.items || []).slice(0, 40).map((f: FeedbackEntry) => (
            <div key={f.id} className="rounded-xl border border-warm-100 bg-warm-50/40 p-4 dark:border-charcoal-700 dark:bg-charcoal-850">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <Link to={`/clients/${f.client_id}`} className="text-sm font-semibold hover:text-teal-600">{f.client_name}</Link>
                  <Badge tone={statusBadgeTone(f.sentiment_label)}>{f.sentiment_label} ({f.sentiment_score})</Badge>
                  <Badge tone="teal">{humanize(f.category)}</Badge>
                  <span className="text-xs font-medium text-slate-600 dark:text-slate-300">CSAT {f.csat_score}/5</span>
                  {f.nps_score != null && <span className="text-xs text-slate-500">NPS {f.nps_score}/10</span>}
                </div>
                <span className="text-xs text-slate-400">{formatDate(f.submitted_at)} · {f.sentiment_engine}</span>
              </div>
              <p className="mt-2 text-sm text-slate-700 dark:text-slate-200">&ldquo;{f.comment}&rdquo;</p>
              {f.key_phrases_json?.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {f.key_phrases_json.map((kp) => (
                    <span key={kp} className="rounded-md bg-white px-2 py-0.5 text-[10px] font-medium text-slate-500 ring-1 ring-warm-200 dark:bg-charcoal-800 dark:text-slate-300 dark:ring-charcoal-600">
                      #{kp}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      </Card>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Submit Client Feedback" subtitle="Includes live NLP sentiment & category preview before saving.">
        <form onSubmit={submit} className="space-y-4">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="ciq-label">Client *</label>
              <select className="ciq-input" value={form.client_id} onChange={(e) => setForm({ ...form, client_id: e.target.value })} required>
                {clients.map((c) => <option key={c.id} value={c.id}>{c.company_name}</option>)}
              </select>
            </div>
            <div>
              <label className="ciq-label">Channel</label>
              <select className="ciq-input" value={form.channel} onChange={(e) => setForm({ ...form, channel: e.target.value })}>
                {['survey', 'email', 'qbr', 'support_followup', 'in_app'].map((ch) => <option key={ch} value={ch}>{humanize(ch)}</option>)}
              </select>
            </div>
            <div>
              <label className="ciq-label">CSAT (1–5)</label>
              <input type="number" min={1} max={5} className="ciq-input" value={form.csat_score} onChange={(e) => setForm({ ...form, csat_score: Number(e.target.value) })} />
            </div>
            <div>
              <label className="ciq-label">NPS (0–10)</label>
              <input type="number" min={0} max={10} className="ciq-input" value={form.nps_score} onChange={(e) => setForm({ ...form, nps_score: Number(e.target.value) })} />
            </div>
          </div>
          <div>
            <label className="ciq-label">Client Comment *</label>
            <textarea rows={3} className="ciq-input" placeholder="e.g., Great dashboard insights, though data sync latency caused delays..." value={form.comment} onChange={(e) => setForm({ ...form, comment: e.target.value })} required />
          </div>
          <div className="flex items-center justify-between gap-2">
            <button type="button" onClick={runPreview} className="ciq-btn-secondary text-xs">
              <Sparkles className="h-3.5 w-3.5 text-teal-500" /> Preview NLP Sentiment
            </button>
            {preview && (
              <div className="flex items-center gap-2 text-xs">
                <Badge tone={statusBadgeTone(preview.sentiment_label)}>{preview.sentiment_label} ({preview.sentiment_score})</Badge>
                <Badge tone="teal">{humanize(preview.category)}</Badge>
              </div>
            )}
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="ciq-btn-secondary">Cancel</button>
            <button type="submit" className="ciq-btn-primary">Submit &amp; Analyze</button>
          </div>
        </form>
      </Modal>
      <Toast message={toast} onClose={() => setToast(null)} />
    </div>
  )
}
