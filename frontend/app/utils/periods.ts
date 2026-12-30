export type PeriodKind = 'week' | 'month' | 'year'

// A column of a time report: one day, or one month of a year.
export interface PeriodPart {
  key: string
  label: string
  title: string
  // How many days of it people are expected to work.
  workdays: number
}

export interface Period {
  start: string
  days: number
  title: string
  parts: PeriodPart[]
}

function monthStart(year: number, month: number) {
  return new Date(Date.UTC(year, month, 1)).toISOString().slice(0, 10)
}

function daysOf(start: string, end: string) {
  const days = []
  for (let day = start; day < end; day = addDays(day, 1)) days.push(day)
  return days
}

// shortcut: Monday to Friday, without holidays, until a workspace needs its own calendar
function isWorkday(day: string) {
  return ![0, 6].includes(new Date(day).getUTCDay())
}

// The period around a day, moved by `step` periods.
export function periodOf(kind: PeriodKind, today: string, step: number): Period {
  const [year, month] = [Number(today.slice(0, 4)), Number(today.slice(5, 7)) - 1]
  if (kind === 'year') {
    const start = monthStart(year + step, 0)
    return {
      start,
      days: daysOf(start, monthStart(year + step + 1, 0)).length,
      title: String(year + step),
      parts: Array.from({ length: 12 }, (_, index) => {
        const first = monthStart(year + step, index)
        return {
          key: first.slice(0, 7),
          label: formatDay(first, { day: undefined }),
          title: formatDay(first, { day: undefined, month: 'long', year: 'numeric' }),
          workdays: daysOf(first, monthStart(year + step, index + 1)).filter(isWorkday).length
        }
      })
    }
  }
  const monday = addDays(today, -((new Date(today).getUTCDay() + 6) % 7) + step * 7)
  const start = kind === 'week' ? monday : monthStart(year, month + step)
  const days = daysOf(start, kind === 'week' ? addDays(monday, 7) : monthStart(year, month + step + 1))
  return {
    start,
    days: days.length,
    title: kind === 'week'
      ? `${formatDay(start)} – ${formatDay(days.at(-1)!, { year: 'numeric' })}`
      : formatDay(start, { day: undefined, month: 'long', year: 'numeric' }),
    parts: days.map(day => ({
      key: day,
      label: kind === 'week' ? formatDay(day, { weekday: 'short', month: undefined }) : String(Number(day.slice(8))),
      title: formatDay(day, { weekday: 'long', month: 'long' }),
      workdays: isWorkday(day) ? 1 : 0
    }))
  }
}
