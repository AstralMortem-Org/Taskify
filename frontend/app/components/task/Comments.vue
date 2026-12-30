<script setup lang="ts">
import type { DropdownMenuItem } from '@nuxt/ui'
import type { Card, CardComment } from '~/types/api'

const props = defineProps<{ card: Card }>()
const { detail, addComment, editComment, removeComment } = useCard()
const { people, canEdit, canManage } = useBoard()
const { user } = useAuth()
const attempt = useErrorToast()

const draft = ref('')
const editing = ref<CardComment | null>(null)
const edited = ref('')

const box = useTemplateRef('box')
let hasPicked = false

// Picking somebody goes on with the text; closing the menu otherwise returns to its button.
function focusBox(event: Event) {
  if (!hasPicked) return
  hasPicked = false
  event.preventDefault()
  box.value?.textareaRef?.focus()
}

const mentions = computed<DropdownMenuItem[]>(() => people.value
  .filter(person => person.id !== user.value?.id)
  .map(person => ({
    label: personName(person),
    avatar: { src: avatarSrc(person), alt: personName(person) },
    onSelect: () => {
      hasPicked = true
      draft.value = `${draft.value.trimEnd()} @${person.username} `.trimStart()
    }
  })))

function author(comment: CardComment) {
  const person = detail.value?.people.find(person => person.id === comment.author_id)
  return person ?? null
}

async function add() {
  const body = draft.value.trim()
  if (body && await attempt(() => addComment(props.card, body))) draft.value = ''
}

function startEditing(comment: CardComment) {
  editing.value = comment
  edited.value = comment.body
}

async function saveEdited() {
  const body = edited.value.trim()
  if (body && await attempt(() => editComment(editing.value!, body))) editing.value = null
}
</script>

<template>
  <div
    v-if="detail"
    class="flex flex-col gap-4"
  >
    <form
      v-if="canEdit"
      class="flex flex-col gap-2"
      @submit.prevent="add"
    >
      <UTextarea
        ref="box"
        v-model="draft"
        :placeholder="t('comments.write')"
        :aria-label="t('comments.new')"
        maxlength="10000"
        autoresize
        :rows="2"
        class="w-full"
        @keydown.ctrl.enter="add"
        @keydown.meta.enter="add"
      />
      <div class="flex justify-end gap-2">
        <UDropdownMenu
          v-if="mentions.length"
          :items="mentions"
          :content="{ onCloseAutoFocus: focusBox }"
        >
          <UButton
            icon="i-lucide-at-sign"
            color="neutral"
            variant="ghost"
            :aria-label="t('comments.mention')"
          />
        </UDropdownMenu>
        <UButton
          type="submit"
          :label="t('comments.add')"
          :disabled="!draft.trim()"
        />
      </div>
    </form>

    <p
      v-if="!canEdit && !detail.comments.length"
      class="text-sm text-muted"
    >
      {{ t('comments.empty') }}
    </p>
    <article
      v-for="comment in detail.comments.toReversed()"
      :key="comment.id"
      class="flex gap-3"
    >
      <UserAvatar
        v-if="author(comment)"
        :person="author(comment)!"
        size="sm"
      />
      <div class="min-w-0 flex-1">
        <p class="flex flex-wrap items-baseline gap-x-2 text-sm">
          <strong>{{ author(comment) ? personName(author(comment)!) : t('comments.somebody') }}</strong>
          <span class="text-xs text-muted">
            {{ formatMoment(comment.created_at) }}{{ comment.edited_at ? ` ${t('comments.edited')}` : '' }}
          </span>
        </p>
        <form
          v-if="editing?.id === comment.id"
          class="mt-1 flex flex-col gap-2"
          @submit.prevent="saveEdited"
        >
          <UTextarea
            v-model="edited"
            :aria-label="t('comments.edit')"
            maxlength="10000"
            autoresize
            autofocus
            class="w-full"
            @keydown.esc.stop="editing = null"
          />
          <div class="flex justify-end gap-2">
            <UButton
              :label="t('common.cancel')"
              color="neutral"
              variant="ghost"
              size="sm"
              @click="editing = null"
            />
            <UButton
              type="submit"
              :label="t('comments.update')"
              size="sm"
              :disabled="!edited.trim()"
            />
          </div>
        </form>
        <template v-else>
          <p class="text-sm wrap-anywhere whitespace-pre-wrap">
            <template
              v-for="(part, index) in mentionParts(comment.body, people)"
              :key="index"
            >
              <strong
                v-if="part.isMention"
                class="text-primary"
              >{{ part.text }}</strong><template v-else>
                {{ part.text }}
              </template>
            </template>
          </p>
          <div class="flex gap-3">
            <UButton
              v-if="canEdit && comment.author_id === user?.id"
              :label="t('common.edit')"
              color="neutral"
              variant="link"
              size="xs"
              class="px-0"
              @click="startEditing(comment)"
            />
            <DeleteModal
              v-if="canManage || (canEdit && comment.author_id === user?.id)"
              :title="t('comments.delete')"
              :name="comment.body.slice(0, 80)"
              :action="() => removeComment(card, comment)"
            >
              <UButton
                :label="t('common.delete')"
                color="neutral"
                variant="link"
                size="xs"
                class="px-0"
              />
            </DeleteModal>
          </div>
        </template>
      </div>
    </article>
  </div>
</template>
