import { locale } from './i18n'

export function percent(share: number): string {
  return `${Math.round(share * 100)}%`
}

/** Percentage points with a sign. An arrow repeats the direction, so colour is not needed to read it. */
export function points(change: number): string {
  const value = Math.round(change * 1000) / 10
  const text = Math.abs(value).toLocaleString(locale.value, { minimumFractionDigits: 1, maximumFractionDigits: 1 })
  if (value === 0) return text
  return value > 0 ? `↑ +${text}` : `↓ −${text}`
}

export function thousands(usd: number): string {
  return `$${Math.round(usd / 1000)}k`
}

export function day(date: string, year = false): string {
  const options: Intl.DateTimeFormatOptions = { day: 'numeric', month: 'short', ...(year && { year: 'numeric' }) }
  return new Date(`${date}T00:00:00`).toLocaleDateString(locale.value, options)
}

export function dateTime(date: string): string {
  return new Date(date).toLocaleString(locale.value, { dateStyle: 'medium', timeStyle: 'short' })
}
