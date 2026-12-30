import type { CardComment, LinkKind, ListCategory, CardPriority, CardType, FoundCard, Label, Person } from '~/types/api'

// The labels are getters, as the language is known only once the app runs.
export const cardTypes: Record<CardType, { label: string, icon: string, color: string }> = {
  epic: { get label() { return t('cardType.epic') }, icon: 'i-lucide-zap', color: 'text-secondary' },
  task: { get label() { return t('cardType.task') }, icon: 'i-lucide-square-check', color: 'text-primary' },
  story: { get label() { return t('cardType.story') }, icon: 'i-lucide-bookmark', color: 'text-success' },
  bug: { get label() { return t('cardType.bug') }, icon: 'i-lucide-bug', color: 'text-error' },
  subtask: { get label() { return t('cardType.subtask') }, icon: 'i-lucide-corner-down-right', color: 'text-primary' }
}

// Epics hold tasks, tasks hold subtasks.
export function cardLevel(type: CardType) {
  return type === 'epic' ? 2 : type === 'subtask' ? 0 : 1
}

export const listCategories: Record<ListCategory, { label: string, icon: string }> = {
  todo: { get label() { return t('category.todo') }, icon: 'i-lucide-circle' },
  in_progress: { get label() { return t('category.in_progress') }, icon: 'i-lucide-circle-dot' },
  done: { get label() { return t('category.done') }, icon: 'i-lucide-circle-check' }
}

export function describeLink(kind: LinkKind, isSource: boolean) {
  if (kind === 'relates') return t('link.relates')
  if (kind === 'blocks') return isSource ? t('link.blocks') : t('link.blockedBy')
  return isSource ? t('link.duplicates') : t('link.duplicatedBy')
}

export const cardPriorities: Record<CardPriority, { label: string, icon: string, color: string }> = {
  low: { get label() { return t('priority.low') }, icon: 'i-lucide-chevron-down', color: 'text-muted' },
  medium: { get label() { return t('priority.medium') }, icon: 'i-lucide-equal', color: 'text-muted' },
  high: { get label() { return t('priority.high') }, icon: 'i-lucide-chevron-up', color: 'text-warning' },
  urgent: { get label() { return t('priority.urgent') }, icon: 'i-lucide-chevrons-up', color: 'text-error' }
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
  return new Date(date).toLocaleString(dateLocale(), { dateStyle: 'medium', timeStyle: 'short' })
}

export function cardLink(card: FoundCard) {
  return `/boards/${card.board_id}?card=${card.number}`
}

export function sumEstimates(cards: { estimate?: number | null }[]) {
  return cards.reduce((sum, card) => sum + (card.estimate ?? 0), 0)
}
