import type { Notification, Notifications } from '~/types/api'

export function useNotifications() {
  const api = useApi()
  const notifications = useState<Notifications | null>('notifications', () => null)

  async function load() {
    notifications.value = await api<Notifications>('/notifications')
  }

  async function markRead(notification?: Notification) {
    await api('/notifications/read', { method: 'POST', body: { ids: notification ? [notification.id] : null } })
    await load()
  }

  return { notifications, load, markRead }
}
