<script setup lang="ts">
import type { Activity, CardPriority, CardType, FieldChange } from '~/types/api'

const { detail } = useCard()
const { people } = useBoard()

function personOf(id: unknown) {
  return [...people.value, ...detail.value?.people ?? []].find(person => person.id === id)
}

function nameOf(id: unknown) {
  const person = personOf(id)
  return person ? personName(person) : t('common.formerMember')
}

function show(field: string, value: unknown) {
  if (value === null || (Array.isArray(value) && !value.length)) return t('history.nothing')
  if (field === 'assigned_to_id') return nameOf(value)
  if (field === 'start_date') return formatDay(String(value))
  if (field === 'due_date') return formatMoment(String(value))
  return Array.isArray(value) ? value.join(', ') : t('history.quoted', { value: nameOfValue(field, String(value)) })
}

function nameOfValue(field: string, value: string) {
  if (field === 'type') return cardTypes[value as CardType]?.label ?? value
  return field === 'priority' ? cardPriorities[value as CardPriority]?.label ?? value : value
}

function describeChange({ field, from, to }: FieldChange) {
  if (field === 'is_completed') return to ? t('history.completed') : t('history.reopened')
  return field === 'description' ? t('history.description') : t('history.changed', { field: t(`field.${field}`), from: show(field, from), to: show(field, to) })
}

function describe({ kind, data }: Activity): string[] {
  switch (kind) {
    case 'moved':
    case 'planned': return [t('history.moved', { from: placeName(data.from!), to: placeName(data.to!) })]
    case 'linked':
    case 'unlinked': return [t(`history.${kind}`, { link: describeLink(data.link!, data.is_source!), other: data.other! })]
    case 'pull_request': return [t({ open: 'history.prOpen', merged: 'history.prMerged', closed: 'history.prClosed' }[data.state!], { title: data.title! })]
    case 'edited': return data.changes?.map(describeChange) ?? []
    default: return [t(`history.${kind}`, { list: data.list ?? '', file: data.filename ?? '', time: formatMinutes(data.minutes ?? 0) })]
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
      class="flex gap-3"
    >
      <UserAvatar
        v-if="personOf(entry.actor_id)"
        :person="personOf(entry.actor_id)!"
        size="xs"
      />
      <div class="min-w-0 wrap-anywhere">
        <p
          v-for="line in describe(entry)"
          :key="line"
        >
          <i18n-t
            keypath="history.entry"
            scope="global"
          >
            <template #name>
              <strong>{{ nameOf(entry.actor_id) }}</strong>
            </template>
            <template #what>
              {{ line }}
            </template>
          </i18n-t>
        </p>
        <time
          :datetime="entry.created_at"
          class="text-xs text-muted"
        >{{ formatMoment(entry.created_at) }}</time>
      </div>
    </li>
  </ol>
  <p
    v-else
    class="text-sm text-muted"
  >
    {{ t('history.empty') }}
  </p>
</template>
