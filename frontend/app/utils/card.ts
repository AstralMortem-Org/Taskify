import type { CardComment, LinkKind, ListCategory, CardPriority, CardType, FoundCard, Label, Person } from '~/types/api'

export const cardTypes: Record<CardType, { label: string, icon: string, color: string }> = {
  epic: { label: 'Epic', icon: 'i-lucide-zap', color: 'text-secondary' },
  task: { label: 'Task', icon: 'i-lucide-square-check', color: 'text-primary' },
  story: { label: 'Story', icon: 'i-lucide-bookmark', color: 'text-success' },
  bug: { label: 'Bug', icon: 'i-lucide-bug', color: 'text-error' },
  subtask: { label: 'Subtask', icon: 'i-lucide-corner-down-right', color: 'text-primary' }
}

// Epics hold tasks, tasks hold subtasks.
export function cardLevel(type: CardType) {
  return type === 'epic' ? 2 : type === 'subtask' ? 0 : 1
}

export const listCategories: Record<ListCategory, { label: string, icon: string }> = {
  todo: { label: 'To do', icon: 'i-lucide-circle' },
  in_progress: { label: 'In progress', icon: 'i-lucide-circle-dot' },
  done: { label: 'Done', icon: 'i-lucide-circle-check' }
}

export function describeLink(kind: LinkKind, isSource: boolean) {
  if (kind === 'relates') return 'relates to'
  if (kind === 'blocks') return isSource ? 'blocks' : 'is blocked by'
  return isSource ? 'duplicates' : 'is duplicated by'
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

export function sumEstimates(cards: { estimate?: number | null }[]) {
  return cards.reduce((sum, card) => sum + (card.estimate ?? 0), 0)
}

export function countOf(count: number, noun: string) {
  return `${count} ${noun}${count === 1 ? '' : 's'}`
}
