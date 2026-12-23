export interface Demand {
  jobs: number
  share: number
  /** Difference of shares between the last 28 days and the 28 days before. null: too little data. */
  change: number | null
  /** false: the change is within random variation. */
  is_clear: boolean
}

export interface Dashboard {
  mode: 'demo' | 'live'
  extractor: string
  updated_at: string
  enough_history: boolean
  totals: { loaded: number; jobs: number; with_salary: number; first_day: string; last_day: string }
  directions: (Demand & { direction: string })[]
  weeks: { week: string; direction: string; jobs: number; share: number }[]
  skills: (Demand & { skill: string })[]
  salaries: { seniority: string; jobs: number; low_usd: number; median_usd: number; high_usd: number }[]
  english: { english_level: string; jobs: number }[]
  formats: { work_format: string; jobs: number }[]
  sources: { source: string; jobs: number }[]
  issues: { issue: string; consequence: string; postings: number }[]
}
