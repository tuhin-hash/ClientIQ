import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { TasksPage } from '../pages/TasksPage'

describe('TasksPage', () => {
  it('displays tasks, switches to calendar view, and toggles completion', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input)
      if (url.includes('/clients?page_size=200')) {
        return { ok: true, status: 200, json: async () => ({ items: [{ id: 1, company_name: 'Pulse Labs' }] }) } as Response
      }
      if (url.includes('/tasks/summary')) {
        return { ok: true, status: 200, json: async () => ({ total: 1, pending: 1, in_progress: 0, completed: 0, overdue: 1, due_today: 0 }) } as Response
      }
      if (init?.method === 'PATCH') {
        return { ok: true, status: 200, json: async () => ({ id: 9, status: 'completed' }) } as Response
      }
      return {
        ok: true,
        status: 200,
        json: async () => [
          {
            id: 9,
            client_id: 1,
            client_name: 'Pulse Labs',
            assigned_to_id: 1,
            assigned_to_name: 'Tuhin Das',
            title: 'Follow up on SLA RCA',
            description: 'Share remediation doc',
            task_type: 'escalation',
            priority: 'urgent',
            status: 'pending',
            due_date: '2026-12-15',
            is_overdue: true,
            reminder_at: null,
            completed_at: null,
            created_at: '2026-12-10T00:00:00Z',
          },
        ],
      } as Response
    })

    render(
      <MemoryRouter>
        <TasksPage />
      </MemoryRouter>,
    )

    await waitFor(() => {
      expect(screen.getByText('Follow up on SLA RCA')).toBeInTheDocument()
    })
    expect(screen.getByText('Overdue')).toBeInTheDocument()

    const user = userEvent.setup()
    await user.click(screen.getByLabelText(/Mark Follow up on SLA RCA completed/i))
    await waitFor(() => {
      expect(fetchMock.mock.calls.some(([u, init]) => String(u).includes('/tasks/9') && init?.method === 'PATCH')).toBe(true)
    })

    await user.click(screen.getByRole('button', { name: /Calendar/i }))
    expect(screen.getByText('Sun')).toBeInTheDocument()
  })
})
