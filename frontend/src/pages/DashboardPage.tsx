import React, { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  Activity,
  AlertTriangle,
  ArrowUpRight,
  Building2,
  CalendarClock,
  CheckCircle2,
  DollarSign,
  HeartPulse,
  RefreshCw,
  ShieldAlert,
  Smile,
  Sparkles,
  TrendingDown,
  TrendingUp,
} from 'lucide-react'
import { apiRequest } from '../lib/api'
import { useTheme } from '../context/ThemeContext'
import {
  formatCurrency,
  formatRelativeDate,
  healthBadgeTone,
  humanize,
  riskBadgeTone,
} from '../lib/format'
import type { ExecutiveDashboardData } from '../types'
import { Badge, Card, LoadingState, PageHeader, StatCard } from '../components/ui'

export function DashboardPage() {
  const { theme } = useTheme()
  const navigate = useNavigate()
  const [data, setData] = useState<ExecutiveDashboardData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await apiRequest<ExecutiveDashboardData>('/dashboard/executive')
      setData(res)
    } catch (e: any) {
      setError(e?.message || 'Failed to load executive dashboard.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const axisColor = theme === 'dark' ? '#94A3B8' : '#64748B'
  const gridColor = theme === 'dark' ? '#1E293B' : '#EAE7DF'
  const tooltipStyle = {
    backgroundColor: theme === 'dark' ? '#141B23' : '#FFFFFF',
    borderColor: theme === 'dark' ? '#2A3644' : '#E7E5DE',
    borderRadius: 12,
    fontSize: 12,
    color: theme === 'dark' ? '#F8FAFC' : '#0F172A',
  }

  if (loading) return <LoadingState label="Computing live executive metrics from PostgreSQL..." />
  if (error || !data) {
    return (
      <Card className="p-8 text-center">
        <p className="text-sm font-medium text-rose-600 dark:text-rose-400">{error || 'No dashboard data'}</p>
        <button type="button" onClick={load} className="ciq-btn-primary mt-4">Retry</button>
      </Card>
    )
  }

  const { kpis } = data

  return (
    <div className="space-y-6">
      <PageHeader
        title="Executive Command Center"
        description="Real-time portfolio health, retention velocity, churn exposure, and priority customer actions."
        actions={
          <>
            <button type="button" onClick={load} className="ciq-btn-secondary">
              <RefreshCw className="h-4 w-4" /> Refresh
            </button>
            <Link to="/ai-assistant" className="ciq-btn-primary">
              <Sparkles className="h-4 w-4" /> AI Briefing
            </Link>
          </>
        }
      />

      {/* Primary KPI Grid (10 executive KPIs required) */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <StatCard label="Total Clients" value={kpis.total_clients} subtext={`${kpis.churned_clients} churned historical`} icon={Building2} accent="blue" />
        <StatCard label="Active Clients" value={kpis.active_clients} subtext={`${kpis.paused_clients} paused · ${kpis.renewals_next_60d} renewals ≤60d`} icon={CheckCircle2} accent="teal" />
        <StatCard label="Healthy Clients" value={kpis.healthy_clients} subtext="Score 80–100" icon={HeartPulse} accent="emerald" />
        <StatCard label="At-Risk Clients" value={kpis.at_risk_clients} subtext={`${kpis.needs_attention_clients} need attention`} icon={ShieldAlert} accent="rose" />
        <StatCard label="Avg Health" value={`${kpis.avg_health_score}/100`} subtext="Weighted 7-factor model" icon={HeartPulse} accent={kpis.avg_health_score >= 70 ? 'emerald' : 'amber'} />
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <StatCard label="Retention Rate" value={`${kpis.retention_rate_pct}%`} subtext="Active / Total cohort" icon={TrendingUp} accent="emerald" />
        <StatCard label="Churn Rate" value={`${kpis.churn_rate_pct}%`} subtext={`${kpis.churned_clients} total churned`} icon={TrendingDown} accent="rose" />
        <StatCard label="Total MRR" value={formatCurrency(kpis.total_mrr, true)} subtext={`ARR ${formatCurrency(kpis.total_arr, true)}`} icon={DollarSign} accent="teal" />
        <StatCard label="CSAT / NPS" value={`${kpis.avg_csat}/5`} subtext={`NPS ${kpis.nps_score >= 0 ? '+' : ''}${kpis.nps_score}`} icon={Smile} accent="blue" />
        <StatCard label="Upcoming Follow-ups" value={kpis.upcoming_follow_ups} subtext={`${kpis.overdue_tasks} overdue tasks`} icon={CalendarClock} accent={kpis.overdue_tasks > 0 ? 'amber' : 'teal'} />
      </div>

      {/* Charts Row 1 */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        {/* Retention & Churn Trend */}
        <Card className="p-5 xl:col-span-8">
          <div className="mb-4 flex items-center justify-between gap-3">
            <div>
              <h2 className="text-base font-bold text-slate-900 dark:text-white">Retention &amp; Churn Trajectory</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">12-month active portfolio retention rate (%) vs. monthly churn rate (%)</p>
            </div>
            <Badge tone="teal">Live SQL</Badge>
          </div>
          <div className="h-[290px]">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.retention_churn_trends} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="retGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#14B8A6" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#14B8A6" stopOpacity={0.02} />
                  </linearGradient>
                  <linearGradient id="churnGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#F43F5E" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#F43F5E" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke={gridColor} vertical={false} />
                <XAxis dataKey="month" tick={{ fill: axisColor, fontSize: 11 }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fill: axisColor, fontSize: 11 }} axisLine={false} tickLine={false} unit="%" />
                <Tooltip contentStyle={tooltipStyle} />
                <Area type="monotone" dataKey="retention_rate" name="Retention (%)" stroke="#0D9488" strokeWidth={2.5} fill="url(#retGrad)" animationDuration={300} />
                <Area type="monotone" dataKey="churn_rate" name="Monthly Churn (%)" stroke="#EF4444" strokeWidth={2} fill="url(#churnGrad)" animationDuration={300} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>

        {/* Health Distribution */}
        <Card className="p-5 xl:col-span-4">
          <div className="mb-4">
            <h2 className="text-base font-bold text-slate-900 dark:text-white">Health Distribution</h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">Active portfolio breakdown across scoring tiers</p>
          </div>
          <div className="h-[205px]">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={data.health_distribution}
                  dataKey="count"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={56}
                  outerRadius={82}
                  paddingAngle={4}
                  strokeWidth={0}
                >
                  {data.health_distribution.map((entry) => (
                    <Cell key={entry.name} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip contentStyle={tooltipStyle} />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-2 space-y-2">
            {data.health_distribution.map((item) => (
              <div key={item.name} className="flex items-center justify-between text-xs">
                <div className="flex items-center gap-2">
                  <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: item.color }} />
                  <span className="font-medium text-slate-700 dark:text-slate-200">{item.name}</span>
                  <span className="text-slate-400">({item.range})</span>
                </div>
                <span className="tabular-nums font-bold text-slate-900 dark:text-white">{item.count}</span>
              </div>
            ))}
          </div>
        </Card>
      </div>

      {/* Charts Row 2 */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        {/* Revenue by Segment */}
        <Card className="p-5 xl:col-span-6">
          <div className="mb-4">
            <h2 className="text-base font-bold text-slate-900 dark:text-white">Revenue by Client Segment</h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">Active Monthly Recurring Revenue (MRR) by tier</p>
          </div>
          <div className="h-[250px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.revenue_by_segment} margin={{ top: 8, right: 12, left: 4, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke={gridColor} vertical={false} />
                <XAxis dataKey="segment" tick={{ fill: axisColor, fontSize: 12 }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fill: axisColor, fontSize: 11 }} axisLine={false} tickLine={false} tickFormatter={(v) => `$${Math.round(v / 1000)}k`} />
                <Tooltip contentStyle={tooltipStyle} formatter={(v: any) => [formatCurrency(v), 'MRR']} />
                <Bar dataKey="mrr" radius={[10, 10, 0, 0]}>
                  {data.revenue_by_segment.map((entry, idx) => (
                    <Cell key={entry.segment} fill={['#0D9488', '#059669', '#2563EB', '#64748B'][idx % 4]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        {/* Recent Activities */}
        <Card className="p-5 xl:col-span-6">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-slate-900 dark:text-white">Recent Client Activities</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">Latest logged calls, QBRs, emails, and escalations</p>
            </div>
            <Link to="/activities" className="text-xs font-semibold text-teal-600 hover:underline dark:text-teal-400">
              View all →
            </Link>
          </div>
          <div className="divide-y divide-warm-100 dark:divide-charcoal-700/70">
            {data.recent_activities.slice(0, 6).map((act) => (
              <div
                key={act.id}
                onClick={() => navigate(`/clients/${act.client_id}`)}
                className="flex cursor-pointer items-center justify-between gap-3 py-2.5 transition hover:bg-warm-50 dark:hover:bg-charcoal-700/30"
              >
                <div className="flex min-w-0 items-center gap-3">
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-teal-500/10 text-teal-600 dark:text-teal-400">
                    <Activity className="h-4 w-4" />
                  </div>
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-slate-900 dark:text-white">{act.subject}</p>
                    <p className="truncate text-xs text-slate-500 dark:text-slate-400">
                      {act.client_name} · <span className="capitalize">{act.activity_type}</span>
                    </p>
                  </div>
                </div>
                <span className="shrink-0 text-xs text-slate-400">{formatRelativeDate(act.occurred_at)}</span>
              </div>
            ))}
          </div>
        </Card>
      </div>

      {/* Priority Action List */}
      <Card className="overflow-hidden">
        <div className="flex flex-col justify-between gap-2 border-b border-warm-200 px-5 py-4 dark:border-charcoal-700 sm:flex-row sm:items-center">
          <div className="flex items-center gap-2.5">
            <AlertTriangle className="h-5 w-5 text-amber-500" />
            <div>
              <h2 className="text-base font-bold text-slate-900 dark:text-white">Priority Action List</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Active accounts ranked by combined health urgency, ML churn probability, and renewal proximity
              </p>
            </div>
          </div>
          <Link to="/churn" className="text-xs font-semibold text-teal-600 hover:underline dark:text-teal-400">
            Open Churn Intelligence →
          </Link>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-warm-50 text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:bg-charcoal-850 dark:text-slate-400">
              <tr>
                <th className="px-5 py-3">Client</th>
                <th className="px-4 py-3">MRR</th>
                <th className="px-4 py-3">Health</th>
                <th className="px-4 py-3">Churn Prob</th>
                <th className="px-4 py-3">Renewal</th>
                <th className="px-4 py-3">Primary Risk Signal</th>
                <th className="px-5 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-warm-100 dark:divide-charcoal-700/70">
              {data.priority_actions.map((row) => (
                <tr key={row.client_id} className="transition hover:bg-warm-50/70 dark:hover:bg-charcoal-700/25">
                  <td className="px-5 py-3.5">
                    <div className="font-semibold text-slate-900 dark:text-white">{row.company_name}</div>
                    <div className="text-xs text-slate-500 dark:text-slate-400">
                      {row.segment} · Payment: {humanize(row.payment_status)}
                    </div>
                  </td>
                  <td className="px-4 py-3.5 tabular-nums font-medium">{formatCurrency(row.mrr)}</td>
                  <td className="px-4 py-3.5">
                    <Badge tone={healthBadgeTone(row.health_category)}>
                      {row.health_score} · {row.health_category}
                    </Badge>
                  </td>
                  <td className="px-4 py-3.5">
                    <Badge tone={riskBadgeTone(row.churn_risk_tier)}>
                      {row.churn_probability}% · {row.churn_risk_tier}
                    </Badge>
                  </td>
                  <td className="px-4 py-3.5 tabular-nums text-xs text-slate-600 dark:text-slate-300">
                    {row.days_to_renewal >= 0 ? `In ${row.days_to_renewal}d` : `${Math.abs(row.days_to_renewal)}d ago`}
                  </td>
                  <td className="max-w-xs px-4 py-3.5 text-xs text-slate-600 dark:text-slate-300">
                    {row.primary_reason}
                  </td>
                  <td className="px-5 py-3.5 text-right">
                    <Link
                      to={`/clients/${row.client_id}`}
                      className="inline-flex items-center gap-1 rounded-lg border border-warm-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-teal-700 transition hover:border-teal-500/40 hover:bg-teal-50 dark:border-charcoal-600 dark:bg-charcoal-850 dark:text-teal-300 dark:hover:bg-charcoal-700"
                    >
                      Inspect <ArrowUpRight className="h-3.5 w-3.5" />
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}
