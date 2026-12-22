import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { ArrowRight, BrainCircuit, HeartPulse, ShieldCheck, Sparkles, TrendingDown } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

export function LoginPage() {
  const { login, register } = useAuth()
  const navigate = useNavigate()
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [email, setEmail] = useState('admin@clientiq.demo')
  const [password, setPassword] = useState('ClientIQ!Admin2026')
  const [fullName, setFullName] = useState('')
  const [title, setTitle] = useState('Client Success Associate')
  const [role, setRole] = useState('csm')
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    if (!email.includes('@')) {
      setError('Please enter a valid work email address.')
      return
    }
    if (mode === 'register' && fullName.trim().length < 2) {
      setError('Please enter your full name.')
      return
    }
    if (password.length < 8 && mode === 'register') {
      setError('Password must be at least 8 characters.')
      return
    }
    setSubmitting(true)
    try {
      if (mode === 'login') {
        await login(email, password)
      } else {
        await register({ full_name: fullName, email, password, title, role })
      }
      navigate('/')
    } catch (err: any) {
      setError(err?.message || 'Authentication failed.')
    } finally {
      setSubmitting(false)
    }
  }

  const quickFill = (demoEmail: string, demoPw: string) => {
    setMode('login')
    setEmail(demoEmail)
    setPassword(demoPw)
    setError(null)
  }

  return (
    <div className="grid min-h-screen lg:grid-cols-12">
      {/* Left Executive Showcase */}
      <div className="hero-gradient relative hidden flex-col justify-between overflow-hidden p-12 text-white lg:col-span-7 lg:flex">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-teal-400 to-emerald-600 shadow-glow">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <div className="text-xl font-extrabold tracking-tight">
              Client<span className="text-teal-400">IQ</span>
            </div>
            <div className="text-[11px] uppercase tracking-widest text-slate-400">
              Customer Success Intelligence
            </div>
          </div>
        </div>

        <motion.div
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.45 }}
          className="max-w-xl"
        >
          <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-teal-400/30 bg-teal-400/10 px-3 py-1 text-xs font-medium text-teal-300">
            <ShieldCheck className="h-3.5 w-3.5" /> Enterprise Portfolio Intelligence · Synthetic Demo Data
          </div>
          <h1 className="text-4xl font-bold leading-tight tracking-tight text-white">
            Turn client signals into proactive retention &amp; revenue growth.
          </h1>
          <p className="mt-4 text-base leading-relaxed text-slate-300">
            ClientIQ unifies explainable health scoring, leak-free Scikit-learn churn prediction, NLP sentiment analysis, and grounded AI briefings on a live PostgreSQL 14 backbone.
          </p>

          <div className="mt-10 grid grid-cols-1 gap-4 sm:grid-cols-3">
            {[
              { icon: HeartPulse, title: 'Explainable Health', desc: '7 weighted factors mapped 0–100 with attribution.' },
              { icon: TrendingDown, title: 'ML Churn Risk', desc: 'Random Forest & K-Means with CV evaluation.' },
              { icon: BrainCircuit, title: 'Grounded AI Briefs', desc: 'Ollama llama3.2:3b with deterministic fallback.' },
            ].map(({ icon: Icon, title: t, desc }) => (
              <div key={t} className="rounded-2xl border border-white/10 bg-white/[0.04] p-4 backdrop-blur">
                <Icon className="h-5 w-5 text-teal-400" />
                <div className="mt-3 text-sm font-semibold text-white">{t}</div>
                <div className="mt-1 text-xs text-slate-400">{desc}</div>
              </div>
            ))}
          </div>
        </motion.div>

        <div className="text-xs text-slate-400">
          Built for Customer Success Associates &amp; Revenue Leaders · Powered by FastAPI, React, TypeScript &amp; PostgreSQL 14
        </div>
      </div>

      {/* Right Auth Panel */}
      <div className="flex items-center justify-center bg-warm-50 p-6 dark:bg-charcoal-900 sm:p-10 lg:col-span-5">
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          className="w-full max-w-md"
        >
          <div className="mb-8 flex items-center gap-3 lg:hidden">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-teal-500 to-emerald-600 text-white">
              <Sparkles className="h-5 w-5" />
            </div>
            <span className="text-xl font-extrabold tracking-tight text-slate-900 dark:text-white">
              Client<span className="text-teal-600">IQ</span>
            </span>
          </div>

          <h2 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            {mode === 'login' ? 'Sign in to workspace' : 'Create your CSM account'}
          </h2>
          <p className="mt-1.5 text-sm text-slate-500 dark:text-slate-400">
            {mode === 'login'
              ? 'Access live portfolio health, churn alerts, and AI briefs.'
              : 'Join ClientIQ to manage client relationships and retention workflows.'}
          </p>

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            {mode === 'register' && (
              <>
                <div>
                  <label className="ciq-label" htmlFor="full-name">Full Name</label>
                  <input
                    id="full-name"
                    className="ciq-input"
                    placeholder="Priya Nair"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    required
                  />
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="ciq-label" htmlFor="job-title">Title</label>
                    <input
                      id="job-title"
                      className="ciq-input"
                      value={title}
                      onChange={(e) => setTitle(e.target.value)}
                    />
                  </div>
                  <div>
                    <label className="ciq-label" htmlFor="role">Role</label>
                    <select id="role" className="ciq-input" value={role} onChange={(e) => setRole(e.target.value)}>
                      <option value="csm">CSM</option>
                      <option value="analyst">Analyst</option>
                    </select>
                  </div>
                </div>
              </>
            )}

            <div>
              <label className="ciq-label" htmlFor="email">Work Email</label>
              <input
                id="email"
                type="email"
                className="ciq-input"
                placeholder="name@company.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>

            <div>
              <label className="ciq-label" htmlFor="password">Password</label>
              <input
                id="password"
                type="password"
                className="ciq-input"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>

            {error && (
              <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-3.5 py-2.5 text-xs font-medium text-rose-700 dark:text-rose-300">
                {error}
              </div>
            )}

            <button type="submit" disabled={submitting} className="ciq-btn-primary w-full py-3">
              <span>{submitting ? 'Authenticating...' : mode === 'login' ? 'Sign In' : 'Create Account'}</span>
              <ArrowRight className="h-4 w-4" />
            </button>
          </form>

          <div className="mt-5 text-center text-xs text-slate-500 dark:text-slate-400">
            {mode === 'login' ? (
              <>
                Need an account?{' '}
                <button type="button" onClick={() => setMode('register')} className="font-semibold text-teal-600 hover:underline dark:text-teal-400">
                  Register
                </button>
              </>
            ) : (
              <>
                Already registered?{' '}
                <button type="button" onClick={() => setMode('login')} className="font-semibold text-teal-600 hover:underline dark:text-teal-400">
                  Sign in
                </button>
              </>
            )}
          </div>

          {/* Demo Accounts Quick Fill */}
          <div className="mt-8 rounded-2xl border border-warm-200 bg-white p-4 dark:border-charcoal-700 dark:bg-charcoal-800">
            <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-400">
              Quick Demo Credentials
            </p>
            <div className="mt-2.5 grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => quickFill('admin@clientiq.demo', 'ClientIQ!Admin2026')}
                className="rounded-xl border border-warm-200 bg-warm-50 px-3 py-2 text-left transition hover:border-teal-500/40 dark:border-charcoal-600 dark:bg-charcoal-850"
              >
                <div className="text-xs font-semibold text-slate-900 dark:text-white">Admin / Head CS</div>
                <div className="truncate text-[10px] text-slate-500">admin@clientiq.demo</div>
              </button>
              <button
                type="button"
                onClick={() => quickFill('csm@clientiq.demo', 'ClientIQ!Csm2026')}
                className="rounded-xl border border-warm-200 bg-warm-50 px-3 py-2 text-left transition hover:border-teal-500/40 dark:border-charcoal-600 dark:bg-charcoal-850"
              >
                <div className="text-xs font-semibold text-slate-900 dark:text-white">CS Associate</div>
                <div className="truncate text-[10px] text-slate-500">csm@clientiq.demo</div>
              </button>
            </div>
          </div>
        </motion.div>
      </div>
    </div>
  )
}
