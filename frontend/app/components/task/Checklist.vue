<script setup lang="ts">
import type { Card } from '~/types/api'

const props = defineProps<{ card: Card }>()
const { detail, addItem, editItem, removeItem } = useCard()
const { canEdit } = useBoard()
const attempt = useErrorToast()
const title = ref('')
const done = computed(() => detail.value?.checklist.filter(item => item.is_done).length ?? 0)

async function add() {
  const value = title.value.trim()
  if (value && await attempt(() => addItem(props.card, value))) title.value = ''
}
</script>

<template>
  <section
    v-if="detail"
    class="flex flex-col gap-2"
    :aria-label="t('checklist.title')"
  >
    <h3 class="flex items-center justify-between font-semibold">
      {{ t('checklist.title') }}
      <span
        v-if="detail.checklist.length"
        class="text-sm font-normal text-muted"
      >{{ t('common.doneOf', { done, total: detail.checklist.length }) }}</span>
    </h3>
    <UProgress
      v-if="detail.checklist.length"
      :model-value="done"
      :max="detail.checklist.length"
      size="sm"
      :aria-label="t('checklist.progress')"
    />
    <ul class="flex flex-col">
      <li
        v-for="item in detail.checklist"
        :key="item.id"
        class="flex items-center gap-2"
      >
        <UCheckbox
          :model-value="item.is_done"
          :label="item.title"
          :disabled="!canEdit"
          class="min-w-0 flex-1"
          :ui="{ label: item.is_done ? 'wrap-anywhere text-muted line-through' : 'wrap-anywhere' }"
          @update:model-value="value => attempt(() => editItem(card, item, { is_done: value === true }))"
        />
        <UButton
          v-if="canEdit"
          icon="i-lucide-x"
          color="neutral"
          variant="ghost"
          size="sm"
          :aria-label="t('common.removeOf', { name: item.title })"
          @click="attempt(() => removeItem(card, item))"
        />
      </li>
    </ul>
    <form
      v-if="canEdit"
      class="flex gap-2"
      @submit.prevent="add"
    >
      <UInput
        v-model="title"
        :placeholder="t('checklist.placeholder')"
        :aria-label="t('checklist.new')"
        maxlength="255"
        class="flex-1"
      />
      <UButton
        type="submit"
        :label="t('common.add')"
        color="neutral"
        variant="outline"
        :disabled="!title.trim()"
      />
    </form>
  </section>
</template>
