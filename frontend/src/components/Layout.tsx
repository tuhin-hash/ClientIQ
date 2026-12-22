import React, { useEffect, useRef, useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { AnimatePresence, motion } from 'framer-motion'
import {
  Activity,
  AlertTriangle,
  Bell,
  Building2,
  CalendarCheck2,
  ChevronLeft,
  ChevronRight,
  FileBarChart2,
  HeartPulse,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquareHeart,
  Moon,
  Settings,
  Sparkles,
  Sun,
  TrendingDown,
  X,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'
import { apiRequest } from '../lib/api'
import type { NotificationItem } from '../types'

const NAV_ITEMS = [
  { to: '/', label: 'Executive Dashboard', icon: LayoutDashboard, end: true },
  { to: '/clients', label: 'Clients', icon: Building2 },
  { to: '/health', label: 'Health Scoring', icon: HeartPulse },
  { to: '/churn', label: 'Churn Prediction', icon: TrendingDown },
  { to: '/activities', label: 'Interactions', icon: Activity },
  { to: '/feedback', label: 'CSAT & Feedback', icon: MessageSquareHeart },
  { to: '/ai-assistant', label: 'AI Assistant', icon: Sparkles },
  { to: '/tasks', label: 'Tasks & Follow-ups', icon: CalendarCheck2 },
  { to: '/reports', label: 'Reports & Exports', icon: FileBarChart2 },
  { to: '/settings', label: 'Settings', icon: Settings },
]

export function Layout() {
  const { user, logout } = useAuth()
  const { theme, toggleTheme } = useTheme()
  const navigate = useNavigate()
  const location = useLocation()

  const [collapsed, setCollapsed] = useState(false)
  const [mobileOpen, setMobileOpen] = useState(false)
  const [notifOpen, setNotifOpen] = useState(false)
  const [notifications, setNotifications] = useState<NotificationItem[]>([])
  const notifRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    setMobileOpen(false)
  }, [location.pathname])

  useEffect(() => {
    let active = true
    apiRequest<{ count: number; items: NotificationItem[] }>('/notifications')
      .then((res) => {
        if (active) setNotifications(res.items || [])
      })
      .catch(() => {})
    return () => {
      active = false
    }
  }, [location.pathname])

  useEffect(() => {
    const handleClick = (e: MouseEvent) => {
      if (notifRef.current && !notifRef.current.contains(e.target as Node)) {
        setNotifOpen(false)
      }
    }
    document.addEventListener('mousedown', handleClick)
    return () => document.removeEventListener('mousedown', handleClick)
  }, [])

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const sidebarContent = (isMobile = false) => (
    <div className="flex h-full flex-col bg-charcoal-850 text-slate-300 dark:bg-charcoal-950">
      {/* Brand */}
      <div className="flex h-16 items-center justify-between border-b border-white/10 px-4">
        <div className="flex items-center gap-3 overflow-hidden">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-teal-400 via-teal-500 to-emerald-600 text-white shadow-glow">
            <Sparkles className="h-5 w-5" />
          </div>
          {(!collapsed || isMobile) && (
            <div className="min-w-0">
              <div className="truncate text-base font-extrabold tracking-tight text-white">
                Client<span className="text-teal-400">IQ</span>
              </div>
              <div className="truncate text-[10px] font-medium uppercase tracking-widest text-slate-400">
                Success Intelligence
              </div>
            </div>
          )}
        </div>
        {isMobile ? (
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-white/10 hover:text-white"
            aria-label="Close navigation"
          >
            <X className="h-5 w-5" />
          </button>
        ) : (
          <button
            type="button"
            onClick={() => setCollapsed((c) => !c)}
            className="hidden rounded-lg p-1.5 text-slate-400 transition hover:bg-white/10 hover:text-white lg:inline-flex"
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        )}
      </div>

      {/* Nav Links */}
      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4" aria-label="Primary navigation">
        {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            className={({ isActive }) =>
              `group relative flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                isActive
                  ? 'bg-gradient-to-r from-teal-500/20 to-emerald-500/10 text-teal-300 ring-1 ring-inset ring-teal-500/30'
                  : 'text-slate-400 hover:bg-white/5 hover:text-white'
              }`
            }
            title={collapsed && !isMobile ? label : undefined}
          >
            <Icon className="h-[18px] w-[18px] shrink-0" />
            {(!collapsed || isMobile) && <span className="truncate">{label}</span>}
          </NavLink>
        ))}
      </nav>

      {/* User Footer */}
      <div className="border-t border-white/10 p-3">
        <div className={`flex items-center gap-3 rounded-xl bg-white/[0.04] p-2.5 ${collapsed && !isMobile ? 'justify-center' : ''}`}>
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-teal-600 to-blue-600 text-xs font-bold text-white">
            {user?.avatar_initials || 'CS'}
          </div>
          {(!collapsed || isMobile) && (
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-semibold text-white">{user?.full_name}</p>
              <p className="truncate text-[11px] capitalize text-slate-400">
                {user?.role} · {user?.title}
              </p>
            </div>
          )}
          {(!collapsed || isMobile) && (
            <button
              type="button"
              onClick={handleLogout}
              title="Sign out"
              aria-label="Sign out"
              className="rounded-lg p-1.5 text-slate-400 transition hover:bg-rose-500/20 hover:text-rose-300"
            >
              <LogOut className="h-4 w-4" />
            </button>
          )}
        </div>
      </div>
    </div>
  )

  return (
    <div className="flex min-h-screen bg-warm-50 text-slate-900 dark:bg-charcoal-900 dark:text-slate-100">
      {/* Desktop Sidebar */}
      <aside
        className={`hidden shrink-0 border-r border-white/5 transition-all duration-200 lg:block ${
          collapsed ? 'w-[76px]' : 'w-[260px]'
        }`}
      >
        <div className="sticky top-0 h-screen">{sidebarContent(false)}</div>
      </aside>

      {/* Mobile Drawer */}
      <AnimatePresence>
        {mobileOpen && (
          <div className="fixed inset-0 z-50 lg:hidden">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setMobileOpen(false)}
              className="absolute inset-0 bg-slate-950/60 backdrop-blur-sm"
            />
            <motion.aside
              initial={{ x: -280 }}
              animate={{ x: 0 }}
              exit={{ x: -280 }}
              transition={{ type: 'spring', damping: 28, stiffness: 300 }}
              className="relative z-10 h-full w-[268px] shadow-2xl"
            >
              {sidebarContent(true)}
            </motion.aside>
          </div>
        )}
      </AnimatePresence>

      {/* Main Column */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Topbar */}
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-warm-200 bg-white/85 px-4 backdrop-blur-md dark:border-charcoal-700 dark:bg-charcoal-850/85 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label="Open menu"
              className="rounded-xl p-2 text-slate-600 hover:bg-warm-100 dark:text-slate-300 dark:hover:bg-charcoal-700 lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="hidden items-center gap-2 rounded-full border border-teal-500/20 bg-teal-500/5 px-3 py-1 text-xs font-medium text-teal-700 dark:border-teal-400/20 dark:bg-teal-400/10 dark:text-teal-300 sm:inline-flex">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
              PostgreSQL 14 Live · Synthetic Demonstration Data
            </div>
          </div>

          <div className="flex items-center gap-2">
            {/* Theme Toggle */}
            <button
              type="button"
              onClick={toggleTheme}
              aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}
              className="inline-flex h-9 w-9 items-center justify-center rounded-xl border border-warm-200 bg-white text-slate-600 transition hover:bg-warm-100 hover:text-slate-900 dark:border-charcoal-600 dark:bg-charcoal-800 dark:text-slate-300 dark:hover:bg-charcoal-700"
            >
              {theme === 'dark' ? <Sun className="h-4 w-4 text-amber-400" /> : <Moon className="h-4 w-4" />}
            </button>

            {/* Notifications */}
            <div className="relative" ref={notifRef}>
              <button
                type="button"
                onClick={() => setNotifOpen((o) => !o)}
                aria-label="Notifications"
                className="relative inline-flex h-9 w-9 items-center justify-center rounded-xl border border-warm-200 bg-white text-slate-600 transition hover:bg-warm-100 dark:border-charcoal-600 dark:bg-charcoal-800 dark:text-slate-300 dark:hover:bg-charcoal-700"
              >
                <Bell className="h-4 w-4" />
                {notifications.length > 0 && (
                  <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-rose-500 px-1 text-[10px] font-bold text-white">
                    {notifications.length > 9 ? '9+' : notifications.length}
                  </span>
                )}
              </button>

              <AnimatePresence>
                {notifOpen && (
                  <motion.div
                    initial={{ opacity: 0, y: 8, scale: 0.97 }}
                    animate={{ opacity: 1, y: 0, scale: 1 }}
                    exit={{ opacity: 0, y: 8, scale: 0.97 }}
                    className="absolute right-0 mt-2 w-80 overflow-hidden rounded-2xl border border-warm-200 bg-white shadow-2xl dark:border-charcoal-700 dark:bg-charcoal-800 sm:w-96"
                  >
                    <div className="flex items-center justify-between border-b border-warm-200 px-4 py-3 dark:border-charcoal-700">
                      <span className="text-sm font-semibold text-slate-900 dark:text-white">
                        Portfolio Alerts
                      </span>
                      <span className="rounded-full bg-rose-500/10 px-2 py-0.5 text-[11px] font-semibold text-rose-600 dark:text-rose-400">
                        {notifications.length} active
                      </span>
                    </div>
                    <div className="max-h-80 divide-y divide-warm-100 overflow-y-auto dark:divide-charcoal-700/70">
                      {notifications.length === 0 ? (
                        <p className="p-4 text-center text-xs text-slate-500">All clear — no active alerts.</p>
                      ) : (
                        notifications.map((n) => (
                          <button
                            key={n.id}
                            type="button"
                            onClick={() => {
                              setNotifOpen(false)
                              navigate(n.link)
                            }}
                            className="flex w-full items-start gap-3 px-4 py-3 text-left transition hover:bg-warm-50 dark:hover:bg-charcoal-700/50"
                          >
                            <AlertTriangle
                              className={`mt-0.5 h-4 w-4 shrink-0 ${
                                n.severity === 'critical'
                                  ? 'text-rose-500'
                                  : n.severity === 'warning'
                                    ? 'text-amber-500'
                                    : 'text-blue-500'
                              }`}
                            />
                            <div className="min-w-0">
                              <div className="text-[10px] font-semibold uppercase tracking-wide text-slate-400">
                                {n.category}
                              </div>
                              <p className="truncate text-xs font-semibold text-slate-900 dark:text-white">
                                {n.title}
                              </p>
                              <p className="truncate text-xs text-slate-500 dark:text-slate-400">
                                {n.subtitle}
                              </p>
                            </div>
                          </button>
                        ))
                      )}
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          </div>
        </header>

        {/* Page Body */}
        <main className="mx-auto w-full max-w-[1480px] flex-1 px-4 py-6 sm:px-6 lg:px-8">
          <Outlet />
        </main>

        {/* Subtle Disclosure Footer */}
        <footer className="border-t border-warm-200 px-6 py-3 text-center text-[11px] text-slate-500 dark:border-charcoal-700/80 dark:text-slate-400">
          ClientIQ v1.0 · Enterprise Customer Success Intelligence Platform · Metrics computed live from PostgreSQL 14 synthetic demonstration data.
        </footer>
      </div>
    </div>
  )
}
