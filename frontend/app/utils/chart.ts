import type { Burndown, CardCycle, SprintVelocity } from '~/types/api'

// Round values from 0 up to at least max, about four of them.
export function niceTicks(max: number) {
  const rough = Math.max(max, 1) / 4
  const power = 10 ** Math.floor(Math.log10(rough))
  const step = Math.max(1, [1, 2, 5, 10].map(factor => factor * power).find(value => value >= rough)!)
  const count = Math.ceil(Math.max(max, 1) / step)
  return Array.from({ length: count + 1 }, (_, index) => index * step)
}

// The value that this share of all values does not exceed.
export function percentile(values: number[], share: number) {
  const sorted = [...values].sort((a, b) => a - b)
  return sorted[Math.max(0, Math.ceil(sorted.length * share) - 1)] ?? 0
}

// How much a sprint gets done on average.
export function averageCompleted(sprints: SprintVelocity[], unit: 'points' | 'cards') {
  const total = sprints.reduce((sum, { at_end }) => sum + (unit === 'points' ? at_end.done_points : at_end.done_cards), 0)
  return Math.round(total / sprints.length * 10) / 10
}

export function cycleDays({ started_at, completed_at }: CardCycle) {
  return (Date.parse(completed_at) - Date.parse(started_at)) / (24 * 60 * 60 * 1000)
}

export function formatDays(days: number) {
  return days < 1 ? t('chart.hours', { value: Math.max(1, Math.round(days * 24)) }) : t('chart.days', { value: Math.round(days * 10) / 10 })
}

// By how much more is left than an even pace to the planned end leaves; null when there is no such pace.
export function behindPace({ points, ends_at }: Burndown, unit: 'points' | 'cards', now: number) {
  const left = (point: Burndown['points'][number]) => unit === 'points' ? point.points - point.done_points : point.cards - point.done_cards
  const start = Date.parse(points[0]!.moment)
  const end = ends_at ? Date.parse(ends_at) : 0
  if (end <= now || end <= start) return null
  return Math.round(left(points.at(-1)!) - left(points[0]!) * (1 - Math.max(0, now - start) / (end - start)))
}
