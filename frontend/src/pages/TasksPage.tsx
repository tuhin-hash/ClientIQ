import React, { useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertTriangle,
  Calendar,
  CheckCircle2,
  Clock,
  List,
  Plus,
  Trash2,
} from 'lucide-react'
import { apiRequest } from '../lib/api'
import { formatDate, humanize, statusBadgeTone } from '../lib/format'
import type { ClientListResponse, TaskItem } from '../types'
import { Badge, Card, LoadingState, Modal, PageHeader, StatCard, Toast } from '../components/ui'

export function TasksPage() {
  const [tasks, setTasks] = useState<TaskItem[]>([])
  const [summary, setSummary] = useState<any>(null)
  const [clients, setClients] = useState<{ id: number; company_name: string }[]>([])
  const [view, setView] = useState<'list' | 'calendar'>('list')
  const [statusFilter, setStatusFilter] = useState('')
  const [priorityFilter, setPriorityFilter] = useState('')
  const [overdueOnly, setOverdueOnly] = useState(false)
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [toast, setToast] = useState<string | null>(null)
  const [form, setForm] = useState({
    client_id: '',
    title: '',
    description: '',
    task_type: 'follow_up',
    priority: 'high',
    due_date: new Date(Date.now() + 3 * 86_400_000).toISOString().slice(0, 10),
  })

  const load = useCallback(async () => {
    setLoading(true)
    const p = new URLSearchParams()
    if (statusFilter) p.set('status', statusFilter)
    if (priorityFilter) p.set('priority', priorityFilter)
    if (overdueOnly) p.set('overdue_only', 'true')
    const [list, sum] = await Promise.all([
      apiRequest<TaskItem[]>(`/tasks?${p.toString()}`),
      apiRequest('/tasks/summary'),
    ])
    setTasks(list)
    setSummary(sum)
    setLoading(false)
  }, [statusFilter, priorityFilter, overdueOnly])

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
    await apiRequest('/tasks', {
      method: 'POST',
      body: JSON.stringify({ ...form, client_id: Number(form.client_id) }),
    })
    setModalOpen(false)
    setForm((f) => ({ ...f, title: '', description: '' }))
    setToast('Follow-up task scheduled.')
    setTimeout(() => setToast(null), 3000)
    load()
  }

  const toggleStatus = async (tk: TaskItem) => {
    await apiRequest(`/tasks/${tk.id}`, {
      method: 'PATCH',
      body: JSON.stringify({ status: tk.status === 'completed' ? 'pending' : 'completed' }),
    })
    load()
  }

  const removeTask = async (id: number) => {
    await apiRequest(`/tasks/${id}`, { method: 'DELETE' })
    setToast('Task deleted.')
    setTimeout(() => setToast(null), 2500)
    load()
  }

  // Group current month calendar grid
  const calendarDays = useMemo(() => {
    const now = new Date()
    const y = now.getFullYear()
    const m = now.getMonth()
    const daysInMonth = new Date(y, m + 1, 0).getDate()
    const firstWeekday = new Date(y, m, 1).getDay()
    const cells: { day: number | null; iso: string | null; items: TaskItem[] }[] = []
    for (let i = 0; i < firstWeekday; i++) cells.push({ day: null, iso: null, items: [] })
    for (let d = 1; d <= daysInMonth; d++) {
      const iso = `${y}-${String(m + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`
      cells.push({ day: d, iso, items: tasks.filter((t) => t.due_date === iso) })
    }
    return { monthLabel: now.toLocaleDateString('en-US', { month: 'long', year: 'numeric' }), cells }
  }, [tasks])

  return (
    <div className="space-y-6">
      <PageHeader
        title="Tasks & Follow-Ups"
        description="Manage renewal prep, escalation checks, QBR milestones, and overdue alerts."
        actions={
          <>
            <div className="inline-flex rounded-xl border border-warm-200 bg-white p-1 dark:border-charcoal-600 dark:bg-charcoal-800">
              <button type="button" onClick={() => setView('list')} className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold ${view === 'list' ? 'bg-teal-600 text-white' : 'text-slate-600 dark:text-slate-300'}`}>
                <List className="h-3.5 w-3.5" /> List
              </button>
              <button type="button" onClick={() => setView('calendar')} className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold ${view === 'calendar' ? 'bg-teal-600 text-white' : 'text-slate-600 dark:text-slate-300'}`}>
                <Calendar className="h-3.5 w-3.5" /> Calendar
              </button>
            </div>
            <button type="button" onClick={() => setModalOpen(true)} className="ciq-btn-primary">
              <Plus className="h-4 w-4" /> New Task
            </button>
          </>
        }
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Pending Tasks" value={summary?.pending ?? 0} subtext={`${summary?.in_progress ?? 0} in progress`} icon={Clock} accent="blue" />
        <StatCard label="Overdue Alerts" value={summary?.overdue ?? 0} subtext="Require immediate attention" icon={AlertTriangle} accent="rose" />
        <StatCard label="Due Today" value={summary?.due_today ?? 0} subtext="Today's follow-up queue" icon={Calendar} accent="amber" />
        <StatCard label="Completed" value={summary?.completed ?? 0} subtext={`of ${summary?.total ?? 0} total tasks`} icon={CheckCircle2} accent="emerald" />
      </div>

      {/* Filters */}
      <Card className="flex flex-wrap items-center gap-3 p-4">
        <select className="ciq-input w-auto py-2 text-xs" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="">All Statuses</option>
          <option value="pending">Pending</option>
          <option value="in_progress">In Progress</option>
          <option value="completed">Completed</option>
        </select>
        <select className="ciq-input w-auto py-2 text-xs" value={priorityFilter} onChange={(e) => setPriorityFilter(e.target.value)}>
          <option value="">All Priorities</option>
          <option value="urgent">Urgent</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </select>
        <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-warm-200 px-3 py-2 text-xs font-semibold dark:border-charcoal-600">
          <input type="checkbox" checked={overdueOnly} onChange={(e) => setOverdueOnly(e.target.checked)} />
          Overdue only
        </label>
      </Card>

      {loading ? <LoadingState label="Loading tasks..." /> : view === 'list' ? (
        <Card className="divide-y divide-warm-100 overflow-hidden dark:divide-charcoal-700/70">
          {tasks.map((tk) => (
            <div key={tk.id} className="flex flex-wrap items-center justify-between gap-3 px-5 py-3.5 hover:bg-warm-50/70 dark:hover:bg-charcoal-700/20">
              <div className="flex min-w-0 items-start gap-3">
                <button
                  type="button"
                  onClick={() => toggleStatus(tk)}
                  aria-label={`Mark ${tk.title} ${tk.status === 'completed' ? 'pending' : 'completed'}`}
                  className={`mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border transition ${
                    tk.status === 'completed' ? 'border-emerald-500 bg-emerald-500 text-white' : 'border-slate-300 hover:border-teal-500 dark:border-charcoal-500'
                  }`}
                >
                  {tk.status === 'completed' && <CheckCircle2 className="h-4 w-4" />}
                </button>
                <div className="min-w-0">
                  <div className={`text-sm font-semibold ${tk.status === 'completed' ? 'text-slate-400 line-through' : 'text-slate-900 dark:text-white'}`}>
                    {tk.title}
                  </div>
                  <div className="mt-0.5 flex flex-wrap items-center gap-2 text-xs text-slate-500">
                    <Link to={`/clients/${tk.client_id}`} className="font-medium text-teal-600 hover:underline dark:text-teal-400">{tk.client_name}</Link>
                    <span>· {humanize(tk.task_type)}</span>
                    <span>· Due {formatDate(tk.due_date)}</span>
                    {tk.assigned_to_name && <span>· {tk.assigned_to_name}</span>}
                    {tk.is_overdue && <Badge tone="rose">Overdue</Badge>}
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <Badge tone={statusBadgeTone(tk.priority)}>{tk.priority}</Badge>
                <button type="button" onClick={() => removeTask(tk.id)} aria-label={`Delete ${tk.title}`} className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-charcoal-700">
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
        </Card>
      ) : (
        <Card className="p-5">
          <h2 className="mb-4 text-base font-bold">{calendarDays.monthLabel}</h2>
          <div className="grid grid-cols-7 gap-2 text-center text-[11px] font-semibold uppercase text-slate-400">
            {['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].map((d) => <div key={d}>{d}</div>)}
          </div>
          <div className="mt-2 grid grid-cols-7 gap-2">
            {calendarDays.cells.map((cell, idx) => (
              <div key={idx} className={`min-h-[86px] rounded-xl border p-2 ${cell.day ? 'border-warm-200 bg-warm-50/40 dark:border-charcoal-700 dark:bg-charcoal-850' : 'border-transparent'}`}>
                {cell.day && (
                  <>
                    <div className="text-[11px] font-bold text-slate-500">{cell.day}</div>
                    <div className="mt-1 space-y-1">
                      {cell.items.slice(0, 2).map((tk) => (
                        <div key={tk.id} className={`truncate rounded px-1.5 py-0.5 text-[10px] font-medium ${tk.status === 'completed' ? 'bg-emerald-500/15 text-emerald-700 line-through dark:text-emerald-300' : tk.is_overdue ? 'bg-rose-500/15 text-rose-700 dark:text-rose-300' : 'bg-teal-500/15 text-teal-800 dark:text-teal-200'}`}>
                          {tk.title}
                        </div>
                      ))}
                      {cell.items.length > 2 && <div className="text-[9px] text-slate-400">+{cell.items.length - 2} more</div>}
                    </div>
                  </>
                )}
              </div>
            ))}
          </div>
        </Card>
      )}

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Create Follow-Up Task" maxWidth="max-w-lg">
        <form onSubmit={submit} className="space-y-4">
          <div>
            <label className="ciq-label">Client *</label>
            <select className="ciq-input" value={form.client_id} onChange={(e) => setForm({ ...form, client_id: e.target.value })} required>
              {clients.map((c) => <option key={c.id} value={c.id}>{c.company_name}</option>)}
            </select>
          </div>
          <div>
            <label className="ciq-label">Task Title *</label>
            <input className="ciq-input" placeholder="Prepare renewal deck and ROI recap" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} required />
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="ciq-label">Type</label>
              <select className="ciq-input" value={form.task_type} onChange={(e) => setForm({ ...form, task_type: e.target.value })}>
                {['follow_up', 'renewal', 'qbr_prep', 'escalation', 'onboarding', 'check_in'].map((t) => <option key={t} value={t}>{humanize(t)}</option>)}
              </select>
            </div>
            <div>
              <label className="ciq-label">Priority</label>
              <select className="ciq-input" value={form.priority} onChange={(e) => setForm({ ...form, priority: e.target.value })}>
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="urgent">Urgent</option>
              </select>
            </div>
            <div>
              <label className="ciq-label">Due Date *</label>
              <input type="date" className="ciq-input" value={form.due_date} onChange={(e) => setForm({ ...form, due_date: e.target.value })} required />
            </div>
          </div>
          <div>
            <label className="ciq-label">Notes</label>
            <textarea rows={2} className="ciq-input" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setModalOpen(false)} className="ciq-btn-secondary">Cancel</button>
            <button type="submit" className="ciq-btn-primary">Create Task</button>
          </div>
        </form>
      </Modal>
      <Toast message={toast} onClose={() => setToast(null)} />
    </div>
  )
}
