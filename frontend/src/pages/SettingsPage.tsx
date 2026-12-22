import React, { useEffect, useState } from 'react'
import { BrainCircuit, Database, ShieldCheck, Users } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'
import { apiRequest } from '../lib/api'
import type { User } from '../types'
import { Badge, Card, PageHeader } from '../components/ui'

export function SettingsPage() {
  const { user } = useAuth()
  const { theme, setTheme } = useTheme()
  const [team, setTeam] = useState<User[]>([])
  const [ollama, setOllama] = useState<any>(null)

  useEffect(() => {
    apiRequest<User[]>('/auth/team').then(setTeam).catch(() => {})
    apiRequest('/ai/status').then(setOllama).catch(() => {})
  }, [])

  return (
    <div className="space-y-6">
      <PageHeader title="Workspace Settings" description="Profile details, theme preferences, AI engine diagnostics, and data governance disclosures." />

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <Card className="p-5">
          <h2 className="mb-4 text-base font-bold">Your Profile &amp; Theme</h2>
          <div className="flex items-center gap-4">
            <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-teal-500 to-blue-600 text-lg font-bold text-white">
              {user?.avatar_initials}
            </div>
            <div>
              <div className="text-lg font-bold">{user?.full_name}</div>
              <div className="text-sm text-slate-500">{user?.email}</div>
              <div className="mt-1 flex gap-2">
                <Badge tone="teal">{user?.role.toUpperCase()}</Badge>
                <Badge tone="slate">{user?.title}</Badge>
              </div>
            </div>
          </div>

          <div className="mt-6 border-t border-warm-100 pt-4 dark:border-charcoal-700">
            <div className="ciq-label">Interface Appearance</div>
            <div className="mt-2 grid grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => setTheme('light')}
                className={`rounded-xl border px-4 py-3 text-left text-xs font-semibold ${theme === 'light' ? 'border-teal-500 bg-teal-500/10 text-teal-700' : 'border-warm-200 dark:border-charcoal-600'}`}
              >
                Warm White Light Theme
              </button>
              <button
                type="button"
                onClick={() => setTheme('dark')}
                className={`rounded-xl border px-4 py-3 text-left text-xs font-semibold ${theme === 'dark' ? 'border-teal-500 bg-teal-500/10 text-teal-300' : 'border-warm-200 dark:border-charcoal-600'}`}
              >
                Deep Charcoal Dark Theme
              </button>
            </div>
          </div>
        </Card>

        <Card className="p-5">
          <h2 className="mb-4 flex items-center gap-2 text-base font-bold">
            <BrainCircuit className="h-4 w-4 text-teal-500" /> AI &amp; Infrastructure Status
          </h2>
          <div className="space-y-3 text-sm">
            <div className="flex items-center justify-between rounded-xl bg-warm-50 p-3 dark:bg-charcoal-850">
              <span className="flex items-center gap-2 font-medium"><Database className="h-4 w-4 text-emerald-500" /> PostgreSQL 14</span>
              <Badge tone="emerald">Connected</Badge>
            </div>
            <div className="flex items-center justify-between rounded-xl bg-warm-50 p-3 dark:bg-charcoal-850">
              <span className="flex items-center gap-2 font-medium"><BrainCircuit className="h-4 w-4 text-blue-500" /> Local Ollama ({ollama?.model || 'llama3.2:3b'})</span>
              <Badge tone={ollama?.available ? 'emerald' : 'amber'}>
                {ollama?.available ? 'Online' : 'Offline — Deterministic Fallback'}
              </Badge>
            </div>
            <div className="rounded-xl border border-amber-500/25 bg-amber-500/[0.06] p-3 text-xs text-slate-700 dark:text-slate-300">
              <div className="flex items-center gap-1.5 font-bold text-amber-700 dark:text-amber-300">
                <ShieldCheck className="h-3.5 w-3.5" /> Synthetic Demonstration Data Notice
              </div>
              <p className="mt-1">
                All companies, contacts, revenue figures, support tickets, and survey responses stored in ClientIQ are realistically synthesized demonstration records intended for portfolio evaluation.
              </p>
            </div>
          </div>
        </Card>
      </div>

      <Card className="overflow-hidden">
        <div className="flex items-center gap-2 border-b border-warm-200 px-5 py-4 dark:border-charcoal-700">
          <Users className="h-4 w-4 text-teal-500" />
          <h2 className="text-base font-bold">Customer Success Team Directory</h2>
        </div>
        <div className="grid grid-cols-1 gap-3 p-5 sm:grid-cols-2 lg:grid-cols-3">
          {team.map((m) => (
            <div key={m.id} className="flex items-center gap-3 rounded-xl border border-warm-100 p-3 dark:border-charcoal-700">
              <div className="flex h-10 w-10 items-center justify-center rounded-full bg-teal-600/15 text-xs font-bold text-teal-700 dark:text-teal-300">
                {m.avatar_initials}
              </div>
              <div className="min-w-0">
                <div className="truncate text-sm font-semibold">{m.full_name}</div>
                <div className="truncate text-xs text-slate-500">{m.title} · <span className="uppercase">{m.role}</span></div>
              </div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  )
}
