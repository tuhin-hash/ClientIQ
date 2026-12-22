import React, { useEffect, useState } from 'react'
import { BrainCircuit, Database, History, Send, ShieldCheck, Sparkles } from 'lucide-react'
import { apiRequest } from '../lib/api'
import { formatDate, humanize } from '../lib/format'
import type { AIResponseItem, ClientListResponse } from '../types'
import { Badge, Card, LoadingState, PageHeader } from '../components/ui'
import { MarkdownBrief } from '../components/ui/MarkdownBrief'

const ACTIONS = [
  { id: 'client_summary', label: 'Client Summary', desc: 'Executive overview grounded in live DB records.' },
  { id: 'health_explanation', label: 'Explain Health Score', desc: 'Break down the 7 weighted factor scores.' },
  { id: 'churn_warning', label: 'Churn Warning Signs', desc: 'Top ML risk signals & operational alerts.' },
  { id: 'retention_strategy', label: 'Retention Strategy', desc: '30-60-90 day save plan tailored to risks.' },
  { id: 'follow_up', label: 'Follow-Up Actions', desc: 'Prioritized next CSM touchpoints.' },
  { id: 'interaction_summary', label: 'Summarize Interactions', desc: 'Synthesize recent logged touchpoints.' },
  { id: 'dissatisfied_scan', label: 'Dissatisfied Scan', desc: 'Portfolio-wide negative feedback audit.' },
  { id: 'meeting_brief', label: 'Meeting Prep Brief', desc: 'Agenda talking points before client call.' },
]

export function AiAssistantPage() {
  const [clients, setClients] = useState<{ id: number; company_name: string }[]>([])
  const [selectedClient, setSelectedClient] = useState<string>('')
  const [prompt, setPrompt] = useState('')
  const [active, setActive] = useState<AIResponseItem | null>(null)
  const [history, setHistory] = useState<AIResponseItem[]>([])
  const [ollamaStatus, setOllamaStatus] = useState<any>(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    apiRequest('/ai/status').then(setOllamaStatus).catch(() => {})
    apiRequest<ClientListResponse>('/clients?page_size=200&sort_by=churn_probability&sort_dir=desc').then((r) => {
      const nonChurned = r.items.filter((c) => c.status !== 'churned')
      const ordered = nonChurned.length > 0 ? nonChurned : r.items
      setClients(ordered.map((c) => ({ id: c.id, company_name: `${c.company_name} (${c.churn_risk_tier || 'Unscored'} · ${c.churn_probability ?? 0}%)` })))
      if (ordered.length > 0) setSelectedClient(String(ordered[0].id))
    })
    apiRequest<AIResponseItem[]>('/ai/history?limit=15').then((h) => {
      setHistory(h)
      if (h.length > 0) setActive(h[0])
    })
  }, [])

  const runAction = async (action_type: string, customPrompt?: string) => {
    setLoading(true)
    try {
      const res = await apiRequest<AIResponseItem>('/ai/generate', {
        method: 'POST',
        body: JSON.stringify({
          client_id: action_type === 'dissatisfied_scan' ? null : (selectedClient ? Number(selectedClient) : null),
          action_type,
          prompt: customPrompt || undefined,
        }),
      })
      setActive(res)
      setHistory((prev) => [res, ...prev.slice(0, 14)])
      if (customPrompt) setPrompt('')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Client Intelligence Assistant"
        description="Evidence-grounded briefs with strict separation between verified PostgreSQL records and AI-generated recommendations."
        actions={
          <Badge tone={ollamaStatus?.available ? 'emerald' : 'blue'} className="px-3 py-1.5">
            <BrainCircuit className="h-3.5 w-3.5" />
            {ollamaStatus?.available
              ? `Ollama Live · ${ollamaStatus.model}`
              : 'Deterministic Fallback Ready (Ollama Offline)'}
          </Badge>
        }
      />

      {/* Action Launcher */}
      <Card className="p-5">
        <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-end">
          <div className="flex-1">
            <label className="ciq-label" htmlFor="ai-client-select">Target Account (sorted by churn risk)</label>
            <select
              id="ai-client-select"
              className="ciq-input"
              value={selectedClient}
              onChange={(e) => setSelectedClient(e.target.value)}
            >
              {clients.map((c) => <option key={c.id} value={c.id}>{c.company_name}</option>)}
            </select>
          </div>
          <form
            className="flex flex-[1.6] gap-2"
            onSubmit={(e) => {
              e.preventDefault()
              if (prompt.trim()) runAction('custom_qa', prompt.trim())
            }}
          >
            <input
              className="ciq-input"
              placeholder="Ask a grounded question about this account..."
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
            />
            <button type="submit" disabled={loading} className="ciq-btn-primary shrink-0">
              <Send className="h-4 w-4" /> Ask
            </button>
          </form>
        </div>

        <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
          {ACTIONS.map((a) => (
            <button
              key={a.id}
              type="button"
              disabled={loading}
              onClick={() => runAction(a.id)}
              className="rounded-xl border border-warm-200 bg-warm-50/70 p-3 text-left transition hover:border-teal-500/50 hover:bg-teal-50/60 disabled:opacity-50 dark:border-charcoal-700 dark:bg-charcoal-850 dark:hover:border-teal-400/40 dark:hover:bg-teal-500/10"
            >
              <div className="flex items-center gap-1.5 text-xs font-bold text-slate-900 dark:text-white">
                <Sparkles className="h-3.5 w-3.5 text-teal-500" /> {a.label}
              </div>
              <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">{a.desc}</p>
            </button>
          ))}
        </div>
      </Card>

      {/* Main Split View: Output vs History */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        <Card className="p-6 xl:col-span-8">
          {loading ? (
            <LoadingState label="Generating grounded intelligence brief..." />
          ) : active ? (
            <div className="space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-warm-200 pb-4 dark:border-charcoal-700">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge tone={active.engine_used === 'ollama' ? 'emerald' : 'blue'}>
                      {active.engine_used === 'ollama' ? `Ollama · ${active.model_name}` : 'Deterministic Fallback Engine'}
                    </Badge>
                    <Badge tone="amber">AI-Generated Suggestion</Badge>
                    <Badge tone="slate">{humanize(active.action_type)}</Badge>
                  </div>
                  <h2 className="mt-2 text-lg font-bold text-slate-900 dark:text-white">
                    {active.client_name || 'Portfolio Audit'}
                  </h2>
                </div>
                <span className="text-xs text-slate-400">{formatDate(active.created_at)}</span>
              </div>

              <MarkdownBrief content={active.response_markdown} />

              {/* Verified Records Snapshot vs Suggestions */}
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/[0.04] p-4">
                  <div className="flex items-center gap-1.5 text-xs font-bold text-emerald-700 dark:text-emerald-300">
                    <Database className="h-3.5 w-3.5" /> Verified Business Records
                  </div>
                  <div className="mt-2 space-y-1 text-xs text-slate-600 dark:text-slate-300">
                    {active.verified_facts?.company_name ? (
                      <>
                        <div>Health: <strong>{active.verified_facts.health_score ?? 'N/A'}/100</strong> ({active.verified_facts.health_category})</div>
                        <div>ML Churn Risk: <strong>{active.verified_facts.churn_probability_pct ?? 'N/A'}%</strong> ({active.verified_facts.churn_risk_tier})</div>
                        <div>MRR: <strong>${Number(active.verified_facts.mrr || 0).toLocaleString()}</strong> · Payment: <strong>{active.verified_facts.payment_status}</strong></div>
                        <div>Open Tickets: <strong>{active.verified_facts.open_tickets_count}</strong> · CSAT: <strong>{active.verified_facts.avg_csat ?? 'N/A'}/5</strong></div>
                      </>
                    ) : (
                      <div>Sampled <strong>{active.verified_facts?.total_negative_records_sampled ?? 0}</strong> negative feedback records across <strong>{active.verified_facts?.dissatisfied_accounts_count ?? 0}</strong> accounts.</div>
                    )}
                  </div>
                </div>
                <div className="rounded-xl border border-blue-500/20 bg-blue-500/[0.04] p-4">
                  <div className="flex items-center gap-1.5 text-xs font-bold text-blue-700 dark:text-blue-300">
                    <ShieldCheck className="h-3.5 w-3.5" /> Suggested Next Actions
                  </div>
                  <ul className="mt-2 space-y-1 text-xs text-slate-600 dark:text-slate-300">
                    {(active.suggestions || []).map((s, i) => <li key={i}>• {s}</li>)}
                  </ul>
                </div>
              </div>
            </div>
          ) : (
            <p className="text-sm text-slate-500">Pick an account and select an intelligence workflow above.</p>
          )}
        </Card>

        <Card className="p-5 xl:col-span-4">
          <h2 className="mb-3 flex items-center gap-2 text-base font-bold"><History className="h-4 w-4 text-teal-500" /> Recent Briefings</h2>
          <div className="max-h-[540px] space-y-2 overflow-y-auto">
            {history.map((h) => (
              <button
                key={h.id}
                type="button"
                onClick={() => setActive(h)}
                className={`w-full rounded-xl border p-3 text-left transition ${
                  active?.id === h.id
                    ? 'border-teal-500/50 bg-teal-500/10'
                    : 'border-warm-100 bg-warm-50/40 hover:bg-warm-100/70 dark:border-charcoal-700 dark:bg-charcoal-850'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate text-xs font-bold">{h.client_name || 'Portfolio'}</span>
                  <Badge tone={h.engine_used === 'ollama' ? 'emerald' : 'blue'}>
                    {h.engine_used === 'ollama' ? 'Ollama' : 'Det'}
                  </Badge>
                </div>
                <div className="mt-1 flex items-center justify-between text-[11px] text-slate-500">
                  <span>{humanize(h.action_type)}</span>
                  <span>{formatDate(h.created_at)}</span>
                </div>
              </button>
            ))}
          </div>
        </Card>
      </div>
    </div>
  )
}
