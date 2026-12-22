import React, { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  Activity,
  ArrowLeft,
  CalendarCheck2,
  CheckCircle2,
  Mail,
  MessageSquareHeart,
  Phone,
  Plus,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  Ticket,
  UserPlus,
} from 'lucide-react'
import { apiRequest } from '../lib/api'
import { useTheme } from '../context/ThemeContext'
import {
  formatCurrency,
  formatDate,
  formatRelativeDate,
  healthBadgeTone,
  humanize,
  riskBadgeTone,
  statusBadgeTone,
} from '../lib/format'
import type { AIResponseItem, ClientDetailResponse } from '../types'
import { Badge, Card, HealthRing, LoadingState, Modal, Toast } from '../components/ui'

type Tab = 'overview' | 'activities' | 'tickets' | 'feedback' | 'tasks' | 'revenue' | 'ai'

export function ClientDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { theme } = useTheme()
  const [data, setData] = useState<ClientDetailResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [tab, setTab] = useState<Tab>('overview')
  const [recomputing, setRecomputing] = useState(false)
  const [aiResult, setAiResult] = useState<AIResponseItem | null>(null)
  const [aiLoading, setAiLoading] = useState(false)
  const [toast, setToast] = useState<string | null>(null)

  const [actModal, setActModal] = useState(false)
  const [actForm, setActForm] = useState({ activity_type: 'call', subject: '', summary: '', outcome: 'Aligned', sentiment_hint: 'positive', create_follow_up_task: true })

  const [taskModal, setTaskModal] = useState(false)
  const [taskForm, setTaskForm] = useState({ title: '', priority: 'high', task_type: 'follow_up', due_date: new Date(Date.now() + 5 * 86_400_000).toISOString().slice(0, 10) })

  const [contactModal, setContactModal] = useState(false)
  const [contactForm, setContactForm] = useState({ full_name: '', email: '', phone: '', job_title: 'Director of Marketing', is_champion: false })

  const notify = (msg: string) => {
    setToast(msg)
    setTimeout(() => setToast(null), 3200)
  }

  const load = useCallback(async () => {
    if (!id) return
    setLoading(true)
    try {
      const res = await apiRequest<ClientDetailResponse>(`/clients/${id}`)
      setData(res)
    } catch {
      navigate('/clients')
    } finally {
      setLoading(false)
    }
  }, [id, navigate])

  useEffect(() => {
    load()
  }, [load])

  const handleRecalcHealth = async () => {
    if (!id) return
    setRecomputing(true)
    try {
      await apiRequest(`/health/recalculate/${id}`, { method: 'POST' })
      notify('Health score recalculated from latest PostgreSQL records.')
      load()
    } finally {
      setRecomputing(false)
    }
  }

  const handleGenerateBrief = async (action_type: string) => {
    if (!id) return
    setTab('ai')
    setAiLoading(true)
    try {
      const res = await apiRequest<AIResponseItem>('/ai/generate', {
        method: 'POST',
        body: JSON.stringify({ client_id: Number(id), action_type }),
      })
      setAiResult(res)
    } finally {
      setAiLoading(false)
    }
  }

  const submitActivity = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!id) return
    await apiRequest('/activities', {
      method: 'POST',
      body: JSON.stringify({ ...actForm, client_id: Number(id) }),
    })
    setActModal(false)
    setActForm({ activity_type: 'call', subject: '', summary: '', outcome: 'Aligned', sentiment_hint: 'positive', create_follow_up_task: true })
    notify('Interaction logged & health score updated.')
    load()
  }

  const submitTask = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!id) return
    await apiRequest('/tasks', {
      method: 'POST',
      body: JSON.stringify({ ...taskForm, client_id: Number(id) }),
    })
    setTaskModal(false)
    setTaskForm({ title: '', priority: 'high', task_type: 'follow_up', due_date: new Date(Date.now() + 5 * 86_400_000).toISOString().slice(0, 10) })
    notify('Follow-up task created.')
    load()
  }

  const submitContact = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!id) return
    await apiRequest(`/clients/${id}/contacts`, {
      method: 'POST',
      body: JSON.stringify(contactForm),
    })
    setContactModal(false)
    setContactForm({ full_name: '', email: '', phone: '', job_title: 'Director of Marketing', is_champion: false })
    notify('Contact added.')
    load()
  }

  const completeTask = async (taskId: number, currentStatus: string) => {
    await apiRequest(`/tasks/${taskId}`, {
      method: 'PATCH',
      body: JSON.stringify({ status: currentStatus === 'completed' ? 'pending' : 'completed' }),
    })
    load()
  }

  const resolveTicket = async (ticketId: number) => {
    await apiRequest(`/tickets/${ticketId}`, {
      method: 'PATCH',
      body: JSON.stringify({ status: 'resolved' }),
    })
    notify('Ticket marked resolved & health recalculated.')
    load()
  }

  if (loading || !data) return <LoadingState label="Loading 360° client intelligence..." />

  const { client, current_health, current_churn } = data
  const axisColor = theme === 'dark' ? '#94A3B8' : '#64748B'
  const gridColor = theme === 'dark' ? '#1E293B' : '#EAE7DF'
  const tooltipStyle = {
    backgroundColor: theme === 'dark' ? '#141B23' : '#FFFFFF',
    borderColor: theme === 'dark' ? '#2A3644' : '#E7E5DE',
    borderRadius: 12,
    fontSize: 12,
  }

  const tabs: { id: Tab; label: string }[] = [
    { id: 'overview', label: 'Overview & Health' },
    { id: 'activities', label: `Activities (${data.recent_activities.length})` },
    { id: 'tickets', label: `Tickets (${data.open_and_recent_tickets.length})` },
    { id: 'feedback', label: `Feedback (${data.feedback_entries.length})` },
    { id: 'tasks', label: `Tasks (${data.tasks.length})` },
    { id: 'revenue', label: 'Contracts & Revenue' },
    { id: 'ai', label: 'AI Brief' },
  ]

  return (
    <div className="space-y-6">
      <Link to="/clients" className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-teal-600 dark:text-slate-400">
        <ArrowLeft className="h-3.5 w-3.5" /> Back to Client Portfolio
      </Link>

      {/* Executive Account Header */}
      <Card className="p-6">
        <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-center">
          <div className="flex items-start gap-4">
            <HealthRing score={current_health?.overall_score} size={74} stroke={6} />
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">{client.company_name}</h1>
                <Badge tone={statusBadgeTone(client.status)}>{humanize(client.status)}</Badge>
                {client.ml_cluster_label && <Badge tone="teal">{client.ml_cluster_label}</Badge>}
              </div>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
                {client.code} · {client.industry} · {client.segment} · {client.country} · Owner: <strong className="text-slate-700 dark:text-slate-200">{client.owner_name || 'Unassigned'}</strong>
              </p>
              <div className="mt-3 flex flex-wrap gap-x-6 gap-y-2 text-xs">
                <span><span className="text-slate-400">MRR:</span> <strong className="tabular-nums">{formatCurrency(client.monthly_recurring_revenue)}</strong></span>
                <span><span className="text-slate-400">ACV:</span> <strong className="tabular-nums">{formatCurrency(client.annual_contract_value)}</strong></span>
                <span><span className="text-slate-400">Renewal:</span> <strong>{formatDate(client.renewal_date)}</strong></span>
                <span><span className="text-slate-400">Payment:</span> <strong>{humanize(client.payment_status)}</strong></span>
                <span><span className="text-slate-400">Logins/wk:</span> <strong>{data.avg_weekly_logins}</strong></span>
                <span><span className="text-slate-400">Adoption:</span> <strong>{data.feature_adoption_rate}%</strong></span>
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button type="button" onClick={handleRecalcHealth} disabled={recomputing} className="ciq-btn-secondary">
              <RefreshCw className={`h-4 w-4 ${recomputing ? 'animate-spin' : ''}`} /> Recalculate Health
            </button>
            <button type="button" onClick={() => setActModal(true)} className="ciq-btn-secondary">
              <Plus className="h-4 w-4" /> Log Interaction
            </button>
            <button type="button" onClick={() => handleGenerateBrief('meeting_brief')} className="ciq-btn-primary">
              <Sparkles className="h-4 w-4" /> AI Meeting Brief
            </button>
          </div>
        </div>
      </Card>

      {/* Tabs */}
      <div className="flex gap-1 overflow-x-auto rounded-2xl border border-warm-200 bg-white p-1.5 dark:border-charcoal-700 dark:bg-charcoal-800">
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setTab(t.id)}
            className={`whitespace-nowrap rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
              tab === t.id
                ? 'bg-gradient-to-r from-teal-600 to-emerald-600 text-white shadow-sm'
                : 'text-slate-600 hover:bg-warm-100 dark:text-slate-300 dark:hover:bg-charcoal-700'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      {tab === 'overview' && (
        <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
          {/* Health Breakdown */}
          <Card className="p-5 xl:col-span-7">
            <div className="mb-4 flex items-center justify-between">
              <div>
                <h2 className="text-base font-bold">Explainable Health Factor Breakdown</h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">Weighted 0–100 model contributions</p>
              </div>
              {current_health && <Badge tone={healthBadgeTone(current_health.category)}>{current_health.overall_score} · {current_health.category}</Badge>}
            </div>
            <div className="space-y-3">
              {current_health?.contributing_factors_json.map((f) => (
                <div key={f.key} className="rounded-xl border border-warm-100 bg-warm-50/50 p-3 dark:border-charcoal-700 dark:bg-charcoal-850/60">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-slate-900 dark:text-white">{f.label} <span className="font-normal text-slate-400">({Math.round(f.weight * 100)}%)</span></span>
                    <span className="tabular-nums font-bold">{f.score}/100 <span className="text-slate-400">({f.weighted_points} pts)</span></span>
                  </div>
                  <div className="mt-2 h-2 overflow-hidden rounded-full bg-warm-200 dark:bg-charcoal-700">
                    <div
                      className="h-full rounded-full transition-all"
                      style={{
                        width: `${f.score}%`,
                        backgroundColor: f.score >= 80 ? '#10B981' : f.score >= 60 ? '#F59E0B' : '#EF4444',
                      }}
                    />
                  </div>
                  <p className="mt-1.5 text-[11px] text-slate-500 dark:text-slate-400">{f.detail}</p>
                </div>
              ))}
            </div>
          </Card>

          {/* Right Column: Churn Risk + Risk Indicators + Contacts */}
          <div className="space-y-5 xl:col-span-5">
            <Card className="p-5">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-bold">ML Churn Risk Profile</h2>
                {current_churn && (
                  <Badge tone={riskBadgeTone(current_churn.risk_tier)}>
                    {(current_churn.churn_probability * 100).toFixed(1)}% · {current_churn.risk_tier}
                  </Badge>
                )}
              </div>
              {current_churn ? (
                <div className="mt-3 space-y-2">
                  <p className="text-xs text-slate-500 dark:text-slate-400">
                    Model: <strong>{current_churn.model_name}</strong> ({current_churn.model_version})
                  </p>
                  {current_churn.top_factors_json.slice(0, 4).map((tf) => (
                    <div key={tf.feature} className="flex items-center justify-between rounded-lg bg-warm-50 px-3 py-2 text-xs dark:bg-charcoal-850">
                      <span className="font-medium">{tf.label}</span>
                      <span className={tf.direction === 'increases_risk' ? 'font-semibold text-rose-600 dark:text-rose-400' : 'font-semibold text-emerald-600 dark:text-emerald-400'}>
                        {tf.value} (med {tf.median})
                      </span>
                    </div>
                  ))}
                </div>
              ) : <p className="mt-2 text-xs text-slate-500">Not scored yet.</p>}
            </Card>

            <Card className="p-5">
              <div className="flex items-center gap-2">
                <ShieldAlert className="h-4 w-4 text-amber-500" />
                <h2 className="text-base font-bold">Risk Indicators &amp; Actions</h2>
              </div>
              <div className="mt-3 space-y-2">
                {current_health?.risk_indicators_json.length ? current_health.risk_indicators_json.map((r, i) => (
                  <p key={i} className="rounded-lg bg-rose-500/5 px-3 py-2 text-xs text-rose-700 dark:bg-rose-500/10 dark:text-rose-300">• {r}</p>
                )) : <p className="text-xs text-emerald-600 dark:text-emerald-400">No active risk thresholds breached.</p>}
              </div>
              <div className="mt-3 border-t border-warm-100 pt-3 dark:border-charcoal-700">
                <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-400">Recommended Next Steps</div>
                <ul className="mt-2 space-y-1.5 text-xs text-slate-700 dark:text-slate-300">
                  {current_health?.recommended_actions_json.map((a, i) => <li key={i}>→ {a}</li>)}
                </ul>
              </div>
            </Card>

            <Card className="p-5">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-base font-bold">Key Contacts</h2>
                <button type="button" onClick={() => setContactModal(true)} className="text-xs font-semibold text-teal-600 hover:underline dark:text-teal-400">
                  <UserPlus className="mr-1 inline h-3.5 w-3.5" /> Add
                </button>
              </div>
              <div className="space-y-2.5">
                {data.contacts.map((ct) => (
                  <div key={ct.id} className="rounded-xl border border-warm-100 p-3 dark:border-charcoal-700">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-sm font-semibold">{ct.full_name}</span>
                      <div className="flex gap-1">
                        {ct.is_primary && <Badge tone="teal">Primary</Badge>}
                        {ct.is_champion && <Badge tone="emerald">Champion</Badge>}
                      </div>
                    </div>
                    <p className="text-xs text-slate-500 dark:text-slate-400">{ct.job_title}</p>
                    <div className="mt-1.5 flex flex-wrap gap-3 text-[11px] text-slate-500">
                      <span className="inline-flex items-center gap-1"><Mail className="h-3 w-3" /> {ct.email}</span>
                      {ct.phone && <span className="inline-flex items-center gap-1"><Phone className="h-3 w-3" /> {ct.phone}</span>}
                    </div>
                  </div>
                ))}
              </div>
            </Card>
          </div>

          {/* Health Trend Chart */}
          <Card className="p-5 xl:col-span-12">
            <h2 className="mb-4 text-base font-bold">Historical Health Score Trend</h2>
            <div className="h-[220px]">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={data.health_history}>
                  <CartesianGrid strokeDasharray="3 3" stroke={gridColor} vertical={false} />
                  <XAxis dataKey="score_date" tick={{ fill: axisColor, fontSize: 11 }} axisLine={false} tickLine={false} />
                  <YAxis domain={[0, 100]} tick={{ fill: axisColor, fontSize: 11 }} axisLine={false} tickLine={false} />
                  <Tooltip contentStyle={tooltipStyle} />
                  <Area type="monotone" dataKey="overall_score" name="Health Score" stroke="#0D9488" strokeWidth={2.5} fill="#14B8A6" fillOpacity={0.18} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </Card>
        </div>
      )}

      {tab === 'activities' && (
        <Card className="p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-base font-bold">Chronological Activity Timeline</h2>
            <button type="button" onClick={() => setActModal(true)} className="ciq-btn-primary text-xs">
              <Plus className="h-3.5 w-3.5" /> Log Activity
            </button>
          </div>
          <div className="space-y-4 border-l-2 border-teal-500/25 pl-5">
            {data.recent_activities.map((a) => (
              <div key={a.id} className="relative rounded-xl border border-warm-100 bg-warm-50/50 p-4 dark:border-charcoal-700 dark:bg-charcoal-850">
                <span className="absolute -left-[27px] top-5 h-3 w-3 rounded-full border-2 border-white bg-teal-500 dark:border-charcoal-800" />
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Badge tone="teal">{humanize(a.activity_type)}</Badge>
                    <span className="text-sm font-semibold">{a.subject}</span>
                  </div>
                  <span className="text-xs text-slate-400">{formatDate(a.occurred_at)} · {a.user_name || 'System'}</span>
                </div>
                <p className="mt-2 text-xs text-slate-600 dark:text-slate-300">{a.summary}</p>
                <div className="mt-2 flex flex-wrap gap-2 text-[11px] text-slate-500">
                  {a.outcome && <span>Outcome: <strong>{a.outcome}</strong></span>}
                  {a.sentiment_hint && <Badge tone={statusBadgeTone(a.sentiment_hint)}>{a.sentiment_hint}</Badge>}
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}

      {tab === 'tickets' && (
        <Card className="overflow-hidden">
          <div className="border-b border-warm-200 px-5 py-4 dark:border-charcoal-700">
            <h2 className="flex items-center gap-2 text-base font-bold"><Ticket className="h-4 w-4 text-teal-500" /> Support Ticket History</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-warm-50 text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:bg-charcoal-850">
                <tr>
                  <th className="px-5 py-3">Ticket</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Priority</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">SLA</th>
                  <th className="px-5 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-warm-100 dark:divide-charcoal-700/70">
                {data.open_and_recent_tickets.map((t) => (
                  <tr key={t.id}>
                    <td className="px-5 py-3">
                      <div className="font-semibold">{t.ticket_number} · {t.subject}</div>
                      <div className="text-xs text-slate-500">Opened {formatRelativeDate(t.opened_at)}</div>
                    </td>
                    <td className="px-4 py-3 text-xs capitalize">{t.category.replace('_', ' ')}</td>
                    <td className="px-4 py-3"><Badge tone={statusBadgeTone(t.priority)}>{t.priority}</Badge></td>
                    <td className="px-4 py-3"><Badge tone={statusBadgeTone(t.status)}>{humanize(t.status)}</Badge></td>
                    <td className="px-4 py-3">{t.sla_breached ? <Badge tone="rose">Breached</Badge> : <Badge tone="emerald">Met</Badge>}</td>
                    <td className="px-5 py-3 text-right">
                      {t.status !== 'resolved' && t.status !== 'closed' ? (
                        <button type="button" onClick={() => resolveTicket(t.id)} className="text-xs font-semibold text-teal-600 hover:underline dark:text-teal-400">
                          Mark Resolved
                        </button>
                      ) : <span className="text-xs text-slate-400">{t.resolution_hours ? `${t.resolution_hours}h` : 'Closed'}</span>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {tab === 'feedback' && (
        <div className="space-y-4">
          {data.feedback_entries.map((f) => (
            <Card key={f.id} className="p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <MessageSquareHeart className="h-4 w-4 text-teal-500" />
                  <Badge tone={statusBadgeTone(f.sentiment_label)}>{f.sentiment_label} ({f.sentiment_score})</Badge>
                  <Badge tone="slate">{humanize(f.category)}</Badge>
                  <span className="text-xs font-semibold">CSAT {f.csat_score}/5</span>
                  {f.nps_score != null && <span className="text-xs font-semibold text-slate-500">NPS {f.nps_score}/10</span>}
                </div>
                <span className="text-xs text-slate-400">{formatDate(f.submitted_at)} · {f.channel}</span>
              </div>
              <p className="mt-2.5 text-sm text-slate-700 dark:text-slate-200">&ldquo;{f.comment}&rdquo;</p>
            </Card>
          ))}
        </div>
      )}

      {tab === 'tasks' && (
        <Card className="p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-base font-bold"><CalendarCheck2 className="h-4 w-4 text-teal-500" /> Linked Follow-Up Tasks</h2>
            <button type="button" onClick={() => setTaskModal(true)} className="ciq-btn-primary text-xs">
              <Plus className="h-3.5 w-3.5" /> Add Task
            </button>
          </div>
          <div className="space-y-2.5">
            {data.tasks.map((tk) => (
              <div key={tk.id} className="flex items-center justify-between gap-3 rounded-xl border border-warm-100 p-3 dark:border-charcoal-700">
                <div className="flex items-center gap-3">
                  <button
                    type="button"
                    onClick={() => completeTask(tk.id, tk.status)}
                    aria-label={`Toggle ${tk.title}`}
                    className={`flex h-6 w-6 items-center justify-center rounded-full border transition ${
                      tk.status === 'completed' ? 'border-emerald-500 bg-emerald-500 text-white' : 'border-slate-300 dark:border-charcoal-500'
                    }`}
                  >
                    {tk.status === 'completed' && <CheckCircle2 className="h-4 w-4" />}
                  </button>
                  <div>
                    <div className={`text-sm font-medium ${tk.status === 'completed' ? 'line-through text-slate-400' : ''}`}>{tk.title}</div>
                    <div className="text-xs text-slate-500">Due {formatDate(tk.due_date)} {tk.is_overdue && <span className="font-semibold text-rose-500">· Overdue</span>}</div>
                  </div>
                </div>
                <Badge tone={statusBadgeTone(tk.priority)}>{tk.priority}</Badge>
              </div>
            ))}
          </div>
        </Card>
      )}

      {tab === 'revenue' && (
        <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
          <Card className="p-5 xl:col-span-5">
            <h2 className="mb-4 text-base font-bold">Contracts</h2>
            {data.contracts.map((co) => (
              <div key={co.id} className="rounded-xl border border-warm-100 bg-warm-50/60 p-4 dark:border-charcoal-700 dark:bg-charcoal-850">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs font-bold">{co.contract_number}</span>
                  <Badge tone={statusBadgeTone(co.status)}>{humanize(co.status)}</Badge>
                </div>
                <div className="mt-2 text-lg font-bold">{formatCurrency(co.contract_value)}</div>
                <div className="mt-1 text-xs text-slate-500">{co.plan_tier} · {humanize(co.billing_cycle)} · Net {co.payment_terms_days}</div>
                <div className="mt-2 text-xs">Term: {formatDate(co.start_date)} → {formatDate(co.renewal_date)} · Auto-renew: <strong>{co.auto_renew ? 'Yes' : 'No'}</strong></div>
              </div>
            ))}
          </Card>
          <Card className="p-5 xl:col-span-7">
            <h2 className="mb-4 text-base font-bold">Monthly MRR &amp; Invoice History</h2>
            <div className="h-[240px]">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.revenue_history}>
                  <CartesianGrid strokeDasharray="3 3" stroke={gridColor} vertical={false} />
                  <XAxis dataKey="period_month" tick={{ fill: axisColor, fontSize: 10 }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fill: axisColor, fontSize: 11 }} axisLine={false} tickLine={false} />
                  <Tooltip contentStyle={tooltipStyle} />
                  <Bar dataKey="mrr_amount" name="MRR ($)" radius={[8, 8, 0, 0]}>
                    {data.revenue_history.map((r) => (
                      <Cell key={r.id} fill={r.invoice_status === 'overdue' ? '#EF4444' : r.invoice_status === 'pending' ? '#F59E0B' : '#0D9488'} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>
        </div>
      )}

      {tab === 'ai' && (
        <Card className="p-6">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-base font-bold">Grounded AI Account Intelligence</h2>
              <p className="text-xs text-slate-500">Generated strictly from verified PostgreSQL records for {client.company_name}.</p>
            </div>
            <div className="flex flex-wrap gap-2">
              {['client_summary', 'health_explanation', 'churn_warning', 'retention_strategy', 'meeting_brief'].map((act) => (
                <button key={act} type="button" onClick={() => handleGenerateBrief(act)} className="ciq-btn-secondary px-3 py-1.5 text-xs">
                  {humanize(act)}
                </button>
              ))}
            </div>
          </div>
          {aiLoading ? <LoadingState label="Synthesizing grounded brief..." /> : aiResult ? (
            <div className="space-y-4">
              <div className="flex items-center gap-2">
                <Badge tone={aiResult.engine_used === 'ollama' ? 'emerald' : 'blue'}>
                  {aiResult.engine_used === 'ollama' ? `Ollama · ${aiResult.model_name}` : 'Deterministic Evidence Engine'}
                </Badge>
                <Badge tone="amber">AI-Generated Suggestion</Badge>
              </div>
              <pre className="whitespace-pre-wrap rounded-2xl border border-warm-200 bg-warm-50 p-5 font-sans text-sm leading-relaxed text-slate-800 dark:border-charcoal-700 dark:bg-charcoal-850 dark:text-slate-100">
                {aiResult.response_markdown}
              </pre>
            </div>
          ) : (
            <p className="text-sm text-slate-500">Select a brief type above to generate an evidence-backed AI report.</p>
          )}
        </Card>
      )}

      {/* Modals */}
      <Modal open={actModal} onClose={() => setActModal(false)} title="Log Client Interaction">
        <form onSubmit={submitActivity} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="ciq-label">Type</label>
              <select className="ciq-input" value={actForm.activity_type} onChange={(e) => setActForm({ ...actForm, activity_type: e.target.value })}>
                {['call', 'email', 'meeting', 'qbr', 'feedback', 'note', 'escalation'].map((t) => <option key={t} value={t}>{humanize(t)}</option>)}
              </select>
            </div>
            <div>
              <label className="ciq-label">Sentiment</label>
              <select className="ciq-input" value={actForm.sentiment_hint} onChange={(e) => setActForm({ ...actForm, sentiment_hint: e.target.value })}>
                <option value="positive">Positive</option>
                <option value="neutral">Neutral</option>
                <option value="negative">Negative</option>
              </select>
            </div>
          </div>
          <div>
            <label className="ciq-label">Subject *</label>
            <input className="ciq-input" value={actForm.subject} onChange={(e) => setActForm({ ...actForm, subject: e.target.value })} required />
          </div>
          <div>
            <label className="ciq-label">Summary *</label>
            <textarea rows={3} className="ciq-input" value={actForm.summary} onChange={(e) => setActForm({ ...actForm, summary: e.target.value })} required />
          </div>
          <label className="flex items-center gap-2 text-xs font-medium">
            <input type="checkbox" checked={actForm.create_follow_up_task} onChange={(e) => setActForm({ ...actForm, create_follow_up_task: e.target.checked })} />
            Automatically create a follow-up task due in 5 days
          </label>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setActModal(false)} className="ciq-btn-secondary">Cancel</button>
            <button type="submit" className="ciq-btn-primary">Log Interaction</button>
          </div>
        </form>
      </Modal>

      <Modal open={taskModal} onClose={() => setTaskModal(false)} title="Create Follow-Up Task" maxWidth="max-w-md">
        <form onSubmit={submitTask} className="space-y-4">
          <div>
            <label className="ciq-label">Title *</label>
            <input className="ciq-input" value={taskForm.title} onChange={(e) => setTaskForm({ ...taskForm, title: e.target.value })} required />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="ciq-label">Priority</label>
              <select className="ciq-input" value={taskForm.priority} onChange={(e) => setTaskForm({ ...taskForm, priority: e.target.value })}>
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="urgent">Urgent</option>
              </select>
            </div>
            <div>
              <label className="ciq-label">Due Date</label>
              <input type="date" className="ciq-input" value={taskForm.due_date} onChange={(e) => setTaskForm({ ...taskForm, due_date: e.target.value })} required />
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setTaskModal(false)} className="ciq-btn-secondary">Cancel</button>
            <button type="submit" className="ciq-btn-primary">Create Task</button>
          </div>
        </form>
      </Modal>

      <Modal open={contactModal} onClose={() => setContactModal(false)} title="Add Stakeholder Contact" maxWidth="max-w-md">
        <form onSubmit={submitContact} className="space-y-3">
          <input className="ciq-input" placeholder="Full Name *" value={contactForm.full_name} onChange={(e) => setContactForm({ ...contactForm, full_name: e.target.value })} required />
          <input type="email" className="ciq-input" placeholder="Email *" value={contactForm.email} onChange={(e) => setContactForm({ ...contactForm, email: e.target.value })} required />
          <input className="ciq-input" placeholder="Job Title" value={contactForm.job_title} onChange={(e) => setContactForm({ ...contactForm, job_title: e.target.value })} />
          <input className="ciq-input" placeholder="Phone" value={contactForm.phone} onChange={(e) => setContactForm({ ...contactForm, phone: e.target.value })} />
          <label className="flex items-center gap-2 text-xs">
            <input type="checkbox" checked={contactForm.is_champion} onChange={(e) => setContactForm({ ...contactForm, is_champion: e.target.checked })} />
            Mark as Executive Champion
          </label>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setContactModal(false)} className="ciq-btn-secondary">Cancel</button>
            <button type="submit" className="ciq-btn-primary">Add Contact</button>
          </div>
        </form>
      </Modal>

      <Toast message={toast} onClose={() => setToast(null)} />
    </div>
  )
}
