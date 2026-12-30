<script setup lang="ts">
const color = defineModel<string>('color', { required: true })
// The address of the one the board has, or a new file.
const image = defineModel<string | File | null>('image', { required: true })

const preview = computed(() => typeof image.value === 'string' ? image.value : image.value && URL.createObjectURL(image.value))
watch(preview, (_, old) => {
  if (old?.startsWith('blob:')) URL.revokeObjectURL(old)
})

const isCustom = computed(() => !!color.value && !boardColors.includes(color.value))

function pick(value: string) {
  color.value = value
  image.value = null
}
</script>

<template>
  <div class="flex flex-col gap-3">
    <div
      v-bind="paint({ background: color || null, background_url: preview })"
      class="h-20 rounded-lg p-3"
      aria-hidden="true"
    >
      <div class="on-paint h-full w-20 rounded-md bg-column p-1.5">
        <div class="h-3 rounded-sm bg-default" />
      </div>
    </div>
    <div class="flex flex-wrap items-center gap-2">
      <button
        v-for="(item, index) in ['', ...boardColors]"
        :key="item"
        type="button"
        v-bind="paint({ background: item || null, background_url: null })"
        class="grid size-8 cursor-pointer place-items-center rounded-full ring ring-accented outline-offset-2 outline-primary focus-visible:outline-2"
        :aria-label="item ? t('board.colorOf', { number: index }) : t('board.defaultColor')"
        :aria-pressed="!image && color === item"
        @click="pick(item)"
      >
        <UIcon
          v-if="!image && color === item"
          name="i-lucide-check"
          class="text-highlighted"
        />
      </button>
      <ColorButton
        :model-value="color"
        :label="isCustom ? color : t('board.otherColor')"
        @update:model-value="pick"
      />
      <UFileUpload
        v-slot="{ open }"
        :model-value="null"
        accept="image/png,image/jpeg,image/gif,image/webp"
        :aria-label="t('board.image')"
        @update:model-value="file => file && (image = file as File)"
      >
        <UButton
          :label="image ? t('board.changeImage') : t('board.image')"
          icon="i-lucide-image"
          color="neutral"
          variant="outline"
          @click="open()"
        />
      </UFileUpload>
      <UButton
        v-if="image"
        :label="t('board.removeImage')"
        color="neutral"
        variant="ghost"
        @click="image = null"
      />
    </div>
  </div>
</template>
