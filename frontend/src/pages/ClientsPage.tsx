import React, { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowUpRight,
  Building2,
  ChevronLeft,
  ChevronRight,
  Pencil,
  Plus,
  Search,
  Trash2,
} from 'lucide-react'
import { apiRequest } from '../lib/api'
import {
  formatCurrency,
  formatDate,
  healthBadgeTone,
  humanize,
  riskBadgeTone,
  statusBadgeTone,
} from '../lib/format'
import type { ClientListItem, ClientListResponse } from '../types'
import { Badge, Card, EmptyState, LoadingState, Modal, PageHeader, Toast } from '../components/ui'

interface FilterMeta {
  industries: string[]
  segments: string[]
  statuses: string[]
  health_categories: string[]
  risk_tiers: string[]
  owners: { id: number; full_name: string }[]
}

const DEFAULT_FORM = {
  company_name: '',
  industry: 'AdTech & MarTech',
  segment: 'Mid-Market',
  status: 'active',
  country: 'India',
  employee_count: 150,
  monthly_recurring_revenue: 6500,
  annual_contract_value: 78000,
  payment_status: 'current',
  avg_weekly_logins: 22,
  feature_adoption_rate: 72,
  engagement_score: 75,
  onboarding_date: new Date().toISOString().slice(0, 10),
  renewal_date: new Date(Date.now() + 180 * 86_400_000).toISOString().slice(0, 10),
  primary_contact_name: '',
  primary_contact_email: '',
  primary_contact_title: 'VP Marketing',
  notes: '',
}

export function ClientsPage() {
  const [res, setRes] = useState<ClientListResponse | null>(null)
  const [meta, setMeta] = useState<FilterMeta | null>(null)
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [industryFilter, setIndustryFilter] = useState('')
  const [healthFilter, setHealthFilter] = useState('')
  const [segmentFilter, setSegmentFilter] = useState('')
  const [sortBy, setSortBy] = useState('company_name')
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('asc')
  const [page, setPage] = useState(1)

  const [modalOpen, setModalOpen] = useState(false)
  const [editing, setEditing] = useState<ClientListItem | null>(null)
  const [form, setForm] = useState({ ...DEFAULT_FORM })
  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState<string | null>(null)
  const [toast, setToast] = useState<{ message: string; tone: 'emerald' | 'rose' } | null>(null)
  const [deleteTarget, setDeleteTarget] = useState<ClientListItem | null>(null)

  const showToast = (message: string, tone: 'emerald' | 'rose' = 'emerald') => {
    setToast({ message, tone })
    setTimeout(() => setToast(null), 3500)
  }

  useEffect(() => {
    apiRequest<FilterMeta>('/clients/meta/filters').then(setMeta).catch(() => {})
  }, [])

  const loadClients = useCallback(async () => {
    setLoading(true)
    const params = new URLSearchParams()
    params.set('page', String(page))
    params.set('page_size', '15')
    params.set('sort_by', sortBy)
    params.set('sort_dir', sortDir)
    if (search.trim()) params.set('search', search.trim())
    if (statusFilter) params.set('status', statusFilter)
    if (industryFilter) params.set('industry', industryFilter)
    if (healthFilter) params.set('health_category', healthFilter)
    if (segmentFilter) params.set('segment', segmentFilter)
    try {
      const data = await apiRequest<ClientListResponse>(`/clients?${params.toString()}`)
      setRes(data)
    } catch (e: any) {
      showToast(e?.message || 'Failed to load clients', 'rose')
    } finally {
      setLoading(false)
    }
  }, [page, sortBy, sortDir, search, statusFilter, industryFilter, healthFilter, segmentFilter])

  useEffect(() => {
    loadClients()
  }, [loadClients])

  const openCreate = () => {
    setEditing(null)
    setForm({ ...DEFAULT_FORM })
    setFormError(null)
    setModalOpen(true)
  }

  const openEdit = (item: ClientListItem) => {
    setEditing(item)
    setForm({
      ...DEFAULT_FORM,
      company_name: item.company_name,
      industry: item.industry,
      segment: item.segment,
      status: item.status,
      country: item.country,
      monthly_recurring_revenue: Number(item.monthly_recurring_revenue),
      annual_contract_value: Number(item.annual_contract_value),
      payment_status: item.payment_status,
      onboarding_date: item.onboarding_date,
      renewal_date: item.renewal_date,
    })
    setFormError(null)
    setModalOpen(true)
  }

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    setFormError(null)
    if (form.company_name.trim().length < 2) {
      setFormError('Company name must be at least 2 characters.')
      return
    }
    setSaving(true)
    try {
      if (editing) {
        await apiRequest(`/clients/${editing.id}`, {
          method: 'PUT',
          body: JSON.stringify({
            company_name: form.company_name,
            industry: form.industry,
            segment: form.segment,
            status: form.status,
            country: form.country,
            monthly_recurring_revenue: Number(form.monthly_recurring_revenue),
            annual_contract_value: Number(form.annual_contract_value),
            payment_status: form.payment_status,
            onboarding_date: form.onboarding_date,
            renewal_date: form.renewal_date,
          }),
        })
        showToast(`Updated ${form.company_name} & recalculated health score.`)
      } else {
        await apiRequest('/clients', {
          method: 'POST',
          body: JSON.stringify({
            ...form,
            monthly_recurring_revenue: Number(form.monthly_recurring_revenue),
            annual_contract_value: Number(form.annual_contract_value),
            employee_count: Number(form.employee_count),
            avg_weekly_logins: Number(form.avg_weekly_logins),
            feature_adoption_rate: Number(form.feature_adoption_rate),
            engagement_score: Number(form.engagement_score),
            primary_contact_name: form.primary_contact_name || undefined,
            primary_contact_email: form.primary_contact_email || undefined,
          }),
        })
        showToast(`Created client ${form.company_name}.`)
      }
      setModalOpen(false)
      loadClients()
    } catch (err: any) {
      setFormError(err?.message || 'Unable to save client.')
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async () => {
    if (!deleteTarget) return
    try {
      await apiRequest(`/clients/${deleteTarget.id}`, { method: 'DELETE' })
      showToast(`Deleted ${deleteTarget.company_name}.`)
      setDeleteTarget(null)
      loadClients()
    } catch (err: any) {
      showToast(err?.message || 'Delete failed', 'rose')
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Client Portfolio"
        description={`${res?.total ?? 0} total client accounts with real-time health, ML churn tier, and K-Means segmentation.`}
        actions={
          <button type="button" onClick={openCreate} className="ciq-btn-primary">
            <Plus className="h-4 w-4" /> New Client
          </button>
        }
      />

      {/* Search & Filter Toolbar */}
      <Card className="p-4">
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-6">
          <div className="relative xl:col-span-2">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              aria-label="Search clients"
              className="ciq-input pl-9"
              placeholder="Search company, code, owner, industry..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value)
                setPage(1)
              }}
            />
          </div>
          <select aria-label="Filter by status" className="ciq-input" value={statusFilter} onChange={(e) => { setStatusFilter(e.target.value); setPage(1) }}>
            <option value="">All Statuses</option>
            {(meta?.statuses || ['active', 'onboarding', 'at_risk', 'paused', 'churned']).map((s) => (
              <option key={s} value={s}>{humanize(s)}</option>
            ))}
          </select>
          <select aria-label="Filter by industry" className="ciq-input" value={industryFilter} onChange={(e) => { setIndustryFilter(e.target.value); setPage(1) }}>
            <option value="">All Industries</option>
            {(meta?.industries || []).map((ind) => (
              <option key={ind} value={ind}>{ind}</option>
            ))}
          </select>
          <select aria-label="Filter by health" className="ciq-input" value={healthFilter} onChange={(e) => { setHealthFilter(e.target.value); setPage(1) }}>
            <option value="">All Health Tiers</option>
            <option value="Healthy">Healthy (80–100)</option>
            <option value="Needs Attention">Needs Attention (60–79)</option>
            <option value="At Risk">At Risk (0–59)</option>
          </select>
          <select aria-label="Filter by segment" className="ciq-input" value={segmentFilter} onChange={(e) => { setSegmentFilter(e.target.value); setPage(1) }}>
            <option value="">All Segments</option>
            {['Enterprise', 'Mid-Market', 'Growth', 'SMB'].map((seg) => (
              <option key={seg} value={seg}>{seg}</option>
            ))}
          </select>
        </div>
        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500 dark:text-slate-400">
          <span>
            Showing <strong className="text-slate-800 dark:text-slate-100">{res?.items.length ?? 0}</strong> of{' '}
            <strong className="text-slate-800 dark:text-slate-100">{res?.total ?? 0}</strong> accounts
          </span>
          <div className="flex items-center gap-2">
            <label htmlFor="sort-clients">Sort:</label>
            <select
              id="sort-clients"
              className="rounded-lg border border-warm-200 bg-white px-2.5 py-1 text-xs dark:border-charcoal-600 dark:bg-charcoal-850"
              value={`${sortBy}:${sortDir}`}
              onChange={(e) => {
                const [sb, sd] = e.target.value.split(':')
                setSortBy(sb)
                setSortDir(sd as 'asc' | 'desc')
              }}
            >
              <option value="company_name:asc">Company A–Z</option>
              <option value="mrr:desc">MRR (High → Low)</option>
              <option value="health_score:asc">Health Score (Low → High)</option>
              <option value="churn_probability:desc">Churn Risk (High → Low)</option>
              <option value="renewal_date:asc">Renewal Soonest</option>
            </select>
          </div>
        </div>
      </Card>

      {/* Data Table */}
      <Card className="overflow-hidden">
        {loading ? (
          <LoadingState label="Loading client records..." />
        ) : !res || res.items.length === 0 ? (
          <div className="p-8">
            <EmptyState
              icon={Building2}
              title="No matching clients"
              description="Try clearing search keywords or adjusting industry, status, or health filters."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-warm-50 text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:bg-charcoal-850 dark:text-slate-400">
                <tr>
                  <th className="px-5 py-3">Company</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Segment &amp; Cluster</th>
                  <th className="px-4 py-3">MRR</th>
                  <th className="px-4 py-3">Health</th>
                  <th className="px-4 py-3">Churn Risk</th>
                  <th className="px-4 py-3">Renewal</th>
                  <th className="px-5 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-warm-100 dark:divide-charcoal-700/70">
                {res.items.map((c) => (
                  <tr key={c.id} className="transition hover:bg-warm-50/70 dark:hover:bg-charcoal-700/25">
                    <td className="px-5 py-3.5">
                      <Link to={`/clients/${c.id}`} className="font-semibold text-slate-900 hover:text-teal-600 dark:text-white dark:hover:text-teal-400">
                        {c.company_name}
                      </Link>
                      <div className="text-xs text-slate-500 dark:text-slate-400">
                        {c.code} · {c.industry} · {c.owner_name || 'Unassigned'}
                      </div>
                    </td>
                    <td className="px-4 py-3.5">
                      <Badge tone={statusBadgeTone(c.status)}>{humanize(c.status)}</Badge>
                    </td>
                    <td className="px-4 py-3.5">
                      <div className="text-xs font-semibold text-slate-800 dark:text-slate-200">{c.segment}</div>
                      {c.ml_cluster_label && (
                        <div className="text-[11px] text-teal-600 dark:text-teal-400">{c.ml_cluster_label}</div>
                      )}
                    </td>
                    <td className="px-4 py-3.5 tabular-nums font-medium">{formatCurrency(c.monthly_recurring_revenue)}</td>
                    <td className="px-4 py-3.5">
                      {c.health_score != null ? (
                        <Badge tone={healthBadgeTone(c.health_category)}>
                          {c.health_score} · {c.health_category}
                        </Badge>
                      ) : '—'}
                    </td>
                    <td className="px-4 py-3.5">
                      {c.churn_probability != null ? (
                        <Badge tone={riskBadgeTone(c.churn_risk_tier)}>
                          {c.churn_probability}% · {c.churn_risk_tier}
                        </Badge>
                      ) : '—'}
                    </td>
                    <td className="px-4 py-3.5 tabular-nums text-xs text-slate-600 dark:text-slate-300">
                      {formatDate(c.renewal_date)}
                    </td>
                    <td className="px-5 py-3.5">
                      <div className="flex items-center justify-end gap-1.5">
                        <Link
                          to={`/clients/${c.id}`}
                          aria-label={`View ${c.company_name}`}
                          className="rounded-lg p-1.5 text-slate-500 hover:bg-teal-50 hover:text-teal-600 dark:hover:bg-charcoal-700 dark:hover:text-teal-300"
                        >
                          <ArrowUpRight className="h-4 w-4" />
                        </Link>
                        <button
                          type="button"
                          onClick={() => openEdit(c)}
                          aria-label={`Edit ${c.company_name}`}
                          className="rounded-lg p-1.5 text-slate-500 hover:bg-blue-50 hover:text-blue-600 dark:hover:bg-charcoal-700 dark:hover:text-blue-300"
                        >
                          <Pencil className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          onClick={() => setDeleteTarget(c)}
                          aria-label={`Delete ${c.company_name}`}
                          className="rounded-lg p-1.5 text-slate-500 hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-charcoal-700 dark:hover:text-rose-300"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination */}
        {res && res.total_pages > 1 && (
          <div className="flex items-center justify-between border-t border-warm-200 px-5 py-3 dark:border-charcoal-700">
            <span className="text-xs text-slate-500 dark:text-slate-400">
              Page {res.page} of {res.total_pages}
            </span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="ciq-btn-secondary px-2.5 py-1.5 text-xs"
              >
                <ChevronLeft className="h-4 w-4" /> Prev
              </button>
              <button
                type="button"
                disabled={page >= res.total_pages}
                onClick={() => setPage((p) => p + 1)}
                className="ciq-btn-secondary px-2.5 py-1.5 text-xs"
              >
                Next <ChevronRight className="h-4 w-4" />
              </button>
            </div>
          </div>
        )}
      </Card>

      {/* Create / Edit Client Modal */}
      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editing ? `Edit Client — ${editing.company_name}` : 'Add New Client'}
        subtitle="Health score & churn prediction update automatically upon save."
      >
        <form onSubmit={handleSave} className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="ciq-label" htmlFor="c-name">Company Name *</label>
              <input id="c-name" className="ciq-input" value={form.company_name} onChange={(e) => setForm({ ...form, company_name: e.target.value })} required />
            </div>
            <div>
              <label className="ciq-label" htmlFor="c-industry">Industry *</label>
              <input id="c-industry" className="ciq-input" value={form.industry} onChange={(e) => setForm({ ...form, industry: e.target.value })} required />
            </div>
            <div>
              <label className="ciq-label" htmlFor="c-seg">Segment</label>
              <select id="c-seg" className="ciq-input" value={form.segment} onChange={(e) => setForm({ ...form, segment: e.target.value })}>
                {['Enterprise', 'Mid-Market', 'Growth', 'SMB'].map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
            </div>
            <div>
              <label className="ciq-label" htmlFor="c-status">Status</label>
              <select id="c-status" className="ciq-input" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
                {['active', 'onboarding', 'at_risk', 'paused', 'churned'].map((s) => <option key={s} value={s}>{humanize(s)}</option>)}
              </select>
            </div>
            <div>
              <label className="ciq-label" htmlFor="c-mrr">MRR ($)</label>
              <input
                id="c-mrr"
                type="number"
                min={0}
                className="ciq-input"
                value={form.monthly_recurring_revenue}
                onChange={(e) => {
                  const m = Number(e.target.value)
                  setForm({ ...form, monthly_recurring_revenue: m, annual_contract_value: m * 12 })
                }}
              />
            </div>
            <div>
              <label className="ciq-label" htmlFor="c-pay">Payment Status</label>
              <select id="c-pay" className="ciq-input" value={form.payment_status} onChange={(e) => setForm({ ...form, payment_status: e.target.value })}>
                <option value="current">Current</option>
                <option value="delayed_15">Delayed 15d</option>
                <option value="delayed_30">Delayed 30d</option>
                <option value="overdue_60">Overdue 60d+</option>
              </select>
            </div>
            <div>
              <label className="ciq-label" htmlFor="c-onboard">Onboarding Date</label>
              <input id="c-onboard" type="date" className="ciq-input" value={form.onboarding_date} onChange={(e) => setForm({ ...form, onboarding_date: e.target.value })} />
            </div>
            <div>
              <label className="ciq-label" htmlFor="c-renewal">Renewal Date</label>
              <input id="c-renewal" type="date" className="ciq-input" value={form.renewal_date} onChange={(e) => setForm({ ...form, renewal_date: e.target.value })} />
            </div>
            <div>
              <label className="ciq-label" htmlFor="c-country">Country</label>
              <input id="c-country" className="ciq-input" value={form.country} onChange={(e) => setForm({ ...form, country: e.target.value })} />
            </div>
            {!editing && (
              <div>
                <label className="ciq-label" htmlFor="c-logins">Avg Weekly Logins</label>
                <input id="c-logins" type="number" min={0} className="ciq-input" value={form.avg_weekly_logins} onChange={(e) => setForm({ ...form, avg_weekly_logins: Number(e.target.value) })} />
              </div>
            )}
          </div>

          {!editing && (
            <div className="grid grid-cols-1 gap-4 rounded-xl border border-warm-200 bg-warm-50/70 p-4 dark:border-charcoal-700 dark:bg-charcoal-850 sm:grid-cols-2">
              <div>
                <label className="ciq-label" htmlFor="c-contact-name">Primary Contact Name</label>
                <input id="c-contact-name" className="ciq-input" placeholder="Riya Verma" value={form.primary_contact_name} onChange={(e) => setForm({ ...form, primary_contact_name: e.target.value })} />
              </div>
              <div>
                <label className="ciq-label" htmlFor="c-contact-email">Primary Contact Email</label>
                <input id="c-contact-email" type="email" className="ciq-input" placeholder="riya@company.com" value={form.primary_contact_email} onChange={(e) => setForm({ ...form, primary_contact_email: e.target.value })} />
              </div>
            </div>
          )}

          {formError && <p className="text-xs font-medium text-rose-600">{formError}</p>}

          <div className="flex justify-end gap-2.5 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="ciq-btn-secondary">Cancel</button>
            <button type="submit" disabled={saving} className="ciq-btn-primary">
              {saving ? 'Saving...' : editing ? 'Save Changes' : 'Create Client'}
            </button>
          </div>
        </form>
      </Modal>

      {/* Delete Confirmation Modal */}
      <Modal
        open={!!deleteTarget}
        onClose={() => setDeleteTarget(null)}
        title="Delete Client Account"
        subtitle="This permanently removes the client and linked records from PostgreSQL."
        maxWidth="max-w-md"
      >
        <p className="text-sm text-slate-600 dark:text-slate-300">
          Are you sure you want to delete <strong>{deleteTarget?.company_name}</strong> ({deleteTarget?.code})?
        </p>
        <div className="mt-6 flex justify-end gap-2.5">
          <button type="button" onClick={() => setDeleteTarget(null)} className="ciq-btn-secondary">Cancel</button>
          <button type="button" onClick={handleDelete} className="rounded-xl bg-rose-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-rose-500">
            Delete Account
          </button>
        </div>
      </Modal>

      <Toast message={toast?.message ?? null} tone={toast?.tone ?? 'emerald'} onClose={() => setToast(null)} />
    </div>
  )
}
