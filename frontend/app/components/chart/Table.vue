<script setup lang="ts">
// The numbers behind a chart, for those who cannot or would rather not read it.
defineProps<{ columns: string[], rows: (string | number)[][] }>()
</script>

<template>
  <details class="text-sm">
    <summary class="w-fit cursor-pointer rounded text-muted outline-primary focus-visible:outline-2">
      Show as a table
    </summary>
    <div class="mt-2 max-h-72 overflow-auto">
      <table class="w-full text-left tabular-nums">
        <thead>
          <tr>
            <th
              v-for="column in columns"
              :key="column"
              class="border-b border-default py-1 pr-4 font-semibold"
            >
              {{ column }}
            </th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="(row, index) in rows"
            :key="index"
          >
            <td
              v-for="(value, column) in row"
              :key="column"
              class="border-b border-default py-1 pr-4"
            >
              {{ value }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </details>
</template>
