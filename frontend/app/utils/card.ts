import type { CardComment, CardPriority, CardType, FoundCard, Label, Person } from '~/types/api'

export const cardTypes: Record<CardType, { label: string, icon: string, color: string }> = {
  task: { label: 'Task', icon: 'i-lucide-square-check', color: 'text-primary' },
  story: { label: 'Story', icon: 'i-lucide-bookmark', color: 'text-success' },
  bug: { label: 'Bug', icon: 'i-lucide-bug', color: 'text-error' }
}

export const cardPriorities: Record<CardPriority, { label: string, icon: string, color: string }> = {
  low: { label: 'Low', icon: 'i-lucide-chevron-down', color: 'text-muted' },
  medium: { label: 'Medium', icon: 'i-lucide-equal', color: 'text-muted' },
  high: { label: 'High', icon: 'i-lucide-chevron-up', color: 'text-warning' },
  urgent: { label: 'Urgent', icon: 'i-lucide-chevrons-up', color: 'text-error' }
}

// Turns { task: { label, icon } } into items for a select.
export function toItems<T extends string>(options: Record<T, { label: string, icon: string }>) {
  return (Object.keys(options) as T[]).map(value => ({ value, label: options[value].label, icon: options[value].icon }))
}

// New labels take these in turn.
const labelColors = ['#1d4ed8', '#15803d', '#b91c1c', '#a16207', '#7e22ce', '#0e7490', '#be185d', '#3f3f46']

export function nextLabelColor(labels: Label[]) {
  return labelColors[labels.length % labelColors.length]!
}

// Splits a comment so that mentions of people on the board can stand out.
export function mentionParts(body: CardComment['body'], people: Person[]) {
  const usernames = new Set(people.map(person => person.username))
  return body.split(/(@[^\s@,;:!?()]*[^\s@,;:!?().])/).map(text => ({
    text,
    isMention: text.startsWith('@') && usernames.has(text.slice(1))
  }))
}

export function formatMoment(date: string) {
  return new Date(date).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })
}

export function cardLink(card: FoundCard) {
  return `/boards/${card.board_id}?card=${card.number}`
}
