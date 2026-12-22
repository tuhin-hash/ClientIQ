import React, { useCallback, useEffect, useState } from 'react'
import { Download, FileBarChart2, FileSpreadsheet, FileText, History } from 'lucide-react'
import { apiDownload, apiRequest } from '../lib/api'
import { formatBytes, formatDate, humanize } from '../lib/format'
import type { ReportHistoryItem } from '../types'
import { Badge, Card, LoadingState, PageHeader, Toast } from '../components/ui'

const REPORT_TYPES = [
  { id: 'client_health', label: 'Client Health Report', desc: 'Scores, factor breakdowns, categories & renewal dates.' },
  { id: 'churn_risk', label: 'Churn Risk Report', desc: 'ML probabilities, risk tiers & top contributing signals.' },
  { id: 'retention', label: 'Retention & Renewal Report', desc: 'Onboarding, renewal windows, ACV & payment health.' },
  { id: 'satisfaction', label: 'Satisfaction & CSAT Report', desc: 'CSAT, NPS, NLP sentiment scores & themes.' },
  { id: 'revenue', label: 'Recurring Revenue Report', desc: 'MRR, expansion, contraction & invoice delinquency.' },
  { id: 'account_activity', label: 'Account Activity Report', desc: 'Logged calls, emails, meetings, QBRs & outcomes.' },
]

export function ReportsPage() {
  const [reportType, setReportType] = useState('client_health')
  const [segment, setSegment] = useState('')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [preview, setPreview] = useState<{ headers: string[]; rows: any[]; total_rows: number } | null>(null)
  const [history, setHistory] = useState<ReportHistoryItem[]>([])
  const [loading, setLoading] = useState(false)
  const [exporting, setExporting] = useState(false)
  const [toast, setToast] = useState<string | null>(null)

  const loadHistory = useCallback(() => {
    apiRequest<ReportHistoryItem[]>('/reports/history').then(setHistory).catch(() => {})
  }, [])

  const loadPreview = useCallback(async () => {
    setLoading(true)
    const p = new URLSearchParams({ report_type: reportType })
    if (segment) p.set('segment', segment)
    if (dateFrom) p.set('date_from', dateFrom)
    if (dateTo) p.set('date_to', dateTo)
    try {
      const res = await apiRequest<any>(`/reports/preview?${p.toString()}`)
      setPreview(res)
    } finally {
      setLoading(false)
    }
  }, [reportType, segment, dateFrom, dateTo])

  useEffect(() => {
    loadPreview()
    loadHistory()
  }, [loadPreview, loadHistory])

  const exportReport = async (format: 'csv' | 'pdf') => {
    setExporting(true)
    try {
      const filename = await apiDownload(
        '/reports/generate',
        {
          method: 'POST',
          body: JSON.stringify({
            report_type: reportType,
            format,
            segment: segment || null,
            date_from: dateFrom || null,
            date_to: dateTo || null,
          }),
        },
        `clientiq_${reportType}.${format}`,
      )
      setToast(`Exported ${filename}`)
      setTimeout(() => setToast(null), 3500)
      loadHistory()
    } finally {
      setExporting(false)
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Reports & Executive Exports"
        description="Generate filtered portfolio intelligence reports in CSV and presentation-ready PDF formats."
        actions={
          <>
            <button type="button" disabled={exporting} onClick={() => exportReport('csv')} className="ciq-btn-secondary">
              <FileSpreadsheet className="h-4 w-4 text-emerald-600" /> Export CSV
            </button>
            <button type="button" disabled={exporting} onClick={() => exportReport('pdf')} className="ciq-btn-primary">
              <FileText className="h-4 w-4" /> Export PDF
            </button>
          </>
        }
      />

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {REPORT_TYPES.map((rt) => (
          <button
            key={rt.id}
            type="button"
            onClick={() => setReportType(rt.id)}
            className={`rounded-2xl border p-4 text-left transition ${
              reportType === rt.id
                ? 'border-teal-500 bg-teal-500/[0.08] shadow-sm'
                : 'border-warm-200 bg-white hover:border-teal-400/50 dark:border-charcoal-700 dark:bg-charcoal-800'
            }`}
          >
            <div className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
              <FileBarChart2 className="h-4 w-4 text-teal-500" /> {rt.label}
            </div>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{rt.desc}</p>
          </button>
        ))}
      </div>

      {/* Filters */}
      <Card className="grid grid-cols-1 gap-3 p-4 md:grid-cols-4">
        <div>
          <label className="ciq-label">Segment</label>
          <select className="ciq-input" value={segment} onChange={(e) => setSegment(e.target.value)}>
            <option value="">All Segments</option>
            {['Enterprise', 'Mid-Market', 'Growth', 'SMB'].map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </div>
        <div>
          <label className="ciq-label">Date From</label>
          <input type="date" className="ciq-input" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
        </div>
        <div>
          <label className="ciq-label">Date To</label>
          <input type="date" className="ciq-input" value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
        </div>
        <div className="flex items-end">
          <div className="w-full rounded-xl bg-warm-50 px-3.5 py-2.5 text-xs font-semibold text-slate-600 dark:bg-charcoal-850 dark:text-slate-300">
            Matching Rows: <span className="tabular-nums text-teal-600 dark:text-teal-400">{preview?.total_rows ?? 0}</span>
          </div>
        </div>
      </Card>

      {/* Preview Table */}
      <Card className="overflow-hidden">
        <div className="border-b border-warm-200 px-5 py-3.5 dark:border-charcoal-700">
          <h2 className="text-sm font-bold">Live Preview (up to 50 rows)</h2>
        </div>
        {loading ? <LoadingState label="Building report preview..." /> : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-warm-50 uppercase tracking-wide text-slate-500 dark:bg-charcoal-850">
                <tr>
                  {(preview?.headers || []).map((h) => <th key={h} className="whitespace-nowrap px-4 py-2.5">{h}</th>)}
                </tr>
              </thead>
              <tbody className="divide-y divide-warm-100 dark:divide-charcoal-700/70">
                {(preview?.rows || []).slice(0, 20).map((row, idx) => (
                  <tr key={idx}>
                    {(preview?.headers || []).map((h) => <td key={h} className="whitespace-nowrap px-4 py-2.5">{String(row[h] ?? '')}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* Report History */}
      <Card className="overflow-hidden">
        <div className="flex items-center gap-2 border-b border-warm-200 px-5 py-4 dark:border-charcoal-700">
          <History className="h-4 w-4 text-teal-500" />
          <h2 className="text-base font-bold">Export History</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-warm-50 uppercase text-slate-500 dark:bg-charcoal-850">
              <tr>
                <th className="px-5 py-3">Report</th>
                <th className="px-4 py-3">Format</th>
                <th className="px-4 py-3">Rows</th>
                <th className="px-4 py-3">Size</th>
                <th className="px-4 py-3">Generated By</th>
                <th className="px-4 py-3">Date</th>
                <th className="px-5 py-3 text-right">Download</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-warm-100 dark:divide-charcoal-700/70">
              {history.length === 0 ? (
                <tr><td colSpan={7} className="px-5 py-6 text-center text-slate-500">No exports generated yet. Click Export CSV or Export PDF above.</td></tr>
              ) : history.map((h) => (
                <tr key={h.id}>
                  <td className="px-5 py-3 font-semibold">{h.title}</td>
                  <td className="px-4 py-3"><Badge tone={h.format === 'pdf' ? 'rose' : 'emerald'}>{h.format.toUpperCase()}</Badge></td>
                  <td className="px-4 py-3 tabular-nums">{h.row_count}</td>
                  <td className="px-4 py-3 tabular-nums">{formatBytes(h.file_size_bytes)}</td>
                  <td className="px-4 py-3">{h.generated_by_name || humanize(h.status)}</td>
                  <td className="px-4 py-3">{formatDate(h.created_at)}</td>
                  <td className="px-5 py-3 text-right">
                    <button
                      type="button"
                      onClick={() => apiDownload(`/reports/history/${h.id}/download`, {}, `report_${h.id}.${h.format}`)}
                      className="inline-flex items-center gap-1 font-semibold text-teal-600 hover:underline dark:text-teal-400"
                    >
                      <Download className="h-3.5 w-3.5" /> Re-download
                    </button>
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
