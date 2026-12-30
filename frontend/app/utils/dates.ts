const DAY_MS = 24 * 60 * 60 * 1000

// Days without a time zone, as the server keeps them: 2026-12-30.
export function toDay(date: Date) {
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60 * 1000)
  return local.toISOString().slice(0, 10)
}

export function addDays(day: string, days: number) {
  return new Date(Date.parse(day) + days * DAY_MS).toISOString().slice(0, 10)
}

export function formatDay(day: string) {
  return new Date(day).toLocaleDateString([], { day: 'numeric', month: 'short', timeZone: 'UTC' })
}

export function describeDaysLeft(endDay: string) {
  const days = Math.round((Date.parse(endDay) - Date.parse(toDay(new Date()))) / DAY_MS)
  if (days < 0) return `Ended ${countOf(-days, 'day')} ago`
  return days ? `${countOf(days, 'day')} left` : 'Last day'
}
