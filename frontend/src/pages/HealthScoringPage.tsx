import React, { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { AlertTriangle, CheckCircle2, HeartPulse, RefreshCw, ShieldAlert } from 'lucide-react'
import { apiRequest } from '../lib/api'
import { useTheme } from '../context/ThemeContext'
import { formatCurrency, formatDate, healthBadgeTone, humanize } from '../lib/format'
import { Badge, Card, LoadingState, PageHeader, StatCard, Toast } from '../components/ui'

export function HealthScoringPage() {
  const { theme } = useTheme()
  const [data, setData] = useState<any>(null)
  const [category, setCategory] = useState('')
  const [loading, setLoading] = useState(true)
  const [recomputing, setRecomputing] = useState(false)
  const [toast, setToast] = useState<string | null>(null)

  const load = useCallback(async () => {
    setLoading(true)
    const qs = category ? `?category=${encodeURIComponent(category)}` : ''
    const res = await apiRequest(`/health/overview${qs}`)
    setData(res)
    setLoading(false)
  }, [category])

  useEffect(() => {
    load()
  }, [load])

  const handleRecalcAll = async () => {
    setRecomputing(true)
    try {
      const res = await apiRequest<{ total_recalculated: number }>('/health/recalculate-all', { method: 'POST' })
      setToast(`Recalculated health scores for ${res.total_recalculated} accounts.`)
      setTimeout(() => setToast(null), 3500)
      load()
    } finally {
      setRecomputing(false)
    }
  }

  const axisColor = theme === 'dark' ? '#94A3B8' : '#64748B'
  const gridColor = theme === 'dark' ? '#1E293B' : '#EAE7DF'
  const tooltipStyle = {
    backgroundColor: theme === 'dark' ? '#141B23' : '#FFFFFF',
    borderColor: theme === 'dark' ? '#2A3644' : '#E7E5DE',
    borderRadius: 12,
    fontSize: 12,
  }

  if (loading && !data) return <LoadingState label="Evaluating explainable health scores..." />

  return (
    <div className="space-y-6">
      <PageHeader
        title="Explainable Health Scoring"
        description="Deterministic 0–100 model combining 7 weighted business signals with transparent attribution."
        actions={
          <button type="button" onClick={handleRecalcAll} disabled={recomputing} className="ciq-btn-primary">
            <RefreshCw className={`h-4 w-4 ${recomputing ? 'animate-spin' : ''}`} /> Recalculate All Scores
          </button>
        }
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Portfolio Avg Score" value={`${data?.avg_health_score ?? 0}/100`} subtext={`${data?.total_scored ?? 0} active accounts scored`} icon={HeartPulse} accent="teal" />
        <StatCard label="Healthy (80–100)" value={data?.category_counts?.Healthy ?? 0} subtext="Expansion-ready cohort" icon={CheckCircle2} accent="emerald" />
        <StatCard label="Needs Attention (60–79)" value={data?.category_counts?.['Needs Attention'] ?? 0} subtext="Proactive enablement cohort" icon={AlertTriangle} accent="amber" />
        <StatCard label="At Risk (0–59)" value={data?.category_counts?.['At Risk'] ?? 0} subtext="Immediate save-plan cohort" icon={ShieldAlert} accent="rose" />
      </div>

      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        <Card className="p-5 xl:col-span-6">
          <h2 className="mb-1 text-base font-bold">Score Distribution Histogram</h2>
          <p className="mb-4 text-xs text-slate-500">Number of active accounts in each 10-point band</p>
          <div className="h-[250px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.histogram || []}>
                <CartesianGrid strokeDasharray="3 3" stroke={gridColor} vertical={false} />
                <XAxis dataKey="range" tick={{ fill: axisColor, fontSize: 11 }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fill: axisColor, fontSize: 11 }} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={tooltipStyle} />
                <Bar dataKey="count" radius={[8, 8, 0, 0]}>
                  {(data?.histogram || []).map((b: any, i: number) => (
                    <Cell key={b.range} fill={i >= 8 ? '#10B981' : i >= 6 ? '#F59E0B' : '#EF4444'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5 xl:col-span-6">
          <h2 className="mb-1 text-base font-bold">Average Dimension Scores &amp; Weights</h2>
          <p className="mb-4 text-xs text-slate-500">Portfolio mean across all 7 health dimensions (weights sum to 100%)</p>
          <div className="space-y-3">
            {(data?.factor_averages || []).map((f: any) => (
              <div key={f.factor}>
                <div className="flex justify-between text-xs">
                  <span className="font-semibold capitalize">{humanize(f.factor)} <span className="text-slate-400">({f.weight_pct}% wt)</span></span>
                  <span className="tabular-nums font-bold">{f.avg_score}/100</span>
                </div>
                <div className="mt-1.5 h-2 rounded-full bg-warm-200 dark:bg-charcoal-700">
                  <div
                    className="h-full rounded-full"
                    style={{
                      width: `${f.avg_score}%`,
                      backgroundColor: f.avg_score >= 80 ? '#10B981' : f.avg_score >= 60 ? '#F59E0B' : '#EF4444',
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>

      {/* Filterable Matrix */}
      <Card className="overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-warm-200 px-5 py-4 dark:border-charcoal-700">
          <h2 className="text-base font-bold">Account Health Matrix</h2>
          <div className="flex gap-2">
            {['', 'At Risk', 'Needs Attention', 'Healthy'].map((cat) => (
              <button
                key={cat || 'all'}
                type="button"
                onClick={() => setCategory(cat)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  category === cat
                    ? 'bg-teal-600 text-white'
                    : 'bg-warm-100 text-slate-600 hover:bg-warm-200 dark:bg-charcoal-700 dark:text-slate-300'
                }`}
              >
                {cat || 'All'}
              </button>
            ))}
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-warm-50 uppercase tracking-wide text-slate-500 dark:bg-charcoal-850">
              <tr>
                <th className="px-5 py-3">Client</th>
                <th className="px-3 py-3">Overall</th>
                <th className="px-3 py-3">Engage</th>
                <th className="px-3 py-3">Activity</th>
                <th className="px-3 py-3">Support</th>
                <th className="px-3 py-3">CSAT/NPS</th>
                <th className="px-3 py-3">Payment</th>
                <th className="px-3 py-3">Renewal</th>
                <th className="px-3 py-3">Interact</th>
                <th className="px-4 py-3">Primary Risk</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-warm-100 dark:divide-charcoal-700/70">
              {(data?.accounts || []).slice(0, 40).map((a: any) => (
                <tr key={a.client_id} className="hover:bg-warm-50/70 dark:hover:bg-charcoal-700/25">
                  <td className="px-5 py-3">
                    <Link to={`/clients/${a.client_id}`} className="font-semibold text-slate-900 hover:text-teal-600 dark:text-white">
                      {a.company_name}
                    </Link>
                    <div className="text-[11px] text-slate-400">{a.segment} · {formatCurrency(a.mrr)}/mo · Ren {formatDate(a.renewal_date)}</div>
                  </td>
                  <td className="px-3 py-3"><Badge tone={healthBadgeTone(a.category)}>{a.overall_score}</Badge></td>
                  <td className="px-3 py-3 tabular-nums">{a.engagement_factor}</td>
                  <td className="px-3 py-3 tabular-nums">{a.activity_factor}</td>
                  <td className="px-3 py-3 tabular-nums">{a.support_factor}</td>
                  <td className="px-3 py-3 tabular-nums">{a.satisfaction_factor}</td>
                  <td className="px-3 py-3 tabular-nums">{a.payment_factor}</td>
                  <td className="px-3 py-3 tabular-nums">{a.renewal_factor}</td>
                  <td className="px-3 py-3 tabular-nums">{a.interaction_factor}</td>
                  <td className="max-w-[220px] truncate px-4 py-3 text-slate-500">{a.risk_indicators?.[0] || 'Healthy cadence'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <Toast message={toast} onClose={() => setToast(null)} />
    </div>
  )
}
