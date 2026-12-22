import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { ThemeProvider } from '../context/ThemeContext'
import { DashboardPage } from '../pages/DashboardPage'

const MOCK_DASH = {
  kpis: {
    total_clients: 165,
    active_clients: 120,
    churned_clients: 45,
    paused_clients: 6,
    healthy_clients: 62,
    needs_attention_clients: 34,
    at_risk_clients: 24,
    churn_rate_pct: 27.27,
    retention_rate_pct: 72.73,
    avg_health_score: 74.2,
    total_mrr: 1125000,
    total_arr: 13500000,
    total_acv: 13500000,
    avg_csat: 3.85,
    nps_score: 28.4,
    upcoming_follow_ups: 19,
    overdue_tasks: 5,
    open_tickets: 41,
    renewals_next_60d: 14,
    revenue_at_renewal_60d: 980000,
  },
  health_distribution: [
    { name: 'Healthy', range: '80–100', count: 62, color: '#10B981' },
    { name: 'Needs Attention', range: '60–79', count: 34, color: '#F59E0B' },
    { name: 'At Risk', range: '0–59', count: 24, color: '#EF4444' },
  ],
  churn_risk_distribution: [
    { tier: 'High', count: 22, color: '#EF4444' },
    { tier: 'Medium', count: 40, color: '#F59E0B' },
    { tier: 'Low', count: 58, color: '#10B981' },
  ],
  retention_churn_trends: [
    { month: 'Nov 26', period: '2026-11-01', active_clients: 118, churned_clients: 2, churn_rate: 1.7, retention_rate: 98.3, mrr: 1080000 },
    { month: 'Dec 26', period: '2026-12-01', active_clients: 120, churned_clients: 1, churn_rate: 0.8, retention_rate: 99.2, mrr: 1125000 },
  ],
  revenue_by_segment: [
    { segment: 'Enterprise', clients: 22, mrr: 540000, acv: 6480000, avg_health: 78 },
    { segment: 'Mid-Market', clients: 40, mrr: 360000, acv: 4320000, avg_health: 73 },
  ],
  recent_activities: [
    {
      id: 1,
      client_id: 10,
      client_name: 'Apex Digital',
      activity_type: 'qbr',
      subject: 'Executive QBR Session',
      outcome: 'Renewing',
      sentiment_hint: 'positive',
      occurred_at: new Date().toISOString(),
    },
  ],
  priority_actions: [
    {
      client_id: 22,
      company_name: 'Nimbus Analytics',
      segment: 'Enterprise',
      mrr: 22000,
      health_score: 44.5,
      health_category: 'At Risk',
      churn_probability: 81.2,
      churn_risk_tier: 'High',
      days_to_renewal: 18,
      payment_status: 'delayed_30',
      primary_reason: '2 SLA breaches recorded in last 90 days.',
      recommended_action: 'Escalate immediately.',
      urgency_index: 84,
    },
  ],
  data_disclosure: 'Synthetic data',
}

describe('DashboardPage', () => {
  it('renders executive KPIs, priority actions, and recent activities', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => MOCK_DASH,
    } as Response)

    render(
      <ThemeProvider>
        <MemoryRouter>
          <DashboardPage />
        </MemoryRouter>
      </ThemeProvider>,
    )

    await waitFor(() => {
      expect(screen.getByText('Executive Command Center')).toBeInTheDocument()
    })
    expect(screen.getByText('165')).toBeInTheDocument()
    expect(screen.getByText('74.2/100')).toBeInTheDocument()
    expect(screen.getByText('72.73%')).toBeInTheDocument()
    expect(screen.getByText('Nimbus Analytics')).toBeInTheDocument()
    expect(screen.getByText('Executive QBR Session')).toBeInTheDocument()
  })
})
