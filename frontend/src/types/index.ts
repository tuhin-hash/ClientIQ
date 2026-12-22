export interface User {
  id: number
  email: string
  full_name: string
  role: 'admin' | 'manager' | 'csm' | 'analyst' | string
  title: string
  avatar_initials: string
  is_active: boolean
  created_at: string
}

export interface ClientListItem {
  id: number
  code: string
  company_name: string
  industry: string
  segment: 'Enterprise' | 'Mid-Market' | 'Growth' | 'SMB' | string
  ml_cluster_id: number | null
  ml_cluster_label: string | null
  status: string
  country: string
  annual_contract_value: string | number
  monthly_recurring_revenue: string | number
  payment_status: string
  onboarding_date: string
  renewal_date: string
  owner_id: number | null
  owner_name: string | null
  health_score: number | null
  health_category: string | null
  churn_probability: number | null
  churn_risk_tier: string | null
  open_tickets: number
  avg_csat: number | null
  last_activity_at: string | null
}

export interface ClientListResponse {
  items: ClientListItem[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export interface ContributingFactor {
  key: string
  label: string
  score: number
  weight: number
  weighted_points: number
  impact: 'positive' | 'neutral' | 'negative' | string
  detail: string
}

export interface HealthScore {
  id: number
  client_id: number
  overall_score: number
  category: string
  engagement_factor: number
  activity_factor: number
  support_factor: number
  satisfaction_factor: number
  payment_factor: number
  renewal_factor: number
  interaction_factor: number
  factor_weights_json: Record<string, number>
  contributing_factors_json: ContributingFactor[]
  risk_indicators_json: string[]
  recommended_actions_json: string[]
  score_date: string
  is_current: boolean
}

export interface ChurnTopFactor {
  feature: string
  label: string
  value: number
  median: number
  importance: number
  direction: string
  score_impact: number
}

export interface ChurnPrediction {
  id: number
  client_id: number
  model_version: string
  model_name: string
  churn_probability: number
  risk_tier: string
  predicted_churn: boolean
  top_factors_json: ChurnTopFactor[]
  feature_snapshot_json: Record<string, number | null>
  evaluation_metrics_json: Record<string, number>
  predicted_at: string
  is_current: boolean
}

export interface Contact {
  id: number
  client_id: number
  full_name: string
  email: string
  phone: string | null
  job_title: string
  is_primary: boolean
  is_champion: boolean
  created_at: string
}

export interface Contract {
  id: number
  client_id: number
  contract_number: string
  plan_tier: string
  billing_cycle: string
  start_date: string
  end_date: string
  renewal_date: string
  contract_value: string | number
  auto_renew: boolean
  status: string
  payment_terms_days: number
}

export interface RevenueRecord {
  id: number
  client_id: number
  period_month: string
  mrr_amount: string | number
  expansion_amount: string | number
  contraction_amount: string | number
  invoice_status: string
  days_late: number
  paid_at: string | null
}

export interface Activity {
  id: number
  client_id: number
  client_name: string | null
  user_id: number | null
  user_name: string | null
  activity_type: string
  subject: string
  summary: string
  outcome: string | null
  sentiment_hint: string | null
  duration_minutes: number | null
  scheduled_at: string | null
  occurred_at: string
  created_at: string
}

export interface SupportTicket {
  id: number
  client_id: number
  client_name: string | null
  assigned_to_id: number | null
  ticket_number: string
  subject: string
  description: string
  category: string
  priority: string
  status: string
  sla_breached: boolean
  resolution_hours: number | null
  opened_at: string
  resolved_at: string | null
}

export interface FeedbackEntry {
  id: number
  client_id: number
  client_name: string | null
  contact_id: number | null
  channel: string
  nps_score: number | null
  csat_score: number
  comment: string
  category: string
  sentiment_label: string
  sentiment_score: number
  sentiment_engine: string
  key_phrases_json: string[]
  submitted_at: string
}

export interface TaskItem {
  id: number
  client_id: number
  client_name: string | null
  assigned_to_id: number | null
  assigned_to_name: string | null
  title: string
  description: string | null
  task_type: string
  priority: string
  status: string
  due_date: string
  is_overdue: boolean
  reminder_at: string | null
  completed_at: string | null
  created_at: string
}

export interface ClientDetailResponse {
  client: ClientListItem
  website: string | null
  employee_count: number
  avg_weekly_logins: number
  feature_adoption_rate: number
  engagement_score: number
  churn_date: string | null
  notes: string | null
  contacts: Contact[]
  contracts: Contract[]
  current_health: HealthScore | null
  health_history: HealthScore[]
  current_churn: ChurnPrediction | null
  recent_activities: Activity[]
  open_and_recent_tickets: SupportTicket[]
  feedback_entries: FeedbackEntry[]
  tasks: TaskItem[]
  revenue_history: RevenueRecord[]
}

export interface ExecutiveDashboardData {
  kpis: {
    total_clients: number
    active_clients: number
    churned_clients: number
    paused_clients: number
    healthy_clients: number
    needs_attention_clients: number
    at_risk_clients: number
    churn_rate_pct: number
    retention_rate_pct: number
    avg_health_score: number
    total_mrr: number
    total_arr: number
    total_acv: number
    avg_csat: number
    nps_score: number
    upcoming_follow_ups: number
    overdue_tasks: number
    open_tickets: number
    renewals_next_60d: number
    revenue_at_renewal_60d: number
  }
  health_distribution: { name: string; range: string; count: number; color: string }[]
  churn_risk_distribution: { tier: string; count: number; color: string }[]
  retention_churn_trends: {
    month: string
    period: string
    active_clients: number
    churned_clients: number
    churn_rate: number
    retention_rate: number
    mrr: number
  }[]
  revenue_by_segment: {
    segment: string
    clients: number
    mrr: number
    acv: number
    avg_health: number
  }[]
  recent_activities: {
    id: number
    client_id: number
    client_name: string
    activity_type: string
    subject: string
    outcome: string | null
    sentiment_hint: string | null
    occurred_at: string
  }[]
  priority_actions: {
    client_id: number
    company_name: string
    segment: string
    mrr: number
    health_score: number
    health_category: string
    churn_probability: number
    churn_risk_tier: string
    days_to_renewal: number
    payment_status: string
    primary_reason: string
    recommended_action: string
    urgency_index: number
  }[]
  data_disclosure: string
}

export interface AIResponseItem {
  id: number
  client_id: number | null
  client_name: string | null
  action_type: string
  prompt: string | null
  response_markdown: string
  verified_facts: Record<string, any>
  suggestions: string[]
  engine_used: 'ollama' | 'deterministic_fallback' | string
  model_name: string
  is_ai_generated: boolean
  created_at: string
}

export interface ReportHistoryItem {
  id: number
  generated_by_id: number | null
  generated_by_name: string | null
  report_type: string
  title: string
  format: string
  date_from: string | null
  date_to: string | null
  filters_json: Record<string, any>
  row_count: number
  file_size_bytes: number
  status: string
  created_at: string
}

export interface NotificationItem {
  id: string
  severity: 'critical' | 'warning' | 'info' | string
  category: string
  title: string
  subtitle: string
  link: string
}
