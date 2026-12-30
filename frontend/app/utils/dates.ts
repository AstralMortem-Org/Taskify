const DAY_MS = 24 * 60 * 60 * 1000

// Days without a time zone, as the server keeps them: 2026-12-30.
export function toDay(date: Date) {
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60 * 1000)
  return local.toISOString().slice(0, 10)
}

export function addDays(day: string, days: number) {
  return new Date(Date.parse(day) + days * DAY_MS).toISOString().slice(0, 10)
}

export function formatDay(day: string, options?: Intl.DateTimeFormatOptions) {
  return new Date(day).toLocaleDateString(dateLocale(), { day: 'numeric', month: 'short', timeZone: 'UTC', ...options })
}

export function describeDaysLeft(endDay: string) {
  const days = Math.round((Date.parse(endDay) - Date.parse(toDay(new Date()))) / DAY_MS)
  if (days < 0) return t('sprint.ended', {}, -days)
  return days ? t('sprint.left', {}, days) : t('sprint.lastDay')
}

export function formatMinutes(minutes: number) {
  const hours = Math.floor(minutes / 60)
  const rest = minutes % 60
  return [hours && t('time.h', { count: hours }), (rest || !hours) && t('time.m', { count: rest })].filter(Boolean).join(' ')
}

// 7:30
export function formatHours(minutes: number) {
  return `${Math.floor(minutes / 60)}:${String(minutes % 60).padStart(2, '0')}`
}

// 1:05:09
export function formatClock(seconds: number) {
  const pad = (value: number) => String(value).padStart(2, '0')
  return `${Math.floor(seconds / 3600)}:${pad(Math.floor(seconds / 60) % 60)}:${pad(seconds % 60)}`
}
