<script setup lang="ts">
// The numbers behind a chart, for those who cannot or would rather not read it.
const { columns, rows } = defineProps<{ columns: string[], rows: (string | number)[][] }>()
</script>

<template>
  <UCollapsible>
    <UButton
      :label="t('chart.table')"
      color="neutral"
      variant="link"
      size="sm"
      trailing-icon="i-lucide-chevron-down"
      class="group px-0"
      :ui="{ trailingIcon: 'transition-transform group-data-[state=open]:rotate-180' }"
    />
    <template #content>
      <UTable
        :data="rows"
        :columns="columns.map((header, index) => ({ id: String(index), header, accessorFn: (row: (string | number)[]) => row[index] }))"
        sticky
        class="max-h-72"
        :ui="{ th: 'py-2', td: 'py-1.5 whitespace-normal text-default tabular-nums' }"
      />
    </template>
  </UCollapsible>
</template>
