import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { LoginPage } from '../pages/LoginPage'

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    user: null,
    loading: false,
    login: vi.fn().mockRejectedValue(new Error('Invalid email or password.')),
    register: vi.fn(),
    logout: vi.fn(),
  }),
}))

describe('LoginPage form validation', () => {
  it('shows validation error on short password during registration and surfaces API errors', async () => {
    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>,
    )

    const user = userEvent.setup()
    // API error on login submit
    await user.click(screen.getByRole('button', { name: /Sign In/i }))
    await waitFor(() => {
      expect(screen.getByText('Invalid email or password.')).toBeInTheDocument()
    })

    // Switch to Register and test client-side password length validation
    await user.click(screen.getByRole('button', { name: /Register/i }))
    await user.type(screen.getByLabelText('Full Name'), 'Riya Verma')
    await user.clear(screen.getByLabelText('Password'))
    await user.type(screen.getByLabelText('Password'), 'short')
    await user.click(screen.getByRole('button', { name: /Create Account/i }))

    expect(screen.getByText('Password must be at least 8 characters.')).toBeInTheDocument()
  })
})
