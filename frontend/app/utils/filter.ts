import type { Card, CardBrief, CardFilter, Label, Person } from '~/types/api'

export function emptyFilter(): CardFilter {
  return { text: '', assignee_ids: [], label_ids: [], types: [], priorities: [], parent_ids: [], due: null }
}

const WEEK_MS = 7 * 24 * 60 * 60 * 1000

// Turns a filter into a test for cards. People and labels the board no longer has are ignored,
// or a saved view that names one would find nothing for ever.
export function cardMatcher(filter: CardFilter, boardKey: string, people: Person[], labels: Label[], epics: CardBrief[]) {
  const words = filter.text.toLowerCase().split(/\s+/).filter(Boolean)
  const assignees = filter.assignee_ids.filter(id => people.some(person => person.id === id))
  const wanted = filter.label_ids.filter(id => labels.some(label => label.id === id))
  const parents = filter.parent_ids.filter(id => epics.some(epic => epic.id === id))
  const now = Date.now()

  function isDue(card: Card) {
    if (!filter.due) return true
    if (!card.due_date) return filter.due === 'none'
    const left = new Date(card.due_date).getTime() - now
    if (card.is_completed) return false
    return filter.due === 'overdue' ? left < 0 : filter.due === 'week' && left >= 0 && left <= WEEK_MS
  }

  return (card: Card) => {
    const text = `${boardKey}-${card.number} ${card.title} ${card.description}`.toLowerCase()
    return words.every(word => text.includes(word))
      && (!assignees.length || assignees.includes(card.assigned_to_id ?? ''))
      && (!wanted.length || card.label_ids.some(id => wanted.includes(id)))
      && (!filter.types.length || filter.types.includes(card.type))
      && (!filter.priorities.length || filter.priorities.includes(card.priority))
      && (!parents.length || parents.includes(card.parent_id ?? ''))
      && isDue(card)
  }
}

// How many of the fields besides the text are in use.
export function countFilters({ text, ...rest }: CardFilter) {
  return Object.values(rest).filter(value => Array.isArray(value) ? value.length : value).length
}
