import type { Notification } from '~/types/api'

// What the server writes, in English, for each kind. Mirrors _text in backend/src/boards/application/history.py
const patterns: Partial<Record<string, [RegExp, ...string[]]>> = {
  mentioned: [/^mentioned you in (.*?): (.*)$/s, 'card', 'text'],
  commented: [/^commented on (.*?): (.*)$/s, 'card', 'text'],
  assigned: [/^assigned (.*) to you$/s, 'card'],
  moved: [/^moved (.*) from (.*?) to (.*)$/s, 'card', 'from', 'to'],
  attached: [/^attached (.*?) to (.*)$/s, 'file', 'card'],
  deleted: [/^deleted (.*)$/s, 'card'],
  archived: [/^archived (.*)$/s, 'card'],
  restored: [/^restored (.*)$/s, 'card'],
  completed: [/^completed (.*)$/s, 'card'],
  reopened: [/^reopened (.*)$/s, 'card'],
  edited: [/^changed the (.*?) of (.*)$/s, 'fields', 'card'],
  due: [/^(.*) is due (.*)$/s, 'card', 'date']
}
const fields: Record<string, string> = { 'assignee': 'assigned_to_id', 'due date': 'due_date', 'start date': 'start_date', 'labels': 'label_ids', 'parent': 'parent_id' }

// shortcut: read back from the English sentence, so a name with " to " or ": " in it may be cut in
// the wrong place; have the server send the parts once emails are translated too.
export function notificationText({ kind, text, created_at }: Notification) {
  if (useNuxtApp().$i18n.locale.value === 'en') return text
  const key = kind === 'edited' ? /^(completed|reopened) /.exec(text)?.[1] ?? kind : kind
  const [pattern, ...names] = patterns[key] ?? []
  const parts = pattern?.exec(text)
  if (!parts) return text
  const named = Object.fromEntries(names.map((name, index) => [name, parts[index + 1]!]))
  if (named.fields) named.fields = named.fields.split(', ').map(field => t(`field.${fields[field] ?? field}`)).join(', ')
  if (named.from) Object.assign(named, { from: placeName(named.from), to: placeName(named.to!) })
  if (named.date) named.date = dueDate(named.date, created_at)
  return t(`notifications.${key}`, named)
}

// The server names a column or a sprint, or one of these two. Mirrors planning.py
export function placeName(name: string) {
  if (name === 'the board') return t('history.theBoard')
  return name === 'the backlog' ? t('history.theBacklog') : name
}

// "02 Jan, 12:00" leaves the year out; it is within a day of the notification.
function dueDate(text: string, created_at: string) {
  const created = new Date(created_at)
  const [day, time] = text.split(', ')
  const due = [0, 1].map(years => new Date(`${day} ${created.getUTCFullYear() + years} ${time}`))
    .find(date => date.getTime() > created.getTime() - 2 * 24 * 60 * 60 * 1000)
  return due ? due.toLocaleString(dateLocale(), { dateStyle: 'medium', timeStyle: 'short' }) : text
}
