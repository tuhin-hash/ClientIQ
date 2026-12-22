import React, { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from 'recharts'
import { AlertOctagon, BrainCircuit, DollarSign, Layers, RefreshCw, ShieldCheck, TrendingDown } from 'lucide-react'
import { apiRequest } from '../lib/api'
import { useTheme } from '../context/ThemeContext'
import { formatCurrency, riskBadgeTone } from '../lib/format'
import { Badge, Card, LoadingState, PageHeader, StatCard, Toast } from '../components/ui'

const CLUSTER_COLORS = ['#0D9488', '#2563EB', '#F59E0B', '#EF4444']

export function ChurnPredictionPage() {
  const { theme } = useTheme()
  const [data, setData] = useState<any>(null)
  const [riskTier, setRiskTier] = useState('')
  const [loading, setLoading] = useState(true)
  const [training, setTraining] = useState(false)
  const [toast, setToast] = useState<string | null>(null)

  const load = useCallback(async () => {
    setLoading(true)
    const qs = riskTier ? `?risk_tier=${encodeURIComponent(riskTier)}` : ''
    const res = await apiRequest(`/churn/overview${qs}`)
    setData(res)
    setLoading(false)
  }, [riskTier])

  useEffect(() => {
    load()
  }, [load])

  const handleRetrain = async () => {
    setTraining(true)
    try {
      const res = await apiRequest<any>('/churn/train', { method: 'POST' })
      setToast(`Retrained ${res.metrics.selected_model}: ROC-AUC ${res.metrics.roc_auc}, CV-AUC ${res.metrics.cv_roc_auc_mean}.`)
      setTimeout(() => setToast(null), 4000)
      load()
    } finally {
      setTraining(false)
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

  if (loading && !data) return <LoadingState label="Loading Scikit-learn churn intelligence..." />

  const m = data?.model_metrics
  const cm: number[][] = m?.confusion_matrix || [[0, 0], [0, 0]]

  return (
    <div className="space-y-6">
      <PageHeader
        title="Predictive Churn & K-Means Intelligence"
        description="Leak-free Scikit-learn pipeline evaluating Random Forest, Gradient Boosting & Logistic Regression with 5-fold stratified CV."
        actions={
          <button type="button" onClick={handleRetrain} disabled={training} className="ciq-btn-primary">
            <RefreshCw className={`h-4 w-4 ${training ? 'animate-spin' : ''}`} /> {training ? 'Training...' : 'Retrain Pipeline'}
          </button>
        }
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <StatCard label="Selected Model" value={m?.selected_model || 'N/A'} subtext={`Version ${m?.model_version || '—'}`} icon={BrainCircuit} accent="blue" />
        <StatCard label="Held-Out ROC-AUC" value={m?.roc_auc?.toFixed(3) ?? '—'} subtext={`5-fold CV: ${m?.cv_roc_auc_mean?.toFixed(3) ?? '—'}`} icon={ShieldCheck} accent="teal" />
        <StatCard label="Precision / Recall" value={`${((m?.precision ?? 0) * 100).toFixed(0)}% / ${((m?.recall ?? 0) * 100).toFixed(0)}%`} subtext={`F1 Score: ${(m?.f1_score ?? 0).toFixed(3)}`} icon={TrendingDown} accent="emerald" />
        <StatCard label="High-Risk Active" value={data?.risk_counts?.High ?? 0} subtext={`Medium: ${data?.risk_counts?.Medium ?? 0} · Low: ${data?.risk_counts?.Low ?? 0}`} icon={AlertOctagon} accent="rose" />
        <StatCard label="High-Risk MRR" value={formatCurrency(data?.high_risk_mrr_exposure ?? 0, true)} subtext="Active revenue exposure" icon={DollarSign} accent="amber" />
      </div>

      {/* Model Comparison + Feature Importance + ROC */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        <Card className="p-5 xl:col-span-5">
          <h2 className="text-base font-bold">Model Feature Importance</h2>
          <p className="mb-4 text-xs text-slate-500">Top predictors driving churn probability</p>
          <div className="h-[290px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={(m?.feature_importance || []).slice(0, 9)} layout="vertical" margin={{ left: 20, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke={gridColor} horizontal={false} />
                <XAxis type="number" tick={{ fill: axisColor, fontSize: 10 }} axisLine={false} tickLine={false} />
                <YAxis type="category" dataKey="label" width={140} tick={{ fill: axisColor, fontSize: 10 }} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={tooltipStyle} />
                <Bar dataKey="importance" fill="#0D9488" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5 xl:col-span-4">
          <h2 className="text-base font-bold">ROC Curve (Test Split)</h2>
          <p className="mb-4 text-xs text-slate-500">AUC = {m?.roc_auc?.toFixed(3)} · Brier = {m?.brier_score?.toFixed(3)}</p>
          <div className="h-[290px]">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={m?.roc_curve || []}>
                <CartesianGrid strokeDasharray="3 3" stroke={gridColor} />
                <XAxis dataKey="fpr" type="number" domain={[0, 1]} tick={{ fill: axisColor, fontSize: 10 }} label={{ value: 'FPR', position: 'insideBottom', offset: -2, fill: axisColor, fontSize: 10 }} />
                <YAxis dataKey="tpr" type="number" domain={[0, 1]} tick={{ fill: axisColor, fontSize: 10 }} />
                <Tooltip contentStyle={tooltipStyle} />
                <Line type="monotone" dataKey="tpr" name="TPR" stroke="#10B981" strokeWidth={2.5} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5 xl:col-span-3">
          <h2 className="text-base font-bold">Confusion Matrix</h2>
          <p className="mb-4 text-xs text-slate-500">Test split (n = {m?.test_samples ?? 0})</p>
          <div className="grid grid-cols-2 gap-2 text-center">
            <div className="rounded-xl bg-emerald-500/10 p-4">
              <div className="text-[10px] font-semibold uppercase text-emerald-700 dark:text-emerald-300">True Stay</div>
              <div className="mt-1 tabular-nums text-2xl font-bold">{cm[0]?.[0] ?? 0}</div>
            </div>
            <div className="rounded-xl bg-amber-500/10 p-4">
              <div className="text-[10px] font-semibold uppercase text-amber-700 dark:text-amber-300">False Churn</div>
              <div className="mt-1 tabular-nums text-2xl font-bold">{cm[0]?.[1] ?? 0}</div>
            </div>
            <div className="rounded-xl bg-rose-500/10 p-4">
              <div className="text-[10px] font-semibold uppercase text-rose-700 dark:text-rose-300">Missed Churn</div>
              <div className="mt-1 tabular-nums text-2xl font-bold">{cm[1]?.[0] ?? 0}</div>
            </div>
            <div className="rounded-xl bg-teal-500/15 p-4">
              <div className="text-[10px] font-semibold uppercase text-teal-700 dark:text-teal-300">True Churn</div>
              <div className="mt-1 tabular-nums text-2xl font-bold">{cm[1]?.[1] ?? 0}</div>
            </div>
          </div>

          <div className="mt-4 space-y-1.5 border-t border-warm-100 pt-3 text-[11px] dark:border-charcoal-700">
            <div className="font-semibold text-slate-700 dark:text-slate-200">Candidate Comparison (CV AUC)</div>
            {(m?.model_comparison || []).map((c: any) => (
              <div key={c.model_name} className="flex justify-between">
                <span className="truncate">{c.model_name}</span>
                <span className="tabular-nums font-bold">{c.cv_roc_auc_mean.toFixed(3)}</span>
              </div>
            ))}
          </div>
        </Card>
      </div>

      {/* K-Means Segmentation */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        <Card className="p-5 xl:col-span-6">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h2 className="flex items-center gap-2 text-base font-bold"><Layers className="h-4 w-4 text-teal-500" /> K-Means Client Clusters (K=4)</h2>
              <p className="text-xs text-slate-500">Silhouette Score: <strong>{m?.segmentation?.silhouette_score ?? '—'}</strong></p>
            </div>
          </div>
          <div className="space-y-2.5">
            {(m?.segmentation?.clusters || []).map((cl: any, idx: number) => (
              <div key={cl.cluster_id} className="flex items-center justify-between rounded-xl border border-warm-100 bg-warm-50/60 p-3 dark:border-charcoal-700 dark:bg-charcoal-850">
                <div className="flex items-center gap-3">
                  <span className="h-3 w-3 rounded-full" style={{ backgroundColor: CLUSTER_COLORS[idx % 4] }} />
                  <div>
                    <div className="text-sm font-semibold">{cl.label}</div>
                    <div className="text-[11px] text-slate-500">
                      {cl.client_count} clients · Avg Eng {cl.avg_engagement} · Avg CSAT {cl.avg_csat}
                    </div>
                  </div>
                </div>
                <div className="text-right">
                  <div className="tabular-nums text-xs font-bold">{formatCurrency(cl.avg_mrr)}/mo</div>
                  <div className="text-[11px] text-slate-400">{cl.churn_rate_pct}% hist churn</div>
                </div>
              </div>
            ))}
          </div>
        </Card>

        <Card className="p-5 xl:col-span-6">
          <h2 className="mb-1 text-base font-bold">Engagement vs. Churn Probability</h2>
          <p className="mb-4 text-xs text-slate-500">Each point represents an active account sized by MRR</p>
          <div className="h-[250px]">
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart>
                <CartesianGrid strokeDasharray="3 3" stroke={gridColor} />
                <XAxis dataKey="engagement" name="Engagement" unit="" tick={{ fill: axisColor, fontSize: 10 }} />
                <YAxis dataKey="churn_probability" name="Churn Prob" unit="%" tick={{ fill: axisColor, fontSize: 10 }} />
                <ZAxis dataKey="mrr" range={[40, 260]} name="MRR" />
                <Tooltip contentStyle={tooltipStyle} cursor={{ strokeDasharray: '3 3' }} />
                <Scatter data={data?.scatter_points || []}>
                  {(data?.scatter_points || []).map((pt: any) => (
                    <Cell
                      key={pt.client_id}
                      fill={pt.risk_tier === 'High' ? '#EF4444' : pt.risk_tier === 'Medium' ? '#F59E0B' : '#10B981'}
                      fillOpacity={0.78}
                    />
                  ))}
                </Scatter>
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* Leakage Prevention Disclosure */}
      <Card className="border-teal-500/20 bg-teal-500/[0.04] p-4">
        <div className="text-xs font-bold text-teal-800 dark:text-teal-300">Leakage-Free Evaluation Safeguards</div>
        <ul className="mt-1.5 grid grid-cols-1 gap-1 text-xs text-slate-600 dark:text-slate-300 md:grid-cols-2">
          {(m?.leakage_prevention || []).map((line: string, i: number) => (
            <li key={i}>✓ {line}</li>
          ))}
        </ul>
      </Card>

      {/* Risk Tier Predictions Table */}
      <Card className="overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-warm-200 px-5 py-4 dark:border-charcoal-700">
          <h2 className="text-base font-bold">Predicted Churn Risk Register</h2>
          <div className="flex gap-2">
            {['', 'High', 'Medium', 'Low'].map((tier) => (
              <button
                key={tier || 'all'}
                type="button"
                onClick={() => setRiskTier(tier)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
                  riskTier === tier
                    ? 'bg-teal-600 text-white'
                    : 'bg-warm-100 text-slate-600 dark:bg-charcoal-700 dark:text-slate-300'
                }`}
              >
                {tier || 'All Tiers'}
              </button>
            ))}
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-warm-50 text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:bg-charcoal-850">
              <tr>
                <th className="px-5 py-3">Client</th>
                <th className="px-4 py-3">MRR</th>
                <th className="px-4 py-3">Churn Prob</th>
                <th className="px-4 py-3">Risk Tier</th>
                <th className="px-4 py-3">ML Cluster</th>
                <th className="px-4 py-3">Top Contributing Signal</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-warm-100 dark:divide-charcoal-700/70">
              {(data?.accounts || []).slice(0, 40).map((acc: any) => (
                <tr key={acc.client_id} className="hover:bg-warm-50/70 dark:hover:bg-charcoal-700/25">
                  <td className="px-5 py-3">
                    <Link to={`/clients/${acc.client_id}`} className="font-semibold hover:text-teal-600">{acc.company_name}</Link>
                    <div className="text-xs text-slate-400">{acc.segment} · Health {acc.health_score ?? '—'}</div>
                  </td>
                  <td className="px-4 py-3 tabular-nums font-medium">{formatCurrency(acc.mrr)}</td>
                  <td className="px-4 py-3 tabular-nums font-bold">{acc.churn_probability}%</td>
                  <td className="px-4 py-3"><Badge tone={riskBadgeTone(acc.risk_tier)}>{acc.risk_tier}</Badge></td>
                  <td className="px-4 py-3 text-xs text-teal-600 dark:text-teal-400">{acc.ml_cluster_label || '—'}</td>
                  <td className="px-4 py-3 text-xs text-slate-600 dark:text-slate-300">
                    {acc.top_factors?.[0] ? `${acc.top_factors[0].label}: ${acc.top_factors[0].value} (med ${acc.top_factors[0].median})` : '—'}
                  </td>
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
