import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { Layout } from '../components/Layout'
import { ThemeProvider } from '../context/ThemeContext'

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    user: {
      id: 1,
      email: 'admin@clientiq.demo',
      full_name: 'Tuhin Das',
      role: 'admin',
      title: 'Head of CS',
      avatar_initials: 'TD',
      is_active: true,
      created_at: '2026-01-01T00:00:00Z',
    },
    logout: vi.fn(),
  }),
}))

describe('Theme & Layout', () => {
  it('toggles dark/light theme and collapses sidebar', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ count: 0, items: [] }),
    } as Response)

    render(
      <ThemeProvider>
        <MemoryRouter initialEntries={['/']}>
          <Routes>
            <Route element={<Layout />}>
              <Route index element={<div>Main Content</div>} />
            </Route>
          </Routes>
        </MemoryRouter>
      </ThemeProvider>,
    )

    const user = userEvent.setup()
    expect(document.documentElement.classList.contains('dark')).toBe(false)

    await user.click(screen.getByLabelText(/Switch to dark theme/i))
    expect(document.documentElement.classList.contains('dark')).toBe(true)

    await user.click(screen.getByLabelText(/Switch to light theme/i))
    expect(document.documentElement.classList.contains('dark')).toBe(false)

    await user.click(screen.getByLabelText('Collapse sidebar'))
    expect(screen.getByLabelText('Expand sidebar')).toBeInTheDocument()
  })
})
