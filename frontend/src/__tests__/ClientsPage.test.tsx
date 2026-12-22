import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { ClientsPage } from '../pages/ClientsPage'

describe('ClientsPage', () => {
  it('renders client list, filters by search, and opens New Client modal', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.includes('/clients/meta/filters')) {
        return {
          ok: true,
          status: 200,
          json: async () => ({
            industries: ['AdTech & MarTech', 'FinTech'],
            segments: ['Enterprise', 'Mid-Market'],
            statuses: ['active', 'at_risk'],
            health_categories: ['Healthy', 'Needs Attention', 'At Risk'],
            risk_tiers: ['High', 'Medium', 'Low'],
            owners: [],
          }),
        } as Response
      }
      return {
        ok: true,
        status: 200,
        json: async () => ({
          items: [
            {
              id: 1,
              code: 'CLQ-1001',
              company_name: 'Stratos Media',
              industry: 'AdTech & MarTech',
              segment: 'Enterprise',
              ml_cluster_id: 0,
              ml_cluster_label: 'Strategic Champions',
              status: 'active',
              country: 'India',
              annual_contract_value: 180000,
              monthly_recurring_revenue: 15000,
              payment_status: 'current',
              onboarding_date: '2025-05-01',
              renewal_date: '2027-05-01',
              owner_id: 1,
              owner_name: 'Tuhin Das',
              health_score: 88.4,
              health_category: 'Healthy',
              churn_probability: 14.2,
              churn_risk_tier: 'Low',
              open_tickets: 0,
              avg_csat: 4.8,
              last_activity_at: null,
            },
          ],
          total: 1,
          page: 1,
          page_size: 15,
          total_pages: 1,
        }),
      } as Response
    })

    render(
      <MemoryRouter>
        <ClientsPage />
      </MemoryRouter>,
    )

    await waitFor(() => {
      expect(screen.getByText('Stratos Media')).toBeInTheDocument()
    })
    expect(screen.getByText('Strategic Champions')).toBeInTheDocument()

    // Search sends updated query param
    const user = userEvent.setup()
    await user.type(screen.getByLabelText('Search clients'), 'Stratos')
    await waitFor(() => {
      expect(fetchMock.mock.calls.some(([u]) => String(u).includes('search=Stratos'))).toBe(true)
    })

    // Open New Client modal
    await user.click(screen.getByRole('button', { name: /New Client/i }))
    expect(screen.getByRole('dialog', { name: /Add New Client/i })).toBeInTheDocument()
  })
})
