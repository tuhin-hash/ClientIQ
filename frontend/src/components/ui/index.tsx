import React from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { X } from 'lucide-react'
import { healthColor } from '../../lib/format'

export type BadgeTone = 'emerald' | 'amber' | 'rose' | 'blue' | 'teal' | 'slate'

const TONE_MAP: Record<BadgeTone, string> = {
  emerald: 'bg-emerald-500/10 text-emerald-700 ring-emerald-500/20 dark:bg-emerald-500/15 dark:text-emerald-300 dark:ring-emerald-400/25',
  amber: 'bg-amber-500/10 text-amber-700 ring-amber-500/20 dark:bg-amber-500/15 dark:text-amber-300 dark:ring-amber-400/25',
  rose: 'bg-rose-500/10 text-rose-700 ring-rose-500/20 dark:bg-rose-500/15 dark:text-rose-300 dark:ring-rose-400/25',
  blue: 'bg-blue-500/10 text-blue-700 ring-blue-500/20 dark:bg-blue-500/15 dark:text-blue-300 dark:ring-blue-400/25',
  teal: 'bg-teal-500/10 text-teal-700 ring-teal-500/20 dark:bg-teal-500/15 dark:text-teal-300 dark:ring-teal-400/25',
  slate: 'bg-slate-500/10 text-slate-700 ring-slate-500/20 dark:bg-slate-500/20 dark:text-slate-300 dark:ring-slate-400/20',
}

export function Badge({
  children,
  tone = 'slate',
  className = '',
}: {
  children: React.ReactNode
  tone?: BadgeTone
  className?: string
}) {
  return (
    <span
      className={`inline-flex items-center gap-1 whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ring-inset ${TONE_MAP[tone]} ${className}`}
    >
      {children}
    </span>
  )
}

export function Card({
  children,
  className = '',
}: {
  children: React.ReactNode
  className?: string
}) {
  return <div className={`ciq-card ${className}`}>{children}</div>
}

export function StatCard({
  label,
  value,
  subtext,
  icon: Icon,
  accent = 'teal',
  delta,
}: {
  label: string
  value: string | number
  subtext?: string
  icon: React.ElementType
  accent?: 'teal' | 'emerald' | 'blue' | 'amber' | 'rose'
  delta?: string
}) {
  const accentMap = {
    teal: 'bg-teal-500/10 text-teal-600 dark:bg-teal-400/15 dark:text-teal-300',
    emerald: 'bg-emerald-500/10 text-emerald-600 dark:bg-emerald-400/15 dark:text-emerald-300',
    blue: 'bg-blue-500/10 text-blue-600 dark:bg-blue-400/15 dark:text-blue-300',
    amber: 'bg-amber-500/10 text-amber-600 dark:bg-amber-400/15 dark:text-amber-300',
    rose: 'bg-rose-500/10 text-rose-600 dark:bg-rose-400/15 dark:text-rose-300',
  }
  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.28 }}
      className="ciq-card group p-5 hover:border-teal-500/40 dark:hover:border-teal-400/30"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
            {label}
          </p>
          <p className="mt-2 tabular-nums text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            {value}
          </p>
        </div>
        <div className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${accentMap[accent]}`}>
          <Icon className="h-5 w-5" />
        </div>
      </div>
      {(subtext || delta) && (
        <div className="mt-3 flex items-center justify-between gap-2 text-xs text-slate-500 dark:text-slate-400">
          <span className="truncate">{subtext}</span>
          {delta && (
            <span className="shrink-0 font-semibold text-teal-600 dark:text-teal-400">{delta}</span>
          )}
        </div>
      )}
    </motion.div>
  )
}

export function HealthRing({
  score,
  size = 56,
  stroke = 5,
}: {
  score: number | null | undefined
  size?: number
  stroke?: number
}) {
  const safeScore = score ?? 0
  const r = (size - stroke) / 2
  const circ = 2 * Math.PI * r
  const offset = circ - (Math.min(100, Math.max(0, safeScore)) / 100) * circ
  const color = healthColor(score)

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke="currentColor"
          className="text-warm-200 dark:text-charcoal-700"
          strokeWidth={stroke}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeDasharray={circ}
          strokeDashoffset={offset}
          strokeLinecap="round"
        />
      </svg>
      <span className="absolute tabular-nums text-xs font-bold text-slate-900 dark:text-white">
        {score != null ? Math.round(score) : '—'}
      </span>
    </div>
  )
}

export function Modal({
  open,
  onClose,
  title,
  subtitle,
  children,
  maxWidth = 'max-w-2xl',
}: {
  open: boolean
  onClose: () => void
  title: string
  subtitle?: string
  children: React.ReactNode
  maxWidth?: string
}) {
  return (
    <AnimatePresence>
      {open && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="absolute inset-0 bg-slate-950/60 backdrop-blur-sm"
          />
          <motion.div
            initial={{ opacity: 0, scale: 0.96, y: 8 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.96, y: 8 }}
            transition={{ duration: 0.2 }}
            role="dialog"
            aria-modal="true"
            aria-label={title}
            className={`relative z-10 max-h-[90vh] w-full overflow-y-auto rounded-2xl border border-warm-200 bg-white p-6 shadow-2xl dark:border-charcoal-700 dark:bg-charcoal-800 ${maxWidth}`}
          >
            <div className="mb-5 flex items-start justify-between gap-4">
              <div>
                <h2 className="text-lg font-bold tracking-tight text-slate-900 dark:text-white">{title}</h2>
                {subtitle && <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">{subtitle}</p>}
              </div>
              <button
                type="button"
                onClick={onClose}
                aria-label="Close modal"
                className="rounded-lg p-1.5 text-slate-400 transition hover:bg-warm-100 hover:text-slate-700 dark:hover:bg-charcoal-700 dark:hover:text-slate-200"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            {children}
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  )
}

export function PageHeader({
  title,
  description,
  actions,
}: {
  title: string
  description?: string
  actions?: React.ReactNode
}) {
  return (
    <div className="mb-6 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white sm:text-[26px]">
          {title}
        </h1>
        {description && (
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">{description}</p>
        )}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2.5">{actions}</div>}
    </div>
  )
}

export function LoadingState({ label = 'Loading intelligence...' }: { label?: string }) {
  return (
    <div className="flex min-h-[260px] flex-col items-center justify-center gap-3 text-slate-500 dark:text-slate-400">
      <div className="h-8 w-8 animate-spin rounded-full border-[3px] border-teal-500/20 border-t-teal-500" />
      <p className="text-sm font-medium">{label}</p>
    </div>
  )
}

export function EmptyState({
  title,
  description,
  icon: Icon,
  action,
}: {
  title: string
  description: string
  icon: React.ElementType
  action?: React.ReactNode
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-warm-300 px-6 py-12 text-center dark:border-charcoal-600">
      <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-teal-500/10 text-teal-600 dark:text-teal-400">
        <Icon className="h-6 w-6" />
      </div>
      <h3 className="text-sm font-semibold text-slate-900 dark:text-white">{title}</h3>
      <p className="mt-1 max-w-md text-xs text-slate-500 dark:text-slate-400">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  )
}

export function Toast({
  message,
  tone = 'emerald',
  onClose,
}: {
  message: string | null
  tone?: 'emerald' | 'rose' | 'blue'
  onClose: () => void
}) {
  const colors = {
    emerald: 'border-emerald-500/30 bg-emerald-600 text-white',
    rose: 'border-rose-500/30 bg-rose-600 text-white',
    blue: 'border-blue-500/30 bg-blue-600 text-white',
  }
  return (
    <AnimatePresence>
      {message && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: 12 }}
          className={`fixed bottom-5 right-5 z-50 flex items-center gap-3 rounded-xl border px-4 py-3 text-sm font-medium shadow-xl ${colors[tone]}`}
        >
          <span>{message}</span>
          <button type="button" onClick={onClose} className="opacity-80 hover:opacity-100" aria-label="Dismiss toast">
            <X className="h-4 w-4" />
          </button>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
