import type { CardTimer } from '~/types/api'

// The user's own timers. The server keeps them, so they go on while Taskify is closed.
export function useTimers() {
  const api = useApi()
  const loaded = useState<CardTimer[] | null>('timers', () => null)
  const timers = computed(() => loaded.value ?? [])
  const loadedAt = useState('timers-loaded-at', () => 0)

  async function load() {
    loaded.value = await api<CardTimer[]>('/timers')
    loadedAt.value = Date.now()
  }

  function timerOf(cardId: string) {
    return timers.value.find(timer => timer.card_id === cardId)
  }

  // Counted from when it was loaded: the clock of this device may differ from the server's.
  function secondsOf(timer: CardTimer, now = Date.now()) {
    return timer.seconds + (timer.is_running ? Math.max(0, Math.floor((now - loadedAt.value) / 1000)) : 0)
  }

  async function run(cardId: string, isRunning: boolean) {
    await api(`/timers/${cardId}`, { method: 'PUT', body: { is_running: isRunning } })
    await load()
  }

  async function clear(cardId: string) {
    await api(`/timers/${cardId}`, { method: 'DELETE' })
    await load()
  }

  async function logWork(cardId: string, day: string, minutes: number, note: string) {
    await api(`/cards/${cardId}/worklogs`, { method: 'POST', body: { day, minutes, note, clear_timer: !!timerOf(cardId) } })
    await load()
  }

  return { timers, load, timerOf, secondsOf, run, clear, logWork }
}
