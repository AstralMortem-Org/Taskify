<script setup lang="ts">
import type { BoardPerson, BoardRole } from '~/types/api'

const { board, canManage, setMember, removeMember, setVisibility } = useBoard()
const { workspaces } = useWorkspaces()
const toast = useToast()
const attempt = useErrorToast()

const roles: { label: string, value: BoardRole }[] = [
  { label: t('members.editor'), value: 'editor' },
  { label: t('members.viewer'), value: 'viewer' }
]
const workspaceName = computed(() => workspaces.value?.find(workspace => workspace.id === board.value?.workspace_id)?.name)
const added = computed(() => board.value?.people.filter(person => person.role || person.id === board.value?.owner_id).map(person => person.id) ?? [])

function standing(person: BoardPerson) {
  if (person.id === board.value?.owner_id) return t('members.owner')
  if (person.role) return person.role === 'editor' ? t('members.editor') : t('members.viewer')
  return person.right === 'manage' ? t('members.workspaceAdmin') : person.right === 'edit' ? t('members.workspaceMember') : t('members.workspaceViewer')
}

const publicLink = computed(() => `${location.origin}/public/${board.value?.public_hash}`)

function copyLink() {
  return attempt(async () => {
    await navigator.clipboard.writeText(publicLink.value)
    toast.add({ title: t('common.copied'), color: 'success' })
  })
}
</script>

<template>
  <UModal
    v-if="board"
    :title="t('members.title')"
  >
    <UButton
      variant="link"
      class="p-0"
      :aria-label="t('members.button')"
    >
      <UAvatarGroup
        :max="3"
        size="sm"
        :ui="{ base: 'me-0' }"
      >
        <UserAvatar
          v-for="person in board.people"
          :key="person.id"
          :person="person"
        />
      </UAvatarGroup>
    </UButton>

    <template #body>
      <div class="flex flex-col gap-6">
        <PersonPicker
          v-if="canManage"
          :placeholder="t('members.add')"
          :exclude="added"
          :add="person => setMember(person, 'editor')"
        />

        <ul class="flex flex-col gap-3">
          <PersonRow
            v-for="person in board.people"
            :key="person.id"
            :person="person"
          >
            <template v-if="canManage && person.role && person.id !== board.owner_id">
              <USelect
                :model-value="person.role"
                :items="roles"
                :aria-label="t('people.roleOf', { name: personName(person) })"
                class="w-36"
                @update:model-value="role => attempt(() => setMember(person, role))"
              />
              <UButton
                icon="i-lucide-user-minus"
                color="error"
                variant="ghost"
                loading-auto
                :aria-label="t('common.removeOf', { name: personName(person) })"
                @click="() => attempt(() => removeMember(person))"
              />
            </template>
            <UBadge
              v-else
              :label="standing(person)"
              variant="subtle"
              :color="person.id === board.owner_id ? 'primary' : 'neutral'"
            />
          </PersonRow>
        </ul>

        <div
          v-if="canManage || board.is_public"
          class="flex flex-col gap-4 border-t border-default pt-4"
        >
          <template v-if="canManage">
            <USwitch
              :model-value="board.is_shared"
              :label="workspaceName ? t('members.openTo', { name: workspaceName }) : t('members.openToWorkspace')"
              :description="t('members.openToText')"
              @update:model-value="value => attempt(() => setVisibility({ is_shared: value }))"
            />
            <USwitch
              :model-value="board.is_public"
              :label="t('members.publicLink')"
              :description="t('members.publicText')"
              @update:model-value="value => attempt(() => setVisibility({ is_public: value }))"
            />
          </template>
          <div
            v-if="board.is_public"
            class="flex gap-2"
          >
            <UInput
              :model-value="publicLink"
              readonly
              :aria-label="t('members.publicLink')"
              class="flex-1"
            />
            <UButton
              icon="i-lucide-copy"
              variant="soft"
              :aria-label="t('common.copyOf', { name: t('members.publicLink') })"
              @click="copyLink"
            />
          </div>
        </div>
      </div>
    </template>
  </UModal>
</template>
