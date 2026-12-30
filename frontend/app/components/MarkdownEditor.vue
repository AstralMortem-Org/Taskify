<script setup lang="ts">
import type { EditorToolbarItem, EditorToolbarProps } from '@nuxt/ui'
import { TaskItem, TaskList } from '@tiptap/extension-list'
import { TableKit } from '@tiptap/extension-table'
import { Tokenizer } from 'marked'

type Editor = EditorToolbarProps['editor']

const { label, disabled } = defineProps<{ label: string, disabled?: boolean }>()
const text = defineModel<string>({ required: true })

const isSource = ref(false)
// The editor starts from `initial` and is made anew when the text changes from outside. Given the
// text itself it would answer with its own spelling of it, which looks like an edit.
const initial = ref(text.value)
const version = ref(0)
let own = text.value
watch(text, (now) => {
  if (now !== own) restart()
})

function restart() {
  own = initial.value = text.value
  version.value++
}

function onEdit(now: string) {
  own = text.value = now
}

function toggleSource() {
  isSource.value = !isSource.value
  restart()
}

// StarterKit knows neither tables nor to-do lists, and what it does not know is lost on the first edit.
// Neither does it know most HTML, so List<String> would become List. Left untouched it is plain text.
class PlainHtml extends Tokenizer {
  override html() {
    return undefined
  }

  override tag() {
    return undefined
  }
}
const markdown = { markedOptions: { gfm: true, breaks: true, tokenizer: new PlainHtml() } }

const extensions = [TableKit, TaskList, TaskItem.configure({ nested: true })]

function button(name: string, icon: string, item: object): EditorToolbarItem {
  return { icon, 'aria-label': t(`editor.${name}`), 'tooltip': { text: t(`editor.${name}`) }, ...item }
}
const items: EditorToolbarItem[][] = [
  [
    button('heading', 'i-lucide-heading', { kind: 'heading', level: 2 }),
    button('bold', 'i-lucide-bold', { kind: 'mark', mark: 'bold' }),
    button('italic', 'i-lucide-italic', { kind: 'mark', mark: 'italic' }),
    button('strike', 'i-lucide-strikethrough', { kind: 'mark', mark: 'strike' }),
    button('code', 'i-lucide-code', { kind: 'mark', mark: 'code' }),
    { slot: 'link' }
  ],
  [
    button('bulletList', 'i-lucide-list', { kind: 'bulletList' }),
    button('orderedList', 'i-lucide-list-ordered', { kind: 'orderedList' }),
    button('taskList', 'i-lucide-list-checks', { kind: 'taskList' }),
    button('quote', 'i-lucide-text-quote', { kind: 'blockquote' }),
    button('codeBlock', 'i-lucide-square-code', { kind: 'codeBlock' })
  ],
  [
    button('undo', 'i-lucide-undo-2', { kind: 'undo' }),
    button('redo', 'i-lucide-redo-2', { kind: 'redo' })
  ]
]

const linking = ref(false)
const address = ref('')

function startLink(editor: Editor, isOpen: boolean) {
  if (isOpen) address.value = editor.getAttributes('link').href ?? ''
}

function saveLink(editor: Editor) {
  const href = address.value.trim()
  const chain = editor.chain().focus().extendMarkRange('link')
  if (href) chain.setLink({ href: /^([a-z][a-z\d+.-]*:|[/#])/i.test(href) ? href : `https://${href}` }).run()
  else chain.unsetLink().run()
  linking.value = false
}
</script>

<template>
  <div class="overflow-hidden rounded-md bg-default ring ring-accented ring-inset has-focus-visible:ring-2 has-focus-visible:ring-primary">
    <UTextarea
      v-if="isSource"
      v-model="text"
      :aria-label="label"
      variant="none"
      autoresize
      :rows="8"
      :maxrows="20"
      class="w-full"
      :ui="{ base: 'font-mono' }"
    />
    <!-- Line breaks are kept, as descriptions were plain text before. -->
    <UEditor
      v-else
      :key="version"
      v-slot="{ editor }"
      :model-value="initial"
      content-type="markdown"
      :markdown="markdown"
      :starter-kit="{ trailingNode: false, link: { openOnClick: 'whenNotEditable' } }"
      :extensions="extensions"
      :mention="false"
      :editable="!disabled"
      :placeholder="disabled ? undefined : { placeholder: t('editor.placeholder'), mode: 'firstLine' }"
      :aria-label="label"
      class="flex flex-col"
      :ui="{ content: 'max-h-96 overflow-y-auto', base: 'min-h-32 px-3 py-2 text-sm *:my-2 sm:px-3 [&_h1]:text-xl [&_h2]:text-lg [&_h3]:text-base [&_li]:my-0.5 [&_p]:leading-6' }"
      @update:model-value="onEdit"
    >
      <UEditorToolbar
        v-if="!disabled"
        :editor="editor"
        :items="items"
        :aria-label="t('editor.toolbar')"
        class="order-first flex-wrap border-b border-default p-1"
      >
        <template #link>
          <UPopover
            v-model:open="linking"
            @update:open="isOpen => startLink(editor, isOpen)"
          >
            <UTooltip :text="t('editor.link')">
              <UButton
                icon="i-lucide-link"
                color="neutral"
                :variant="editor.isActive('link') ? 'soft' : 'ghost'"
                size="sm"
                :aria-label="t('editor.link')"
                :disabled="editor.state.selection.empty && !editor.isActive('link')"
              />
            </UTooltip>
            <template #content>
              <div class="flex gap-2 p-2">
                <UInput
                  v-model="address"
                  placeholder="https://"
                  :aria-label="t('editor.linkAddress')"
                  autofocus
                  class="w-64"
                  @keydown.enter.prevent="saveLink(editor)"
                />
                <UButton
                  :label="t('common.save')"
                  @click="saveLink(editor)"
                />
              </div>
            </template>
          </UPopover>
        </template>
      </UEditorToolbar>
    </UEditor>
    <div
      v-if="!disabled"
      class="flex justify-end border-t border-default px-1"
    >
      <UButton
        :label="isSource ? t('editor.rich') : t('editor.source')"
        :icon="isSource ? 'i-lucide-type' : 'i-lucide-file-code'"
        color="neutral"
        variant="link"
        size="xs"
        @click="toggleSource"
      />
    </div>
  </div>
</template>

<style scoped>
:deep(ul[data-type=taskList]) {
  list-style: none;
  padding-inline-start: 0;
}

:deep(ul[data-type=taskList] li) {
  display: flex;
  gap: 0.5rem;
  padding-inline-start: 0;
}

:deep(ul[data-type=taskList] li > div) {
  flex: 1;
}

:deep(li p) {
  margin: 0;
}

:deep(:is(th, td)) {
  border: 1px solid var(--ui-border-accented);
  padding: 0.25rem 0.5rem;
  text-align: start;
}
</style>
