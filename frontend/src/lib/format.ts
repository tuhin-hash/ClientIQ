export function formatCurrency(val: number | string | null | undefined, compact = false): string {
  const num = Number(val ?? 0)
  if (Number.isNaN(num)) return '$0'
  if (compact) {
    if (Math.abs(num) >= 1_000_000) return `$${(num / 1_000_000).toFixed(2)}M`
    if (Math.abs(num) >= 1_000) return `$${(num / 1_000).toFixed(1)}K`
  }
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
  }).format(num)
}

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return '—'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
}

export function formatRelativeDate(iso: string | null | undefined): string {
  if (!iso) return 'Never'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  const diffDays = Math.floor((Date.now() - d.getTime()) / 86_400_000)
  if (diffDays <= 0) return 'Today'
  if (diffDays === 1) return 'Yesterday'
  if (diffDays < 30) return `${diffDays}d ago`
  return formatDate(iso)
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export function healthColor(score: number | null | undefined): string {
  if (score == null) return '#94A3B8'
  if (score >= 80) return '#10B981'
  if (score >= 60) return '#F59E0B'
  return '#EF4444'
}

export function healthBadgeTone(category: string | null | undefined): 'emerald' | 'amber' | 'rose' | 'slate' {
  if (category === 'Healthy') return 'emerald'
  if (category === 'Needs Attention') return 'amber'
  if (category === 'At Risk') return 'rose'
  return 'slate'
}

export function riskBadgeTone(tier: string | null | undefined): 'emerald' | 'amber' | 'rose' | 'slate' {
  if (tier === 'Low') return 'emerald'
  if (tier === 'Medium') return 'amber'
  if (tier === 'High') return 'rose'
  return 'slate'
}

export function statusBadgeTone(status: string | null | undefined): 'emerald' | 'amber' | 'rose' | 'blue' | 'slate' {
  switch (status) {
    case 'active':
    case 'completed':
    case 'resolved':
    case 'paid':
    case 'positive':
      return 'emerald'
    case 'onboarding':
    case 'in_progress':
    case 'info':
      return 'blue'
    case 'needs_attention':
    case 'delayed_15':
    case 'delayed_30':
    case 'pending':
    case 'neutral':
    case 'medium':
      return 'amber'
    case 'at_risk':
    case 'churned':
    case 'overdue_60':
    case 'overdue':
    case 'negative':
    case 'critical':
    case 'urgent':
      return 'rose'
    default:
      return 'slate'
  }
}

export function humanize(text: string | null | undefined): string {
  if (!text) return '—'
  return text.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())
}
