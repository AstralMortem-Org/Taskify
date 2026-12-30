<script setup lang="ts">
import type { Card } from '~/types/api'

const props = defineProps<{ card: Card }>()
const { detail, addAttachment, removeAttachment, download } = useCard()
const { canEdit, canManage } = useBoard()
const { user } = useAuth()
const attempt = useErrorToast()
const input = useTemplateRef('input')
const uploading = ref(false)
const size = new Intl.NumberFormat([], { style: 'unit', unit: 'byte', notation: 'compact', unitDisplay: 'narrow' })

async function upload() {
  uploading.value = true
  for (const file of input.value!.files ?? []) {
    await attempt(() => addAttachment(props.card, file))
  }
  uploading.value = false
  input.value!.value = '' // so that the same file can be chosen again
}
</script>

<template>
  <section
    v-if="detail"
    class="flex flex-col gap-2"
    aria-label="Files"
  >
    <div class="flex items-center justify-between">
      <h3 class="font-semibold">
        Files
      </h3>
      <UButton
        v-if="canEdit"
        label="Attach"
        icon="i-lucide-paperclip"
        color="neutral"
        variant="outline"
        size="sm"
        :loading="uploading"
        @click="input?.click()"
      />
      <input
        ref="input"
        type="file"
        multiple
        hidden
        aria-label="Attach files"
        @change="upload"
      >
    </div>
    <ul
      v-if="detail.attachments.length"
      class="flex flex-col gap-1"
    >
      <li
        v-for="file in detail.attachments"
        :key="file.id"
        class="flex items-center gap-2"
      >
        <UButton
          :label="file.filename"
          icon="i-lucide-file-down"
          variant="link"
          loading-auto
          class="min-w-0 px-0"
          @click="() => attempt(() => download(file))"
        />
        <span class="ml-auto shrink-0 text-xs text-muted">{{ size.format(file.size) }}</span>
        <DeleteModal
          v-if="canManage || (canEdit && file.uploaded_by_id === user?.id)"
          kind="file"
          :name="file.filename"
          :action="() => removeAttachment(card, file)"
        >
          <UButton
            icon="i-lucide-x"
            color="neutral"
            variant="ghost"
            size="sm"
            :aria-label="`Delete ${file.filename}`"
          />
        </DeleteModal>
      </li>
    </ul>
    <p
      v-else
      class="text-sm text-muted"
    >
      No files yet. Each can be up to 10 MB.
    </p>
  </section>
</template>
