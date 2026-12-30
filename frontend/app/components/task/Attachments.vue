<script setup lang="ts">
import type { Card } from '~/types/api'

const props = defineProps<{ card: Card }>()
const { detail, addAttachment, removeAttachment, download } = useCard()
const { canEdit, canManage } = useBoard()
const { user } = useAuth()
const attempt = useErrorToast()
const uploading = ref(false)
const size = new Intl.NumberFormat(dateLocale(), { style: 'unit', unit: 'byte', notation: 'compact', unitDisplay: 'narrow' })

async function upload(files: File[]) {
  uploading.value = true
  for (const file of files) await attempt(() => addAttachment(props.card, file))
  uploading.value = false
}
</script>

<template>
  <section
    v-if="detail"
    class="flex flex-col gap-2"
    :aria-label="t('files.title')"
  >
    <div class="flex items-center justify-between">
      <h3 class="font-semibold">
        {{ t('files.title') }}
      </h3>
      <!-- Holds nothing itself, so that the same file can be chosen again. -->
      <UFileUpload
        v-if="canEdit"
        v-slot="{ open }"
        :model-value="[]"
        multiple
        :aria-label="t('files.input')"
        @update:model-value="files => upload(files as File[])"
      >
        <UButton
          :label="t('files.attach')"
          icon="i-lucide-paperclip"
          color="neutral"
          variant="outline"
          size="sm"
          :loading="uploading"
          @click="open()"
        />
      </UFileUpload>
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
          :title="t('files.delete')"
          :name="file.filename"
          :action="() => removeAttachment(card, file)"
        >
          <UButton
            icon="i-lucide-x"
            color="neutral"
            variant="ghost"
            size="sm"
            :aria-label="t('common.deleteOf', { name: file.filename })"
          />
        </DeleteModal>
      </li>
    </ul>
    <p
      v-else
      class="text-sm text-muted"
    >
      {{ t('files.empty') }}
    </p>
  </section>
</template>
