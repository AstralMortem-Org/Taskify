<script setup lang="ts">
import type { Notification } from '~/types/api'

defineOptions({ inheritAttrs: false })

const { notifications, markRead } = useNotifications()
const attempt = useErrorToast()
const open = ref(false)
const unread = computed(() => notifications.value?.unread ?? 0)

async function follow(notification: Notification) {
  open.value = false
  if (!notification.is_read) attempt(() => markRead(notification))
  await navigateTo(notification.link)
}
</script>

<template>
  <USlideover
    v-model:open="open"
    title="Notifications"
  >
    <UChip
      :text="unread > 99 ? '99+' : unread"
      :show="unread > 0"
      size="3xl"
      color="error"
      inset
      v-bind="$attrs"
    >
      <UButton
        icon="i-lucide-bell"
        color="neutral"
        variant="ghost"
        size="xl"
        class="text-inverted hover:text-default"
        :aria-label="unread ? `Notifications, ${unread} unread` : 'Notifications'"
      />
    </UChip>
    <template #body>
      <UButton
        v-if="unread"
        label="Mark all as read"
        icon="i-lucide-check-check"
        variant="soft"
        size="sm"
        class="mb-4"
        @click="attempt(() => markRead())"
      />
      <ul
        v-if="notifications?.items.length"
        class="flex flex-col gap-1"
      >
        <li
          v-for="item in notifications.items"
          :key="item.id"
        >
          <button
            type="button"
            class="flex w-full cursor-pointer gap-3 rounded-lg p-2 text-left text-sm outline-primary hover:bg-elevated focus-visible:outline-2"
            :class="{ 'bg-primary/5': !item.is_read }"
            @click="follow(item)"
          >
            <UserAvatar
              v-if="item.actor"
              :person="item.actor"
              size="sm"
            />
            <UIcon
              v-else
              name="i-lucide-clock"
              class="m-1 size-5 shrink-0 text-warning"
            />
            <span class="min-w-0 flex-1">
              <span class="line-clamp-4 wrap-anywhere">
                <strong v-if="item.actor">{{ personName(item.actor) }}</strong> {{ item.text }}
              </span>
              <span class="text-xs text-muted">{{ formatMoment(item.created_at) }}</span>
            </span>
            <span
              v-if="!item.is_read"
              class="mt-1.5 size-2 shrink-0 rounded-full bg-primary"
              role="img"
              aria-label="Unread"
            />
          </button>
        </li>
      </ul>
      <UEmpty
        v-else
        variant="naked"
        icon="i-lucide-bell"
        title="Nothing yet"
        description="Mentions, assignments and changes to cards you watch appear here."
      />
    </template>
  </USlideover>
</template>
