<script setup lang="ts">
import type { Activity, FieldChange } from '~/types/api'

const { detail } = useCard()
const { people } = useBoard()

function nameOf(id: unknown) {
  const person = [...people.value, ...detail.value?.people ?? []].find(person => person.id === id)
  return person ? personName(person) : 'a former member'
}

const fieldNames: Record<string, string> = {
  title: 'title', description: 'description', type: 'type', priority: 'priority',
  assigned_to_id: 'assignee', due_date: 'due date', start_date: 'start date', label_ids: 'labels', estimate: 'estimate', parent_id: 'parent'
}

function show(field: string, value: unknown) {
  if (value === null || (Array.isArray(value) && !value.length)) return 'nothing'
  if (field === 'assigned_to_id') return nameOf(value)
  if (field === 'start_date') return formatDay(String(value))
  if (field === 'due_date') return formatMoment(String(value))
  return Array.isArray(value) ? value.join(', ') : `“${value}”`
}

function describeChange({ field, from, to }: FieldChange) {
  if (field === 'is_completed') return to ? 'marked it as completed' : 'marked it as not completed'
  const name = fieldNames[field] ?? field
  return field === 'description' ? 'changed the description' : `changed the ${name} from ${show(field, from)} to ${show(field, to)}`
}

function describe({ kind, data }: Activity): string[] {
  switch (kind) {
    case 'created': return [`created the card in ${data.list}`]
    case 'moved': return [`moved it from ${data.from} to ${data.to}`]
    case 'planned': return [`moved it from ${data.from} to ${data.to}`]
    case 'linked': return [`added a link: ${describeLink(data.link!, data.is_source!)} ${data.other}`]
    case 'unlinked': return [`removed a link: ${describeLink(data.link!, data.is_source!)} ${data.other}`]
    case 'pull_request': return [`${data.state === 'open' ? 'opened' : data.state} the pull request ${data.title}`]
    case 'commented': return ['commented']
    case 'attached': return [`attached ${data.filename}`]
    case 'detached': return [`deleted the file ${data.filename}`]
    case 'deleted': return ['deleted the card']
    case 'archived': return ['archived the card']
    case 'restored': return ['restored the card']
    case 'edited': return data.changes?.map(describeChange) ?? []
  }
}
</script>

<template>
  <ol
    v-if="detail?.activity.length"
    class="flex flex-col gap-3 text-sm"
  >
    <li
      v-for="entry in detail.activity"
      :key="entry.id"
      class="wrap-anywhere"
    >
      <p
        v-for="line in describe(entry)"
        :key="line"
      >
        <strong>{{ nameOf(entry.actor_id) }}</strong> {{ line }}
      </p>
      <time
        :datetime="entry.created_at"
        class="text-xs text-muted"
      >{{ formatMoment(entry.created_at) }}</time>
    </li>
  </ol>
  <p
    v-else
    class="text-sm text-muted"
  >
    Nothing has been recorded for this card yet.
  </p>
</template>
